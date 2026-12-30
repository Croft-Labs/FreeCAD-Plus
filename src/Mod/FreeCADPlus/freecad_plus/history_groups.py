# SPDX-License-Identifier: LGPL-2.1-or-later
"""Undoable History groups over contiguous spans of the native feature order."""
import json

import FreeCAD as App

from . import document
from .measurements import is_measurement


PROPERTY = 'PlusHistoryGroups'
VISIBILITY = 'PlusHistoryGroupVisibility'


def visibility_snapshot(owner):
    try:
        records = json.loads(getattr(owner, VISIBILITY, '{}'))
        return {key: targets for key, targets in records.items() if isinstance(targets, list)}
    except (ValueError, TypeError, AttributeError):
        return {}


def save_visibility(owner, snapshot):
    if VISIBILITY not in owner.PropertiesList:
        if not snapshot:
            return
        owner.addProperty('App::PropertyString', VISIBILITY, 'History', '', 8)
        owner.setEditorMode(VISIBILITY, 2)
    setattr(owner, VISIBILITY, json.dumps(snapshot))


def visibility_targets(snapshot, members, shown, is_visible):
    """Update the remembered visibility and return the targets for this toggle."""
    targets_by_key = {document._history_key(member): targets for member, targets in members.items()}
    all_targets = tuple(obj for targets in members.values() for obj in targets)
    if shown:
        if not snapshot.keys() & targets_by_key.keys():
            return all_targets
        remembered = set()
        for key in targets_by_key:
            remembered.update(snapshot.pop(key, ()))
        return tuple(obj for obj in all_targets if document._history_key(obj) in remembered)

    visible = {key: [document._history_key(obj) for obj in targets if is_visible(obj)]
               for key, targets in targets_by_key.items()}
    if any(visible.values()):
        # Keep empty entries too, so a remaining hidden member stays hidden
        # when the only previously visible member has been deleted.
        snapshot.update(visible)
    return all_targets


def groups(owner, ordered):
    """Resolve persisted identities, ignoring spans invalidated by later edits."""
    by_key = {document._history_key(obj): obj for obj in ordered}
    positions = {obj: index for index, obj in enumerate(ordered)}
    used, result = set(), []
    for record in getattr(owner, PROPERTY, ()):
        try:
            name, keys = json.loads(record)
            if (not isinstance(name, str) or not name.strip() or not isinstance(keys, list)
                    or not all(isinstance(key, str) for key in keys)):
                continue
            members = set(by_key[key] for key in keys if key in by_key)
        except (TypeError, ValueError):
            continue
        if not members or used.intersection(members):
            continue
        members = tuple(sorted(members, key=positions.__getitem__))
        if positions[members[-1]] - positions[members[0]] + 1 != len(members):
            continue
        result.append((name, members))
        used.update(members)
    return tuple(result)


def candidates(owner, ordered):
    grouped = {obj for _, members in groups(owner, ordered) for obj in members}
    return tuple(obj for obj in ordered if obj not in grouped and not is_measurement(obj))


def validate(owner, ordered, selected, group=None):
    """Return per-member blockers without applying a reorder."""
    existing = groups(owner, ordered)
    if group is not None and group not in existing:
        return {None: 'The History group changed. Reopen Edit Group.'}
    selected = set(selected)
    span = [obj for obj in ordered if obj in selected]
    if len(span) != len(selected) or any(is_measurement(obj) for obj in span):
        return {None: 'History changed. Select ungrouped items again.'}
    if not span:
        return {None: 'Select at least one History item.'}
    occupied = {obj: name for name, members in existing if (name, members) != group for obj in members}
    conflicts = {obj: f'{obj.Label} already belongs to {occupied[obj]}.' for obj in span if obj in occupied}
    if conflicts:
        return conflicts
    first, last = ordered.index(span[0]), ordered.index(span[-1])
    gaps = [(i, obj) for i, obj in enumerate(ordered[first:last + 1], first) if obj not in selected]
    if not gaps:
        return {}
    dependencies = document._history_dependencies(owner, ordered)
    blockers = {}
    for i, obj in enumerate(ordered[first:last + 1], first):
        if obj not in selected:
            continue
        inputs = document._history_ancestors(dependencies, obj)
        for j, gap in gaps:
            if j < i and gap in inputs:
                blockers[obj] = f'{obj.Label} depends on {gap.Label} and must stay after it.'
                break
    if not blockers:
        for j, gap in gaps:
            sources = document._history_ancestors(dependencies, gap)
            predecessor = next((obj for obj in ordered[first:j] if obj in selected and obj in sources), None)
            if predecessor is not None:
                blockers[span[-1]] = f'{gap.Label} depends on {predecessor.Label} and must stay after it.'
                break
    if blockers:
        return blockers
    return {span[-1]: 'Include the intervening History items to keep the group in feature order.'}


def member_targets(feature):
    from .extrude_outputs import others
    return (feature, *others(feature))


def _extend_hidden_group(owner, snapshot, previous, replacement):
    if not any(document._history_key(obj) in snapshot for obj in previous):
        return

    def visible(obj):
        route = document.owned_path(owner, obj)
        return bool(route) and all(member.Visibility for member in route)

    if any(visible(target) for member in previous for target in member_targets(member)):
        return
    for member in replacement:
        if member in previous:
            continue
        targets = member_targets(member)
        snapshot[document._history_key(member)] = [document._history_key(obj) for obj in targets if visible(obj)]
        for target in targets:
            target.Visibility = False


def save(owner, values, label, *, previous=(), replacement=()):
    if owner.Document.HasPendingTransaction or App.getActiveTransaction():
        raise ValueError('Finish the current operation first.')
    with document.transaction(owner.Document, label):
        store(owner, values, previous=previous, replacement=replacement)


def store(owner, values, *, previous=(), replacement=(), detached=()):
    """Write group metadata and visibility in the caller's transaction."""
    if PROPERTY not in owner.PropertiesList:
        owner.addProperty('App::PropertyStringList', PROPERTY, 'History')
        owner.setEditorMode(PROPERTY, 2)
    setattr(owner, PROPERTY, [json.dumps([name, [document._history_key(obj) for obj in members]])
                              for name, members in values])
    snapshot = visibility_snapshot(owner)
    updated = dict(snapshot)
    for obj in detached:
        updated.pop(document._history_key(obj), None)
    if previous and set(replacement).difference(previous):
        _extend_hidden_group(owner, updated, previous, replacement)
    grouped = {document._history_key(obj) for _, members in values for obj in members}
    updated = {key: targets for key, targets in updated.items() if key in grouped}
    if updated != snapshot:
        save_visibility(owner, updated)


def write(owner, name, selected, group=None):
    ordered = document.history_rows(owner.Document, owner)
    name = name.strip()
    if not name:
        raise ValueError('Enter a group name.')
    blockers = validate(owner, ordered, selected, group)
    if blockers:
        raise ValueError('\n'.join(blockers.values()))
    existing = groups(owner, ordered)
    members = tuple(obj for obj in ordered if obj in selected)
    if group is None:
        save(owner, (*existing, (name, members)), 'Group History items')
    elif (name, members) != group:
        updated = tuple((name, members) if record == group else record for record in existing)
        save(owner, updated, 'Edit History group', previous=group[1], replacement=members)


def create(owner, name, selected):
    write(owner, name, selected)


def ungroup(owner, members):
    ordered = document.history_rows(owner.Document, owner)
    existing = groups(owner, ordered)
    kept = [(name, objects) for name, objects in existing if objects != members]
    if len(kept) == len(existing):
        raise ValueError('The History group changed. Select it again.')
    save(owner, kept, 'Ungroup History items')
