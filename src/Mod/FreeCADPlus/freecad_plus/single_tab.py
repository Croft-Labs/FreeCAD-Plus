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
    from . import isolation
    session = isolation.current(editing._view(host))
    if session and session.catalog is not None and session.definition() == current == part:
        return part.Document.Name
    if current != part or part not in external.available_definitions(root):
        raise ValueError("The component Edit context is stale")
    return part.Document.Name


_members = {}


def track_member(host, owner, opened):
    """Only clean up hidden documents opened here, shared across host tabs."""
    if opened or owner.Name in _members:
        _members.setdefault(owner.Name, set()).add(host.Name)


def release_hidden(owner):
    if owner is None or owner.InList or owner.HasPendingTransaction:
        return
    import FreeCADGui as Gui
    gui = Gui.getDocument(owner.Name)
    if gui.mdiViewsOfType("Gui::View3DInventor"):
        return
    if gui.Modified:
        # Unlike a physical dependency, a collection member is not in the
        # host's native close prompt. Keep its edits accessible in a tab.
        from .collection_panel import _visible
        _visible(owner)
    else:
        App.closeDocument(owner.Name)


def _release(name, owner):
    if name not in _members and App.listDocuments().get(name) is owner:
        release_hidden(owner)


class _Observer:
    def slotDeletedDocument(self, doc):
        from PySide6 import QtCore
        _members.pop(doc.Name, None)
        for name, hosts in list(_members.items()):
            hosts.discard(doc.Name)
            if hosts:
                continue
            del _members[name]
            owner = App.listDocuments().get(name)
            if owner is not None:
                QtCore.QTimer.singleShot(0, lambda n=name, o=owner: _release(n, o))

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
