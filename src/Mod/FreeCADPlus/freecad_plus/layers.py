# SPDX-License-Identifier: LGPL-2.1-or-later
"""Design layer membership is local to the defining file, never a dependency."""
from collections import Counter
from dataclasses import dataclass, replace
from functools import cached_property
import json
from uuid import uuid4

import FreeCAD as App

from . import document

BASE = 'base'
CATALOG = 'PlusDesignLayers'
MEMBER = 'PlusLayerId'
BODY = 'PartDesign::Body'


@dataclass(frozen=True)
class Layer:
    key: str
    name: str
    shown: bool = True


def _name(value, rows, except_key=None):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Enter a layer name.')
    value = value.strip()
    if any(r.key != except_key and r.name.casefold() == value.casefold() for r in rows):
        raise ValueError(f'{value} already exists. Enter a different name.')
    return value


def _write(obj, prop, value):
    if prop not in obj.PropertiesList:
        obj.addProperty('App::PropertyString', prop, 'Design layers')
        obj.setEditorMode(prop, 2)
        obj.setPropertyStatus(prop, 'NoRecompute')
    elif obj.getTypeIdOfProperty(prop) != 'App::PropertyString':
        raise ValueError(f'Cannot overwrite {obj.Label}.{prop}.')
    setattr(obj, prop, value)


def _read(root):
    if CATALOG not in root.PropertiesList:
        return BASE, {BASE: Layer(BASE, 'Base')}
    try:
        data = json.loads(getattr(root, CATALOG))
        if data['version'] != 1:
            raise ValueError
        rows = {}
        for entry in data['layers']:
            key, name, shown = entry
            if not isinstance(key, str) or not key or key in rows or type(shown) is not bool:
                raise ValueError
            rows[key] = Layer(key, _name(name, rows.values()), shown)
        if rows[BASE].name != 'Base' or not rows[data['active']].shown:
            raise ValueError
        return data['active'], rows
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError('Invalid Design layer data. No layer changes were made.') from exc


def _units(definition):
    """Yield (pick, assignment owner). A consumed sketch is still independent."""
    def walk(obj, body=None):
        kind = obj.TypeId
        if (kind in ('App::Link', 'Assembly::AssemblyObject', 'App::VarSet', 'App::Origin')
                or 'InstancePatternFormat' in obj.PropertiesList):
            return
        if kind == BODY:
            body = obj
            # A multi-solid Extrude has one visible History row and one recipe.
            for feature in obj.Group:
                if 'ExtrudeIndex' in feature.PropertiesList:
                    source = getattr(feature, 'ExtrudeSource', None)
                    if source is not None and source.Document == obj.Document:
                        primary = source.getParentGeoFeatureGroup()
                        if primary and primary.TypeId == BODY:
                            body = primary
            yield obj, body
            for child in obj.Group:
                yield from walk(child, body)
        else:
            separate = (body is None or obj.isDerivedFrom('Sketcher::SketchObject')
                        or obj.isDerivedFrom('PartDesign::Plane')
                        or obj.isDerivedFrom('PartDesign::Line')
                        or obj.isDerivedFrom('PartDesign::Point'))
            yield obj, obj if separate else body
            if kind == 'PartDesign::Boolean':
                for child in obj.Group:
                    yield from walk(child)
    for obj in definition.Group:
        yield from walk(obj)


class Catalog:
    """A single snapshot. Resolve fresh before editing, including after modal UI."""
    def __init__(self, root):
        self.root = root
        self.active, self.rows = _read(root)

    @cached_property
    def units(self):
        # A Base-only file needs no additional graph walk during normal redraws.
        return {obj: unit for owner in self.root.Definitions for obj, unit in _units(owner)}

    @cached_property
    def counts(self):
        return Counter(self.key(unit) for unit in set(self.units.values()))

    def key(self, obj):
        value = getattr(self.units.get(obj), MEMBER, BASE)
        return value if value in self.rows else BASE

    def checked(self, objects):
        objects = tuple(objects)
        if not objects or any(obj not in self.units for obj in objects):
            raise ValueError('Select model objects in the edited file. Origins and instances cannot move.')
        return tuple(dict.fromkeys(self.units[obj] for obj in objects))

    def _save(self, label, rows, active, assignments=()):
        doc = self.root.Document
        if (self.active, self.rows) != _read(self.root):
            raise ValueError('Layers changed. Reopen the layer command.')
        if not rows[active].shown:
            raise ValueError('Choose a visible active layer first.')
        payload = json.dumps(dict(version=1, active=active,
                                  layers=[[r.key, r.name, r.shown] for r in rows.values()]))
        with document.transaction(doc, label):
            if rows != self.rows or active != self.active:
                _write(self.root, CATALOG, payload)
            for obj, key in assignments:
                _write(obj, MEMBER, key)

    def create(self, name, activate=False):
        key = uuid4().hex
        layer = Layer(key, _name(name, self.rows.values()))
        self._save('New layer', {**self.rows, key: layer}, key if activate else self.active)
        return key

    def rename(self, key, name):
        if key == BASE:
            raise ValueError('Base cannot be renamed.')
        row = self.rows[key]
        name = _name(name, self.rows.values(), key)
        if name != row.name:
            self._save('Rename layer', {**self.rows, key: replace(row, name=name)}, self.active)

    def delete(self, key):
        if key == BASE:
            raise ValueError('Base cannot be deleted.')
        rows = self.rows.copy()
        del rows[key]
        active = BASE if key == self.active else self.active
        if active == BASE:
            rows[BASE] = replace(rows[BASE], shown=True)
        self._save('Delete layer', rows, active,
                   [(unit, BASE) for unit in set(self.units.values()) if self.key(unit) == key])

    def activate(self, key):
        if key != self.active:
            self._save('Change active layer',
                       {**self.rows, key: replace(self.rows[key], shown=True)}, key)

    def visibility(self, key, shown, *, switch_to=None):
        rows = self.rows.copy()
        rows[key] = replace(rows[key], shown=shown)
        active = self.active
        if key == active and not shown:
            if not switch_to or switch_to == key:
                raise ValueError('Choose another active layer before hiding this one.')
            active = switch_to
            rows[active] = replace(rows[active], shown=True)
        if rows != self.rows:
            self._save('Show layer' if shown else 'Hide layer', rows, active)

    def show_all(self):
        if any(not r.shown for r in self.rows.values()):
            self._save('Show all layers', {k: replace(r, shown=True)
                                           for k, r in self.rows.items()}, self.active)

    def move(self, objects, key):
        if key not in self.rows:
            raise ValueError('Choose an existing layer.')
        changes = [(unit, key) for unit in self.checked(objects) if self.key(unit) != key]
        if changes:
            self._save('Move to layer', self.rows, self.active, changes)
        return len(changes)


def hidden_paths(owner, prefix, cache):
    """Contribute view-only masks, including repeated and borrowed occurrences."""
    doc = owner.Document
    if doc not in cache:
        root = doc.getObject('File')
        if root is None or not hasattr(root, 'PlusFormat'):
            from .external import _root
            root = _root(doc)
        cache[doc] = None
        if CATALOG in root.PropertiesList:
            catalog = Catalog(root)
            if any(not r.shown for r in catalog.rows.values()):
                cache[doc] = catalog
    catalog = cache[doc]
    if catalog is None:
        return ()

    def masked(obj):
        return not catalog.rows[catalog.key(obj)].shown

    result = []
    def visit(obj, path):
        if not obj.Visibility:
            return
        path += obj.Name + '.'
        if obj.TypeId == BODY:
            # Never hide the entire branch if a separately layered visible
            # sketch or datum needs traversal in native Group display.
            if masked(obj) and not any(child.Visibility and not masked(child)
                                       for child in obj.Group):
                result.append(path)
                return
            visit(obj.Origin, path)
            for child in obj.Group:
                visit(child, path)
        elif (obj.TypeId == 'App::Origin' or obj in catalog.units) and masked(obj):
            result.append(path)
    visit(owner.Origin, prefix)
    for obj in owner.Group:
        if obj in catalog.units:
            visit(obj, prefix)
    return result


class _NewObjects:
    """Join the creating transaction only after native ownership is established."""
    def __init__(self):
        self.pending = {}

    def slotCreatedObject(self, obj):
        doc = obj.Document
        if not doc or doc.Restoring or doc.Transacting or not doc.HasPendingTransaction:
            return
        root = doc.getObject('File')
        if root is not None and CATALOG in root.PropertiesList and hasattr(root, 'PlusFormat'):
            self.pending.setdefault(doc, set()).add((obj.Name, obj.ID))

    def slotDeletedDocument(self, doc):
        self.pending.pop(doc, None)

    def slotBeforeCloseTransaction(self, abort):
        pending, self.pending = self.pending, {}
        if abort:
            return
        for doc, created in pending.items():
            if not doc.HasPendingTransaction or doc.Restoring or doc.Transacting:
                continue
            root = doc.getObject('File')
            if root is None or CATALOG not in root.PropertiesList:
                continue
            catalog = Catalog(root)
            if catalog.active == BASE:
                continue
            for unit in set(catalog.units.values()):
                if (unit.Name, unit.ID) in created and MEMBER not in unit.PropertiesList:
                    _write(unit, MEMBER, catalog.active)


_observer = None


def install():
    global _observer
    if _observer is None:
        _observer = _NewObjects()
        App.addDocumentObserver(_observer)
