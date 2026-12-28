# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native acceptance for the shared feature-centered Extrude workflow."""
import json
import math
from pathlib import Path
import unittest

import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore, QtTest, QtWidgets
from freecad_plus import document, editing, extrusion, extrude_task, external, hierarchy, modeling, planes
from TestFeatureCenteredModeling import TestFeatureCenteredModeling


class TestSheetExtrude(unittest.TestCase):
    setUp = TestFeatureCenteredModeling.setUp
    circle = TestFeatureCenteredModeling.circle
    snapshot = TestFeatureCenteredModeling.snapshot

    def tearDown(self):
        if extrude_task._active:extrude_task._active.reject()
        TestFeatureCenteredModeling.tearDown(self)

    def line(self):
        sketch = modeling.new_sketch(self.doc)
        sketch.addGeometry(Part.LineSegment(App.Vector(0,0,0), App.Vector(10,0,0)), False)
        self.doc.recompute()
        return sketch

    def evaluate(self, obj, links=None, **settings):
        return extrusion.evaluate(self.owner, [(obj,'')], links or {}, dict(extrusion.DEFAULTS, output='Sheet', **settings))[0]

    def save(self, obj, feature=None, **settings):
        return extrusion.save(self.doc, [(obj,'')], {}, dict(extrusion.DEFAULTS, output='Sheet', **settings), feature)

    def test_line_sheet_preview_save_edit_undo_and_associativity(self):
        sketch=self.line(); before=self.snapshot();docs=set(App.listDocuments())
        shape=self.evaluate(sketch,length=8)
        self.assertEqual(len(shape.Faces),1);self.assertFalse(shape.Solids);self.assertAlmostEqual(shape.Area,80)
        self.assertEqual(self.snapshot(),before);self.assertEqual(set(App.listDocuments()),docs)
        feature=self.save(sketch,length=8);identity=feature.ID;name=feature.Name
        self.assertFalse(feature.Shape.Solids);self.assertEqual(feature.getParentGeoFeatureGroup().Tip,feature)
        self.assertNotIn('Invalid',feature.State)
        history=document.history(self.doc,self.owner);self.assertLess(history.index(sketch),history.index(feature))
        self.save(sketch,feature,length=12);self.assertEqual(feature.ID,identity);self.assertAlmostEqual(feature.Shape.Area,120)
        self.doc.undo();self.doc.recompute();self.assertAlmostEqual(feature.Shape.Area,80)
        self.doc.redo();self.doc.recompute();self.assertEqual(feature.ID,identity)
        sketch.Placement.Base.z=4;self.doc.recompute();self.assertAlmostEqual(feature.Shape.BoundBox.ZMin,4)
        path=self.output/'Sheet.cadprt';document.save_document(self.doc,path)
        App.closeDocument(self.doc.Name);self.doc=App.openDocument(str(path));self.owner=document.validate(self.doc).Definitions[0]
        feature=self.doc.getObject(name);self.doc.recompute()
        self.assertEqual(extrusion.settings(feature)['output'],'Sheet');self.assertFalse(feature.Shape.Solids)
        self.assertEqual(feature.ID,identity);self.assertAlmostEqual(feature.Shape.Area,120)

    def test_closed_curves_are_uncapped_and_mode_edits_keep_identity(self):
        sketch=self.circle(2);sheet=self.save(sketch,length=5);identity=sheet.ID
        self.assertFalse(sheet.Shape.Solids);self.assertAlmostEqual(sheet.Shape.Area,20*math.pi)
        extrusion.save(self.doc,[(sketch,'')],{},dict(extrusion.DEFAULTS,length=5),sheet)
        self.assertEqual(sheet.ID,identity);self.assertEqual(len(sheet.Shape.Solids),1)
        self.save(sketch,sheet,length=5);self.assertEqual(sheet.ID,identity);self.assertFalse(sheet.Shape.Solids)

    def test_offsets_reverse_symmetric_two_sides_and_direction(self):
        sketch=self.line()
        cases=[(dict(start='Offset',start_offset=2,length=8),(2,10)),
               (dict(length=8,reverse=True),(-8,0)),
               (dict(length=8,sides='Symmetric'),(-4,4)),
               (dict(length=8,length2=3,sides='Two sides'),(-3,8))]
        for values,span in cases:
            shape=self.evaluate(sketch,**values)
            self.assertAlmostEqual(shape.BoundBox.ZMin,span[0]);self.assertAlmostEqual(shape.BoundBox.ZMax,span[1])
            self.assertFalse(shape.Solids)
        axis=self.owner.newObject('Part::Feature','Direction');axis.Shape=Part.makeLine(App.Vector(),App.Vector(0,1,1));self.doc.recompute()
        shape=self.evaluate(sketch,{'direction':(axis,'Edge1')},direction='Selected axis / line',measure='Along profile normal',length=8)
        self.assertAlmostEqual(shape.BoundBox.ZMax,8)

    def test_limits_taper_and_degenerate_profile(self):
        sketch=self.line()
        limit=self.owner.newObject('Part::Feature','Limit');limit.Shape=Part.makePlane(30,30,App.Vector(-10,-10,6));self.doc.recompute()
        shape=self.evaluate(sketch,{'limit':(limit,'Face1')},end='Up to face',offset=1)
        self.assertAlmostEqual(shape.BoundBox.ZMax,7);self.assertAlmostEqual(shape.Area,70)
        target=self.owner.newObject('Part::Feature','LimitSolid');target.Shape=Part.makeBox(30,30,4,App.Vector(-10,-10,6));self.doc.recompute()
        shape=self.evaluate(sketch,{'limit':(target,'')},end='Up to shape')
        self.assertAlmostEqual(shape.BoundBox.ZMax,6)
        shape=self.evaluate(self.circle(3),length=5,taper=5);self.assertFalse(shape.Solids);self.assertTrue(shape.isValid())
        axis=self.owner.newObject('Part::Feature','Parallel');axis.Shape=Part.makeLine(App.Vector(),App.Vector(10,0,0));self.doc.recompute()
        with self.assertRaises(ValueError):self.evaluate(sketch,{'direction':(axis,'Edge1')},direction='Selected axis / line')

    def test_edge_and_face_inputs_and_new_only_boundary(self):
        solid=modeling.extrude_new_solid(self.doc,self.circle(3),5)
        edge_index=next(i for i,e in enumerate(solid.Shape.Edges,1) if isinstance(e.Curve,Part.Circle))
        face_index=next(i for i,f in enumerate(solid.Shape.Faces,1) if isinstance(f.Surface,Part.Plane))
        for obj,sub in ((solid.getParentGeoFeatureGroup(),'Edge'+str(edge_index)),(solid,'Face'+str(face_index))):
            shape,_,_=extrusion.evaluate(self.owner,[(obj,sub)],{},dict(extrusion.DEFAULTS,output='Sheet',length=2))
            self.assertFalse(shape.Solids);self.assertAlmostEqual(shape.Area,12*math.pi)
        line=self.owner.newObject('Part::Feature','Standalone');line.Shape=Part.makeLine(App.Vector(),App.Vector(10,0,0))
        axis=self.owner.newObject('Part::Feature','Axis');axis.Shape=Part.makeLine(App.Vector(),App.Vector(0,0,10));self.doc.recompute()
        shape=self.evaluate(line,{'direction':(axis,'Edge1')},direction='Selected axis / line')
        self.assertFalse(shape.Solids);self.assertAlmostEqual(shape.Area,80)
        refs,links,values=extrusion.validate(self.owner,[(self.line(),'')],{'target':(solid,'')},dict(extrusion.DEFAULTS,output='Sheet',operation='Subtract'))
        self.assertEqual(values['operation'],'New Solid');self.assertNotIn('target',links)
        face=self.owner.newObject('Part::Feature','Face');face.Shape=Part.makePlane(10,4);self.doc.recompute()
        shape,_,_=extrusion.evaluate(self.owner,[(face,'Face1')],{},dict(extrusion.DEFAULTS,output='Sheet',length=2))
        self.assertFalse(shape.Solids);self.assertAlmostEqual(shape.Area,56)

    def test_multiple_curves_and_open_taper(self):
        sketch=self.line()
        sketch.addGeometry(Part.LineSegment(App.Vector(10,0,0),App.Vector(10,5,0)),False)
        sketch.addGeometry(Part.LineSegment(App.Vector(20,0,0),App.Vector(30,0,0)),False)
        self.doc.recompute()
        for refs,area in (([(sketch,'Edge1'),(sketch,'Edge2')],120), ([(sketch,'')],200)):
            shape,_,_=extrusion.evaluate(self.owner,refs,{},dict(extrusion.DEFAULTS,output='Sheet'))
            self.assertAlmostEqual(shape.Area,area);self.assertFalse(shape.Solids)
        with self.assertRaisesRegex(ValueError,'zero taper'):
            self.evaluate(self.line(),length=5,taper=5)

    def test_tilted_limit_start_reference_and_rotated_sketch(self):
        sketch=self.line()
        limit=self.owner.newObject('Part::Feature','TiltedLimit')
        limit.Shape=Part.makePlane(60,60,App.Vector(-20,-20,15))
        limit.Placement.Rotation=App.Rotation(App.Vector(0,1,0),15)
        self.doc.recompute()
        shape=self.evaluate(sketch,{'limit':(limit,'Face1')},end='Up to face')
        self.assertTrue(shape.isValid());self.assertFalse(shape.Solids)
        self.assertGreater(shape.BoundBox.ZMax,shape.BoundBox.ZMin)
        start=self.owner.newObject('Part::Feature','StartPlane');start.Shape=Part.makePlane(40,40,App.Vector(-10,-10,3))
        self.doc.recompute()
        shape=self.evaluate(sketch,{'start':(start,'Face1')},start='Reference',start_offset=2,length=4)
        self.assertAlmostEqual(shape.BoundBox.ZMin,5);self.assertAlmostEqual(shape.BoundBox.ZMax,9)
        sketch.Placement.Rotation=App.Rotation(App.Vector(1,0,0),90);self.doc.recompute()
        shape=self.evaluate(sketch,length=4)
        self.assertAlmostEqual(shape.Area,40);self.assertAlmostEqual(shape.BoundBox.YLength,4)

    def test_existing_features_without_output_remain_solid(self):
        sketch=self.circle();feature=extrusion.save(self.doc,[(sketch,'')],{},extrusion.DEFAULTS)
        feature.removeProperty('Extrude_output');self.doc.recompute()
        self.assertEqual(extrusion.settings(feature)['output'],'Solid');self.assertEqual(len(feature.Shape.Solids),1)
        identity=feature.ID;extrusion.save(self.doc,[(sketch,'')],{},dict(extrusion.DEFAULTS,length=6),feature)
        self.assertEqual(feature.ID,identity);self.assertEqual(feature.Extrude_output,'Solid')

    def test_task_switching_cancel_accept_and_edit(self):
        Gui.activateWorkbench('PartDesignWorkbench')
        sketch=self.line();before=self.snapshot();Gui.Selection.addSelection(sketch)
        task=extrude_task.show();QtTest.QTest.qWait(100)
        self.assertEqual(task.output(),'Solid');self.assertFalse(task.valid)
        task.outputs['Sheet'].click();QtTest.QTest.qWait(100)
        self.assertTrue(task.valid,task.status.text());self.assertEqual(task.mode(),'New Solid')
        self.assertTrue(all(not b.isEnabled() for b in task.modes.values()))
        task.outputs['Solid'].click();self.assertTrue(all(b.isEnabled() for b in task.modes.values()))
        task.outputs['Sheet'].click();task.reject();self.assertEqual(self.snapshot(),before)
        Gui.Selection.addSelection(sketch);task=extrude_task.show();task.outputs['Sheet'].click()
        self.assertTrue(task.accept());feature=task.result
        task=extrude_task.show(feature);QtTest.QTest.qWait(100)
        self.assertEqual(task.output(),'Sheet');self.assertTrue(task.valid,task.status.text())
        task.reject()

    def test_curve_visibility_and_revolve_scope(self):
        from freecad_plus import revolve_task
        Gui.activateWorkbench('PartDesignWorkbench')
        curve=self.owner.newObject('Part::Feature','Curve');curve.Shape=Part.makeLine(App.Vector(),App.Vector(10,0,0))
        hidden=self.owner.newObject('Part::Feature','Hidden');hidden.Shape=curve.Shape;hidden.Visibility=False;self.doc.recompute()
        # Entry inherits the part's current eyes. Output changes filter curves.
        task=extrude_task.show();self.assertTrue(curve.Visibility);self.assertFalse(hidden.Visibility)
        task.outputs['Sheet'].click();self.assertTrue(curve.Visibility);self.assertFalse(hidden.Visibility)
        task.outputs['Solid'].click();self.assertFalse(curve.Visibility)
        task.reject();self.assertTrue(curve.Visibility);self.assertFalse(hidden.Visibility)
        task=revolve_task.show();self.assertEqual(task.output(),'Solid')
        self.assertEqual(task.modes['New Solid'].text(),'New');task.reject()


class TestExtrudeWorkflow(TestFeatureCenteredModeling):
    def setUp(self):
        super().setUp()
        self.prefs=App.ParamGet('User parameter:BaseApp/Preferences/General')
        self.previous_mode=self.prefs.GetInt('TaskPanelUIMode',0)
        self.prefs.SetInt('TaskPanelUIMode',0)
        Gui.activateWorkbench('PartDesignWorkbench')

    def tearDown(self):
        if extrude_task._active:extrude_task._active.reject()
        self.prefs.SetInt('TaskPanelUIMode',self.previous_mode)
        super().tearDown()

    def options(self,**kwargs):
        return dict(extrusion.DEFAULTS,**kwargs)

    def make(self,sketch=None,links=None,feature=None,**kwargs):
        return extrusion.save(self.doc,[(sketch or self.circle(),'')],links or {},self.options(**kwargs),feature)

    def target(self):
        sketch=self.circle(6)
        return modeling.extrude_new_solid(self.doc,sketch,6)

    def test_linked_pattern_resizes_and_restores_separate_bodies(self):
        from freecad_plus import extrude_outputs, sketch_pattern_linked as linked
        from TestLinkedSketchPattern import options
        sketch = self.circle(2)
        source = self.make(sketch, length=5)
        def verify(count):
            self.assertFalse(source.ExtrudeError)
            outputs = [source, *extrude_outputs.others(source)]
            self.assertEqual(len(outputs), count)
            for output in outputs:
                self.assertEqual(len(output.Shape.Solids), 1)
                self.assertAlmostEqual(output.Shape.Volume, 20 * math.pi)
                self.assertEqual(output.getParentGeoFeatureGroup().Tip, output)
        key = linked.save(sketch, [0], options(3))
        verify(3)
        linked.save(sketch, [0], options(2), key)
        verify(2)
        self.doc.undo()
        self.doc.recompute()
        verify(3)
        self.doc.redo()
        self.doc.recompute()
        verify(2)
        path = self.output / 'pattern.cadprt'
        document.save_document(self.doc, path)
        name = source.Name
        App.closeDocument(self.doc.Name)
        self.doc = document.open_document(path)
        source = self.doc.getObject(name)
        source.touch()
        self.doc.recompute()
        verify(2)

    def test_native_sketch_exit_changes_body_count(self):
        from freecad_plus import extrude_outputs
        sketch = self.circle(2)
        source = self.make(sketch, length=5)
        gui = Gui.getDocument(self.doc.Name)
        from freecad_plus import feature_visibility
        editing.edit_feature(self.doc, sketch)
        try:
            # A native session persists a scene only after an explicit History
            # visibility change. Exercise that contract before testing cleanup.
            session = feature_visibility.session_for(self.owner)
            self.assertTrue(feature_visibility.toggle(self.owner, [(source,)], not session.initial_scene[source]))
            sketch.addGeometry(Part.Circle(App.Vector(10,0,0), App.Vector(0,0,1), 2), False)
            self.doc.recompute()
            self.assertFalse(extrude_outputs.others(source))
        finally:
            gui.resetEdit()
        self.assertFalse(source.ExtrudeError)
        self.assertEqual(len(extrude_outputs.others(source)), 1)
        self.assertTrue(gui.setEdit(sketch.Name))
        try:
            sketch.delGeometry(1)
            self.doc.recompute()
        finally:
            gui.resetEdit()
        self.assertFalse(source.ExtrudeError)
        self.assertFalse(extrude_outputs.others(source))
        self.assertAlmostEqual(source.Shape.Volume, 20 * math.pi)
        saved = json.loads(sketch.PlusEditVisibility)['objects']
        self.assertTrue(all(self.doc.getObject(name) for name in saved))

    def test_pattern_resize_keeps_an_unchanged_referenced_body(self):
        from freecad_plus import extrude_outputs, sketch_pattern_linked as linked
        from TestLinkedSketchPattern import options
        sketch = self.circle(2)
        source = self.make(sketch, length=5)
        mirror = self.owner.newObject('Part::Mirroring', 'Keep')
        mirror.Source = source.getParentGeoFeatureGroup()
        self.doc.recompute()
        original = mirror.Source
        key = linked.save(sketch, [0], options(3))
        self.assertEqual(len(extrude_outputs.others(source)), 2)
        self.assertEqual(mirror.Source, original)
        self.assertFalse(source.ExtrudeError)
        retained = extrude_outputs.others(source)[0]
        mirror.Source = retained.getParentGeoFeatureGroup()
        self.doc.recompute()
        linked.save(sketch, [0], options(2), key)
        self.assertEqual(extrude_outputs.others(source), [retained])
        self.assertEqual(mirror.Source, retained.getParentGeoFeatureGroup())
        self.assertAlmostEqual(mirror.Shape.Volume, 20 * math.pi)
        # A different pitch moves the referenced second solid. Fail before
        # touching its body or accepting a different solid at that index.
        with self.assertRaisesRegex(ValueError, 'dependent'):
            linked.save(sketch, [0], options(3, 15), key)
        self.doc.recompute()
        self.assertEqual(extrude_outputs.others(source), [retained])
        self.assertEqual(mirror.Source, retained.getParentGeoFeatureGroup())
        self.assertAlmostEqual(retained.Shape.CenterOfMass.x, 10)

    def test_pattern_resize_retains_compound_source(self):
        from freecad_plus import extrude_outputs, sketch_pattern_linked as linked
        from TestLinkedSketchPattern import options
        sketch = self.circle(2)
        key = linked.save(sketch, [0], options(2))
        source = self.make(sketch, length=5)
        bodies = [obj.getParentGeoFeatureGroup() for obj in (source, *extrude_outputs.others(source))]
        compound = self.owner.newObject('Part::Compound', 'Pair')
        compound.Links = bodies
        self.doc.recompute()
        linked.save(sketch, [0], options(3), key)
        self.assertEqual(compound.Links, bodies)
        self.assertEqual(len(compound.Shape.Solids), 2)
        self.assertAlmostEqual(compound.Shape.Volume, 40 * math.pi)
        with self.assertRaisesRegex(ValueError, 'dependent'):
            linked.save(sketch, [0], options(4, 15), key)
        self.doc.recompute()
        self.assertEqual(compound.Links, bodies)
        self.assertEqual(len(extrude_outputs.others(source)), 2)

    def test_unchanged_pattern_source_keeps_its_lettering(self):
        from freecad_plus import sketch_pattern_linked as linked, text_profile as text
        from TestLinkedSketchPattern import options
        sketch = self.circle(5)
        source = self.make(sketch, length=2)
        index = next(i for i, f in enumerate(source.Shape.Faces, 1)
                     if isinstance(f.Surface, Part.Plane) and f.normalAt(0, 0).z > .99)
        legend = text.save(self.doc, (source, f'Face{index}'), dict(text.DEFAULTS, text='SCL', height=1.))
        before = legend.Placement
        key = linked.save(sketch, [0], options(3, 15))
        linked.save(sketch, [0], options(2, 15), key)
        self.assertFalse(source.ExtrudeError)
        self.assertFalse(legend.TextError)
        self.assertEqual(text.support(legend)[0], source)
        self.assertTrue(legend.Placement.isSame(before, 1e-7))

    def test_pattern_resize_protects_referenced_output(self):
        from freecad_plus import extrude_outputs, sketch_pattern_linked as linked
        from TestLinkedSketchPattern import options
        sketch = self.circle(2)
        key = linked.save(sketch, [0], options(3))
        source = self.make(sketch, length=5)
        last = extrude_outputs.others(source)[-1]
        mirror = self.owner.newObject('Part::Mirroring', 'Keep')
        mirror.Source = last.getParentGeoFeatureGroup()
        self.doc.recompute()
        with self.assertRaisesRegex(ValueError, 'dependent'):
            linked.save(sketch, [0], options(2), key)
        self.doc.recompute()
        self.assertEqual(sketch.GeometryCount, 3)
        self.assertEqual(extrude_outputs.others(source)[-1], last)
        self.assertEqual(mirror.Source, last.getParentGeoFeatureGroup())
        self.assertFalse(source.ExtrudeError)

    def test_preview_is_read_only_and_new_result_is_associative(self):
        sketch=self.circle()
        before=self.snapshot();docs=set(App.listDocuments())
        result,tool,_=extrusion.evaluate(self.owner,[(sketch,'')],{},self.options(length=5))
        self.assertAlmostEqual(result.Volume,20*math.pi)
        self.assertEqual(self.snapshot(),before);self.assertEqual(set(App.listDocuments()),docs)
        feature=self.make(sketch,length=5)
        self.assertEqual(sketch.getParentGeoFeatureGroup(),self.owner)
        self.assertEqual(feature.getParentGeoFeatureGroup().Tip,feature)
        self.assertEqual(self.doc.UndoCount,before[-1]+1)
        identity=feature.ID;name=feature.Name
        self.doc.undo();self.doc.recompute();self.assertEqual(self.snapshot(),before)
        self.doc.redo();self.doc.recompute();feature=self.doc.getObject(name)
        self.assertEqual(feature.ID,identity)
        sketch.Placement.Base.z=4;self.doc.recompute()
        self.assertAlmostEqual(feature.Shape.BoundBox.ZMin,4)
        self.assertAlmostEqual(feature.Shape.BoundBox.ZMax,9)

    def test_add_subtract_identity_and_target_routing(self):
        target=self.target();sketch=self.circle(2);sketch.Placement.Base.z=6;self.doc.recompute()
        target.ViewObject.ShapeColor=(.2,.6,.4)
        feature=self.make(sketch,{'target':(target,'')},operation='Add',length=3)
        self.assertEqual(feature.ViewObject.ShapeColor,target.ViewObject.ShapeColor)
        self.assertAlmostEqual(feature.Shape.Volume,target.Shape.Volume+12*math.pi)
        identity=feature.ID
        self.make(sketch,{'target':(target,'')},feature,operation='Subtract',length=3,reverse=True)
        self.assertEqual(feature.ID,identity)
        self.assertAlmostEqual(feature.Shape.Volume,target.Shape.Volume-12*math.pi)
        self.assertEqual(feature.getParentGeoFeatureGroup(),target.getParentGeoFeatureGroup())
        self.doc.undo();self.doc.recompute();self.assertEqual(feature.Extrude_operation,'Add')
        self.doc.redo();self.doc.recompute();self.assertEqual(feature.Extrude_operation,'Subtract')

    def test_start_offsets_symmetric_and_independent_sides(self):
        sketch=self.circle()
        for options,low,high in ((dict(start='Offset',start_offset=2,length=5),2,7),
                                  (dict(sides='Symmetric',length=10),-5,5),
                                  (dict(sides='Two sides',length=8,length2=3),-3,8),
                                  (dict(start='Offset',start_offset=-2,length=4,reverse=True),-2,2)):
            shape,_,_=extrusion.evaluate(self.owner,[(sketch,'')],{},self.options(**options))
            self.assertAlmostEqual(shape.BoundBox.ZMin,low);self.assertAlmostEqual(shape.BoundBox.ZMax,high)

    def test_reference_start_end_and_saved_limit_follow(self):
        sketch=self.circle()
        start=self.owner.newObject('Part::Feature','Start');start.Shape=Part.makePlane(20,20,App.Vector(-10,-10,2))
        end=self.owner.newObject('Part::Feature','End');end.Shape=Part.makePlane(20,20,App.Vector(-10,-10,10))
        links={'start':(start,'Face1'),'limit':(end,'Face1')}
        feature=self.make(sketch,links,start='Reference',start_offset=1,end='Up to face',offset=1)
        self.assertAlmostEqual(feature.Shape.BoundBox.ZMin,3)
        self.assertAlmostEqual(feature.Shape.BoundBox.ZMax,11)
        end.Placement.Base.z=4;self.doc.recompute()
        self.assertAlmostEqual(feature.Shape.BoundBox.ZMax,15)

    def test_through_all_first_last_and_shape(self):
        target=self.target();sketch=self.circle(2);sketch.Placement.Base.z=8;self.doc.recompute()
        for kind,expected in (('Through all',target.Shape.Volume-24*math.pi),('To last',target.Shape.Volume-24*math.pi)):
            shape,_,_=extrusion.evaluate(self.owner,[(sketch,'')],{'target':(target,'')},
                                         self.options(operation='Subtract',end=kind,reverse=True))
            self.assertAlmostEqual(shape.Volume,expected,places=5)
        shape,_,_=extrusion.evaluate(self.owner,[(sketch,'')],{'target':(target,'')},
                                     self.options(operation='Subtract',end='Through all',sides='Symmetric'))
        self.assertAlmostEqual(shape.Volume,target.Shape.Volume-24*math.pi,places=5)
        # A profile below the target reaches its near face, and up-to-shape
        # reaches the selected solid's outer boundary using the native solver.
        sketch.Placement.Base.z=-2;self.doc.recompute()
        shape,tool,_=extrusion.evaluate(self.owner,[(sketch,'')],{'target':(target,'')},self.options(operation='Add',end='To first'))
        self.assertAlmostEqual(tool.BoundBox.ZMax,0)
        self.assertGreater(shape.Volume,target.Shape.Volume)
        shape,tool,_=extrusion.evaluate(self.owner,[(sketch,'')],{'target':(target,''),'limit':(target,'')},self.options(operation='Add',end='Up to shape'))
        self.assertGreater(shape.Volume,target.Shape.Volume)

    def test_taper_and_custom_direction_measurement(self):
        sketch=self.circle(4)
        straight,_,_=extrusion.evaluate(self.owner,[(sketch,'')],{},self.options(length=5))
        tapered,_,_=extrusion.evaluate(self.owner,[(sketch,'')],{},self.options(length=5,taper=5))
        self.assertNotAlmostEqual(straight.Volume,tapered.Volume)
        axis=self.owner.newObject('Part::Feature','Axis');axis.Shape=Part.makeLine(App.Vector(),App.Vector(1,0,1))
        for measure,expected in (('Along direction',5/math.sqrt(2)),('Along profile normal',5)):
            shape,_,_=extrusion.evaluate(self.owner,[(sketch,'')],{'direction':(axis,'Edge1')},
                    self.options(length=5,direction='Selected axis / line',measure=measure))
            self.assertAlmostEqual(shape.BoundBox.ZMax,expected,places=5)

    def taper_task(self):
        from freecad_plus import dimension_actions
        sketch=self.circle(10);Gui.Selection.clearSelection();Gui.Selection.addSelection(sketch)
        task=extrude_task.show();task.advanced.header.setChecked(True)
        QtTest.QTest.qWait(100)
        dimension_actions.attach(task.taper)
        return task,task.taper._formula_controller

    def test_reverse_taper_changes_geometry_without_reversing_extrusion(self):
        task,e=self.taper_task();e.formula.setPlainText('5 deg');self.assertTrue(e.commit())
        QtTest.QTest.qWait(100)  # Shared preview scheduler coalesces committed input changes.
        button=task.form.findChild(QtWidgets.QPushButton,'ReverseTaper')
        wide=task.result_shape.Volume;bounds=task.result_shape.BoundBox
        button.click();self.assertEqual(task.values[task.taper],-5)
        QtTest.QTest.qWait(100)
        self.assertTrue(task.valid,task.status.text());self.assertLess(task.result_shape.Volume,wide)
        self.assertFalse(task.reverse.isChecked())
        self.assertAlmostEqual(task.result_shape.BoundBox.ZMin,bounds.ZMin)
        self.assertAlmostEqual(task.result_shape.BoundBox.ZMax,bounds.ZMax)
        button.click();self.assertEqual(task.values[task.taper],5)
        QtTest.QTest.qWait(100)
        self.assertAlmostEqual(task.result_shape.Volume,wide)
        e.formula.setPlainText('0 deg');button.click()
        QtTest.QTest.qWait(100)
        self.assertEqual(task.values[task.taper],0);self.assertTrue(task.valid)

    def test_reverse_taper_sides_are_independent_and_manual_preview_is_retained(self):
        from freecad_plus import dimension_actions
        task,e=self.taper_task();task.sides.setCurrentText('Two sides')
        QtTest.QTest.qWait(30);dimension_actions.attach(task.taper2)
        second=task.taper2._formula_controller
        e.formula.setPlainText('5 deg');e.commit();second.formula.setPlainText('3 deg');second.commit()
        task.reverse.setChecked(True);task.automatic.setChecked(False);revision=task.revisions
        button=task.form.findChild(QtWidgets.QPushButton,'ReverseTaper2');button.click()
        self.assertEqual(task.values[task.taper],5);self.assertEqual(task.values[task.taper2],-3)
        self.assertTrue(task.reverse.isChecked());self.assertEqual(task.revisions,revision)
        task.refresh_button.click();self.assertTrue(task.valid,task.status.text())
        task.sides.setCurrentText('One side');self.assertFalse(button.isVisible())
        task.sides.setCurrentText('Symmetric');self.assertFalse(button.isVisible())
        task.sides.setCurrentText('Two sides');self.assertTrue(button.isVisible())
        self.assertEqual(task.values[task.taper2],-3)

    def test_reverse_taper_validates_pending_input_without_discarding_it(self):
        task,e=self.taper_task();button=task.form.findChild(QtWidgets.QPushButton,'ReverseTaper')
        before=self.snapshot();e.formula.setPlainText('5 deg');e.commit()
        for invalid in ('-', '1 +', '90 deg', '3 mm'):
            e.formula.setFocus();e.formula.setPlainText(invalid);button.setFocus();button.click()
            self.assertEqual(e.formula.toPlainText(),invalid);self.assertFalse(e.valid)
            self.assertEqual(task.values[task.taper],5);self.assertTrue(task.advanced.status.error)
        e.formula.setPlainText('2.5 deg');button.click()
        self.assertTrue(e.valid,e.status.text());self.assertEqual(task.values[task.taper],-2.5)
        task.reject();self.assertEqual(self.snapshot(),before)

    def test_reverse_taper_preserves_units_precision_and_arithmetic(self):
        task,e=self.taper_task();button=task.form.findChild(QtWidgets.QPushButton,'ReverseTaper')
        for text,unit in (('0.0123456789 rad','rad'),('2.123456789 deg','deg'),('1.4 deg * 0.7','deg'),('2.5','deg')):
            e.formula.setPlainText(text);self.assertTrue(e.valid,e.status.text());value=task.taper.value()
            button.click();self.assertAlmostEqual(task.values[task.taper],-value,places=10)
            self.assertEqual(task.taper._unit,unit)
            button.click();self.assertAlmostEqual(task.values[task.taper],value,places=10)
            QtTest.QTest.qWait(100)
            self.assertTrue(task.valid,task.status.text())

    def test_reverse_taper_keeps_variable_live_through_edit_undo_and_reopen(self):
        from freecad_plus import variables
        draft=variables.Draft(self.doc,self.owner);row=draft.add('TaperControl','6 deg');draft.apply()
        task,e=self.taper_task();e.formula.setPlainText('TaperControl / 2')
        task.form.findChild(QtWidgets.QPushButton,'ReverseTaper').click()
        self.assertEqual(task.values[task.taper],-3)
        self.assertTrue(task.accept());feature=task.result;name=feature.Name;identity=feature.ID
        self.assertIn(row['property'],dict(feature.ExpressionEngine)['Extrude_taper'])
        variable=self.doc.getObject(row['object']);self.assertEqual(getattr(variable,row['property']).Value,6)
        self.doc.openTransaction('Change source taper');setattr(variable,row['property'],8);self.doc.recompute();self.doc.commitTransaction()
        self.assertEqual(feature.Extrude_taper,-4)
        original=feature.Shape.Volume;before=self.snapshot();task=editing.edit_feature(self.doc,feature)
        task.advanced.header.setChecked(True);QtTest.QTest.qWait(100)
        button=task.form.findChild(QtWidgets.QPushButton,'ReverseTaper');button.click()
        self.assertEqual(task.values[task.taper],4);task.reject()
        self.assertEqual(feature.Extrude_taper,-4);self.assertEqual(self.snapshot(),before)
        self.assertAlmostEqual(feature.Shape.Volume,original)
        task=editing.edit_feature(self.doc,feature);task.advanced.header.setChecked(True);QtTest.QTest.qWait(100)
        task.form.findChild(QtWidgets.QPushButton,'ReverseTaper').click();self.assertTrue(task.accept())
        self.assertEqual(feature.ID,identity);self.assertEqual(feature.Extrude_taper,4)
        self.doc.undo();self.doc.recompute();self.assertEqual(feature.Extrude_taper,-4)
        self.doc.redo();self.doc.recompute();self.assertEqual(feature.Extrude_taper,4)
        path=self.output/'reversed-taper.cadprt';document.save_document(self.doc,path);App.closeDocument(self.doc.Name)
        self.doc=document.open_document(path);feature=self.doc.getObject(name)
        self.assertEqual(feature.Extrude_taper,4);self.assertIn(row['property'],dict(feature.ExpressionEngine)['Extrude_taper'])
        setattr(self.doc.getObject(row['object']),row['property'],10);self.doc.recompute()
        self.assertEqual(feature.Extrude_taper,5)

    def test_reverse_taper_keeps_property_measurement_reference(self):
        from freecad_plus import dimension_actions
        source=self.owner.newObject('Part::Feature','AngleSource');source.Shape=Part.makeLine(App.Vector(),App.Vector(1,0,0))
        source.addProperty('App::PropertyAngle','Angle');source.Angle=4
        task,e=self.taper_task()
        reference=dict(document=str(self.doc.Uid),object=source.Name,property='Angle')
        dimension_actions.set_field(task.taper,source.Angle,'deg',reference)
        task.form.findChild(QtWidgets.QPushButton,'ReverseTaper').click()
        self.assertEqual(task.values[task.taper],-4);self.assertTrue(task.accept())
        feature=task.result;self.assertIn(source.Name+'.Angle',dict(feature.ExpressionEngine)['Extrude_taper'])
        source.Angle=7;self.doc.recompute();self.assertEqual(feature.Extrude_taper,-7)

    def test_reverse_taper_is_extrude_only(self):
        from freecad_plus import revolve_task
        sketch=self.circle();Gui.Selection.clearSelection();Gui.Selection.addSelection(sketch)
        task=revolve_task.show()
        self.assertIsNone(task.form.findChild(QtWidgets.QPushButton,'ReverseTaper'))
        task.reject()

    def test_taper_up_to_xy_matches_length_for_solid_and_sheet(self):
        sketch=self.circle(4);sketch.Placement.Base.z=10;self.doc.recompute()
        xy=next(o for o in self.owner.Origin.OriginFeatures if o.Role=='XY_Plane')
        before=self.snapshot()
        for output in ('Solid','Sheet'):
            for angle in (5,-5):
                for end in ('Up to face','Up to shape'):
                    values=self.options(output=output,end=end,length=99,reverse=True,taper=angle,offset=1)
                    result,_,_=extrusion.evaluate(self.owner,[(sketch,'')],{'limit':(xy,'')},values)
                    expected,_,_=extrusion.evaluate(self.owner,[(sketch,'')],{},self.options(output=output,length=11,reverse=True,taper=angle))
                    self.assertTrue(result.isValid());self.assertAlmostEqual(result.Area,expected.Area,places=6)
                    self.assertEqual(len(result.Solids),1 if output=='Solid' else 0)
                    self.assertAlmostEqual(result.BoundBox.ZMin,-1,places=6)
                    self.assertAlmostEqual(result.BoundBox.ZMax,10,places=6)
        self.assertEqual(self.snapshot(),before)

    def test_taper_up_to_solid_uses_near_face_and_checks_full_end_coverage(self):
        sketch=self.circle(4)
        limit=self.owner.newObject('Part::Feature','Stop');limit.Shape=Part.makeBox(30,30,3,App.Vector(-15,-15,8));self.doc.recompute()
        for output in ('Solid','Sheet'):
            shape,_,_=extrusion.evaluate(self.owner,[(sketch,'')],{'limit':(limit,'')},self.options(output=output,end='Up to shape',taper=5))
            self.assertAlmostEqual(shape.BoundBox.ZMax,8)
            small=self.owner.newObject('Part::Feature','SmallStop');small.Shape=Part.makePlane(9,9,App.Vector(-4.5,-4.5,8));self.doc.recompute()
            with self.assertRaisesRegex(ValueError,'complete tapered end'):
                extrusion.evaluate(self.owner,[(sketch,'')],{'limit':(small,'Face1')},self.options(output=output,end='Up to face',taper=5))
            shape,_,_=extrusion.evaluate(self.owner,[(sketch,'')],{'limit':(small,'Face1')},self.options(output=output,end='Up to face',taper=-5))
            self.assertTrue(shape.isValid());self.assertAlmostEqual(shape.BoundBox.ZMax,8)

    def test_taper_reference_custom_direction_measurement_and_two_sides(self):
        sketch=self.circle(4)
        upper=self.owner.newObject('Part::Feature','Upper');upper.Shape=Part.makePlane(60,60,App.Vector(-30,-30,8))
        lower=self.owner.newObject('Part::Feature','Lower');lower.Shape=Part.makePlane(60,60,App.Vector(-30,-30,-4))
        axis=self.owner.newObject('Part::Feature','Direction');axis.Shape=Part.makeLine(App.Vector(),App.Vector(0,1,1));self.doc.recompute()
        for output in ('Solid','Sheet'):
            for measure in ('Along direction','Along profile normal'):
                values=self.options(output=output,end='Up to face',end2='Up to shape',sides='Two sides',taper=3,taper2=-2,
                                    direction='Selected axis / line',measure=measure)
                links={'limit':(upper,'Face1'),'secondlimit':(lower,''),'direction':(axis,'Edge1')}
                shape,_,_=extrusion.evaluate(self.owner,[(sketch,'')],links,values)
                self.assertTrue(shape.isValid());self.assertAlmostEqual(shape.BoundBox.ZMax,8,places=6)
                self.assertAlmostEqual(shape.BoundBox.ZMin,-4,places=6)

    def test_taper_reference_keeps_holes_and_start_offset(self):
        sketch=self.circle(8);sketch.addGeometry(Part.Circle(App.Vector(),App.Vector(0,0,1),3),False)
        cap=self.owner.newObject('Part::Feature','Cap');cap.Shape=Part.makePlane(40,40,App.Vector(-20,-20,10));self.doc.recompute()
        values=self.options(end='Up to shape',taper=4,start='Offset',start_offset=2,offset=-1)
        result,_,_=extrusion.evaluate(self.owner,[(sketch,'')],{'limit':(cap,'')},values)
        expected,_,_=extrusion.evaluate(self.owner,[(sketch,'')],{},self.options(length=7,taper=4,start='Offset',start_offset=2))
        self.assertAlmostEqual(result.Volume,expected.Volume,places=6)
        self.assertAlmostEqual(result.BoundBox.ZMin,2);self.assertAlmostEqual(result.BoundBox.ZMax,9)

    def test_taper_reference_explicit_unsupported_and_unreachable_errors(self):
        sketch=self.circle(4)
        limit=self.owner.newObject('Part::Feature','Limit');limit.Shape=Part.makePlane(30,30,App.Vector(-15,-15,8));self.doc.recompute()
        for output in ('Solid','Sheet'):
            links={'limit':(limit,'Face1')};values=self.options(output=output,end='Up to shape',taper=5)
            limit.Placement.Rotation=App.Rotation(App.Vector(1,0,0),10);self.doc.recompute()
            with self.assertRaisesRegex(ValueError,'parallel'):extrusion.evaluate(self.owner,[(sketch,'')],links,values)
            limit.Placement=App.Placement(App.Vector(0,0,-10),App.Rotation());self.doc.recompute()
            with self.assertRaisesRegex(ValueError,'ahead'):extrusion.evaluate(self.owner,[(sketch,'')],links,values)
            limit.Placement=App.Placement();self.doc.recompute()
            with self.assertRaisesRegex(ValueError,'One side or Two sides'):
                extrusion.evaluate(self.owner,[(sketch,'')],links,dict(values,sides='Symmetric'))

    def test_taper_reference_task_reversal_saved_links_and_recompute(self):
        sketch=self.circle(4);sketch.Placement.Base.z=10;self.doc.recompute()
        xy=next(o for o in self.owner.Origin.OriginFeatures if o.Role=='XY_Plane')
        Gui.Selection.clearSelection();Gui.Selection.addSelection(sketch);task=extrude_task.show()
        task.reverse.setChecked(True);task.end1['kind'].setCurrentText('Up to shape');task.links['limit']=(xy,'')
        task.advanced.header.setChecked(True);QtTest.QTest.qWait(100)
        task.taper.setValue(5);task.taper.committed.emit();task.refresh_fields();task.changed()
        QtTest.QTest.qWait(100)
        self.assertTrue(task.valid,task.status.text());self.assertAlmostEqual(task.result_shape.BoundBox.ZMin,0)
        task.form.findChild(QtWidgets.QPushButton,'ReverseTaper').click()
        QtTest.QTest.qWait(100)
        self.assertEqual(task.values[task.taper],-5);self.assertTrue(task.valid,task.status.text())
        self.assertTrue(task.accept());feature=task.result;name=feature.Name;identity=feature.ID
        self.assertEqual(feature.Extrude_end,'Up to shape');self.assertEqual(extrusion.references(feature)['limit'],(xy,''))
        sketch.Placement.Base.z=14;self.doc.recompute()
        self.assertAlmostEqual(feature.Shape.BoundBox.ZMin,0);self.assertAlmostEqual(feature.Shape.BoundBox.ZMax,14)
        before=feature.Shape.Volume;task=editing.edit_feature(self.doc,feature)
        self.assertEqual(task.end1['kind'].currentText(),'Up to shape');self.assertEqual(task.links['limit'],(xy,''))
        task.advanced.header.setChecked(True);QtTest.QTest.qWait(100);task.form.findChild(QtWidgets.QPushButton,'ReverseTaper').click()
        task.reject();self.assertEqual(feature.ID,identity);self.assertAlmostEqual(feature.Shape.Volume,before)
        file=self.output/'taper-up-to-xy.cadprt';document.save_document(self.doc,file);App.closeDocument(self.doc.Name)
        self.doc=document.open_document(file);feature=self.doc.getObject(name)
        self.assertEqual(feature.Extrude_end,'Up to shape');self.assertEqual(feature.Extrude_taper,-5)
        sketch=planes.flatten(feature.ProfileReferences)[0][0]
        sketch.Placement.Base.z=12;self.doc.recompute();self.assertAlmostEqual(feature.Shape.BoundBox.ZMin,0)
        self.assertAlmostEqual(feature.Shape.BoundBox.ZMax,12)

    def test_taper_reference_add_subtract_and_moving_limit(self):
        target=self.target();sketch=self.circle(2);sketch.Placement.Base.z=6
        cap=self.owner.newObject('Part::Feature','Cap');cap.Shape=Part.makePlane(30,30,App.Vector(-15,-15,10));self.doc.recompute()
        links={'target':(target,''),'limit':(cap,'Face1')}
        feature=extrusion.save(self.doc,[(sketch,'')],links,self.options(operation='Add',end='Up to face',taper=5))
        self.assertTrue(feature.Shape.isValid());self.assertGreater(feature.Shape.Volume,target.Shape.Volume)
        self.assertAlmostEqual(feature.Shape.BoundBox.ZMax,10)
        self.doc.openTransaction('Move stop plane');cap.Placement.Base.z=2;self.doc.recompute();self.doc.commitTransaction()
        self.assertAlmostEqual(feature.Shape.BoundBox.ZMax,12)
        self.doc.undo();self.doc.recompute();self.assertAlmostEqual(feature.Shape.BoundBox.ZMax,10)
        self.doc.redo();self.doc.recompute();self.assertAlmostEqual(feature.Shape.BoundBox.ZMax,12)
        cut_profile=self.circle(1);cut_profile.Placement.Base.z=14;self.doc.recompute()
        xy=next(o for o in self.owner.Origin.OriginFeatures if o.Role=='XY_Plane')
        result,_,_=extrusion.evaluate(self.owner,[(cut_profile,'')],{'target':(feature,''),'limit':(xy,'')},
                                     self.options(operation='Subtract',end='Up to shape',taper=2,reverse=True))
        self.assertTrue(result.isValid());self.assertEqual(len(result.Solids),1);self.assertLess(result.Volume,feature.Shape.Volume)

    def test_holes_curves_and_open_profile_errors(self):
        sketch=self.circle(5);sketch.addGeometry(Part.Circle(App.Vector(),App.Vector(0,0,1),2),False);self.doc.recompute()
        shape,_,_=extrusion.evaluate(self.owner,[(sketch,'')],{},self.options(length=3))
        self.assertAlmostEqual(shape.Volume,63*math.pi)
        shape,_,_=extrusion.evaluate(self.owner,[(sketch,'Edge2')],{},self.options(length=3))
        self.assertAlmostEqual(shape.Volume,12*math.pi)
        open_sketch=modeling.new_sketch(self.doc);open_sketch.addGeometry(Part.LineSegment(App.Vector(),App.Vector(4,0,0)),False);self.doc.recompute()
        before=self.snapshot()
        with self.assertRaisesRegex(ValueError,'open'):self.make(open_sketch)
        self.assertEqual(self.snapshot(),before)

    def test_adjacent_intersection_cells_cut_and_reopen(self):
        from freecad_plus import sketch_regions
        target = self.target()
        sketch = modeling.new_sketch(self.doc)
        sketch.Placement.Base.z = 6
        v = App.Vector
        lines = [Part.LineSegment(v(x,-4,0), v(x,4,0)) for x in (-3,0,3)]
        lines.extend(Part.LineSegment(v(-5,y,0), v(5,y,0)) for y in (-2,2))
        sketch.addGeometry(lines, False)
        self.doc.recompute()
        cells = sketch_regions.partition(self.owner, sketch)
        self.assertEqual(len(cells), 2)
        keys = [sketch_regions.pick(cells, v(x,0,6)) for x in (-2,2)]
        self.assertEqual(len(set(keys)), 2)
        self.assertIsNone(sketch_regions.pick(cells, v(4,0,6)))
        profile = sketch_regions.merged(cells, keys)
        self.assertEqual(len(profile.Faces), 1)
        self.assertAlmostEqual(profile.Area, 24)
        for count in (1,2):
            for operation, sign in (('Add',1),('Subtract',-1)):
                options = self.options(operation=operation, reverse=sign<0, length=3,
                                       regions=','.join(keys[:count]))
                shape,_,_ = extrusion.evaluate(self.owner, [(sketch,'')], {'target':(target,'')}, options)
                self.assertAlmostEqual(shape.Volume, target.Shape.Volume + sign*36*count)
        result = extrusion.save(self.doc, [(sketch,'')], {'target':(target,'')}, options)
        expected = result.Shape.Volume
        name = result.Name
        path = self.output/'Regions.cadprt'
        document.save_document(self.doc, path)
        App.closeDocument(self.doc.Name)
        self.doc = document.open_document(path)
        result = self.doc.getObject(name)
        result.touch()
        self.doc.recompute()
        self.assertFalse(result.ExtrudeError)
        self.assertAlmostEqual(result.Shape.Volume, expected)
        self.assertEqual(extrusion.settings(result)['regions'], ','.join(keys))
        sketch = planes.flatten(result.ProfileReferences)[0][0]
        sketch.addGeometry(Part.LineSegment(v(-4,1,0),v(4,1,0)),False)
        self.doc.recompute()
        self.assertIn('reselect', result.ExtrudeError)

    def test_circular_cells_preserve_inner_wires_and_merge_across_a_chord(self):
        from freecad_plus import sketch_regions
        sketch = self.circle(7)
        for radius in (4,1):
            sketch.addGeometry(Part.Circle(App.Vector(),App.Vector(0,0,1),radius),False)
        self.doc.recompute()
        cells = sketch_regions.partition(self.owner, sketch)
        self.assertEqual(len(cells), 3)
        for x, area in ((6,33),(3,15),(0,1)):
            key = sketch_regions.pick(cells, App.Vector(x,0,0))
            self.assertAlmostEqual(cells[key].Area, area*math.pi)
        sketch.addGeometry(Part.LineSegment(App.Vector(-9,0,0),App.Vector(9,0,0)),False)
        self.doc.recompute()
        cells = sketch_regions.partition(self.owner, sketch)
        self.assertEqual(len(cells), 6)
        self.assertAlmostEqual(sketch_regions.merged(cells, list(cells)).Area, 49*math.pi)

    def test_region_picker_keeps_holes_and_native_edge_references(self):
        sketch=self.circle(5);sketch.addGeometry(Part.Circle(App.Vector(),App.Vector(0,0,1),2),False);self.doc.recompute()
        ring=extrusion.region_references(self.owner,sketch,App.Vector(3,0,0))
        inner=extrusion.region_references(self.owner,sketch,App.Vector())
        self.assertEqual({sub for obj,sub in ring},{'Edge1','Edge2'})
        self.assertEqual(inner,[(sketch,'Edge2')])
        result,_,_=extrusion.evaluate(self.owner,ring,{},self.options(length=2))
        self.assertAlmostEqual(result.Volume,42*math.pi)

    def test_real_commands_and_in_place_accept(self):
        sketch=self.circle();Gui.Selection.clearSelection();Gui.Selection.addSelection(sketch)
        before=self.snapshot();Gui.runCommand('PartDesign_Pad');QtTest.QTest.qWait(100)
        task=extrude_task._active;self.assertIsNotNone(task)
        self.assertEqual(task.refs,[(sketch,'')]);self.assertEqual(self.snapshot()[:2],before[:2])
        self.assertEqual(self.doc.UndoCount,before[-1])
        task.automatic.setChecked(False)
        task.end1['length'].setValue(9)
        self.assertTrue(task.accept())
        feature=task.result;identity=feature.ID
        self.assertAlmostEqual(feature.Shape.BoundBox.ZLength,9)
        task=editing.edit_feature(self.doc,feature)
        self.assertEqual(task.values[task.end1['length']],9)
        task.end1['length'].setValue(4)
        self.assertTrue(task.accept())
        self.assertEqual(feature.ID,identity);self.assertAlmostEqual(feature.Shape.BoundBox.ZLength,4)
        Gui.Selection.clearSelection();Gui.runCommand('PartDesign_Pocket');QtTest.QTest.qWait(100)
        task=extrude_task._active;self.assertEqual(task.mode(),'Subtract');self.assertFalse(task.valid)
        task.reject()

    def test_preview_result_does_not_change_visibility_or_undo(self):
        target=self.target();sketch=self.circle();sketch.Placement.Base.z=6;self.doc.recompute()
        Gui.Selection.clearSelection();Gui.Selection.addSelection(sketch);Gui.Selection.addSelection(target)
        before=self.snapshot();task=extrude_task.show();QtTest.QTest.qWait(100)
        self.assertEqual(task.mode(),'Add');self.assertTrue(task.valid,task.status.text())
        task.modes['Subtract'].click();task.reverse.setChecked(True);task.end1['kind'].setCurrentText('Through all')
        task.display.setCurrentText('Result');QtTest.QTest.qWait(100)
        self.assertTrue(task.valid,task.status.text()+' scene='+repr([str(task.scene.getChild(i).getName()) for i in range(task.scene.getNumChildren())]))
        self.assertLess(task.result_shape.Volume,target.Shape.Volume)
        self.assertEqual(self.snapshot()[:2],before[:2]);self.assertEqual(self.doc.UndoCount,before[-1])
        task.reject();self.assertEqual(self.snapshot(),before)

    def test_task_cleanup_on_document_close(self):
        sketch=self.circle();Gui.Selection.clearSelection();Gui.Selection.addSelection(sketch)
        task=extrude_task.show();App.closeDocument(self.doc.Name);QtTest.QTest.qWait(100)
        self.assertTrue(task.closed);self.assertIsNone(extrude_task._active)
        from freecad_plus import display
        self.assertFalse(display._task_hidden)

    def test_target_body_transform_and_native_pattern_polarity(self):
        target=self.target();body=target.getParentGeoFeatureGroup()
        body.Placement=App.Placement(App.Vector(20,3,0),App.Rotation(App.Vector(0,0,1),30))
        sketch=self.circle(1);sketch.Placement.Base=App.Vector(20,3,6);self.doc.recompute()
        feature=self.make(sketch,{'target':(target,'')},operation='Subtract',length=2,reverse=True)
        self.assertAlmostEqual(feature.Shape.Volume,target.Shape.Volume-2*math.pi)
        # Native consumers query the managed operation's polarity, not the
        # FeatureAddSubPython class's default additive value.
        pattern=body.newObject('PartDesign::LinearPattern','Pattern')
        pattern.Originals=[feature];pattern.Direction=(body.Origin.OriginFeatures[0],[''])
        pattern.Length=3;pattern.Occurrences=2
        self.doc.recompute()
        self.assertNotIn('Invalid',pattern.State)
        self.assertAlmostEqual(pattern.Shape.Volume,target.Shape.Volume-4*math.pi,places=5,
                               msg=repr([(o.Name,str(o.Placement),str(o.Shape.BoundBox)) for o in (body,target,feature,pattern)])+' tool='+str(feature.AddSubShape.BoundBox))

    def test_rejection_is_atomic(self):
        target=self.target();sketch=self.circle();sketch.Placement.Base=App.Vector(30,0,0);self.doc.recompute()
        before=self.snapshot()
        for opts in (dict(length=float('nan')),dict(length=-2),dict(operation='Subtract',length=2),dict(operation='Add',length=2)):
            with self.assertRaises(ValueError):self.make(sketch,{'target':(target,'')},**opts)
            self.assertEqual(self.snapshot(),before)

    def open_length_editor(self):
        """Wait for the real task to become visible before sending keyboard input."""
        task = extrude_task.show()
        field = task.end1['length']
        editor = field._formula_controller.formula
        timer = QtCore.QElapsedTimer()
        timer.start()
        while not editor.isVisible() and timer.elapsed() < 4000:
            QtTest.QTest.qWait(15)
        self.assertTrue(editor.isVisible(), 'Extrude length editor was never shown')
        self.assertTrue(editor.isEnabled())
        # An isolated desktop has no foreground window manager to activate
        # the new document. Set Qt's active window before the first focus event.
        if not editor.window().isActiveWindow():
            QtWidgets.QApplication.setActiveWindow(editor.window())
        self.assertTrue(editor.window().isActiveWindow())
        editor.setFocus()
        self.assertTrue(editor.hasFocus(), 'Unable to begin editing Extrude length')
        editor.selectAll()
        return task, field, editor

    def test_background_setup_preserves_numeric_draft(self):
        from freecad_plus import dimension_actions
        sketch=self.circle();Gui.Selection.clearSelection();Gui.Selection.addSelection(sketch)
        before=self.snapshot()
        task,field,editor=self.open_length_editor()
        self.assertTrue(field.property('PlusDimensionActions'))
        parent=editor.parentWidget()
        commits=QtTest.QSignalSpy(field.committed);revision=task.revisions
        QtTest.QTest.keyClicks(editor,'12.5');dimension_actions.scan();QtTest.QTest.qWait(100)
        self.assertTrue(editor.hasFocus(),'Background task/editor setup stole input focus')
        self.assertEqual(editor.parentWidget(),parent);self.assertIn('12.5',editor.toPlainText())
        self.assertEqual(commits.count(),0);self.assertEqual(task.revisions,revision)
        self.assertNotEqual(task.values[field],12.5)
        task.refresh_button.setFocus();QtTest.QTest.qWait(100)
        self.assertEqual(commits.count(),1);self.assertEqual(task.values[field],12.5)
        self.assertEqual(task.revisions,revision+1);self.assertTrue(task.refresh_button.hasFocus())
        task.automatic.setChecked(False);editor.setFocus();editor.selectAll();QtTest.QTest.keyClicks(editor,'7')
        task.profiles.setFocus();QtTest.QTest.qWait(100)
        self.assertEqual(task.values[field],7);self.assertEqual(task.revisions,revision+1)
        task.refresh_button.click();self.assertEqual(task.revisions,revision+2)
        self.assertEqual(App.ActiveDocument,self.doc);task.reject();self.assertEqual(self.snapshot(),before)

    def test_shared_task_prefill_blur_manual_and_cancel(self):
        sketch=self.circle();Gui.Selection.clearSelection();Gui.Selection.addSelection(sketch)
        before=self.snapshot()
        task,field,editor=self.open_length_editor()
        self.assertTrue(task.valid,task.status.text())
        self.assertTrue(all(isinstance(w,QtWidgets.QRadioButton) for w in task.modes.values()))
        revision=task.revisions
        QtTest.QTest.keyClicks(editor,'12.5');QtTest.QTest.qWait(60)
        self.assertEqual(task.revisions,revision)
        task.refresh_button.setFocus();QtTest.QTest.qWait(100)
        self.assertEqual(task.values[field],12.5);self.assertEqual(task.revisions,revision+1)
        task.automatic.setChecked(False);editor.setFocus();editor.selectAll();QtTest.QTest.keyClicks(editor,'7')
        task.profiles.setFocus();QtTest.QTest.qWait(60)
        self.assertEqual(task.revisions,revision+1)
        task.reject();self.assertEqual(self.snapshot(),before)
        feature=self.make(sketch,length=7,start='Offset',start_offset=2)
        before=self.snapshot();task=editing.edit_feature(self.doc,feature)
        self.assertEqual(task.values[task.end1['length']],7);self.assertEqual(task.values[task.start_offset],2)
        task.reject();self.assertEqual(self.snapshot(),before)

    def test_save_reopen_fixture_with_downstream(self):
        sketch=self.circle(5);feature=self.make(sketch,length=6)
        next_sketch=modeling.new_sketch(self.doc);next_sketch.Placement.Base.z=6
        next_sketch.addGeometry(Part.Circle(App.Vector(),App.Vector(0,0,1),2),False);self.doc.recompute()
        child=modeling.extrude(self.doc,next_sketch,3,operation='add',target=feature)
        self.make(sketch,feature=feature,length=7)
        self.assertTrue(child.Shape.isValid());self.assertNotIn('Invalid',child.State)
        document.save_document(self.doc,self.output/'Extrude.cadprt')
        (self.output/'expected.json').write_text(json.dumps({'feature':feature.Name,'id':feature.ID,'child':child.Name,'sketch':sketch.Name}))

    def test_external_extrude_is_source_owned_and_persistent(self):
        document.save_document(self.doc,self.output/'Assembly.cadprt')
        source=document.new_document('ExtrudeSource')
        # The imported catalog includes its default part as well as unused definitions.
        document.validate(source).Definitions[0].Label='Extrude source part'
        definition=hierarchy.create_definition(source,'External extrusion')
        document.save_document(source,self.output/'Source.cadprt')
        external.import_file(self.doc,source);App.setActiveDocument(self.doc.Name)
        editing.edit_unused(self.doc,definition)
        sketch=self.circle();before=self.snapshot(source);assembly=self.snapshot()
        feature=self.make(sketch,length=7,start='Offset',start_offset=2)
        self.assertEqual(feature.Document,source);self.assertEqual(extrusion.owner(feature),definition)
        self.assertEqual(self.snapshot()[:-1],assembly[:-1])
        # Native cross-document transactions add a linked Undo record in the
        # assembly too, without changing its owned objects or hierarchy.
        self.assertEqual(self.doc.UndoCount,assembly[-1]+1)
        self.assertEqual(self.doc.UndoNames[0],'-> Extrude')
        self.assertEqual(source.UndoCount,before[-1]+1)
        name=feature.Name;identity=feature.ID
        source.undo();source.recompute();self.assertEqual(self.snapshot(source),before)
        source.redo();source.recompute();feature=source.getObject(name)
        task=editing.edit_feature(self.doc,feature)
        self.assertEqual(task.values[task.start_offset],2);task.reject()
        document.save_document(source);document.save_document(self.doc)
        (self.output/'expected.json').write_text(json.dumps({'feature':name,'id':identity,'definition':definition.Name}))

    def test_operation_rerouting_and_cycles_preserve_identity(self):
        target=self.target();sketch=self.circle();sketch.Placement.Base.z=6;self.doc.recompute()
        feature=self.make(sketch,{'target':(target,'')},operation='Add',length=3)
        identity=feature.ID;old_body=feature.getParentGeoFeatureGroup()
        self.make(sketch,feature=feature,length=3)
        self.assertEqual(feature.ID,identity);self.assertNotEqual(feature.getParentGeoFeatureGroup(),old_body)
        self.assertEqual(old_body.Tip,target);self.assertTrue(target.Visibility)
        self.assertAlmostEqual(feature.Shape.Volume,12*math.pi)
        self.make(sketch,{'target':(target,'')},feature,operation='Add',length=3)
        self.assertEqual(feature.ID,identity);self.assertEqual(feature.getParentGeoFeatureGroup(),old_body)
        before=self.snapshot()
        with self.assertRaisesRegex(ValueError,'itself'):
            self.make(sketch,{'target':(feature,'')},feature,operation='Add',length=3)
        self.assertEqual(self.snapshot(),before)


def verify_fresh_process(output):
    folder=Path(output)/'test_save_reopen_fixture_with_downstream'
    expected=json.loads((folder/'expected.json').read_text())
    doc=document.open_document(folder/'Extrude.cadprt')
    feature=doc.getObject(expected['feature']);sketch=doc.getObject(expected['sketch']);child=doc.getObject(expected['child'])
    assert extrusion.is_extrusion(feature) and feature.ID==expected['id']
    assert feature.Extrude_length==7 and feature.Shape.isValid()
    from freecad_plus import isolation
    definition=extrusion.owner(feature)
    occurrences=isolation.occurrences(doc,definition)
    if occurrences:editing.edit(occurrences[0])
    else:editing.edit_unused(doc,definition)
    task=editing.edit_feature(doc,feature)
    assert task.values[task.end1['length']]==7
    task.reject()
    top=next('Face'+str(i+1) for i,face in enumerate(feature.Shape.Faces)
             if isinstance(face.Surface,Part.Plane) and abs(face.CenterOfMass.z-7)<1e-7)
    plane=planes.save(doc,[(feature,top)])
    values=extrusion.settings(feature);values['length']=8
    extrusion.save(doc,planes.flatten(feature.ProfileReferences),extrusion.references(feature),values,feature)
    assert abs(plane.Placement.Base.z-8)<1e-7 and not plane.PlaneError
    sketch.setDatum(0,App.Units.Quantity('6 mm'));doc.recompute()
    assert feature.Shape.isValid() and child.Shape.isValid() and 'Invalid' not in child.State
    App.closeDocument(doc.Name)
    folder=Path(output)/'test_external_extrude_is_source_owned_and_persistent'
    expected=json.loads((folder/'expected.json').read_text())
    doc=document.open_document(folder/'Assembly.cadprt')
    source=next(d for d in App.listDocuments().values() if d!=doc)
    feature=source.getObject(expected['feature']);definition=source.getObject(expected['definition'])
    assert feature.ID==expected['id'] and feature.Shape.isValid()
    assert abs(feature.Shape.BoundBox.ZMin-2)<1e-7 and abs(feature.Shape.BoundBox.ZMax-9)<1e-7
    editing.edit_unused(doc,definition)
    task=editing.edit_feature(doc,feature)
    assert task.values[task.start_offset]==2
    task.reject()
    App.closeDocument(doc.Name);App.closeDocument(source.Name)
