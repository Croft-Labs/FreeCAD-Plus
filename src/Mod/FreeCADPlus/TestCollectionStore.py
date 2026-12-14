# SPDX-License-Identifier: LGPL-2.1-or-later
"""File-based collection tests. Run directly without importing FreeCAD."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import UUID, uuid4

from freecad_plus import collection_store as store, file_contract as contract


class TestCollectionStore(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name).resolve()

    def group(self, name, *targets):
        path = self.folder / (name + ".cadcol")
        path.parent.mkdir(parents=True, exist_ok=True)
        return store.create(path, targets)

    def test_add_reorder_remove_and_reload_keep_identity(self):
        first, second = self.group("Metric"), self.group("Imperial")
        hardware = self.group("Hardware")
        identity = hardware.identity
        self.assertEqual(UUID(identity.collection_id).version, 4)
        self.assertEqual(hardware.members, ())
        hardware = store.save_members(hardware, [first.path, second.path])
        hardware = store.save_members(hardware, reversed(hardware.members))
        self.assertEqual([m.path for m in store.resolve(hardware)], [second.path, first.path])
        hardware = store.save_members(hardware, hardware.members[1:])
        self.assertEqual(hardware.identity, identity)
        self.assertEqual(store.read(hardware.path), hardware)
        self.assertEqual(store.read(second.path), second)

    def test_shared_descendant_is_read_once_and_paths_follow_each_owner(self):
        pin = self.group("Library/Écrous")
        small = self.group("Library/Metric/Small", "../Écrous.cadcol")
        large = self.group("Other/Large", pin.path)
        kit = self.group("Projects/Hardware", small.path, large.path)
        with patch.object(store, "read", wraps=store.read) as read:
            first, second = store.resolve(kit)
        self.assertEqual(read.call_count, 3)
        self.assertEqual(first.children[0].path, pin.path)
        self.assertEqual(second.children[0].path, pin.path)
        self.assertEqual(first.reference.path, "../Library/Metric/Small.cadcol")
        self.assertEqual(second.children[0].reference.path, "../Library/Écrous.cadcol")

    def test_duplicate_canonical_alias_cannot_be_added_or_loaded(self):
        shared = self.group("Shared")
        kit = self.group("Hardware", shared.path)
        alias = contract.Reference("../" + self.folder.name + "/" + shared.path.name, shared.identity)
        refs = [*kit.members, alias]
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            store.save_members(kit, refs)
        self.assertEqual(store.read(kit.path), kit)
        kit.path.write_bytes(contract.encode_collection(kit.identity, refs))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            store.read(kit.path)

    def test_self_and_indirect_cycles_are_rejected_before_writing(self):
        first = self.group("A")
        second = self.group("Sub/B", first.path)
        third = self.group("C", second.path)
        for target in (first, second, third):
            with self.subTest(target=target.path.name), self.assertRaises(ValueError):
                store.save_members(first, [target.path])
            self.assertEqual(store.read(first.path), first)
        self.assertEqual(store.read(second.path), second)
        self.assertEqual(store.read(third.path), third)

    def test_cyclic_group_is_empty_and_can_be_repaired(self):
        first = self.group("A")
        second = self.group("B", first.path)
        other = self.group("Other")
        root = self.group("Root", first.path, other.path)
        first.path.write_bytes(contract.encode_collection(first.identity, [
            contract.Reference(second.path.name, second.identity)]))
        with self.assertRaisesRegex(ValueError, "Circular"):
            store.resolve(store.read(first.path))
        bad, good = store.resolve(root)
        self.assertIn("Circular", bad.error)
        self.assertEqual(bad.children, ())
        self.assertFalse(good.error)
        with self.assertRaisesRegex(ValueError, "Circular"):
            self.group("New", second.path)
        self.assertFalse((self.folder / "New.cadcol").exists())
        store.save_members(store.read(first.path), [])
        self.assertFalse(store.resolve(root)[0].error)

    def test_wrong_identity_does_not_poison_a_verified_sibling(self):
        shared = self.group("Library")
        left = self.group("Left", shared.path)
        right = self.group("Right", shared.path)
        root = self.group("Root", left.path, right.path)
        wrong = contract.CollectionIdentity(str(uuid4()))
        right.path.write_bytes(contract.encode_collection(right.identity, [
            contract.Reference(shared.path.name, wrong)]))
        a, b = store.resolve(root)
        self.assertFalse(a.children[0].error)
        self.assertIn("mismatch", b.children[0].error)
        with self.assertRaisesRegex(ValueError, "mismatch"):
            store.save_members(left, [b.children[0].reference])
        self.assertEqual(store.read(left.path), left)

    def test_overlapping_cycles_block_every_participant_but_not_their_parent(self):
        first = self.group("First")
        a = self.group("A", first.path)
        b = self.group("B", first.path)
        root = self.group("Root", first.path, a.path, b.path)
        first.path.write_bytes(contract.encode_collection(first.identity, [
            contract.Reference(child.path.name, child.identity) for child in (a, b)]))
        members = store.resolve(root)
        self.assertEqual(len(members), 3)
        for item in members:
            self.assertIn("Circular", item.error)
            self.assertEqual(item.children, ())

    def test_offline_member_survives_edit_and_only_rebinds_to_matching_file(self):
        child = self.group("Pin")
        kit = self.group("Hardware", child.path)
        offline = self.folder / "Moved.cadcol"
        child.path.rename(offline)
        another = self.group("Spare")
        updated = store.save_members(kit, [another.path, *kit.members])
        good, bad = store.resolve(updated)
        self.assertFalse(good.error)
        self.assertTrue(bad.error)
        self.assertEqual(bad.reference, kit.members[0])
        replacement = self.group("Pin")
        self.assertIn("mismatch", store.resolve(updated)[1].error)
        with self.assertRaisesRegex(ValueError, "mismatch"):
            store.save_members(updated, [another.path, replacement.path])
        self.assertEqual(store.read(updated.path), updated)
        child.path.write_bytes(offline.read_bytes())
        self.assertFalse(store.resolve(updated)[1].error)

    def test_malformed_and_future_files_never_overwrite_valid_members(self):
        spare = self.group("Spare")
        child = self.group("Child")
        kit = self.group("Root", child.path, spare.path)
        for payload in (b"not json", b"\xff", child.path.read_bytes().replace(b'"schema": 1', b'"schema": 2')):
            child.path.write_bytes(payload)
            broken, good = store.resolve(kit)
            self.assertTrue(broken.error)
            self.assertFalse(good.error)
            with self.assertRaises(ValueError):
                store.save_members(spare, [child.path])
            self.assertEqual(store.read(spare.path), spare)
            self.assertEqual(child.path.read_bytes(), payload)

    def test_collisions_and_stale_snapshots_preserve_the_newer_file(self):
        first = self.group("First")
        other = self.group("Other")
        with self.assertRaises(FileExistsError):
            store.create(first.path)
        updated = store.save_members(first, [other.path])
        with self.assertRaisesRegex(ValueError, "changed on disk"):
            store.save_members(first, [])
        self.assertEqual(store.read(first.path), updated)
        with self.assertRaises(ValueError):
            store.create(self.folder / "Wrong.cadprt")
        with self.assertRaises(ValueError):
            store.save_members(updated, "")
        self.assertEqual(store.read(first.path), updated)

    def test_copy_rebases_live_and_missing_members_without_substitution(self):
        first = self.group("Library/First")
        missing = self.group("Library/Second")
        kit = self.group("Library/Kit", first.path, missing.path)
        missing.path.rename(self.folder / "Away.cadcol")
        wrong = self.group("Other/Second")
        copied = store.copy_collection(kit, self.folder / "Other/Kit.cadcol")
        self.assertNotEqual(copied.identity, kit.identity)
        self.assertEqual(store.read(copied.path), copied)
        live, offline = store.resolve(copied)
        self.assertEqual(live.binding, (first.path, first.identity))
        self.assertEqual(offline.path, missing.path)
        self.assertEqual(offline.reference.target, missing.identity)
        self.assertIsNone(offline.binding)
        self.assertEqual(store.read(wrong.path), wrong)
        self.assertEqual(store.read(kit.path), kit)
        recovered = store.copy_collection(kit, self.folder / "Saved.cadcol", preserve_identity=True)
        self.assertEqual(recovered.identity, kit.identity)
        self.assertEqual(store.resolve(recovered)[0].binding, live.binding)

    def test_copy_refuses_collisions_stale_inputs_and_back_edges(self):
        first = self.group("First")
        kit = self.group("Kit", first.path)
        with self.assertRaises(FileExistsError):
            store.copy_collection(kit, first.path)
        with self.assertRaises(ValueError):
            store.copy_collection(kit, self.folder / "Wrong.cadprt")
        target = self.folder / "Moved.cadcol"
        edge = contract.Reference(target.name, kit.identity)
        first.path.write_bytes(contract.encode_collection(first.identity, [edge]))
        with self.assertRaisesRegex(ValueError, "Circular"):
            store.copy_collection(kit, target, preserve_identity=True)
        updated = store.save_members(kit, [])
        with self.assertRaisesRegex(ValueError, "changed on disk"):
            store.copy_collection(kit, target)
        self.assertFalse(target.exists())
        self.assertEqual(store.read(kit.path), updated)

    def test_relink_retains_slot_and_checks_identity_and_stale_selection(self):
        a, b = self.group("A"), self.group("B")
        kit = self.group("Kit", a.path, b.path)
        moved = self.folder / "Moved.cadcol"
        a.path.rename(moved)
        ref = kit.members[0]
        with self.assertRaisesRegex(ValueError, "identity mismatch"):
            store.relink_member(kit, ref, b.path)
        self.assertEqual(store.read(kit.path), kit)
        fixed = store.relink_member(kit, ref, moved)
        self.assertEqual(store.resolve(fixed)[0].binding, (moved, a.identity))
        self.assertEqual(fixed.members[1], kit.members[1])
        with self.assertRaisesRegex(ValueError, "no longer present"):
            store.relink_member(fixed, ref, moved)

    def test_route_requires_current_nested_references(self):
        pin, nut = self.group("Pin"), self.group("Nut")
        metric = self.group("Metric", pin.path, nut.path)
        kit = self.group("Kit", metric.path)
        route = (kit.members[0], metric.members[1])
        self.assertEqual(store.member_at(kit, route).binding, (nut.path, nut.identity))
        store.save_members(metric, [pin.path])
        with self.assertRaisesRegex(ValueError, "no longer present"):
            store.member_at(kit, route)
        with self.assertRaises(ValueError):
            store.member_at(kit, ())
        store.save_members(kit, [])
        with self.assertRaisesRegex(ValueError, "changed on disk"):
            store.member_at(kit, route[:1])

    def test_publish_failure_leaves_only_the_original_files(self):
        first = self.group("First")
        other = self.group("Other")
        with patch.object(store.os, "replace", side_effect=OSError("simulated write failure")):
            with self.assertRaisesRegex(OSError, "simulated"):
                store.save_members(first, [other.path])
        self.assertEqual(store.read(first.path), first)
        self.assertEqual(set(self.folder.iterdir()), {first.path, other.path})


if __name__ == "__main__":
    unittest.main()
