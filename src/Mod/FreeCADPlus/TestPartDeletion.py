# SPDX-License-Identifier: LGPL-2.1-or-later
import os
import unittest
from pathlib import Path
from unittest.mock import patch
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore, QtGui, QtTest, QtWidgets
from freecad_plus import document, hierarchy, editing, panel, constraints, external, naming
from freecad_plus import part_delete
from freecad_plus.part_delete_ui import DeleteDialog


class TestPartDeletion(unittest.TestCase):
    def setUp(self):
        self.before = set(App.listDocuments())
        self.out = Path(os.environ['PLUS_TEST_DIR']) / self._testMethodName
        self.out.mkdir(parents=True, exist_ok=True)
        self.doc = document.new_document('DeleteHost')
        self.root = document.validate(self.doc)
        self.owner = self.root.Definitions[0]
        self.part = hierarchy.create_definition(self.doc, 'Grid')
        with document.transaction(self.doc, 'Geometry'):
            self.body = self.part.newObject('PartDesign::Body', 'GridBody')
            self.sketch = self.body.newObject('Sketcher::SketchObject', 'Profile')
            self.sketch.addGeometry(Part.Circle(App.Vector(), App.Vector(0, 0, 1), 2), False)
            self.pad = self.body.newObject('PartDesign::Pad', 'Pad')
            self.pad.Profile = self.sketch
            self.pad.Length = 3
            self.other = self.owner.newObject('Part::Box', 'OtherSolid')
        self.links = [hierarchy.add_instance(self.owner, self.part,
                      App.Placement(App.Vector(i * 20, 3, 4), App.Rotation())) for i in range(3)]
        editing.edit((self.root.Group[0],))
        self.dock = panel.show_panel()
        QtTest.QTest.qWait(80)
        self.dock.activate_assembly(self.owner, (self.root.Group[0],))
        self.dock.tabs.setCurrentIndex(0)
        self.dock.refresh()

    def tearDown(self):
        Gui.Selection.clearSelection()
        for name in reversed(list(App.listDocuments())):
            if name not in self.before:
                App.closeDocument(name)
        QtTest.QTest.qWait(50)

    def row(self, part=None):
        self.dock.refresh()
        return next(i.data(0, panel._ROLE) for i in self.dock._maps[0].values()
                    if i.data(0, panel._ROLE).ref == panel.identity(part or self.part))

    def snapshot(self):
        return tuple((o.Name, o.ID, tuple(panel.identity(v) for v in o.OutList),
                      tuple(o.Placement.toMatrix().A) if hasattr(o, 'Placement') else None,
                      repr(getattr(o, 'ExpressionEngine', None)), o.Visibility)
                     for o in sorted(self.doc.Objects, key=lambda o: o.Name))

    def test_delete_cancel_undo_redo_save_reopen(self):
        before = self.snapshot()
        dialog = DeleteDialog(self.dock, self.row())
        self.assertTrue(dialog.delete.isEnabled(), dialog.plan.blocked)
        dialog.show(); QtTest.QTest.qWait(40)
        dialog.grab().save(str(self.out/'confirmation.png'))
        dialog.reject(); dialog.deleteLater()
        self.assertEqual(self.snapshot(), before)
        expected = part_delete.plan(self.dock, self.row())
        removed = {ref[2] for ref in expected.objects}
        surviving = {o.Name: (o.ID, o.Shape.Volume if o.isDerivedFrom('Part::Feature') else None)
                     for o in self.doc.Objects if o.Name not in removed}
        undo = self.doc.UndoCount
        part_delete.delete(self.dock, expected)
        self.assertEqual(self.doc.UndoCount, undo + 1)
        self.assertTrue(all(self.doc.getObject(name) is None for name in removed))
        self.assertEqual(surviving, {o.Name: (o.ID, o.Shape.Volume if o.isDerivedFrom('Part::Feature') else None)
                                   for o in self.doc.Objects})
        document.validate(self.doc)
        self.assertTrue(self.dock._maps[0])
        self.doc.undo(); self.doc.recompute(); document.validate(self.doc)
        self.assertEqual(self.snapshot(), before)
        self.doc.redo(); self.doc.recompute(); document.validate(self.doc)
        filename = document.save_document(self.doc, self.out/'Deleted.cadprt')
        App.closeDocument(self.doc.Name)
        self.doc = document.open_document(filename)
        document.validate(self.doc)
        self.assertTrue(all(self.doc.getObject(name) is None for name in removed))

    def test_nested_child_definition_survives(self):
        child = hierarchy.create_definition(self.doc, 'Child')
        box = child.newObject('Part::Box', 'ChildSolid')
        child_link = hierarchy.add_instance(self.part, child)
        self.doc.recompute()
        child_name, box_name, link_name = child.Name, box.Name, child_link.Name
        part_delete.delete(self.dock, part_delete.plan(self.dock, self.row()))
        self.assertIsNotNone(self.doc.getObject(child_name))
        self.assertIsNotNone(self.doc.getObject(box_name))
        self.assertIsNone(self.doc.getObject(link_name))
        document.validate(self.doc)

    def test_geometry_subpath_and_parent_expression_references_block(self):
        before = self.snapshot()
        self.other.addProperty('App::PropertyLinkSub', 'Source')
        self.other.Source = (self.owner, [self.links[0].Name + '.' + self.body.Name + '.' + self.pad.Name + '.Face1'])
        expected = part_delete.plan(self.dock, self.row())
        self.assertTrue(expected.blocked)
        with self.assertRaisesRegex(ValueError, 'references'):
            part_delete.delete(self.dock, expected)
        self.other.removeProperty('Source')
        self.owner.addProperty('App::PropertyLength', 'Driver')
        self.owner.setExpression('Driver', self.pad.Name + '.Length')
        self.assertTrue(part_delete.plan(self.dock, self.row()).blocked)
        self.owner.setExpression('Driver', None)
        self.owner.removeProperty('Driver')
        self.assertEqual(self.snapshot(), before)

    def test_constraint_and_pattern_references_block(self):
        joint = constraints.create(self.owner, 'Fixed', [(self.owner.Origin, ['', '']), (self.links[0], ['', ''])])
        expected = part_delete.plan(self.dock, self.row())
        self.assertTrue(expected.blocked)
        dialog = DeleteDialog(self.dock, self.row())
        self.assertFalse(dialog.delete.isEnabled())
        dialog.reject(); dialog.deleteLater()
        constraints.remove(joint)
        from freecad_plus import instance_patterns
        instance_patterns.create(self.owner, [self.part],
            dict(mode='Linear', count=2, position=[0, 0, 0], direction=[1, 0, 0], spacing=10))
        self.assertTrue(part_delete.plan(self.dock, self.row()).blocked)

    def test_stale_scope_and_failed_commit_roll_back(self):
        expected = part_delete.plan(self.dock, self.row())
        hierarchy.add_instance(self.owner, self.part)
        with self.assertRaisesRegex(ValueError, 'plan changed'):
            part_delete.delete(self.dock, expected)
        expected = part_delete.plan(self.dock, self.row())
        before, undo = self.snapshot(), self.doc.UndoCount
        Gui.Selection.addSelection(self.doc.Name, self.part.Name)
        with patch.object(naming, 'validate_for_save', side_effect=ValueError('injected save validation failure')):
            with self.assertRaisesRegex(ValueError, 'injected'):
                part_delete.delete(self.dock, expected)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.doc.UndoCount, undo)
        document.validate(self.doc)
        self.assertIn(self.part, Gui.Selection.getSelection())

    def test_edit_and_assembly_guards(self):
        editing.edit((self.root.Group[0], self.links[0]))
        self.assertTrue(part_delete.plan(self.dock, self.row()).blocked)
        editing.edit((self.root.Group[0],))
        self.dock.activate_assembly(self.part, (self.root.Group[0], self.links[0]))
        self.assertTrue(part_delete.plan(self.dock, self.row()).blocked)

    def test_loaded_external_and_imported_definition_guards(self):
        source_file = document.save_document(self.doc, self.out/'Source.cadprt')
        host = document.new_document('Importer')
        document.validate(host).Definitions[0].Label = 'ImportOwner'
        document.save_document(host, self.out/'Importer.cadprt')
        external.import_file(host, self.doc)
        editing.edit_file(host); self.dock.refresh()
        with self.assertRaisesRegex(ValueError, 'defining file'):
            part_delete.plan(self.dock, self.row(self.part))
        App.setActiveDocument(self.doc.Name)
        Gui.activeDocument().activeView()
        editing.edit((self.root.Group[0],)); self.dock.refresh()
        self.assertTrue(part_delete.plan(self.dock, self.row()).blocked)

    def test_parts_delete_consumes_key_and_never_calls_native_delete(self):
        tree = self.dock.trees[0]
        row = self.row()
        item = self.dock._maps[0][row.key]
        tree.clearSelection(); tree.setCurrentItem(item); item.setSelected(True)
        from freecad_plus import part_delete_ui
        before = self.snapshot()
        with patch.object(part_delete_ui, 'open_dialog') as opened:
            for kind in (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress):
                event = QtGui.QKeyEvent(kind, QtCore.Qt.Key_Delete, QtCore.Qt.NoModifier)
                self.assertTrue(self.dock.eventFilter(tree, event))
                self.assertTrue(event.isAccepted())
            opened.assert_called_once_with(self.dock, row)
        tree.clearSelection()
        with patch.object(part_delete_ui, 'open_dialog') as opened:
            event = QtGui.QKeyEvent(QtCore.QEvent.KeyPress, QtCore.Qt.Key_Delete, QtCore.Qt.NoModifier)
            self.assertTrue(self.dock.eventFilter(tree, event))
            opened.assert_not_called()
        self.assertEqual(self.snapshot(), before)
