# SPDX-License-Identifier: LGPL-2.1-or-later
"""Remove one occurrence and only the explicitly reviewed parent features."""
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import re
import FreeCAD as App
import FreeCADGui as Gui
from . import assembly, constraints, document, instance_patterns, panel


def qualified(obj):
    return (Path(obj.Document.FileName).name or obj.Document.Label) + ' / ' + obj.Label


def guard(dock):
    dock._clipboard_guard()
    if Gui.Control.activeDialog():
        raise ValueError('Finish the current task before removing an instance')
    if dock._binding is None or dock._current() != dock._binding:
        raise ValueError('The active file tab changed; reopen Remove instance')


def contexts(dock, link):
    result = []
    for binding, state in dock._states:
        try:
            active, path = dock._context(*binding)
        except (ValueError, RuntimeError, ReferenceError):
            continue
        if link in path:
            raise ValueError('Edit the parent component before removing this instance or its Edit ancestor')
        # Preserve the selected fixed assembly route in every open component view.
        assembly_path = tuple(state.get('assembly_path', ()))
        if panel.identity(link) in assembly_path:
            raise ValueError('Choose an active assembly above this instance before removing it')
        result.append((binding, panel.identity(active) if active else None,
                       tuple(panel.identity(o) for o in path), state.get('assembly'), assembly_path))
    return tuple(result)


def linked_dependencies(targets):
    """Include hidden links and native subpaths rooted at an ancestor."""
    targets = set(targets)
    dependents = {o for target in targets for o in target.InList}
    for doc in App.listDocuments().values():
        for obj in doc.Objects:
            for name in obj.PropertiesList:
                kind = obj.getTypeIdOfProperty(name)
                if 'Link' not in kind: continue
                value = getattr(obj, name)
                if 'LinkSub' in kind:
                    for ref in (value if 'List' in kind else [value]):
                        if not ref or ref[0] is None: continue
                        base, subs = ref
                        if base in targets: dependents.add(obj); continue
                        for sub in ([subs] if isinstance(subs, str) else subs):
                            try: route = base.getSubObjectList(sub)
                            except (ValueError, RuntimeError): route = ()
                            if targets.intersection(route): dependents.add(obj)
                else:
                    values = value if isinstance(value, (list, tuple)) else [value]
                    if any(item in targets for item in values if hasattr(item, 'Document')):
                        dependents.add(obj)
            # Native expressions usually contribute a direct InList dependency.
            # Also protect qualified references through a parent object.
            for _, expression in getattr(obj, 'ExpressionEngine', ()):
                for target in targets:
                    reachable = any(target == root or target in root.OutListRecursive for root in obj.OutList)
                    if reachable and (re.search(r'(?<![A-Za-z0-9_])' + re.escape(target.Name) + r'(?![A-Za-z0-9_])', expression)
                            or '<<' + target.Label + '>>' in expression):
                        dependents.add(obj)
    return dependents


def shared_parent(owner, host):
    """Count loaded placements through shared ancestors, capped at two."""
    memo = {}
    def uses(part, visiting=()):
        if part in memo: return memo[part]
        if part in visiting: return 2
        total = 0
        for doc in App.listDocuments().values():
            for link in doc.Objects:
                if link.TypeId != 'App::Link' or link.LinkedObject != part: continue
                parents = [o for o in link.InList if o.TypeId == 'App::Part' and link in o.Group]
                for parent in parents:
                    total += 1 if 'PlusFormat' in parent.PropertiesList else uses(parent, (*visiting, part))
                    if total >= 2: memo[part] = 2; return 2
        memo[part] = total
        return total
    if owner.Document != host or uses(owner) > 1: return True
    # Catalog imports can be used later even when not presently placed.
    return any(doc != owner.Document and owner.Document in doc.OutList
               for doc in App.listDocuments().values())


def properties(obj):
    return tuple((name, repr(getattr(obj, name))) for name in obj.PropertiesList
                 if name != 'Proxy' and ('JointType' in obj.PropertiesList
                 or 'Link' in obj.getTypeIdOfProperty(name) or name in ('ExpressionEngine', 'Label')))


@dataclass(frozen=True)
class Plan:
    row: object
    link: tuple
    owner: tuple
    definition: tuple
    context: tuple
    siblings: tuple
    constraints: tuple
    clones: tuple
    patterns: tuple
    containers: tuple
    blocked: tuple
    shared: bool
    signature: tuple


def _promotions(owner, link):
    """Collect only this instance's own clones and patterns driven by them."""
    from . import derived_geometry, planes, transforms
    clones, patterns, bodies, targets = [], [], [], set()
    for obj in document.history(owner.Document, owner):
        if (derived_geometry.is_derived(obj) and obj.DerivedOperation == 'Clone'
                and any(base == link for base, _ in derived_geometry.saved_refs(obj))):
            clones.append(obj)
        elif (targets and isinstance(getattr(obj, 'Proxy', None), transforms.Transform)
              and obj.TransformKind in ('Linear pattern', 'Polar pattern')):
            inputs = {base for base, sub in planes.flatten(obj.TransformSources)}
            if not inputs or not inputs.issubset(targets):
                continue
            patterns.append(obj)
        else:
            continue
        targets.add(obj)
        body = obj.getParentGeoFeatureGroup()
        if body and body.TypeId == 'PartDesign::Body' and list(body.Group) == [obj] and body in owner.Group:
            bodies.append(body)
            targets.add(body)
    return clones, patterns, bodies, targets


def plan(dock, row):
    guard(dock)
    if row.kind != 'occurrence' or not row.path:
        raise ValueError('Choose one individual child instance in Assembly; roots and groups cannot be removed')
    host, definition = dock._checked(row)
    if row.key not in dock._maps[1]:
        raise ValueError('The assembly changed; select the instance again')
    link = panel.lookup(row.path[-1])
    route = tuple(panel.lookup(ref) for ref in row.path[:-1])
    owner = assembly.resolve(panel.lookup(row.anchor), route) if row.anchor else (
        hierarchy_owner(host, route))
    if owner not in document.validate(owner.Document).Definitions or link not in owner.Group:
        raise ValueError('Choose a child of a component assembly')
    state = contexts(dock, link)
    siblings = tuple(panel.identity(o) for o in owner.Group if o.TypeId == 'App::Link'
                     and (o.LinkedObject == definition or ('PlusTargetPartId' in link.PropertiesList
                          and link.PlusTargetPartId == getattr(o, 'PlusTargetPartId', None))))
    members = set(constraints.joints(owner))
    dependents = linked_dependencies([link]) - {owner}
    joints = dependents.intersection(members)
    clones, patterns, bodies, targets = _promotions(owner, link)
    blocked = dependents - joints - targets
    if targets:
        # Preserve unrelated features, mixed-source transforms and origin users.
        frames = {body.Origin for body in bodies}
        owned = targets | frames | {axis for frame in frames for axis in frame.OriginFeatures}
        blocked.update(linked_dependencies(owned) - owned - {owner})
        for feature in clones + patterns:
            parent = feature.getParentGeoFeatureGroup()
            if parent != owner and parent not in bodies:
                blocked.add(parent or feature)
    if joints:
        solver = constraints.solver_for(owner); group = constraints.group_for(solver)
        blocked.update(linked_dependencies(joints) - {solver, group, owner, *joints})
    reasons = tuple(sorted('Cannot remove: ' + qualified(o) + ' uses this instance or a listed constraint. '
                           'Edit or remove that reference first.' for o in blocked))
    if instance_patterns.controller(link):
        reasons = ('This instance is controlled by a pattern. Use Edit instance pattern to change its quantity.',)
    shared = shared_parent(owner, host)
    joint_refs = tuple(sorted(panel.identity(o) for o in joints))
    signature = (dock._binding, state, tuple(panel.identity(o) for o in owner.Group), siblings,
                 owner.Document.FileName, host.FileName,
                 qualified(owner), qualified(definition), tuple(link.LinkPlacement.toMatrix().A),
                 joint_refs, tuple((panel.identity(o), properties(o)) for o in sorted(joints | blocked, key=panel.identity)),
                 tuple((panel.identity(o), properties(o)) for o in clones + patterns + bodies),
                 reasons, shared)
    return Plan(row, panel.identity(link), panel.identity(owner), panel.identity(definition),
                state, siblings, joint_refs, tuple(map(panel.identity, clones)),
                tuple(map(panel.identity, patterns)), tuple(map(panel.identity, bodies)),
                reasons, shared, signature)


def hierarchy_owner(doc, route):
    from . import hierarchy
    return hierarchy.resolve(doc, route)[0] if route else document.validate(doc)


@contextmanager
def without_solving():
    prefs = App.ParamGet('User parameter:BaseApp/Preferences/Mod/Assembly')
    exists = any(entry[1] == 'SolveOnRecompute' for entry in (prefs.GetContents() or ()))
    previous = prefs.GetBool('SolveOnRecompute', True)
    prefs.SetBool('SolveOnRecompute', False)
    try: yield
    finally:
        if exists: prefs.SetBool('SolveOnRecompute', previous)
        else: prefs.RemBool('SolveOnRecompute')


def selection_without(targets):
    keep, original = [], []
    for selected in Gui.Selection.getSelectionEx('', 0):
        obj = selected.Object
        for sub in selected.SubElementNames or ('',):
            entry = (obj.Document.Name, obj.Name, sub); original.append(entry)
            if obj not in targets and not targets.intersection(obj.getSubObjectList(sub)): keep.append(entry)
    return original, keep


def restore_selection(entries):
    Gui.Selection.clearSelection()
    for doc, name, sub in entries:
        source = App.listDocuments().get(doc); obj = source.getObject(name) if source else None
        if obj is not None: Gui.Selection.addSelection(doc, name, sub)


def remove(dock, expected, *, include_constraints=False, acknowledge_shared=False, include_features=False):
    return remove_many(dock, (expected,), include_constraints=include_constraints,
                       acknowledge_shared=acknowledge_shared, include_features=include_features)


def remove_many(dock, plans, *, include_constraints=False, acknowledge_shared=False, include_features=False):
    targets = {}
    links = set()
    documents = set()
    for expected in plans:
        current = plan(dock, expected.row)
        if current.signature != expected.signature:
            raise ValueError('The removal plan changed. Review the selection again.')
        if current.blocked:
            raise ValueError('\n'.join(current.blocked))
        if current.constraints and not include_constraints:
            raise ValueError('Include the listed assembly constraints or change their references first')
        if current.clones and not include_features:
            raise ValueError('Confirm deletion of the listed cloned features and patterns first.')
        if current.shared and not acknowledge_shared:
            raise ValueError('Acknowledge removal from the shared parent assembly')
        link = panel.lookup(current.link)
        links.add(link)
        documents.add(panel.lookup(current.owner).Document)
        affected = current.constraints + current.patterns[::-1] + current.clones[::-1] + current.containers[::-1]
        targets.update(dict.fromkeys(panel.lookup(ref) for ref in affected))
    if len(documents) != 1:
        raise ValueError('Select placements from one defining file')
    defining = documents.pop()
    targets.update(dict.fromkeys(links))
    host = dock._binding[0]
    original, keep = selection_without(set(targets))
    placements = [(o, App.Placement(o.LinkPlacement)) for doc in App.listDocuments().values()
                  for o in doc.Objects if o.TypeId == 'App::Link' and o not in links]
    try:
        with without_solving(), document.transaction(defining, 'Remove component instances'):
            names = [obj.Name for obj in targets]
            for name in names:
                if defining.getObject(name) is not None:
                    defining.removeObject(name)
            from . import external, file_contract, split_storage
            root = external._root(defining)
            if root.PlusSchema == file_contract.SPLIT_SCHEMA:
                split_storage.prune_imports(root)
            if any(defining.getObject(name) is not None for name in names):
                raise ValueError('The native document could not remove the selected instance and constraints')
            defining.recompute()
            if host != defining: host.recompute()
            if any(not obj.LinkPlacement.isSame(value, 1e-9) for obj, value in placements):
                raise ValueError('Removal would reposition another instance; no changes were kept')
    except Exception:
        restore_selection(original)
        raise
    restore_selection(keep)
    dock.refresh()
