# SPDX-License-Identifier: LGPL-2.1-or-later
"""Versioned native document, definition catalog, and shared component hierarchies.

Legacy conversion is explicitly handled by conversion.py, never by ordinary open.
Native object names qualified by Document.Uid supply persistent identity.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

import FreeCAD as App
from . import file_contract

FORMAT = file_contract.PART_FORMAT
# Ordinary New and self-contained exports still use the multi-part layout.
SCHEMA = 10
SUPPORTED_SCHEMAS = (*range(1, SCHEMA + 1), file_contract.SPLIT_SCHEMA)


@contextmanager
def visibility_transaction(doc, label):
    """An eye click joins a live editor without committing its transaction."""
    if doc.HasPendingTransaction or App.getActiveTransaction():
        yield
        return
    # Visibility can change only the view, creating no document Undo record.
    # In that case commitTransaction/abortTransaction leave the global ID open.
    owned = None
    completed = False
    try:
        with transaction(doc, label):
            owned = App.getActiveTransaction()
            yield
        completed = True
    finally:
        if owned and App.getActiveTransaction() == owned and not doc.HasPendingTransaction:
            App.closeActiveTransaction(not completed, owned[1])


# Only the operation that owns the pending plane may join its Undo record.
_pending_plane = None


def owns_plane_transaction(doc):
    active = App.getActiveTransaction()
    return bool(active and _pending_plane == (doc, active[1]))


_plane_transaction = ContextVar('plane_transaction', default=None)


@contextmanager
def join_plane_transaction(session):
    if session.token is not None and not owns_plane_transaction(session.doc):
        raise ValueError('The pending plane operation has ended.')
    token = _plane_transaction.set(session)
    try:
        yield
    finally:
        _plane_transaction.reset(token)


@contextmanager
def transaction(doc, label, *, check_names=True):
    """Own the transaction unless a plane task explicitly scoped its parent save."""
    session = _plane_transaction.get()
    if session is not None and session.doc != doc:
        raise ValueError('Commit the parent in the component that owns its plane.')
    joined = session is not None and session.token is not None
    if doc.HasPendingTransaction and not joined:
        raise ValueError("Finish the current operation first")
    from . import feature_visibility
    visibility = feature_visibility.before_transaction(doc)
    committed = False
    if not joined:
        doc.openTransaction(label)
    try:
        yield
        if session is not None:
            session.remove_unused()
        validate(doc)
        doc.recompute()
        validate(doc)
        if check_names:
            from . import naming
            naming.validate_for_save(doc, writing=False)
        feature_visibility.save_transaction(visibility)
    except Exception as error:
        from . import diagnostics
        diagnostics.report(error, event='plus_transaction_error', doc=doc, operation=label)
        doc.abortTransaction()
        doc.recompute()
        raise
    else:
        if not joined:
            doc.commitTransaction()
        committed = True
    finally:
        feature_visibility.after_transaction(visibility, committed)


def validate(doc):
    """Validate the complete imported-file DAG and each file's owned graph."""
    from .external import validate_graph
    return validate_graph(doc)


def owned_children(obj):
    """Native ownership only, never general feature dependencies or linked definitions."""
    if obj.TypeId == 'Assembly::AssemblyObject':
        from .constraints import owned_children as constraint_children
        return constraint_children(obj)
    if obj.TypeId == 'Assembly::JointGroup':
        return list(obj.Group)
    if obj.TypeId in ("App::Part", "PartDesign::Body"):
        return [obj.Origin, *obj.Group]
    if obj.TypeId == "App::Origin":
        return list(obj.OriginFeatures)
    if obj.TypeId == "PartDesign::Boolean":
        # Boolean is a native GeoFeatureGroup: its tools move into its ownership.
        return list(obj.Group)
    return []


def owned_path(owner, target, ancestors=()):
    if owner == target:
        return ()
    if owner in ancestors:
        raise ValueError("Cyclic component ownership")
    for child in owned_children(owner):
        found = owned_path(child, target, (*ancestors, owner))
        if found is not None:
            return (child, *found)
    return None


def _validate_local(doc, external_definitions=()):
    """Check ownership separately from imported definition availability."""
    if doc.Partial:
        raise ValueError("A partially loaded component document cannot be edited or saved")
    roots = [o for o in doc.Objects if "PlusFormat" in o.PropertiesList]
    if len(roots) != 1:
        raise ValueError("Expected exactly one component file root")
    root = roots[0]
    if (root.TypeId != "App::Part" or root.PlusFormat != FORMAT
            or getattr(root, "PlusSchema", None) not in SUPPORTED_SCHEMAS):
        raise ValueError("Unsupported component document format or schema")
    if not root.Placement.isSame(App.Placement(), 1e-9):
        raise ValueError("The file coordinate frame must remain fixed")
    definitions = list(root.Definitions)
    instances = list(root.Group)
    if root.PlusSchema < 3 and (len(definitions) > 1 or len(instances) > 1):
        raise ValueError("The current pilot supports at most one definition and occurrence")
    if len(set(definitions)) != len(definitions):
        raise ValueError("Duplicate component identity")
    for definition in definitions:
        if definition.Document != doc or definition.TypeId != "App::Part" or definition == root:
            raise ValueError("Invalid domestic definition")
        if root.PlusSchema < 3 and not definition.Placement.isSame(App.Placement(), 1e-9):
            raise ValueError("Place the occurrence, not the stored definition")
        solvers = []
        for obj in definition.Group:
            if root.PlusSchema >= 10 and (obj.TypeId == 'App::VarSet' or obj.isDerivedFrom('Measure::MeasureBase')):
                continue
            if root.PlusSchema >= 7 and 'InstancePatternFormat' in obj.PropertiesList:
                from .instance_patterns import validate_pattern
                validate_pattern(definition, obj)
                continue
            if root.PlusSchema >= 6 and obj.TypeId == 'Assembly::AssemblyObject':
                from .constraints import validate_solver
                validate_solver(definition, obj)
                solvers.append(obj)
                continue
            if root.PlusSchema >= 3 and obj.TypeId == "App::Link":
                instances.append(obj)
                continue
            if obj.TypeId == "PartDesign::Body":
                continue
            if root.PlusSchema >= 2 and obj.isDerivedFrom("Part::Feature"):
                continue
            if root.PlusSchema >= 8 and obj.isDerivedFrom("Mesh::Feature"):
                continue
            if root.PlusSchema >= 9 and obj.TypeId == 'Image::ImagePlane':
                from .reference_image import structural_check
                structural_check(definition,obj)
                continue
            raise ValueError("Unsupported component modeling content for this schema")
        if len(solvers) > 1:
            raise ValueError('A part can have only one assembly constraint collector')
    from . import excluded
    placeholders = set()
    for instance in instances:
        if (root.PlusSchema == file_contract.SPLIT_SCHEMA and instance.TypeId == 'App::Link'
                and excluded.placeholder(instance.LinkedObject)):
            target = instance.LinkedObject
            if (target.Document != doc or target in [root, *definitions] or target.Group
                    or getattr(instance, 'PlusChildPartType', '') not in ('Empty', 'Excluded')):
                raise ValueError('Invalid unloaded component target')
            placeholders.add(target)
        if (instance.TypeId != "App::Link" or instance.Document != doc
                or instance.LinkedObject not in [*definitions, *external_definitions, *placeholders]
                or (root.PlusSchema < 3 and instance.LinkTransform)
                or instance.LinkCopyOnChange != "Disabled" or instance.ElementCount):
            raise ValueError("Invalid shared component occurrence")
        if instance.Scale != 1 or not instance.ScaleVector.isEqual(App.Vector(1, 1, 1), 1e-9):
            raise ValueError("Scaled component links require a separate migration case")
    from .display import validate_local
    validate_local(root, definitions, instances)
    # Detect cycles across definitions, including unused catalog entries, before
    # native recompute traverses links. Shared DAG branches are visited only once.
    visited, active = set(), set()
    def visit(definition):
        if definition in active:
            raise ValueError("Circular component nesting is not allowed")
        if definition in visited:
            return
        active.add(definition)
        for child in definition.Group:
            if child.TypeId == "App::Link":
                visit(child.LinkedObject)
        active.remove(definition)
        visited.add(definition)
    for definition in definitions:
        visit(definition)
    # Follow ownership only, never general dependency links (which could hide orphans).
    owned = set()
    def collect(obj):
        if obj in owned:
            raise ValueError("Cyclic or multiply owned component content")
        owned.add(obj)
        for child in owned_children(obj):
            collect(child)
    collect(root)
    for definition in [*definitions, *placeholders]:
        collect(definition)
    if owned != set(doc.Objects):
        raise ValueError("Document contains content outside component ownership")
    for obj in owned:
        if 'DerivedGeometryFormat' in obj.PropertiesList:
            if root.PlusSchema < 8: raise ValueError('Derived geometry requires component schema 8')
            from .derived_geometry import structural_check
            structural_check(obj)
    return root


def create_file_root(doc, *, split=False):
    """Create metadata/frame only; conversion must not insert a default Part001."""
    root = doc.addObject("App::Part", "File")
    # FreeCAD makes object labels unique and would silently rename e.g. M5 to M001.
    root.Label = f"{doc.Label} (file)" if split else doc.Label
    root.addProperty("App::PropertyString", "PlusFormat", "Component document")
    root.PlusFormat = FORMAT
    root.addProperty("App::PropertyInteger", "PlusSchema", "Component document")
    root.PlusSchema = SCHEMA
    root.addProperty("App::PropertyLinkList", "Definitions", "Component document")
    from .external import add_properties
    add_properties(root)
    for prop in ("PlusFormat", "PlusSchema", "Definitions", "Placement"):
        root.setEditorMode(prop, 1)
    return root


def show_new_component_frame(definition, *, initial_number=None):
    """Creation-only default; opening/importing/copying never resets saved visibility."""
    from . import part_identity
    part_identity.initialize(definition, initial_number=initial_number)
    if App.GuiUp:
        definition.Origin.Visibility = True
        for feature in definition.Origin.OriginFeatures:
            feature.Visibility = feature.TypeId != "App::Plane"


def new_document(name="Unnamed", *, split=False, initial_number=None):
    """Create a new document. Only explicit split creation writes schema 11."""
    doc = App.newDocument(name)
    doc.UndoMode = 1
    try:
        with transaction(doc, "New component document"):
            root = create_file_root(doc, split=split)
            definition = doc.addObject("App::Part", "Part001")
            show_new_component_frame(definition, initial_number=initial_number)
            root.Definitions = [definition]
            instance = doc.addObject("App::Link", "Part001Instance")
            instance.setLink(definition)
            instance.LinkTransform = False
            root.addObject(instance)
            if split:
                from . import split_storage
                definition.Label = name
                if definition.Label != name:
                    raise ValueError("The native document could not retain the requested part name")
                split_storage.initialize(root, definition)
            if App.GuiUp:
                definition.Visibility = False
                instance.Visibility = True
        if App.GuiUp:
            from . import panel
            panel.show_created_component(doc, definition, (instance,))
        return doc
    except Exception:
        App.closeDocument(doc.Name)
        raise


def history(doc, definition=None):
    """Dependency sequence across Bodies, respecting saved preferred order."""
    root = validate(doc)
    if definition is None:
        return [root.Origin] + [o for o in root.Origin.OriginFeatures if o.TypeId == "App::Plane"]
    from .external import available_definitions
    if definition not in available_definitions(root):
        raise ValueError("Definition does not belong to this file")
    def features(obj):
        if obj.TypeId in ("App::Link", "Assembly::AssemblyObject") or 'InstancePatternFormat' in obj.PropertiesList:
            return  # A child component has its own History.
        if (obj.TypeId == 'PartDesign::FeaturePython' and 'ExtrudeIndex' in obj.PropertiesList
                and getattr(obj, 'ExtrudeSource', None) is not None):
            return  # Linked result bodies share their source Extrude History row.
        if obj.TypeId == "PartDesign::Body":
            for child in obj.Group:
                yield from features(child)
        else:
            if obj.TypeId == "PartDesign::Boolean":
                for tool in owned_children(obj):
                    yield from features(tool)
            yield obj
    nodes = list(dict.fromkeys(feature for obj in definition.Group for feature in features(obj)))
    dependencies = _history_dependencies(definition, nodes)
    # String identities do not add native dependency links. Deleted/reused names
    # cannot acquire a previous object's rank; unmatched new objects append.
    ranks = {key:i for i,key in enumerate(getattr(definition, 'PlusHistoryOrder', []))}
    def priority(obj):return (ranks.get(_history_key(obj),len(ranks)),obj.ID,obj.Name,obj)
    import heapq
    ready = [priority(obj) for obj in nodes if not dependencies[obj]]
    heapq.heapify(ready)
    followers = {obj: [] for obj in nodes}
    for obj, inputs in dependencies.items():
        for source in inputs:
            followers[source].append(obj)
    ordered = []
    while ready:
        _, _, _, obj = heapq.heappop(ready)
        ordered.append(obj)
        for follower in followers[obj]:
            dependencies[follower].remove(obj)
            if not dependencies[follower]:
                heapq.heappush(ready, priority(follower))
    if len(ordered) != len(nodes):
        raise ValueError('Circular feature dependencies prevent sequential History')
    return ordered


def history_rows(doc, definition=None):
    """Return the rows that actually have insertion slots in the History tree."""
    return _displayed_history(history(doc, definition))


def _displayed_history(objects):
    return [obj for obj in objects if not getattr(obj, 'PlusLocalPlane', False)]


def _include_local_planes(definition, ordered, rows):
    """Restore private supports before their first user in the saved native order."""
    pending = set(ordered).difference(rows)
    if not pending:
        return rows
    # The visible graph already follows links through local planes to their
    # public inputs. Keep each private plane once, including nested supports.
    dependencies = _history_dependencies(definition, ordered)
    rank = {obj: i for i, obj in enumerate(ordered)}
    result = []

    def emit(obj):
        for support in sorted(dependencies[obj] & pending, key=rank.get):
            if support in pending:
                pending.remove(support)
                emit(support)
        result.append(obj)

    for obj in rows:
        emit(obj)
    result.extend(obj for obj in ordered if obj in pending)
    return result


def _history_key(obj):
    return f'{obj.Name}:{obj.ID}'


def reorder_history(doc, definition, feature, position):
    """Move one visible feature, clamped between its inputs and consumers."""
    return reorder_history_features(doc, definition, (feature,), position)


_KEEP_HISTORY_GROUPS = object()


def reorder_history_features(doc, definition, features, position, *, destination=_KEEP_HISTORY_GROUPS,
                             whole_groups=()):
    """Apply one History drop. A destination of None places rows outside groups."""
    from . import modeling
    from . import history_groups
    active, _ = modeling._context(doc)
    if active != definition:
        raise ValueError('The edited component changed; drag the features again.')
    if definition.Document.HasPendingTransaction or App.getActiveTransaction():
        raise ValueError('Finish the current operation before reordering History.')
    full_order = history(definition.Document, definition)
    ordered = _displayed_history(full_order)
    selected = set(features)
    existing = history_groups.groups(definition, ordered)
    result, updated, message = history_reorder_plan(
        ordered, selected, position, _history_dependencies(definition, ordered), existing, destination,
        whole_groups=whole_groups)
    if result == ordered and updated == existing:
        return message

    label = 'Move History items' if updated != existing else 'Reorder feature History'
    if whole_groups:
        label = 'Move History group' if len(whole_groups) == 1 else 'Move History groups'
    with transaction(definition.Document, label):
        if result != ordered:
            if 'PlusHistoryOrder' not in definition.PropertiesList:
                definition.addProperty('App::PropertyStringList', 'PlusHistoryOrder', 'History')
                definition.setEditorMode('PlusHistoryOrder', 2)
            expanded = _include_local_planes(definition, full_order, result)
            definition.PlusHistoryOrder = [_history_key(obj) for obj in expanded]
        if updated != existing:
            previous = destination[1] if destination is not _KEEP_HISTORY_GROUPS and destination is not None else ()
            replacement = tuple(obj for obj in result if obj in selected or obj in previous) if previous else ()
            detached = selected.difference(previous) if destination is not _KEEP_HISTORY_GROUPS else ()
            history_groups.store(definition, updated, previous=previous, replacement=replacement, detached=detached)
    return message


def _image_attachment(image, plane):
    """Explain only direct, active image attachments, not unrelated links."""
    if (image.TypeId != 'Image::ImagePlane' or not image.hasExtension('Part::AttachExtension')
            or image.MapMode == 'Deactivated'):
        return ''
    if any(support == plane for support, _ in image.AttachmentSupport):
        return (f'Reference image "{image.Label}" is attached to plane "{plane.Label}". '
                'The plane must come before the image in History.')
    return ''


def history_reorder_plan(ordered, selected, position, dependencies, existing, destination, *, whole_groups=()):
    """Plan the displayed drop without changing the document."""
    if not selected or selected.difference(ordered):
        raise ValueError('Only modeling features can be reordered.')
    if not isinstance(position, int) or not 0 <= position <= len(ordered):
        raise ValueError('Invalid History insertion position.')
    if whole_groups:
        if set(whole_groups).difference(existing) or selected != {obj for _, members in whole_groups for obj in members}:
            raise ValueError('The History groups changed. Select and drag them again.')
        if destination is not None and destination is not _KEEP_HISTORY_GROUPS:
            raise ValueError('Drop whole History groups at a top-level insertion line.')
    edit_membership = not whole_groups and destination is not _KEEP_HISTORY_GROUPS and (
        destination is not None or any(selected.intersection(members) for _, members in existing))
    if edit_membership and destination is not None:
        if destination not in existing:
            raise ValueError('The destination History group changed. Try the drop again.')
        from .measurements import is_measurement
        if any(is_measurement(obj) for obj in selected):
            raise ValueError('Measurements cannot be moved into a History group.')
    moving = [obj for obj in ordered if obj in selected]
    remaining = [obj for obj in ordered if obj not in selected]
    requested = sum(obj not in selected for obj in ordered[:position])
    actual, message = requested, ''
    if len(moving) == 1 and not edit_membership and not whole_groups:
        feature = moving[0]
        inputs = _history_ancestors(dependencies, feature)
        consumers = {obj for obj in remaining if feature in _history_ancestors(dependencies, obj)}
        lower = max((i + 1 for i, obj in enumerate(remaining) if obj in inputs), default=0)
        upper = min((i for i, obj in enumerate(remaining) if obj in consumers), default=len(remaining))
        actual = max(lower, min(requested, upper))
        if actual != requested:
            after = requested > upper
            blocker = remaining[upper if after else lower - 1]
            source, consumer = (feature, blocker) if after else (blocker, feature)
            reason = _image_attachment(consumer, source)
            if not reason:
                reason = f'"{consumer.Label}" depends on "{source.Label}" and must stay after it.'
            relation = 'before' if after else 'after'
            outcome = ('History order is unchanged.' if actual == ordered.index(feature) else
                       f'"{feature.Label}" was placed immediately {relation} "{blocker.Label}".')
            message = f'{reason}\n\n{outcome}'
    result = remaining[:actual] + moving + remaining[actual:]
    positions = {obj: index for index, obj in enumerate(result)}
    for obj, sources in dependencies.items():
        for source in sources:
            if positions[source] > positions[obj]:
                reason = _image_attachment(obj, source)
                if reason:
                    raise ValueError(reason)
                raise ValueError(f'"{obj.Label}" depends on "{source.Label}" and must stay after it.')
    updated = []
    for record in existing:
        name, members = record
        members = set(members)
        if edit_membership:
            members.difference_update(selected)
            if record == destination:
                members.update(selected)
        if members:
            ordered_members = tuple(sorted(members, key=positions.__getitem__))
            if positions[ordered_members[-1]] - positions[ordered_members[0]] + 1 != len(members):
                raise ValueError(f'The drop would split the "{name}" History group.')
            updated.append((name, ordered_members))
    return result, tuple(updated), message


def _history_inputs(definition, nodes, objects):
    """Resolve hidden native inputs to visible producers without crossing components.

    OutList includes native geometry links and expression dependencies. A Body used
    as a result reference means its Tip, not its ownership Group. Coordinate frames
    are implicit predecessors and child component occurrences have their own History.
    """
    visible, found, visited = set(nodes), set(), set()
    pending = list(objects)
    while pending:
        obj = pending.pop()
        if obj is None or obj in visited:
            continue
        visited.add(obj)
        if obj in visible:
            found.add(obj)
        elif obj.TypeId == 'PartDesign::Body' and owned_path(definition, obj) is not None:
            pending.append(obj.Tip)
        elif (obj.TypeId not in ('App::Part', 'App::Link', 'App::Origin')
              and owned_path(definition, obj) is not None):
            pending.extend(obj.OutList)
    return found


def _history_dependencies(definition, nodes):
    return {obj: _history_inputs(definition, nodes, obj.OutList) for obj in nodes}


def _history_ancestors(dependencies, obj):
    found, pending = set(), list(dependencies[obj])
    while pending:
        source = pending.pop()
        if source not in found:
            found.add(source)
            pending.extend(dependencies[source])
    return found


def require_predecessors(definition, consumer, inputs):
    """Reject a new forward reference before an editor mutates native links.

    A new operation validates with its component as consumer and is appended after
    its inputs. Existing operations use their current dependency-correct History
    position, including repaired legacy order, rather than changing that position
    to accommodate a newly selected later input.
    """
    # Native command-start admission passes the Body before a feature exists.
    if consumer is None or consumer == definition or consumer.TypeId == 'PartDesign::Body':
        return
    ordered = history(definition.Document, definition)
    if consumer not in ordered:
        raise ValueError('The edited feature is no longer in component History')
    position = {obj: index for index, obj in enumerate(ordered)}
    objects = [obj.getSubObject(sub, 1) if sub else obj for obj, sub in inputs]
    for source in _history_inputs(definition, ordered, objects):
        if position[source] >= position[consumer]:
            raise ValueError(f'"{source.Label}" must precede "{consumer.Label}" in History; '
                             'Reorder History to put the input before this feature, then try again.')


def inspect_archive(filename):
    """Preflight the complete dependency graph before native restoration."""
    from .external import archive_graph
    archive_graph(filename)
    return Path(filename).resolve()


def check_open_paths(paths, *, closing=()):
    """Different revisions may share UUIDs; open filenames must remain unique."""
    by_name = {}
    for doc in App.listDocuments().values():
        if doc.FileName:
            saved = Path(doc.FileName).resolve()
            if saved not in closing:
                by_name[saved.name.casefold()] = saved
    for filename in paths:
        path = Path(filename).resolve()
        previous = by_name.get(path.name.casefold())
        if previous is not None and previous != path:
            raise ValueError(f'A file named "{path.name}" is already open from {previous}. '
                             'Close it before opening another file with the same name.')
        by_name[path.name.casefold()] = path


def check_open_graph(graph):
    check_open_paths(graph)
    for existing in App.listDocuments().values():
        path = Path(existing.FileName).resolve() if existing.FileName else None
        if path in graph and str(existing.Uid) != graph[path]['uid']:
            raise ValueError('An open document conflicts with the saved file identity: ' + str(path))
        if path in graph:
            from . import external, split_storage
            root = external._root(existing)
            if root.PlusSchema == file_contract.SPLIT_SCHEMA or "part_id" in graph[path]:
                split_storage.check_file(root, graph[path])


def reference_document(uid, preferred=None):
    """Resolve document-local metadata without selecting another open revision."""
    if preferred is not None and str(preferred.Uid) == uid:
        return preferred
    matches = [doc for doc in App.listDocuments().values() if str(doc.Uid) == uid]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        raise ValueError('Select the document that owns this variable or measurement.')
    return None


def refresh_restored(doc, existing):
    """Rebuild external results only after the complete graph passes validation."""
    root = validate(doc)
    if root.PlusSchema != file_contract.SPLIT_SCHEMA:
        return
    from . import derived_geometry, external, naming, sketch_placement

    # Native XLink time stamps have one-second resolution. A child saved
    # independently in the same second can leave a perfectly valid but
    # obsolete cached clone, including downstream meshes, in its parent.
    clean = []
    for part in external.available_definitions(root):
        owner = part.Document
        if owner.Name in existing:
            continue
        if App.GuiUp:
            import FreeCADGui as Gui
            view = Gui.getDocument(owner.Name)
            if view and not view.Modified:
                clean.append(view)
        naming.sync_title(external._root(owner))
        for obj in owner.Objects:
            if App.GuiUp and obj.TypeId == 'Sketcher::SketchObject':
                sketch_placement.protect_placement(obj)
            if (derived_geometry.is_derived(obj) and
                    ((obj.SourceObject is not None and obj.SourceObject.Document != owner)
                     or (derived_geometry.united(obj) and any(
                         link and link.LinkedObject and link.LinkedObject.Document != owner
                         for link, _ in derived_geometry.saved_refs(obj)[1:]))
                     or derived_geometry.needs_body_repair(obj))):
                obj.touch()
    if doc.mustExecute():
        doc.recompute()
    # Restoring a display title can mark a view modified even when no
    # geometry needed recomputing. Only restore previously clean new views.
    # Existing documents and native link repairs keep their own dirty state.
    for view in clean:
        view.Modified = False


def open_document(filename, *, hidden=False, expected=None):
    from .external import archive_graph
    graph = archive_graph(filename)
    path = Path(filename).resolve()
    if expected is not None:
        header = graph[path]
        if ("part_id" not in header or
                file_contract.PartIdentity(header["part_id"], header["uid"]) != expected):
            raise ValueError("Part identity changed while opening")
    before = set(App.listDocuments())
    # Native XLinks resolve by file path. UUID equality alone does not make two
    # independently opened revisions the same document.
    check_open_graph(graph)
    previous = App.ActiveDocument
    try:
        for existing in App.listDocuments().values():
            if existing.FileName and Path(existing.FileName).resolve() == path:
                validate(existing)
                return existing
        doc = App.openDocument(str(path), hidden=hidden)
        refresh_restored(doc, before)
        if expected is not None:
            from . import split_storage
            if split_storage._identity(validate(doc)) != expected:
                raise ValueError("Part identity changed while opening")
        if App.GuiUp and not hidden:
            from . import editing
            editing.initialize_document(doc)
        if hidden and previous and previous.Name in App.listDocuments():
            App.setActiveDocument(previous.Name)
        return doc
    except Exception:
        for name in set(App.listDocuments()) - before:
            App.closeDocument(name)
        if previous and previous.Name in App.listDocuments():
            App.setActiveDocument(previous.Name)
        raise


def save_document(doc, filename=None, *, label=None):
    """Save the native archive at the exact path without changing CheckExtension.

    Native save() provides temporary-file replacement and backups. This helper
    additionally validates the component graph and guards referenced-file moves.
    Native Save As also recognizes the document's Plus format.
    """
    root = validate(doc)
    if doc.HasPendingTransaction:
        raise ValueError("Finish the current operation before saving")
    from . import naming
    naming.validate_for_save(doc, writing=False)
    path = Path(filename or doc.FileName)
    if path.suffix.lower() != ".cadprt":
        raise ValueError("Choose a .cadprt filename")
    path = path.resolve()
    if doc.InList and doc.FileName and path != Path(doc.FileName).resolve():
        raise ValueError("A referenced defining file cannot change location during Save")
    from .external import check_saved_targets
    check_saved_targets(root)
    prefs = App.ParamGet("User parameter:BaseApp/Preferences/Document")
    if not prefs.GetBool("BackupPolicy", True):
        raise ValueError("Enable native safe-save BackupPolicy before saving a component file")
    if path.exists():
        from .file_recovery import pending
        from .external import archive_graph
        previous = archive_graph(path, pending(doc))[path]
        if root.PlusSchema == file_contract.SPLIT_SCHEMA or "part_id" in previous:
            from . import split_storage
            split_storage.check_file(root, previous)
    gui_doc = None
    if App.GuiUp:
        import FreeCADGui as Gui
        gui_doc = Gui.getDocument(doc.Name)
        from . import editing
        editing.remember_active_part(doc)
    old_filename, old_label = doc.FileName, root.Label
    try:
        doc.FileName = str(path)
        title = label if label is not None else path.stem
        root.Label = f"{title} (file)" if root.PlusSchema == file_contract.SPLIT_SCHEMA else title
        doc.recompute()
        if root.PlusSchema == file_contract.SPLIT_SCHEMA:
            from .physical_material import update_summary
            update_summary(root.Definitions[0])
            doc.recompute()
        doc.save()
        inspect_archive(path)
    except Exception:
        doc.FileName, root.Label = old_filename, old_label
        if gui_doc:
            gui_doc.Modified = True
        raise
    if gui_doc:
        gui_doc.Modified = False
    return path
