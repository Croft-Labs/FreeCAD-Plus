# SPDX-License-Identifier: LGPL-2.1-or-later
"""Explicit, copy-only migration of a saved legacy Plus graph into a new directory."""

from contextlib import contextmanager
from graphlib import TopologicalSorter
import hashlib
import json
import math
import os
from pathlib import Path
import re
import tempfile
from uuid import uuid4

import FreeCAD as App

from . import (
    collection_store as store, display, document, external, file_actions, file_contract as contract,
    hierarchy, independent_files, split_storage,
)


def _digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _path(doc):
    return Path(doc.FileName).resolve()


def _key(obj):
    return _path(obj.Document), str(obj.Document.Uid), obj.Name


def _owned(obj):
    yield obj
    for child in document.owned_children(obj):
        yield from _owned(child)


def _links(owner):
    return [o for o in owner.Group if o.TypeId == "App::Link"]


@contextmanager
def _session():
    """Own only documents opened by this synchronous conversion."""
    before = set(App.listDocuments())
    active = App.ActiveDocument
    try:
        yield
    finally:
        for name in reversed(list(App.listDocuments())):
            if name not in before and name in App.listDocuments():
                App.closeDocument(name)
        if active and active.Name in App.listDocuments():
            App.setActiveDocument(active.Name)


def _load(inputs):
    graph = {}
    for path in inputs:
        graph.update(external.archive_graph(path))
    if not graph or any("part_id" in h for h in graph.values()):
        raise ValueError("Choose saved legacy Plus documents with only legacy dependencies")
    if any(d.FileName and _path(d) in graph for d in App.listDocuments().values()):
        raise ValueError("Close the source documents before converting their saved versions")
    document.check_open_graph(graph)
    hashes = {p: _digest(p) for p in graph}
    roots = {}
    for path, header in graph.items():
        doc = document.open_document(path, hidden=True)
        root = document.validate(doc)
        if (str(doc.Uid) != header["uid"] or root.PlusSchema >= contract.SPLIT_SCHEMA
                or [p.Name for p in root.Definitions] != header["definitions"]):
            raise ValueError(f"Source changed during loading: {path}")
        roots[path] = root
    return roots, hashes


def _plan(roots):
    """A display link belongs to its local part. Other root layouts need a wrapper."""
    owners, primary, edges = {}, {}, {}
    for path, root in roots.items():
        for part in root.Definitions:
            owners[_key(part)] = part
        if len(root.Group) == 1 and root.Group[0].LinkedObject in root.Definitions:
            primary[path] = _key(root.Group[0].LinkedObject)
        elif root.Group:
            owners[_key(root)] = root
            primary[path] = _key(root)
    for key, owner in owners.items():
        edges[key] = [_key(link.LinkedObject) for link in _links(owner)]
        if any(target not in owners for target in edges[key]):
            raise ValueError(f"Unresolved placement in {owner.Label}")
        if owner != roots[key[0]]:
            _check_ownership(owner, roots[key[0]])
    return [owners[k] for k in TopologicalSorter(edges).static_order()], primary


def _check_ownership(part, root):
    """Only a child placement or a promoted clone can cross the new boundary."""
    local = set(_owned(part))
    frame = {root, *_owned(root.Origin)}
    for obj in local:
        for target in obj.OutList:
            if target in local or target in frame:
                continue
            if obj.TypeId == "App::Link" and obj.LinkedObject == target:
                continue
            if ("DerivedGeometryFormat" in obj.PropertiesList and obj.DerivedOperation == "Clone"
                    and obj.SourceObject == target and obj.Source and obj.Source[0] in part.Group
                    and obj.Source[0].TypeId == "App::Link"
                    and document.owned_path(obj.Source[0].LinkedObject, target)):
                continue
            raise ValueError(f"Unsupported cross-part reference: {part.Label}.{obj.Name} to {target.Name}")


def _retain(doc, owner, primary, label):
    """Prune a private native snapshot. Keep object names, IDs and model history."""
    root = external._root(doc)
    original = list(doc.Objects)
    wrapper = owner.Name == root.Name
    if wrapper:
        links = list(root.Group)
        root.Group = []
        part = hierarchy._create_definition(root, label)
        for link in links:
            part.addObject(link)
    else:
        part = doc.getObject(owner.Name)
        if part.ID != owner.ID:
            raise ValueError("The native copy changed a definition ID")
        if not primary:
            root.Group = []
    root.Definitions = [part]
    if "Imports" not in root.PropertiesList:
        external.add_properties(root)
    split_storage._imports(root, [])
    keep = set(_owned(root)) | set(_owned(part))
    remove = [obj.Name for obj in original if obj not in keep]
    # Removing an origin owner can remove its axes as a side effect.
    for name in remove:
        if doc.getObject(name) is not None:
            doc.removeObject(name)
    if wrapper or not primary:
        hierarchy._place_instance(root, part, transform=False)
    split_storage.initialize(root, part)
    independent_files.renew_document_identity(doc)
    return root, part


def _build(owner, target, scratch, converted, group_ref, label):
    source = owner.Document
    snapshot = scratch / f"{uuid4()}.cadprt"
    source.saveCopy(str(snapshot))
    doc = document.open_document(snapshot, hidden=True)
    doc.FileName = str(target)
    # Replace foreign endpoints before removing the old domestic definitions.
    for original in _links(owner):
        link = doc.getObject(original.Name)
        link.setLink(converted[_key(original.LinkedObject)])
        link.LinkTransform = original.LinkTransform
        link.LinkPlacement = original.LinkPlacement
    if owner != external._root(source):
        for obj in _owned(owner):
            if "DerivedGeometryFormat" in obj.PropertiesList and obj.SourceObject:
                if document.owned_path(owner, obj.SourceObject) is None:
                    child = converted[_key(obj.Source[0].LinkedObject)]
                    doc.getObject(obj.Name).SourceObject = child.Document.getObject(obj.SourceObject.Name)
    root, part = _retain(doc, owner, group_ref is not None, label)
    for link in _links(part):
        split_storage.record_placement(root, part, link, link.LinkedObject)
    if group_ref:
        root.PlusCollections = contract.encode_attachments([group_ref])
    document.save_document(doc, target)
    snapshot.unlink()
    return part

def _geometry(obj):
    if "Invalid" in obj.State or getattr(obj, "GeometryError", ""):
        raise ValueError(f"Invalid source or result: {obj.Label}")
    if obj.isDerivedFrom("Mesh::Feature"):
        mesh = obj.Mesh
        if not mesh.CountFacets:
            return ("empty mesh",), ()
        box = mesh.BoundBox
        kind = ("mesh", mesh.CountPoints, mesh.CountFacets)
        metrics = (mesh.Area,)
    elif obj.isDerivedFrom("Part::Feature") or obj.TypeId == "PartDesign::Body":
        shape = obj.Shape
        if shape.isNull():
            return ("empty shape",), ()
        if not shape.isValid():
            raise ValueError(f"Invalid shape: {obj.Label}")
        box = shape.BoundBox
        kind = ("shape", len(shape.Solids), len(shape.Faces), len(shape.Edges), len(shape.Vertexes))
        metrics = (shape.Volume, shape.Area, shape.Length)
    else:
        return (), ()
    return kind, (*metrics, box.XMin, box.YMin, box.ZMin, box.XMax, box.YMax, box.ZMax)


def _verify_object(old, new):
    if (old.Name, old.ID, old.TypeId, old.Label) != (new.Name, new.ID, new.TypeId, new.Label):
        raise ValueError(f"Changed native identity or label: {old.Name}")
    if sorted(old.ExpressionEngine) != sorted(new.ExpressionEngine):
        raise ValueError(f"Changed expression on {old.Name}")
    if old.TypeId == "App::Link":
        if (old.LinkTransform != new.LinkTransform or display.state(old) != display.state(new)
                or not old.LinkPlacement.isSame(new.LinkPlacement, 1e-7)):
            raise ValueError(f"Changed placement: {old.Name}")
        return
    if old.TypeId == "App::Part" and display.state(old) != display.state(new):
        raise ValueError(f"Changed display state: {old.Name}")
    if ("Placement" in old.PropertiesList and old.getTypeIdOfProperty("Placement") == "App::PropertyPlacement"
            and not old.Placement.isSame(new.Placement, 1e-7)):
        raise ValueError(f"Changed position: {old.Name}")
    if {o.Name for o in old.OutList} != {o.Name for o in new.OutList}:
        raise ValueError(f"Changed native dependencies: {old.Name}")
    for prop in ("Reference1", "Reference2"):
        if prop in old.PropertiesList and old.getTypeIdOfProperty(prop) == "App::PropertyXLinkSub":
            a, b = getattr(old, prop), getattr(new, prop)
            if bool(a) != bool(b) or (a and (a[0] is None or b[0] is None
                                             or a[0].Name != b[0].Name or a[1] != b[1])):
                raise ValueError(f"Changed joint reference on {old.Name}")
    kind, values = _geometry(old)
    actual, measured = _geometry(new)
    if kind != actual or not all(math.isclose(a, b, rel_tol=1e-7, abs_tol=1e-7)
                                 for a, b in zip(values, measured)):
        raise ValueError(f"Changed geometry: {old.Name}")


def _verify_part(owner, root, parts, group_ref):
    part, = root.Definitions
    wrapper = owner == external._root(owner.Document)
    originals = _links(owner) if wrapper else list(_owned(owner))
    restored = _links(part) if wrapper else list(_owned(part))
    if len(originals) != len(restored):
        raise ValueError(f"Changed number of objects in {owner.Label}")
    for old, new in zip(originals, restored):
        _verify_object(old, new)
    if group_ref and not wrapper:
        _verify_object(external._root(owner.Document).Group[0], root.Group[0])
    if contract.read_attachments(root.PlusCollections) != ((group_ref,) if group_ref else ()):
        raise ValueError("Unexpected collection binding")
    placements = parts[_key(owner)]["placements"]
    if len(placements) != len(_links(owner)) or len(placements) != len(_links(part)):
        raise ValueError("Changed occurrence count")
    for old, link, record in zip(_links(owner), _links(part), placements):
        target = parts[_key(old.LinkedObject)]
        if (link.PlusOccurrenceId != record["occurrence_id"]
                or link.PlusTargetPartId != target["part_id"]
                or str(link.LinkedObject.Document.Uid) != target["document_uid"]
                or _path(link.LinkedObject.Document) != _path(root.Document).parent / target["file"]):
            raise ValueError(f"Wrong target for {old.Name}")


def _verify(folder, ordered, parts, groups, attached):
    """Reopen every output including unused parts. Never consult a filename fallback."""
    for owner in ordered:
        key = _key(owner)
        record = parts[key]
        path = folder / record["file"]
        graph = external.archive_graph(path)
        if any(p.parent != folder for p in graph):
            raise ValueError("A physical dependency escaped the converted folder")
        expected = contract.PartIdentity(record["part_id"], record["document_uid"])
        doc = document.open_document(path, hidden=True, expected=expected)
        doc.recompute()
        _verify_part(owner, document.validate(doc), parts, attached.get(key))
    for group in groups:
        snapshot = store.read(group.path)
        if snapshot != group or any(member.error for member in store.resolve(snapshot)):
            raise ValueError(f"Unverified collection: {group.path.name}")


def _record(owner, part, parts):
    placements = []
    for old, new in zip(_links(owner), _links(part)):
        placements.append(dict(source_name=old.Name, source_id=old.ID,
                               occurrence_id=new.PlusOccurrenceId,
                               target=parts[_key(old.LinkedObject)]["file"]))
    return dict(source_name=owner.Name, source_id=owner.ID, definition=part.Name,
                definition_id=part.ID, label=part.Label, part_id=part.PlusPartId,
                document_uid=str(part.Document.Uid), file=_path(part.Document).name,
                root_assembly=owner == external._root(owner.Document), placements=placements)


def _filename(index, label, used):
    safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", label).strip(" .")[:64]
    name = f"P{index:02d} - {safe}.cadprt"
    while name.casefold() in used:
        name = "_" + name
    used.add(name.casefold())
    return name


def _write(roots, ordered, primary, folder, scratch):
    building = scratch / "building"
    building.mkdir()
    refs = {p: contract.Reference(p.stem + ".cadcol", contract.CollectionIdentity(str(uuid4())))
            for p in roots}
    attached = {key: refs[p] for p, key in primary.items()}
    parts, converted, groups = {}, {}, []
    used = {_path(doc).name.casefold() for doc in App.listDocuments().values() if doc.FileName}
    with _session():
        for index, owner in enumerate(ordered, 1):
            key = _key(owner)
            label = owner.Label
            if owner == roots[key[0]]:
                label = f"{key[0].stem} assembly"
                label = file_actions.unique_labels(owner.Document, [label])[0]
            target = building / _filename(index, label, used)
            part = _build(owner, target, scratch, converted, attached.get(key), label)
            converted[key] = part
            parts[key] = _record(owner, part, parts)
        for path, root in roots.items():
            members = []
            for obj in [*root.Definitions, root]:
                record = parts.get(_key(obj))
                if record:
                    identity = contract.PartIdentity(record["part_id"], record["document_uid"])
                    members.append(contract.Reference(record["file"], identity))
            members.extend(refs[_path(r.Document)] for r in external._imports(root))
            ref = refs[path]
            data = contract.encode_collection(ref.target, members)
            store._publish(building / ref.path, data)
            groups.append(store.Collection(folder / ref.path, ref.target, tuple(members), data))
    # A stale absolute path back into staging must fail before publication.
    building.rename(folder)
    files = [r["file"] for r in parts.values()] + [r.path for r in refs.values()]
    outputs = {name: _digest(folder / name) for name in files}
    with _session():
        _verify(folder, ordered, parts, groups, attached)
    return parts, refs, outputs


def _manifest(inputs, roots, hashes, parts, refs, primary, outputs):
    sources = []
    for path, root in roots.items():
        ref = refs[path]
        entry = parts.get(primary.get(path))
        display_link = None
        if entry and not entry["root_assembly"]:
            link, = root.Group
            display_link = dict(source_name=link.Name, source_id=link.ID, target=entry["file"])
        records = [parts[_key(p)] for p in root.Definitions]
        if entry and entry["root_assembly"]:
            records.append(entry)
        sources.append(dict(path=str(path), sha256=hashes[path], document_uid=str(root.Document.Uid),
                            schema=root.PlusSchema, collection=ref.path, collection_id=ref.target.collection_id,
                            primary=entry["file"] if entry else None, display_link=display_link,
                            parts=records))
    return dict(format="FreeCADPlus.LegacySplit", schema=1, inputs=[str(p) for p in inputs],
                sources=sources, outputs=outputs)


def _publish(folder, destination):
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    if os.name == "nt":
        os.rename(folder, destination)  # Windows never replaces an existing directory.
    else:
        destination.mkdir()  # Reserve the name before replacing this empty directory.
        try:
            os.rename(folder, destination)
        except OSError:
            destination.rmdir()
            raise


def convert(filenames, destination):
    """Convert closed legacy Plus inputs together. Return the published identity map."""
    if App.getActiveTransaction():
        raise ValueError("Finish the current operation before conversion")
    requested = Path(destination).expanduser()
    if requested.exists() or requested.is_symlink():
        raise FileExistsError(requested)
    target = requested.resolve()
    if isinstance(filenames, (str, os.PathLike)):
        filenames = [filenames]
    inputs = tuple(dict.fromkeys(Path(p).expanduser().resolve() for p in filenames))
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".legacy-split-") as work:
        scratch = Path(work).resolve()
        folder = scratch / "package"
        with _session():
            roots, hashes = _load(inputs)
            ordered, primary = _plan(roots)
            parts, refs, outputs = _write(roots, ordered, primary, folder, scratch)
            manifest = _manifest(inputs, roots, hashes, parts, refs, primary, outputs)
            with (folder / "conversion.json").open("x", encoding="utf-8") as stream:
                json.dump(manifest, stream, indent=2, ensure_ascii=False)
                stream.write("\n")
        if (set(p.name for p in folder.iterdir()) != {*outputs, "conversion.json"}
                or any(_digest(folder / name) != value for name, value in outputs.items())
                or json.loads((folder / "conversion.json").read_text("utf-8")) != manifest):
            raise ValueError("The verified package changed before publication")
        if any(_digest(path) != value for path, value in hashes.items()):
            raise ValueError("A source file changed during conversion")
        _publish(folder, target)
    return target / "conversion.json"
