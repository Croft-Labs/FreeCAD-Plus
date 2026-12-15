# SPDX-License-Identifier: LGPL-2.1-or-later
"""Saved edit contexts through real feature tasks, native sketches and file IO."""
import json
import unittest
from types import SimpleNamespace
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtTest
from freecad_plus import document, modeling, editing, panel, extrude_task, part_copy
from freecad_plus import feature_visibility as visibility
from TestFeatureCenteredModeling import TestFeatureCenteredModeling


class TestFeatureVisibility(unittest.TestCase):
    setUp = TestFeatureCenteredModeling.setUp

    def tearDown(self):
        if extrude_task._active: extrude_task._active.reject()
        if Gui.editDocument(): Gui.editDocument().resetEdit()
        Gui.Control.closeDialog()
        if visibility._active: visibility.end(visibility._active.token)
        TestFeatureCenteredModeling.tearDown(self)

    def sketch(self, label, x=0):
        obj = modeling.new_sketch(self.doc); obj.Label = label
        obj.addGeometry(Part.Circle(App.Vector(x,0,0), App.Vector(0,0,1), 3), False)
        self.doc.recompute()
        return obj

    def fixture(self):
        a = self.sketch('Profile'); b = self.sketch('Guide', 14); c = self.sketch('Hidden', 28)
        a.Visibility = b.Visibility = True; c.Visibility = False
        return a, b, c

    def create(self):
        a,b,c = self.fixture()
        Gui.Selection.clearSelection(); Gui.Selection.addSelection(a)
        task = extrude_task.show()
        self.assertTrue(task.accept())
        return task.result, a,b,c

    def test_create_reopen_cancel_and_outside_scene(self):
        feature,a,b,c = self.create()
        self.assertIn(visibility.PROPERTY, feature.PropertiesList)
        a.Visibility = b.Visibility = False; c.Visibility = True
        before = visibility.snapshot(self.owner)
        task = extrude_task.show(feature)
        self.assertTrue(a.Visibility); self.assertTrue(b.Visibility); self.assertFalse(c.Visibility)
        old = getattr(feature, visibility.PROPERTY)
        visibility.toggle(self.owner, ((b,),), False)
        task.reject()
        self.assertEqual(before, visibility.snapshot(self.owner))
        self.assertEqual(old, getattr(feature, visibility.PROPERTY))
        task = extrude_task.show(feature); self.assertTrue(b.Visibility); task.reject()

    def test_accept_updates_context_and_undo_restores_previous(self):
        feature,a,b,c = self.create()
        old = getattr(feature, visibility.PROPERTY)
        task = extrude_task.show(feature)
        visibility.toggle(self.owner, ((b,),), False)
        task.end1['length'].setValue(15)
        self.assertTrue(task.accept())
        self.assertFalse(visibility.read(feature,self.owner)[b])
        self.assertTrue(b.Visibility)
        self.doc.undo()
        self.assertEqual(old, getattr(feature, visibility.PROPERTY))
        self.doc.redo()
        self.assertFalse(visibility.read(feature,self.owner)[b])

    def test_save_reopen_and_deleted_reused_name(self):
        feature,a,b,c = self.create()
        path = self.output/'visibility.cadprt'; self.doc.recompute(); self.doc.saveAs(str(path))
        names = (self.owner.Name,feature.Name,b.Name,c.Name)
        App.closeDocument(self.doc.Name); self.doc = App.openDocument(str(path))
        self.owner,feature,b,c = [self.doc.getObject(name) for name in names]
        self.assertTrue(visibility.read(feature,self.owner)[b])
        b.Label = 'Renamed guide'
        self.assertTrue(visibility.read(feature,self.owner)[b])
        name = c.Name; self.doc.removeObject(name)
        replacement = self.owner.newObject('Sketcher::SketchObject', name)
        self.assertNotIn(replacement, visibility.read(feature,self.owner))

    def test_native_sketch_exit_and_reopen(self):
        a,b,c = self.fixture(); a.Visibility = False
        panel.show_panel()
        before = visibility.snapshot(self.owner)
        editing.edit_feature(self.doc, a); QtTest.QTest.qWait(100)
        visibility.toggle(self.owner, ((b,),), False)
        self.assertTrue(panel.history_visible(self.owner,a)); self.assertFalse(b.Visibility)
        Gui.activeDocument().resetEdit(); Gui.Control.closeDialog()
        self.assertEqual(before, visibility.snapshot(self.owner))
        self.assertFalse(visibility.read(a,self.owner)[b])
        editing.edit_feature(self.doc, a); QtTest.QTest.qWait(100)
        self.assertTrue(panel.history_visible(self.owner,a)); self.assertFalse(b.Visibility)
        Gui.activeDocument().resetEdit(); Gui.Control.closeDialog()
        self.assertEqual(before, visibility.snapshot(self.owner))

    def test_new_native_sketch(self):
        a,b,c = self.fixture(); panel.show_panel()
        sketch = modeling.begin_sketch()
        visibility.toggle(self.owner, ((b,),), False)
        Gui.activeDocument().resetEdit(); Gui.Control.closeDialog()
        self.assertIn(visibility.PROPERTY, sketch.PropertiesList)
        self.assertFalse(visibility.read(sketch,self.owner)[b]); self.assertTrue(b.Visibility)

    def test_part_copy_maps_context_to_copied_objects(self):
        feature,a,b,c = self.create()
        copied = part_copy.copy(self.doc,self.owner,'Independent copy')
        new_feature = next(o for o in document.history(self.doc,copied) if visibility.PROPERTY in o.PropertiesList)
        states = visibility.read(new_feature,copied)
        new_guide = next(o for o in states if o.isDerivedFrom('Sketcher::SketchObject') and o.GeometryCount and abs(o.Geometry[0].Center.x-14)<1e-8)
        self.assertNotEqual(new_guide,b); self.assertTrue(states[new_guide])
        self.assertNotIn(b,states)

    def test_multi_result_apply_retains_accepted_state_on_cancel(self):
        a,b,c = self.fixture()
        task = SimpleNamespace(doc=self.doc,owner=self.owner,feature=None)
        visibility.begin(task)
        visibility.toggle(self.owner, ((b,),), False)
        visibility._active.committing = 1
        with document.transaction(self.doc,'Create two results'):
            first = self.owner.newObject('Part::Feature','First'); first.Shape=Part.makeBox(2,2,2)
            second = self.owner.newObject('Part::Feature','Second'); second.Shape=Part.makeBox(3,3,3)
        for feature in (first,second): self.assertFalse(visibility.read(feature,self.owner)[b])
        visibility.toggle(self.owner, ((b,),), True)
        visibility.end(task)
        for feature in (first,second): self.assertFalse(visibility.read(feature,self.owner)[b])
        self.assertTrue(b.Visibility)

    def test_failed_transaction_does_not_save_context(self):
        feature,a,b,c = self.create(); old=getattr(feature,visibility.PROPERTY)
        task = extrude_task.show(feature)
        visibility.toggle(self.owner, ((b,),), False)
        visibility._active.committing = 1
        with self.assertRaisesRegex(ValueError,'failed'):
            with document.transaction(self.doc,'Failed feature edit'):
                raise ValueError('failed')
        self.assertEqual(old,getattr(feature,visibility.PROPERTY))
        self.assertFalse(b.Visibility); task.reject(); self.assertTrue(b.Visibility)

    def test_no_recompute_links_or_context_on_cancelled_creation(self):
        a,b,c = self.fixture(); before = set(self.doc.Objects)
        Gui.Selection.clearSelection(); Gui.Selection.addSelection(a)
        task = extrude_task.show(); visibility.toggle(self.owner, ((b,),), False)
        task.reject(); self.assertEqual(before,set(self.doc.Objects)); self.assertTrue(b.Visibility)
        self.assertFalse(any(visibility.PROPERTY in o.PropertiesList for o in before))

    def test_new_objects_keep_current_state_and_legacy_first_edit(self):
        feature,a,b,c = self.create(); feature.removeProperty(visibility.PROPERTY)
        task=extrude_task.show(feature); self.assertTrue(b.Visibility)
        self.assertTrue(task.accept())
        added=self.sketch('Added later',42); added.Visibility=True
        task=extrude_task.show(feature); self.assertTrue(added.Visibility); task.reject()

    def test_immediate_compound_records_context_in_its_undo_step(self):
        from freecad_plus import operation_task
        a,b,c=self.fixture()
        Gui.Selection.clearSelection(); Gui.Selection.addSelection(a); Gui.Selection.addSelection(b)
        task=operation_task.OperationTask('Part_Compound')
        Gui.Control.showDialog(task);panel.begin_feature_task(task)
        visibility.toggle(self.owner, ((c,),), True)
        undo=self.doc.UndoCount
        self.assertTrue(task.accept())
        self.assertEqual(self.doc.UndoCount,undo+1)
        result=task.results[0]
        self.assertTrue(visibility.read(result,self.owner)[c]);self.assertFalse(c.Visibility)

    def test_separate_outputs_are_picked_as_owned_bodies_for_compound(self):
        from freecad_plus import appearance, extrude_outputs, operation_task
        sketch = self.sketch('Contacts')
        sketch.addGeometry(Part.Circle(App.Vector(12,0,0), App.Vector(0,0,1), 3), False)
        self.doc.recompute()
        Gui.Selection.clearSelection()
        Gui.Selection.addSelection(sketch)
        task = extrude_task.show()
        self.assertTrue(task.accept())
        feature = task.result
        outputs = extrude_outputs.whole_outputs(self.owner, feature)
        self.assertEqual(len(outputs), 2)
        appearance.apply(self.owner, [(outputs[0],None)], (1.,0.,0.))
        appearance.apply(self.owner, [(outputs[1],None)], (0.,0.,1.))
        Gui.Selection.clearSelection()
        Gui.Selection.addSelection(feature)
        task = operation_task.OperationTask('Part_Compound')
        bodies = [obj.getParentGeoFeatureGroup() for obj in outputs]
        self.assertEqual(task.objects, bodies)
        Gui.Control.showDialog(task)
        panel.begin_feature_task(task)
        self.assertTrue(task.accept())
        result = task.results[0]
        self.assertEqual(result.Links, bodies)
        self.assertEqual(len(result.Shape.Solids), 2)
        self.assertTrue(all(not body.Visibility for body in bodies))
        self.assertEqual([m.DiffuseColor for m in appearance.materials(result)],
                         [m.DiffuseColor for obj in outputs for m in appearance.materials(obj)])
        appearance.apply(self.owner, [(result,None)], (0.,1.,0.))
        self.assertTrue(appearance.apply(self.owner, [(result,None)], members=True))
        original = [m.DiffuseColor for obj in outputs for m in appearance.materials(obj)]
        self.assertEqual([m.DiffuseColor for m in appearance.materials(result)], original)
        self.assertTrue(appearance.apply(self.owner, [(result,None)], mode='Shaded'))
        self.assertEqual(result.ViewObject.DisplayMode, 'Shaded')
        self.assertEqual([m.DiffuseColor for m in appearance.materials(result)], original)
        with self.assertRaises(ValueError):
            appearance.apply(self.owner, [(result,1)], mode='Flat Lines')
        self.assertEqual(result.ViewObject.DisplayMode, 'Shaded')

    def test_native_space_visibility_and_primitive_creation(self):
        from PySide6 import QtWidgets
        a,b,c=self.fixture();panel.show_panel()
        editing.edit_feature(self.doc,a)
        b.ViewObject.Visibility=False;QtTest.QTest.qWait(30)
        Gui.activeDocument().resetEdit();Gui.Control.closeDialog()
        self.assertFalse(visibility.read(a,self.owner)[b]);self.assertTrue(b.Visibility)
        Gui.Selection.clearSelection();Gui.runCommand('Part_Primitives');QtTest.QTest.qWait(80)
        dock=Gui.getMainWindow().findChild(QtWidgets.QDockWidget,'Tasks')
        dock.findChild(QtWidgets.QComboBox,'PrimitiveTypeCB').setCurrentIndex(1)
        visibility.toggle(self.owner,((c,),),True)
        before={o.ID for o in self.doc.Objects};undo=self.doc.UndoCount
        buttons=next(w for w in dock.findChildren(QtWidgets.QDialogButtonBox)
                     if w.isVisible() and w.button(QtWidgets.QDialogButtonBox.Ok))
        buttons.button(QtWidgets.QDialogButtonBox.Ok).click();QtTest.QTest.qWait(50)
        result=next(o for o in self.doc.Objects if o.ID not in before and hasattr(o,'Shape'))
        self.assertTrue(visibility.read(result,self.owner)[c])
        self.assertEqual(self.doc.UndoCount,undo+1)
        Gui.Control.closeDialog();QtTest.QTest.qWait(40)
        self.assertFalse(c.Visibility)
