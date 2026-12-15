# SPDX-License-Identifier: LGPL-2.1-or-later
"""Independent .cadprt and .cadcol operations in an isolated FreeCAD GUI."""

import json
import math
from pathlib import Path
import unittest
from unittest.mock import patch
from uuid import uuid4

import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtTest

from freecad_plus import (
    collection_links, collection_store as store, document, file_actions,
    editing, hierarchy, independent_files as files, mesh_shape, quantity_links, variables,
)
import TestSplitStorage as fixtures
from TestExternalDefinitions import digest


class TestIndependentFiles(unittest.TestCase):
    setUp = fixtures.TestSplitStorage.setUp
    close_files = fixtures.TestSplitStorage.close_files
    part = fixtures.TestSplitStorage.part
    assembly = fixtures.TestSplitStorage.assembly

    def test_create_without_placement_or_host(self):
        parent = self.part("Frame")
        source = App.ActiveDocument
        path = self.out / "Pin.cadprt"
        doc = file_actions.create_part(path)
        self.assertEqual(App.ActiveDocument, source)
        self.assertEqual(document.validate(doc).PlusSchema, 11)
        self.assertEqual(document.validate(doc).Definitions[0].Label, "Pin")
        self.assertEqual(document.validate(source).Imports, [])
        self.assertEqual(fixtures.links(parent), [])
        self.assertEqual(files.open_file(path), doc)
        with self.assertRaisesRegex(ValueError, "existing"):
            file_actions.create_part(path)
        self.close_files()
        self.assertEqual(document.validate(files.open_file(path)).PlusSchema, 11)

    def test_copy_rebases_excluded_links_without_loading_source(self):
        from freecad_plus import display, excluded
        frame, pin = self.assembly()
        target_id = pin.PlusPartId
        for link in fixtures.links(frame):
            display.set_state(frame, link, part_type="Excluded")
        source = document.save_document(frame.Document)
        self.close_files()
        folder = self.out / "Copies"
        folder.mkdir()
        parent = document.open_document(source)
        copy = files.copy_part(parent, folder / "Fork.cadprt")
        self.close_files()
        doc = document.open_document(copy)
        self.assertEqual(set(App.listDocuments()) - self.before, {doc.Name})
        owner = document.validate(doc).Definitions[0]
        link = fixtures.links(owner)[0]
        self.assertEqual(excluded.reference(link.LinkedObject).path, "../M5.cadprt")
        display.set_state(owner, link, part_type="Reference")
        self.assertEqual(link.LinkedObject.PlusPartId, target_id)

    def test_assembly_copy_moves_with_its_children(self):
        base = self.out / "Source"
        base.mkdir()
        parts = base / "Parts"
        parts.mkdir()
        pin = self.part("M5", folder=parts)
        frame = self.part("Frame", folder=base)
        hierarchy.add_child(frame, pin)
        document.save_document(frame.Document)
        child_id = pin.PlusPartId
        original = digest(frame.Document.FileName)
        files.copy_part(frame.Document, base / "Fork.cadprt")
        self.assertEqual(digest(frame.Document.FileName), original)
        self.close_files()
        target = self.out / "Relocated"
        base.rename(target)
        doc = files.open_file(target / "Fork.cadprt")
        link, = fixtures.links(document.validate(doc).Definitions[0])
        self.assertEqual(link.LinkedObject.PlusPartId, child_id)
        self.assertEqual(Path(link.LinkedObject.Document.FileName), target / "Parts" / "M5.cadprt")

    def test_fork_assembly_keeps_children_and_rebases_optional_groups(self):
        frame, pin = self.assembly()
        doc = frame.Document
        group = store.create(self.out / "Hardware.cadcol", [pin.Document.FileName])
        collection_links.set_attachments(doc, [group.path])
        source = document.save_document(doc)
        ids = (str(doc.Uid), frame.PlusPartId)
        occurrences = {link.PlusOccurrenceId for link in fixtures.links(frame)}
        original = digest(source), digest(pin.Document.FileName)
        folder = self.out / "Project"
        folder.mkdir()
        store.create(folder / group.path.name)
        before = set(App.listDocuments()), App.ActiveDocument, doc.UndoCount
        path = files.copy_part(doc, folder / "Bracket.cadprt")
        self.assertEqual((set(App.listDocuments()), App.ActiveDocument, doc.UndoCount), before)
        self.assertEqual((str(doc.Uid), frame.PlusPartId), ids)
        self.assertEqual({link.PlusOccurrenceId for link in fixtures.links(frame)}, occurrences)
        self.assertEqual(collection_links.attached(doc).members[0].reference.path, group.path.name)
        self.assertEqual((digest(source), digest(pin.Document.FileName)), original)
        self.close_files()
        copy = files.open_file(path)
        root = document.validate(copy)
        part = root.Definitions[0]
        self.assertEqual(part.Label, "Bracket")
        self.assertNotEqual(str(copy.Uid), ids[0])
        self.assertNotEqual(part.PlusPartId, ids[1])
        links = fixtures.links(part)
        self.assertEqual([link.Placement.Base.x for link in links], [0, 25])
        self.assertFalse(occurrences.intersection(link.PlusOccurrenceId for link in links))
        self.assertEqual(len(root.Imports), 1)
        self.assertEqual(Path(root.Imports[0].Document.FileName), self.out / "M5.cadprt")
        self.assertTrue(all(link.LinkedObject == root.Imports[0].Definitions[0] for link in links))
        self.assertEqual(collection_links.attached(copy).members[0].binding, (group.path, group.identity))

    def test_recovery_preserves_part_and_placement_identities(self):
        frame, pin = self.assembly()
        host = self.part("Plane")
        hierarchy.add_child(host, frame)
        document.save_document(host.Document)
        doc = host.Document
        before = str(doc.Uid), host.PlusPartId, fixtures.links(host)[0].PlusOccurrenceId
        path = files.copy_part(doc, self.out / "Recovery.cadprt", preserve_identity=True)
        self.close_files()
        copy = files.open_file(path)
        part = document.validate(copy).Definitions[0]
        self.assertEqual((str(copy.Uid), part.PlusPartId, fixtures.links(part)[0].PlusOccurrenceId), before)
        self.assertEqual(len(fixtures.links(fixtures.links(part)[0].LinkedObject)), 2)

    def test_variable_bound_copy_tracks_only_its_local_variable(self):
        part = self.part("Washer")
        doc = part.Document
        draft = variables.Draft(doc, part)
        row = draft.add("Width", "4 mm")
        draft.apply()
        feature = part.newObject("Part::Feature", "VariableConsumer")
        feature.addProperty("App::PropertyLength", "Length")
        quantity_links.apply(feature, {"@reference:Length": json.dumps(variables.ref(row, doc))})
        document.save_document(doc)
        path = files.copy_part(doc, self.out / "Fork.cadprt")
        copy = files.open_file(path)
        new = copy.getObject(feature.Name)
        saved = json.loads(new.QuantityReferenceBindings)
        self.assertEqual(next(iter(saved.values()))["reference"]["document"], str(copy.Uid))
        setattr(copy.getObject(row["object"]), row["property"], 9)
        copy.recompute()
        self.assertAlmostEqual(new.Length.Value, 9)
        self.assertAlmostEqual(feature.Length.Value, 4)

    def test_open_member_is_lazy_and_shared_across_groups_and_occurrences(self):
        frame, pin = self.assembly()
        washer = self.part("Washer")
        metric = store.create(self.out / "Metric.cadcol", [pin.Document.FileName, washer.Document.FileName])
        kit = store.create(self.out / "Kit.cadcol", [metric.path, frame.Document.FileName])
        self.close_files()
        (self.out / "Washer.cadprt").rename(self.out / "Away.cadprt")
        self.assertEqual(files.open_file(kit.path), kit)
        self.assertEqual(files.open_member(kit, [kit.members[0]]), metric)
        with self.assertRaises(ValueError):
            files.open_member(kit, [kit.members[0], metric.members[1]])
        self.assertEqual(set(App.listDocuments()), self.before)
        parent = files.open_member(kit, [kit.members[1]], hidden=False)
        child = files.open_member(kit, [kit.members[0], metric.members[0]])
        self.assertEqual(len(App.listDocuments()) - len(self.before), 2)
        self.assertEqual(App.ActiveDocument, parent)
        self.assertFalse(Gui.getDocument(child.Name).mdiViewsOfType("Gui::View3DInventor"))
        links = fixtures.links(document.validate(parent).Definitions[0])
        self.assertTrue(all(link.LinkedObject.Document == child for link in links))
        parent_hash = digest(parent.FileName)
        with document.transaction(child, "Add solid"):
            document.validate(child).Definitions[0].newObject("Part::Box", "Solid").Length = 12
        document.save_document(child)
        self.assertEqual(digest(parent.FileName), parent_hash)
        self.close_files()
        self.assertAlmostEqual(files.open_member(metric, [metric.members[0]]).Solid.Shape.Volume, 1200)

    def test_member_pin_rechecked_at_native_open_and_explicit_relink(self):
        pin = self.part("Pin")
        source = Path(pin.Document.FileName)
        kit = store.create(self.out / "Kit.cadcol", [source])
        fork = files.copy_part(pin.Document, self.out / "Fork.cadprt")
        recovered = files.copy_part(pin.Document, self.out / "Backup.cadprt", preserve_identity=True)
        self.close_files()
        old = store.member_at(kit, kit.members)
        fixtures.change_string(source, "PlusPartId", str(uuid4()))
        with patch.object(store, "member_at", return_value=old):
            with self.assertRaisesRegex(ValueError, "identity"):
                files.open_member(kit, kit.members)
        self.assertEqual(set(App.listDocuments()), self.before)
        with self.assertRaisesRegex(ValueError, "identity"):
            store.relink_member(kit, kit.members[0], fork)
        fixed = store.relink_member(kit, kit.members[0], recovered)
        self.assertEqual(Path(files.open_member(fixed, fixed.members).FileName), recovered)

    def test_relink_attachment_is_undoable_and_independent_of_bom(self):
        frame, pin = self.assembly()
        doc = frame.Document
        kit = store.create(self.out / "Kit.cadcol", [pin.Document.FileName])
        wrong = store.copy_collection(kit, self.out / "Wrong.cadcol")
        backup = store.copy_collection(kit, self.out / "Backup.cadcol", preserve_identity=True)
        collection_links.set_attachments(doc, [kit.path])
        ref = collection_links.attached(doc).members[0].reference
        original = digest(document.save_document(doc))
        occurrences = fixtures.links(frame)
        kit.path.rename(self.out / "Away.cadcol")
        undo = doc.UndoCount
        with self.assertRaisesRegex(ValueError, "identity"):
            collection_links.relink_attachment(doc, ref, wrong.path)
        self.assertEqual(doc.UndoCount, undo)
        self.assertTrue(collection_links.relink_attachment(doc, ref, backup.path))
        self.assertEqual(collection_links.attached(doc).members[0].binding, (backup.path, kit.identity))
        doc.undo()
        self.assertIsNone(collection_links.attached(doc).members[0].binding)
        doc.redo()
        self.assertEqual(fixtures.links(frame), occurrences)
        self.assertEqual(digest(doc.FileName), original)
        document.save_document(doc)
        self.close_files()
        parent = files.open_file(self.out / "Frame.cadprt")
        self.assertEqual(collection_links.attached(parent).members[0].path, backup.path)

    def test_fork_unsaved_solid_keeps_live_editor_and_original_bytes(self):
        pin = self.part("Pin")
        doc = pin.Document
        original = digest(doc.FileName)
        with document.transaction(doc, "Unsaved solid"):
            pin.newObject("Part::Box", "Solid").Length = 12
        gui = Gui.getDocument(doc.Name)
        before = doc.UndoCount, doc.RedoCount, doc.FileName, doc.Meta
        self.assertTrue(gui.Modified)
        path = files.copy_part(doc, self.out / "Fork.cadprt")
        self.assertTrue(gui.Modified)
        self.assertEqual((doc.UndoCount, doc.RedoCount, doc.FileName, doc.Meta), before)
        self.assertEqual(digest(doc.FileName), original)
        doc.undo()
        self.assertIsNone(doc.getObject("Solid"))
        self.assertAlmostEqual(files.open_file(path).Solid.Shape.Volume, 1200)

    def test_failure_and_collision_preserve_existing_documents_and_files(self):
        pin = self.part("Pin")
        doc = pin.Document
        dest = self.out / "Fork.cadprt"
        original = digest(doc.FileName)
        before = set(App.listDocuments())
        with self.assertRaises(FileExistsError):
            files.copy_part(doc, doc.FileName)
        with self.assertRaises(ValueError):
            files.copy_part(doc, self.out / "Pin.cadcol")
        with patch.object(files, "_fork", side_effect=ValueError("interrupted")):
            with self.assertRaisesRegex(ValueError, "interrupted"):
                files.copy_part(doc, dest)
        self.assertFalse(dest.exists())
        self.assertEqual(set(App.listDocuments()), before)
        self.assertEqual(App.ActiveDocument, doc)
        stage = files._stage

        def race(*args):
            ready = stage(*args)
            dest.write_bytes(b"late arrival")
            return ready

        with patch.object(files, "_stage", side_effect=race):
            with self.assertRaises(FileExistsError):
                files.copy_part(doc, dest)
        self.assertEqual(dest.read_bytes(), b"late arrival")
        self.assertEqual(digest(doc.FileName), original)
        self.assertFalse(list(self.out.glob(".copy-part-*")))

    def test_bad_metadata_safe_same_folder_and_blocked_across_folders(self):
        pin = self.part("Pin")
        doc = pin.Document
        root = document.validate(doc)
        root.PlusCollections = "unreadable"
        folder = self.out / "Elsewhere"
        folder.mkdir()
        with self.assertRaises(ValueError):
            files.copy_part(doc, folder / "Fork.cadprt")
        self.assertFalse(list(folder.iterdir()))
        path = files.copy_part(doc, self.out / "Fork.cadprt")
        self.assertEqual(document.validate(files.open_file(path)).PlusCollections, "unreadable")

    def test_legacy_and_unfinished_operations_cannot_fork(self):
        part = self.part("Legacy", split=False)
        dest = self.out / "New.cadprt"
        with self.assertRaisesRegex(ValueError, "schema 11"):
            files.copy_part(part.Document, dest)
        doc = self.part("Pin").Document
        doc.openTransaction("Unfinished")
        try:
            document.validate(doc).Definitions[0].Label = "Working"
            self.assertTrue(doc.HasPendingTransaction)
            with self.assertRaisesRegex(ValueError, "Finish"):
                files.copy_part(doc, dest)
            self.assertTrue(doc.HasPendingTransaction)
        finally:
            doc.abortTransaction()
        self.assertFalse(dest.exists())

    def test_mesh_copy_recomputes_without_mutating_source(self):
        part = self.part("Pin")
        doc = part.Document
        editing.edit((document.validate(doc).Group[0],))
        with document.transaction(doc, "Solid"):
            part.newObject("Part::Box", "Solid").Length = 12
        settings = dict(method=0, parameters=dict(LinearDeflection=.1,
                        AngularDeflection=math.radians(30), Relative=False),
                        colors=False, group_colors=False)
        mesh_shape.save(doc, [(doc.Solid, "")], settings)
        document.save_document(doc)
        path = files.copy_part(doc, self.out / "Fork.cadprt")
        fork = files.open_file(path)
        self.assertAlmostEqual(fork.Mesh.Mesh.BoundBox.XMax, 12)
        with document.transaction(fork, "Change length"):
            fork.Solid.Length = 18
        self.assertAlmostEqual(fork.Mesh.Mesh.BoundBox.XMax, 18)
        self.assertAlmostEqual(doc.Mesh.Mesh.BoundBox.XMax, 12)
        document.save_document(fork)
        self.close_files()
        self.assertAlmostEqual(files.open_file(path).Mesh.Mesh.BoundBox.XMax, 18)

    def test_failed_reopen_does_not_publish_or_leave_a_scratch_document(self):
        frame, pin = self.assembly()
        dest = self.out / "Fork.cadprt"
        before = set(App.listDocuments())
        verify = files._verify_copy

        def corrupt(source, path, *args):
            fixtures.change_string(path, "PlusCollections", "modified after save")
            verify(source, path, *args)

        with patch.object(files, "_verify_copy", side_effect=corrupt):
            with self.assertRaisesRegex(ValueError, "collection information"):
                files.copy_part(frame.Document, dest)
        self.assertEqual(set(App.listDocuments()), before)
        self.assertFalse(dest.exists())
        self.assertFalse(list(self.out.glob(".copy-part-*")))

    def test_deferred_cleanup_does_not_close_reopened_collection_member(self):
        frame, pin = self.assembly()
        kit = store.create(self.out / "Kit.cadcol", [pin.Document.FileName])
        self.close_files()
        host = files.open_file(self.out / "Frame.cadprt")
        child = files.open_member(kit, kit.members)
        name = child.Name
        self.assertFalse(Gui.getDocument(name).mdiViewsOfType("Gui::View3DInventor"))
        App.closeDocument(host.Name)
        if name in App.listDocuments():
            App.closeDocument(name)
        # Same name, same path and even the same UUID, but a new native owner.
        reopened = files.open_member(kit, kit.members)
        self.assertEqual(reopened.Name, name)
        QtTest.QTest.qWait(50)
        self.assertIn(name, App.listDocuments())
        self.assertEqual(App.getDocument(name), reopened)

    def test_deferred_cleanup_still_closes_unreferenced_hidden_child(self):
        self.assembly()
        self.close_files()
        host = files.open_file(self.out / "Frame.cadprt")
        child = document.validate(host).Imports[0].Document.Name
        App.closeDocument(host.Name)
        QtTest.QTest.qWait(50)
        self.assertNotIn(child, App.listDocuments())

    def test_deferred_cleanup_spares_a_newly_visible_or_modified_child(self):
        self.assembly()
        self.close_files()
        for visible in (True, False):
            host = files.open_file(self.out / "Frame.cadprt")
            child = document.validate(host).Imports[0].Document.Name
            App.closeDocument(host.Name)
            gui = Gui.getDocument(child)
            if visible:
                gui.createView("Gui::View3DInventor")
            else:
                gui.Modified = True
            QtTest.QTest.qWait(50)
            self.assertIn(child, App.listDocuments())
            self.close_files()

    def test_recovery_name_cannot_shadow_a_required_dependency(self):
        frame, pin = self.assembly()
        folder = self.out / "Elsewhere"
        folder.mkdir()
        with self.assertRaisesRegex(ValueError, "dependency"):
            files.copy_part(frame.Document, folder / "M5.cadprt", preserve_identity=True)
        self.assertFalse(list(folder.iterdir()))
