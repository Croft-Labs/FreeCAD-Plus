# SPDX-License-Identifier: LGPL-2.1-or-later
"""Imported catalogs and independent copies using native cross-document links.

No dialogs, implicit saves or label-based reference recovery. All entry points are
opt-in services for the later component panel.
"""
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

import FreeCAD as App
from . import document, file_contract, split_storage


def add_properties(root):
    root.addProperty("App::PropertyXLinkList", "Imports", "Component document")
    root.addProperty("App::PropertyString", "ImportIdentities", "Component document")
    root.ImportIdentities = "[]"
    root.setEditorMode("Imports", 1)
    root.setEditorMode("ImportIdentities", 1)


def upgrade(doc):
    """Explicit undoable extension; opening old files does not migrate them."""
    root = document.validate(doc)
    if root.PlusSchema < 4:
        with document.transaction(doc, "Enable external component definitions"):
            if "Imports" not in root.PropertiesList:
                add_properties(root)
            root.PlusSchema = 4
    return root


def _root(doc):
    roots = [o for o in doc.Objects if "PlusFormat" in o.PropertiesList]
    if (len(roots) != 1 or roots[0].TypeId != "App::Part"
            or roots[0].PlusFormat != document.FORMAT
            or roots[0].PlusSchema not in document.SUPPORTED_SCHEMAS):
        raise ValueError("Unsupported component document format or schema")
    return roots[0]


def _imports(root):
    if root.PlusSchema < 4:
        if getattr(root, "Imports", []):
            raise ValueError("External definitions require explicit upgrade to schema 4")
        return []
    if ("Imports" not in root.PropertiesList or "ImportIdentities" not in root.PropertiesList
            or root.getTypeIdOfProperty("Imports") != "App::PropertyXLinkList"):
        raise ValueError("Missing external catalog metadata")
    imported = list(root.Imports)
    identities = json.loads(root.ImportIdentities)
    if (identities != [str(o.Document.Uid) for o in imported]
            or len(set(imported)) != len(imported)):
        raise ValueError("Missing or mismatched imported file identity")
    return imported


def available_definitions(root):
    """Caller validates first; nested file catalogs retain defining-file ownership."""
    result, seen = [], set()
    def visit(current):
        if current in seen:
            return
        seen.add(current)
        result.extend(current.Definitions)
        for imported in _imports(current):
            visit(imported)
    visit(root)
    return result


def validate_graph(doc):
    active, done = set(), {}
    def visit(current):
        if current in active:
            raise ValueError("Circular file imports are not allowed")
        if current in done:
            return done[current]
        root = _root(current)
        active.add(current)
        imports = _imports(root)
        external = []
        for imported in imports:
            target = visit(imported.Document)
            if target != imported:
                raise ValueError("Imported catalog must target the defining file root")
            external.extend(available_definitions(target))
        document._validate_local(current, external)
        if root.PlusSchema == file_contract.SPLIT_SCHEMA:
            split_storage.validate_live(root, imports)
        # External dependencies are catalog entries or placed definition links,
        # never unpromoted cross-file modeling inputs.
        for obj in current.Objects:
            allowed = imports if obj == root else ([obj.LinkedObject] if obj.TypeId == "App::Link" else [])
            if 'DerivedGeometryFormat' in obj.PropertiesList:
                from .derived_geometry import external_source
                allowed = external_source(obj)
            if any(target.Document != current and target not in allowed for target in obj.OutList):
                raise ValueError("Unsupported cross-file modeling reference")
        active.remove(current)
        done[current] = root
        return root
    return visit(doc)


def catalog(doc):
    """Nested projection: domestic definitions first; imports never place geometry."""
    root = document.validate(doc)
    def project(current):
        return {"document": current.Document, "definitions": tuple(current.Definitions),
                "imports": tuple(project(child) for child in _imports(current))}
    return project(root)


def qualified_label(definition, viewing_doc):
    if definition not in available_definitions(document.validate(viewing_doc)):
        raise ValueError("Definition is not available in this file")
    from .part_identity import name
    if definition.Document == viewing_doc:
        return name(definition)
    return f"{name(definition)} ({Path(definition.Document.FileName).stem})"


def _saved(doc):
    if not doc.FileName or not Path(doc.FileName).is_file():
        raise ValueError("Save both defining files as .cadprt before importing")
    from .file_recovery import pending
    graph = archive_graph(doc.FileName, pending(doc))
    header = graph[Path(doc.FileName).resolve()]
    if header["uid"] != str(doc.Uid):
        raise ValueError("Saved file identity does not match the open document")
    root = _root(doc)
    if root.PlusSchema == file_contract.SPLIT_SCHEMA or "part_id" in header:
        split_storage.check_file(root, header)
    return graph


def prepare_import(doc, source):
    """Validate a saved catalog dependency before its caller starts a transaction."""
    from .assembly_bundle import session_for
    if session_for(doc) is not session_for(source):
        raise ValueError("Component links cannot cross an open .cadassy bundle boundary")
    root, target = document.validate(doc), document.validate(source)
    if root.PlusSchema == file_contract.SPLIT_SCHEMA and target.PlusSchema != root.PlusSchema:
        raise ValueError("A split assembly requires independently saved schema 11 parts")
    if root.PlusSchema < 4:
        raise ValueError("External definitions require explicit upgrade to schema 4")
    try:
        _saved(doc)
        _saved(source)
    except (OSError, zipfile.BadZipFile, ET.ParseError, KeyError) as error:
        raise ValueError('Cannot import component file: ' + str(error)) from error
    todo, seen = [target], set()
    while todo:
        current = todo.pop()
        if current.Document == doc:
            raise ValueError("Circular file imports are not allowed")
        if current in seen:
            continue
        seen.add(current)
        todo.extend(_imports(current))
    from . import naming
    naming.check_imports(doc, [target])
    return root, target


def import_file(doc, source):
    """Register a saved source document's complete catalog, without placements."""
    root, target = prepare_import(doc, source)
    if target in _imports(root):
        return target
    if root.PlusSchema == file_contract.SPLIT_SCHEMA:
        raise ValueError("Use Add Component to place a part in a split assembly")
    with document.transaction(doc, "Import component catalog"):
        root.Imports = [*root.Imports, target]
        root.ImportIdentities = json.dumps([str(o.Document.Uid) for o in root.Imports])
    return target


def import_path(doc, filename):
    """Load a catalog without a new view; failure preserves already-open documents."""
    document.validate(doc)
    before = set(App.listDocuments())
    try:
        _saved(doc)
        source = document.open_document(filename, hidden=True)
        return import_file(doc, source)
    except Exception as error:
        for name in set(App.listDocuments()) - before:
            App.closeDocument(name)
        if isinstance(error, (OSError, zipfile.BadZipFile, ET.ParseError, KeyError)):
            raise ValueError("Cannot import component file: " + str(error)) from error
        raise


def open_catalog(doc, filename):
    """Open and preflight a picker source without importing or placing anything."""
    before = set(App.listDocuments())
    try:
        _saved(doc)
        source = document.open_document(filename, hidden=True)
        prepare_import(doc, source)
        return source
    except Exception as error:
        for name in set(App.listDocuments()) - before:
            App.closeDocument(name)
        if isinstance(error, (OSError, zipfile.BadZipFile, ET.ParseError, KeyError)):
            raise ValueError('Cannot open component file: ' + str(error)) from error
        raise


def save_definition(definition):
    """Save the owning file, not whichever assembly tab supplied Edit context."""
    owner = definition.Document
    if definition not in document.validate(owner).Definitions:
        raise ValueError("Expected a defining-file component")
    return document.save_document(owner)


class MissingReference(ValueError):
    def __init__(self, path, uid=None, names=()):
        self.path=Path(path).resolve();self.uid=uid;self.names=tuple(names)
        super().__init__(f'Missing defining file: {self.path}. Locate the file or search folders.')


def archive_graph(filename, replacements=None, *, include_excluded=False, within=None):
    """Read native XLink paths and UUIDs before any FreeCAD restore can run.

    Missing/replaced/unsupported dependencies fail without opening documents.
    An explicit replacement map is used by identity-checked relocation; searching
    and user decisions remain outside this read-only graph validator.
    """
    active, done, archives = set(), {}, {}
    physical = {}
    replacements={Path(a).resolve():Path(b).resolve() for a,b in (replacements or {}).items()}
    boundary = Path(within).resolve() if within is not None else None
    def relocated(path):
        path=Path(path).resolve()
        target=replacements.get(path,path)
        if boundary is not None and not target.is_relative_to(boundary):
            raise ValueError("An assembly link points outside its bundle")
        return target
    def owned_routes(tree, definition):
        objects = {o.get('name'): o for o in tree.findall('./ObjectData/Object')}
        types = {o.get('name'): o.get('type') for o in tree.findall('./Objects/Object')}
        routes = {}
        def walk(name, route):
            if name in routes: return
            routes[name] = route
            obj = objects.get(name)
            if obj is None or types.get(name) not in ('App::Part','PartDesign::Body','App::Origin','PartDesign::Boolean'): return
            for prop_name in ('Group', 'Origin', 'OriginFeatures'):
                prop = obj.find("./Properties/Property[@name='"+prop_name+"']")
                if prop is None: continue
                for link in prop.findall('.//Link'):
                    child = link.get('value')
                    if child: walk(child, route+[child])
        walk(definition, [])
        return routes
    def promoted_source(path, tree, obj, property_node, link, target_path, schema):
        # Validate the same explicit direct-child association before native restore.
        if schema < 8 or property_node.get('name') != 'SourceObject' or property_node.get('type') != 'App::PropertyXLink': return False
        def value(name, tag='String'):
            node = obj.find("./Properties/Property[@name='"+name+"']/"+tag)
            return node.get('value') if node is not None else None
        from .derived_geometry import MARKER, UNITE_MARKER
        if value('DerivedGeometryFormat') not in (MARKER, UNITE_MARKER) or value('DerivedOperation') != 'Clone': return False
        source = obj.find("./Properties/Property[@name='Source'][@type='App::PropertyLinkSubGlobal']/LinkSub")
        if source is None or len(source.findall('Sub')) != 1: return False
        occurrence = tree.find("./ObjectData/Object[@name='"+source.get('value','')+"']")
        if occurrence is None: return False
        occurrence_target = occurrence.find("./Properties/Property[@name='LinkedObject']/XLink")
        if occurrence_target is None: return False
        if relocated(path.parent / occurrence_target.get('file','')) != target_path: return False
        target_name = link.get('name')
        route = owned_routes(archives[target_path], occurrence_target.get('name')).get(target_name)
        saved = source.find('Sub').get('value', '')
        if not route:
            # A new revision can remove a promoted body. Only a missing
            # object on the recorded direct child is eligible for repair.
            # Existing unrelated targets must still fail preflight.
            if (schema != file_contract.SPLIT_SCHEMA or value('GeometryKind') != 'body'
                    or not target_name or not saved.endswith('.') or saved[:-1].split('.')[-1] != target_name
                    or any(o.get('name') == target_name for o in archives[target_path].findall('./Objects/Object'))):
                return False
        elif saved != ''.join(n+'.' for n in route):
            return False
        definitions = tree.findall("./ObjectData/Object/Properties/Property[@name='Definitions']/LinkList/Link")
        for definition in definitions:
            routes = owned_routes(tree, definition.get('value'))
            if obj.get('name') in routes and routes.get(occurrence.get('name')) == [occurrence.get('name')]: return True
        return False
    def visit(filename, expected_uid=None, names=()):
        path = relocated(filename)
        if path in active:
            raise ValueError("Circular file imports are not allowed")
        if path in done:
            return done[path]
        if path.suffix.lower() != ".cadprt":
            raise ValueError("Component documents require an exact .cadprt filename")
        if not path.is_file():
            raise MissingReference(filename,expected_uid,names)
        with zipfile.ZipFile(path) as archive:
            tree = ET.fromstring(archive.read("Document.xml"))
        archives[path] = tree
        roots = [o for o in tree.findall("./ObjectData/Object")
                 if o.find("./Properties/Property[@name='PlusFormat']") is not None]
        if len(roots) != 1:
            raise ValueError("Not a versioned component document; conversion is required")
        root = roots[0]
        def prop(name, tag):
            return root.find(f"./Properties/Property[@name='{name}']/{tag}")
        marker, schema = prop("PlusFormat", "String"), prop("PlusSchema", "Integer")
        if (marker is None or marker.get("value") != document.FORMAT or schema is None
                or schema.get("value") not in {str(v) for v in document.SUPPORTED_SCHEMAS}):
            raise ValueError("Unsupported component schema; the source was not changed")
        uid_node = tree.find("./Properties/Property[@name='Uid']/Uuid")
        if uid_node is None:
            raise ValueError("Missing defining-file identity")
        uid = uid_node.get("value")
        active.add(path)
        imports = root.findall("./Properties/Property[@name='Imports']/XLinkSubList/XLink")
        if int(schema.get("value")) < 4 and imports:
            raise ValueError("External definitions require schema 4")
        recorded = prop("ImportIdentities", "String")
        ids = json.loads(recorded.get("value")) if recorded is not None else []
        if int(schema.get("value")) >= 4 and recorded is None:
            raise ValueError("Missing external catalog metadata")
        if len(ids) != len(imports) or len({link.get('file') for link in imports}) != len(imports):
            raise ValueError("Missing or mismatched imported file identity")
        allowed = set()
        direct = {}
        for link, expected in zip(imports, ids):
            original = (path.parent / link.get("file", "")).resolve()
            child = relocated(original)
            required = [node.get('name') for node in tree.findall('.//XLink')
                        if node.get('file') and relocated(path.parent/node.get('file'))==child]
            info = visit(original, expected, required)
            if info["uid"] != expected or info["root"] != link.get("name"):
                raise ValueError(f"Imported file identity mismatch: {child}")
            direct[link.get("file")] = info
            allowed.update([child, *info["dependencies"]])
        # Check every native external XLink, including instance targets, against
        # the declared catalog. A missing definition never falls back to a label.
        for obj in tree.findall("./ObjectData/Object"):
            for property_node in obj.findall("./Properties/Property"):
                for link in property_node.findall(".//XLink"):
                    if not link.get("file"):
                        continue
                    target_path = relocated(path.parent / link.get("file"))
                    if target_path not in allowed:
                        raise ValueError("External reference is outside the defining-file catalog")
                    target = done[target_path]
                    is_catalog = obj == root and property_node.get("name") == "Imports"
                    if promoted_source(path, tree, obj, property_node, link, target_path, int(schema.get('value'))):
                        continue
                    valid_names = [target["root"]] if is_catalog else target["definitions"]
                    if (not is_catalog and property_node.get("name") != "LinkedObject"
                            or link.get("name") not in valid_names):
                        raise ValueError("Missing or unsupported external definition target")
        definitions = [link.get("value") for link in root.findall(
            "./Properties/Property[@name='Definitions']/LinkList/Link")]
        info = {"uid": uid, "root": root.get("name"), "definitions": definitions,
                "dependencies": allowed}
        if int(schema.get("value")) == file_contract.SPLIT_SCHEMA:
            if len({relocated(path.parent / key) for key in direct}) != len(direct):
                raise ValueError("Duplicate direct component path")
            dormant = set()
            identity = split_storage.validate_archive(path, tree, root, uid, definitions, direct, dormant)
            # PLM checks the physical BOM from headers only. Never authorize
            # native XLinks to a source solely because it has a dormant record.
            if include_excluded:
                children = {relocated(path.parent / name) for name in direct}
                for ref in dormant:
                    child = visit(path.parent / ref.path, ref.target.document_uid)
                    if (child.get('part_id'), child['uid']) != (ref.target.part_id, ref.target.document_uid):
                        raise ValueError('Empty component identity mismatch')
                    children.add(relocated(path.parent / ref.path))
                physical[path] = children.union(*(physical[p] for p in children))
            info["part_id"] = identity.part_id
            # Read display fields alongside the already validated graph. Browsing
            # a collection must not create a document or register a part number.
            obj = next(o for o in tree.findall("./ObjectData/Object")
                       if o.get("name") == definitions[0])
            props = {p.get("name"): p for p in obj.findall("./Properties/Property")}
            def field(key):
                value = props[key].find("String") if key in props else None
                return value.get("value", "") if value is not None else ""
            name = field("Label")
            if "Meta" in props:
                for item in props["Meta"].iter():
                    if item.get("key") == "PlusPartName":
                        name = item.get("value", name)
            info["display"] = field("Id").strip(), name
        active.remove(path)
        done[path] = info
        return info
    visit(filename)
    # Preserve the native-only allowlist throughout preflight. Check-in
    # also needs every dormant descendant for its final digest checks.
    for path, dependencies in physical.items():
        done[path]["dependencies"] = dependencies
    return done


def check_saved_targets(root):
    """Saving an importer cannot serialize an unsaved source definition silently."""
    definitions = available_definitions(root)
    graphs = {}
    saved_paths = set()
    for imported in _imports(root):
        source = imported.Document
        graph = _saved(source)
        saved_paths.update(graph)
        graphs[source] = graph[Path(source.FileName).resolve()]
    for obj in root.Document.Objects:
        if obj.TypeId != "App::Link" or obj.LinkedObject.Document == root.Document:
            continue
        target = obj.LinkedObject
        source = target.Document
        if Path(source.FileName).resolve() not in saved_paths:
            raise ValueError("Save the changed import catalog in its defining file first")
        if source not in graphs:
            graphs[source] = _saved(source)[Path(source.FileName).resolve()]
        if target not in definitions or target.Name not in graphs[source]["definitions"]:
            raise ValueError("Save the new definition in its defining file before saving this assembly")


def copy_definition(source, destination, label, *, placements_to_replace, child_labels=None):
    """Copy an independent native graph; replacement selection is always explicit.

    The future UI must obtain that selection from the owner. An empty tuple keeps
    every original placement. Nested definition labels must be unique in the target.
    Native deep-copy remaps internal features, expressions and shared child links.
    """
    root = document.validate(destination)
    if root.PlusSchema < 3:
        raise ValueError("Independent copies require hierarchy schema 3 or later")
    if source not in document.validate(source.Document).Definitions:
        raise ValueError("Expected a component definition")
    definitions, seen = [], set()
    def collect(current):
        if current in seen:
            return
        seen.add(current)
        definitions.append(current)
        for child in current.Group:
            if child.TypeId == "App::Link":
                collect(child.LinkedObject)
    collect(source)
    names = [label] + [(child_labels or {}).get(d, d.Label) for d in definitions[1:]]
    if any(not value.strip() for value in names):
        raise ValueError("Enter a part name.")
    replacements = tuple(placements_to_replace)
    owners = [root, *root.Definitions]
    for instance in replacements:
        if (instance.Document != destination or instance.TypeId != "App::Link"
                or instance.LinkedObject != source or not any(instance in o.Group for o in owners)):
            raise ValueError("Replacement placements must belong to the destination and target the source")
    before = set(destination.Objects)
    with document.transaction(destination, "Copy independent component definition"):
        copies = destination.copyObject(definitions, True)
        if len(copies) != len(definitions):
            raise ValueError("Native copy did not return the complete definition graph")
        created = set(destination.Objects) - before
        if any(target not in created for obj in created for target in obj.OutList):
            raise ValueError("Native copy retained a source dependency; copy was rolled back")
        from . import part_identity
        for copied, name in zip(copies, names):
            part_identity.initialize(copied, independent=True)
            part_identity.set_name(copied, name)
            if App.GuiUp:
                copied.Visibility = False
        if any(any(name in obj.PropertiesList for name in ('PlusSelfPartType','PlusSelfShown','PlusChildPartType')) for obj in created):
            from .display import enable
            enable(root)
        root.Definitions = [*root.Definitions, *copies]
        for instance in replacements:
            placement, transform = instance.LinkPlacement, instance.LinkTransform
            instance.setLink(copies[0])
            instance.LinkTransform = transform
            instance.LinkPlacement = placement
    return copies[0]
