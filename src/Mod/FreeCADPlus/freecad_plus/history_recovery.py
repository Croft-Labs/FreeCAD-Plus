# SPDX-License-Identifier: LGPL-2.1-or-later
"""Read-only, bounded object inventory when strict document projection fails.

No validation exemptions or guessed ownership: every recovered row is diagnostic.
"""
from . import document


def rows(doc, view):
    from .panel import Row, identity
    def row(obj, label=None, children=()):
        return Row(('recovery', identity(obj), label), 'recovery', label or obj.Label,
                   identity(obj), children=tuple(children))
    objects = tuple(doc.Objects)
    if not objects: return ((), (), ()), 'The document has no inspectable objects.'
    roots = [o for o in objects if 'PlusFormat' in o.PropertiesList]
    root = roots[0] if len(roots) == 1 else None
    definitions = tuple(getattr(root, 'Definitions', ())) if root else ()
    active = view.getActiveObject('PlusEdit')
    owned, repeated = set(), set()
    def collect(obj):
        pending = [obj]
        while pending:
            current = pending.pop()
            if current in owned:
                repeated.add(current); continue
            owned.add(current)
            try: pending.extend(document.owned_children(current))
            except (AttributeError, RuntimeError, ReferenceError): pass
    if root: collect(root)
    for definition in definitions: collect(definition)
    unowned = [o for o in objects if o not in owned]
    history = []
    if active is not None:
        history.append(row(active, active.Label + ' — inspection only'))
        if getattr(active, 'Origin', None) is not None:
            history.append(row(active.Origin, 'Coordinate System',
                               [row(o) for o in active.Origin.OriginFeatures]))
        pending = list(getattr(active, 'Group', ())); seen = set()
        while pending and len(seen) < 10000:
            obj = pending.pop(0)
            if obj in seen: continue
            seen.add(obj)
            if obj.TypeId == 'PartDesign::Body':
                pending[0:0] = list(obj.Group)
            elif obj.TypeId != 'App::Link':
                history.append(row(obj))
    issue_objects = unowned or list(repeated)
    issues = [row(o, f'{o.Label} — {o.TypeId}' + (' — outside part ownership' if o in unowned else ''))
              for o in issue_objects[:10000]]
    anchor = root or objects[0]
    if not history and not issues:
        issues = [row(o, f'{o.Label} — {o.TypeId}') for o in objects[:10000]]
    if issues:
        history.append(row(anchor, 'Import needs attention', issues))
    parts = tuple(row(o) for o in definitions) or (row(anchor, doc.Label + ' — inspection only'),)
    assembly = tuple(row(o) for o in getattr(root, 'Group', ())) or (row(anchor, 'Assembly unavailable — inspect document'),)
    detail = '\n'.join(f'{o.Name}: {o.TypeId} — {o.Label}' for o in issue_objects[:10000])
    return (parts, assembly, tuple(history)), detail
