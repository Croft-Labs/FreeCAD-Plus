# SPDX-License-Identifier: LGPL-2.1-or-later
"""Names belong to definitions; each imported catalog is one naming scope."""
from pathlib import Path
import unicodedata
import FreeCAD as App


def key(label):
    return unicodedata.normalize('NFC', label.strip()).casefold()


def file_label(doc):
    if not doc.FileName:
        return doc.Label
    path = Path(doc.FileName)
    if any(other != doc and other.FileName and Path(other.FileName).name.casefold() == path.name.casefold()
           for other in App.listDocuments().values()):
        return str(path)
    return path.name


def scopes(doc):
    """Include loaded reverse importers, but not unrelated open files."""
    from . import external
    result = []
    for current in App.listDocuments().values():
        roots = [obj for obj in current.Objects if getattr(obj, 'PlusFormat', None) == 'FreeCADPlus.ComponentDocument']
        if len(roots) != 1 or 'Definitions' not in roots[0].PropertiesList:
            continue
        root = roots[0]
        pending, visited = [root], set()
        affected = False
        while pending:
            candidate = pending.pop()
            if candidate in visited:
                continue
            visited.add(candidate)
            if candidate.Document == doc:
                affected = True
                break
            pending.extend(getattr(candidate, 'Imports', ()))
        if affected:
            result.append((root, external.available_definitions(root)))
    return result


def _check(records, scope):
    seen = {}
    for identity, label, owner in records:
        normalized = key(label)
        if not normalized:
            raise ValueError('Choose a nonempty component name unique within this file and all imported files.')
        previous = seen.get(normalized)
        if previous is not None and previous[0] != identity:
            raise ValueError(f'Component name "{label}" conflicts with "{previous[1]}" in '
                             f'{file_label(previous[2])}; the other component is in {file_label(owner)}. '
                             f'Names must be unique within this file and all imported files '
                             f'({file_label(scope)}). Rename one component in its defining file.')
        seen[normalized] = (identity, label, owner)


def check_name(doc, label, definition=None):
    normalized = key(label)
    if not normalized:
        raise ValueError('Choose a nonempty component name unique within this file and all imported files.')
    for root, definitions in scopes(doc):
        # Permit repairing one legacy collision at a time without requiring an
        # unrelated pre-existing collision to be repaired by the same rename.
        records = [(part, part.Label, part.Document) for part in definitions
                   if part != definition and key(part.Label) == normalized]
        _check([*records, (definition if definition is not None else object(), label, doc)], root.Document)


def check_imports(doc, targets):
    from .external import available_definitions
    incoming = [part for root in targets for part in available_definitions(root)]
    from . import part_identity
    for _, definitions in scopes(doc):
        part_identity.check([*definitions, *incoming])


def reserved(doc):
    return {key(part.Label) for _, definitions in scopes(doc) for part in definitions}


def validate_for_save(doc, *, writing=True):
    """Used by native Save/Save As/Save Copy as well as Plus operations."""
    from . import part_identity
    for root, definitions in scopes(doc):
        # Native expression labels stay unique within their document. Display
        # names may repeat, including across independently authored imports.
        _check([(part, part.Label, part.Document) for part in root.Definitions], root.Document)
        part_identity.check(definitions)
        if writing and root.Document == doc:
            from . import document, external, file_contract
            if root.PlusSchema == file_contract.SPLIT_SCHEMA:
                document.validate(doc)
                external.check_saved_targets(root)
                if doc.FileName and Path(doc.FileName).is_file():
                    external._saved(doc)
            part_identity.reserve([(part_identity.auto_number(p), part_identity.number(p))
                                   for p in definitions])


def sync_title(root):
    """Keep the saved document label in sync. The view separately displays its part number."""
    from . import file_contract, part_identity
    if (root.PlusSchema == file_contract.SPLIT_SCHEMA and len(root.Definitions) == 1
            and root.Definitions[0] is not None):
        name = part_identity.name(root.Definitions[0])
        if root.Document.Label != name:
            root.Document.Label = name


class _Observer:
    def __init__(self):
        self.before = {}
        self.reverting = False

    def slotBeforeChangeObject(self, obj, prop):
        if self.reverting or prop not in ('Label', 'Id') or obj.Document.Restoring or obj.Document.Transacting:
            return
        roots = [root for root in obj.Document.Objects if 'Definitions' in root.PropertiesList
                 and getattr(root, 'PlusFormat', None) == 'FreeCADPlus.ComponentDocument']
        if any(obj in root.Definitions for root in roots):
            self.before[obj, prop] = getattr(obj, prop)

    def slotChangedObject(self, obj, prop):
        if self.reverting or (obj, prop) not in self.before:
            return
        previous = self.before.pop((obj, prop))
        try:
            if prop == 'Id':
                from .part_identity import check_number
                from .procurement import valid_number
                suffix=obj.Meta.get('PlusPurchasedSource','')
                if suffix:
                    tail='('+suffix+')'
                    if not obj.Id.endswith(tail):
                        raise ValueError('The source part suffix is managed by PLM.')
                    valid_number(obj.Id[:-len(tail)])
                else:
                    valid_number(obj.Id)
                check_number(obj, obj.Id)
            else:
                check_name(obj.Document, obj.Label, obj)
        except ValueError as error:
            self.reverting = True
            try:
                setattr(obj, prop, previous)
            finally:
                self.reverting = False
            App.Console.PrintError(str(error) + '\n')
            # Reuse existing panel feedback for native property-editor renames.
            import sys
            module = sys.modules.get('freecad_plus.panel')
            if module is not None and module._panel is not None:
                module._panel._message(str(error))

            return
        if prop == 'Label':
            self.sync_document(obj.Document)

    def sync_document(self, doc, *unused):
        # Document.Label itself is outside native object Undo. Resolve it
        # again from the restored definition, never from the storage path.
        if doc.Restoring or doc.Partial:
            return
        for root in doc.Objects:
            if (getattr(root, 'PlusFormat', None) == 'FreeCADPlus.ComponentDocument'
                    and 'Definitions' in root.PropertiesList):
                sync_title(root)
                return

    slotUndoDocument = sync_document
    slotRedoDocument = sync_document
    slotAbortTransaction = sync_document
    slotStartSaveDocument = sync_document

    def slotDeletedObject(self, obj):
        for prop in ('Label', 'Id'):
            self.before.pop((obj, prop), None)


_observer = None


def install():
    global _observer
    if _observer is None:
        _observer = _Observer()
        App.addDocumentObserver(_observer)
