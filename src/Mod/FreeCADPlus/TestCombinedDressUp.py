# SPDX-License-Identifier: LGPL-2.1-or-later
"""Combined dress-up geometry, precision, selection and persistent lifecycle."""
import os,unittest
from pathlib import Path
import FreeCAD as App,FreeCADGui as Gui,Part
from PySide6 import QtCore,QtWidgets,QtTest
from freecad_plus import document,editing,modeling,dressup,dressup_task,planes

class TestCombinedDressUp(unittest.TestCase):
    def setUp(self):
        if 'PLUS_TEST_DIR' not in os.environ:self.skipTest('Needs isolated validation directory')
        self.old_docs=set(App.listDocuments());self.doc=document.new_document('DressUpFixture');self.owner=document.validate(self.doc).Definitions[0]
        editing.edit((document.validate(self.doc).Group[0],));self.task=None;self.base=self.block()
    def tearDown(self):
        if self.task and not self.task.closed:self.task.reject()
        Gui.Selection.clearSelection()
        for name in set(App.listDocuments())-self.old_docs:App.closeDocument(name)
    def block(self,offset=0):
        body=self.owner.newObject('PartDesign::Body','Body');f=body.newObject('PartDesign::Feature','Block')
        f.Shape=Part.makeBox(20,16,12,App.Vector(offset,0,0));self.doc.recompute();return f
    def snap(self):return self.doc.UndoCount,[(o.Name,o.ID,getattr(o,'Visibility',None)) for o in self.doc.Objects]
    def show(self,sub='Edge1',which='Fillet',obj=None):
        Gui.Selection.clearSelection()
        if sub is not None:Gui.Selection.addSelection(obj or self.base,sub)
        self.task=dressup_task.show(which=which);self.task.render();return self.task
    def save(self,**values):return dressup.save(self.doc,[(self.base,'Edge1')],{'target':(self.base,'')},dict(dressup.DEFAULTS,**values))
    def test_native_modes_faces_all_edges_and_flip(self):
        before=self.snap()
        for kind in dressup.KINDS:
            for mode in dressup.CHAMFERS if kind=='Chamfer' else [dressup.CHAMFERS[0]]:
                for flip in (False,True):
                    for sub,all_edges in [('Edge1',False),('Face1',False),('',True)]:
                        with self.subTest(kind=kind,mode=mode,flip=flip,sub=sub):
                            shape,_,_=dressup.evaluate(self.owner,[(self.base,sub)] if sub else [],{'target':(self.base,'')},dict(dressup.DEFAULTS,kind=kind,chamfer=mode,flip=flip,all_edges=all_edges))
                            self.assertTrue(shape.isValid());self.assertEqual(len(shape.Solids),1);self.assertLess(shape.Volume,self.base.Shape.Volume)
        self.assertEqual(before,self.snap())
    def test_invalid_geometry_and_mixed_inputs_atomic(self):
        other=self.block(40);before=self.snap()
        for values in (dict(radius=0),dict(radius=100),dict(radius=float('nan')),dict(kind='Chamfer',distance=100),dict(kind='Chamfer',chamfer=dressup.CHAMFERS[2],angle=180)):
            with self.assertRaises(ValueError):self.save(**values)
            self.assertEqual(before,self.snap())
        with self.assertRaises(ValueError):dressup.save(self.doc,[(self.base,'Edge1'),(other,'Edge1')],{},dressup.DEFAULTS)
        sheet=self.owner.newObject('Part::Feature','Sheet');sheet.Shape=Part.makePlane(10,10);self.doc.recompute()
        with self.assertRaises(ValueError):dressup.evaluate(self.owner,[(sheet,'Edge1')],{},dressup.DEFAULTS)
    def test_empty_whole_solid_sole_and_ambiguous_entry(self):
        for sub in (None,''):
            task=self.show(sub);self.assertEqual(task.links['target'][0],self.base);self.assertFalse(task.refs);self.assertFalse(task.all_edges.isChecked());self.assertFalse(task.valid);task.reject()
        other=self.block(40);Gui.activeDocument().activeView().setActiveObject('pdbody',other.getParentGeoFeatureGroup())
        task=self.show(None);self.assertFalse(task.links);task.addSelection(self.doc.Name,self.base.Name,'Edge1');task.render();self.assertTrue(task.valid)
        self.assertEqual(task.links['target'][0],self.base);task.addSelection(self.doc.Name,other.Name,'Edge1');self.assertEqual(task.refs,[(self.base,'Edge1')])
        task.clear_profile();self.assertFalse(task.links);task.addSelection(self.doc.Name,other.Name,'Face1');task.render();self.assertEqual(task.refs,[(other,'Face1')]);self.assertTrue(task.valid)
    def test_list_remove_all_edges_and_drafts(self):
        task=self.show();task.automatic.setChecked(False)
        task.addSelection(self.doc.Name,self.base.Name,'Edge2');manual=list(task.refs)
        task.all_edges.setChecked(True);self.assertFalse(task.profiles.isEnabled());self.assertEqual(task.refs,manual)
        task.all_edges.setChecked(False);self.assertEqual(task.refs,manual)
        task.profiles.item(0).setSelected(True);QtTest.QTest.keyClick(task.profiles,QtCore.Qt.Key_Delete);self.assertNotIn(manual[0],task.refs)
        task.dimensions['radius'].setValue(2.123456789);task.commit_numbers()
        task.kinds['Chamfer'].click();task.chamfer.setCurrentIndex(1);self.assertFalse(task.rows['distance2'].isHidden());self.assertFalse(task.flip.isHidden())
        task.kinds['Fillet'].click();self.assertAlmostEqual(task.dimensions['radius'].value(),2.123456789,places=12)
        task.all_edges.setChecked(True);task.clear_profile();self.assertFalse(task.all_edges.isChecked());self.assertFalse(task.refs);self.assertFalse(task.links)
    def test_shift_and_connected_selection(self):
        from freecad_plus import curve_selection,selection_toolbar
        from freecad_plus.selection_list import pick_intent
        old=curve_selection.intent();curve_selection.apply(True);task=self.show('')
        try:
            selection_toolbar.preferences().SetString('CurveIntent','Connected Curves')
            for remove,expected in [(False,12),(False,12),(True,0),(True,0)]:
                curve_selection._controller.picking=True
                with pick_intent(remove):Gui.Selection.addSelection(self.base,'Edge1')
                curve_selection._controller.end_pick();QtTest.QTest.qWait(100)
                self.assertEqual(len(task.refs),expected)
            self.assertFalse(curve_selection._controller.pending)
        finally:selection_toolbar.preferences().SetString('CurveIntent',old)
    def test_preference_decimals_all_fields_and_extra_precision(self):
        from freecad_plus import dimension_actions
        prefs=App.ParamGet('User parameter:BaseApp/Preferences/Units');old=prefs.GetInt('Decimals',2)
        try:
            for places in (2,4):
                prefs.SetInt('Decimals',places);task=self.show();task.automatic.setChecked(False)
                for key,text in [('radius','2.123456789 mm'),('distance','2.234567891 mm'),('distance2','3.345678912 mm'),('angle','45.456789123 deg')]:
                    task.kinds['Fillet' if key=='radius' else 'Chamfer'].click();task.chamfer.setCurrentIndex(2 if key=='angle' else 1)
                    field=task.dimensions[key];dimension_actions.attach(field);editor=field._formula_controller
                    self.assertEqual(editor.formula.toPlainText(),f'{dressup.DEFAULTS[key]:.{places}f} '+('deg' if key=='angle' else 'mm'))
                    editor.formula.setPlainText(text);self.assertTrue(editor.commit());task.commit_numbers()
                    self.assertAlmostEqual(field.value(),float(text.split()[0]),places=11)
                self.assertTrue(task.accept());f=task.result
                self.assertAlmostEqual(f.DressUp_radius,2.123456789,places=12);self.assertAlmostEqual(f.DressUp_angle,45.456789123,places=11)
                self.task=dressup_task.show(f);self.assertAlmostEqual(self.task.dimensions['distance2'].value(),3.345678912,places=12);self.task.reject()
                # Restore the source for the next independent creation.
                self.doc.undo();self.doc.recompute()
        finally:prefs.SetInt('Decimals',old)
    def test_invalid_manual_preview_cannot_accept_stale_result(self):
        task=self.show();self.assertTrue(task.valid);before=self.snap();task.automatic.setChecked(False)
        task.dimensions['radius'].setValue(100);task.commit_numbers();self.assertFalse(task.valid);self.assertIsNone(task.result_shape)
        self.assertFalse(task.accept());self.assertEqual(before,self.snap())
        task.dimensions['radius'].setValue(1);task.commit_numbers();self.assertTrue(task.accept())
    def test_cancel_restores_visibility_and_transparency(self):
        self.base.Visibility=False;self.base.ViewObject.Transparency=27;before=self.snap();task=self.show()
        task.all_edges.setChecked(True);task.render();task.reject();self.assertEqual(before,self.snap());self.assertEqual(self.base.ViewObject.Transparency,27)
    def test_save_switch_identity_undo_redo_reopen(self):
        f=self.save();name=f.Name;identity=f.ID;body=f.getParentGeoFeatureGroup();volume=f.Shape.Volume
        dressup.save(self.doc,[(self.base,'Edge1')],{'target':(self.base,'')},dict(dressup.DEFAULTS,kind='Chamfer'),f)
        self.assertEqual(f.ID,identity);self.assertEqual(f.getParentGeoFeatureGroup(),body);self.assertNotAlmostEqual(f.Shape.Volume,volume)
        self.doc.undo();self.doc.recompute();self.assertEqual(f.DressUp_kind,'Fillet');self.doc.redo();self.doc.recompute();self.assertEqual(f.DressUp_kind,'Chamfer')
        path=Path(os.environ['PLUS_TEST_DIR'])/'DressUp.cadprt';document.save_document(self.doc,path);App.closeDocument(self.doc.Name)
        self.doc=App.openDocument(str(path));f=self.doc.getObject(name);f.touch();self.doc.recompute();self.assertTrue(f.Shape.isValid());self.assertFalse(f.DressUpError)
    def test_source_recompute_and_downstream_identity(self):
        f=self.save();edge=next('Edge'+str(i+1) for i,e in enumerate(f.Shape.Edges) if abs(e.CenterOfMass.x-20)<1e-7 and abs(e.CenterOfMass.y-16)<1e-7 and abs(e.Length-12)<1e-7)
        down=f.getParentGeoFeatureGroup().newObject('PartDesign::Fillet','NativeDownstream');down.Base=(f,[edge]);down.Radius=.2;self.doc.recompute()
        self.assertTrue(down.Shape.isValid());identity=f.ID
        self.base.Shape=Part.makeBox(22,16,12);self.doc.recompute();self.assertTrue(f.Shape.isValid());self.assertTrue(down.Shape.isValid())
        dressup.save(self.doc,[(self.base,'Edge1')],{'target':(self.base,'')},dict(dressup.DEFAULTS,radius=1.5),f)
        self.assertEqual(down.Base[0],f);self.assertEqual(f.ID,identity);self.assertTrue(down.Shape.isValid())
        with self.assertRaises(ValueError):dressup.save(self.doc,[(down,'Edge1')],{'target':(down,'')},dressup.DEFAULTS,f)
    def test_transformed_body_and_external_owner(self):
        body=self.base.getParentGeoFeatureGroup();body.Placement=App.Placement(App.Vector(5,8,3),App.Rotation(App.Vector(0,0,1),25));self.doc.recompute()
        expected=dressup.evaluate(self.owner,[(self.base,'Edge1')],{},dressup.DEFAULTS)[0];f=self.save();actual=planes.shape(self.owner,(f,''))
        self.assertLess((expected.Solids[0].CenterOfMass-actual.Solids[0].CenterOfMass).Length,1e-6,
                        str((expected.Placement,expected.Solids[0].CenterOfMass,actual.Placement,actual.Solids[0].CenterOfMass,f.Placement,self.base.Placement)))
        from freecad_plus import external
        out=Path(os.environ['PLUS_TEST_DIR']);document.save_document(self.doc,out/'Host.cadprt')
        source=document.new_document('DressUpSource');self.owner=document.validate(source).Definitions[0];self.owner.Label='Imported block'
        document.save_document(source,out/'Source.cadprt');external.import_file(self.doc,source);App.setActiveDocument(self.doc.Name);editing.edit_unused(self.doc,self.owner)
        self.base=self.block();source.recompute();f=self.save();self.assertEqual(f.Document,source);editing.edit_file(self.doc)
        f.DressUp_radius=1.123456789;source.recompute();self.assertTrue(f.Shape.isValid());self.assertFalse(f.DressUpError)
    def test_native_dispatch_and_legacy_edit(self):
        from freecad_plus import extrude_task
        for command,kind in [('FreeCADPlus_FilletChamfer','Fillet'),('PartDesign_Fillet','Fillet'),('PartDesign_Chamfer','Chamfer')]:
            Gui.Selection.clearSelection();Gui.Selection.addSelection(self.base,'Edge1');Gui.runCommand(command)
            self.task=extrude_task._active;self.assertIsInstance(self.task,dressup_task.DressUpTask);self.assertEqual(self.task.settings()['kind'],kind);self.task.reject()
        native=self.base.getParentGeoFeatureGroup().newObject('PartDesign::Fillet','Native');native.Base=(self.base,['Edge1']);native.Radius=1;self.doc.recompute()
        Gui.activeDocument().setEdit(native.Name);self.assertIsNotNone(Gui.activeDocument().getInEdit());Gui.activeDocument().resetEdit();Gui.Control.closeDialog()
    def test_retarget_keeps_identity_and_other_solid(self):
        other=self.block(40);f=self.save();identity=f.ID;old_body=f.getParentGeoFeatureGroup()
        task=self.task=dressup_task.show(f);task.clear_profile();task.addSelection(self.doc.Name,other.Name,'Edge1');self.assertTrue(task.accept())
        self.assertEqual(task.result.ID,identity);self.assertEqual(f.getParentGeoFeatureGroup(),other.getParentGeoFeatureGroup())
        self.assertEqual(old_body.Tip,self.base);self.assertTrue(self.base.Visibility);self.assertTrue(f.Shape.isValid())
    def test_units_formula_dependencies_and_invalid_expression(self):
        from freecad_plus import variables,dimension_actions
        draft=variables.Draft(self.doc,self.owner);draft.add('EdgeRadius','1 mm');draft.apply()
        task=self.show();field=task.dimensions['radius'];dimension_actions.attach(field);editor=field._formula_controller
        editor.formula.setPlainText('EdgeRadius + 0.123456789 mm');self.assertTrue(editor.commit());task.commit_numbers();self.assertTrue(task.accept());f=task.result
        self.assertAlmostEqual(f.DressUp_radius,1.123456789,places=12);self.assertIn('DressUp_radius',dict(f.ExpressionEngine))
        draft=variables.Draft(self.doc,self.owner);draft.rows[0]['value']='2 mm';draft.apply();self.doc.recompute()
        self.assertAlmostEqual(f.DressUp_radius,2.123456789,places=12);self.assertTrue(f.Shape.isValid())
        task=self.task=dressup_task.show(f);field=task.dimensions['radius'];dimension_actions.attach(field);editor=field._formula_controller
        editor.formula.setPlainText('0.123456789 in');self.assertTrue(editor.commit());task.commit_numbers();self.assertTrue(task.accept())
        self.assertAlmostEqual(f.DressUp_radius,.123456789*25.4,places=11)
        task=self.task=dressup_task.show(f);self.assertEqual(task.dimensions['radius']._unit,'in')
        field=task.dimensions['radius'];dimension_actions.attach(field);editor=field._formula_controller;editor.formula.setPlainText('MissingRadius +')
        self.assertFalse(task.accept());task.reject();self.assertAlmostEqual(f.DressUp_radius,.123456789*25.4,places=11)
    def test_plus_and_classic_task_cards(self):
        from TestTaskEntryWorkflows import action_boxes,settle
        Gui.activateWorkbench('PartDesignWorkbench');prefs=App.ParamGet('User parameter:BaseApp/Preferences/General');old=prefs.GetInt('TaskPanelUIMode',0)
        try:
            for mode in (0,1):
                prefs.SetInt('TaskPanelUIMode',mode);Gui.Selection.clearSelection();Gui.Selection.addSelection(self.base,'Edge1');settle()
                labels=[label for _,items in action_boxes() for label in items]
                if mode==0:self.assertEqual(sum('Fillet' in name and 'Chamfer' in name for name in labels),1);self.assertNotIn('Fillet',labels);self.assertNotIn('Chamfer',labels)
                else:self.assertIn('Fillet',labels);self.assertIn('Chamfer',labels)
            legacy=App.newDocument('LegacyCards');body=legacy.addObject('PartDesign::Body','Body');box=body.newObject('PartDesign::AdditiveBox','Box');legacy.recompute()
            prefs.SetInt('TaskPanelUIMode',0);Gui.Selection.clearSelection();Gui.Selection.addSelection(box,'Edge1');settle()
            labels=[label for _,items in action_boxes() for label in items]
            self.assertIn('Fillet',labels);self.assertIn('Chamfer',labels);self.assertFalse(any('Fillet' in name and 'Chamfer' in name for name in labels))
            App.closeDocument(legacy.Name)
        finally:prefs.SetInt('TaskPanelUIMode',old)

def suite():return unittest.defaultTestLoader.loadTestsFromTestCase(TestCombinedDressUp)
