# SPDX-License-Identifier: LGPL-2.1-or-later
"""Opt-in split file operations. Only explicit placements can change an assembly."""

import json
import os
from pathlib import Path
import tempfile
from uuid import uuid4

import FreeCAD as App

from . import collection_links, collection_store, document, external, file_contract, split_storage


def open_file(filename, *, hidden=False):
    """Opening a collection reads only its index. Open native owners on demand."""
    path = Path(filename).expanduser().resolve()
    if path.suffix.lower() == ".cadcol":
        return collection_store.read(path)
    if path.suffix.lower() == ".cadassy":
        from .assembly_bundle import open_bundle
        return open_bundle(path, hidden=hidden)
    if path.suffix.lower() != ".cadprt":
        raise ValueError("Choose a .cadprt, .cadassy or .cadcol file")
    return document.open_document(path, hidden=hidden)


def open_member(collection, route, *, hidden=True):
    """Follow a verified route of saved references and reuse any loaded part."""
    item = collection_store.member_at(collection, route)
    expected = item.reference.target
    if isinstance(expected, file_contract.CollectionIdentity):
        group = collection_store.read(item.path)
        if group.identity != expected:
            raise ValueError("Collection changed while opening")
        return group
    return document.open_document(item.path, hidden=hidden, expected=expected)


def _local_refs(value, old, new):
    """Only change local dimension references, including JSON nested inside maps."""
    if isinstance(value, dict):
        if value.get("document") == old and any(k in value for k in ("object", "context", "expression")):
            value = dict(value, document=new)
        return {k: _local_refs(v, old, new) for k, v in value.items()}
    if isinstance(value, list):
        return [_local_refs(v, old, new) for v in value]
    if isinstance(value, str) and old in value and value.lstrip().startswith(("{", "[")):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return value
        updated = _local_refs(parsed, old, new)
        if parsed != updated:
            return json.dumps(updated, sort_keys=True)
    return value


def _fork(root, label):
    renew_document_identity(root.Document)
    part = root.Definitions[0]
    from . import part_identity
    part.PlusPartId = str(uuid4())
    part_identity.initialize(part, independent=True)
    for link in part.Group:
        if link.TypeId == "App::Link":
            link.PlusOccurrenceId = str(uuid4())
    part_identity.set_name(part, label)
    if part.Label != label:
        raise ValueError("The native document could not retain the requested part name")


def renew_document_identity(doc):
    """Give a private native copy its own UUID, rebinding its local dimension metadata."""
    old = str(doc.Uid)
    doc.Uid = str(uuid4())
    new = str(doc.Uid)
    for obj in doc.Objects:
        for prop in ("QuantityReferenceBindings", "QuantityPresentationUnits", "PatternDefinitions",
                     "TransformSteps", "TrimSettings", "MeshSettings", "ImageSettings", "Configuration"):
            if prop in obj.PropertiesList:
                raw = getattr(obj, prop)
                updated = _local_refs(raw, old, new)
                if updated != raw:
                    setattr(obj, prop, updated)
    # Navigation records include paths and object IDs of the old editing session.
    doc.Meta = {k: v for k, v in doc.Meta.items()
                if k not in ("FreeCADPlus.ActivePart", "FreeCADPlus.ActiveAssembly")}


def _occurrences(root):
    return [obj for obj in root.Definitions[0].Group if obj.TypeId == "App::Link"]


def _target(link):
    from . import excluded
    if not excluded.placeholder(link.LinkedObject):
        return link.LinkedObject
    ref = excluded.reference(link.LinkedObject)
    return ref.target, (Path(link.Document.FileName).parent / ref.path).resolve()


def _verify_copy(source, path, expected, attachments, preserve_identity):
    """Restore the finished archive privately before exposing it at its final path."""
    check = document.open_document(path, hidden=True, expected=expected)
    try:
        copied = document.validate(check)
        if getattr(copied, "PlusCollections", "[]") != attachments:
            raise ValueError("The staged part lost collection information")
        if {(o.Name, o.TypeId) for o in source.Document.Objects} != {
                (o.Name, o.TypeId) for o in check.Objects}:
            raise ValueError("The staged part changed the native object list")
        originals = _occurrences(source)
        restored = _occurrences(copied)
        if len(originals) != len(restored):
            raise ValueError("The staged assembly changed the number of placements")
        original_ids = {link.PlusOccurrenceId for link in originals}
        for old, new in zip(originals, restored):
            if (old.Name != new.Name or _target(old) != _target(new)
                    or not old.LinkPlacement.isSame(new.LinkPlacement, 1e-7)
                    or (preserve_identity and old.PlusOccurrenceId != new.PlusOccurrenceId)
                    or (not preserve_identity and new.PlusOccurrenceId in original_ids)):
                raise ValueError("The staged assembly changed a placement or target")
    finally:
        App.closeDocument(check.Name)


def _stage(doc, destination, directory, ready, preserve_identity, part_name=None):
    """Use the native serializer twice. Only the private intermediate is edited."""
    source = Path(doc.FileName).resolve()
    root = document.validate(doc)
    identity = split_storage._identity(root)
    external._saved(doc)
    dependencies = {Path(part.Document.FileName).resolve()
                    for part in external.available_definitions(root) if part.Document != doc}
    if any(p.name.casefold() == destination.name.casefold() for p in dependencies):
        raise ValueError("The destination name conflicts with a required dependency")
    attachments = collection_links.rebased_text(root, source, destination)
    snapshot = directory / f"{uuid4().hex[:12]}.cadprt"
    doc.saveCopy(str(snapshot))
    work = document.open_document(snapshot, hidden=True, expected=identity)
    try:
        copied = document.validate(work)
        from . import excluded
        for obj in work.Objects:
            if excluded.placeholder(obj):
                ref = excluded.reference(obj)
                relative = split_storage._relative(destination, source.parent / ref.path)
                excluded.remember(obj, file_contract.Reference(relative, ref.target))
        # Never change identities on a document still bound to a saved path.
        work.FileName = str(ready)
        if not preserve_identity:
            _fork(copied, part_name or destination.stem)
        copied.Label = destination.stem + " (file)"
        if "PlusCollections" in copied.PropertiesList and copied.PlusCollections != attachments:
            copied.PlusCollections = attachments
        work.recompute()
        expected = split_storage._identity(document.validate(work))
        # Save Copy deliberately stores absolute XLinks. Save the private
        # document beside its final destination to produce portable links.
        work.save()
        header = external.archive_graph(ready)[ready]
        split_storage.check_file(copied, header)
        if (header["dependencies"] != dependencies
                or (preserve_identity and expected != identity)
                or (not preserve_identity and (expected.part_id == identity.part_id
                                               or expected.document_uid == identity.document_uid))):
            raise ValueError("The staged part could not preserve the requested identity and links")
    finally:
        App.closeDocument(work.Name)
    _verify_copy(root, ready, expected, attachments, preserve_identity)


def copy_part(doc, filename, *, preserve_identity=False, part_name=None):
    """Snapshot the live split owner, retaining shared targets and leaving the source open."""
    requested = Path(filename).expanduser()
    if requested.suffix.lower() != ".cadprt":
        raise ValueError("Choose a .cadprt filename")
    if requested.is_symlink() or requested.exists():
        raise FileExistsError(requested)
    if doc.HasPendingTransaction or App.getActiveTransaction():
        raise ValueError("Finish the current operation first")
    path = requested.resolve()
    if any(d.FileName and Path(d.FileName).resolve() == path for d in App.listDocuments().values()):
        raise ValueError("The destination is already open")
    previous = App.ActiveDocument
    try:
        with tempfile.TemporaryDirectory(dir=path.parent, prefix=".copy-part-") as tmp:
            staged = path.parent / f"{uuid4().hex[:16]}.cadprt"
            if os.path.lexists(staged):
                raise FileExistsError(staged)
            try:
                _stage(doc, path, Path(tmp), staged, preserve_identity, part_name)
                if os.name == "nt":
                    os.rename(staged, path)
                else:
                    os.link(staged, path)
            finally:
                staged.unlink(missing_ok=True)
        return path
    finally:
        if previous and previous.Name in App.listDocuments():
            App.setActiveDocument(previous.Name)
