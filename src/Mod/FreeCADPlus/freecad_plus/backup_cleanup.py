# SPDX-License-Identifier: LGPL-2.1-or-later
"""Remove native timestamp backups only on a committed, clean document close.

The GUI deletion signal runs after the native save/discard/cancel decision. It
still exposes Modified, unlike the later application document observer. Nothing
is removed on save alone, on opening a file, or on an unclean process exit.
"""
import os
from pathlib import Path
import stat

import FreeCAD as App
import FreeCADGui as Gui

_saved = {}
_observers = None
_native_extensions = {'.cadprt', '.fcstd'}


def _path(filename):
    return Path(filename).resolve() if filename else None


def _signature(path):
    info = path.stat()
    if not stat.S_ISREG(info.st_mode) or not info.st_size:
        raise OSError('Saved model is not a nonempty regular file')
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


def _warning(error):
    App.Console.PrintWarning('FreeCAD Plus kept a backup because cleanup failed: '
                             + str(error) + '\n')


def _cleanup(path, signature):
    """Match BackupPolicy's exact basename + dot-free stamp + FCBak format."""
    if _signature(path) != signature:
        return
    entries = list(path.parent.iterdir())
    stem = os.path.normcase(path.stem)
    # FCBak names omit the original extension. Never guess which of two
    # same-stem native models owns a backup (e.g. Part.FCStd and Part.cadprt).
    if any(os.path.normcase(p.stem) == stem and p.suffix.lower() in _native_extensions
           and p != path for p in entries):
        return
    prefix = stem + '.'
    for candidate in entries:
        name = os.path.normcase(candidate.name)
        if candidate.suffix.lower() != '.fcbak' or not name.startswith(prefix):
            continue
        stamp = name[len(prefix):-len('.fcbak')]
        if not stamp or '.' in stamp:
            continue
        try:
            # Do not follow symlinks or remove directories/special files.
            if not stat.S_ISREG(candidate.lstat().st_mode):
                continue
            if _signature(path) != signature:
                return
            candidate.unlink()
        except OSError as error:
            _warning(error)


class SaveObserver:
    def slotStartSaveDocument(self, doc, filename):
        # A failed save must invalidate the preceding successful save receipt.
        _saved.pop(doc.Name, None)

    def slotFinishSaveDocument(self, doc, filename):
        try:
            path = _path(filename)
            if (path is not None and path.suffix.lower() in _native_extensions
                    and path == _path(doc.FileName)):
                # Save Copy must not authorize deleting the original's backups.
                _saved[doc.Name] = (path, _signature(path))
        except OSError as error:
            _warning(error)


class CloseObserver:
    def application_closed(self):
        # Native application shutdown validates every close prompt, then emits
        # mainWindowClosed without individually deleting the GUI documents.
        for name in list(App.listDocuments()):
            self.slotDeletedDocument(Gui.getDocument(name))

    def slotDeletedDocument(self, gui_doc):
        doc = gui_doc.Document
        saved = _saved.pop(doc.Name, None)
        if saved is None or gui_doc.Modified or doc.HasPendingTransaction:
            return
        try:
            path, signature = saved
            if path == _path(doc.FileName):
                _cleanup(path, signature)
        except OSError as error:
            _warning(error)


def install():
    global _observers
    if _observers is None:
        _observers = SaveObserver(), CloseObserver()
        App.addDocumentObserver(_observers[0])
        Gui.addDocumentObserver(_observers[1])
        Gui.getMainWindow().mainWindowClosed.connect(_observers[1].application_closed)
