# SPDX-License-Identifier: LGPL-2.1-or-later
"""Exercise real GUI commands in an isolated profile with synthetic part files."""

import math
import os
from pathlib import Path
import tempfile
import unittest

import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore, QtWidgets

from freecad_plus import (
    derived_geometry, document, editing, hierarchy, mesh_shape, single_tab,
)
from TestExternalDefinitions import digest
from TestSplitStorage import change_string, links


class TestSingleTabStorage(unittest.TestCase):
    def setUp(self):
        if not os.environ.get("PLUS_TEST_DIR") or App.listDocuments():
            self.skipTest("Run with PLUS_TEST_DIR in an empty isolated GUI session")
        self.out = Path(tempfile.mkdtemp(dir=os.environ["PLUS_TEST_DIR"]))
        self.addCleanup(self.close_files)
        self.dialogs = []
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.dismiss)
        self.timer.start(50)
        self.addCleanup(self.timer.stop)
        pin = self.part("Pin")
        with document.transaction(pin.Document, "Initial solid"):
            pin.newObject("Part::Box", "Solid").Length = 12
        document.save_document(pin.Document)
        frame = self.part("Frame")
        hierarchy.add_child(frame, pin)
        hierarchy.add_instance(frame, pin, App.Placement(App.Vector(25, 0, 0), App.Rotation()))
        document.save_document(frame.Document)
        aircraft = self.part("Aircraft")
        hierarchy.add_child(aircraft, frame)
        document.save_document(aircraft.Document)
        self.reopen()

    def part(self, name):
        doc = document.new_document(name, split=True)
        document.save_document(doc, self.out / (name + ".cadprt"))
        return document.validate(doc).Definitions[0]

    def dismiss(self):
        modal = QtWidgets.QApplication.activeModalWidget()
        if isinstance(modal, QtWidgets.QMessageBox):
            self.dialogs.append(modal.windowTitle())
            modal.reject()

    def close_files(self):
        for name in reversed(list(App.listDocuments())):
            if name in App.listDocuments():
                App.closeDocument(name)

    def reopen(self):
        self.close_files()
        self.host = document.open_document(self.out / "Aircraft.cadprt")
        self.root = document.validate(self.host)
        self.top = self.root.Group[0]
        self.sub = links(self.top.LinkedObject)[0]
        self.frame = self.sub.LinkedObject
        self.first, self.second = links(self.frame)
        self.pin = self.first.LinkedObject
        self.owner = self.pin.Document
        self.assertEqual(self.second.LinkedObject, self.pin)
        self.box = self.owner.Solid
        self.docs = self.host, self.frame.Document, self.owner
        self.tabs = self.windows()
        self.assertEqual(len(App.listDocuments()), 3)
        counts = [len(Gui.getDocument(d.Name).mdiViewsOfType("Gui::View3DInventor"))
                  for d in self.docs]
        self.assertEqual(counts, [1, 0, 0])
        for doc in self.docs:
            doc.clearUndos()
        editing.edit((self.top, self.sub, self.second))

    @staticmethod
    def windows():
        return Gui.getMainWindow().findChild(QtWidgets.QMdiArea).subWindowList()

    def hashes(self):
        return {path.name: digest(path) for path in self.out.glob("*.cadprt")}

    def changed(self, before):
        return {name for name, value in self.hashes().items() if before[name] != value}

    def check_tab(self):
        self.assertEqual(App.ActiveDocument, self.host)
        self.assertEqual(self.windows(), self.tabs)
        self.assertEqual(self.dialogs, [])
        self.assertFalse([d.Name for d in self.docs if d.mustExecute()])

    def resize(self, length):
        with document.transaction(self.owner, "Change length"):
            self.box.Length = length

    def test_nested_save_and_reopen(self):
        before = self.hashes()
        self.resize(17)
        self.check_tab()
        Gui.runCommand("Std_Save")
        self.assertEqual(self.changed(before), {"Pin.cadprt"})
        self.assertFalse(Gui.getDocument(self.owner.Name).Modified)
        self.check_tab()
        saved = self.hashes()
        self.reopen()
        self.assertAlmostEqual(self.box.Shape.Volume, 1700)
        self.assertEqual(self.hashes(), saved)
        self.check_tab()

    def test_native_history_across_owners_and_placements(self):
        before = self.hashes()
        self.resize(17)
        editing.edit((self.top, self.sub))
        hierarchy.rename_definition(self.frame, "Support")
        editing.edit((self.top, self.sub, self.first))
        for action, length, label in (("Undo", 17, "Frame"), ("Undo", 12, "Frame"),
                                      ("Redo", 17, "Frame"), ("Redo", 17, "Support")):
            Gui.runCommand("Std_" + action)
            self.assertEqual(self.frame.Label, label)
            self.assertAlmostEqual(self.box.Shape.Volume, length * 100)
            self.assertEqual(editing.context_path(self.host), (self.pin, (self.top, self.sub, self.first)))
            self.check_tab()
        self.assertEqual(self.hashes(), before)
        Gui.runCommand("Std_SaveAll")
        self.check_tab()
        self.assertFalse([d.Name for d in self.docs if Gui.getDocument(d.Name).Modified])
        self.reopen()
        self.assertEqual(self.frame.Label, "Support")
        self.assertAlmostEqual(self.box.Shape.Volume, 1700)

    def test_edit_from_isolated_part_and_assembly(self):
        before = self.hashes()
        editing.edit_unused(self.host, self.pin, detached=True)
        self.assertEqual(single_tab.save_target(self.host), self.owner.Name)
        self.resize(19)
        editing.edit_in_assembly(self.host, self.frame, (self.first,))
        Gui.runCommand("Std_Save")
        self.assertEqual(self.changed(before), {"Pin.cadprt"})
        self.check_tab()
        editing.edit_file(self.host)
        self.assertEqual(single_tab.save_target(self.host), self.host.Name)

    def test_mesh_and_parent_clone_follow_native_transaction(self):
        settings = dict(method=0, parameters=dict(LinearDeflection=.1,
                        AngularDeflection=math.radians(30), Relative=False),
                        colors=False, group_colors=False)
        mesh = mesh_shape.save(self.host, [(self.box, "")], settings)
        self.assertEqual(mesh.Document, self.owner)
        editing.edit((self.top, self.sub))
        clone = derived_geometry.save(self.host, [(self.first, self.box.Name + ".")])[0]
        self.assertEqual(clone.Document, self.frame.Document)
        editing.edit((self.top, self.sub, self.second))
        self.owner.openTransaction("Native length change")
        self.box.Length = 18
        self.owner.commitTransaction()
        for action, length in ((None, 18), ("Std_Undo", 12), ("Std_Redo", 18)):
            if action:
                Gui.runCommand(action)
            self.assertAlmostEqual(mesh.Mesh.BoundBox.XMax, length)
            self.assertAlmostEqual(clone.Shape.Volume, length * 100)
            self.check_tab()
        Gui.runCommand("Std_SaveAll")
        self.check_tab()
        self.reopen()
        self.assertAlmostEqual(self.owner.Mesh.Mesh.BoundBox.XMax, 18)
        self.assertAlmostEqual(self.frame.Document.Clone.Shape.Volume, 1800)
        self.assertFalse([d.Name for d in self.docs if Gui.getDocument(d.Name).Modified])
        stamp = self.owner.LastModifiedDate
        self.resize(21)
        before = self.hashes()
        Gui.runCommand("Std_Save")
        self.assertEqual(self.changed(before), {"Pin.cadprt"})
        # Reproduce saves within a single second even on a slow test runner.
        self.close_files()
        change_string(self.out / "Pin.cadprt", "LastModifiedDate", stamp)
        saved = self.hashes()
        self.reopen()
        self.assertAlmostEqual(self.frame.Document.Clone.Shape.Volume, 2100)
        self.assertAlmostEqual(self.owner.Mesh.Mesh.BoundBox.XMax, 21)
        self.assertEqual(self.hashes(), saved)
        self.check_tab()

    def test_stale_placement_cannot_redirect_save(self):
        self.resize(16)
        before = self.hashes()
        # Remove this path while the same definition remains reachable.
        self.frame.Document.removeObject(self.second.Name)
        document.validate(self.host)
        with self.assertRaises(ValueError):
            single_tab.save_target(self.host)
        Gui.runCommand("Std_Save")
        self.assertEqual(self.hashes(), before)
        self.assertTrue(Gui.getDocument(self.owner.Name).Modified)
        self.assertFalse(self.dialogs)

    def test_file_and_subassembly_save_keep_own_context(self):
        hierarchy.rename_definition(self.frame, "Support")
        editing.edit((self.top, self.sub))
        before = self.hashes()
        Gui.runCommand("Std_Save")
        self.assertEqual(self.changed(before), {"Frame.cadprt"})
        self.check_tab()
        editing.edit_file(self.host)
        hierarchy.rename_definition(self.top.LinkedObject, "Airframe")
        before = self.hashes()
        Gui.runCommand("Std_Save")
        self.assertEqual(self.changed(before), {"Aircraft.cadprt"})
        self.check_tab()

    def test_selection_does_not_redirect_save(self):
        self.resize(16)
        before = self.hashes()
        Gui.Selection.addSelection(self.host.Name, self.root.Name, self.top.Name + ".")
        self.addCleanup(Gui.Selection.clearSelection)
        self.assertEqual(editing.context_path(self.host)[0], self.pin)
        Gui.runCommand("Std_Save")
        self.assertEqual(self.changed(before), {"Pin.cadprt"})
        self.check_tab()

    def test_open_preserves_unsaved_work_in_an_existing_tab(self):
        self.close_files()
        before = self.hashes()
        child = document.open_document(self.out / "Pin.cadprt")
        with document.transaction(child, "Unsaved edit"):
            child.Solid.Length = 23
        undo = child.UndoNames
        host = document.open_document(self.out / "Aircraft.cadprt")
        frame = links(document.validate(host).Definitions[0])[0].LinkedObject
        self.assertEqual(links(frame)[0].LinkedObject.Document, child)
        self.assertTrue(Gui.getDocument(child.Name).Modified)
        self.assertEqual(child.UndoNames, undo)
        self.assertEqual(child.Solid.Length.Value, 23)
        self.assertEqual(self.hashes(), before)
        self.assertFalse(self.dialogs)

    def test_legacy_context_keeps_native_host_save(self):
        self.close_files()
        child = document.new_document("LegacyPin")
        definition = document.validate(child).Definitions[0]
        definition.Label = "Fastener"
        document.save_document(child, self.out / "LegacyPin.cadprt")
        host = document.new_document("LegacyFrame")
        document.save_document(host, self.out / "LegacyFrame.cadprt")
        root = document.validate(host)
        parent = root.Definitions[0]
        hierarchy.add_child(parent, definition)
        editing.edit((root.Group[0], links(parent)[0]))
        before = self.hashes()
        Gui.runCommand("Std_Save")
        self.assertEqual(self.changed(before), {"LegacyFrame.cadprt"})
        self.assertFalse(self.dialogs)

    def test_failed_transaction_preserves_history_and_files(self):
        before = self.hashes()
        with self.assertRaisesRegex(ValueError, "Cancel"):
            with document.transaction(self.owner, "Discard length"):
                self.box.Length = 55
                self.owner.recompute()
                raise ValueError("Cancel")
        self.assertAlmostEqual(self.box.Shape.Volume, 1200)
        self.assertFalse(self.host.UndoNames)
        self.assertFalse(self.owner.UndoNames)
        self.assertEqual(self.hashes(), before)
        self.check_tab()

    def test_sketch_and_pad_belong_to_hidden_owner(self):
        sketch = editing.new_sketch(self.host)
        sketch.addGeometry(Part.Circle(App.Vector(), App.Vector(0, 0, 1), 2), False)
        self.owner.recompute()
        pad = editing.pad(self.host, sketch, 5)
        self.assertEqual((sketch.Document, pad.Document), (self.owner, self.owner))
        self.assertIn(pad, document.history(self.host, self.pin))
        name = pad.Name
        Gui.runCommand("Std_Undo")
        self.assertIsNone(self.owner.getObject(name))
        self.check_tab()
        Gui.runCommand("Std_Redo")
        self.assertAlmostEqual(self.owner.getObject(name).Shape.Volume, 20 * math.pi)
        self.check_tab()
