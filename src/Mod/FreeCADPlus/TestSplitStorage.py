# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native split storage tests. Require an isolated PLUS_TEST_DIR and GUI profile."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import UUID, uuid4

import FreeCAD as App
from freecad_plus import (
    document, external, file_actions, file_contract, file_recovery, hierarchy,
    instance_remove, panel,
)
from TestExternalDefinitions import digest, rewrite_archive


def links(part):
    return [child for child in part.Group if child.TypeId == "App::Link"]


def change_string(path, name, value):
    def edit(xml):
        field = xml.find(f".//Property[@name='{name}']/String")
        field.set("value", value)
    rewrite_archive(path, edit)


class TestSplitStorage(unittest.TestCase):
    def setUp(self):
        if not os.environ.get("PLUS_TEST_DIR"):
            self.skipTest("Set PLUS_TEST_DIR to an isolated validation directory")
        self.before = set(App.listDocuments())
        self.out = Path(tempfile.mkdtemp(dir=os.environ["PLUS_TEST_DIR"]))
        self.addCleanup(self.close_files)

    def close_files(self):
        for name in reversed(list(App.listDocuments())):
            if name not in self.before and name in App.listDocuments():
                App.closeDocument(name)

    def part(self, name, *, split=True, folder=None):
        doc = document.new_document(name, split=split)
        path = (folder or self.out) / (name + ".cadprt")
        root = document.validate(doc)
        if not split:
            root.Definitions[0].Label = name
        document.save_document(doc, path)
        return root.Definitions[0]

    def assembly(self):
        pin = self.part("M5")
        frame = self.part("Frame")
        hierarchy.add_child(frame, pin)
        hierarchy.add_instance(frame, pin, App.Placement(App.Vector(25, 0, 0), App.Rotation()))
        document.save_document(frame.Document)
        return frame, pin

    def test_identity_and_label_survive_reopen(self):
        pin = self.part("Pin")
        doc = pin.Document
        root = document.validate(doc)
        uid, part_id = str(doc.Uid), pin.PlusPartId
        self.assertEqual(UUID(part_id).version, 4)
        self.assertIn("ReadOnly", pin.getPropertyStatus("PlusPartId"))
        self.assertEqual(root.PlusCollections, "[]")
        self.assertEqual(root.PlusSchema, file_contract.SPLIT_SCHEMA)
        hierarchy.rename_definition(pin, "Hinge pin")
        document.save_document(doc)
        self.close_files()
        reopened = document.open_document(self.out / "Pin.cadprt")
        saved = document.validate(reopened).Definitions[0]
        self.assertEqual((str(reopened.Uid), saved.PlusPartId, saved.Label), (uid, part_id, "Hinge pin"))

    def test_split_file_rejects_additional_local_parts_and_catalog_only_imports(self):
        host, other = self.part("Host"), self.part("Other")
        before = len(host.Document.Objects), host.Document.UndoCount
        with self.assertRaisesRegex(ValueError, "separate"):
            hierarchy.create_definition(host.Document, "Extra")
        with self.assertRaisesRegex(ValueError, "Add Component"):
            external.import_file(host.Document, other.Document)
        self.assertEqual((len(host.Document.Objects), host.Document.UndoCount), before)
        self.assertEqual(document.validate(host.Document).Imports, [])

    def test_legacy_file_round_trip_and_split_parent_rejection(self):
        first = self.part("Legacy", split=False)
        extra = hierarchy.create_definition(first.Document, "Second")
        hierarchy.add_child(first, extra)
        path = document.save_document(first.Document)
        original = digest(path)
        self.close_files()
        legacy = document.open_document(path)
        root = document.validate(legacy)
        self.assertEqual(root.PlusSchema, 10)
        self.assertEqual(len(root.Definitions), 2)
        self.assertNotIn("PlusPartId", root.Definitions[0].PropertiesList)
        host = self.part("Host")
        with self.assertRaisesRegex(ValueError, "schema 11"):
            hierarchy.add_child(host, root.Definitions[0])
        self.assertEqual(digest(path), original)
        self.assertEqual(links(host), [])

    def test_explicit_child_creation_and_rollback(self):
        frame = self.part("Frame")
        path = self.out / "M5.cadprt"
        before = digest(frame.Document.FileName)
        original = hierarchy._place_instance

        def fail(owner, *args):
            if owner == frame:
                raise RuntimeError("injected placement failure")
            return original(owner, *args)

        with patch.object(hierarchy, "_place_instance", side_effect=fail):
            with self.assertRaisesRegex(RuntimeError, "injected"):
                file_actions.create_linked_file(frame.Document, path, owner=frame)
        self.assertFalse(path.exists())
        self.assertEqual(document.validate(frame.Document).Imports, [])
        child = file_actions.create_linked_file(frame.Document, path, owner=frame)
        self.assertEqual(document.validate(child).PlusSchema, 11)
        self.assertEqual(links(frame)[0].LinkedObject.Document, child)
        self.assertEqual(digest(frame.Document.FileName), before)
        fingerprint = digest(path)
        with self.assertRaisesRegex(ValueError, "existing files"):
            file_actions.create_linked_file(frame.Document, path, owner=frame)
        self.assertEqual(digest(path), fingerprint)
        document.save_document(frame.Document)
        self.close_files()
        host = document.open_document(self.out / "Frame.cadprt")
        self.assertEqual(links(document.validate(host).Definitions[0])[0].LinkedObject.Label, "M5")

    def test_nested_direct_reuse_and_independent_save(self):
        frame, pin = self.assembly()
        aircraft = self.part("Aircraft")
        hierarchy.add_children(aircraft, [frame, pin])
        root = document.validate(aircraft.Document)
        self.assertEqual(len(root.Imports), 2)
        host_path = document.save_document(aircraft.Document)
        frame_path = Path(frame.Document.FileName)
        before = digest(host_path), digest(frame_path)
        paths = [link.PlusOccurrenceId for link in links(frame)]
        self.assertEqual(len(set(paths)), 2)
        self.assertTrue(all(UUID(item).version == 4 for item in paths))
        with document.transaction(pin.Document, "Independent geometry"):
            pin.newObject("Part::Box", "Bolt").Length = 13
        external.save_definition(pin)
        self.assertEqual(before, (digest(host_path), digest(frame_path)))
        self.close_files()
        doc = document.open_document(host_path)
        outer, direct = links(document.validate(doc).Definitions[0])
        pins = links(outer.LinkedObject)
        self.assertEqual([link.PlusOccurrenceId for link in pins], paths)
        self.assertEqual([link.LinkPlacement.Base.x for link in pins], [0, 25])
        self.assertTrue(all(link.LinkedObject == direct.LinkedObject for link in pins))
        self.assertEqual(direct.LinkedObject.Document.Bolt.Length.Value, 13)

    def test_unavailable_and_damaged_collection_metadata_is_optional(self):
        frame, pin = self.assembly()
        root = document.validate(frame.Document)
        library = file_contract.Reference("Missing.cadcol", file_contract.CollectionIdentity(str(uuid4())))
        path = self.out / "Frame.cadprt"
        for text in (file_contract.encode_attachments([library]), "{damaged"):
            root.PlusCollections = text
            document.save_document(root.Document)
            self.close_files()
            root = document.validate(document.open_document(path))
            self.assertEqual(root.PlusCollections, text)
            self.assertEqual(len(links(root.Definitions[0])), 2)
            self.assertEqual(len(external.archive_graph(path)), 2)

    def test_missing_source_and_substitution_with_same_uid_fail_preflight(self):
        self.assembly()
        self.close_files()
        host = self.out / "Frame.cadprt"
        pin = self.out / "M5.cadprt"
        moved = pin.rename(self.out / "Moved.cadprt")
        with self.assertRaises(external.MissingReference):
            document.open_document(host)
        change_string(moved, "PlusPartId", str(uuid4()))
        with self.assertRaisesRegex(ValueError, "mismatched"):
            file_recovery.open_resolved(host, {pin: moved})
        moved.rename(pin)
        with self.assertRaisesRegex(ValueError, "mismatched"):
            document.open_document(host)
        self.assertEqual(set(App.listDocuments()), self.before)

    def test_changed_child_on_disk_blocks_native_and_service_save(self):
        frame, pin = self.assembly()
        path = frame.Document.FileName
        original = digest(path)
        change_string(pin.Document.FileName, "PlusPartId", str(uuid4()))
        with self.assertRaisesRegex(ValueError, "identity"):
            document.save_document(frame.Document)
        with self.assertRaisesRegex(RuntimeError, "identity"):
            frame.Document.save()
        self.assertEqual(digest(path), original)

    def test_duplicate_occurrences_and_broken_root_fail_before_restore(self):
        frame, pin = self.assembly()
        second_id = links(frame)[1].PlusOccurrenceId
        path = frame.Document.FileName
        self.close_files()
        change_string(path, "PlusOccurrenceId", second_id)
        with self.assertRaisesRegex(ValueError, "Duplicate occurrence"):
            document.open_document(path)

        def detach(xml):
            node = xml.find("./ObjectData/Object[@name='File']/Properties/Property[@name='Group']/LinkList")
            node.clear()
        rewrite_archive(path, detach)
        with self.assertRaisesRegex(ValueError, "display link"):
            document.open_document(path)
        self.assertEqual(set(App.listDocuments()), self.before)

    def test_disallow_overwrite_of_different_identity(self):
        first, second = self.part("First"), self.part("Second")
        path = first.Document.FileName
        before = digest(path)
        with self.assertRaisesRegex(ValueError, "identity"):
            document.save_document(second.Document, path)
        self.assertEqual(digest(path), before)

    def test_recovery_copy_in_another_folder_retains_physical_bindings(self):
        frame, pin = self.assembly()
        foreign = self.out / "backup"
        foreign.mkdir()
        path = foreign / "FrameCopy.cadprt"
        frame.Document.saveCopy(str(path))
        saved = frame.PlusPartId, pin.PlusPartId
        self.close_files()
        reopened = document.validate(document.open_document(path)).Definitions[0]
        self.assertEqual((reopened.PlusPartId, links(reopened)[0].LinkedObject.PlusPartId), saved)

    def test_last_placement_removal_prunes_only_its_source_and_supports_undo(self):
        from PySide6 import QtTest
        from freecad_plus import editing

        frame, pin = self.assembly()
        doc = frame.Document
        root = document.validate(doc)
        source_digest = digest(pin.Document.FileName)
        editing.edit((root.Group[0],))
        dock = panel.show_panel()
        QtTest.QTest.qWait(80)
        dock.activate_assembly(frame, (root.Group[0],))
        dock.tabs.setCurrentIndex(1)
        last = links(frame)[1].PlusOccurrenceId
        for remaining in (1, 0):
            dock.refresh()
            key = panel.identity(links(frame)[0])
            row = next(item.data(0, panel._ROLE) for item in dock._maps[1].values()
                       if item.data(0, panel._ROLE).kind == "occurrence"
                       and item.data(0, panel._ROLE).path[-1] == key)
            instance_remove.remove(dock, instance_remove.plan(dock, row))
            self.assertEqual(len(document.validate(doc).Imports), remaining)
        doc.undo()
        doc.recompute()
        self.assertEqual(len(document.validate(doc).Imports), 1)
        self.assertEqual(links(frame)[0].PlusOccurrenceId, last)
        doc.redo()
        doc.recompute()
        path = document.save_document(doc)
        self.assertEqual(len(external.archive_graph(path)), 1)
        self.assertEqual(digest(pin.Document.FileName), source_digest)

    def test_sibling_directory_and_verified_relocation(self):
        folder = self.out / "Hardware"
        folder.mkdir()
        pin = self.part("M5", folder=folder)
        frame = self.part("Frame")
        link = hierarchy.add_child(frame, pin)
        occurrence = link.PlusOccurrenceId
        path = document.save_document(frame.Document)
        self.close_files()
        original = folder / "M5.cadprt"
        moved = original.rename(self.out / "New name.cadprt")
        doc = file_recovery.open_resolved(path, {original: moved})
        part = document.validate(doc).Definitions[0]
        self.assertEqual(links(part)[0].PlusOccurrenceId, occurrence)
        document.save_document(doc)
        self.close_files()
        self.assertIn(moved.resolve(), external.archive_graph(path))
        self.assertEqual(document.validate(document.open_document(path)).PlusSchema, 11)

    def test_native_copy_cannot_publish_invalid_placement(self):
        frame, pin = self.assembly()
        before = digest(frame.Document.FileName)
        bad = self.out / "Invalid.cadprt"
        links(frame)[0].PlusTargetPartId = str(uuid4())
        with self.assertRaisesRegex(RuntimeError, "mismatched"):
            frame.Document.saveCopy(str(bad))
        self.assertFalse(bad.exists())
        self.assertEqual(digest(frame.Document.FileName), before)

    def test_cycle_is_rejected_before_changes(self):
        frame, pin = self.assembly()
        before = pin.Document.UndoCount
        with self.assertRaisesRegex(ValueError, "Circular"):
            hierarchy.add_child(pin, frame)
        self.assertEqual(pin.Document.UndoCount, before)
        self.assertEqual(document.validate(pin.Document).Imports, [])

    def test_direct_link_with_a_wrong_native_uid_cannot_be_saved(self):
        frame, pin = self.assembly()
        original = digest(frame.Document.FileName)
        rewrite_archive(pin.Document.FileName, lambda xml: xml.find(
            "./Properties/Property[@name='Uid']/Uuid").set("value", str(uuid4())))
        with self.assertRaisesRegex(ValueError, "identity"):
            document.save_document(frame.Document)
        self.assertEqual(digest(frame.Document.FileName), original)

    def test_failure_after_publication_does_not_remove_another_writers_file(self):
        host = self.part("Host")
        path = self.out / "NewPart.cadprt"

        def replace(*args):
            competing = self.out / "concurrent"
            competing.write_bytes(b"Concurrent file")
            competing.replace(path)
            raise RuntimeError("placement interrupted")

        with patch.object(hierarchy, "add_child", side_effect=replace):
            with self.assertRaisesRegex(RuntimeError, "interrupted"):
                file_actions.create_linked_file(host.Document, path, owner=host)
        self.assertEqual(path.read_bytes(), b"Concurrent file")
        self.assertEqual(document.validate(host.Document).Imports, [])

    def test_legacy_export_remains_self_contained(self):
        from freecad_plus import part_transfer_ops
        frame, pin = self.assembly()
        source_id = pin.PlusPartId
        path = self.out / "Portable.cadprt"
        part_transfer_ops.export_parts([frame], path)
        self.assertEqual(len(external.archive_graph(path)), 1)
        self.assertEqual(pin.PlusPartId, source_id)
        self.close_files()
        root = document.validate(document.open_document(path))
        self.assertEqual(root.PlusSchema, 10)
        self.assertEqual(len(root.Definitions), 2)
        self.assertEqual(root.Imports, [])
