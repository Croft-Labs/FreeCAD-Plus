# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native schema 11 adapter. Only physical child links enter the import graph."""

import json
import os
from pathlib import Path
from uuid import uuid4

from . import file_contract as contract


def _property(obj, name, value):
    obj.addProperty("App::PropertyString", name, "Component identity")
    setattr(obj, name, value)
    obj.setEditorMode(name, 1)


def initialize(root, definition):
    """Only for newly created documents, never an upgrade on open."""
    root.PlusSchema = contract.SPLIT_SCHEMA
    _property(definition, "PlusPartId", str(uuid4()))
    _property(root, "PlusCollections", "[]")


def _value(obj, name):
    if name not in obj.PropertiesList or obj.getTypeIdOfProperty(name) != "App::PropertyString":
        raise ValueError(f"Missing or invalid {name} on {obj.Name}")
    return getattr(obj, name)


def _relative(filename, child):
    if not filename or not child:
        raise ValueError("Save both part files before linking them")
    return Path(os.path.relpath(child, Path(filename).parent)).as_posix()


def _identity(root):
    if root.PlusSchema != contract.SPLIT_SCHEMA or len(root.Definitions) != 1:
        raise ValueError("A split assembly requires independently saved schema 11 parts")
    return contract.PartIdentity(_value(root.Definitions[0], "PlusPartId"), str(root.Document.Uid))


def _imports(root, sources):
    root.Imports = sources
    root.ImportIdentities = json.dumps([str(source.Document.Uid) for source in sources])


def record_placement(root, owner, link, definition):
    """Add direct edges even when a child was already visible via a subassembly."""
    from . import external

    if owner not in root.Definitions or definition.Document == owner.Document:
        raise ValueError("Place an independent external part under the assembly definition")
    source = external._root(definition.Document)
    target = _identity(source)
    if source not in root.Imports:
        # The source is already reachable through another import. Check its
        # saved identity before promoting it to a direct dependency.
        external._saved(source.Document)
        _imports(root, [*root.Imports, source])
    _property(link, "PlusOccurrenceId", str(uuid4()))
    _property(link, "PlusTargetPartId", target.part_id)


def prune_imports(root):
    """After removal retain a source until its final direct occurrence is gone."""
    from . import excluded
    targets = {link.LinkedObject for link in root.Definitions[0].Group
               if link.TypeId == "App::Link"}
    used = {target.Document for target in targets}
    retained = [source for source in root.Imports if source.Document in used]
    if len(retained) != len(root.Imports):
        _imports(root, retained)
    unused = [obj.Name for obj in root.Document.Objects if excluded.placeholder(obj) and obj not in targets]
    for name in unused:
        root.Document.removeObject(name)


def _record_excluded(owner, ref, target_id, dependencies):
    if (ref.target.part_id != target_id or ref.target.part_id == owner.part_id
            or ref.target.document_uid == owner.document_uid
            or dependencies.setdefault(ref.path, ref.target) != ref.target):
        raise ValueError("Invalid excluded component identity")


def validate_live(root, imports):
    from . import excluded
    owner = _identity(root)
    definition = root.Definitions[0]
    if len(root.Group) != 1 or root.Group[0].LinkedObject != definition:
        raise ValueError("Expected one root display link to the local definition")
    filename = root.Document.FileName
    sources = {item.Document for item in imports}
    dependencies = {_relative(filename, item.Document.FileName): _identity(item) for item in imports}
    if len(dependencies) != len(imports):
        raise ValueError("Duplicate direct component path")
    occurrences = []
    for link in definition.Group:
        if link.TypeId != "App::Link":
            continue
        target = link.LinkedObject.Document
        if excluded.placeholder(link.LinkedObject):
            ref = excluded.reference(link.LinkedObject)
            _record_excluded(owner, ref, _value(link, "PlusTargetPartId"), dependencies)
            occurrences.append((_value(link, "PlusOccurrenceId"), ref))
            continue
        if target == root.Document or target not in sources:
            raise ValueError("Every split child needs a direct external import")
        ref = contract.Reference(_relative(filename, target.FileName),
                                 contract.PartIdentity(_value(link, "PlusTargetPartId"), str(target.Uid)))
        occurrences.append((_value(link, "PlusOccurrenceId"), ref))
    contract.split_identity(owner.document_uid, [owner.part_id], occurrences, dependencies)


def _string(obj, name):
    props = obj.findall(f"./Properties/Property[@name='{name}']")
    if len(props) != 1 or props[0].get("type") != "App::PropertyString":
        raise ValueError(f"Missing or invalid {name}")
    values = props[0].findall("String")
    if len(values) != 1:
        raise ValueError(f"Invalid stored {name}")
    return values[0].get("value")


def validate_archive(filename, tree, root, uid, definitions, direct, dormant=None):
    """Check the saved graph before native restore can bind any of its links.

    direct maps the actual XLink file strings to already checked child headers.
    Native target paths, UUIDs and supported modeling references are also
    checked by external.archive_graph. Optional collection text is opaque.
    """
    from . import display as component_display, excluded
    objects = {obj.get("name"): obj for obj in tree.findall("./ObjectData/Object")}
    types = {obj.get("name"): obj.get("type") for obj in tree.findall("./Objects/Object")}

    def group(obj):
        return [node.get("value") for node in obj.findall("./Properties/Property[@name='Group']/LinkList/Link")]

    def linked(name):
        if types.get(name) != "App::Link" or name not in objects:
            raise ValueError("Expected a native component link")
        links = objects[name].findall("./Properties/Property[@name='LinkedObject']/XLink")
        if len(links) != 1:
            raise ValueError("Invalid native component target")
        return links[0]

    if len(definitions) != 1 or types.get(definitions[0]) != "App::Part" or definitions[0] not in objects:
        raise ValueError("A split file must define exactly one local part")
    definition = objects[definitions[0]]
    owner = contract.PartIdentity(_string(definition, "PlusPartId"), uid)
    display = group(root)
    if len(display) != 1 or linked(display[0]).get("file") or linked(display[0]).get("name") != definitions[0]:
        raise ValueError("Expected one root display link to the local definition")
    # Native Save Copy can emit absolute XLinks. Project them into the same
    # owner-relative identity space as live links without rewriting the XML.
    paths = {raw: _relative(filename, filename.parent / raw) for raw in direct}
    dependencies = {}
    for path, child in direct.items():
        if "part_id" not in child:
            raise ValueError("A split assembly cannot reference a legacy component file")
        dependencies[paths[path]] = contract.PartIdentity(child["part_id"], child["uid"])
    occurrences = []
    for name in group(definition):
        if types.get(name) != "App::Link":
            continue
        link = linked(name)
        path = link.get("file")
        if not path:
            key = link.get("name")
            mode = objects[name].find("./Properties/Property[@name='PlusChildPartType']/Integer")
            if (types.get(key) != "App::Part" or key not in objects or group(objects[key])
                    or mode is None or mode.get('value') != str(component_display.TYPES.index('Excluded'))):
                raise ValueError("Invalid local split component target")
            ref = excluded.decode(_string(objects[key], excluded.MARKER))
            _record_excluded(owner, ref, _string(objects[name], "PlusTargetPartId"), dependencies)
            if dormant is not None:
                dormant.add(ref)
            occurrences.append((_string(objects[name], "PlusOccurrenceId"), ref))
            continue
        if path not in direct or link.get("name") not in direct[path]["definitions"]:
            raise ValueError("Missing direct split component reference")
        target = contract.PartIdentity(_string(objects[name], "PlusTargetPartId"), direct[path]["uid"])
        occurrences.append((_string(objects[name], "PlusOccurrenceId"), contract.Reference(paths[path], target)))
    return contract.split_identity(uid, [_string(definition, "PlusPartId")], occurrences, dependencies)


def check_file(root, header):
    """A named file at this path must still own this definition."""
    actual = _identity(root)
    if header["uid"] != actual.document_uid or header.get("part_id") != actual.part_id:
        raise ValueError("Saved split part identity does not match the open document")
