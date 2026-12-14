# SPDX-License-Identifier: LGPL-2.1-or-later
"""Synthetic native files only. Run with a private GUI profile and PLUS_TEST_DIR."""

import shutil
import unittest
from uuid import uuid4

import FreeCAD as App
import FreeCADGui as Gui

from freecad_plus import (
    collection_links as attachments, collection_store as store, document,
    external, file_contract as contract,
)
from TestExternalDefinitions import digest
import TestSplitStorage as fixtures


class TestCollectionLinks(unittest.TestCase):
    setUp = fixtures.TestSplitStorage.setUp
    close_files = fixtures.TestSplitStorage.close_files
    part = fixtures.TestSplitStorage.part
    assembly = fixtures.TestSplitStorage.assembly

    def test_nested_hardware_is_optional_and_preserves_two_physical_occurrences(self):
        frame, pin = self.assembly()
        host = frame.Document
        with document.transaction(pin.Document, "Add pin solid"):
            pin.newObject("Part::Box", "Solid").Length = 12
        document.save_document(pin.Document)
        washer = self.part("Washer")
        library = self.out / "Library"
        library.mkdir()
        metric = store.create(library / "Metric.cadcol", [pin.Document.FileName, washer.Document.FileName])
        imperial = store.create(library / "Imperial.cadcol")
        hardware = store.create(self.out / "Hardware.cadcol", [metric.path, imperial.path])
        also = store.create(self.out / "Spares.cadcol", [pin.Document.FileName])
        App.setActiveDocument(host.Name)
        attachments.set_attachments(host, [hardware.path, also.path])
        document.save_document(host)
        self.close_files()
        before = {path: digest(path) for path in self.out.rglob("*.cad*")}
        host = document.open_document(self.out / "Frame.cadprt")
        undo = host.UndoCount
        groups = attachments.attached(host)
        a, b = groups.members
        self.assertEqual([m.path for m in a.children], [metric.path, imperial.path])
        self.assertEqual(a.children[1].children, ())
        metric_pin, spare_pin = a.children[0].children[0], b.children[0]
        self.assertEqual(metric_pin.reference.path, "../M5.cadprt")
        self.assertEqual(spare_pin.reference.path, "M5.cadprt")
        self.assertEqual(metric_pin.binding, spare_pin.binding)
        self.assertIsNotNone(metric_pin.binding)
        self.assertFalse(a.children[0].children[1].error)
        placed = fixtures.links(document.validate(host).Definitions[0])
        self.assertEqual(len(placed), 2)
        self.assertEqual(placed[0].LinkedObject, placed[1].LinkedObject)
        part = placed[0].LinkedObject
        self.assertEqual(part.PlusPartId, b.children[0].reference.target.part_id)
        self.assertEqual(str(part.Document.Uid), b.children[0].reference.target.document_uid)
        self.assertAlmostEqual(part.Document.Solid.Shape.Volume, 1200)
        self.assertEqual(host.UndoCount, undo)
        self.assertEqual(len(App.listDocuments()) - len(self.before), 2)
        self.assertEqual({path: digest(path) for path in before}, before)
        self.assertEqual([obj.LinkPlacement.Base.x for obj in placed], [0, 25])

    def test_optional_attachment_undo_and_missing_collection_reopen(self):
        frame, pin = self.assembly()
        doc = frame.Document
        root = document.validate(doc)
        group = store.create(self.out / "Hardware.cadcol", [pin.Document.FileName])
        before = [obj.PlusOccurrenceId for obj in fixtures.links(frame)]
        imports = root.Imports
        hashes = [digest(doc.FileName), digest(pin.Document.FileName), digest(group.path)]
        undo = doc.UndoCount
        self.assertTrue(attachments.set_attachments(doc, [group.path]))
        text = root.PlusCollections
        self.assertEqual(doc.UndoCount, undo + 1)
        self.assertFalse(attachments.set_attachments(doc, [group.path]))
        self.assertEqual(doc.UndoCount, undo + 1)
        self.assertEqual(root.Imports, imports)
        self.assertEqual(attachments.attached(doc).members[0].children[0].path,
                         self.out / "M5.cadprt")
        Gui.runCommand("Std_Undo")
        self.assertEqual(root.PlusCollections, "[]")
        Gui.runCommand("Std_Redo")
        self.assertEqual(root.PlusCollections, text)
        self.assertEqual([digest(doc.FileName), digest(pin.Document.FileName), digest(group.path)], hashes)
        document.save_document(doc)
        self.close_files()
        group.path.rename(self.out / "Offline.cadcol")
        doc = document.open_document(self.out / "Frame.cadprt")
        root = document.validate(doc)
        self.assertEqual(root.PlusCollections, text)
        entry, = attachments.attached(doc).members
        self.assertTrue(entry.error)
        self.assertIsNone(entry.binding)
        self.assertEqual(entry.children, ())
        placements = fixtures.links(root.Definitions[0])
        self.assertEqual([link.PlusOccurrenceId for link in placements], before)
        self.assertEqual(placements[0].LinkedObject, placements[1].LinkedObject)
        self.assertEqual(len(root.Imports), 1)
        self.assertTrue(attachments.set_attachments(doc, []))
        self.assertEqual(fixtures.links(root.Definitions[0]), placements)

    def test_collection_can_list_its_own_host_without_importing_members(self):
        frame, pin = self.assembly()
        doc = frame.Document
        other = self.part("Spare")
        other_file = other.Document.FileName
        App.closeDocument(other.Document.Name)
        group = store.create(self.out / "AssemblyKit.cadcol", [doc.FileName, other_file])
        attachments.set_attachments(doc, [group.path])
        document.save_document(doc)
        self.close_files()
        host = document.open_document(self.out / "Frame.cadprt")
        before = set(App.listDocuments())
        entry, = attachments.attached(host).members
        self.assertFalse(entry.error)
        self.assertEqual([child.error for child in entry.children], ["", ""])
        self.assertEqual([child.children for child in entry.children], [(), ()])
        self.assertEqual(set(App.listDocuments()), before)
        self.assertEqual(len(before), 2)
        self.assertEqual(len(document.validate(host).Imports), 1)
        self.assertEqual(set(external.archive_graph(host.FileName)),
                         {self.out / "M5.cadprt", self.out / "Frame.cadprt"})

    def test_broken_member_and_copied_revision_have_separate_bindings(self):
        self.part("M5")
        first = self.out / "M5.cadprt"
        second = self.out / "M5-v2.cadprt"
        shutil.copyfile(first, second)
        group = store.create(self.out / "Pins.cadcol", [first, second])
        self.assertEqual(group.members[0].target, group.members[1].target)
        self.assertEqual([m.path for m in store.resolve(group)], [first, second])
        one, two = store.resolve(group)
        self.assertNotEqual(one.binding, two.binding)
        self.close_files()
        fixtures.change_string(first, "PlusPartId", str(uuid4()))
        one, two = store.resolve(group)
        self.assertIn("mismatch", one.error)
        self.assertIsNone(one.binding)
        self.assertFalse(two.error)
        self.assertEqual(two.path, second)
        first.write_bytes(b"bad archive")
        one, two = store.resolve(group)
        self.assertTrue(one.error)
        self.assertFalse(two.error)
        self.assertEqual(store.read(group.path), group)

    def test_missing_physical_dependency_cannot_use_a_collection_as_fallback(self):
        frame, pin = self.assembly()
        spare = self.out / "Backup.cadprt"
        shutil.copyfile(pin.Document.FileName, spare)
        group = store.create(self.out / "Hardware.cadcol", [spare])
        attachments.set_attachments(frame.Document, [group.path])
        document.save_document(frame.Document)
        self.close_files()
        (self.out / "M5.cadprt").rename(self.out / "Missing.cadprt")
        self.assertFalse(store.resolve(group)[0].error)
        with self.assertRaises(external.MissingReference):
            document.open_document(self.out / "Frame.cadprt")
        self.assertEqual(set(App.listDocuments()), self.before)

    def test_attached_cycle_and_missing_group_leave_healthy_sibling(self):
        frame, pin = self.assembly()
        doc = frame.Document
        first = store.create(self.out / "Metric.cadcol")
        second = store.create(self.out / "Hardware.cadcol", [first.path])
        healthy = store.create(self.out / "Bolts.cadcol", [pin.Document.FileName])
        absent = store.create(self.out / "Washers.cadcol")
        attachments.set_attachments(doc, [second.path, absent.path, healthy.path])
        document.save_document(doc)
        self.close_files()
        first.path.write_bytes(contract.encode_collection(first.identity, [
            contract.Reference(second.path.name, second.identity)]))
        absent.path.rename(self.out / "Offline.cadcol")
        host = document.open_document(self.out / "Frame.cadprt")
        state = attachments.attached(host)
        self.assertFalse(state.error)
        a, b, c = state.members
        self.assertIn("Circular", a.error)
        self.assertTrue(b.error)
        self.assertEqual((a.children, b.children), ((), ()))
        self.assertEqual(c.children[0].path, self.out / "M5.cadprt")
        attachments.set_attachments(host, [c.reference, b.reference])
        self.assertEqual([item.reference for item in attachments.attached(host).members],
                         [c.reference, b.reference])
        self.assertEqual(len(fixtures.links(document.validate(host).Definitions[0])), 2)

    def test_malformed_attachment_text_is_preserved_and_not_editable(self):
        part = self.part("Pin")
        doc = part.Document
        root = document.validate(doc)
        for value in ('{damaged', '{"future":2}', '[{"kind":"unknown"}]'):
            root.PlusCollections = value
            before = doc.UndoCount
            self.assertTrue(attachments.attached(doc).error)
            with self.assertRaises(ValueError):
                attachments.set_attachments(doc, [])
            self.assertEqual(root.PlusCollections, value)
            self.assertEqual(doc.UndoCount, before)

    def test_aliases_and_replaced_collection_cannot_reset_existing_metadata(self):
        doc = self.part("Pin").Document
        root = document.validate(doc)
        group = store.create(self.out / "Hardware.cadcol")
        attachments.set_attachments(doc, [group.path])
        original = root.PlusCollections
        group.path.rename(self.out / "Moved.cadcol")
        store.create(group.path)
        entry, = attachments.attached(doc).members
        self.assertIn("mismatch", entry.error)
        with self.assertRaisesRegex(ValueError, "mismatch"):
            attachments.set_attachments(doc, [group.path])
        self.assertEqual(root.PlusCollections, original)
        alias = contract.Reference("../" + self.out.name + "/Hardware.cadcol", group.identity)
        raw = contract.encode_attachments([entry.reference, alias])
        root.PlusCollections = raw
        self.assertIn("Duplicate", attachments.attached(doc).error)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            attachments.set_attachments(doc, [])
        self.assertEqual(root.PlusCollections, raw)

    def test_absent_optional_property_is_created_only_on_edit(self):
        doc = self.part("Owner").Document
        root = document.validate(doc)
        root.removeProperty("PlusCollections")
        self.assertEqual(attachments.attached(doc), attachments.Attachments(()))
        self.assertNotIn("PlusCollections", root.PropertiesList)
        group = store.create(self.out / "Hardware.cadcol")
        attachments.set_attachments(doc, [group.path])
        self.assertIn("ReadOnly", root.getPropertyStatus("PlusCollections"))
        self.assertIn("Output", root.getPropertyStatus("PlusCollections"))
        self.assertEqual(attachments.attached(doc).members[0].path, group.path)

    def test_attachment_type_and_storage_guards(self):
        legacy = self.part("Legacy", split=False)
        pin = self.part("M5")
        group = store.create(self.out / "Hardware.cadcol")
        with self.assertRaisesRegex(ValueError, "schema 11"):
            store.save_members(group, [legacy.Document.FileName])
        with self.assertRaisesRegex(ValueError, "schema 11"):
            attachments.set_attachments(legacy.Document, [group.path])
        with self.assertRaisesRegex(ValueError, "Only collections"):
            attachments.set_attachments(pin.Document, [pin.Document.FileName])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            attachments.set_attachments(pin.Document, [group.path, group.path])
        self.assertEqual(document.validate(pin.Document).PlusCollections, "[]")
        with self.assertRaisesRegex(ValueError, "Save"):
            attachments.set_attachments(document.new_document("Unsaved", split=True), [group.path])
        self.assertEqual(store.read(group.path), group)
