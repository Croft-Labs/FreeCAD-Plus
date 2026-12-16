# SPDX-License-Identifier: LGPL-2.1-or-later
"""Copy exact results in the edited component using the native geometry kernel."""
import unittest
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore, QtTest
import TestDerivedGeometry as fixtures
from freecad_plus import appearance, clone_task, copy_geometry as copy, derived_geometry as derived
from freecad_plus import document, editing, planes


class TestCopyBodies(unittest.TestCase):
    setUp = fixtures.TestDerivedGeometry.setUp
    tearDown = fixtures.TestDerivedGeometry.tearDown
    ref = fixtures.TestDerivedGeometry.ref

    def box(self, x=0):
        box = self.owner.newObject('Part::Box', 'Box')
        box.Placement = App.Placement(App.Vector(x, 0, 0), App.Rotation())
        self.doc.recompute()
        return box

    def test_link_and_snapshot_survive_reopen(self):
        box = self.box()
        box.ViewObject.ShapeColor = (1., 0., 0.)
        colors = appearance.materials(box)
        colors[1].DiffuseColor = (0., 0., 1.)
        colors[1].Transparency = 0.4
        box.ViewObject.ShapeAppearance = colors
        linked, = copy.save(self.doc, [(box, '')])
        frozen, = copy.save(self.doc, [(box, '')], associative=False)
        self.assertNotIn(box, frozen.OutListRecursive)
        self.assertEqual(derived.saved_refs(linked), [(box, '')])
        self.assertEqual(derived.saved_refs(frozen), [])
        box.Length = 13
        self.doc.recompute()
        self.assertAlmostEqual(linked.Shape.Volume, 1300)
        self.assertAlmostEqual(frozen.Shape.Volume, 1000)
        for item in (linked, frozen):
            self.assertAlmostEqual(appearance.materials(item)[1].Transparency, .4, places=5)
        path = self.out / 'Copies.cadprt'
        document.save_document(self.doc, path)
        keys = box.Name, linked.Name, frozen.Name
        App.closeDocument(self.doc.Name)
        self.doc = document.open_document(path)
        box, linked, frozen = [self.doc.getObject(k) for k in keys]
        box.Length = 15
        self.doc.recompute()
        self.assertAlmostEqual(linked.Shape.Volume, 1500)
        self.assertAlmostEqual(frozen.Shape.Volume, 1000)
        self.assertAlmostEqual(appearance.materials(frozen)[1].Transparency, .4, places=5)

    def test_placement_batch_edit_and_undo(self):
        box = self.box()
        before = self.doc.UndoCount
        self.assertTrue(box.Visibility)
        one, two = copy.save(self.doc, [(box, '')], offsets=[copy.ZERO, (30, -3, 5, 0, 0, 90)])
        self.assertEqual(self.doc.UndoCount, before+1)
        self.assertTrue(box.Visibility)
        self.assertAlmostEqual(one.Shape.BoundBox.XMin, 0)
        self.assertAlmostEqual(two.Shape.BoundBox.XMin, 20)
        self.assertAlmostEqual(two.Shape.BoundBox.YMin, -3)
        self.assertAlmostEqual(two.Shape.BoundBox.ZMin, 5)
        key = two.Name
        self.doc.undo()
        self.assertIsNone(self.doc.getObject(key))
        self.doc.redo()
        two = self.doc.getObject(key)
        edited, = copy.save(self.doc, [(box, '')], feature=two, offsets=[(-22, 0, 0, 0, 0, 0)])
        self.assertEqual(edited, two)
        self.assertAlmostEqual(two.Shape.BoundBox.XMin, -22)
        with self.assertRaises(ValueError):
            copy.save(self.doc, [(two, '')], feature=two)

    def test_fusion_faces_sheets_and_disconnected_rejection(self):
        a, b = self.box(), self.box(10)
        a.ViewObject.ShapeColor = (1., 0., 0.)
        b.ViewObject.ShapeColor = (0., 0., 1.)
        solid, = copy.save(self.doc, [(a, ''), (b, '')], combine=True)
        self.assertEqual(len(solid.Shape.Solids), 1)
        self.assertAlmostEqual(solid.Shape.Volume, 2000)
        self.assertEqual(len({tuple(m.DiffuseColor) for m in appearance.materials(solid)}), 2)
        sheet, = copy.save(self.doc, [(a, 'Face1'), (a, 'Face3')], faces=True, combine=True)
        other, = copy.save(self.doc, [(sheet, '')])
        self.assertEqual(len(other.Shape.Faces), 2)
        self.assertFalse(other.Shape.Solids)
        gap = self.box(50)
        before = self.doc.UndoCount
        with self.assertRaisesRegex(ValueError, 'one solid'):
            copy.save(self.doc, [(a, ''), (gap, '')], combine=True)
        with self.assertRaises(ValueError):
            copy.save(self.doc, [(a, ''), (sheet, '')], combine=True)
        self.assertEqual(self.doc.UndoCount, before)

    def test_history_pick_and_mixed_batch_apply_cancel(self):
        solid, sheet = derived.save(self.doc, [self.ref(self.body), self.ref(self.sheet)])
        self.dock.refresh()
        task = clone_task.show(extract=True)
        self.dock.tabs.setCurrentIndex(2)
        QtTest.QTest.qWait(100)
        from freecad_plus import panel
        tree = self.dock.trees[2]
        item = next(i for i in self.dock._maps[2].values()
                    if i.data(0, panel._ROLE).ref == panel.identity(solid))
        tree.scrollToItem(item)
        QtTest.QTest.mouseClick(tree.viewport(), QtCore.Qt.LeftButton, QtCore.Qt.NoModifier,
                                tree.visualItemRect(item).center())
        QtTest.QTest.qWait(120)
        self.assertEqual(task.refs, [(solid, '')])
        task.pick(sheet, '')
        self.assertFalse(task.form.unite.isEnabled())
        task.form.copies.setValue(2)
        task.form.position.setCurrentIndex(1)
        task.copy_options.pages[1, 0][0]['CopyX'].setValue(-20.)
        before = self.doc.UndoCount
        self.assertTrue(task.apply(), task.form.status.text())
        self.assertEqual([r.GeometryKind for r in task.results], ['body','surface'] * 2)
        self.assertAlmostEqual(task.results[2].Shape.BoundBox.XMin, task.results[0].Shape.BoundBox.XMin-20)
        self.assertEqual(self.doc.UndoCount, before+1)
        task.pick(solid, '')
        task.reject()
        self.assertEqual(self.doc.UndoCount, before+1)

    def test_faces_keep_individual_finishes_and_invalid_sources_are_atomic(self):
        source = self.box()
        values = appearance.materials(source)
        values[0].DiffuseColor = (1., 0., 0.)
        values[2].DiffuseColor = (0., 1., 0.)
        source.ViewObject.ShapeAppearance = values
        joined, = copy.save(self.doc, [(source,'Face1'), (source,'Face3')], faces=True, combine=True)
        self.assertEqual({tuple(m.DiffuseColor[:3]) for m in appearance.materials(joined)},
                         {(1., 0., 0.), (0., 1., 0.)})
        plain, = copy.save(self.doc, [(source,'Face1')], faces=True, retain=False)
        self.assertNotEqual(tuple(appearance.materials(plain)[0].DiffuseColor[:3]), (1., 0., 0.))
        before = self.doc.UndoCount
        for invalid in [self.sketch, self.link, self.base]:
            with self.assertRaises(ValueError):
                copy.save(self.doc, [(invalid, '')])
        with self.assertRaises(ValueError):
            copy.save(self.doc, [(source, '')], names=['Broken', 'Broken'], offsets=[copy.ZERO]*2)
        self.assertEqual(self.doc.UndoCount, before)
        self.assertFalse(self.doc.getObjectsByLabel('Broken'))

    def test_appearance_changes_follow_links_and_respect_overrides(self):
        box = self.box()
        linked, = copy.save(self.doc, [(box, '')])
        frozen, = copy.save(self.doc, [(box, '')], associative=False)
        plain, = copy.save(self.doc, [(box, '')], retain=False)
        original = tuple(appearance.materials(frozen)[0].DiffuseColor)
        native_default = tuple(appearance.materials(plain)[0].DiffuseColor)
        appearance.apply(self.owner, [(box, None)], color=(1., 0., 0.))
        self.assertEqual(tuple(appearance.materials(linked)[0].DiffuseColor[:3]), (1., 0., 0.))
        self.assertEqual(tuple(appearance.materials(frozen)[0].DiffuseColor), original)
        self.assertEqual(tuple(appearance.materials(plain)[0].DiffuseColor), native_default)
        appearance.apply(self.owner, [(linked, None)], transparency=50)
        appearance.apply(self.owner, [(box, None)], color=(0., 0., 1.))
        result = appearance.materials(linked)[0]
        self.assertEqual(tuple(result.DiffuseColor[:3]), (0., 0., 1.))
        self.assertAlmostEqual(result.Transparency, .5)

    def test_placement_expression_updates_and_reopens(self):
        import json
        from freecad_plus import quantity_links
        box = self.box()
        ref = quantity_links.reference(box, 'Length')
        metadata = {'CopyX': 'mm', '@reference:CopyX': json.dumps(ref)}
        result, = copy.save(self.doc, [(box, '')], metadata=[metadata])
        self.assertAlmostEqual(result.Shape.BoundBox.XMin, 10)
        path = self.out / 'Expression.cadprt'
        document.save_document(self.doc, path)
        keys = box.Name, result.Name
        App.closeDocument(self.doc.Name)
        self.doc = document.open_document(path)
        box, result = [self.doc.getObject(k) for k in keys]
        box.Length = 17
        self.doc.recompute()
        self.assertAlmostEqual(result.Shape.BoundBox.XMin, 17)
        self.assertAlmostEqual(result.Shape.BoundBox.XMax, 34)

    def test_task_multiple_copies_and_edit(self):
        source = self.box()
        task = clone_task.show(extract=True)
        f = task.form
        self.assertTrue(f.bodies.isChecked() and f.associative.isChecked() and f.retain.isChecked())
        task.pick(source, 'Face1')
        self.assertEqual(task.refs, [(source, '')])
        f.copies.setValue(2)
        f.position.setCurrentIndex(1)
        task.copy_options.pages[1, 0][0]['CopyX'].setValue(25.4)
        f.offset.setCurrentIndex(1)
        task.copy_options.pages[1, 1][0]['RotateZ'].setValue(90.)
        task.refresh()
        self.assertEqual(len(task.names.values()), 2)
        self.assertTrue(task.apply(), f.status.text())
        first, second = task.results
        self.assertAlmostEqual(first.Shape.BoundBox.XMin, 0)
        self.assertAlmostEqual(second.Shape.BoundBox.XMin, 15.4)
        self.assertFalse(task.refs)
        self.assertTrue(task.accept())
        task = editing.edit_feature(self.doc, second)
        self.assertAlmostEqual(next(task.copy_options.offsets())[5], 90.)
        task.copy_options.pages[0, 0][0]['CopyY'].setValue(7.)
        self.assertTrue(task.accept())
        self.assertAlmostEqual(second.Shape.BoundBox.YMin, 7)
        self.assertAlmostEqual(second.Shape.BoundBox.XMin, 15.4)

    def test_task_unite_error_switch_and_snapshot(self):
        a, b = self.box(), self.box(30)
        task = clone_task.show(extract=True)
        f = task.form
        task.pick(a, '')
        task.pick(b, 'Face2')
        f.unite.click()
        section = task.shared_panel.parameters
        self.assertEqual(section.body.indexOf(section.status), section.body.indexOf(f.unite)+1)
        self.assertTrue(section.status.error)
        self.assertFalse(task.shared_panel.completion.done.isEnabled())
        f.faces.click()
        self.assertFalse(task.refs)
        task.pick(a, 'Face1')
        task.pick(a, 'Face3')
        f.associative.click()
        self.assertTrue(task.accept())
        snapshot, = task.results
        self.assertEqual(len(snapshot.Shape.Faces), 2)
        self.doc.removeObject(a.Name)
        self.doc.recompute()
        task = editing.edit_feature(self.doc, snapshot)
        task.copy_options.pages[0, 0][0]['CopyX'].setValue(3)
        self.assertTrue(task.accept())
        self.assertAlmostEqual(snapshot.Shape.BoundBox.XMin, 3)
        self.assertEqual(len(snapshot.Shape.Faces), 2)

    def test_clone_and_exact_stage(self):
        clone, = derived.save(self.doc, [self.ref(self.body)])
        body = clone.getParentGeoFeatureGroup()
        ref = derived.canonical(self.doc, self.owner, (self.top,), body, 'Face1', 'body')
        self.assertEqual(ref[0], clone)
        result, = copy.save(self.doc, [ref])
        body.Placement = App.Placement(App.Vector(3, 0, 0), App.Rotation(App.Vector(0, 0, 1), 90))
        later = body.newObject('PartDesign::Feature', 'Later')
        later.Shape = Part.makeBox(2, 2, 2)
        self.doc.recompute()
        self.assertEqual(body.Tip, later)
        self.assertAlmostEqual(result.Shape.Volume, 480)
        self.base.Shape = Part.makeBox(15, 8, 6)
        self.doc.recompute()
        self.assertAlmostEqual(result.Shape.Volume, 720)
        self.assertLess((result.Shape.CenterOfMass-planes.shape(self.owner, (clone, '')).CenterOfMass).Length, 1e-6)
