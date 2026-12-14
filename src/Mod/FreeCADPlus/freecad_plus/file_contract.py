# SPDX-License-Identifier: LGPL-2.1-or-later
"""In-memory contract for split parts and Parts-tab collections.

This module never opens files or enables a new native document schema.
Paths in JSON are relative to the record that owns the reference.
"""

from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
import json
from pathlib import PurePosixPath
from uuid import UUID


PART_FORMAT = "FreeCADPlus.ComponentDocument"
SPLIT_SCHEMA = 11
COLLECTION_FORMAT = "FreeCADPlus.Collection"
COLLECTION_SCHEMA = 1


def part_layout(marker, schema):
    """Classify the native header without inferring layout from part count."""
    if marker != PART_FORMAT or type(schema) is not int:
        raise ValueError("Invalid component document header")
    if 1 <= schema <= 10:
        return "legacy"
    if schema == SPLIT_SCHEMA:
        return "split"
    raise ValueError("Unsupported component document schema")


def _uuid(value):
    if not isinstance(value, str) or len(value) != 36:
        raise ValueError("Expected a UUID string")
    parsed = UUID(value)
    if not parsed.int or str(parsed) != value:
        raise ValueError("Expected a canonical nonzero UUID")


@dataclass(frozen=True)
class PartIdentity:
    part_id: str
    document_uid: str

    def __post_init__(self):
        _uuid(self.part_id)
        _uuid(self.document_uid)


@dataclass(frozen=True)
class CollectionIdentity:
    collection_id: str

    def __post_init__(self):
        _uuid(self.collection_id)


@dataclass(frozen=True)
class Reference:
    path: str
    target: PartIdentity | CollectionIdentity

    def __post_init__(self):
        if not isinstance(self.target, (PartIdentity, CollectionIdentity)):
            raise ValueError("Unknown reference target")
        suffix = ".cadprt" if isinstance(self.target, PartIdentity) else ".cadcol"
        path = self.path
        if not isinstance(path, str) or not path or "\\" in path or ":" in path:
            raise ValueError("Expected an owner-relative path using forward slashes")
        path.encode("utf-8")
        parts = path.split("/")
        if any(ord(c) < 32 for c in path) or any(p in ("", ".") for p in parts):
            raise ValueError("Invalid path segment")
        # Leading parent segments allow a sibling library. Avoid a second
        # spelling of the same path via a/../b, including symlink ambiguity.
        for index, part in enumerate(parts):
            if part == ".." and index and parts[index - 1] != "..":
                raise ValueError("Parent segments must precede folder names")
        if PurePosixPath(path).suffix.lower() != suffix:
            raise ValueError("Reference extension does not match target type")

    def matches(self, identities_by_path):
        """Look up only the saved path within this owner's resolved targets."""
        return identities_by_path.get(self.path) == self.target

    def as_record(self):
        if isinstance(self.target, PartIdentity):
            return dict(kind="part", path=self.path, id=self.target.part_id,
                        document_uid=self.target.document_uid)
        return dict(kind="collection", path=self.path, id=self.target.collection_id)


def split_identity(document_uid, definition_ids, occurrences, dependencies):
    """Validate schema 11 metadata projected from one native file.

    definition_ids contains one entry per local definition. occurrences
    contains (PlusOccurrenceId, Reference) for physical child links only.
    dependencies maps direct native link paths to their verified identities.
    Do not supply attachments or member lists as physical dependencies.
    """
    if len(definition_ids) != 1:
        raise ValueError("A split file must define exactly one part")
    owner = PartIdentity(definition_ids[0], document_uid)
    seen = set()
    required = set()
    for occurrence_id, ref in occurrences:
        _uuid(occurrence_id)
        if occurrence_id in seen:
            raise ValueError("Duplicate occurrence identity")
        seen.add(occurrence_id)
        if not isinstance(ref, Reference) or not isinstance(ref.target, PartIdentity):
            raise ValueError("Only parts may be placed in an assembly")
        if not ref.matches(dependencies):
            raise ValueError(f"Missing or mismatched component at {ref.path}")
        required.add(ref.path)
    if required != dependencies.keys():
        raise ValueError("Unplaced imports cannot be required dependencies")
    return owner


def check_acyclic(edges):
    """Check one resolved graph at a time, keyed by canonical file paths.

    Supply only part-to-part links or only collection-to-collection links.
    Shared descendants are legal. No file lookup is performed here.
    """
    try:
        TopologicalSorter(edges).prepare()
    except CycleError as exc:
        route = " -> ".join(map(str, exc.args[1]))
        raise ValueError(f"Circular reference: {route}") from exc


def _unique_keys(pairs):
    record = dict(pairs)
    if len(record) != len(pairs):
        raise ValueError("Duplicate JSON field")
    return record


def _loads(text):
    try:
        return json.loads(text, object_pairs_hook=_unique_keys)
    except RecursionError as exc:
        raise ValueError("Invalid nested metadata") from exc


def _reference(record):
    if isinstance(record, dict):
        if record.get("kind") == "part" and record.keys() == {"kind", "path", "id", "document_uid"}:
            return Reference(record["path"], PartIdentity(record["id"], record["document_uid"]))
        if record.get("kind") == "collection" and record.keys() == {"kind", "path", "id"}:
            return Reference(record["path"], CollectionIdentity(record["id"]))
    raise ValueError("Invalid reference record")


def _members(records, owner=None):
    if not isinstance(records, list):
        raise ValueError("Expected an ordered reference list")
    refs = tuple(_reference(record) for record in records)
    if len({ref.path for ref in refs}) != len(refs):
        raise ValueError("Duplicate direct reference path")
    for ref in refs:
        if owner is None and not isinstance(ref.target, CollectionIdentity):
            raise ValueError("Only collections can be attached to the Parts tab")
        if ref.target == owner:
            raise ValueError("A collection cannot contain itself")
    return refs


def read_collection(data):
    """Decode a complete .cadcol payload without resolving any member."""
    if not isinstance(data, bytes):
        raise ValueError("Expected collection bytes")
    record = _loads(data.decode("utf-8"))
    if not isinstance(record, dict) or record.keys() != {"format", "schema", "id", "members"}:
        raise ValueError("Invalid collection header")
    if (record["format"] != COLLECTION_FORMAT or type(record["schema"]) is not int
            or record["schema"] != COLLECTION_SCHEMA):
        raise ValueError("Unsupported collection format or schema")
    owner = CollectionIdentity(record["id"])
    return owner, _members(record["members"], owner)


def encode_collection(owner, members):
    if not isinstance(owner, CollectionIdentity):
        raise ValueError("Expected a collection identity")
    records = [ref.as_record() for ref in members]
    _members(records, owner)
    record = dict(format=COLLECTION_FORMAT, schema=COLLECTION_SCHEMA,
                  id=owner.collection_id, members=records)
    return (json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def read_attachments(text):
    """Decode optional PlusCollections separately from required components."""
    if not isinstance(text, str):
        raise ValueError("Expected an attachment list as text")
    return _members(_loads(text))


def encode_attachments(refs):
    records = [ref.as_record() for ref in refs]
    _members(records)
    return json.dumps(records, ensure_ascii=False, separators=(",", ":"))
