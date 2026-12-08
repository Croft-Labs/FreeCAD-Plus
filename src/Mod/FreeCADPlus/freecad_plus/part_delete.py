# SPDX-License-Identifier: LGPL-2.1-or-later
"""Atomic deletion of one domestic definition and its reviewed local instances."""
from dataclasses import dataclass
import re
import FreeCAD as App
import FreeCADGui as Gui
from . import document, instance_remove, isolation, panel


@dataclass(frozen=True)
class Plan:
    row: object
    definition: tuple
    instances: tuple
    objects: tuple
    blocked: tuple
    signature: tuple


def _owned(obj):
    """Postorder native ownership, never follow an App::Link to its definition."""
    result = []
    for child in document.owned_children(obj):
        result.extend(_owned(child))
    result.append(obj)
    return result


def _nonstructural_reference(obj, targets, root):
    def refers(value):
        if isinstance(value, (tuple, list)):
            if (len(value) == 2 and hasattr(value[0], 'Document')
                    and isinstance(value[1], (str, tuple, list))):
                base, subs = value
                if base in targets:
                    return True
                for sub in ([subs] if isinstance(subs, str) else subs):
                    if isinstance(sub, str) and targets.intersection(base.getSubObjectList(sub)):
                        return True
            return any(refers(item) for item in value)
        return hasattr(value, 'Document') and value in targets
    for name in obj.PropertiesList:
        if name == 'Group' or (obj == root and name == 'Definitions'):
            continue
        if 'Link' in obj.getTypeIdOfProperty(name) and refers(getattr(obj, name)):
            return True
    for _, expression in getattr(obj, 'ExpressionEngine', ()):
        for target in targets:
            reachable = any(target == base or target in base.OutListRecursive for base in obj.OutList)
            if reachable and (re.search(r'(?<![A-Za-z0-9_])' + re.escape(target.Name)
                                        + r'(?![A-Za-z0-9_])', expression)
                              or '<<' + target.Label + '>>' in expression):
                return True
    return False


def plan(dock, row):
    dock._clipboard_guard()
    if Gui.Control.activeDialog():
        raise ValueError('Finish the current task before deleting a part')
    if row.kind != 'model':
        raise ValueError('Select one part in Parts to delete')
    host, definition = dock._checked(row)
    root = document.validate(host)
    if definition.Document != host or definition not in root.Definitions:
        raise ValueError('Open the defining file before deleting an imported part')
    if row.key not in dock._maps[0]:
        raise ValueError('The Parts list changed; select the part again')
    instances = tuple(o for o in host.Objects
                      if o.TypeId == 'App::Link' and o.LinkedObject == definition)
    owned = _owned(definition)
    targets = set(owned) | set(instances)
    parents = {root} | {parent for link in instances for parent in link.InList
                       if parent.TypeId == 'App::Part' and link in parent.Group}
    blocked = []
    # A loaded catalog may use this definition through an ancestor or a subpath.
    # Do not mutate another document as a side effect of Parts > Delete.
    if host.InList:
        blocked.append('Close files that import this file before deleting its parts.')
    dependents = instance_remove.linked_dependencies(targets) - targets
    for obj in sorted(dependents, key=panel.identity):
        if obj in parents and not _nonstructural_reference(obj, targets, root):
            continue
        blocked.append('Cannot delete: ' + instance_remove.qualified(obj)
                       + ' references this part or one of its instances. Change or remove that reference first.')
    contexts = []
    for binding, state in dock._states:
        try:
            active, path = dock._context(*binding)
        except (ValueError, RuntimeError, ReferenceError):
            if binding == dock._binding:
                raise
            continue
        session = isolation.current(binding[1])
        anchor = session.anchor_definition() if session else None
        edit_path = tuple(isolation._resolve(ref) for ref in session.edit_path) if session else path
        if active in targets or anchor in targets or targets.intersection(edit_path):
            blocked.append('Edit another part or the file before deleting this part or an Edit ancestor.')
        if state.get('assembly') == panel.identity(definition) or any(
                ref in {panel.identity(o) for o in targets} for ref in state.get('assembly_path', ())):
            blocked.append('Choose another active assembly before deleting this part.')
        contexts.append((binding, panel.identity(active) if active else None,
                         tuple(panel.identity(o) for o in edit_path), state.get('assembly'),
                         tuple(state.get('assembly_path', ())), panel.identity(anchor) if anchor else None))
    objects = tuple(panel.identity(o) for o in [*instances, *owned])
    reasons = tuple(dict.fromkeys(blocked))
    signature = (dock._binding, tuple(contexts), host.FileName, objects,
                 tuple((panel.identity(o), instance_remove.properties(o)) for o in
                       sorted(targets | parents | dependents, key=panel.identity)), reasons)
    return Plan(row, panel.identity(definition), tuple(panel.identity(o) for o in instances),
                objects, reasons, signature)


def delete(dock, expected):
    current = plan(dock, expected.row)
    if current.signature != expected.signature:
        raise ValueError('The deletion plan changed. Cancel and press Delete again to review it.')
    if current.blocked:
        raise ValueError('\n'.join(current.blocked))
    definition = panel.lookup(current.definition)
    doc = definition.Document
    targets = {panel.lookup(ref) for ref in current.objects}
    original, keep = [], []
    for selected in Gui.Selection.getSelectionEx('', 0):
        for sub in selected.SubElementNames or ('',):
            entry = (selected.DocumentName, selected.ObjectName, sub)
            original.append(entry)
            if selected.Object not in targets and not targets.intersection(selected.Object.getSubObjectList(sub)):
                keep.append(entry)
    placements = [(o, App.Placement(o.LinkPlacement)) for o in doc.Objects
                  if o.TypeId == 'App::Link' and o not in targets]
    # Origins and their features are removed by their owning native Part/Body.
    # Direct removal would correctly trip the protected-coordinate-system guard.
    frames = {o for o in targets if o.TypeId == 'App::Origin'}
    frame_objects = frames | {o for origin in frames for o in origin.OriginFeatures}
    names = [ref[2] for ref in current.objects if panel.lookup(ref) not in frame_objects]
    try:
        with instance_remove.without_solving(), document.transaction(doc, 'Delete part'):
            Gui.Selection.clearSelection()
            for name in names:
                if doc.getObject(name) is not None:
                    doc.removeObject(name)
            if any(doc.getObject(ref[2]) is not None for ref in current.objects):
                raise ValueError('The part could not be completely deleted; no changes were kept')
            doc.recompute()
            if any(not obj.LinkPlacement.isSame(value, 1e-9) for obj, value in placements):
                raise ValueError('Deletion would reposition another instance; no changes were kept')
    except Exception:
        instance_remove.restore_selection(original)
        raise
    instance_remove.restore_selection(keep)
    dock.refresh()
