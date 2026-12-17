# SPDX-License-Identifier: LGPL-2.1-or-later
"""Reversible unloaded occurrences in independently stored assemblies.

Keep the actual placement and the Clone's local occurrence path. A geometry-free
local target carries the verified locator in place of all native file links.
"""
import json
from pathlib import Path

import FreeCAD as App

from . import document, file_contract, split_storage


MARKER = 'PlusExcludedSource'


def placeholder(obj):
    return obj is not None and obj.TypeId == 'App::Part' and MARKER in obj.PropertiesList


def decode(text):
    ref = file_contract._reference(file_contract._loads(text))
    if not isinstance(ref.target, file_contract.PartIdentity):
        raise ValueError('Expected an excluded part reference')
    return ref


def reference(obj):
    return decode(split_storage._value(obj, MARKER))


def remember(obj, ref):
    setattr(obj, MARKER, json.dumps(ref.as_record(), sort_keys=True))


def _target(root, source, targets):
    from . import external, part_identity
    doc = root.Document
    ref = file_contract.Reference(split_storage._relative(doc.FileName, source.Document.FileName),
                                  split_storage._identity(external._root(source.Document)))
    # Share one target across a group. Each new exclusion transaction
    # needs its own target so Undo can reload before pasting native links.
    if ref in targets:
        return targets[ref]
    target = doc.addObject('App::Part', 'ExcludedComponent')
    target.addProperty('App::PropertyString', MARKER, 'Component identity')
    remember(target, ref)
    target.setEditorMode(MARKER, 2)
    target.Meta = {'PlusPartName': part_identity.name(source)}
    target.Label = part_identity.name(source)
    target.Id = part_identity.number(source)
    target.Visibility = False
    targets[ref] = target
    return target


def _clones(link):
    from . import derived_geometry as derived
    # Several united inputs can refer to the very same occurrence.
    for obj in dict.fromkeys(link.InList):
        if derived.is_derived(obj) and any(base == link for base, _ in derived.saved_refs(obj)):
            yield obj


def frozen(obj):
    from .derived_geometry import saved_ref, saved_refs, united
    if united(obj):
        from .display import state
        return any(link is not None and link.TypeId == 'App::Link' and state(link)[0] == 'Excluded'
                   for link, _ in saved_refs(obj))
    link, route = saved_ref(obj)
    return (obj.DerivedOperation == 'Clone' and obj.SourceObject is None and route
            and link is not None and link.TypeId == 'App::Link' and placeholder(link.LinkedObject))


def _retarget(link, target):
    placement, transform = link.LinkPlacement, link.LinkTransform
    link.setLink(target)
    link.LinkTransform = transform
    link.LinkPlacement = placement


def detach(root, link, targets):
    from . import derived_geometry as derived
    from . import constraints
    source = link.LinkedObject
    if any(link in joint.OutList for joint in constraints.joints(root.Definitions[0])):
        raise ValueError('Resolve the assembly constraint on this occurrence before excluding it.')
    for obj in list(_clones(link)):
        if (obj.GeometryError or 'Invalid' in obj.State or obj.Shape.isNull()
                or derived.needs_body_repair(obj)):
            raise ValueError('Repair the promoted geometry before excluding this part.')
        from . import physical_material
        physical_material.freeze_material(root.Definitions[0],obj)
        if derived.saved_ref(obj)[0] != link:
            # Further united inputs use only local occurrence paths.
            continue
        if obj.SourceObject != derived.whole_source(root.Definitions[0], derived.saved_ref(obj), admission=False):
            raise ValueError('Repair the promoted geometry before excluding this part.')
        derived.remember_body(obj, obj.SourceObject)
        obj.SourceObject = None
    _retarget(link, _target(root, source, targets))
    split_storage.prune_imports(root)


def restore(root, link, source):
    from . import derived_geometry as derived
    clones = list(_clones(link))
    if source not in root.Imports:
        split_storage._imports(root, [*root.Imports, source])
    _retarget(link, source.Definitions[0])
    for obj in clones:
        if derived.saved_ref(obj)[0] != link:
            obj.touch()
            continue
        try:
            original, kind, _ = derived.evaluate(root.Definitions[0], derived.saved_ref(obj), admission=False)
        except (ValueError, RuntimeError, ReferenceError):
            if obj.GeometryKind != 'body':
                raise
            obj.touch()
            continue
        if obj.GeometryKind == 'body' and (kind != 'body' or
                str(original.ID) != getattr(obj, 'PlusSourceBodyId', str(original.ID))):
            obj.touch()
            continue
        if kind != obj.GeometryKind:
            raise ValueError('The promoted geometry type changed. The part remains excluded.')
        obj.SourceObject = original
        obj.touch()
    split_storage.prune_imports(root)
    # A removed secondary body needs the same in-place History repair as a
    # missing primary body. Let the child load so the user can choose one.
    return [obj for obj in clones if obj.SourceObject is not None and not derived.needs_body_repair(obj)]


def _release(documents):
    """Release only idle hidden dependencies, never a tab or a collection in use."""
    if not App.GuiUp:
        return
    from . import single_tab
    for name, owner in documents:
        if App.listDocuments().get(name) is owner and owner != App.ActiveDocument:
            single_tab._release(name, owner)


class _History:
    """Native Undo stores XLinks by open document name, which can disappear.

    Undo deletes new objects before pasting their old properties. Load the
    checked source at that point so the native links can be resolved again.
    Release idle sources after the reverse change, outside the transaction.
    """
    def __init__(self):
        self.owners = {}

    def slotDeletedDocument(self, doc):
        self.owners.pop(doc.Name, None)

    def slotDeletedObject(self, obj):
        doc = obj.Document
        if (not doc or not doc.Transacting or doc.Name not in self.owners
                or not placeholder(obj)):
            return
        ref = reference(obj)
        if ref not in self.owners[doc.Name]:
            return
        try:
            child = document.open_document(Path(doc.FileName).parent / ref.path,
                                           hidden=True, expected=ref.target)
            self.owners[doc.Name][ref] = (child.Name, child)
        except Exception as error:
            from . import diagnostics
            diagnostics.report(error, event='plus_excluded_undo_error', doc=doc)
            App.Console.PrintError(f'Cannot reload the excluded part. Restore its file and retry. {error}\n')

    def refresh(self, doc):
        records = self.owners.get(doc.Name)
        if not records:
            return
        # Redo of a removal may also delete the last placeholder. The
        # native inbound-link check keeps every live source in use.
        _release(records.values())

    slotUndoDocument = refresh
    slotRedoDocument = refresh


_history = None


def _track(doc, refs):
    global _history
    if not refs or not App.GuiUp:
        return
    if _history is None:
        _history = _History()
        App.addDocumentObserver(_history)
    _history.owners.setdefault(doc.Name, {}).update(refs)


def apply(prepared, label):
    """Preflight any loads before the single parent transaction, including groups."""
    from . import display, external
    doc = prepared[0][0].Document
    before = set(App.listDocuments())
    sources, release, refreshed, refs, targets = {}, {}, [], {}, {}
    loaded = {}
    try:
        for root, link, (kind, _) in prepared:
            if root.PlusSchema != file_contract.SPLIT_SCHEMA or link.TypeId != 'App::Link':
                continue
            target = link.LinkedObject
            if placeholder(target) and kind != 'Excluded':
                ref = reference(target)
                if ref not in loaded:
                    path = Path(doc.FileName).parent / ref.path
                    child = document.open_document(path, hidden=True, expected=ref.target)
                    _, source = external.prepare_import(doc, child)
                    if split_storage._identity(source) != ref.target:
                        raise ValueError('The original excluded part was replaced.')
                    loaded[ref] = source
                    refs[ref] = (child.Name, child)
                sources[link] = loaded[ref]
            elif kind == 'Excluded' and target.Document != doc:
                child = target.Document
                if child.Name not in release:
                    external._saved(child)
                    for part in external.available_definitions(external._root(child)):
                        release[part.Document.Name] = part.Document
                sources[link] = (child.Name, child)
        with document.transaction(doc, label):
            for root, link, value in prepared:
                display.enable(root)
                reinclude = display.state(link)[0] == 'Excluded' and value[0] != 'Excluded'
                display.write_state(link, value, targets=targets)
                if reinclude and link not in sources and link.TypeId == 'App::Link':
                    # Local and legacy occurrences remain loaded. Their display
                    # flags are NoRecompute, so explicitly resume a frozen union.
                    from .derived_geometry import united
                    for clone in _clones(link):
                        if united(clone):
                            clone.touch()
                if link in sources:
                    if value[0] == 'Excluded':
                        refs[reference(link.LinkedObject)] = sources[link]
                    else:
                        refreshed.extend(restore(root, link, sources[link]))
            if refreshed:
                doc.recompute()
                for obj in refreshed:
                    if obj.GeometryError or 'Invalid' in obj.State or obj.Shape.isNull():
                        raise ValueError(obj.GeometryError or 'Could not restore promoted geometry.')
    except Exception:
        _release([(name, item) for name, item in App.listDocuments().items() if name not in before])
        raise
    _track(doc, refs)
    _release(release.items())
