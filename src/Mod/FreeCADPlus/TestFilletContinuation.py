# SPDX-License-Identifier: LGPL-2.1-or-later
"""Selection-driven continuation, persistence and failure presentation."""
import os
import unittest
from pathlib import Path
import FreeCAD as App
import FreeCADGui as Gui
import Part
from freecad_plus import document, editing, dressup, dressup_task, planes


def stepped_shape(height=30):
    points=[App.Vector(x,y,0) for x,y in [(0,0),(20,0),(24,20),(-4,20),(0,0)]]
    wall=Part.Face(Part.makePolygon(points)).extrude(App.Vector(0,0,height))
    return wall.fuse(Part.makeBox(28,4,25,App.Vector(-4,20,0))).removeSplitter()


def side_edges(shape,x=24):
    edges=[('Edge'+str(i),e.Length) for i,e in enumerate(shape.Edges,1)
           if all(abs(v.Point.x-x)<1e-7 and abs(v.Point.y-20)<1e-7 for v in e.Vertexes)]
    return [name for name,_ in sorted(edges,key=lambda item:-item[1])]


class TestFilletContinuation(unittest.TestCase):
    def setUp(self):
        if 'PLUS_TEST_DIR' not in os.environ:self.skipTest('Needs isolated validation directory')
        self.before=set(App.listDocuments());self.doc=document.new_document('ContinuationFixture')
        self.owner=document.validate(self.doc).Definitions[0]
        editing.edit((document.validate(self.doc).Group[0],))
        self.body=self.owner.newObject('PartDesign::Body','Body')
        self.base=self.body.newObject('PartDesign::Feature','Source');self.base.Shape=stepped_shape()
        self.doc.recompute();self.low,self.high=side_edges(self.base.Shape);self.task=None

    def tearDown(self):
        if self.task and not self.task.closed:self.task.reject()
        Gui.Selection.clearSelection()
        for name in set(App.listDocuments())-self.before:App.closeDocument(name)

    def values(self,**values):return dict(dressup.DEFAULTS,**dict(radius=.5,**values))
    def refs(self,names):return [(self.base,name) for name in names]
    def evaluate(self,names,**values):return dressup.evaluate(self.owner,self.refs(names),{'target':(self.base,'')},self.values(**values))[0]
    def assert_solid(self,shape):
        self.assertTrue(shape.isValid());self.assertEqual(len(shape.Solids),1);shape.check(True)
    def show(self,names):
        Gui.Selection.clearSelection();self.task=dressup_task.show();task=self.task
        task.ready=False;task.refs=self.refs(names);task.links={'target':(self.base,'')}
        task.dimensions['radius'].setValue(.5);task.values[task.dimensions['radius']]=.5
        task.ready=True;task.refresh_fields();task.changed();task.render();return task

    def test_selection_order_and_single_lower_have_identical_profile(self):
        shapes=[self.evaluate(names) for names in ([self.low],[self.low,self.high],[self.high,self.low])]
        for shape in shapes:
            self.assert_solid(shape);self.assertAlmostEqual(shape.Volume,shapes[0].Volume,places=8)
            cylinders=[f for f in shape.Faces if isinstance(f.Surface,Part.Cylinder)]
            self.assertTrue(any(abs(f.Surface.Radius-.5)<1e-7 and f.BoundBox.ZLength>29.9 for f in cylinders))
        self.assertLess(shapes[0].Volume,self.base.Shape.Volume)

    def test_upper_only_remains_native_local_blend(self):
        result=self.evaluate([self.high]);native=self.base.Shape.makeFillet(.5,[self.base.Shape.getElement(self.high)])
        self.assert_solid(result);self.assertAlmostEqual(result.Volume,native.Volume,places=7)
        cylinders=[f for f in result.Faces if isinstance(f.Surface,Part.Cylinder)]
        self.assertTrue(cylinders);self.assertTrue(all(f.BoundBox.ZMin>24 for f in cylinders))

    def test_opposite_sides_and_multiple_profiles(self):
        other,_=side_edges(self.base.Shape,-4)
        one=self.evaluate([self.low]);opposite=self.evaluate([other]);both=self.evaluate([self.low,other])
        for shape in (one,opposite,both):self.assert_solid(shape)
        self.assertAlmostEqual(one.Volume,opposite.Volume,places=7)
        self.assertAlmostEqual(self.base.Shape.Volume-both.Volume,2*(self.base.Shape.Volume-one.Volume),places=7)

    def test_transformed_body_and_save_preserve_world_geometry(self):
        self.body.Placement=App.Placement(App.Vector(18,-7,4),App.Rotation(App.Vector(1,2,3),37));self.doc.recompute()
        expected=self.evaluate([self.low]);feature=dressup.save(self.doc,self.refs([self.low]),{},self.values())
        actual=planes.shape(self.owner,(feature,''));self.assert_solid(actual)
        self.assertAlmostEqual(actual.Volume,expected.Volume,places=6)
        self.assertLess(actual.Solids[0].CenterOfMass.distanceToPoint(expected.Solids[0].CenterOfMass),1e-6)

    def test_large_radius_and_failed_accept_are_atomic(self):
        task=self.show([self.low]);before=(self.doc.UndoCount,len(self.doc.Objects),self.base.Shape.Volume)
        task.dimensions['radius'].setValue(1000);task.commit_numbers()
        self.assertFalse(task.valid);self.assertIsNone(task.result_shape);self.assertIsNotNone(task.profile_highlight)
        self.assertFalse(task.accept())
        self.assertEqual(before,(self.doc.UndoCount,len(self.doc.Objects),self.base.Shape.Volume))

    def test_highlights_survive_failure_manual_focus_and_recovery(self):
        task=self.show([self.low,self.high]);self.assertTrue(task.valid)
        task.dimensions['radius'].setValue(1000);task.commit_numbers();task.render();self.assertFalse(task.valid)
        self.assertIsNotNone(task.profile_highlight);self.assertGreaterEqual(task.scene.findChild(task.backend.inputs),0)
        task.automatic.setChecked(False);task.activate_list();self.assertIsNotNone(task.profile_highlight)
        task.visible.setChecked(False);self.assertIsNotNone(task.profile_highlight)
        task.dimensions['radius'].setValue(.5);task.commit_numbers();task.render()
        self.assertIsNotNone(task.profile_highlight)  # Preview Off retains inputs, without evaluating geometry.
        task.visible.setChecked(True);task.render();self.assertTrue(task.valid)
        task.profiles.item(0).setSelected(True);task.remove_profile();self.assertEqual(len(task.refs),1)
        task.clear_profile();self.assertIsNone(task.profile_highlight);self.assertIsNone(task.overlay)
        task.reject();self.assertTrue(task.closed)

    def test_save_reopen_recompute_undo_and_source_update(self):
        feature=dressup.save(self.doc,self.refs([self.low]),{},self.values());name=feature.Name;volume=feature.Shape.Volume
        self.assertEqual(feature.DressUp_continuation,'CollinearProfile1')
        self.doc.undo();self.assertIsNone(self.doc.getObject(name));self.doc.redo();self.doc.recompute()
        feature=self.doc.getObject(name);self.assertAlmostEqual(feature.Shape.Volume,volume,places=7)
        self.base.Shape=stepped_shape(32);self.doc.recompute();self.assert_solid(feature.Shape)
        path=Path(os.environ['PLUS_TEST_DIR'])/'Continuation.cadprt';document.save_document(self.doc,path)
        App.closeDocument(self.doc.Name);self.doc=App.openDocument(str(path));feature=self.doc.getObject(name)
        feature.touch();self.doc.recompute();self.assert_solid(feature.Shape)
        self.assertEqual(feature.DressUp_continuation,'CollinearProfile1');self.assertFalse(feature.DressUpError)

    def test_legacy_feature_keeps_native_recipe_on_edit(self):
        feature=dressup.save(self.doc,self.refs([self.high]),{},self.values(continuation='Native'))
        feature.removeProperty('DressUp_continuation');feature.touch();self.doc.recompute();volume=feature.Shape.Volume
        self.assertEqual(dressup.settings(feature)['continuation'],'Native')
        self.task=dressup_task.show(feature);self.assertEqual(self.task.settings()['continuation'],'Native')
        self.task.reject();self.assertNotIn('DressUp_continuation',feature.PropertiesList)
        dressup.save(self.doc,self.refs([self.high]),{},dressup.settings(feature),feature)
        self.assertEqual(feature.DressUp_continuation,'Native');self.assertAlmostEqual(feature.Shape.Volume,volume,places=7)

    def test_formula_radius_survives_task_accept_and_reopen(self):
        from freecad_plus import dimension_actions
        task=self.show([self.low]);field=task.dimensions['radius'];dimension_actions.attach(field)
        controller=field._formula_controller;controller.formula.setPlainText('1 mm / 2');self.assertTrue(controller.commit())
        task.commit_numbers();self.assertTrue(task.accept());feature=task.result;self.assertEqual(feature.DressUp_radius,.5)
        self.task=dressup_task.show(feature);self.task.render();self.assertEqual(self.task.dimensions['radius'].value(),.5)
        self.assertEqual(self.task.settings()['continuation'],'CollinearProfile1');self.assertTrue(self.task.valid)

    def test_faces_all_edges_and_chamfer_keep_native_route(self):
        self.base.Shape=Part.makeBox(12,12,12);self.doc.recompute()
        for names,values in [(['Face1'],{}),([],{'all_edges':True}),(['Edge1'],{'kind':'Chamfer'})]:
            current=self.evaluate(names,**values);native=self.evaluate(names,continuation='Native',**values)
            self.assert_solid(current);self.assertAlmostEqual(current.Volume,native.Volume,places=8)

    def test_concave_step_retains_native_semantics(self):
        from freecad_plus import fillet_continuation
        points=[App.Vector(x,y,0) for x,y in [(0,0),(20,0),(16,20),(0,20),(0,0)]]
        wall=Part.Face(Part.makePolygon(points)).extrude(App.Vector(0,0,30))
        shape=wall.fuse(Part.makeBox(16,4,25,App.Vector(0,20,0))).removeSplitter()
        low,high=side_edges(shape,16)
        _,remaining,continued=fillet_continuation.apply(shape,[low,high],.5,True)
        self.assertFalse(continued);self.assertEqual(remaining,[low,high])

    def test_unrelated_native_edge_can_share_continued_operation(self):
        # The bottom front edge is disjoint from the rear collinear ridges.
        edge=next('Edge'+str(i) for i,e in enumerate(self.base.Shape.Edges,1)
                  if all(abs(v.Point.y)<1e-7 and abs(v.Point.z)<1e-7 for v in e.Vertexes))
        result=self.evaluate([self.low,edge]);self.assert_solid(result)
        self.assertLess(result.Volume,self.evaluate([self.low]).Volume)
