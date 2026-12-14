# SPDX-License-Identifier: LGPL-2.1-or-later
"""Parts indexes in the native GUI. Requires a disposable, empty FreeCAD profile."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore, QtTest, QtWidgets

from freecad_plus import (
    collection_links, collection_store as store, document, editing, hierarchy,
    panel, part_identity, single_tab,
)
from TestExternalDefinitions import digest


class TestCollectionPanel(unittest.TestCase):
    def setUp(self):
        if not os.environ.get("PLUS_TEST_DIR") or App.listDocuments():
            self.skipTest("Run in an empty isolated GUI with PLUS_TEST_DIR")
        self.out = Path(tempfile.mkdtemp(dir=os.environ["PLUS_TEST_DIR"]))
        self.addCleanup(self.close)
        self.panel = panel.show_panel()
        self.panel.tabs.setCurrentIndex(0)
        self.files = self.panel.files
        self.tree = self.panel.trees[0]
        self.files.refresh()

    def close(self):
        self.files.empty.clear()
        for name in reversed(list(App.listDocuments())):
            if name in App.listDocuments():
                App.closeDocument(name)
        QtTest.QTest.qWait(80)

    def create(self, name):
        path = self.out / (name + ".cadprt")
        with patch.object(self.files, "choose", return_value=path):
            self.files.new(False)
        doc = App.ActiveDocument
        self.assertEqual(Path(doc.FileName), path)
        self.assertEqual(self.files.host(), doc)
        return doc.File.Definitions[0]

    def fixture(self):
        self.pin = self.create("Pin")
        self.extra = self.create("Spacer")
        self.host = self.create("Wing")
        self.doc = self.host.Document
        self.pin_path = Path(self.pin.Document.FileName)
        self.extra_path = Path(self.extra.Document.FileName)
        self.extra_number = part_identity.number(self.extra)
        self.pin_number = part_identity.number(self.pin)
        App.closeDocument(self.extra.Document.Name)
        App.setActiveDocument(self.doc.Name)
        self.panel.refresh()
        with patch.object(self.files, "choose", return_value=[self.pin_path]):
            self.files.place()
        hierarchy.add_instance(self.host, self.pin, App.Placement(App.Vector(12, 0, 0), App.Rotation()))
        self.metric = store.create(self.out / "Metric.cadcol", [self.pin_path, self.extra_path])
        self.group = store.create(self.out / "Hardware.cadcol", [self.metric.path])
        with patch.object(self.files, "choose", return_value=self.group.path):
            self.files.attach()
        document.save_document(self.doc)
        self.files.refresh()
        self.assertFalse(self.panel._recovery, self.panel.message.text())

    def items(self, number):
        return [item for item in self.panel._maps[0].values() if item.text(1) == number]

    def row(self, number):
        item, = self.items(number)
        return item.data(0, panel._ROLE)

    def test_nested_duplicate_sort_and_offline_fallback(self):
        self.fixture()
        assembly = self.panel.trees[1]
        self.assertEqual(assembly.topLevelItem(0).childCount(), 2)
        self.assertEqual(self.items(self.pin_number)[0].parent().text(1), "Metric")
        self.assertFalse(self.row(self.extra_number).ref)
        self.assertEqual(self.row(self.extra_number).label, "Spacer")
        spare = store.create(self.out / "Spares.cadcol", [self.pin_path])
        collection_links.set_attachments(self.doc, [self.group.path, spare.path])
        self.panel.refresh()
        self.assertEqual([item.parent().text(1) for item in self.items(self.pin_number)],
                         ["Metric", "Spares"])
        self.tree.header().setSortIndicator(0, QtCore.Qt.DescendingOrder)
        self.panel.refresh()
        self.assertEqual(self.items("Metric")[0].child(0).text(0), "Spacer")
        collection_links.set_attachments(self.doc, [self.group.path])
        self.metric.path.rename(self.out / "Moved.cadcol")
        self.files.refresh()
        self.assertEqual(self.items("Metric")[0].childCount(), 0)
        self.assertIsNone(self.items(self.pin_number)[0].parent())
        self.assertEqual(self.files.notice.text(), "1 unavailable")
        self.assertEqual(assembly.topLevelItem(0).childCount(), 2)
        with patch.object(self.files, "choose", return_value=self.out / "Moved.cadcol"):
            self.files.action(self.row("Metric"), "locate")
        self.assertEqual(self.items(self.pin_number)[0].parent().text(1), "Moved")
        self.group.path.rename(self.out / "Library.cadcol")
        self.files.refresh()
        self.assertEqual(self.items("Hardware")[0].childCount(), 0)
        self.assertIsNone(self.items(self.pin_number)[0].parent())
        self.assertEqual(assembly.topLevelItem(0).childCount(), 2)
        self.files.action(self.row("Hardware"), "detach")
        self.assertFalse(self.items("Hardware"))
        self.doc.undo()
        self.panel.refresh()
        self.assertEqual(self.items("Hardware")[0].text(0), "Unavailable")

    def test_unplaced_edit_save_and_return_to_placed_occurrence(self):
        self.fixture()
        before = {p: digest(p) for p in self.out.iterdir() if p.is_file()}
        visible = self.panel._binding
        self.panel.edit_row(self.row(self.extra_number))
        target, path = editing.context_path(self.doc)
        self.assertFalse(path)
        self.assertEqual(part_identity.number(target), self.extra_number)
        self.assertEqual(single_tab.save_target(self.doc), target.Document.Name)
        with document.transaction(target.Document, "Edit spacer"):
            target.newObject("Part::Box", "Box").Length = 19
        target.Document.recompute()
        self.panel.refresh()
        self.assertFalse(self.panel._recovery, self.panel.message.text())
        self.assertEqual(self.panel._binding, visible)
        self.assertFalse(Gui.getDocument(target.Document.Name).mdiViewsOfType("Gui::View3DInventor"))
        self.assertEqual(len(self.doc.File.Imports), 1)
        Gui.runCommand("Std_Save")
        self.assertEqual({p for p in before if digest(p) != before[p]}, {self.extra_path})
        self.panel.edit_row(self.row(self.pin_number))
        self.assertEqual(editing.context(self.doc)[0], self.pin)
        self.assertEqual(single_tab.save_target(self.doc), self.pin.Document.Name)
        self.assertEqual(self.panel._binding, visible)
        self.assertIsNone(visible[1].getActiveObject("CollectionEditOwner"))
        with self.assertRaises(ValueError):
            visible[1].setDocumentContext(self.doc.File, target)

    def test_standalone_index_and_membership_do_not_place_parts(self):
        first = self.create("First")
        second = self.create("Second")
        paths = [Path(part.Document.FileName) for part in (first, second)]
        self.close()
        self.panel.refresh()
        path = self.out / "Kit.cadcol"
        with patch.object(self.files, "choose", return_value=path):
            self.files.new_group()
        with patch.object(self.files, "choose", return_value=paths):
            self.files.action(self.row("Kit"), "add")
        self.assertFalse(App.listDocuments())
        first, second = self.row("Kit").children
        self.panel.edit_row(first)
        binding = self.panel._binding
        self.assertEqual(Path(binding[0].FileName), paths[0])
        self.panel.edit_row(self.row("Kit").children[1])
        self.assertEqual(self.panel._binding, binding)
        self.assertFalse(binding[0].File.Imports)
        self.assertFalse(collection_links.attached(binding[0]).members)
        with patch.object(QtWidgets.QMessageBox, "question", return_value=QtWidgets.QMessageBox.Yes):
            self.files.action(self.row("Kit").children[1], "remove")
        self.assertTrue(paths[1].is_file())
        self.assertEqual(len(store.read(path).members), 1)
        with self.assertRaises(ValueError):
            self.panel.edit_row(second)

    def test_child_file_creation_and_open_without_collection(self):
        host = self.create("Bracket")
        path = self.out / "Plate.cadprt"
        with patch.object(self.files, "choose", return_value=path):
            self.files.new(True)
        document.save_document(host.Document)
        self.close()
        self.files.open(self.out / "Bracket.cadprt")
        self.assertEqual(self.tree.topLevelItemCount(), 2)
        self.assertEqual(self.panel.trees[1].topLevelItem(0).childCount(), 1)
        self.assertEqual({Path(d.FileName) for d in App.listDocuments().values()},
                         {path, self.out / "Bracket.cadprt"})
        self.assertFalse(self.panel._recovery)

    def test_closing_host_keeps_unsaved_collection_member_accessible(self):
        self.fixture()
        original = digest(self.extra_path)
        self.panel.edit_row(self.row(self.extra_number))
        target = editing.context(self.doc)[0]
        owner = target.Document
        name = owner.Name
        with document.transaction(owner, "Add spacer geometry"):
            target.newObject("Part::Box", "UnsavedBox").Length = 17
        self.assertTrue(Gui.getDocument(name).Modified)
        App.closeDocument(self.doc.Name)
        QtTest.QTest.qWait(150)
        self.assertIn(name, App.listDocuments())
        self.assertTrue(Gui.getDocument(name).mdiViewsOfType("Gui::View3DInventor"))
        self.assertTrue(Gui.getDocument(name).Modified)
        self.assertAlmostEqual(owner.UnsavedBox.Length.Value, 17)
        self.assertEqual(digest(self.extra_path), original)

    def test_independent_copy_has_its_own_id(self):
        source = self.create("Linkage")
        path = self.out / "LongLinkage.cadprt"
        with patch.object(self.files, "choose", return_value=path):
            self.files.copy(self.row(part_identity.number(source)))
        other = self.files.host().File.Definitions[0]
        self.assertEqual(Path(other.Document.FileName), path)
        self.assertNotEqual(source.PlusPartId, other.PlusPartId)
        self.assertNotEqual(part_identity.number(source), part_identity.number(other))
        self.assertNotEqual(part_identity.auto_number(source), part_identity.auto_number(other))

    def test_modeling_restores_the_collection_edit_context(self):
        import math
        import Part
        from freecad_plus import modeling
        self.fixture()
        self.panel.edit_row(self.row(self.extra_number))
        owner = editing.context(self.doc)[0].Document
        sketch = modeling.new_sketch(self.doc)
        self.assertEqual(sketch.Document, owner)
        sketch.addGeometry(Part.Circle(App.Vector(), App.Vector(0, 0, 1), 2), False)
        owner.recompute()
        pad = modeling.extrude_new_solid(self.doc, sketch, 7)
        self.assertAlmostEqual(pad.Shape.Volume, math.pi * 28)
        self.assertEqual(single_tab.save_target(self.doc), owner.Name)
        self.panel.refresh()
        self.assertFalse(self.panel._recovery)
        row = next(i.data(0, panel._ROLE) for i in self.panel._maps[2].values()
                   if i.data(0, panel._ROLE).ref == panel.identity(pad))
        self.assertTrue(self.panel.prepare_history_move(row))
        self.assertEqual(App.ActiveDocument, self.doc)
