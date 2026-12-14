# SPDX-License-Identifier: LGPL-2.1-or-later
"""Copy-only migration checks. Run in an isolated FreeCAD GUI with PLUS_TEST_DIR."""

import json
import os
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch
from uuid import uuid4

import FreeCAD as App

from freecad_plus import (
    collection_links, collection_store as store, constraints, document, editing, external,
    hierarchy, independent_files, legacy_split as split,
)
from TestExternalDefinitions import digest
from TestFileContract import BASELINE
import TestSplitStorage as fixtures


def read_map(path):
    return {Path(item["path"]).name: item for item in json.loads(path.read_text("utf-8"))["sources"]}


class TestLegacySplit(unittest.TestCase):
    close_files = fixtures.TestSplitStorage.close_files
    part = fixtures.TestSplitStorage.part

    def setUp(self):
        fixtures.TestSplitStorage.setUp(self)
        self.dest = self.out / "Converted"

    def baseline(self):
        folder = self.out / "Original"
        shutil.copytree(Path(os.environ.get("PLUS_BASELINE", BASELINE)), folder)
        hashes = json.loads((folder / "sha256.json").read_text())
        self.assertEqual({p.name: digest(p) for p in folder.glob("*.cadprt")}, hashes)
        return folder, hashes

    def test_aircraft_graph_survives_move_without_legacy_sources(self):
        folder, hashes = self.baseline()
        inputs = [folder / name for name in ("Aircraft.cadprt", "Frame.cadprt", "Aircraft.cadprt")]
        manifest = split.convert(inputs, self.dest)
        self.assertEqual(set(App.listDocuments()), self.before)
        mapped = read_map(manifest)
        self.assertEqual(set(mapped), set(hashes))
        records = [part for item in mapped.values() for part in item["parts"]]
        self.assertEqual(len(records), 7)
        for field in ("file", "document_uid", "part_id"):
            self.assertEqual(len({p[field] for p in records}), 7)
        for name, item in mapped.items():
            self.assertEqual(item["sha256"], hashes[name])
            self.assertEqual(digest(folder / name), hashes[name])
            for part in item["parts"]:
                self.assertEqual(part["source_id"], part["definition_id"])
                self.assertEqual(part["source_name"], part["definition"])
        self.assertEqual(len(list(self.dest.iterdir())), 12)
        outputs = json.loads(manifest.read_text("utf-8"))["outputs"]
        self.assertEqual(outputs, {p.name: digest(p) for p in self.dest.glob("*.cad*")})
        self.assertEqual(mapped["Pin.cadprt"]["display_link"]["target"], mapped["Pin.cadprt"]["primary"])
        folder.rename(self.out / "Offline")
        moved = self.dest.rename(self.out / "Relocated")
        host = document.open_document(moved / mapped["Aircraft.cadprt"]["primary"])
        root = document.validate(host)
        self.assertEqual(len(App.listDocuments()) - len(self.before), 6)
        frame, gear = fixtures.links(root.Definitions[0])
        first, second = fixtures.links(frame.LinkedObject)
        self.assertEqual(first.LinkedObject, second.LinkedObject)
        self.assertNotEqual(first.PlusOccurrenceId, second.PlusOccurrenceId)
        self.assertEqual([link.Placement.Base.x for link in (first, second)], [5, 45])
        landing = gear.LinkedObject
        mount, = fixtures.links(landing)
        plates = fixtures.links(mount.LinkedObject)
        self.assertEqual(plates[0].LinkedObject, plates[1].LinkedObject)
        self.assertEqual([p.Placement.Base.x for p in plates], [0, 40])
        self.assertAlmostEqual(plates[0].LinkedObject.Document.Bracket.Shape.Volume, 1080)
        self.assertEqual(constraints.joints(landing)[0].Reference2[0], mount)
        self.assertEqual(constraints.solver_for(landing).solve(), 0)
        group, = collection_links.attached(host).members
        self.assertEqual(group.binding[0], moved / "Aircraft.cadcol")
        gear_group = store.read(moved / "Gear.cadcol")
        self.assertEqual(len(gear_group.members), 4)
        spacer = independent_files.open_member(gear_group, [gear_group.members[3]])
        self.assertEqual(document.validate(spacer).Definitions[0].Label, "Unused spacer")
        self.assertGreater(spacer.Spacer.Shape.Volume, 0)
        self.assertEqual(len(App.listDocuments()) - len(self.before), 7)
        editing.edit((root.Group[0], frame, second))
        pin = first.LinkedObject.Document
        self.assertEqual(editing.context_path(host)[0], first.LinkedObject)
        self.assertEqual(pin.Mesh.MeshSources[0][0], pin.Pad)
        sketch, = pin.findObjects("Sketcher::SketchObject")
        with document.transaction(pin, "Resize converted pin"):
            sketch.setDatum(0, App.Units.Quantity("3 mm"))
        for action, length in ((None, 12), (pin.undo, 10), (pin.redo, 12)):
            if action:
                action()
            pin.recompute()
            self.assertTrue(pin.Pad.Shape.isValid())
            self.assertAlmostEqual(pin.Pad.Length.Value, length)
            self.assertAlmostEqual(pin.Mesh.Mesh.BoundBox.ZLength, length, places=5)
        self.assertEqual({p.name: digest(p) for p in (self.out / "Offline").glob("*.cadprt")}, hashes)

    def test_multiple_root_placements_get_a_real_assembly(self):
        pin = self.part("Pin", split=False)
        doc = pin.Document
        root = document.validate(doc)
        old = root.Group[0]
        old.LinkPlacement = App.Placement(App.Vector(2, 3, 4), App.Rotation())
        pose = App.Placement(App.Vector(16, 4, 9), App.Rotation(App.Vector(0, 0, 1), 35))
        repeated = hierarchy.add_instance(root, pin, pose)
        ids = [old.ID, repeated.ID]
        path = document.save_document(doc)
        self.close_files()
        record = read_map(split.convert(path, self.dest))[path.name]
        self.assertEqual(len(record["parts"]), 2)
        assembly = next(p for p in record["parts"] if p["root_assembly"])
        self.assertEqual(record["primary"], assembly["file"])
        self.assertEqual([p["source_id"] for p in assembly["placements"]], ids)
        host = document.open_document(self.dest / record["primary"])
        root = document.validate(host)
        self.assertEqual(len(root.Group), 1)
        a, b = fixtures.links(root.Definitions[0])
        self.assertEqual(a.LinkedObject, b.LinkedObject)
        self.assertEqual(a.LinkPlacement.Base, App.Vector(2, 3, 4))
        self.assertTrue(b.LinkPlacement.isSame(pose, 1e-7))
        self.assertEqual(len(root.Imports), 1)

    def test_zero_placements_retains_catalog_only_imports(self):
        pin = self.part("Pin", split=False)
        owner = self.part("Library", split=False)
        doc = owner.Document
        external.import_file(doc, pin.Document)
        root = document.validate(doc)
        with document.transaction(doc, "Remove root display"):
            doc.removeObject(root.Group[0].Name)
        source = document.save_document(doc)
        self.close_files()
        record = read_map(split.convert(source, self.dest))[source.name]
        self.assertIsNone(record["primary"])
        self.assertEqual(len(record["parts"]), 1)
        part, group = store.resolve(store.read(self.dest / record["collection"]))
        self.assertEqual(len(group.children), 1)
        self.assertFalse(group.error)
        self.assertFalse(document.validate(document.open_document(part.path)).Imports)

    def test_same_uuid_different_paths_and_duplicate_labels_stay_distinct(self):
        pin = self.part("Pin", split=False)
        path = Path(pin.Document.FileName)
        self.close_files()
        revision = self.out / "Older.cadprt"
        shutil.copyfile(path, revision)
        mapped = read_map(split.convert([path, revision], self.dest))
        a, b = mapped.values()
        self.assertEqual(a["document_uid"], b["document_uid"])
        self.assertNotEqual(a["primary"], b["primary"])
        self.assertNotEqual(a["parts"][0]["part_id"], b["parts"][0]["part_id"])
        self.assertEqual(a["parts"][0]["label"], b["parts"][0]["label"])

    def test_missing_and_substituted_dependencies_block_publication(self):
        folder, hashes = self.baseline()
        entry = folder / "Aircraft.cadprt"
        pin = folder / "Pin.cadprt"
        pin.rename(folder / "Away.cadprt")
        with self.assertRaises(external.MissingReference):
            split.convert(entry, self.dest)
        shutil.copyfile(folder / "Gear.cadprt", pin)
        with self.assertRaisesRegex(ValueError, "identity"):
            split.convert(entry, self.dest)
        self.assertEqual(digest(entry), hashes[entry.name])
        self.assert_unpublished()

    def assert_unpublished(self):
        self.assertFalse(self.dest.exists())
        self.assertEqual(set(App.listDocuments()), self.before)
        self.assertFalse(list(self.out.glob(".legacy-split-*")))

    def test_cross_part_expression_stops_instead_of_baking_a_value(self):
        first = self.part("First", split=False)
        other = hierarchy.create_definition(first.Document, "Other")
        with document.transaction(first.Document, "Cross-part input"):
            driver = first.newObject("Part::Box", "Driver")
            driven = other.newObject("Part::Box", "Driven")
            driven.setExpression("Length", driver.Name + ".Length")
        path = document.save_document(first.Document)
        self.close_files()
        before = digest(path)
        with self.assertRaisesRegex(ValueError, "cross-part"):
            split.convert(path, self.dest)
        self.assertEqual(digest(path), before)
        self.assert_unpublished()

    def test_source_open_or_already_split_is_rejected(self):
        pin = self.part("Pin", split=False)
        doc = pin.Document
        path = Path(doc.FileName)
        before = digest(path)
        pin.Label = "Unsaved change"
        with self.assertRaisesRegex(ValueError, "Close"):
            split.convert(path, self.dest)
        self.assertEqual(document.validate(doc).Definitions[0].Label, "Unsaved change")
        self.assertEqual(digest(path), before)
        saved = Path(self.part("Split").Document.FileName)
        self.close_files()
        with self.assertRaisesRegex(ValueError, "legacy"):
            split.convert(saved, self.dest)
        self.assert_unpublished()

    def test_reopen_detects_staged_identity_substitution(self):
        folder, hashes = self.baseline()
        verify = split._verify

        def substitute(directory, ordered, parts, groups, attached):
            first = next(iter(parts.values()))
            fixtures.change_string(directory / first["file"], "PlusPartId", str(uuid4()))
            verify(directory, ordered, parts, groups, attached)

        with patch.object(split, "_verify", side_effect=substitute):
            with self.assertRaisesRegex(ValueError, "identity"):
                split.convert(folder / "Pin.cadprt", self.dest)
        self.assert_unpublished()
        self.assertEqual(digest(folder / "Pin.cadprt"), hashes["Pin.cadprt"])

    def test_post_verification_change_blocks_publication(self):
        folder, hashes = self.baseline()
        verify = split._verify

        def alter(directory, *args):
            verify(directory, *args)
            (directory / "Pin.cadcol").write_bytes(b"unexpected change")

        with patch.object(split, "_verify", side_effect=alter):
            with self.assertRaisesRegex(ValueError, "package changed"):
                split.convert(folder / "Pin.cadprt", self.dest)
        self.assert_unpublished()
        self.assertEqual(digest(folder / "Pin.cadprt"), hashes["Pin.cadprt"])

    def test_geometry_mismatch_stops_before_publication(self):
        owner = self.part("Box", split=False)
        owner.newObject("Part::Box", "Stock").Length = 25
        path = document.save_document(owner.Document)
        self.close_files()
        before = digest(path)
        verify = split._verify_part

        def change(source, root, *args):
            root.Document.Stock.Length = 20
            root.Document.recompute()
            verify(source, root, *args)

        with patch.object(split, "_verify_part", side_effect=change):
            with self.assertRaisesRegex(ValueError, "geometry"):
                split.convert(path, self.dest)
        self.assert_unpublished()
        self.assertEqual(digest(path), before)

    def test_changed_source_and_destination_collision_are_never_overwritten(self):
        folder, hashes = self.baseline()
        pin = folder / "Pin.cadprt"
        other = folder / "Gear.cadprt"
        verify = split._verify

        def change(*args):
            verify(*args)
            shutil.copyfile(other, pin)

        with patch.object(split, "_verify", side_effect=change):
            with self.assertRaisesRegex(ValueError, "source file changed"):
                split.convert(pin, self.dest)
        self.assertEqual(digest(pin), hashes[other.name])
        self.assert_unpublished()
        publish = split._publish

        def collide(folder, destination):
            destination.mkdir()
            (destination / "existing").write_bytes(b"retained")
            publish(folder, destination)

        with patch.object(split, "_publish", side_effect=collide):
            with self.assertRaises(FileExistsError):
                split.convert(other, self.dest)
        with self.assertRaises(FileExistsError):
            split.convert(other, self.dest)
        self.assertEqual((self.dest / "existing").read_bytes(), b"retained")
        self.assertEqual(len(list(self.dest.iterdir())), 1)
        self.assertFalse(list(self.out.glob(".legacy-split-*")))

    def test_conversion_keeps_an_unrelated_document_and_its_undo_history(self):
        folder, _ = self.baseline()
        editor = self.part("Work")
        doc = editor.Document
        with document.transaction(doc, "Unsaved"):
            editor.Label = "Unsaved work"
        before = doc.UndoCount, digest(doc.FileName), set(App.listDocuments())
        split.convert(folder / "Frame.cadprt", self.dest)
        self.assertEqual(App.ActiveDocument, doc)
        self.assertEqual((doc.UndoCount, digest(doc.FileName), set(App.listDocuments())), before)
        self.assertEqual(editor.Label, "Unsaved work")
        doc.undo()
        self.assertEqual(editor.Label, "Work")

    def test_local_clone_promotes_to_external_child_and_tracks_edits(self):
        from freecad_plus import derived_geometry
        parent = self.part("Bracket", split=False)
        doc = parent.Document
        child = hierarchy.create_definition(doc, "Block")
        box = child.newObject("Part::Box", "Solid")
        doc.recompute()
        link = hierarchy.add_child(parent, child)
        editing.edit((document.validate(doc).Group[0],))
        clone = derived_geometry.save(doc, [(link, box.Name + ".")])[0]
        name = clone.Name
        path = document.save_document(doc)
        self.close_files()
        entry = read_map(split.convert(path, self.dest))[path.name]
        host = document.open_document(self.dest / entry["primary"])
        owner = document.validate(host).Imports[0].Document
        result = host.getObject(name)
        self.assertEqual(result.SourceObject, owner.Solid)
        with document.transaction(owner, "Change cloned input"):
            owner.Solid.Length = 24
        host.recompute()
        self.assertAlmostEqual(result.Shape.Volume, 2400)

    def test_single_root_pose_and_display_survive(self):
        from freecad_plus import display
        pin = self.part("Pin", split=False)
        doc = pin.Document
        link, = document.validate(doc).Group
        pose = App.Placement(App.Vector(4, 6, 12), App.Rotation(App.Vector(1, 0, 0), 90))
        link.LinkPlacement = pose
        display.write_state(link, ("Reference", False))
        path = document.save_document(doc)
        self.close_files()
        entry = read_map(split.convert(path, self.dest))[path.name]
        self.assertEqual(len(entry["parts"]), 1)
        root = document.validate(document.open_document(self.dest / entry["primary"]))
        self.assertTrue(root.Group[0].LinkPlacement.isSame(pose, 1e-7))
        self.assertEqual(display.state(root.Group[0]), ("Reference", False))

    def test_old_single_definition_upgrades_only_in_the_copy(self):
        pin = self.part("Pin", split=False)
        doc = pin.Document
        root = document.validate(doc)
        root.PlusSchema = 1
        root.removeProperty("Imports")
        root.removeProperty("ImportIdentities")
        path = document.save_document(doc)
        self.close_files()
        original = digest(path)
        entry = read_map(split.convert(path, self.dest))[path.name]
        self.assertEqual(entry["schema"], 1)
        self.assertEqual(document.validate(document.open_document(self.dest / entry["primary"])).PlusSchema, 11)
        self.assertEqual(digest(path), original)

    def test_local_quantity_links_rebind_only_inside_the_new_owner(self):
        from freecad_plus import quantity_links, variables
        part = self.part("Pin", split=False)
        doc = part.Document
        draft = variables.Draft(doc, part)
        row = draft.add("Width", "4 mm")
        draft.apply()
        feature = part.newObject("Part::Feature", "VariableConsumer")
        feature.addProperty("App::PropertyLength", "Length")
        quantity_links.apply(feature, {"@reference:Length": json.dumps(variables.ref(row, doc))})
        path = document.save_document(doc)
        self.close_files()
        entry = read_map(split.convert(path, self.dest))[path.name]
        copy = document.open_document(self.dest / entry["primary"])
        bindings = json.loads(copy.VariableConsumer.QuantityReferenceBindings)
        self.assertEqual(next(iter(bindings.values()))["reference"]["document"], str(copy.Uid))
        setattr(copy.getObject(row["object"]), row["property"], 9)
        copy.recompute()
        self.assertAlmostEqual(copy.VariableConsumer.Length.Value, 9)
