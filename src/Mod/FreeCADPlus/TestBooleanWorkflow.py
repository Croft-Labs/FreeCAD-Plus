# SPDX-License-Identifier: LGPL-2.1-or-later
"""Solid Boolean semantics, output ownership, interaction and persistent lifecycle."""
import os
import unittest
from pathlib import Path
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore, QtTest
from freecad_plus import boolean, boolean_task, document, editing, planes


class TestBooleanFinish(unittest.TestCase):
    def material(self, alpha=.25):
        return App.Material(DiffuseColor=(.945, .937, .89), Transparency=alpha,
                            AmbientColor=(.12,.13,.14), SpecularColor=(.5,.4,.3),
                            EmissiveColor=(.01,.02,.03), Shininess=.6)

    def test_uniform_finish_follows_face_count_in_both_directions(self):
        from freecad_plus.appearance import FIELDS
        for old, new in [(37, 50), (37, 63), (63, 76), (76, 37)]:
            with self.subTest(old=old, new=new):
                values = [self.material() for _ in range(old)]
                result = boolean._resized_uniform_appearance(values, new)
                self.assertEqual(len(result), new)
                self.assertIsNot(result[0], result[1])
                for value in result:
                    for key in FIELDS:
                        self.assertEqual(getattr(value, key), getattr(values[0], key))

    def test_individual_face_finishes_are_not_flattened(self):
        values = [self.material(), self.material(.5)]
        self.assertIsNone(boolean._resized_uniform_appearance(values, 7))
        values[1] = self.material()
        values[1].DiffuseColor = (.1, .2, .3)
        self.assertIsNone(boolean._resized_uniform_appearance(values, 3))

    def test_union_creation_legacy_repair_and_explicit_finish(self):
        from types import SimpleNamespace
        from unittest.mock import patch

        def painted(shape, alpha):
            view = SimpleNamespace(PropertiesList=['ShapeAppearance'], ShapeAppearance=[self.material(alpha)])
            return SimpleNamespace(PropertiesList=[], Shape=shape, ViewObject=view)

        target = painted(Part.makeBox(6, 5, 3), .1)
        tool = painted(Part.makeCylinder(1, 3, App.Vector(3, 2, 2)), .6)
        feature = painted(Part.Shape(), .0)
        feature.Target = planes.links([(target, '')])
        feature.ProfileReferences = planes.links([(tool, '')])
        piece = target.Shape.fuse(tool.Shape).Solids[0]
        with patch.object(planes, 'shape', lambda owner, ref: ref[0].Shape):
            initial = boolean._result_finish(feature, piece, None, True)
            self.assertEqual({round(v.Transparency, 2) for v in initial}, {.1, .6})
            feature.Shape = piece
            feature.ViewObject.ShapeAppearance = [self.material(.1)] * len(piece.Faces)
            self.assertIsNone(boolean._result_finish(feature, piece, None, False))
            repaired = boolean._result_finish(feature, piece, None, True)
            self.assertEqual([v.Transparency for v in initial], [v.Transparency for v in repaired])
            feature.ViewObject.ShapeAppearance = [self.material(.4)] * len(piece.Faces)
            self.assertIsNone(boolean._result_finish(feature, piece, None, True))

    def test_no_change_for_native_single_material_or_matching_count(self):
        for values, count in [([], 6), ([self.material()], 6), ([self.material()]*6, 6)]:
            self.assertIsNone(boolean._resized_uniform_appearance(values, count))

    def test_union_keeps_trimmed_faces_and_tool_overrides_in_component_coordinates(self):
        from freecad_plus import appearance
        base = Part.makeBox(8, 6, 4)
        boss = Part.makeCylinder(1, 3, App.Vector(4, 3, 3))
        frame = App.Placement(App.Vector(6, -4, 12), App.Rotation(App.Vector(0, 1, 0), 38))
        for shape in (base, boss):
            shape.Placement = frame.multiply(shape.Placement)
        green = self.material(0.)
        green.DiffuseColor = (.1, .6, .3)
        silver = self.material(.1)
        top = self.material(.45)
        top.DiffuseColor = (.2, .2, .4)
        sources = [base, boss]
        finishes = [[green] * 6, [top if frame.inverse().multVec(f.CenterOfMass).z > 5.9
                                  else silver for f in boss.Faces]]
        result = base.fuse(boss).removeSplitter().Solids[0]
        actual = boolean._union_materials(result, sources, finishes)
        self.assertEqual(len(actual), len(result.Faces))
        for face, value in zip(result.Faces, actual):
            z = frame.inverse().multVec(face.CenterOfMass).z
            expected = top if z > 5.9 else silver if z > 4.1 else green
            self.assertIsNot(expected, value)
            for key in appearance.FIELDS:
                self.assertEqual(getattr(value, key), getattr(expected, key))

    def test_union_disconnected_pieces_and_refined_shared_planes(self):
        shapes = [Part.makeBox(n, 3, 2, App.Vector(x, 0, 0))
                  for x, n in [(0, 2), (2, 5), (12, 2)]]
        finishes = [[self.material(alpha)] * 6 for alpha in (.1, .2, .3)]
        pieces = shapes[0].multiFuse(shapes[1:]).removeSplitter().Solids
        self.assertEqual(len(pieces), 2)
        for piece in pieces:
            values = boolean._union_materials(piece, shapes, finishes)
            self.assertEqual(len(values), 6)
            for face, value in zip(piece.Faces, values):
                x = face.CenterOfMass.x
                self.assertAlmostEqual(value.Transparency, .3 if x > 10 else .1 if x < 1 else .2)

    def test_union_recompute_keeps_authored_faces_and_colors_added_geometry(self):
        base = Part.makeBox(7, 6, 3)
        boss = Part.makeCylinder(1, 2, App.Vector(3, 3, 3))
        old = [self.material(.5 if face.CenterOfMass.z < .1 else .1) for face in base.Faces]
        new = base.fuse(boss).Solids[0]
        values = boolean._union_materials(new, [base, boss],
                                          [[self.material(.1)] * 6, [self.material(.7)] * 3],
                                          (base, old))
        for face, value in zip(new.Faces, values):
            z = face.CenterOfMass.z
            self.assertAlmostEqual(value.Transparency, .5 if z < .1 else .7 if z > 3.1 else .1)


class TestBooleanWorkflow(unittest.TestCase):
    def setUp(self):
        if 'PLUS_TEST_DIR' not in os.environ: self.skipTest('Requires an isolated validation directory')
        self.old_docs = set(App.listDocuments()); self.doc = document.new_document('BooleanFixture')
        self.owner = document.validate(self.doc).Definitions[0]
        editing.edit((document.validate(self.doc).Group[0],)); self.task = None
        self.base = self.box(0); self.tool = self.box(5)
    def tearDown(self):
        if self.task and not self.task.closed: self.task.reject()
        Gui.Selection.clearSelection()
        for name in set(App.listDocuments())-self.old_docs: App.closeDocument(name)
    def box(self,x,length=10):
        body = self.owner.newObject('PartDesign::Body','Body')
        obj = body.newObject('PartDesign::Feature','Block'); obj.Shape = Part.makeBox(length,10,10,App.Vector(x,0,0))
        self.doc.recompute(); return obj
    def snapshot(self): return self.doc.UndoCount, [(o.Name,o.ID,o.Visibility) for o in self.doc.Objects]
    def save(self,kind='Union',refs=None,feature=None,**values):
        return boolean.save(self.doc,refs if refs is not None else [(self.tool,'')],{'target':(self.base,'')},dict(boolean.DEFAULTS,kind=kind,**values),feature)
    def show(self,feature=None,selection=()):
        Gui.Selection.clearSelection()
        for obj,sub in selection: Gui.Selection.addSelection(obj,sub)
        self.task = boolean_task.show(feature); self.task.render(); return self.task
    def test_all_native_operations_and_no_input_mutation(self):
        before = self.snapshot()
        for kind,volume in [('Union',1500),('Intersection',500),('Subtract',500)]:
            result,_,_ = boolean.evaluate(self.owner,[(self.tool,'')],{'target':(self.base,'')},dict(boolean.DEFAULTS,kind=kind))
            self.assertTrue(result.isValid()); self.assertAlmostEqual(result.Volume,volume)
        self.assertEqual(before,self.snapshot())
    def test_union_rejects_missing_material_even_when_total_volume_grows(self):
        from freecad_plus.extrusion import require_union_material

        # Both source boxes have volume 1000. A truncated union still has 1200.
        sources = [self.base.Shape, self.tool.Shape]
        truncated = Part.makeBox(12, 10, 10)
        self.assertGreater(truncated.Volume, max(s.Volume for s in sources))
        for order in (sources, sources[::-1]):
            with self.assertRaisesRegex(ValueError, 'removed material'):
                require_union_material(truncated, order, 'Union')

    def test_intersection_uses_every_tool_and_subtract_uses_all(self):
        third = self.box(8)
        result,_,_ = boolean.evaluate(self.owner,[(self.tool,''),(third,'')],{'target':(self.base,'')},dict(boolean.DEFAULTS,kind='Intersection'))
        self.assertAlmostEqual(result.Volume,200)
        self.tool.Shape = Part.makeBox(2,10,10,App.Vector(2,0,0)); third.Shape = Part.makeBox(2,10,10,App.Vector(6,0,0)); self.doc.recompute()
        result,_,_ = boolean.evaluate(self.owner,[(self.tool,''),(third,'')],{'target':(self.base,'')},dict(boolean.DEFAULTS,kind='Subtract'))
        self.assertAlmostEqual(result.Volume,600); self.assertEqual(len(result.Solids),3)
    def test_empty_contact_no_effect_and_invalid_tolerance_are_atomic(self):
        self.tool.Shape = Part.makeBox(10,10,10,App.Vector(10,0,0)); self.doc.recompute(); before = self.snapshot()
        for kind in ('Intersection','Subtract'):
            with self.assertRaises(ValueError): self.save(kind)
            self.assertEqual(before,self.snapshot())
        for tolerance in (-1,float('nan'),float('inf')):
            with self.assertRaises(ValueError): self.save(tolerance=tolerance)
        with self.assertRaises(ValueError): self.save(refs=[(self.base,'')])
        with self.assertRaises(ValueError): self.save(refs=[(self.tool,''),(self.tool,'')])
        self.tool.Shape = self.base.Shape.copy(); self.doc.recompute(); before=self.snapshot()
        with self.assertRaises(ValueError): self.save('Subtract')
        self.assertEqual(before,self.snapshot())
    def test_save_keep_tools_switch_and_undo(self):
        before=self.snapshot(); f=self.save(); fid=f.ID
        self.assertAlmostEqual(f.Shape.Volume,1500); self.assertFalse(self.base.Visibility); self.assertFalse(self.tool.Visibility)
        self.assertFalse(self.tool.getParentGeoFeatureGroup().Visibility)
        self.save('Intersection',feature=f,keep=True)
        self.assertEqual(f.ID,fid); self.assertAlmostEqual(f.Shape.Volume,500)
        self.assertTrue(self.tool.Visibility); self.assertTrue(self.tool.getParentGeoFeatureGroup().Visibility)
        self.doc.undo(); self.doc.recompute(); self.assertEqual(f.Boolean_kind,'Union'); self.assertFalse(self.tool.Visibility)
        self.doc.undo(); self.doc.recompute(); self.assertEqual([(o.Name,o.ID,o.Visibility) for o in self.doc.Objects],before[1])
        self.doc.redo(); self.doc.recompute(); self.assertEqual(self.doc.getObject(f.Name).ID,fid)
    def test_disjoint_union_and_split_subtract_outputs(self):
        self.tool.Shape = Part.makeBox(10,10,10,App.Vector(20,0,0)); self.doc.recompute()
        f=self.save(); parts=boolean.outputs(f)
        self.assertEqual(len(parts),2); self.assertEqual(len({p.getParentGeoFeatureGroup() for p in parts}),2)
        self.assertTrue(all(len(p.Shape.Solids)==1 for p in parts)); self.assertEqual(boolean.primary(parts[1]),f)
        ids=[p.ID for p in parts]
        self.save(feature=parts[1],keep=True); self.assertEqual([p.ID for p in boolean.outputs(f)],ids)
        self.tool.Shape=Part.makeBox(2,10,10,App.Vector(4,0,0));self.doc.recompute()
        self.save('Subtract',feature=f);self.assertEqual([p.ID for p in boolean.outputs(f)],ids)
        self.assertAlmostEqual(sum(p.Shape.Volume for p in boolean.outputs(f)),800)
    def test_output_count_edit_removes_only_unused_result(self):
        self.tool.Shape = Part.makeBox(10,10,10,App.Vector(20,0,0)); self.doc.recompute(); f=self.save()
        extra=boolean.outputs(f)[1]; extra_name=extra.Name; body_name=extra.getParentGeoFeatureGroup().Name
        self.tool.Shape = Part.makeBox(10,10,10,App.Vector(5,0,0)); self.doc.recompute()
        self.assertTrue(f.BooleanError); self.assertTrue(extra.Shape.isNull())
        self.save(feature=f); self.assertEqual(len(boolean.outputs(f)),1)
        self.assertIsNone(self.doc.getObject(extra_name)); self.assertIsNone(self.doc.getObject(body_name))
        self.doc.undo(); self.assertIsNotNone(self.doc.getObject(extra_name))
    def test_output_count_preserves_downstream_references(self):
        self.tool.Shape = Part.makeBox(10,10,10,App.Vector(20,0,0)); self.doc.recompute(); f=self.save()
        extra=boolean.outputs(f)[1]
        downstream=self.owner.newObject('Part::Feature','Dependent'); downstream.addProperty('App::PropertyLink','Source');downstream.Source=extra
        self.tool.Shape = Part.makeBox(10,10,10,App.Vector(5,0,0)); self.doc.recompute(); before=self.snapshot()
        with self.assertRaisesRegex(ValueError,'downstream'): self.save(feature=f)
        self.assertEqual(before,self.snapshot()); self.assertEqual(downstream.Source,extra)
    def test_recompute_and_downstream_feature(self):
        f=self.save('Subtract'); body=f.getParentGeoFeatureGroup()
        fillet=body.newObject('PartDesign::Fillet','Downstream');fillet.Base=(f,['Edge1']);fillet.Radius=.5;self.doc.recompute()
        self.assertTrue(fillet.Shape.isValid()); self.assertFalse(fillet.Shape.isNull())
        self.tool.Shape=Part.makeBox(10,10,10,App.Vector(6,0,0));self.doc.recompute()
        self.assertAlmostEqual(f.Shape.Volume,600); self.assertFalse(fillet.Shape.isNull()); self.assertTrue(fillet.Shape.isValid())
    def test_transformed_body_placement(self):
        frame=App.Placement(App.Vector(13,22,4),App.Rotation(App.Vector(0,0,1),31))
        for obj in (self.base,self.tool):obj.getParentGeoFeatureGroup().Placement=frame
        self.doc.recompute(); expected=planes.shape(self.owner,(self.base,'')).cut(planes.shape(self.owner,(self.tool,'')))
        f=self.save('Subtract'); actual=planes.shape(self.owner,(f,''))
        self.assertAlmostEqual(actual.Volume,expected.Volume);self.assertLess((actual.Solids[0].CenterOfMass-expected.Solids[0].CenterOfMass).Length,1e-7)
    def test_reopen_and_secondary_editor_cancel(self):
        self.tool.Shape=Part.makeBox(10,10,10,App.Vector(20,0,0));self.doc.recompute();f=self.save(tolerance=.000000123)
        filename=Path(os.environ['PLUS_TEST_DIR'])/'boolean.cadprt';document.save_document(self.doc,filename)
        name=f.Name;fid=f.ID;App.closeDocument(self.doc.Name);self.doc=document.open_document(filename)
        self.owner=document.validate(self.doc).Definitions[0];editing.edit((document.validate(self.doc).Group[0],));f=self.doc.getObject(name)
        f.touch();self.doc.recompute();self.assertEqual(f.ID,fid);self.assertAlmostEqual(f.Boolean_tolerance,.000000123,places=12)
        before=self.snapshot();task=self.show(boolean.outputs(f)[1]);self.assertEqual(task.feature,f);task.reject();self.assertEqual(before,self.snapshot())
    def test_ordered_preselection_face_promotion_and_no_active_body(self):
        Gui.activeDocument().activeView().setActiveObject('pdbody',self.tool.getParentGeoFeatureGroup())
        task=self.show(selection=[(self.base,'Face1'),(self.tool,'Edge2')])
        self.assertEqual(task.links,{'target':(self.base,'')});self.assertEqual(task.refs,[(self.tool,'')]);self.assertTrue(task.valid)
        task.reject(); task=self.show();self.assertFalse(task.links);self.assertFalse(task.refs)
        task.addSelection(self.doc.Name,self.base.Name,'Face1');task.addSelection(self.doc.Name,self.tool.Name,'Edge2')
        task.render()  # Shared collectors debounce geometry evaluation.
        self.assertTrue(task.valid);self.assertEqual(task.links['target'][0],self.base)
    def test_collector_shift_clear_and_swap_selected_only(self):
        from freecad_plus.selection_list import pick_intent
        third=self.box(8);task=self.show(selection=[(self.base,''),(self.tool,''),(third,'')]);task.automatic.setChecked(False)
        with pick_intent(True):task.addSelection(self.doc.Name,self.tool.Name,'Face2')
        self.assertEqual(task.refs,[(third,'')]);task.addSelection(self.doc.Name,self.tool.Name,'Edge1')
        task.profiles.clearSelection();task.swap_tool();self.assertEqual(task.links['target'][0],self.base)
        task.profiles.setCurrentRow(1);task.swap_tool();self.assertEqual(task.links['target'][0],self.tool);self.assertEqual(task.refs[0][0],third)
        QtTest.QTest.keyClick(task.profiles,QtCore.Qt.Key_Delete);self.assertEqual(task.refs,[(third,'')])
        task.clear_profile();self.assertFalse(task.refs);self.assertEqual(task.links['target'][0],self.tool)
    def test_manual_preview_rejects_stale_result_and_cancel_restores(self):
        before=self.snapshot();task=self.show(selection=[(self.base,''),(self.tool,'')]);self.assertTrue(task.valid)
        task.automatic.setChecked(False);task.kinds['Subtract'].click();task.refs=[];task.refresh_fields();task.changed()
        self.assertFalse(task.accept());self.assertFalse(task.closed);task.reject();self.assertEqual(before,self.snapshot())

    def test_add_target_uses_shared_yellow_independent_of_selection_preference(self):
        prefs=App.ParamGet('User parameter:BaseApp/Preferences/View');old=prefs.GetUnsigned('SelectionColor',0x1CAD1CFF)
        try:
            prefs.SetUnsigned('SelectionColor',0x1122CCFF)
            task=self.show(selection=[(self.base,''),(self.tool,'')]);task.display.setCurrentText('Overlay');task.render()
            material=task.backend.geometry.getChild(0).getChild(1).getChild(0)
            actual=tuple(material.diffuseColor[0].getValue())
            for a,b in zip(actual,(1.,.82,.08)):self.assertAlmostEqual(a,b,places=6)
            # Persistent selection must not obscure the prescribed dark boundary colors.
            for index,expected in ((0,(.06,.3,.12)),(1,(.4,.328,.032))):
                material=task.backend.inputs.getChild(index).getChild(1).getChild(2)
                for a,b in zip(material.diffuseColor[0].getValue(),expected):self.assertAlmostEqual(a,b,places=6)
            task.display.setCurrentIndex(1)
            self.assertEqual(task.input_color(task.links['target']),(1,.6,.08))
        finally:prefs.SetUnsigned('SelectionColor',old)
    def test_foreign_sheet_and_later_history_inputs_rejected(self):
        sheet=self.owner.newObject('Part::Feature','Sheet');sheet.Shape=Part.makePlane(10,10);self.doc.recompute()
        with self.assertRaises(ValueError):boolean.source(self.owner,(sheet,'Face1'))
        f=self.save();later=self.box(2)
        with self.assertRaises(ValueError):self.save(refs=[(later,'')],feature=f)
        from freecad_plus import hierarchy
        foreign=hierarchy.create_definition(self.doc,'Other');obj=foreign.newObject('Part::Feature','Foreign');obj.Shape=Part.makeBox(1,1,1);self.doc.recompute()
        with self.assertRaises(ValueError):boolean.source(self.owner,(obj,''))
    def test_matching_native_commands_open_combined_task(self):
        from freecad_plus import extrude_task
        for command,kind in [('Part_Fuse','Union'),('Part_Cut','Subtract'),('Part_Common','Intersection'),('Part_Boolean','Union'),('PartDesign_Boolean','Union'),('FreeCADPlus_Boolean','Union')]:
            Gui.Selection.clearSelection();Gui.runCommand(command);self.task=extrude_task._active
            self.assertIsInstance(self.task,boolean_task.BooleanTask);self.assertEqual(self.task.settings()['kind'],kind);self.task.reject()

    def test_tolerance_units_formula_and_invalid_draft(self):
        from freecad_plus import variables, dimension_actions
        draft=variables.Draft(self.doc,self.owner);draft.add('Tolerance','0.000001 mm');draft.apply()
        task=self.show(selection=[(self.base,''),(self.tool,'')]);field=task.tolerance;dimension_actions.attach(field)
        editor=field._formula_controller;editor.formula.setPlainText('Tolerance + 0.000000123 mm')
        self.assertTrue(editor.commit());task.commit_numbers();self.assertTrue(task.accept());f=task.result
        self.assertAlmostEqual(f.Boolean_tolerance,.000001123,places=12);self.assertIn('Boolean_tolerance',dict(f.ExpressionEngine))
        draft=variables.Draft(self.doc,self.owner);draft.rows[0]['value']='0.000002 mm';draft.apply();self.doc.recompute()
        self.assertAlmostEqual(f.Boolean_tolerance,.000002123,places=12);self.assertFalse(f.BooleanError)
        task=self.show(f);dimension_actions.attach(task.tolerance);editor=task.tolerance._formula_controller
        editor.formula.setPlainText('0.000001 in');self.assertTrue(editor.commit());task.commit_numbers();self.assertTrue(task.accept())
        self.assertAlmostEqual(f.Boolean_tolerance,.000001*25.4,places=12)
        task=self.show(f);self.assertEqual(task.tolerance._unit,'in');dimension_actions.attach(task.tolerance)
        task.tolerance._formula_controller.formula.setPlainText('MissingValue +')
        self.assertFalse(task.accept());task.reject();self.assertAlmostEqual(f.Boolean_tolerance,.000001*25.4,places=12)

    def test_imported_owner_and_recompute_outside_its_edit_context(self):
        from freecad_plus import external,hierarchy
        source=self.doc;owner=self.owner;base=self.base;tool=self.tool;owner.Label='Imported Boolean component'
        filename=Path(os.environ['PLUS_TEST_DIR'])/'BooleanSource.cadprt';document.save_document(source,filename)
        host=document.new_document('BooleanHost');host_owner=document.validate(host).Definitions[0]
        document.save_document(host,Path(os.environ['PLUS_TEST_DIR'])/'BooleanHost.cadprt')
        external.import_file(host,source);link=hierarchy.add_instance(host_owner,owner)
        editing.edit((document.validate(host).Group[0],link))
        f=boolean.save(host,[(tool,'')],{'target':(base,'')},dict(boolean.DEFAULTS,kind='Subtract'))
        self.assertEqual(f.Document,source);self.assertEqual(boolean.owner(f),owner)
        editing.edit((document.validate(host).Group[0],));tool.Shape=Part.makeBox(10,10,10,App.Vector(6,0,0));source.recompute()
        self.assertFalse(f.BooleanError);self.assertAlmostEqual(f.Shape.Volume,600)

    def test_ineffective_extra_tool_does_not_change_subtract_semantics(self):
        remote=self.box(50);f=self.save('Subtract',refs=[(self.tool,''),(remote,'')],keep=True)
        self.assertAlmostEqual(f.Shape.Volume,500);self.assertTrue(self.tool.Visibility);self.assertTrue(remote.Visibility)

    def test_retarget_restores_released_source_and_preserves_identity(self):
        other=self.box(8);f=self.save('Intersection');identity=f.ID
        boolean.save(self.doc,[(other,'')],{'target':(self.base,'')},dict(boolean.DEFAULTS,kind='Intersection'),f)
        self.assertEqual(f.ID,identity);self.assertTrue(self.tool.Visibility);self.assertFalse(other.Visibility)
        self.assertAlmostEqual(f.Shape.Volume,200)

    def test_released_tool_stays_hidden_when_another_boolean_consumes_it(self):
        other=self.box(8);f=self.save('Intersection')
        second=boolean.save(self.doc,[(self.tool,'')],{'target':(other,'')},dict(boolean.DEFAULTS,kind='Intersection'))
        boolean.save(self.doc,[(other,'')],{'target':(self.base,'')},dict(boolean.DEFAULTS,kind='Intersection'),f)
        self.assertFalse(self.tool.Visibility);self.assertFalse(self.tool.getParentGeoFeatureGroup().Visibility)
        self.assertFalse(second.BooleanError)

    def test_plus_classic_and_ordinary_task_cards(self):
        from TestTaskEntryWorkflows import action_boxes,settle
        prefs=App.ParamGet('User parameter:BaseApp/Preferences/General');old=prefs.GetInt('TaskPanelUIMode',0)
        try:
            for mode in (0,1):
                prefs.SetInt('TaskPanelUIMode',mode);Gui.Selection.clearSelection();Gui.Selection.addSelection(self.base.getParentGeoFeatureGroup());settle()
                labels=[label for _,items in action_boxes() for label in items]
                self.assertIn('Boolean' if mode==0 else 'Boolean Operation',labels)
                self.assertNotIn('Boolean Operation' if mode==0 else 'Boolean',labels)
            legacy=App.newDocument('LegacyBooleanCards');body=legacy.addObject('PartDesign::Body','Body');body.newObject('PartDesign::AdditiveBox','Box');legacy.recompute()
            prefs.SetInt('TaskPanelUIMode',0);Gui.Selection.clearSelection();Gui.Selection.addSelection(body);settle()
            labels=[label for _,items in action_boxes() for label in items];self.assertIn('Boolean Operation',labels);self.assertNotIn('Boolean',labels)
        finally:prefs.SetInt('TaskPanelUIMode',old)
