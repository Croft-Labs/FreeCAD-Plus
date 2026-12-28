# SPDX-License-Identifier: LGPL-2.1-or-later
"""Transient, per-view Edit routing for component occurrences, including external definitions.

The opt-in panel consumes these services through transient context notifications.
Selection alone never calls Edit; original workbench commands remain unchanged.
"""
import FreeCAD as App
import FreeCADGui as Gui
from .document import transaction, validate
from . import hierarchy, isolation

_KEY = "PlusEdit"
_context_observers = []


def add_context_observer(callback):
    if callback not in _context_observers:
        _context_observers.append(callback)


def remove_context_observer(callback):
    if callback in _context_observers:
        _context_observers.remove(callback)


def _notify_context():
    for callback in tuple(_context_observers):
        callback()



def _view(doc):
    if App.ActiveDocument != doc:
        raise ValueError("Activate this file's tab before editing")
    return Gui.activeDocument().activeView()


def require_loaded(path):
    from . import display, excluded
    for link in path:
        if display.state(link)[0] == 'Empty' or excluded.placeholder(link.LinkedObject):
            raise ValueError('Load the Empty component as a Reference before editing it.')


def edit(instance):
    path = tuple(instance) if isinstance(instance, (tuple, list)) else (instance,)
    if not path:
        raise ValueError("Edit requires an occurrence path")
    doc = path[0].Document
    root = validate(doc)
    definition, path = hierarchy.resolve(doc, path)
    require_loaded(path)
    view = _view(doc)
    if Gui.activeDocument().getInEdit():
        raise ValueError("Finish the native feature editor first")
    isolation.end(view)
    view.setActiveObject(_KEY, root, hierarchy.subname(path))
    view.setActiveObject("part", root, hierarchy.subname(path))
    bodies = [obj for obj in definition.Group if obj.TypeId == "PartDesign::Body"]
    if bodies:
        view.setActiveObject("pdbody", root, hierarchy.subname(path) + bodies[-1].Name + ".")
    else:
        view.setActiveObject("pdbody", None)
    _notify_context()
    return definition


def initialize_document(doc):
    """Initialize a newly opened file/view; never reapply on ordinary refresh."""
    view = Gui.getDocument(doc.Name).activeView()
    if view and hasattr(view, "setCameraOrientation"):
        # Aircraft coordinates: look from ahead, above and toward +X.
        orientation = App.Rotation(App.Vector(1, 1, 0), App.Vector(0, 0, 1),
                                   App.Vector(1, -1, 1), "ZYX")
        view.setCameraOrientation(orientation.Q, False)
        view.fitAll()
    if restore_active_part(doc):
        return context_path(doc, allow_native=True)[0]
    definitions = validate(doc).Definitions
    if len(definitions) != 1:
        return edit_file(doc)
    definition = definitions[0]
    paths = isolation.occurrences(doc, definition)
    if len(paths) == 1:
        return edit(paths[0])
    # A catalog-only part still has History. Multiple instances share that same
    # definition, but none is an authoritative placement for editing on open.
    return edit_unused(doc, definition, detached=bool(paths))


ACTIVE_PART_BOOKMARK = 'FreeCADPlus.ActivePart'


def remember_active_part(doc):
    """Save the most recent component view without changing geometry or Undo."""
    import json
    from .assembly import _reference
    try:
        root = validate(doc)
        view = Gui.getDocument(doc.Name).activeView()
        session = isolation.current(view)
        if session:
            if session.catalog is not None:
                return  # Temporary browsing never becomes an assembly bookmark.
            part = session.definition()
            data = dict(version=1, mode='isolated', part=_reference(part),
                        anchor=_reference(session.anchor_definition()), detached=session.allow_placed,
                        path=[_reference(isolation._resolve(ref)) for ref in session.edit_path])
        else:
            part, parent, sub = view.getActiveObject(_KEY, False)
            if parent != root or not sub:
                return  # File-level/hidden views do not erase the last active part.
            resolved, path = hierarchy.resolve(doc, sub.rstrip('.').split('.'))
            if resolved != part: return
            data = dict(version=1, mode='placed', part=_reference(part), path=[_reference(obj) for obj in path])
        value = json.dumps(data, sort_keys=True)
        meta = dict(doc.Meta)
        if meta.get(ACTIVE_PART_BOOKMARK) != value:
            meta[ACTIVE_PART_BOOKMARK] = value
            doc.Meta = meta
    except (ValueError, AttributeError, RuntimeError, ReferenceError):
        return  # An unavailable view must not prevent saving the document.


def restore_active_part(doc):
    import json
    from . import assembly, external
    try:
        data = json.loads(doc.Meta.get(ACTIVE_PART_BOOKMARK, '{}'))
        if data.get('version') != 1: return False
        part = assembly._resolve_reference(data['part'])
        if part is None or part not in external.available_definitions(validate(doc)): return False
        path = tuple(assembly._resolve_reference(ref) for ref in data.get('path', ()))
        if any(obj is None for obj in path): return False
        if data['mode'] == 'placed':
            if not path or hierarchy.resolve(doc, path)[0] != part: return False
            edit(path)
        elif data['mode'] == 'isolated':
            anchor = assembly._resolve_reference(data['anchor'])
            if anchor not in external.available_definitions(validate(doc)) or assembly.resolve(anchor, path) != part: return False
            if path: edit_in_assembly(doc, anchor, path)
            else: edit_unused(doc, part, detached=bool(data.get('detached')))
        else: return False
        return True
    except (ValueError, TypeError, KeyError, AttributeError, RuntimeError, ReferenceError):
        return False


def edit_file(doc):
    view = _view(doc)
    if Gui.activeDocument().getInEdit():
        raise ValueError("Finish the native feature editor first")
    root = validate(doc)
    isolation.end(view)
    view.setActiveObject(_KEY, root)
    view.setActiveObject("part", None)
    view.setActiveObject("pdbody", None)
    _notify_context()


def edit_unused(doc, definition, *, detached=False, catalog=None):
    """Edit a catalog definition in this tab without adding a native occurrence."""
    view = _view(doc)
    if Gui.getDocument(doc.Name).getInEdit():
        raise ValueError("Finish the native feature editor first")
    if definition.Document != doc and not hasattr(view, "setDocumentContext"):
        raise ValueError("External unused editing requires the native document-context build")
    if hasattr(view, 'setComponentFade'):
        view.setComponentFade()
    if hasattr(view, 'setComponentHiddenPaths'):
        view.setComponentHiddenPaths()
    try:
        session = isolation.begin(doc, view, definition, allow_placed=detached, catalog=catalog)
        session.edit_path = ()
    except Exception:
        _notify_context()  # Restore the previous placed-context filter after failed entry.
        raise
    if hasattr(view, "setDocumentContext"):
        try:
            if catalog is None:
                view.setDocumentContext(validate(doc), definition)
            else:
                view.setDocumentContext(validate(doc), definition, validate(definition.Document))
        except Exception:
            session.close()
            raise
    view.setActiveObject(_KEY, definition, "")
    view.setActiveObject("part", definition, "")
    bodies = [obj for obj in definition.Group if obj.TypeId == "PartDesign::Body"]
    if bodies:
        view.setActiveObject("pdbody", definition, bodies[-1].Name + ".")
    else:
        view.setActiveObject("pdbody", None)
    _notify_context()
    return definition


def unused_context(doc):
    session = isolation.current(_view(doc))
    return session.definition() if session else None


def world_placement(doc, path=()):
    """The editing frame in this view, including children of an unplaced assembly."""
    if path:return hierarchy.world_placement(doc, path)
    session = isolation.current(_view(doc))
    if session:
        anchor = session.anchor_definition()
        route = tuple(isolation._resolve(ref) for ref in session.edit_path)
        return anchor.getSubObject(hierarchy.subname(route), 3) if route else anchor.Placement
    return App.Placement()


def edit_in_assembly(doc, anchor, path=()):
    """Edit a relative occurrence while displaying an unplaced assembly root."""
    from .assembly import resolve
    definition = resolve(anchor, path)
    require_loaded(path)
    edit_unused(doc, anchor, detached=True)
    view = _view(doc)
    session = isolation.current(view)
    session.edit_path = tuple(isolation._identity(link) for link in path)
    sub = hierarchy.subname(path)
    view.setActiveObject(_KEY, anchor, sub)
    view.setActiveObject('part', anchor, sub)
    bodies = [obj for obj in definition.Group if obj.TypeId == 'PartDesign::Body']
    if bodies:
        view.setActiveObject('pdbody', anchor, sub + bodies[-1].Name + '.')
    else:
        view.setActiveObject('pdbody', None)
    _notify_context()
    return definition


def _restore(doc, definition, path):
    session = isolation.current(_view(doc))
    if session and session.definition() == definition:
        if session.catalog is not None:
            edit_unused(doc, definition, detached=True, catalog=session.catalog)
            return
        edit_in_assembly(doc, session.anchor_definition(), tuple(isolation._resolve(ref) for ref in session.edit_path))
        return
    if path:
        edit(path)
    else:
        edit_unused(doc, definition)


def context_path(doc, *, allow_native=False):
    root = validate(doc)
    if not allow_native and Gui.getDocument(doc.Name).getInEdit():
        raise ValueError("Finish the native feature editor first")
    unused = unused_context(doc)
    if unused is not None:
        return unused, ()
    resolved, parent, subname = _view(doc).getActiveObject(_KEY, False)
    if parent != root or not subname:
        raise ValueError("Explicitly Edit a component before creating modeling geometry")
    definition, path = hierarchy.resolve(doc, subname.rstrip(".").split("."))
    require_loaded(path)
    if definition != resolved:
        raise ValueError("The component Edit context is stale")
    return definition, path


def context(doc):
    definition, path = context_path(doc)
    return definition, path[-1] if path else None


def new_sketch(doc):
    """Create/route the backend Body automatically; retain the native Sketch editor."""
    definition, occurrence = context_path(doc)
    with transaction(definition.Document, "Create component sketch"):
        bodies = [obj for obj in definition.Group if obj.TypeId == "PartDesign::Body"]
        body = bodies[-1] if bodies else definition.newObject("PartDesign::Body", "Body")
        sketch = body.newObject("Sketcher::SketchObject", "Sketch001")
    _restore(doc, definition, occurrence)
    return sketch


def pad(doc, sketch, length):
    """Narrow native-feature adapter, without replacing PartDesign_Pad or its editor."""
    definition, occurrence = context_path(doc)
    bodies = [body for body in definition.Group if body.TypeId == "PartDesign::Body" and sketch in body.Group]
    if sketch.TypeId != "Sketcher::SketchObject" or len(bodies) != 1:
        raise ValueError("The sketch must belong to the explicitly edited component")
    with transaction(definition.Document, "Pad component sketch"):
        feature = bodies[0].newObject("PartDesign::Pad", "Pad")
        feature.Profile = sketch
        feature.Length = length
        definition.Document.recompute()
        if feature.Shape.isNull() or not feature.Shape.isValid() or "Invalid" in feature.State:
            raise ValueError("The native Pad could not produce valid geometry")
        sketch.Visibility = False
    _restore(doc, definition, occurrence)
    return feature


def edit_feature(doc, feature):
    """Open the native feature editor in the explicitly edited component/view."""
    from .document import history
    definition, path = context_path(doc)
    if feature not in history(definition.Document, definition):
        raise ValueError("The feature must belong to the edited component")
    if hasattr(feature, 'PatchSettings'):
        import json
        from . import engineering_task
        return engineering_task.show(json.loads(feature.PatchSettings)['mode'],feature)
    from . import surface_groups
    if surface_groups.is_group(feature) or surface_groups.is_result(feature):
        from . import surface_group_task
        return surface_group_task.show(feature)
    if feature.TypeId=='App::VarSet':
        from . import variable_task
        return variable_task.show()
    from . import transforms, trim_body, mesh_shape
    from . import measurements, measurement_task
    if measurements.is_measurement(feature):
        return measurement_task.show(feature)
    proxy = getattr(feature, 'Proxy', None)
    if isinstance(proxy, transforms.Transform):
        from . import transform_task
        return transform_task.show(feature=feature)
    if isinstance(proxy, (trim_body.Trim, trim_body.SliceSide)):
        from . import trim_task
        return trim_task.show(feature)
    if isinstance(proxy, mesh_shape.Meshed):
        from . import mesh_task
        return mesh_task.show(feature)
    if feature.TypeId == 'Mesh::Feature':
        # Native meshes accept setEdit(0) without opening an editor or task.
        # Do not leave History in an invisible edit session/transaction.
        raise ValueError('This mesh has no feature editor. Select it to inspect its properties, '
                         'or use the Mesh tools.')
    from . import reference_image, text_profile, image_trace
    if image_trace.is_trace(feature):
        from . import trace_task
        return trace_task.show(feature)
    if text_profile.is_text(feature):
        from . import text_task
        return text_task.show(feature)
    if reference_image.is_image(feature):
        from . import reference_image_task
        return reference_image_task.show(feature)
    from . import derived_geometry
    if derived_geometry.is_derived(feature):
        from . import clone_task
        return clone_task.show(feature)
    if feature.TypeId == 'PartDesign::Thickness':
        from . import shell_task
        return shell_task.show(feature)
    from . import planes
    if planes.is_plane(feature):
        from . import plane_task
        return plane_task.show(feature)
    from . import extrusion, revolution, thicken, loft, sweep, helix
    from . import dressup, boolean
    if boolean.is_boolean(feature):
        from . import boolean_task
        return boolean_task.show(feature)
    if dressup.is_dressup(feature):
        from . import dressup_task
        return dressup_task.show(feature)
    if helix.is_helix(feature):
        from . import helix_task
        return helix_task.show(feature)
    if sweep.is_sweep(feature):
        from . import sweep_task
        return sweep_task.show(feature)
    if loft.is_loft(feature):
        from . import loft_task
        return loft_task.show(feature)
    if thicken.is_thicken(feature):
        from . import thicken_task
        return thicken_task.show(feature)
    if revolution.is_revolution(feature):
        from . import revolve_task
        return revolve_task.show(feature)
    if extrusion.is_extrusion(feature):
        from . import extrude_task
        return extrude_task.show(feature)
    from .document import owned_path
    subname = "".join(obj.Name + "." for obj in owned_path(definition, feature))
    parent = validate(doc) if path else definition
    if path:
        subname = hierarchy.subname(path) + subname
    if App.getActiveTransaction() or any(owner.HasPendingTransaction for owner in App.listDocuments().values()):
        raise ValueError("Finish the current operation first")
    # Match native feature double-click: the dialog owns commit/cancel, and
    # mutations are recorded in the defining document even from another view.
    transaction_id = App.setActiveTransaction("Edit " + feature.Label)
    from . import feature_visibility
    feature_visibility.native_begin(definition, feature)
    try:
        if not Gui.getDocument(doc.Name).setEdit(parent, 0, subname):
            raise ValueError("This item has no available native editor")
        feature_visibility.native_enter(feature)
    except Exception:
        feature_visibility.end(feature)
        App.closeActiveTransaction(True, transaction_id)
        raise


def open_component_view(doc, definition, path=(), *, detached=False):
    """Open another native file view; share the model, not the original Edit state."""
    from .external import available_definitions
    original = _view(doc)
    root = validate(doc)
    if definition not in available_definitions(root):
        raise ValueError("The definition is not in this file catalog")
    if path:
        target, path = hierarchy.resolve(doc, path)
        require_loaded(path)
        if target != definition:
            raise ValueError("The selected occurrence changed; select it again")
    elif not detached and isolation.occurrences(doc, definition):
        raise ValueError("Choose a placed occurrence of this component")
    if any(Gui.getDocument(owner.Name).getInEdit() for owner in App.listDocuments().values()):
        raise ValueError("Finish the native feature editor first")
    if App.getActiveTransaction() or any(owner.HasPendingTransaction for owner in App.listDocuments().values()):
        raise ValueError("Finish the current operation first")
    if definition.Document != doc and not path and not hasattr(original, "setDocumentContext"):
        raise ValueError("External unused editing requires the native document-context build")
    from PySide import QtWidgets
    mdi = Gui.getMainWindow().findChild(QtWidgets.QMdiArea)
    previous = mdi.activeSubWindow()
    camera = original.getCamera()
    view = Gui.getDocument(doc.Name).createView("Gui::View3DInventor")
    window = mdi.activeSubWindow()
    try:
        if view is None or view == original or window == previous:
            raise RuntimeError("Could not create a component file tab")
        if hasattr(view, "setDocumentContext"):
            view.setDocumentContext(root)
        if path:
            edit(path)
        else:
            edit_unused(doc, definition, detached=detached)
        view.setCamera(camera)
        if not path:
            view.fitAll()
        return view
    except Exception:
        if view is not None and view != original:
            isolation.end(view)
        if window != previous:
            window.close()
        mdi.setActiveSubWindow(previous)
        _notify_context()
        raise
