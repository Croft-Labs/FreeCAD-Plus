# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native single-tab command routing for independently stored components."""

import FreeCAD as App

from . import file_contract


def _split(root):
    return (getattr(root, "PlusFormat", None) == file_contract.PART_FORMAT
            and getattr(root, "PlusSchema", None) == file_contract.SPLIT_SCHEMA)


def save_target(host):
    """Resolve the view's explicit Edit target without opening or switching tabs."""
    from . import editing, external

    root = external._root(host)
    if not _split(root):
        return host.Name
    current, parent, sub = editing._view(host).getActiveObject(editing._KEY, False)
    if current == parent == root and not sub:
        return host.Name  # Explicit file-level edit.
    if current is None or parent is None:
        raise ValueError("The component Edit context is stale. Select Edit again before saving.")
    part, _ = editing.context_path(host, allow_native=True)
    if current != part or part not in external.available_definitions(root):
        raise ValueError("The component Edit context is stale")
    return part.Document.Name


class _Observer:
    # Native Undo/Redo groups the hidden owner's transaction with a marker
    # on the visible tab. Recompute only once the whole group has finished.
    def refresh(self, *args):
        host = App.ActiveDocument
        if (host is not None and not host.Restoring and not host.HasPendingTransaction
                and _split(host.getObject("File")) and host.mustExecute()):
            host.recompute()

    slotCloseTransaction = refresh
    slotUndo = refresh
    slotRedo = refresh


_observer = None


def install():
    global _observer
    if _observer is None:
        _observer = _Observer()
        App.addDocumentObserver(_observer)
