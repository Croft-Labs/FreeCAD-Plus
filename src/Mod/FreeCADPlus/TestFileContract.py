# SPDX-License-Identifier: LGPL-2.1-or-later
"""Source-only file contract checks. Run with Python, without the FreeCAD GUI."""

import hashlib
import os
import json
from pathlib import Path
import unittest
from uuid import UUID
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from freecad_plus import file_contract as contract


BASELINE = (Path(__file__).resolve().parents[3] / "ai-instructions" / "evidence"
            / "parts-collections-phase1" / "baseline")
BASELINE = Path(os.environ.get("PLUS_BASELINE", BASELINE))


def uid(number):
    return str(UUID(int=number))


PIN = contract.Reference("Hardware/M5.cadprt", contract.PartIdentity(uid(1), uid(2)))
LIBRARY = contract.Reference("../Hardware.cadcol", contract.CollectionIdentity(uid(3)))
OWNER = contract.CollectionIdentity(uid(4))


class TestFileContract(unittest.TestCase):
    def test_legacy_archives_remain_identical_and_keep_native_dependencies(self):
        hashes = json.loads((BASELINE / "sha256.json").read_text())
        expected = {
            "Aircraft.cadprt": (1, ["Frame.cadprt", "Gear.cadprt"]),
            "Frame.cadprt": (1, ["Pin.cadprt", "Pin.cadprt"]),
            "Gear.cadprt": (4, []),
            "Pin.cadprt": (1, []),
        }
        self.assertEqual(hashes.keys(), expected.keys())
        identities = {}
        imports = {}
        for name, (count, placements) in expected.items():
            with self.subTest(file=name):
                file = BASELINE / name
                self.assertEqual(hashlib.sha256(file.read_bytes()).hexdigest(), hashes[name])
                with ZipFile(file) as archive:
                    xml = ET.fromstring(archive.read("Document.xml"))
                identities[name] = xml.find("Properties/Property[@name='Uid']/Uuid").get("value")
                props, = [p for p in xml.findall("ObjectData/Object/Properties")
                          if p.find("Property[@name='PlusFormat']") is not None]
                marker = props.find("Property[@name='PlusFormat']/String").get("value")
                version = int(props.find("Property[@name='PlusSchema']/Integer").get("value"))
                self.assertEqual(contract.part_layout(marker, version), "legacy")
                self.assertEqual(len(props.findall("Property[@name='Definitions']/LinkList/Link")), count)
                links = xml.findall(".//Property[@name='LinkedObject']/XLink")
                self.assertEqual([x.get("file") for x in links if x.get("file")], placements)
                sources = props.findall("Property[@name='Imports']/XLinkSubList/XLink")
                paths = [source.get("file") for source in sources]
                self.assertEqual(paths, list(dict.fromkeys(placements)))
                recorded = props.find("Property[@name='ImportIdentities']/String")
                imports[name] = (paths, json.loads(recorded.get("value")))
                self.assertIsNone(props.find("Property[@name='PlusCollections']"))
        for name, (paths, recorded) in imports.items():
            self.assertEqual(recorded, [identities[path] for path in paths], name)

    def test_header_is_explicit_even_for_single_part_files(self):
        for version in range(1, 11):
            self.assertEqual(contract.part_layout(contract.PART_FORMAT, version), "legacy")
        self.assertEqual(contract.part_layout(contract.PART_FORMAT, 11), "split")
        for version in (0, 12, 11.0, True, "11"):
            with self.assertRaises(ValueError):
                contract.part_layout(contract.PART_FORMAT, version)
        with self.assertRaises(ValueError):
            contract.part_layout(contract.COLLECTION_FORMAT, 1)

    def test_collection_wire_format_and_attachment_shape(self):
        entry = {"kind": "collection", "path": "../Hardware.cadcol", "id": uid(3)}
        record = {
            "format": "FreeCADPlus.Collection", "schema": 1, "id": uid(4),
            "members": [
                entry,
                {"kind": "part", "path": "Hardware/M5.cadprt", "id": uid(1),
                 "document_uid": uid(2)},
            ],
        }
        self.assertEqual(json.loads(contract.encode_collection(OWNER, [LIBRARY, PIN])), record)
        self.assertEqual(json.loads(contract.encode_attachments([LIBRARY])), [entry])

    def test_split_definition_cardinality_and_identity(self):
        for definitions in ([], [uid(1), uid(2)]):
            with self.assertRaises(ValueError):
                contract.split_identity(uid(9), definitions, [], {})
        self.assertEqual(contract.split_identity(uid(2), [uid(1)], [], {}), PIN.target)

    def test_noncanonical_or_missing_identity(self):
        for bad in (None, "", 7, uid(0), uid(12).upper(), "M5"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                contract.PartIdentity(bad, uid(1))
            with self.assertRaises(ValueError):
                contract.CollectionIdentity(bad)

    def test_repeated_placements_share_one_source_but_keep_distinct_ids(self):
        deps = {PIN.path: PIN.target}
        first, second = (uid(6), PIN), (uid(7), PIN)
        self.assertEqual(contract.split_identity(uid(8), [uid(9)], [first, second], deps),
                         contract.PartIdentity(uid(9), uid(8)))
        with self.assertRaisesRegex(ValueError, "Duplicate occurrence"):
            contract.split_identity(uid(8), [uid(9)], [first, first], deps)

    def test_missing_wrong_or_other_revision_cannot_replace_m5(self):
        for deps in ({}, {"Other/M5.cadprt": PIN.target},
                     {PIN.path: contract.PartIdentity(uid(1), uid(22))},
                     {PIN.path: contract.PartIdentity(uid(11), uid(2))}):
            with self.subTest(deps=deps), self.assertRaisesRegex(ValueError, "mismatched"):
                contract.split_identity(uid(8), [uid(9)], [(uid(6), PIN)], deps)

    def test_attachment_unavailable_does_not_invalidate_assembly(self):
        saved = contract.encode_attachments([LIBRARY])
        ref, = contract.read_attachments(saved)
        deps = {PIN.path: PIN.target}
        self.assertFalse(ref.matches(deps))
        self.assertFalse(ref.matches({ref.path: contract.CollectionIdentity(uid(99))}))
        self.assertTrue(ref.matches({ref.path: LIBRARY.target}))
        contract.split_identity(uid(8), [uid(9)], [(uid(6), PIN)], deps)
        self.assertEqual(contract.encode_attachments([ref]), saved)

    def test_multiple_revisions_with_common_uuids_keep_path_scope(self):
        other = contract.Reference("Hardware/M5-v2.cadprt", PIN.target)
        self.assertFalse(other.matches({PIN.path: PIN.target}))
        encoded = contract.encode_collection(OWNER, [other, PIN])
        self.assertEqual(contract.read_collection(encoded), (OWNER, (other, PIN)))

    def test_collection_cannot_be_required_or_placed(self):
        with self.assertRaisesRegex(ValueError, "Only parts"):
            contract.split_identity(uid(8), [uid(9)], [(uid(6), LIBRARY)], {})
        with self.assertRaisesRegex(ValueError, "Unplaced"):
            contract.split_identity(uid(8), [uid(9)], [], {LIBRARY.path: LIBRARY.target})
        with self.assertRaises(ValueError):
            contract.encode_attachments([PIN])
        with self.assertRaises(ValueError):
            contract.read_attachments(json.dumps([PIN.as_record()]))

    def test_ordered_nested_and_shared_members_round_trip(self):
        nut = contract.Reference("Écrous/M5.cadprt", contract.PartIdentity(uid(10), uid(11)))
        data = contract.encode_collection(OWNER, [nut, LIBRARY, PIN])
        self.assertIn("Écrous".encode(), data)
        self.assertEqual(contract.read_collection(data), (OWNER, (nut, LIBRARY, PIN)))
        other = contract.encode_collection(LIBRARY.target, [PIN])
        self.assertEqual(contract.read_collection(other), (LIBRARY.target, (PIN,)))
        self.assertEqual(contract.read_collection(contract.encode_collection(OWNER, [])), (OWNER, ()))
        self.assertEqual(contract.read_attachments("[]"), ())

    def test_direct_cycle_duplicate_paths_and_conflicting_targets(self):
        alias = contract.Reference(PIN.path, contract.PartIdentity(uid(5), uid(6)))
        for members in ([PIN, PIN], [PIN, alias], [contract.Reference("Me.cadcol", OWNER)]):
            with self.assertRaises(ValueError):
                contract.encode_collection(OWNER, members)
        with self.assertRaises(ValueError):
            contract.encode_attachments([LIBRARY, LIBRARY])

    def test_separate_graphs_allow_shared_descendants_but_not_back_edges(self):
        for ext in (".cadprt", ".cadcol"):
            a, b, c, d = (name + ext for name in "ABCD")
            graph = {a: [b, c], b: [d], c: [d]}
            contract.check_acyclic(graph)
            for edges in ({**graph, d: [a]}, {a: [a]}):
                with self.assertRaisesRegex(ValueError, "Circular reference"):
                    contract.check_acyclic(edges)

    def test_invalid_paths_and_wrong_kinds(self):
        for path in ("M5.cadcol", "M5.FCStd", "M5.cadprt.tmp", "/M5.cadprt", "D:/M5.cadprt",
                     "\\\\server\\M5.cadprt", "a/../M5.cadprt", "a//M5.cadprt",
                     "./M5.cadprt", "a\nM5.cadprt", "M5.cadprt/", None):
            with self.subTest(path=path), self.assertRaises(ValueError):
                contract.Reference(path, PIN.target)
        with self.assertRaises(ValueError):
            contract.Reference("assembly.cadprt", LIBRARY.target)

    def test_invalid_or_future_collection_is_never_silently_rewritten(self):
        record = json.loads(contract.encode_collection(OWNER, [PIN]))
        for changes in (dict(schema=True), dict(schema=2), dict(format=contract.PART_FORMAT),
                        dict(geometry=[]), dict(members={}),
                        dict(members=[LIBRARY.as_record() | {"placement": 1}]),
                        dict(members=[{"kind": "part", "id": uid(1), "path": PIN.path}])):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                contract.read_collection(json.dumps(record | changes).encode())
        for data in (b"\xff", b"[]", b'{"id":1,"id":2}', b"{", None):
            with self.assertRaises(ValueError):
                contract.read_collection(data)
        with self.assertRaisesRegex(ValueError, "Duplicate JSON field"):
            contract.read_attachments('[{"id":"one","id":"two"}]')


if __name__ == "__main__":
    unittest.main()
