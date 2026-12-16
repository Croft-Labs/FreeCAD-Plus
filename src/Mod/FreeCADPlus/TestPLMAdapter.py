# SPDX-License-Identifier: LGPL-2.1-or-later
"""Croft PLM against independent FreeCAD archives in a disposable GUI profile."""
import os
from pathlib import Path
import tempfile
import unittest

import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtTest

from croft_plm import Catalog, digest, restore_database
from freecad_plus import (collection_links, collection_store, document, hierarchy,
                          independent_files, part_identity, plm)


class TestSharedLeaf(unittest.TestCase):
    def test_only_saved_identical_excluded_leaves_can_repeat(self):
        from unittest.mock import Mock
        catalog = Mock()
        catalog.history.return_value = [dict(sha256="same", disposition=None)]
        a, b = Path("left/pin.cadprt"), Path("right/pin.cadprt")
        graph = {p: dict(part_id="pin", dependencies=set()) for p in (a, b)}
        hashes = {a: "same", b: "same"}
        plm._check_copies(catalog, graph, hashes, set(), set())
        for selected, live, values in [({a}, set(), hashes), (set(), {b}, hashes),
                                       (set(), set(), {a: "same", b: "changed"}),
                                       (set(), set(), {a: "new", b: "new"})]:
            with self.assertRaisesRegex(ValueError, "Multiple working copies"):
                plm._check_copies(catalog, graph, values, selected, live)
        graph[a]["dependencies"].add(Path("child.cadprt"))
        with self.assertRaisesRegex(ValueError, "Multiple working copies"):
            plm._check_copies(catalog, graph, hashes, set(), set())


class TestPLMAdapter(unittest.TestCase):
    def setUp(self):
        if not os.environ.get("PLUS_TEST_DIR") or App.listDocuments():
            self.skipTest("Use PLUS_TEST_DIR and an empty test profile")
        self.root = Path(tempfile.mkdtemp(dir=os.environ["PLUS_TEST_DIR"]))
        self.parts = self.root / "Working" / "Parts"
        self.parts.mkdir(parents=True)
        self.vault = self.root / "Drive" / "Croft PLM"
        self.catalog = plm.open_catalog(self.vault, database=self.root / "Local" / "catalog.db")
        self.addCleanup(self.catalog.close)
        self.addCleanup(self.close)

    def close(self):
        for name in reversed(list(App.listDocuments())):
            if name in App.listDocuments():
                App.closeDocument(name)
        QtTest.QTest.qWait(50)

    def part(self, name, folder=None):
        doc = document.new_document(name, split=True)
        model = doc.File.Definitions[0]
        model.Label = name
        document.save_document(doc, (folder or self.parts) / (name + ".cadprt"))
        return model

    def assembly(self):
        pin = self.part("Pin")
        with document.transaction(pin.Document, "Machine pin"):
            pin.newObject("Part::Box", "Stock").Length = 12
        document.save_document(pin.Document)
        washer = self.part("Washer")
        path = self.parts / "Library.cadcol"
        collection_store.create(path, [washer.Document.FileName, pin.Document.FileName])
        folder = self.parts.parent / "Assembly"
        folder.mkdir()
        wing = self.part("Wing", folder)
        hierarchy.add_child(wing, pin)
        hierarchy.add_instance(wing, pin, App.Placement(App.Vector(25, 0, 0), App.Rotation()))
        collection_links.set_attachments(wing.Document, [path])
        document.save_document(wing.Document)
        return wing, pin, washer

    def test_excluded_parts_keep_revision_pins_without_native_loading(self):
        from freecad_plus import display
        wing, pin, _ = self.assembly()
        pid, cid = wing.PlusPartId, pin.PlusPartId
        for link in wing.Group:
            if link.TypeId == "App::Link":
                display.set_state(wing, link, part_type="Excluded")
        source = document.save_document(wing.Document)
        self.close()
        c = self.catalog
        drafts = c.check_in(plm.prepare(c, source, include_dependencies=True))
        self.assertEqual(c.bom(drafts[pid]), {drafts[cid]: 2})
        self.assertEqual(c.where_used(drafts[cid]), {drafts[pid]: 2})
        self.assertFalse(App.listDocuments())
        path = c.checkout(drafts[pid], self.root / "Checkout")
        doc = document.open_document(path)
        self.assertEqual(set(App.listDocuments()), {doc.Name})
        owner = document.validate(doc).Definitions[0]
        link = next(obj for obj in owner.Group if obj.TypeId == "App::Link")
        display.set_state(owner, link, part_type="Bodies Only")
        self.assertEqual(link.LinkedObject.PlusPartId, cid)
        self.assertEqual(link.LinkedObject.Document.Stock.Length.Value, 12)

    def test_snapshot_release_restore_exact_geometry_without_library_or_sources(self):
        c = self.catalog
        wing, pin, unused = self.assembly()
        pid, cid = wing.PlusPartId, pin.PlusPartId
        source = Path(wing.Document.FileName)
        before = {p: digest(p) for p in self.root.rglob("*.cadprt")}
        batch = plm.prepare(c, source, include_dependencies=True, notes={cid: "Correct pin length"})
        self.assertEqual({s.part_id for s in batch}, {pid, cid})
        drafts = c.check_in(batch, note="Mount assembly")
        released = c.release(drafts.values(), on="2026-01-01")
        r1, pin1 = released[drafts[pid]], released[drafts[cid]]
        self.assertEqual(c.bom(r1), {pin1: 2})
        self.assertEqual(c.where_used(pin1), {r1: 2})
        self.assertIsNone(c.head(unused.PlusPartId))
        self.assertEqual(before, {p: digest(p) for p in before})
        self.assertEqual(c.revision(pin1)["auto_number"], part_identity.auto_number(pin))
        self.assertEqual(c.revision(pin1)["part_number"], part_identity.number(pin))
        with document.transaction(pin.Document, "Change pin length"):
            pin.Document.Stock.Length = 19
        document.save_document(pin.Document)
        draft = c.check_in(plm.prepare(c, pin.Document.FileName))[cid]
        pin2 = c.release([draft], on="2026-01-05")[draft]
        self.assertEqual(c.bom(r1), {pin1: 2})
        self.assertEqual(c.status(pin1), "obsolete")
        self.assertEqual(c.where_used(pin2), {})
        self.close()
        with self.assertRaisesRegex(ValueError, "differs"):
            plm.prepare(c, source, pins={cid: pin1})
        update = c.check_in(plm.prepare(c, source, pins={cid: pin2}))[pid]
        self.assertEqual(len(c.compare(r1, update)["placements"]), 2)
        self.assertEqual(c.bom(update), {pin2: 2})
        (self.root / "Working").rename(self.root / "Offline")
        backup = c.backup()
        database = restore_database(backup, self.root / "Recovery" / "db.sqlite", self.vault)
        with Catalog(database, self.vault) as recovered:
            for rev, length in ((r1, 12), (update, 19)):
                target = recovered.checkout(rev, self.root / f"Restored{length}")
                self.assertEqual(digest(target), before[source])
                doc = document.open_document(target)
                links = [o for o in doc.File.Definitions[0].Group if o.TypeId == "App::Link"]
                self.assertEqual(len(links), 2)
                self.assertEqual(links[0].LinkedObject, links[1].LinkedObject)
                self.assertAlmostEqual(links[1].Placement.Base.x, 25)
                owner = links[0].LinkedObject.Document
                self.assertAlmostEqual(owner.Stock.Shape.Volume, length * 100)
                self.assertTrue(collection_links.attached(doc).members[0].error)
                self.close()

    def test_selected_parts_and_explicit_release_order(self):
        c = self.catalog
        wing, pin, washer = self.assembly()
        with self.assertRaisesRegex(ValueError, "pin its revision"):
            plm.prepare(c, wing.Document.FileName)
        saved = c.check_in(plm.prepare(c, [pin.Document.FileName, washer.Document.FileName]))
        self.assertEqual(len(c.changes()), 2)
        pin_rev = saved[pin.PlusPartId]
        batch = plm.prepare(c, wing.Document.FileName, pins={pin.PlusPartId: pin_rev})
        wing_rev = c.check_in(batch)[wing.PlusPartId]
        with self.assertRaisesRegex(ValueError, "pinned child"):
            c.release([wing_rev])
        pin_release = c.release([pin_rev])[pin_rev]
        root_release = c.release([wing_rev])[wing_rev]
        self.assertEqual(c.bom(root_release), {pin_release: 2})

    def test_unsaved_and_replaced_sources_block_publication(self):
        c = self.catalog
        pin = self.part("Peg")
        path = Path(pin.Document.FileName)
        plan = plm.prepare(c, path)
        with document.transaction(pin.Document, "Rename"):
            pin.Label = "Adjusted peg"
        self.assertTrue(Gui.getDocument(pin.Document.Name).Modified)
        with self.assertRaisesRegex(ValueError, "Save"):
            plm.prepare(c, path)
        document.save_document(pin.Document)
        with self.assertRaisesRegex(ValueError, "changed"):
            c.check_in(plan)
        self.assertFalse(c.changes())
        part_id = pin.PlusPartId
        rev = c.check_in(plm.prepare(c, path))[part_id]
        self.assertEqual(c.revision(rev)["part_name"], "Adjusted peg")

    def test_independent_copy_and_renumber_are_separate_operations(self):
        c = self.catalog
        pin = self.part("Stud")
        path = Path(pin.Document.FileName)
        old_number = part_identity.number(pin)
        rev = c.check_in(plm.prepare(c, path))[pin.PlusPartId]
        new_number = old_number + "-B"
        part_identity.renumber(pin, new_number)
        document.save_document(pin.Document)
        new = c.check_in(plm.prepare(c, path))[pin.PlusPartId]
        self.assertEqual(c.revision(new)["label"], "V00-B")
        self.assertEqual(c.revision(rev)["part_number"], old_number)
        self.assertEqual(c.by_number(old_number)["part_number"], new_number)
        copy = independent_files.copy_part(pin.Document, self.parts / "Separate.cadprt")
        copy_plan, = plm.prepare(c, copy)
        self.assertNotEqual(copy_plan.part_id, pin.PlusPartId)
        self.assertNotEqual(copy_plan.auto_number, part_identity.auto_number(pin))
        c.check_in([copy_plan])

    def test_pinned_source_change_after_inspection_rejects_entire_check_in(self):
        c = self.catalog
        wing, pin, unused = self.assembly()
        saved = c.check_in(plm.prepare(c, pin.Document.FileName))
        pending = plm.prepare(c, wing.Document.FileName, pins=saved)
        with document.transaction(pin.Document, "Change after selection"):
            pin.Document.Stock.Length = 21
        document.save_document(pin.Document)
        with self.assertRaisesRegex(ValueError, "changed"):
            c.check_in(pending)
        self.assertIsNone(c.head(wing.PlusPartId))
        self.assertEqual(len(c.changes()), 1)

    def test_legacy_file_is_unchanged(self):
        doc = document.new_document("Legacy")
        path = self.parts / "Legacy.cadprt"
        document.save_document(doc, path)
        before = digest(path)
        with self.assertRaisesRegex(ValueError, "schema 11"):
            plm.prepare(self.catalog, path)
        self.assertEqual(digest(path), before)
        self.assertFalse(self.catalog.changes())
