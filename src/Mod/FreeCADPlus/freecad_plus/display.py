# SPDX-License-Identifier: LGPL-2.1-or-later
"""Saved component display choices; resolution is read-only and view-independent.

Path resolution drives per-view filtering; it never grants reference eligibility.
"""
from . import document

TYPES = ('Full Component', 'Bodies Only', 'Reference', 'Empty')
# The stored ordinal (3) remains stable for the split-file reader.
LEGACY_TYPES = TYPES[:-1] + ('Excluded',)


def canonical(kind):
    return 'Empty' if kind == 'Excluded' else kind


SELF = ('PlusSelfPartType', 'PlusSelfShown')
CHILD = ('PlusChildPartType', 'PlusChildShown')


def _names(obj):
    return CHILD if obj.TypeId == 'App::Link' else SELF


def state(obj):
    """Missing optional metadata has defaults; never migrate merely by reading."""
    part, shown = _names(obj)
    # Legacy self types never override an occurrence. Retain the separate eye.
    kind = canonical(getattr(obj, part, 'Bodies Only')) if obj.TypeId == 'App::Link' else 'Full Component'
    return kind, bool(getattr(obj, shown, True))


def validate_local(root, definitions, instances):
    for obj in [*definitions, *instances]:
        names = _names(obj)
        present = [name in obj.PropertiesList for name in names]
        if not any(present): continue
        if names == SELF and present == [False, True]:
            if root.PlusSchema < 5 or obj.getTypeIdOfProperty(names[1]) != 'App::PropertyBool':
                raise ValueError('Invalid component visibility metadata')
            continue
        if root.PlusSchema < 5 or not all(present):
            raise ValueError('Incomplete or unsupported component display metadata')
        if (obj.getTypeIdOfProperty(names[0]) != 'App::PropertyEnumeration' or
                obj.getTypeIdOfProperty(names[1]) != 'App::PropertyBool' or
                tuple(obj.getEnumerationsOfProperty(names[0])) not in (TYPES, LEGACY_TYPES)
                or canonical(getattr(obj, names[0])) not in TYPES):
            raise ValueError('Invalid component display metadata')


def write_state(obj, value, *, targets=None, detach=True):
    """Internal helper; caller owns one defining-file transaction and schema upgrade."""
    part_type, shown = value
    part_type = canonical(part_type)
    if part_type not in TYPES or type(shown) is not bool:
        raise ValueError('Choose a valid Part Type and Shown/Hidden state')
    part, visibility = _names(obj)
    if obj.TypeId != 'App::Link':
        if part_type != 'Full Component':
            raise ValueError('Only a direct child can have a Part Type')
        if visibility not in obj.PropertiesList:
            obj.addProperty('App::PropertyBool', visibility, 'Component display')
            obj.setEditorMode(visibility, 2)
            obj.setPropertyStatus(visibility, 'NoRecompute')
        setattr(obj, visibility, shown)
        return
    if part not in obj.PropertiesList:
        obj.addProperty('App::PropertyEnumeration', part, 'Component display')
        setattr(obj, part, list(TYPES))
        obj.addProperty('App::PropertyBool', visibility, 'Component display')
        for name in (part, visibility):
            obj.setEditorMode(name, 2)
            obj.setPropertyStatus(name, 'NoRecompute')
    # Keep the old enumeration on existing links for Undo and file compatibility.
    setattr(obj, part, obj.getEnumerationsOfProperty(part)[TYPES.index(part_type)])
    setattr(obj, visibility, shown)
    if detach and part_type == 'Empty' and obj.TypeId == 'App::Link' and obj.LinkedObject.Document != obj.Document:
        from . import excluded, external, file_contract
        root = external._root(obj.Document)
        if root.PlusSchema == file_contract.SPLIT_SCHEMA:
            excluded.detach(root, obj, targets if targets is not None else {})


def enable(root):
    if root.PlusSchema < 4:
        from .external import add_properties
        if 'Imports' not in root.PropertiesList: add_properties(root)
    root.PlusSchema = max(root.PlusSchema, 5)


def prepare_state(owner, child=None, *, part_type=None, shown=None):
    """Validate a setting before a single or grouped atomic update."""
    root = document.validate(owner.Document)
    if owner not in [root, *root.Definitions] or (child is None and owner == root):
        raise ValueError('Choose a component or a direct child of the active context')
    if child is not None and (child.TypeId != 'App::Link' or child not in owner.Group):
        raise ValueError('Only a direct child belongs to this component setting')
    obj = child if child is not None else owner
    if part_type is not None and child is None:
        raise ValueError('Only a direct child can have a Part Type')
    part_type = canonical(part_type)
    guard_active(child, part_type)
    old_type, old_shown = state(obj)
    value = (old_type if part_type is None else part_type, old_shown if shown is None else shown)
    if value[0] not in TYPES or type(value[1]) is not bool:
        raise ValueError('Choose a valid Part Type and Shown/Hidden state')
    if shown is True and value[0] == 'Empty':
        raise ValueError('Change Part Type before showing an Empty component')
    for name in _names(obj):
        if name in obj.PropertiesList and any(flag in obj.getPropertyStatus(name) for flag in ('ReadOnly','Immutable')):
            raise ValueError('This component display setting is read-only')
        if any(prop == name for prop, expression in obj.ExpressionEngine):
            raise ValueError('This component display setting is expression-driven')
    return root, obj, value


def guard_active(link, part_type):
    """Keep an in-use edit path intact, including an unplaced assembly."""
    if part_type != 'Empty':
        return
    import FreeCAD as App
    if not App.GuiUp:
        return
    import FreeCADGui as Gui
    from . import editing, isolation
    gui = Gui.activeDocument()
    if not gui:
        return
    view = gui.activeView()
    session = isolation.current(view)
    if session:
        path = tuple(isolation._resolve(ref) for ref in session.edit_path)
    else:
        try:
            _, path = editing.context_path(gui.Document, allow_native=True)
        except ValueError:
            return
    if link in path:
        raise ValueError('Activate the parent before setting this component to Empty.')


def set_state(owner, child=None, *, part_type=None, shown=None):
    """Store a visibility or a direct-child choice in the parent's defining file, atomically."""
    root, obj, value = prepare_state(owner, child, part_type=part_type, shown=shown)
    part_type = canonical(part_type)
    if value == state(obj):
        from . import file_contract
        if not (part_type == 'Empty' and child is not None and root.PlusSchema == file_contract.SPLIT_SCHEMA
                and child.LinkedObject.Document != owner.Document):
            return False
    # Visibility is usable inside native tasks; changing Part Type still requires
    # the normal, independent modeling transaction.
    if part_type is None:
        with document.visibility_transaction(owner.Document, 'Change component display setting'):
            enable(root); write_state(obj, value, detach=False)
    else:
        from . import excluded
        excluded.apply([(root, obj, value)], 'Change component display setting')
    return True


def resolved(obj, *, direct=True):
    """Only the direct owner can see a Reference child."""
    part_type, shown = state(obj)
    # Reference remains loaded even where its geometry is suppressed.
    return part_type, shown and part_type != 'Empty' and (direct or part_type != 'Reference')


def hidden_paths(doc, active=None, active_path=(), *, protected_path=()):
    """Resolve explicit Hidden/Empty and nested Reference for placed occurrences.

    Bodies Only hides construction/history content through the same native paths.
    Edit may override Part Type, but explicit Hidden always gates the whole branch.
    protected_path is the legacy keyword for the chosen assembly route; its self
    visibility is now respected, rather than forcing that route visible.
    """
    from . import hierarchy
    root = document.validate(doc)
    active_path = tuple(active_path)
    if active_path and hierarchy.resolve(doc, active_path)[0] != active:
        raise ValueError('The active component occurrence changed')
    if active is not None and not active_path:
        return ()  # Unused-definition isolation owns its separate borrowed display.
    return _hidden_paths(root, active, active_path, tuple(protected_path))


def unused_hidden_paths(definition):
    """Use the same saved child choices in a temporary unused-definition display."""
    if definition not in document.validate(definition.Document).Definitions:
        raise ValueError('Choose a component definition')
    return _hidden_paths(definition, None, ())


def _hidden_paths(root, active, active_path, protected_path=()):
    from . import hierarchy, layers
    hidden = []
    catalogs = {}
    def visit(owner, path=(), kind='Full Component'):
        hidden.extend(layers.hidden_paths(owner, hierarchy.subname(path), catalogs))
        if kind == 'Bodies Only':
            hidden.extend(_construction_paths(owner, hierarchy.subname(path)))
        for link in owner.Group:
            if link.TypeId != 'App::Link': continue
            route = (*path, link)
            if active_path and active_path[:len(route)] == route:
                # Editing a descendant does not expose an ancestor's construction
                # geometry. The active component uses its independent editing eye.
                saved, shown = state(link)
                kind = 'Bodies Only' if route != active_path and saved == 'Bodies Only' else 'Full Component'
                visible = saved != 'Empty' and (state(active)[1] if route == active_path else shown)
            else:
                kind, visible = resolved(link, direct=(path == active_path))
            if protected_path and route == protected_path:
                visible = visible and resolved(link.LinkedObject)[1]
            if not visible:
                hidden.append(hierarchy.subname(route))
            else:
                visit(link.LinkedObject, route, kind)
    visit(root, kind=resolved(root)[0] if active is None and not hasattr(root, 'PlusFormat') else 'Full Component')
    return tuple(hidden)


def _construction_paths(owner, prefix):
    """Whole-object display paths only; retain native Body Tips and face-bearing results.

    Component links are traversed separately with their own saved types. Filtering
    never creates proxy geometry or changes an object's persistent Visibility.
    """
    from .planes import is_plane
    result = []
    def hide(obj, base):
        # Invisible providers need no override and may have no native scene path.
        if obj is not None and obj.Visibility:
            result.append(base + obj.Name + '.')
    hide(owner.Origin, prefix)
    for obj in owner.Group:
        if obj.TypeId == 'App::Link':
            continue
        if obj.TypeId == 'PartDesign::Body':
            body_prefix = prefix + obj.Name + '.'
            hide(obj.Origin, body_prefix)
            for feature in obj.Group:
                if feature != obj.Tip:
                    hide(feature, body_prefix)
        elif (is_plane(obj) or obj.TypeId in ('Part::Plane', 'PartDesign::Plane', 'Part::DatumPlane',
                                             'Sketcher::SketchObject', 'Image::ImagePlane')
              or not hasattr(obj, 'Shape') or not obj.Shape.Faces):
            hide(obj, prefix)
    return result


_task_hidden = []


def task_hidden(view, root=None, paths=(), *, preview=False):
    """Register transient operation hiding alongside the normal display policy."""
    _task_hidden[:] = [entry for entry in _task_hidden if entry[0] != view]
    if root is not None and paths:
        _task_hidden.append((view, root, tuple(paths), preview))


def apply_hidden(view, root, paths, *, preview=False):
    """Apply view-local paths, synchronizing queued native link snapshots once.

    LinkInfo rebuilds child snapshots through Coin's delayed sensors. A Qt paint
    can precede that queue. Retry only this specific transient condition after
    draining it once; invalid paths and persistent failures still propagate.
    There is no polling, event-loop wait or recurring retry.
    """
    paths = tuple(paths)
    for task_view, task_root, extra, task_preview in _task_hidden:
        if task_view == view and task_root == root and task_preview == preview:
            paths += extra
    paths = tuple(dict.fromkeys(paths))
    if paths and not preview:
        # Coin caches bounds on shared selection roots without a viewer key.
        # An empty box in one tab can then cull a visible link in another.
        # Disable only the assembly and affected occurrence bounds, leaving
        # the geometry caches and saved object visibility alone.
        from pivy import coin
        branches = {name.split('.', 1)[0] for name in paths}
        for obj in (root, *(child for child in root.Group
                            if child.TypeId == 'App::Link' and child.Name in branches)):
            node = obj.ViewObject.RootNode
            if node.boundingBoxCaching.getValue() != coin.SoSeparator.OFF:
                node.boundingBoxCaching.setValue(coin.SoSeparator.OFF)
    method = view.setComponentPreviewHiddenPaths if preview else view.setComponentHiddenPaths
    try:
        method(root, paths)
    except ValueError as error:
        if str(error) != 'A component display path is temporarily unavailable':
            raise
        from pivy import coin
        coin.SoDB.getSensorManager().processDelayQueue(True)
        method(root, paths)
