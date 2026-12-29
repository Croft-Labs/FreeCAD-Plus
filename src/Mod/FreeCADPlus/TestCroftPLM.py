# SPDX-License-Identifier: LGPL-2.1-or-later
"""Run with stock Python. All catalogs, vaults and working copies are disposable."""
from dataclasses import replace
from pathlib import Path
import json
import sqlite3
import tempfile
import unittest
from uuid import uuid4

from croft_plm import Catalog, Placement, Snapshot, digest, label, restore_database


def uid():
    return str(uuid4())


class TestCroftPLM(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.db = self.root / "Local" / "catalog.sqlite"
        self.vault = self.root / "Drive" / "Croft PLM"
        self.service = Catalog(self.db, self.vault)
        self.addCleanup(self.service.close)

    def part(self, number="PIN-01", name="Pin", content=b"original"):
        path = self.root / (number + ".cadprt")
        path.write_bytes(content)
        return Snapshot(uid(), str(uuid4().int), number, name, uid(), path, digest(path), None)

    def edit(self, snap, content):
        snap.path.write_bytes(content)
        head = self.service.head(snap.part_id)
        return replace(snap, sha256=digest(snap.path), expected_head=head["id"])

    def save(self, snap):
        return self.service.check_in([snap])[snap.part_id]

    def release(self, draft, day="2026-01-01"):
        return self.service.release([draft], on=day)[draft]

    def assembly(self):
        pin = self.part()
        host = self.part("Wing", "Wing", b"host")
        links = tuple(Placement(uid(), "../Library/PIN-01.cadprt", pin.part_id) for _ in range(2))
        return replace(host, placements=links), pin

    def test_recent_files_follow_current_revision_and_sort_by_edit(self):
        from croft_plm.workspace import Workspace
        from freecad_plus.plm_catalog import recent_files

        from unittest.mock import patch

        catalog = self.service
        snap = self.part()
        # Catalog writes can share one Windows clock tick. Give each change
        # a distinct edit time so both order assertions test the intended dates.
        with patch("croft_plm.engine._now", side_effect=[
                f"2026-12-{day:02d}T12:00:00+00:00" for day in range(1, 5)]):
            original = self.save(snap)
            release = self.release(original)
            other = self.save(self.part("OTHER", "Other"))
            tip = self.save(self.edit(snap, b"new edit"))
        workspace = Workspace(catalog)
        opened = [other, original, release]
        self.assertEqual([row["id"] for row in recent_files(workspace, opened)], [tip, other])
        catalog.abandon(tip)
        self.assertEqual([row["id"] for row in recent_files(workspace, opened)], [other, release])

    def test_collection_edit_dates_support_legacy_folders_and_no_ops(self):
        from unittest.mock import patch
        from freecad_plus.plm_catalog import Collections

        collections = Collections(self.service)
        revision = self.save(self.part())
        with collections.workspace.write():
            collections.setup()
            collections.db.execute("INSERT INTO plus_collection VALUES ('legacy','Legacy','legacy',NULL)")
        self.assertIsNone(collections.folders()["legacy"]["edited_at"])
        first = "2026-12-20T11:00:00+00:00"
        second = "2026-12-21T11:00:00+00:00"
        with patch("freecad_plus.plm_catalog._now", return_value=first):
            child = collections.create("Child", "legacy")
        self.assertEqual(collections.folders()["legacy"]["edited_at"], first)
        self.assertEqual(collections.folders()[child]["edited_at"], first)
        with patch("freecad_plus.plm_catalog._now", return_value=second):
            collections.add(child, revision)
        with patch("freecad_plus.plm_catalog._now", return_value="2026-12-22T11:00:00+00:00"):
            collections.add(child, revision)
        self.assertEqual(collections.folders()[child]["edited_at"], second)

    def test_existing_project_follows_parts_without_rewriting_history(self):
        from croft_plm.workspace import Workspace
        from freecad_plus.plm_catalog import ProjectWorkspace

        parent, leaf = self.assembly()
        catalog = self.service
        original = catalog.check_in([parent, leaf])
        old, child = original[parent.part_id], original[leaf.part_id]
        legacy = Workspace(catalog)
        pid = legacy.pin("Carrier", old)
        workspace = ProjectWorkspace(catalog)
        project, = workspace.projects()
        self.assertEqual(project["root_part_id"], parent.part_id)
        updated = self.save(self.edit(leaf, b"new child"))
        links = tuple(replace(p, revision_id=child) for p in parent.placements)
        parent = replace(parent, placements=links, number="Wing-2")
        for content in (b"second", b"third"):
            current = self.save(self.edit(parent, content))
            project, = workspace.projects()
            self.assertEqual((project["id"], project["root_id"]), (pid, current))
            self.assertEqual(workspace.current_component(leaf.part_id)["id"], updated)
            self.assertEqual(workspace.latest_structure(current)[current]["children"], {updated: 2})
            self.assertEqual(catalog.bom(current), {child: 2})
        self.assertEqual(legacy.projects()[0]["root_id"], old)
        self.assertEqual(project["seq"], legacy.projects()[0]["seq"])
        workspace.pin("Carrier", current, project, archived=True)
        newer = self.save(self.edit(parent, b"fourth"))
        archived, = workspace.projects()
        self.assertEqual(archived["root_id"], current)
        self.assertEqual(workspace.structure(current)[current]["children"], {child: 2})
        workspace.pin("Carrier", current, archived)
        self.assertEqual(workspace.projects()[0]["root_id"], newer)

    def test_latest_project_rebuilds_nested_occurrences_bom_and_native_paths(self):
        from freecad_plus.plm_catalog import ProjectWorkspace
        from freecad_plus.procurement import project_bom

        wing, pin = self.assembly()
        plane = self.part("Plane", "Plane", b"root")
        pair = tuple(Placement(uid(), "Airframe/Wing.cadprt", wing.part_id) for _ in range(2))
        plane = replace(plane, placements=pair)
        catalog = self.service
        first = catalog.check_in([plane, wing, pin])
        root, old_wing, old_pin = (first[s.part_id] for s in (plane, wing, pin))
        workspace = ProjectWorkspace(catalog)
        self.assertFalse(workspace.configuration(root).changed)
        latest_pin = self.save(replace(self.edit(pin, b"new pin"), number="RENAMED"))
        before = workspace.configuration(root)
        self.assertEqual(before.changed_owners, {root, old_wing})
        self.assertEqual(project_bom(before, root, {})[latest_pin], (4, {old_wing: 4}))
        link = replace(wing.placements[0], revision_id=old_pin)
        latest_wing = self.save(replace(self.edit(wing, b"new wing"), placements=(link,)))
        config = workspace.configuration(root)
        self.assertTrue(config.changed)
        self.assertEqual(config.placements(latest_wing), {link.placement_id: (link.locator, latest_pin)})
        self.assertEqual(project_bom(config, root, {}), {
            latest_wing: (2, {root: 2}), latest_pin: (2, {latest_wing: 2})})
        self.assertEqual(config.paths, {"Plane.cadprt": root, "Airframe/Wing.cadprt": latest_wing,
                                        "Library/PIN-01.cadprt": latest_pin})
        local = config.checkout(root, self.root / "latest")
        self.assertEqual((local.parent / "Airframe/Wing.cadprt").read_bytes(), b"new wing")
        self.assertEqual((local.parent / "Library/PIN-01.cadprt").read_bytes(), b"new pin")
        self.assertEqual(catalog.bom(root, recursive=True), {old_wing: 2, old_pin: 4})
        self.assertEqual(before.placements(root), catalog.placements(root))

    def test_latest_rejects_circular_replacements_without_losing_saved_layout(self):
        from freecad_plus.plm_catalog import ProjectWorkspace

        a, b = self.part("A"), self.part("B")
        first_a, first_b = self.save(a), self.save(b)
        root = self.save(replace(self.edit(a, b"assembly A"), placements=(
            Placement(uid(), "B.cadprt", b.part_id, first_b),)))
        self.save(replace(self.edit(b, b"assembly B"), placements=(
            Placement(uid(), "A.cadprt", a.part_id, first_a),)))
        with self.assertRaisesRegex(ValueError, "Circular"):
            ProjectWorkspace(self.service).configuration(root)
        self.assertEqual(self.service.bom(root), {first_b: 1})

    def test_latest_rejects_conflicting_native_paths_across_assemblies(self):
        from freecad_plus.plm_catalog import ProjectWorkspace

        plane, wing = self.part("Plane"), self.part("Wing")
        first, second = self.part("A"), self.part("B")
        plane = replace(plane, placements=(Placement(uid(), "Wing.cadprt", wing.part_id),
                                           Placement(uid(), "Shared.cadprt", first.part_id)))
        saved = self.service.check_in([plane, wing, first])
        revision = self.save(second)
        self.save(replace(self.edit(wing, b"new"), placements=(
            Placement(uid(), "Shared.cadprt", second.part_id, revision),)))
        root = saved[plane.part_id]
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            ProjectWorkspace(self.service).configuration(root)
        self.assertTrue(self.service.checkout(root, self.root / "saved").is_file())

    def test_project_falls_back_to_release_after_abandonment(self):
        from freecad_plus.plm_catalog import ProjectWorkspace

        parent, leaf = self.assembly()
        catalog = self.service
        first = catalog.check_in([parent, leaf])
        workspace = ProjectWorkspace(catalog)
        workspace.pin("Carrier", first[parent.part_id])
        released = catalog.release(list(first.values()), on="2026-01-01")
        root = released[first[parent.part_id]]
        child = released[first[leaf.part_id]]
        self.assertEqual(workspace.projects()[0]["root_id"], root)
        links = tuple(replace(p, revision_id=child) for p in parent.placements)
        draft = self.save(replace(self.edit(parent, b"draft"), placements=links))
        self.assertEqual(workspace.projects()[0]["root_id"], draft)
        catalog.abandon(draft)
        self.assertEqual(workspace.projects()[0]["root_id"], root)
        self.assertEqual(catalog.bom(root), {child: 2})
        edited = self.save(self.edit(leaf, b"follow-up"))
        self.assertEqual(workspace.latest_structure(root)[root]["children"], {edited: 2})
        catalog.abandon(edited)
        self.assertFalse(workspace.configuration(root).changed)

    def test_project_serial_ranges_keep_exact_released_configuration(self):
        from croft_plm.workspace import Workspace
        from freecad_plus.plm_catalog import SerialEffectivity

        parent, leaf = self.assembly()
        catalog = self.service
        first = catalog.check_in([parent, leaf])
        released = catalog.release(list(first.values()), on="2026-01-01")
        old, left = released[first[parent.part_id]], released[first[leaf.part_id]]
        right = self.release(self.save(self.edit(leaf, b"second leaf")), "2026-02-01")
        change = self.edit(parent, b"second assembly")
        links = tuple(replace(item, revision_id=right) for item in parent.placements)
        extra = replace(links[0], placement_id=uid())
        new = self.release(self.save(replace(change, placements=(*links, extra))), "2026-02-02")
        workspace = Workspace(catalog)
        project_id = workspace.pin("Carrier", old)
        project, = workspace.projects()
        ranges = SerialEffectivity(catalog)
        entries = [("Prototype", "001", "009", old), ("Production", "010", "", new)]
        ranges.save(project, [], entries)
        saved = [(1, 9, "Prototype", old), (10, None, "Production", new)]
        self.assertEqual(SerialEffectivity(catalog).ranges(project_id), saved)
        self.assertEqual(catalog.bom(old), {left: 2})
        self.assertEqual(catalog.bom(new), {right: 3})
        self.assertEqual(set(ranges.revisions(old)), {old, new})
        with self.assertRaisesRegex(ValueError, "overlap"):
            ranges.save(project, saved, [*entries, ("Overlap", "009", "012", new)])
        with self.assertRaisesRegex(ValueError, "another window"):
            ranges.save(project, [], entries)
        with self.assertRaisesRegex(ValueError, "released revision"):
            ranges.save(project, saved, [("Unrelated", "001", "", left)])
        self.assertEqual(ranges.ranges(project_id), saved)

    def test_parallel_child_folders_keep_both_locators_for_one_pinned_leaf(self):
        c = self.service
        pin = self.part()
        banks = [replace(self.part(number, number), placements=(
            Placement(uid(), "seed/PIN-01.cadprt", pin.part_id),)) for number in ("Long", "Short")]
        parent = replace(self.part("Shield", "Shield"), placements=tuple(
            Placement(uid(), f"{bank.number}/{bank.path.name}", bank.part_id) for bank in banks))
        keys = c.check_in([parent, *banks, pin])
        released = c.release(list(keys.values()), on="2026-01-01")
        top = released[keys[parent.part_id]]
        self.assertEqual(c.bom(top, recursive=True)[released[keys[pin.part_id]]], 2)
        restored = c.checkout(top, self.root / "restored")
        for bank in banks:
            self.assertEqual(digest(restored.parent / bank.number / "seed/PIN-01.cadprt"), pin.sha256)
        # A different pin revision at the second locator would be ambiguous.
        newer = self.save(self.edit(pin, b"revised"))
        bank = self.edit(banks[1], b"changed bank")
        second = self.save(replace(bank, placements=(
            replace(bank.placements[0], revision_id=newer),)))
        updated = self.edit(parent, b"updated shield")
        with self.assertRaisesRegex(ValueError, "Ambiguous FreeCAD filename"):
            self.save(replace(updated, placements=(
                replace(parent.placements[0], revision_id=released[keys[banks[0].part_id]]),
                replace(parent.placements[1], revision_id=second))))
        self.assertEqual(c.head(parent.part_id)["id"], top)

    def downgrade(self, version):
        self.service.close()
        with sqlite3.connect(self.db) as db:
            from croft_plm import schema
            for table in ('export_result','output_export','plate_output','slice_failure','slice_run',
                          'plate_instance','plate_volume','plate_setup','plate_source'):
                db.execute('DROP TABLE ' + table)
            db.executescript("DROP TRIGGER workspace_revision; DROP TRIGGER workspace_file; "
                             "DROP TABLE print_record; DROP TABLE project_link; DROP TABLE project_state; "
                             "DROP TABLE workspace_item; DROP TABLE managed_file;")
            previous_view = "CREATE VIEW history AS" + schema.SCHEMA.split("CREATE VIEW history AS")[1].split(";")[0]
            if version < 4:
                db.executescript("DROP VIEW history; DROP TABLE earlier_end; " + previous_view + ";")
            if version < 3:
                db.executescript("DROP VIEW active_checkout; DROP TABLE checkout_end; "
                                 "DROP TABLE checkout; DROP TABLE change_detail;")
            if version == 1:
                db.executescript("DROP TABLE project_part; DROP TABLE project;")
            db.execute(f"PRAGMA user_version={version}")
        db.close()

    def test_upgrade_v2_numbered_changes(self):
        c = self.service
        a = self.part()
        first = c.check_in([a], note="Historical note", project="Wing")[a.part_id]
        self.downgrade(2)
        with Catalog(self.db, self.vault) as current:
            self.assertEqual(current.changes()[0]["number"], "CS-000001")
            self.assertEqual(current.changes()[0]["note"], "Historical note")
            self.assertEqual(current.projects(), {"Wing": {a.part_id}})
            current.release([first])
            self.assertEqual(current.changes()[-1]["number"], "CS-000002")
            self.assertFalse(current.checkouts())
            current.verify()

    def test_checkout_persists_and_rejects_wrong_owner_file_or_token(self):
        c = self.service
        a = self.part()
        rid = self.save(a)
        token = c.begin_work([(a.path, rid, rid)])
        snap = replace(a, expected_head=rid, based_on=rid)
        with Catalog(self.db, self.vault) as other:
            self.assertEqual(other.checkouts()[a.part_id]["id"], token[a.part_id])
            self.assertEqual(other.begin_work([(a.path, rid, rid)]), token)
            with self.assertRaisesRegex(ValueError, "already checked out"):
                other.begin_work([(self.root / "other.cadprt", rid, rid)])
            with self.assertRaises(ValueError):
                other.check_in([snap])
            with self.assertRaises(ValueError):
                other.check_in([replace(snap, path=self.root / "other.cadprt")], checkouts=token)
            with self.assertRaises(ValueError):
                other.release([rid])
            with self.assertRaises(ValueError):
                other.abandon(rid)
            with self.assertRaises(ValueError):
                other.end_work([token[a.part_id], uid()])
            self.assertIn(a.part_id, c.checkouts())
            other.end_work(token.values())
        self.assertFalse(c.checkouts())
        self.assertEqual(c.status(rid), "in_work")
        self.assertEqual(len(c.changes()), 1)
        with self.assertRaises(ValueError):
            c.check_in([snap], checkouts=token)
        with self.assertRaises(sqlite3.IntegrityError):
            c._db.execute("DELETE FROM checkout_end")
        c.abandon(rid)
        with self.assertRaises(ValueError):
            c.begin_work([(a.path, rid, rid)])

    def test_checkout_group_rollback_and_selective_check_in(self):
        c = self.service
        a, b = self.part("A"), self.part("B")
        ids = c.check_in([a, b])
        aa, bb = ids[a.part_id], ids[b.part_id]
        tokens = c.begin_work([(a.path, aa, aa), (b.path, bb, bb)])
        sa = replace(a, expected_head=aa, based_on=aa)
        sb = replace(b, expected_head=bb, based_on=bb)
        with self.assertRaises(ValueError):
            c.check_in([sa, replace(sb, number="A")], checkouts=tokens)
        self.assertEqual(set(c.checkouts()), set(ids))
        self.assertEqual(len(c.history(a.part_id)), 1)
        result = c.check_in([sa], title="Fit", reason="Hole clearance",
                            checkouts={a.part_id: tokens[a.part_id]})
        self.assertEqual(set(c.checkouts()), {b.part_id})
        event = c.changes()[-1]
        self.assertEqual((event["title"], event["reason"]), ("Fit", "Hole clearance"))
        self.assertEqual(event["number"], "CS-000002")
        self.assertEqual(c.change_number(c.revision(result[a.part_id])["change_id"]), event["number"])
        self.assertEqual(c._db.execute("SELECT change_id FROM checkout_end").fetchone()[0], event["id"])
        c.verify()

    def test_upgrade_preserves_history_and_pre_upgrade_backup(self):
        c = self.service
        part = self.part()
        original = self.save(part)
        self.downgrade(1)
        before = set((self.vault / "backups").glob("*.sqlite"))
        with Catalog(self.db, self.vault) as upgraded:
            self.assertEqual(upgraded.head(part.part_id)["id"], original)
            self.assertEqual(upgraded.projects(), {})
            snapshot, = set((self.vault / "backups").glob("*.sqlite")) - before
            db = sqlite3.connect(snapshot)
            try:
                self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 1)
                self.assertEqual(db.execute("SELECT id FROM revision").fetchone()[0], original)
            finally:
                db.close()
            upgraded.verify()

    def test_project_membership_reuse_and_effectivity(self):
        c = self.service
        pin = self.part()
        first = c.check_in([pin], project="Wing")[pin.part_id]
        saved = replace(pin, expected_head=first)
        self.assertEqual(c.check_in([saved], project="wing")[pin.part_id], first)
        c.check_in([saved], project="Hardware")
        self.assertEqual(c.projects(), {"Wing": {pin.part_id}, "Hardware": {pin.part_id}})
        self.assertEqual(len(c.history(pin.part_id)), 1)
        with self.assertRaises(ValueError):
            c.release([first], on="2026-06-05", until="2026-06-05")
        rid = c.release([first], on="2026-06-05", until="2026-06-10")[first]
        self.assertEqual(c.status(rid, "2026-06-09"), "released")
        self.assertEqual(c.status(rid, "2026-06-10"), "obsolete")
        draft = self.save(self.edit(pin, b"new"))
        c.abandon(draft)
        self.assertEqual([r["id"] for r in c.components()], [rid])
        with self.assertRaises(sqlite3.IntegrityError):
            c._db.execute("DELETE FROM project_part")
        c.verify()

    def test_draft_abandon_release_and_old_revision_rework(self):
        c = self.service
        part = self.part()
        initial = self.save(part)
        first = self.release(initial)
        a = self.save(self.edit(part, b"narrow"))
        c.abandon(a, note="Wrong part")
        self.assertEqual(c.status(a), "abandoned")
        with self.assertRaises(ValueError):
            self.release(a)
        b = self.save(self.edit(part, b"corrected"))
        self.assertEqual(c.revision(b)["base_id"], first)
        second = self.release(b, "2026-01-12")
        self.assertEqual(c.effective(part.part_id, "2026-01-11")["id"], first)
        self.assertEqual(c.effective(part.part_id, "2026-01-12")["id"], second)
        self.assertEqual(c.status(first, "2026-01-12"), "obsolete")
        self.assertEqual(c.status(second, "2026-01-11"), "scheduled")
        c.obsolete(second, on="2026-02-01", note="No longer used")
        self.assertIsNone(c.effective(part.part_id, "2026-02-01"))
        rework = self.save(replace(self.edit(part, b"rework"), based_on=first))
        self.assertEqual(c.revision(rework)["base_id"], first)
        self.assertEqual(c.status(rework), "in_work")
        self.assertEqual([r["label"] for r in c.history(part.part_id)],
                         ["V00-A", "V01", "V01-A", "V01-B", "V02", "V02-A"])
        self.assertEqual(c.checkout(first, self.root / "old").read_bytes(), b"original")
        self.assertEqual(c.checkout(second, self.root / "new").read_bytes(), b"corrected")
        self.assertEqual(label(3, 27), "V03-AA")
        self.assertEqual(label(100), "V100")

    def test_multiple_same_day_releases_keep_exact_content(self):
        c = self.service
        part = self.part()
        old = self.release(self.save(part))
        new = self.release(self.save(self.edit(part, b"version two")))
        self.assertEqual(c.effective(part.part_id, "2026-01-01")["id"], new)
        self.assertEqual(c.status(old), "obsolete")
        self.assertEqual(c.checkout(old, self.root / "earlier").read_bytes(), b"original")

    def test_notes_and_renumbering_keep_all_prior_reservations(self):
        c = self.service
        a, b = self.part(), self.part("PIN-02")
        ids = c.check_in([replace(a, note="Bolt hole"), b], note="Hardware")
        events = c.changes()
        self.assertEqual(len({e["id"] for e in events}), 1)
        self.assertEqual(c.changes(a.part_id)[0]["part_note"], "Bolt hole")
        self.assertEqual(c.changes(a.part_id)[0]["note"], "Hardware")
        new = self.save(replace(self.edit(a, b"renumbered"), number="P-03"))
        self.assertEqual(c.revision(ids[a.part_id])["part_number"], a.number)
        self.assertEqual(c.by_number("pin-01")["id"], new)
        self.assertEqual(c.by_number(" P-03 ")["id"], new)
        with self.assertRaisesRegex(ValueError, "already belongs"):
            self.save(replace(self.edit(b, b"collision"), number="pin-01"))
        with self.assertRaises(ValueError):
            self.save(replace(self.edit(a, b"wrong"), auto_number="12"))
        with self.assertRaises(sqlite3.IntegrityError):
            self.save(replace(self.part("P-04"), auto_number=a.auto_number))

    def test_repeated_save_is_a_noop_and_stale_writer_is_rejected(self):
        c = self.service
        part = self.part()
        draft = self.save(part)
        self.assertEqual(self.save(replace(part, expected_head=draft)), draft)
        self.assertEqual(len(c.changes()), 1)
        with Catalog(self.db, self.vault) as other:
            next_draft = self.edit(part, b"updated")
            other.check_in([next_draft])
            with self.assertRaisesRegex(ValueError, "Stale"):
                self.save(next_draft)
            with self.assertRaises(ValueError):
                self.release(draft)
        self.assertEqual(len(c.history(part.part_id)), 2)

    def test_parent_release_requires_exact_child_and_stays_pinned(self):
        c = self.service
        host, pin = self.assembly()
        drafts = c.check_in([host, pin])
        top, child = drafts[host.part_id], drafts[pin.part_id]
        with self.assertRaisesRegex(ValueError, "pinned child"):
            self.release(top)
        approved = c.release([top, child], on="2026-01-01", notes={pin.part_id: "Fits"})
        parent, pin1 = approved[top], approved[child]
        self.assertEqual(c.revision(pin1)["note"], "Fits")
        self.assertEqual(c.bom(parent), {pin1: 2})
        self.assertEqual(c.where_used(pin1), {parent: 2})
        self.assertEqual(c.bom(top), {child: 2})
        pin2 = self.release(self.save(self.edit(pin, b"changed")), "2026-02-01")
        self.assertEqual(c.bom(parent), {pin1: 2})
        self.assertEqual(c.where_used(pin2), {})
        upgrade = replace(host, expected_head=parent, placements=tuple(
            replace(p, revision_id=pin2) for p in host.placements))
        revised = self.save(upgrade)
        self.assertEqual(c.compare(parent, revised)["fields"], {})
        self.assertEqual(len(c.compare(parent, revised)["placements"]), 2)
        pin.path.unlink()
        host.path.unlink()
        original = c.checkout(parent, self.root / "restored")
        self.assertEqual((original.parent / host.placements[0].locator).read_bytes(), b"original")
        self.assertEqual(original.read_bytes(), b"host")

    def test_child_promotion_then_parent_never_substitutes_latest(self):
        c = self.service
        host, pin = self.assembly()
        drafts = c.check_in([host, pin])
        old = self.release(drafts[pin.part_id])
        self.release(self.save(self.edit(pin, b"new")))
        top = self.release(drafts[host.part_id])
        self.assertEqual(c.bom(top), {old: 2})

    def test_recursive_quantities_and_placement_identity(self):
        host, pin = self.assembly()
        parent = self.part("Top")
        parent = replace(parent, placements=tuple(
            Placement(uid(), "Assembly/Wing.cadprt", host.part_id) for _ in range(3)))
        ids = self.service.check_in([pin, parent, host])
        self.assertEqual(self.service.bom(ids[parent.part_id], recursive=True),
                         {ids[host.part_id]: 3, ids[pin.part_id]: 6})

    def test_failed_change_set_rolls_back_all_parts_and_numbers(self):
        a, b = self.part(), self.part("P2")
        b.path.write_bytes(b"changed during review")
        with self.assertRaises(ValueError):
            self.service.check_in([a, b])
        self.assertIsNone(self.service.head(a.part_id))
        self.assertFalse(self.service.changes())
        self.save(replace(a, part_id=uid(), auto_number="15"))

    def test_immutable_rows_closed_placements_foreign_keys_and_integrity(self):
        host, pin = self.assembly()
        c = self.service
        drafts = c.check_in([host, pin])
        child = drafts[pin.part_id]
        top = drafts[host.part_id]
        c.release([child, top])
        self.assertEqual(c._db.execute("PRAGMA foreign_keys").fetchone()[0], 1)
        for table in ("revision", "occurrence", "change_set", "part", "number_reservation", "publication"):
            with self.assertRaisesRegex(sqlite3.IntegrityError, "Immutable"):
                c._db.execute(f"DELETE FROM {table}")
        with self.assertRaises(sqlite3.IntegrityError):
            c._db.execute("UPDATE revision SET part_number='rewrite'")
        with self.assertRaises(sqlite3.IntegrityError):
            c._db.execute("INSERT INTO occurrence VALUES (?,?,?,?)", (top, uid(), child, "extra.cadprt"))
        with self.assertRaises(sqlite3.IntegrityError):
            c._db.execute("INSERT INTO number_reservation VALUES (?,?,?)", ("ghost", uid(), uid()))
        c.verify()

    def test_invalid_graph_never_commits(self):
        host, pin = self.assembly()
        with self.assertRaises(ValueError):
            self.save(host)
        with self.assertRaisesRegex(ValueError, "Circular"):
            self.service.check_in([host, replace(pin, placements=(Placement(uid(), "host.cadprt", host.part_id),))])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.service.check_in([pin, replace(host, placements=(host.placements[0],) * 2)])
        for path in ("/bad.cadprt", "D:/bad.cadprt", "x/../../bad.cadprt", "a\\b.cadprt", "CON.cadprt"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.service.check_in([pin, replace(host, placements=(replace(host.placements[0], locator=path),))])
        self.assertFalse(self.service.changes())

    def test_backup_restore_integrity_and_wrong_vault(self):
        c = self.service
        draft = self.save(self.part())
        backup = c.backup()
        destination = self.root / "restored.sqlite"
        restore_database(backup, destination, self.vault)
        with Catalog(destination, self.vault) as restored:
            self.assertEqual(restored.revision(draft), c.revision(draft))
            restored.verify()
        with self.assertRaises(FileExistsError):
            restore_database(backup, destination, self.vault)
        with self.assertRaises(ValueError):
            Catalog(self.db, self.root / "Wrong vault")
        with self.assertRaises(ValueError):
            Catalog(self.vault / "live.sqlite", self.vault)
        c.close()
        self.assertTrue(backup.is_file())

    def test_damaged_content_blocks_release_checkout_and_restore(self):
        c = self.service
        part = self.part()
        draft = self.save(part)
        backup = c.backup()
        c.vault.blob(part.sha256).write_bytes(b"damage")
        with self.assertRaises(ValueError):
            self.release(draft)
        with self.assertRaises(ValueError):
            c.checkout(draft, self.root / "bad")
        with self.assertRaises(ValueError):
            restore_database(backup, self.root / "failed.sqlite", self.vault)
        self.assertFalse((self.root / "failed.sqlite").exists())
        self.assertFalse((self.root / "bad").exists())
        self.assertEqual(c.head(part.part_id)["id"], draft)

    def test_other_databases_and_newer_schemas_are_rejected(self):
        path = self.root / "other.sqlite"
        db = sqlite3.connect(path)
        db.execute("CREATE TABLE untouched (id INTEGER)")
        db.close()
        before = digest(path)
        with self.assertRaises(ValueError):
            Catalog(path, self.root / "other")
        self.assertEqual(digest(path), before)
        self.service._db.execute("PRAGMA user_version=999")
        with self.assertRaises(ValueError):
            Catalog(self.db, self.vault)
        from croft_plm import schema
        self.service._db.execute(f"PRAGMA user_version={schema.VERSION}")

    def test_interrupted_release_cannot_leave_half_promoted_children(self):
        c = self.service
        host, pin = self.assembly()
        items = c.check_in([host, pin])
        c.vault.blob(host.sha256).write_bytes(b"lost")
        with self.assertRaises(ValueError):
            c.release(items.values())
        self.assertEqual(c.head(pin.part_id)["id"], items[pin.part_id])
        self.assertIsNone(c.effective(pin.part_id))
        self.assertEqual(c.status(items[host.part_id]), "in_work")
        self.assertEqual(len(c.changes()), 2)

    def test_close_writes_consistent_backup_and_schema_reopens(self):
        c = self.service
        part = self.part()
        self.save(part)
        c.close()
        backup, = (self.vault / "backups").glob("*.sqlite")
        path = restore_database(backup, self.root / "recovered.sqlite", self.vault)
        with Catalog(path, self.vault) as copy:
            self.assertEqual(copy.head(part.part_id)["label"], "V00-A")
        with Catalog(self.db, self.vault) as reopened:
            self.assertEqual(reopened.actor, c.actor)
        self.assertEqual(list((self.vault / "backups").glob("*.sqlite")), [backup])

    def test_upgrade_v3_keeps_checkout_numbers_and_planned_expiry(self):
        c = self.service
        p = self.part()
        d = self.save(p)
        r = c.release([d], on="2026-01-01", until="2026-12-31")[d]
        token = c.begin_work([(p.path, r, r)])[p.part_id]
        events = c.changes()
        self.downgrade(3)
        before = set((self.vault / "backups").glob("*.sqlite"))
        with Catalog(self.db, self.vault) as upgraded:
            backup, = set((self.vault / "backups").glob("*.sqlite")) - before
            prior = sqlite3.connect(backup)
            try:
                self.assertEqual(prior.execute("PRAGMA user_version").fetchone()[0], 3)
                self.assertEqual(prior.execute("SELECT id FROM active_checkout").fetchone()[0], token)
            finally:
                prior.close()
            self.assertEqual(upgraded.changes(), events)
            self.assertEqual(upgraded.checkouts()[p.part_id]["id"], token)
            upgraded.end_work([token])
            upgraded.obsolete(r, on="2026-06-01")
            self.assertEqual(upgraded.revision(r)["original_end"], "2026-12-31")
            upgraded.verify()

    def test_earlier_ends_preserve_history_and_never_extend(self):
        c = self.service
        p = self.part()
        d = self.save(p)
        r = c.release([d], on="2026-01-01", until="2026-12-31")[d]
        self.assertEqual(len(c.changes()), 2)
        c.obsolete(r, on="2026-08-01", note="New schedule")
        c.obsolete(r, on="2026-05-01", note="Early retirement")
        for invalid in ("2025-12-31", "2026-05-01", "2026-05-02"):
            with self.assertRaises(ValueError):
                c.obsolete(r, on=invalid)
        self.assertEqual(c.revision(r)["original_end"], "2026-12-31")
        self.assertEqual(c.revision(r)["ended_on"], "2026-05-01")
        self.assertEqual(c.effective(p.part_id, "2026-04-30")["id"], r)
        self.assertIsNone(c.effective(p.part_id, "2026-05-01"))
        self.assertEqual([e["part_note"] for e in c.changes()[2:]], ["New schedule", "Early retirement"])
        for sql in ("DELETE FROM earlier_end", "UPDATE earlier_end SET note='lost'"):
            with self.assertRaises(sqlite3.IntegrityError):
                c._db.execute(sql)
        c.verify()

    def test_scheduled_replacement_and_failed_release_are_atomic(self):
        c = self.service
        p = self.part()
        d = self.save(p)
        first = c.release([d], on="2026-01-01", until="2026-12-31")[d]
        edited = self.edit(p, b"replacement")
        draft = self.save(edited)
        before = c.changes()
        plan = c.release_plan([draft], on="2026-03-01")
        self.assertEqual(plan[draft]["previous"]["id"], first)
        blob = c.vault.blob(edited.sha256)
        blob.write_bytes(b"damage")
        with self.assertRaises(ValueError):
            self.release(draft, "2026-03-01")
        self.assertEqual(c.changes(), before)
        self.assertEqual(c.revision(first)["ended_on"], "2026-12-31")
        blob.write_bytes(edited.path.read_bytes())
        second = self.release(draft, "2026-03-01")
        self.assertEqual(c.effective(p.part_id, "2026-02-28")["id"], first)
        self.assertEqual(c.effective(p.part_id, "2026-03-01")["id"], second)
        self.assertEqual(c.revision(first)["ended_on"], "2026-03-01")
        self.assertEqual(c.revision(first)["original_end"], "2026-12-31")
        c.verify()

    def test_release_rechecks_checkout_and_scheduled_child(self):
        c = self.service
        host, pin = self.assembly()
        batch = c.check_in([host, pin])
        parent, child = batch[host.part_id], batch[pin.part_id]
        self.assertEqual(list(c.release_plan([parent, child])), [child, parent])
        tokens = c.begin_work([(pin.path, child, child)])
        with self.assertRaisesRegex(ValueError, "checkout"):
            c.release([parent, child])
        c.end_work(tokens.values())
        exact = self.release(child, "2026-03-01")
        with self.assertRaisesRegex(ValueError, "pinned child"):
            self.release(parent, "2026-02-28")
        self.assertEqual(c.bom(self.release(parent, "2026-03-01")), {exact: 2})

    def test_v03_b_from_obsolete_snapshot_becomes_v04(self):
        c = self.service
        p = self.part()
        first = self.release(self.save(p))
        for content in (b"second", b"third"):
            self.release(self.save(self.edit(p, content)))
        a = self.save(replace(self.edit(p, b"trial"), based_on=first))
        b = self.save(self.edit(p, b"final"))
        self.assertEqual(c.revision(a)["base_id"], first)
        self.assertEqual(c.revision(b)["label"], "V03-B")
        latest = self.release(b)
        self.assertEqual(c.revision(latest)["label"], "V04")
        self.assertEqual(c.revision(latest)["base_id"], b)
        self.assertEqual(c.checkout(latest, self.root / "current").read_bytes(), b"final")
        self.assertEqual(c.checkout(first, self.root / "old").read_bytes(), b"original")

    def shared_configuration(self):
        c = self.service
        wing, pin = self.assembly()
        tail = replace(self.part("Tail"), placements=(replace(wing.placements[0], placement_id=uid()),))
        washer = self.part("Washer", content=b"thin")
        root = replace(self.part("Frame"), placements=(
            Placement(uid(), "Assembly/Wing.cadprt", wing.part_id),
            Placement(uid(), "Assembly/Wing.cadprt", wing.part_id),
            Placement(uid(), "Assembly/Tail.cadprt", tail.part_id),
            Placement(uid(), "Library/Washer.cadprt", washer.part_id)))
        parts = (root, wing, tail, pin, washer)
        drafts = c.check_in(parts)
        releases = c.release(drafts.values(), on="2026-01-01")
        heads = {p.part_id: releases[drafts[p.part_id]] for p in parts}
        self.owners = {p.part_id: heads[p.part_id] for p in (root, wing, tail)}
        self.originals = [heads[p.part_id] for p in parts]
        self.pin = pin
        self.pin2 = self.release(self.save(self.edit(pin, b"long")), "2026-01-02")
        self.washer2 = self.release(self.save(self.edit(washer, b"thick")), "2026-01-02")
        return self.originals

    def test_shared_dependency_replaced_once_along_each_route(self):
        root, wing, tail, pin, washer = self.shared_configuration()
        c = self.service
        updates = {pin: self.pin2, washer: self.washer2}
        self.assertEqual(c.bom(root, recursive=True)[pin], 5)
        self.assertEqual(c.replacement_options(root, on="2026-01-01"), {})
        self.assertEqual(c.replacement_options(root, on="2026-01-02"),
                         {pin: [self.pin2], washer: [self.washer2]})
        self.assertEqual(set(c.affected_assemblies(c.dependency_graph(root), updates)), {root, wing, tail})
        result = c.replace_dependencies(root, updates, self.owners, note="Matched set")
        self.assertEqual(len({c.revision(k)["change_id"] for k in result.values()}), 1)
        self.assertEqual(c.bom(result[root]), {result[wing]: 2, result[tail]: 1, self.washer2: 1})
        self.assertEqual(c.bom(result[root], recursive=True)[self.pin2], 5)
        self.assertEqual(c.bom(root, recursive=True)[pin], 5)
        for old, draft in result.items():
            self.assertEqual(c.revision(draft)["base_id"], old)
            self.assertEqual(c.revision(draft)["sha256"], c.revision(old)["sha256"])
            self.assertEqual({k: v[0] for k, v in c.placements(old).items()},
                             {k: v[0] for k, v in c.placements(draft).items()})
        published = c.release(result.values(), on="2026-02-01")
        current = published[result[root]]
        self.assertEqual(c.bom(current, recursive=True)[self.pin2], 5)
        self.assertEqual(c.bom(root, recursive=True)[pin], 5)
        self.assertEqual((c.checkout(root, self.root / "original").parent /
                          "Library/PIN-01.cadprt").read_bytes(), b"original")
        self.assertEqual((c.checkout(current, self.root / "revised").parent /
                          "Library/PIN-01.cadprt").read_bytes(), b"long")
        c.verify()

    def test_replacement_fails_atomically_on_lock_stale_head_or_invalid_graph(self):
        c = self.service
        root, wing, tail, pin, washer = self.shared_configuration()
        updates = {pin: self.pin2}
        before = c.changes()
        token = c.begin_work([(self.root / "Frame.cadprt", root, root)])
        with self.assertRaisesRegex(ValueError, "working copy"):
            c.replace_dependencies(root, updates, self.owners)
        c.end_work(token.values())
        stale = {**self.owners, c.revision(root)["part_id"]: uid()}
        with self.assertRaisesRegex(ValueError, "changed"):
            c.replace_dependencies(root, updates, stale)

        def reject(draft):
            self.assertEqual(c.bom(draft, recursive=True)[self.pin2], 5)
            raise ValueError("Invalid native link")

        with self.assertRaisesRegex(ValueError, "native link"):
            c.replace_dependencies(root, updates, self.owners, validate=reject)
        self.assertEqual(c.changes(), before)
        for part, expected in self.owners.items():
            self.assertEqual(c.head(part)["id"], expected)

    def test_incompatible_ambiguous_and_unrelated_replacements(self):
        c = self.service
        root, wing, tail, pin, washer = self.shared_configuration()
        wrong_doc = self.release(self.save(replace(self.edit(self.pin, b"other"), document_uid=uid())),
                                 "2026-01-03")
        self.assertNotIn(pin, c.replacement_options(root, on="2026-01-03"))
        self.assertEqual(c.replacement_options(root, current_only=False)[pin], [self.pin2])
        before = c.changes()
        for updates in ({}, {pin: pin}, {pin: washer}, {pin: wrong_doc}, {self.pin2: pin},
                        {pin: c.revision(self.pin2)["base_id"]}, {root: wing},
                        {wing: tail, pin: self.pin2}):
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                c.replace_dependencies(root, updates, self.owners)
        self.assertEqual(c.changes(), before)

    def test_exact_rollback_and_unaffected_branches(self):
        c = self.service
        root, wing, tail, pin, washer = self.shared_configuration()
        result = c.replace_dependencies(root, {washer: self.washer2}, self.owners)
        self.assertEqual(set(result), {root})
        updated = result[root]
        self.assertEqual(c.bom(updated), {wing: 2, tail: 1, self.washer2: 1})
        heads = {**self.owners, c.revision(root)["part_id"]: updated}
        with self.assertRaisesRegex(ValueError, "active draft"):
            c.replace_dependencies(root, {pin: self.pin2}, heads)
        with self.assertRaisesRegex(ValueError, "Available releases changed"):
            c.replace_dependencies(updated, {self.washer2: washer}, heads, current_only=True)
        reverted = c.replace_dependencies(updated, {self.washer2: washer}, heads)[updated]
        self.assertEqual(c.placements(reverted), c.placements(root))
        self.assertEqual(c.revision(reverted)["label"], "V01-B")
        self.assertEqual(c.bom(updated)[self.washer2], 1)

    def test_dependency_cycle_and_damaged_revision_preserve_entire_history(self):
        c = self.service
        root, wing, tail, pin, washer = self.shared_configuration()
        frame = c.revision(root)
        newer = replace(self.edit(self.pin, b"recursive"), placements=(
            Placement(uid(), "../Frame.cadprt", frame["part_id"], root),))
        # The pinned parent already contains this part, so the cycle is rejected at check-in.
        with self.assertRaisesRegex(ValueError, "Circular"):
            self.save(newer)
        before = c.changes()
        c.vault.blob(c.revision(self.pin2)["sha256"]).write_bytes(b"broken")
        with self.assertRaises(ValueError):
            c.replace_dependencies(root, {pin: self.pin2}, self.owners)
        self.assertEqual(c.changes(), before)

    def test_rollups_both_directions_across_shared_owners(self):
        c = self.service
        root, wing, tail, pin, washer = self.shared_configuration()
        self.assertEqual(c.where_used(pin), {wing: 2, tail: 1})
        self.assertEqual(c.where_used(pin, recursive=True), {wing: 2, tail: 1, root: 5})
        self.assertEqual(c.relationships(root)[pin]["via"], {wing: 4, tail: 1})
        uses = c.relationships(pin, reverse=True)
        self.assertEqual(uses[root]["quantity"], 5)
        self.assertEqual(uses[root]["direct"], 0)
        self.assertEqual(uses[root]["via"], {wing: 4, tail: 1})
        self.assertFalse(c.where_used(self.pin2, recursive=True))
        self.assertNotIn(washer, uses)
        self.assertFalse(c.relationships(pin))
        self.assertFalse(c.relationships(root, reverse=True))

    def test_component_comparison_preserves_exact_revision_and_duplicate_names(self):
        c = self.service
        root, wing, tail, pin, washer = self.shared_configuration()
        updated = c.replace_dependencies(root, {pin: self.pin2}, self.owners)[root]
        delta = c.compare(root, updated)
        self.assertEqual(delta["fields"], {})
        self.assertEqual(len(delta["placements"]), 3)
        by_old = {r["before"]["revision"]["id"]: r for r in delta["components"]}
        self.assertEqual(set(by_old), {wing, tail, pin, washer})
        self.assertEqual(by_old[pin]["changes"], ["revised"])
        self.assertEqual(by_old[pin]["after"]["quantity"], 5)
        self.assertEqual(by_old[pin]["after"]["revision"]["id"], self.pin2)
        self.assertFalse(by_old[washer]["changes"])
        self.assertFalse(any(r["changes"] for r in c.compare(root, root)["components"]))
        with self.assertRaisesRegex(ValueError, "same part"):
            c.compare(root, wing)

    def test_comparison_reports_quantity_added_removed_and_relinked(self):
        c = self.service
        host, pin = self.assembly()
        second = self.part("PIN-02")
        ids = c.check_in([host, pin, second])
        root = ids[host.part_id]
        first = replace(host.placements[0], revision_id=ids[pin.part_id])
        other = Placement(uid(), "PIN-02.cadprt", second.part_id, ids[second.part_id])
        next_root = self.save(replace(host, expected_head=root, placements=(first, other)))
        changes = {r["part_id"]: r["changes"] for r in c.compare(root, next_root)["components"]}
        self.assertEqual(changes, {pin.part_id: ["quantity"], second.part_id: ["added"]})
        reverse = {r["part_id"]: r for r in c.compare(next_root, root)["components"]}
        self.assertEqual(reverse[second.part_id]["changes"], ["removed"])
        self.assertEqual(reverse[pin.part_id]["after"]["quantity"], 2)
        moved = self.save(replace(host, expected_head=next_root, placements=(
            replace(first, locator="other/PIN-01.cadprt"), other)))
        rows = {r["part_id"]: r["changes"] for r in c.compare(next_root, moved)["components"]}
        self.assertEqual(rows, {pin.part_id: ["links"], second.part_id: []})

    def test_reconstruction_by_date_resolves_only_the_root(self):
        c = self.service
        root, wing, tail, pin, washer = self.shared_configuration()
        drafts = c.replace_dependencies(root, {pin: self.pin2}, self.owners)
        published = c.release(drafts.values(), on="2026-03-01")
        part = c.revision(root)["part_id"]
        self.assertEqual(c.effective(self.pin.part_id, "2026-02-01")["id"], self.pin2)
        before = c.changes()
        for day, key, data in (("2026-02-01", root, b"original"),
                               ("2026-03-01", published[drafts[root]], b"long")):
            folder = self.root / day
            filename = c.reconstruct_at(part, day, folder)
            manifest = json.loads((folder / "croft-plm.json").read_text("utf8"))
            self.assertEqual(c.configuration(key), manifest)
            self.assertEqual(folder / manifest["root"], filename)
            self.assertEqual(len(manifest["files"]), 5)
            for entry in manifest["files"]:
                path = folder / entry["path"]
                self.assertEqual(entry["sha256"], digest(path))
                self.assertNotIn("auto_number", entry)
                if entry["number"] == self.pin.number:
                    self.assertEqual(path.read_bytes(), data)
                    self.assertEqual(entry["quantity"], 5)
        self.assertEqual(c.changes(), before)
        with self.assertRaisesRegex(ValueError, "No release"):
            c.reconstruct_at(part, "2025-12-31", self.root / "gap")
        self.assertFalse((self.root / "gap").exists())

    def test_reconstruction_is_all_or_nothing(self):
        c = self.service
        root, wing, tail, pin, washer = self.shared_configuration()
        output = self.root / "Result"

        def reject(path):
            self.assertTrue(path.is_file())
            raise ValueError("Validation failed")

        with self.assertRaisesRegex(ValueError, "Validation failed"):
            c.reconstruct(root, output, validate=reject)
        self.assertFalse(output.exists())
        c.vault.blob(c.revision(pin)["sha256"]).write_bytes(b"corrupt")
        with self.assertRaises(ValueError):
            c.reconstruct(root, output)
        self.assertFalse(output.exists())
        output.mkdir()
        marker = output / "keep"
        marker.write_bytes(b"untouched")
        with self.assertRaises(FileExistsError):
            c.reconstruct(root, output)
        self.assertEqual(marker.read_bytes(), b"untouched")

    def test_inventory_reports_incomplete_and_wrong_vault_without_hiding_healthy_backups(self):
        from croft_plm import list_backups
        c = self.service
        part = self.part()
        draft = self.save(part)
        first = c.backup()
        c.begin_work([(part.path, draft, draft)])
        second = c.backup()
        broken = first.with_name("incomplete.sqlite")
        broken.write_bytes(b"incomplete snapshot")
        other = first.with_name("wrong-vault.sqlite")
        with Catalog(self.root / "Other.db", self.root / "Other") as alternate:
            other.write_bytes(alternate.backup().read_bytes())
        entries = {r["path"]: r for r in list_backups(self.vault)}
        self.assertEqual(set(entries), {first, second, broken, other})
        self.assertTrue(entries[broken]["error"])
        self.assertIn("another vault", entries[other]["error"])
        self.assertIsNone(entries[first]["error"])
        self.assertEqual(entries[first]["checkouts"], 0)
        self.assertEqual(entries[second]["checkouts"], 1)
        self.assertEqual(entries[second]["revisions"], 1)
        self.assertEqual(entries[second]["changes"], 1)
        self.assertEqual(entries[second]["schema"], 6)
        self.assertEqual(c.head(part.part_id)["id"], draft)

    def test_recovery_rejects_sidecars_and_never_replaces_local_files(self):
        c = self.service
        self.save(self.part())
        snapshot = c.backup()
        before = digest(snapshot)
        for i, suffix in enumerate(("-wal", "-journal", "-shm")):
            dest = self.root / f"Recovered{i}.sqlite"
            sidecar = Path(str(dest) + suffix)
            sidecar.write_bytes(b"existing")
            with self.assertRaisesRegex(ValueError, "sidecar"):
                restore_database(snapshot, dest, self.vault)
            self.assertFalse(dest.exists())
            self.assertEqual(sidecar.read_bytes(), b"existing")
        Path(str(snapshot) + "-wal").write_bytes(b"unflushed")
        with self.assertRaisesRegex(ValueError, "sidecar"):
            restore_database(snapshot, self.root / "NoCopy.db", self.vault)
        self.assertEqual(digest(snapshot), before)

    def test_incomplete_schema_or_history_blocks_restore(self):
        self.save(self.part())
        snapshot = self.service.backup()
        for i, sql in enumerate((
                "DROP TRIGGER immutable_revision_update",
                "DROP INDEX one_promotion",
                "DROP TRIGGER immutable_change_detail_delete; DELETE FROM change_detail; "
                "CREATE TRIGGER immutable_change_detail_delete BEFORE DELETE ON change_detail "
                "BEGIN SELECT RAISE(ABORT,'Immutable PLM record'); END;")):
            with self.subTest(sql=sql):
                copy = self.root / f"copy{i}.db"
                copy.write_bytes(snapshot.read_bytes())
                db = sqlite3.connect(copy)
                try:
                    db.executescript(sql)
                finally:
                    db.close()
                destination = self.root / "failed.db"
                with self.assertRaises(ValueError):
                    restore_database(copy, destination, self.vault)
                self.assertFalse(destination.exists())

    def test_restore_refuses_changed_byte_count_or_unsafe_historical_links(self):
        host, child = self.assembly()
        self.service.check_in([host, child])
        original = self.service.backup()
        for table, sql, reason in (
                ("occurrence", "UPDATE occurrence SET locator='C:/outside.cadprt'", "locator"),
                ("artifact", "UPDATE artifact SET byte_count=byte_count+1", "length mismatch")):
            with self.subTest(table=table):
                copy = self.root / (table + ".sqlite")
                copy.write_bytes(original.read_bytes())
                db = sqlite3.connect(copy)
                try:
                    name = "immutable_" + table + "_UPDATE"
                    trigger = db.execute("SELECT sql FROM sqlite_schema WHERE name=?", (name,)).fetchone()[0]
                    db.execute("DROP TRIGGER " + name)
                    db.execute(sql)
                    db.execute(trigger)
                    db.commit()
                finally:
                    db.close()
                destination = self.root / "Rejected.sqlite"
                with self.assertRaisesRegex(ValueError, reason):
                    restore_database(copy, destination, self.vault)
                self.assertFalse(destination.exists())

    def test_interrupted_migration_rolls_back_and_preserves_preupgrade_copy(self):
        from croft_plm import schema, list_backups
        from unittest.mock import patch
        original = self.save(self.part())
        self.downgrade(2)
        before = {item["path"] for item in list_backups(self.vault)}
        with patch.object(schema, "EFFECTIVITY", "CREATE TABLE interrupted (x); INVALID STATEMENT;"):
            with self.assertRaises(sqlite3.Error):
                Catalog(self.db, self.vault)
        db = sqlite3.connect(self.db)
        try:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 2)
            names = {r[0] for r in db.execute("SELECT name FROM sqlite_schema")}
            self.assertFalse(names & {"interrupted", "checkout", "earlier_end"})
        finally:
            db.close()
        pre, = [item for item in list_backups(self.vault) if item["path"] not in before]
        self.assertEqual(pre["schema"], 2)
        recovered = restore_database(pre["path"], self.root / "Recovered.sqlite", self.vault)
        with Catalog(recovered, self.vault) as upgraded:
            self.assertEqual(upgraded.revision(original)["label"], "V00-A")
            upgraded.verify()

    def test_missing_vault_object_blocks_upgrade_without_changing_old_catalog(self):
        part = self.part()
        self.save(part)
        blob = self.service.vault.blob(part.sha256)
        self.downgrade(3)
        blob.rename(blob.with_suffix(".offline"))
        with self.assertRaisesRegex(ValueError, "Missing or damaged"):
            Catalog(self.db, self.vault)
        db = sqlite3.connect(self.db)
        try:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 3)
        finally:
            db.close()
        blob.with_suffix(".offline").rename(blob)
        with Catalog(self.db, self.vault) as upgraded:
            upgraded.verify()

    def test_existing_checkout_destination_is_never_replaced(self):
        draft = self.save(self.part())
        dest = self.root / "existing"
        dest.mkdir()
        with self.assertRaises(FileExistsError):
            self.service.checkout(draft, dest)


if __name__ == "__main__":
    unittest.main()
