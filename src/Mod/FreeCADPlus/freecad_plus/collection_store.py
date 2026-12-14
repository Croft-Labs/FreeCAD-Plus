# SPDX-License-Identifier: LGPL-2.1-or-later
"""Ordered .cadcol membership. Never open a native document or follow its attachments."""

from dataclasses import dataclass, field, replace
from graphlib import CycleError, TopologicalSorter
import os
from pathlib import Path
import tempfile
from uuid import uuid4

from . import file_contract as contract


@dataclass(frozen=True)
class Collection:
    path: Path
    identity: contract.CollectionIdentity
    members: tuple[contract.Reference, ...]
    _source: bytes = field(repr=False)


@dataclass(frozen=True)
class Member:
    """Keep a failed binding in its original slot. Only collections have children."""

    reference: contract.Reference
    path: Path
    error: str = ""
    children: tuple["Member", ...] = ()
    display: tuple = field(default=(), compare=False)

    @property
    def binding(self):
        """Compare verified targets across owners without comparing their relative paths."""
        return None if self.error else (self.path, self.reference.target)


def _location(owner, ref):
    path = (owner.parent / ref.path).resolve()
    if path.suffix.lower() != Path(ref.path).suffix.lower():
        raise ValueError("The resolved file type does not match the reference")
    return path


def _locations(owner, refs):
    paths = tuple(_location(owner, ref) for ref in refs)
    if len(set(paths)) != len(paths):
        raise ValueError("Duplicate direct reference to the same file")
    return paths


def read(filename):
    """Read one snapshot, retaining even the members that are currently offline."""
    path = Path(filename).resolve()
    if path.suffix.lower() != ".cadcol":
        raise ValueError("Expected a .cadcol file")
    data = path.read_bytes()
    identity, members = contract.read_collection(data)
    _locations(path, members)
    return Collection(path, identity, members, data)


def _part_identity(path, displays):
    # Use exactly the native physical preflight. An assembly is a leaf in
    # this graph, even when its own PlusCollections points back here.
    from . import external
    header = external.archive_graph(path)[path]
    if "part_id" not in header:
        raise ValueError("Collection members require independent schema 11 parts")
    displays[path] = header.get("display", ())
    return contract.PartIdentity(header["part_id"], header["uid"])


def _reachable(edges, start):
    seen, pending = set(), [start]
    while pending:
        path = pending.pop()
        if path not in seen:
            seen.add(path)
            pending.extend(edges[path])
    return seen


def _order(edges):
    """Keep unrelated siblings usable when a saved group participates in a cycle."""
    blocked = {}
    while True:
        try:
            return tuple(TopologicalSorter(edges).static_order()), blocked
        except CycleError as error:
            # A single reported cycle may overlap others. Isolate its
            # whole strongly connected component before sorting siblings.
            start = error.args[1][0]
            parents = {path: [] for path in edges}
            for parent, children in edges.items():
                for child in children:
                    parents[child].append(parent)
            for path in _reachable(edges, start) & _reachable(parents, start):
                blocked[path] = f"Circular collection reference at {path}"
                edges[path] = ()


class _Resolver:
    """Per-operation cache keyed by canonical path, never by label or UUID alone."""

    def __init__(self):
        self.files = {}
        self.errors = {}
        self.displays = {}

    def target(self, path):
        if path not in self.files and path not in self.errors:
            try:
                if path.suffix.lower() == ".cadcol":
                    group = read(path)
                    self.files[path] = (group.identity, group.members)
                elif path.suffix.lower() == ".cadprt":
                    self.files[path] = (_part_identity(path, self.displays), ())
                else:
                    raise ValueError("Choose a .cadprt or .cadcol file")
            except Exception as error:
                # Native archive errors, malformed XML/JSON and I/O failures
                # all belong to this optional slot, never the physical graph.
                self.errors[path] = str(error) or type(error).__name__
        if path in self.errors:
            raise ValueError(f"{path}: {self.errors[path]}")
        return self.files[path]

    def reference(self, owner, target):
        if isinstance(target, contract.Reference):
            return target
        path = (owner.parent / target).resolve()
        identity, _ = self.target(path)
        relative = Path(os.path.relpath(path, owner.parent)).as_posix()
        return contract.Reference(relative, identity)

    def resolve(self, owner, refs, identity=None):
        # Seed the proposed owner, so a newly introduced back edge cannot
        # be hidden by the older copy still on disk.
        if identity is not None:
            self.files[owner] = identity, refs
        pending = {owner: refs}
        rows, edges = {}, {}
        while pending:
            parent, direct = pending.popitem()
            rows[parent], edges[parent] = [], []
            for ref, path in zip(direct, _locations(parent, direct)):
                try:
                    actual, children = self.target(path)
                    if actual != ref.target:
                        raise ValueError(f"Reference identity mismatch at {path}")
                except ValueError as error:
                    rows[parent].append(Member(ref, path, str(error)))
                    continue
                rows[parent].append(Member(ref, path, display=self.displays.get(path, ())))
                if isinstance(actual, contract.CollectionIdentity):
                    edges[parent].append(path)
                    if path not in rows:
                        pending[path] = children

        order, blocked = _order(edges)
        if owner in blocked:
            raise ValueError(blocked[owner])
        resolved = {}
        for path in order:
            if path in blocked:
                resolved[path] = ()
                continue
            resolved[path] = tuple(
                item if item.error else replace(item, error=blocked.get(item.path, ""),
                                                children=resolved.get(item.path, ()))
                for item in rows[path]
            )
        return resolved[owner]


def resolve(collection):
    """Resolve a snapshot without expanding the same shared subtree repeatedly."""
    return _Resolver().resolve(collection.path, collection.members, collection.identity)


def resolve_attachments(owner, refs):
    """Resolve a saved part's optional collection list without treating it as a root part."""
    return _Resolver().resolve(Path(owner).resolve(), refs)


def _prepare(owner, previous, targets, identity=None):
    if isinstance(targets, (str, bytes, os.PathLike)):
        raise ValueError("Supply an ordered list of references or filenames")
    resolver = _Resolver()
    refs = tuple(resolver.reference(owner, target) for target in targets)
    if identity is None:
        data = contract.encode_attachments(refs)
    else:
        data = contract.encode_collection(identity, refs)
    # Keep unresolved saved references across unrelated changes. Never add
    # an unavailable or mismatched new target, or publish a cycle.
    old = dict(zip(_locations(owner, previous), previous))
    for item in resolver.resolve(owner, refs, identity):
        prior = old.get(item.path)
        if prior and prior.target != item.reference.target:
            raise ValueError(f"Reference identity mismatch at {item.path}. Remove it before replacement.")
        if item.error and item.reference != prior:
            raise ValueError(item.error)
    return refs, data


def attachment_text(owner, previous, targets):
    return _prepare(Path(owner).resolve(), previous, targets)[1]


def _publish(path, data, previous=None):
    """Stage beside the destination. Refuse collisions and stale snapshots."""
    with tempfile.TemporaryDirectory(dir=path.parent, prefix=".cadcol-") as temp:
        staged = Path(temp) / path.name
        with staged.open("xb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if previous is None:
            if os.name == "nt":
                os.rename(staged, path)  # Windows rename refuses an existing destination.
            else:
                os.link(staged, path)
        else:
            if path.is_symlink() or path.read_bytes() != previous:
                raise ValueError("Collection changed on disk. Reload before saving.")
            os.replace(staged, path)


def _destination(filename):
    requested = Path(filename)
    if requested.suffix.lower() != ".cadcol":
        raise ValueError("Expected a .cadcol filename")
    if requested.is_symlink() or requested.exists():
        raise FileExistsError(requested)
    return requested.resolve()


def create(filename, targets=()):
    """Create a new collection. Relative target names use the collection's directory."""
    path = _destination(filename)
    identity = contract.CollectionIdentity(str(uuid4()))
    members, data = _prepare(path, (), targets, identity)
    _publish(path, data)
    return Collection(path, identity, members, data)


def save_members(collection, targets):
    """Add, remove or reorder by supplying retained references and new target paths."""
    if (collection.path.suffix.lower() != ".cadcol" or
            contract.read_collection(collection._source) != (collection.identity, collection.members)):
        raise ValueError("Invalid collection snapshot")
    members, data = _prepare(collection.path, collection.members, targets, collection.identity)
    _publish(collection.path, data, collection._source)
    return Collection(collection.path, collection.identity, members, data)


def rebase(owner, destination, refs):
    """Change the owner directory without following or repinning offline references."""
    paths = _locations(owner, refs)
    rebased = tuple(contract.Reference(Path(os.path.relpath(path, destination.parent)).as_posix(),
                                       ref.target) for path, ref in zip(paths, refs))
    if _locations(destination, rebased) != paths:
        raise ValueError("The destination cannot preserve the original references")
    return rebased


def _check_current(collection):
    if read(collection.path) != collection:
        raise ValueError("Collection changed on disk. Reload before continuing.")


def copy_collection(collection, filename, *, preserve_identity=False):
    """Fork a collection or make a recovery copy. Members stay in their own files."""
    path = _destination(filename)
    _check_current(collection)
    identity = collection.identity if preserve_identity else contract.CollectionIdentity(str(uuid4()))
    refs = rebase(collection.path, path, collection.members)
    if path in _locations(path, refs):
        raise ValueError("Cannot publish over a collection's own missing member")
    data = contract.encode_collection(identity, refs)
    result = Collection(path, identity, refs, data)
    resolve(result)  # Check back edges using the proposed path and identity.
    _check_current(collection)
    _publish(path, data)
    return result


def relinked(owner, refs, selected, filename):
    """Replace one locator in place, accepting only the same saved target."""
    if selected not in refs:
        raise ValueError("The selected reference is no longer present")
    replacement = _Resolver().reference(owner, Path(filename))
    if replacement.target != selected.target:
        raise ValueError("Reference identity mismatch at the replacement location")
    return tuple(replacement if ref == selected else ref for ref in refs)


def relink_member(collection, selected, filename):
    refs = relinked(collection.path, collection.members, selected, filename)
    return save_members(collection, refs)


def member_at(collection, route):
    """Recheck the saved reference chain, never a mutable row number or label."""
    _check_current(collection)
    rows = resolve(collection)
    selected = None
    for ref in route:
        selected = next((item for item in rows if item.reference == ref), None)
        if selected is None:
            raise ValueError("The selected member is no longer present")
        if selected.error:
            raise ValueError(selected.error)
        rows = selected.children
    if selected is None:
        raise ValueError("Choose a collection member")
    return selected
