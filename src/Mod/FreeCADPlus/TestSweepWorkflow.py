# SPDX-License-Identifier: LGPL-2.1-or-later
"""Combined Sweep geometry, collectors, saved references and task entry acceptance."""
import math
import unittest
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtTest, QtWidgets
from freecad_plus import document, editing, extrude_task, modeling, planes, sweep, sweep_task
from freecad_plus.selection_list import pick_intent
from TestLoftWorkflow import TestLoftWorkflow


class TestSweepWorkflow(unittest.TestCase):
    setUp = TestLoftWorkflow.setUp
    tearDown = TestLoftWorkflow.tearDown
    snapshot = TestLoftWorkflow.snapshot
    sections = TestLoftWorkflow.sections
    solid = TestLoftWorkflow.solid

    def path(self, points=None, name='Path'):
        points = points or [(0,0,0),(0,0,20)]
        obj = self.owner.newObject('Part::Feature', name)
        obj.Shape = Part.makePolygon([App.Vector(*p) for p in points]);self.doc.recompute()
        return obj

    def inputs(self, sheet=False, holes=False):
        refs = self.sections(sheet, holes);path = self.path();links = {}
        sweep.set_path(links, [(path,'')])
        return refs, links

    def test_station_panel_add_remove_preview_edit_and_cancel(self):
        refs, links = self.inputs(sheet=True)
        task = sweep_task.show()
        task.outputs['Sheet'].click()
        task.refs, task.links = refs[:1], links.copy()
        task.refresh_fields()
        self.assertFalse(task.twist_enabled.isChecked())
        task.twist_enabled.click()
        self.assertEqual(task.twist_table.rowCount(), 2)
        task.twist_table.cellWidget(1, 1).setValue(90)
        task.twist_buttons[0].click()
        self.assertEqual(task.table_values(), [[0, 0], [10, 45], [20, 90]])
        task.twist_buttons[1].click()
        self.assertEqual(task.table_values(), [[0, 0], [20, 90]])
        task.render()
        self.assertTrue(task.valid, task.status.text())
        self.assertTrue(task.accept())
        feature = task.result
        task = editing.edit_feature(self.doc, feature)
        self.assertTrue(task.twist_enabled.isChecked())
        self.assertEqual(task.table_values(), [[0, 0], [20, 90]])
        task.twist_table.cellWidget(1, 0).setValue(24)
        task.render()
        self.assertFalse(task.valid)
        task.reject()
        self.assertTrue(feature.Shape.isValid())

    def test_twist_follows_arc_length_on_bends(self):
        refs, links = self.inputs(sheet=True)
        path = links['path:0'][0]
        radius = 20
        arc = Part.Arc(App.Vector(), App.Vector(20-10*math.sqrt(2), 0, 10*math.sqrt(2)),
                       App.Vector(20, 0, 20)).toShape()
        path.Shape = arc
        self.doc.recompute()
        import json
        angle = math.pi / 6
        stations = [[0, 0], [radius * angle, 90], [arc.Length, 90]]
        settings = dict(sweep.DEFAULTS, output='Sheet', twist=json.dumps(stations))
        shape, _, _ = sweep.evaluate(self.owner, refs[:1], links, settings)
        self.assertTrue(shape.isValid())
        point = App.Vector(radius*(1-math.cos(angle)), 4, radius*math.sin(angle))
        self.assertLess(Part.Vertex(point).distToShape(shape)[0], 1e-5)
        self.assertLess(Part.Vertex(App.Vector(20, 4, 20)).distToShape(shape)[0], 1e-5)

    def test_twist_uses_distances_on_the_path_and_preserves_input(self):
        from freecad_plus import section_twist
        import json
        refs, links = self.inputs(sheet=True)
        angles = json.dumps([[0, 0], [5, 45], [20, 90]])
        settings = dict(sweep.DEFAULTS, output='Sheet', twist=angles)
        tool, _, _ = sweep.evaluate(self.owner, refs[:1], links, settings)
        self.assertTrue(tool.isValid())
        self.assertLess(Part.Vertex(App.Vector(0, 4, 20)).distToShape(tool)[0], 1e-5)
        mid = App.Vector(2**1.5, 2**1.5, 5)
        self.assertLess(Part.Vertex(mid).distToShape(tool)[0], 1e-5)
        self.assertAlmostEqual(refs[0][0].Shape.BoundBox.XLength, 4)
        saved = sweep.save(self.doc, refs[:1], links, settings)
        self.assertEqual(sweep.settings(saved)['twist'], angles)
        with self.assertRaisesRegex(ValueError, 'unique'):
            section_twist.stations('[[3,0],[3,15]]', 20)
        with self.assertRaisesRegex(ValueError, 'between'):
            section_twist.stations('[[30,90]]', 20)

    def test_solid_holes_and_read_only_evaluation(self):
        for holes in (False, True):
            refs, links = self.inputs(holes=holes);before = self.snapshot()
            result, tool, _ = sweep.evaluate(self.owner, refs[:1], links, sweep.DEFAULTS)
            self.assertTrue(result.isValid());self.assertEqual(len(result.Solids),1)
            self.assertAlmostEqual(result.Volume, math.pi*(12 if holes else 16)*20, places=4)
            self.assertTrue(tool.isValid());self.assertEqual(before,self.snapshot())

    def test_open_closed_sheet_and_solid_rejection(self):
        for opened in (True,False):
            refs, links = self.inputs(sheet=opened)
            shape,_,_=sweep.evaluate(self.owner,refs[:1],links,dict(sweep.DEFAULTS,output='Sheet',operation='Subtract'))
            self.assertTrue(shape.isValid());self.assertFalse(shape.Solids)
            self.assertAlmostEqual(shape.Area,80 if opened else 160*math.pi,places=4)
            if opened:
                with self.assertRaisesRegex(ValueError,'closed'):sweep.save(self.doc,refs[:1],links,sweep.DEFAULTS)

    def test_multisection_and_all_orientations(self):
        for opened in (False,True):
            refs,links=self.inputs(sheet=opened)
            aux=self.path([(8,0,0),(8,0,20)],'Auxiliary');sweep.set_path(links,[(aux,'')],'auxiliary')
            for orientation in sweep.ORIENTATIONS:
                for multi in (False,True):
                    with self.subTest(opened=opened,orientation=orientation,multi=multi):
                        shape,_,_=sweep.evaluate(self.owner,refs if multi else refs[:1],links,
                            dict(sweep.DEFAULTS,output='Sheet' if opened else 'Solid',orientation=orientation,
                                 profile_mode='Multisection' if multi else 'Constant'))
                        self.assertTrue(shape.isValid());self.assertEqual(len(shape.Solids),0 if opened else 1)

    def test_corner_modes(self):
        for opened in (False,True):
            refs=self.sections(sheet=opened);path=self.path([(0,0,0),(0,0,15),(10,0,25)])
            for transition in sweep.TRANSITIONS:
                shape,_,_=sweep.evaluate(self.owner,refs[:1],{'path:0':(path,'')},
                    dict(sweep.DEFAULTS,output='Sheet' if opened else 'Solid',transition=transition))
                self.assertTrue(shape.isValid());self.assertEqual(len(shape.Solids),0 if opened else 1)

    def test_paths_from_multiple_sources_and_invalid_graphs(self):
        refs=self.sections();first=self.path([(0,0,0),(0,0,10)]);second=self.path([(0,0,10),(0,0,20)])
        links={'path:0':(second,'Edge1'),'path:1':(first,'Edge1')}
        result,_,_=sweep.evaluate(self.owner,refs[:1],links,sweep.DEFAULTS)
        self.assertAlmostEqual(result.Volume,320*math.pi,places=4)
        branch=self.path([(0,0,10),(0,10,10)]);gap=self.path([(0,0,30),(0,0,40)])
        for bad in ({},{'path:0':(first,''),'path:1':(gap,'')},dict(links,**{'path:2':(branch,'')}),
                    {'path:0':(first,''),'path:1':(first,'Edge1')}, {'path:0':(self.solid(),'')}):
            snapshot=self.snapshot()
            with self.assertRaises(ValueError):sweep.save(self.doc,refs[:1],bad,sweep.DEFAULTS)
            self.assertEqual(snapshot,self.snapshot())

    def test_boolean_explicit_target_and_contact(self):
        refs,links=self.inputs();first=self.solid();second=self.solid(60)
        Gui.activeDocument().activeView().setActiveObject('pdbody',second.getParentGeoFeatureGroup())
        for mode,expected in [('Add',4000+240*math.pi),('Subtract',4000-80*math.pi)]:
            result,_,_=sweep.evaluate(self.owner,refs[:1],dict(links,target=(first,'')),dict(sweep.DEFAULTS,operation=mode))
            self.assertAlmostEqual(result.Volume,expected,places=4)
            with self.assertRaises(sweep.InvalidResult):
                sweep.evaluate(self.owner,refs[:1],dict(links,target=(second,'')),dict(sweep.DEFAULTS,operation=mode))
        feature=sweep.save(self.doc,refs[:1],dict(links,target=(first,'')),dict(sweep.DEFAULTS,operation='Add'))
        identity=feature.ID
        sweep.save(self.doc,refs[:1],dict(links,target=(first,'')),dict(sweep.DEFAULTS,operation='Subtract'),feature)
        self.assertEqual(feature.ID,identity);self.assertEqual(feature.getParentGeoFeatureGroup(),first.getParentGeoFeatureGroup())
        self.assertEqual(second.getParentGeoFeatureGroup().Tip,second)

    def test_body_edge_path_keeps_predecessor_instead_of_cyclic_body_link(self):
        target=self.solid();body=target.getParentGeoFeatureGroup()
        index,edge=next((i,edge) for i,edge in enumerate(target.Shape.Edges)
                        if abs((edge.lastVertex().Point-edge.firstVertex().Point).z)>9)
        point=min((edge.firstVertex().Point,edge.lastVertex().Point),key=lambda p:p.z)
        profile=modeling.new_sketch(self.doc);profile.Placement.Base=point
        profile.addGeometry(Part.Circle(App.Vector(),App.Vector(0,0,1),2),False);self.doc.recompute()
        feature=sweep.save(self.doc,[(profile,'')],{'target':(target,''),'path:0':(body,'Edge'+str(index+1))},
                           dict(sweep.DEFAULTS,operation='Add'))
        self.assertEqual(planes.flatten(feature.PathReferences)[0][0],target)
        self.assertTrue(feature.Shape.isValid());self.assertGreater(feature.Shape.Volume,target.Shape.Volume)
        self.assertNotIn(feature,feature.OutListRecursive)

    def test_save_edit_undo_source_recompute_and_reopen(self):
        refs,links=self.inputs();feature=sweep.save(self.doc,refs[:1],links,sweep.DEFAULTS)
        identity,name=feature.ID,feature.Name
        sweep.save(self.doc,refs[:1],links,dict(sweep.DEFAULTS,output='Sheet'),feature)
        self.assertFalse(feature.Shape.Solids);self.assertEqual(feature.ID,identity)
        self.doc.undo();self.doc.recompute();self.assertEqual(len(feature.Shape.Solids),1)
        self.doc.redo();self.doc.recompute();self.assertFalse(feature.Shape.Solids)
        links['path:0'][0].Shape=Part.makeLine(App.Vector(),App.Vector(0,0,30));self.doc.recompute()
        self.assertAlmostEqual(feature.Shape.Area,240*math.pi,places=4)
        path=self.output/'Sweep.cadprt';document.save_document(self.doc,path)
        App.closeDocument(self.doc.Name);self.doc=document.open_document(path)
        feature=self.doc.getObject(name);feature.touch();self.doc.recompute()
        self.assertEqual(feature.ID,identity);self.assertEqual(len(planes.flatten(feature.PathReferences)),1)
        self.assertAlmostEqual(feature.Shape.Area,240*math.pi,places=4)
        self.assertFalse(feature.SweepError)

    def test_reference_scope_and_cycle_rejection(self):
        from freecad_plus import hierarchy
        refs,links=self.inputs();feature=sweep.save(self.doc,refs[:1],links,sweep.DEFAULTS)
        later=self.path();other=hierarchy.create_definition(self.doc,'Other')
        foreign=other.newObject('Part::Feature','Path');foreign.Shape=Part.makeLine(App.Vector(),App.Vector(0,0,20));self.doc.recompute()
        for path in (later,foreign,feature):
            before=self.snapshot()
            with self.assertRaises(ValueError):sweep.save(self.doc,refs[:1],{'path:0':(path,'Edge1')},sweep.DEFAULTS,feature)
            self.assertEqual(before,self.snapshot())

    def test_invalid_degenerate_sheet_and_zero_binormal_are_atomic(self):
        refs=self.sections(sheet=True);path=self.path([(0,0,0),(0,0,20),(20,0,20)])
        links={'path:0':(path,'')};before=self.snapshot()
        with self.assertRaises(ValueError):
            sweep.save(self.doc,refs[:1],links,dict(sweep.DEFAULTS,output='Sheet',transition='Transformed'))
        with self.assertRaisesRegex(ValueError,'nonzero'):
            sweep.save(self.doc,refs[:1],links,dict(sweep.DEFAULTS,output='Sheet',orientation='Binormal',binormal_x=0))
        self.assertEqual(before,self.snapshot())

    def test_sketch_path_links_visibility_and_source_edit(self):
        import Sketcher
        refs=self.sections();path=modeling.new_sketch(self.doc)
        path.Placement.Rotation=App.Rotation(App.Vector(1,0,0),90)
        path.addGeometry(Part.LineSegment(App.Vector(),App.Vector(0,20,0)),False)
        length=path.addConstraint(Sketcher.Constraint('Distance',0,20.));self.doc.recompute()
        links={'path:0':(path,'')};feature=sweep.save(self.doc,refs[:1],links,sweep.DEFAULTS)
        self.assertFalse(path.Visibility);self.assertFalse(refs[0][0].Visibility)
        self.assertEqual(planes.flatten(feature.PathReferences),[(path,'')])
        path.setDatum(length,App.Units.Quantity('30 mm'));self.doc.recompute()
        self.assertAlmostEqual(feature.Shape.Volume,480*math.pi,places=4)
        task=sweep_task.show(feature);task.render();self.assertTrue(task.valid);task.reject()
        self.assertFalse(path.Visibility)

    def test_external_component_recompute_outside_edit_context(self):
        from freecad_plus import external
        document.save_document(self.doc,self.output/'Host.cadprt')
        source=document.new_document('SweepSource');owner=document.validate(source).Definitions[0]
        owner.Label='Sweep source part'
        document.save_document(source,self.output/'Source.cadprt');external.import_file(self.doc,source)
        App.setActiveDocument(self.doc.Name);editing.edit_unused(self.doc,owner);self.owner=owner
        refs,links=self.inputs();source.recompute();feature=sweep.save(self.doc,refs[:1],links,sweep.DEFAULTS)
        self.assertEqual(feature.Document,source);identity=feature.ID
        task=sweep_task.show(feature);task.render();self.assertTrue(task.valid);task.reject();editing.edit_file(self.doc)
        links['path:0'][0].Shape=Part.makeLine(App.Vector(),App.Vector(0,0,30));source.recompute()
        self.assertEqual(feature.ID,identity);self.assertTrue(feature.Shape.isValid())
        self.assertAlmostEqual(feature.Shape.Volume,480*math.pi,places=4)

    def test_transformed_body_and_downstream_reference(self):
        from freecad_plus import extrusion
        refs,links=self.inputs();target=self.solid();body=target.getParentGeoFeatureGroup()
        body.Placement=App.Placement(App.Vector(1,0,0),App.Rotation(App.Vector(0,0,1),15));self.doc.recompute()
        links['target']=(target,'');values=dict(sweep.DEFAULTS,operation='Add')
        expected=sweep.evaluate(self.owner,refs[:1],links,values)[0]
        feature=sweep.save(self.doc,refs[:1],links,values);actual=planes.shape(self.owner,(feature,''))
        self.assertLess((actual.Solids[0].CenterOfMass-expected.Solids[0].CenterOfMass).Length,1e-6)
        face=next('Face'+str(i+1) for i,f in enumerate(feature.Shape.Faces) if isinstance(f.Surface,Part.Plane) and f.CenterOfMass.z>19)
        downstream=extrusion.save(self.doc,[(feature,face)],{'target':(feature,'')},dict(extrusion.DEFAULTS,operation='Add',length=3))
        sweep.save(self.doc,refs[:1],links,dict(values,refine=False),feature)
        self.assertTrue(downstream.Shape.isValid());self.assertFalse(downstream.ExtrudeError)
        with self.assertRaises(ValueError):sweep.save(self.doc,refs[:1],links,dict(values,output='Sheet'),feature)

    def test_task_collectors_sheet_manual_preview_and_cancel(self):
        refs,links=self.inputs();path=links['path:0'][0];before=self.snapshot()
        task=sweep_task.show();task.addSelection(self.doc.Name,refs[0][0].Name,'Edge1')
        task.pick='path';task.addSelection(self.doc.Name,path.Name,'')
        task.render();self.assertTrue(task.valid,task.status.text());self.assertEqual(task.refs,refs[:1])
        task.outputs['Sheet'].click();task.render();self.assertTrue(task.valid);self.assertFalse(task.result_shape.Solids)
        self.assertTrue(all(not b.isEnabled() for b in task.modes.values()));self.assertNotIn('target',task.links)
        task.outputs['Solid'].click();task.render();self.assertTrue(task.valid);self.assertEqual(task.mode(),'New Solid')
        task.automatic.setChecked(False);task.refine.setChecked(False);self.assertIsNone(task.tool_shape)
        task.render();self.assertTrue(task.valid);task.reject();self.assertEqual(before,self.snapshot())

    def test_task_path_removal_recovery_and_edit_accept(self):
        refs,links=self.inputs();path=links['path:0'][0]
        task=sweep_task.show();task.refs=refs[:1];task.links=links.copy();task.refresh_fields();task.changed()
        task.pick='path'
        with pick_intent(True):task.addSelection(self.doc.Name,path.Name,'Edge1')
        self.assertFalse(sweep.path_references(task.links));task.render();self.assertFalse(task.valid)
        task.addSelection(self.doc.Name,path.Name,'Edge1');task.render();self.assertTrue(task.valid)
        self.assertTrue(task.accept());feature=task.result;identity=feature.ID
        task=editing.edit_feature(self.doc,feature);self.assertIsInstance(task,sweep_task.SweepTask)
        task.render();self.assertTrue(task.valid);task.outputs['Sheet'].click();self.assertTrue(task.accept())
        self.assertEqual(feature.ID,identity);self.assertFalse(feature.Shape.Solids)

    def test_multisection_order_auxiliary_binormal_and_invalid_direction(self):
        refs,links=self.inputs();aux=self.path([(8,0,0),(8,0,20)])
        task=sweep_task.show();task.refs=refs.copy();task.links=links;task.profile_mode.setCurrentText('Multisection')
        task.refresh_fields();task.changed();task.render();self.assertTrue(task.valid)
        task.profiles.setCurrentRow(1);task.move_section(-1);self.assertEqual(task.refs[0],refs[1])
        task.move_section(1);task.orientation.setCurrentText('Auxiliary');task.render();self.assertFalse(task.valid)
        task.pick='auxiliary';task.addSelection(self.doc.Name,aux.Name,'');task.render();self.assertTrue(task.valid)
        task.orientation.setCurrentText('Binormal');task.render();self.assertTrue(task.valid)
        field=task.binormal['x'];field.setValue(0);task.commit_numbers();task.render();self.assertFalse(task.valid)
        field.setValue(1);task.commit_numbers();task.render();self.assertTrue(task.valid)
        self.assertTrue(task.accept());feature=task.result
        self.assertEqual(len(planes.flatten(feature.AuxiliaryReferences)),1)
        task=sweep_task.show(feature);self.assertEqual(task.orientation.currentText(),'Binormal')
        self.assertEqual(task.binormal['x'].value(),1);task.render();self.assertTrue(task.valid);task.reject()

    def test_explicit_ambiguous_and_sole_target(self):
        refs,links=self.inputs();first=self.solid()
        task=sweep_task.show();task.modes['Add'].click();self.assertEqual(task.links['target'][0],first);task.reject()
        second=self.solid(60);before=self.snapshot()
        task=sweep_task.show();task.modes['Add'].click();QtTest.QTest.qWait(50)
        self.assertNotIn('target',task.links);task.pick='target';task.addSelection(self.doc.Name,first.Name,'')
        task.refs=refs[:1];task.links.update(links);task.refresh_fields();task.changed();task.render();self.assertTrue(task.valid)
        task.outputs['Sheet'].click();task.render();self.assertTrue(task.valid);self.assertNotIn('target',task.links)
        self.assertEqual(sweep.path_references(task.links),sweep.path_references(links))
        task.reject();self.assertEqual(before,self.snapshot())

    def test_native_and_plus_command_dispatch(self):
        Gui.activateWorkbench('PartDesignWorkbench');refs,_=self.inputs();self.solid();second=self.solid(60)
        for active in (second.getParentGeoFeatureGroup(),None):
            Gui.activeDocument().activeView().setActiveObject('pdbody',active)
            for command,mode in [('FreeCADPlus_Sweep','New Solid'),('PartDesign_AdditivePipe','Add'),('PartDesign_SubtractivePipe','Subtract')]:
                Gui.Selection.clearSelection();Gui.Selection.addSelection(refs[0][0]);before=self.snapshot()
                Gui.runCommand(command);QtTest.QTest.qWait(60)
                task=extrude_task._active;self.assertIsInstance(task,sweep_task.SweepTask)
                self.assertEqual(task.mode(),mode);self.assertEqual(task.refs,refs[:1])
                if mode!='New Solid':self.assertNotIn('target',task.links)
                task.reject();self.assertEqual(before,self.snapshot())
                self.assertEqual(Gui.activeDocument().activeView().getActiveObject('pdbody'),active)

    def test_plus_and_classic_task_card_entries(self):
        from TestTaskEntryWorkflows import action_boxes,settle
        Gui.activateWorkbench('PartDesignWorkbench');refs,_=self.inputs()
        prefs=App.ParamGet('User parameter:BaseApp/Preferences/General');original=prefs.GetInt('TaskPanelUIMode',0)
        try:
            for mode in (0,1):
                prefs.SetInt('TaskPanelUIMode',mode);Gui.Selection.clearSelection();Gui.Selection.addSelection(refs[0][0])
                settle();labels=[label for _,items in action_boxes() for label in items]
                if mode==0:
                    self.assertEqual(labels.count('Sweep'),1);self.assertNotIn('Additive Pipe',labels);self.assertNotIn('Subtractive Pipe',labels)
                else:self.assertIn('Additive Pipe',labels);self.assertIn('Subtractive Pipe',labels)
        finally:prefs.SetInt('TaskPanelUIMode',original)
