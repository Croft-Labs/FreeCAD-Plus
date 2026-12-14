# SPDX-License-Identifier: LGPL-2.1-or-later
"""Catalog backup and copy-only recovery from Croft PLM preferences."""
from datetime import datetime
import os
from pathlib import Path
from uuid import uuid4

import FreeCAD as App
from PySide6 import QtCore as C, QtWidgets as W

from croft_plm import list_backups, restore_database
from .plm_dialogs import add_row, button, heading, hint, horizontal, table


def _status(label, text, error=False):
    label.setStyleSheet("color:#ae3e22" if error else "")
    label.setText(text)


def _date(item):
    return datetime.fromtimestamp(item["modified"] / 1e9).strftime("%b %d, %Y   %I:%M:%S %p")


def _last_change(item):
    value = item.get("last_change")
    if value:
        try:
            return datetime.fromisoformat(value).astimezone().strftime("%b %d, %I:%M %p")
        except ValueError:
            pass
    return "—"


class _VaultTask(C.QThread):
    """Only use independent SQLite connections here. The live catalog stays on the GUI thread."""
    def __init__(self, operation):
        super().__init__()
        self.operation = operation
        self.error = None

    def run(self):
        try:
            self.result = self.operation()
        except Exception as exc:
            self.error = exc


class _Dialog(W.QDialog):
    def __init__(self, parent, title, width, height):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(width, height)
        self.body = W.QVBoxLayout(self)
        self.body.setContentsMargins(24, 20, 24, 20)
        self.body.setSpacing(12)

    def run_io(self, operation):
        # Keep painting during cloud reads and hash verification. A restore
        # must finish or fail before this modal window can be dismissed.
        worker = _VaultTask(operation)
        loop = C.QEventLoop()
        worker.finished.connect(loop.quit, C.Qt.QueuedConnection)
        self.setEnabled(False)
        W.QApplication.setOverrideCursor(C.Qt.WaitCursor)
        try:
            worker.start()
            loop.exec(C.QEventLoop.ExcludeUserInputEvents)
            worker.wait()
            if worker.error:
                raise worker.error
            return worker.result
        finally:
            W.QApplication.restoreOverrideCursor()
            self.setEnabled(True)


class Backups(_Dialog):
    def __init__(self, parent, vault, catalog):
        super().__init__(parent, "Backups and recovery", 920, 558)
        self.catalog = catalog
        self.recovered = None
        self.vault = None
        self.entries = []
        body = self.body
        body.setSpacing(13)
        self.backup = button("Back up now", self.save_backup)
        body.addLayout(horizontal(heading(self.windowTitle(), 22), None, self.backup))
        self.location = W.QLineEdit(vault)
        self.location.setReadOnly(True)
        self.location.setAccessibleName("Vault folder")
        self.location.setMinimumHeight(31)
        body.addLayout(horizontal(heading("Vault", 14), self.location, button("Browse…", self.browse),
                                  button("Refresh", self.refresh)))
        self.note = hint("")
        self.note.setForegroundRole(self.foregroundRole())
        body.addWidget(self.note)
        self.list = table(["Backup time", "Last change", "Revisions", "Changes", "Checkouts", "Status"], 0)
        self.list.setAccessibleName("Catalog backups, newest first")
        self.list.horizontalHeader().setMinimumSectionSize(104)
        self.list.horizontalHeader().setSectionResizeMode(1, W.QHeaderView.Fixed)
        self.list.setColumnWidth(1, 170)
        self.list.setMinimumHeight(245)
        body.addWidget(self.list, 1)
        self.message = hint("")
        self.message.setForegroundRole(self.foregroundRole())
        self.message.setMinimumHeight(40)
        body.addWidget(self.message)
        self.restore = button("Review restore…", self.review, True)
        body.addLayout(horizontal(hint("All times are local."), None, button("Close", self.reject), self.restore))
        self.list.itemSelectionChanged.connect(self.changed)
        self.refresh()

    def browse(self):
        path = W.QFileDialog.getExistingDirectory(self, "Choose the managed vault", self.location.text())
        if path:
            self.location.setText(path)
            self.refresh()

    def refresh(self, saved=None):
        current = self.selection()
        preferred = saved or (current and current["path"])
        self.list.setRowCount(0)
        self.entries = []
        self.restore.setEnabled(False)
        self.backup.setEnabled(False)
        self.vault = None
        _status(self.note, "Reading backups…")
        _status(self.message, "")
        try:
            root = Path(self.location.text())
            if not root.is_absolute():
                raise ValueError("Choose the folder containing your Croft PLM vault.")
            self.vault = root.resolve()
            vault = self.vault
            self.entries = self.run_io(lambda: list_backups(vault))
        except Exception as exc:
            _status(self.note, "Backup saved. Refresh failed." if saved else "Vault unavailable.", True)
            _status(self.message, f"Check the vault folder and refresh. {exc}", True)
            return
        active = self.catalog is not None and self.vault == self.catalog.vault.root
        self.backup.setEnabled(active)
        if saved:
            _status(self.note, "Backup saved to the vault. Your working files are unchanged.")
        elif active:
            _status(self.note, "The catalog tracks checked-in revisions. Keep the vault for CAD files "
                               "and your working folders for edits.")
        else:
            _status(self.note, "No active catalog in this vault. Select a backup to recover a copy.")
        index = 0
        for i, item in enumerate(self.entries):
            error = item["error"]
            values = [_date(item), _last_change(item)]
            values.extend(item.get(key, "—") for key in ("revisions", "changes", "checkouts"))
            values.append("Unreadable" if error else "Available")
            add_row(self.list, values, i)
            self.list.item(i, 0).setToolTip(str(item["path"]))
            for col in (2, 3, 4):
                self.list.item(i, col).setTextAlignment(C.Qt.AlignCenter)
            if error:
                self.list.item(i, 5).setForeground(C.Qt.darkRed)
            if item["path"] == preferred:
                index = i
        if self.entries:
            self.list.selectRow(index)
        else:
            _status(self.message, "No backups found in this vault. Check the folder and refresh.")

    def selection(self):
        row = self.list.currentRow()
        if 0 <= row < len(self.entries) and self.list.selectionModel().isRowSelected(row):
            return self.entries[row]

    def changed(self):
        item = self.selection()
        self.restore.setEnabled(bool(item and not item["error"]))
        if not item:
            _status(self.message, "Select a catalog backup.")
        elif item["error"]:
            _status(self.message, f"Cannot read this backup. Check vault sync and refresh or select another "
                                  f"backup. {item['error']}", True)
        else:
            _status(self.message, "Restore creates a separate local database. FreeCAD verifies the selected "
                                  "backup and its CAD files before saving the copy.")

    def save_backup(self):
        if self.catalog is None or self.catalog.vault.root != self.vault:
            return
        try:
            saved = self.catalog.backup()
        except Exception as exc:
            _status(self.note, f"Backup failed. Check the vault and retry. {exc}", True)
            return
        self.refresh(saved)

    def review(self):
        item = self.selection()
        if not item or item["error"]:
            return
        dialog = RestoreCopy(self, item, self.vault)
        try:
            if dialog.exec() and dialog.recovered:
                self.recovered = dialog.recovered
                self.accept()
        finally:
            dialog.deleteLater()


class RestoreCopy(_Dialog):
    def __init__(self, parent, item, vault):
        super().__init__(parent, "Restore a backup", 718, 408)
        self.item = item
        self.vault = vault
        self.active_vault = parent.catalog.vault.root if parent.catalog else None
        self.recovered = None
        layout = self.body
        layout.addWidget(heading(self.windowTitle(), 22))
        info = W.QGroupBox("Selected backup")
        lines = W.QVBoxLayout(info)
        lines.addWidget(heading(_date(item), 16))
        lines.addWidget(W.QLabel(f"{item['revisions']} revisions     /     {item['changes']} changes"
                                f"     /     {item['checkouts']} checked out"))
        folder = W.QLabel(str(vault))
        folder.setWordWrap(True)
        folder.setTextFormat(C.Qt.PlainText)
        lines.addWidget(folder)
        layout.addWidget(info)
        layout.addWidget(heading("New local database", 15))
        local = Path(os.environ.get("LOCALAPPDATA") or App.getUserAppDataDir())
        name = datetime.now().strftime("%Y-%m-%d_%H%M%S_") + uuid4().hex[:6]
        self.path = W.QLineEdit(str(local / "Croft PLM" / "Recovery" / name / "catalog.sqlite"))
        self.path.setAccessibleName("New local database")
        self.path.setMinimumHeight(31)
        layout.addLayout(horizontal(self.path, button("Browse…", self.browse)))
        layout.addWidget(hint("Choose an unused file outside synced folders. Your current catalog will stay active."))
        warning = W.QLabel("The backup retains checkout paths. Edits made since the last check-in remain "
                           "in the original working files.")
        warning.setWordWrap(True)
        layout.addWidget(warning)
        self.message = hint("")
        layout.addWidget(self.message)
        layout.addStretch()
        self.submit = button("Restore copy", self.restore, True)
        layout.addLayout(horizontal(None, button("Cancel", self.reject), self.submit))

    def browse(self):
        path, _ = W.QFileDialog.getSaveFileName(self, "New local database", self.path.text(),
                                                "SQLite database (*.sqlite *.db)", "",
                                                W.QFileDialog.DontConfirmOverwrite)
        if path:
            self.path.setText(path)

    def restore(self):
        destination = Path(self.path.text().strip())
        source = self.item["path"]
        try:
            if not destination.is_absolute() or destination.suffix.lower() not in (".sqlite", ".db"):
                raise ValueError("Choose an absolute local path ending in .sqlite or .db.")
            if os.path.lexists(destination):
                raise ValueError("That path already exists. Choose a new filename.")
            resolved = destination.resolve()
            if self.active_vault and resolved.is_relative_to(self.active_vault):
                raise ValueError("Choose a destination outside the managed vault.")
            if source.stat().st_mtime_ns != self.item["modified"] or source.resolve() != source:
                raise ValueError("This backup changed. Cancel and refresh the list.")
            _status(self.message, "Verifying the catalog and its CAD files…")
            vault = self.vault
            self.recovered = self.run_io(lambda: restore_database(source, destination, vault))
        except Exception as exc:
            _status(self.message, f"Restore failed. {exc}", True)
            return
        _status(self.message, "The recovered copy is ready.")
        if self.confirm():
            self.accept()
        else:
            self.reject()

    def confirm(self):
        dlg = _Dialog(self, "Catalog restored", 690, 292)
        layout = dlg.body
        layout.addWidget(heading(dlg.windowTitle(), 22))
        layout.addWidget(W.QLabel("FreeCAD verified the backup and its CAD files and saved a new local database."))
        field = W.QLineEdit(str(self.recovered))
        field.setReadOnly(True)
        field.setMinimumHeight(32)
        layout.addWidget(field)
        note = W.QLabel("Your current catalog is unchanged. To switch, close open documents, "
                        "choose Use in Preferences, then click Apply.")
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.addStretch()
        layout.addLayout(horizontal(None, button("Keep current catalog", dlg.reject),
                                    button("Use in Preferences", dlg.accept, True)))
        return dlg.exec()
