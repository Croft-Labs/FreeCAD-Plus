# SPDX-License-Identifier: LGPL-2.1-or-later
"""Undoable History groups over contiguous spans of the native feature order."""
import json

import FreeCAD as App

from . import document
from .measurements import is_measurement


PROPERTY = 'PlusHistoryGroups'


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
        if len(members) < 2 or used.intersection(members):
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


def validate(owner, ordered, selected):
    """Return per-member blockers without applying a reorder."""
    selected = set(selected)
    span = [obj for obj in ordered if obj in selected]
    if len(span) != len(selected) or selected.difference(candidates(owner, ordered)):
        return {None: 'History changed. Select ungrouped items again.'}
    if len(span) < 2:
        return {None: 'Select at least two History items.'}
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


def save(owner, values, label):
    if owner.Document.HasPendingTransaction or App.getActiveTransaction():
        raise ValueError('Finish the current operation first.')
    with document.transaction(owner.Document, label):
        if PROPERTY not in owner.PropertiesList:
            owner.addProperty('App::PropertyStringList', PROPERTY, 'History')
            owner.setEditorMode(PROPERTY, 2)
        setattr(owner, PROPERTY, [json.dumps([name, [document._history_key(obj) for obj in members]])
                                  for name, members in values])


def create(owner, name, selected):
    ordered = document.history(owner.Document, owner)
    name = name.strip()
    if not name:
        raise ValueError('Enter a group name.')
    blockers = validate(owner, ordered, selected)
    if blockers:
        raise ValueError('\n'.join(blockers.values()))
    return save(owner, (*groups(owner, ordered), (name, [obj for obj in ordered if obj in selected])),
                'Group History items')


def ungroup(owner, members):
    ordered = document.history(owner.Document, owner)
    existing = groups(owner, ordered)
    kept = [(name, objects) for name, objects in existing if objects != members]
    if len(kept) == len(existing):
        raise ValueError('The History group changed. Select it again.')
    save(owner, kept, 'Ungroup History items')
