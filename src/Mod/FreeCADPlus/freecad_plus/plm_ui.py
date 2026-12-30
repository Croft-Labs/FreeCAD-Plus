# SPDX-License-Identifier: LGPL-2.1-or-later
"""Opt-in FreeCAD entry points. Never load the catalog during unmanaged use."""
import os
from pathlib import Path

import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore as C, QtWidgets as W


WRITE_ACTIONS = frozenset({
    "Abandon", "Available Updates", "Check In", "Check Out", "Duplicate",
    "Import", "New Part", "Obsolete", "Release", "Replace Revision",
    "Resume New", "Revise", "Save Collection…",
})


def preferences():
    return App.ParamGet("User parameter:BaseApp/Preferences/Mod/FreeCADPlus/CroftPLM")


def enabled():
    return preferences().GetBool("Enabled", False)


class Preferences:
    def __init__(self):
        self.form = W.QWidget()
        self.form.setWindowTitle("Croft PLM")
        body = W.QVBoxLayout(self.form)
        body.setSpacing(14)
        self.enable = W.QCheckBox("Enable Croft PLM in FreeCAD Plus")
        body.addWidget(self.enable)
        self.storage = W.QGroupBox("Storage")
        grid = W.QGridLayout(self.storage)
        self.vault, self.database = W.QLineEdit(), W.QLineEdit()
        self.vault.setPlaceholderText("Enter a new folder or choose an existing Croft PLM vault")
        for i, (key, field) in enumerate((("Managed files", self.vault), ("Local database", self.database))):
            grid.addWidget(W.QLabel(key), i, 0)
            grid.addWidget(field, i, 1)
            browse = W.QPushButton("Browse…")
            browse.clicked.connect(lambda checked=False, f=field: self.browse(f))
            grid.addWidget(browse, i, 2)
        info = W.QLabel("The vault may be on Google Drive. Keep the live SQLite file on this computer, "
                        "outside synced folders. For a new catalog, enter a new folder under an "
                        "existing directory or choose an empty folder.")
        info.setWordWrap(True)
        grid.addWidget(info, 2, 0, 1, 3)
        body.addWidget(self.storage)
        self.options = W.QGroupBox("Workflow")
        choices = W.QVBoxLayout(self.options)
        self.flags = {}
        for key, text in (("Auto", "Assign part numbers automatically for New Part"),
                          ("Backup", "Back up after each check-in and lifecycle change")):
            box = W.QCheckBox(text)
            choices.addWidget(box)
            self.flags[key] = box
        note = W.QLabel("Save writes working files. Check In records a snapshot. Closing a changed catalog "
                        "also backs it up to the vault.")
        note.setWordWrap(True)
        choices.addWidget(note)
        body.addWidget(self.options)
        self.backups = W.QPushButton("Backups && Recovery…")
        self.backups.clicked.connect(self.show_recovery)
        self.backups.setMinimumHeight(32)
        row = W.QHBoxLayout()
        row.addWidget(self.backups)
        tip = W.QLabel("Back up the active catalog. Recovery is available even when Croft PLM is disabled.")
        tip.setWordWrap(True)
        row.addWidget(tip, 1)
        row.setSpacing(14)
        body.addLayout(row)
        body.addStretch()
        self.enable.toggled.connect(self.storage.setEnabled)
        self.enable.toggled.connect(self.options.setEnabled)
        self.loadSettings()

    def show_recovery(self):
        # Explicit recovery also works after a failed startup or with PLM off.
        from .plm_recovery import Backups
        catalog = _controller.library.catalog if _controller else None
        dialog = Backups(self.form, self.vault.text().strip(), catalog)
        try:
            if dialog.exec() and dialog.recovered:
                self.vault.setText(str(dialog.vault))
                self.database.setText(str(dialog.recovered))
                self.enable.setChecked(True)
                self._recovered = dialog.recovered
        finally:
            dialog.deleteLater()

    def browse(self, field):
        folder = W.QFileDialog.getExistingDirectory(self.form, "Select folder", field.text() if field is self.vault
                                                    else str(Path(field.text()).parent))
        if folder:
            field.setText(folder if field is self.vault else str(Path(folder) / "catalog.sqlite"))

    def loadSettings(self):
        self._recovered = None
        p = preferences()
        self.enable.setChecked(enabled())
        self.storage.setEnabled(enabled())
        self.options.setEnabled(enabled())
        self.vault.setText(p.GetString("Vault", ""))
        local = Path(os.environ.get("LOCALAPPDATA") or App.getUserAppDataDir())
        self.database.setText(p.GetString("Database", str(local / "Croft PLM" / "catalog.sqlite")))
        for key, box in self.flags.items():
            box.setChecked(p.GetBool(key, True))

    def saveSettings(self):
        p = preferences()
        active = self.enable.isChecked()
        if active:
            try:
                database = self.database.text().strip()
                recovering = self._recovered is not None and Path(database) == self._recovered
                if recovering and App.listDocuments():
                    raise ValueError("Close open documents before switching to a restored catalog.")
                start(self.vault.text().strip(), database, setup=not recovering and not enabled())
                self._recovered = None
            except Exception as exc:
                W.QMessageBox.warning(self.form, "Croft PLM settings unchanged", str(exc))
                self.loadSettings()
                return
            p.SetString("Vault", str(_controller.library.catalog.vault.root))
            p.SetString("Database", str(_controller.library.catalog.vault.database))
        elif not enabled():
            return
        else:
            stop()
        for key, box in self.flags.items():
            p.SetBool(key, box.isChecked())
        p.SetBool("Enabled", active)
        C.QTimer.singleShot(0, refresh)


_controller = None


def save_snapshot_document(name, include_children=True):
    if _controller is None:
        return None
    return _controller.save_snapshot_document(App.getDocument(name), include_children=include_children)


def open_checkout_assembly(path):
    if _controller is not None:
        return _controller.resume_assembly(path)
    return NotImplemented


def refresh():
    from . import toolbars
    if toolbars._controller:
        toolbars._controller.refresh()


def start(vault, database, *, setup=False):
    global _controller
    if not vault or not database or not Path(database).is_absolute() or not Path(vault).is_absolute():
        raise ValueError("Choose a vault folder and an absolute path for the local database.")
    root, local = Path(vault), Path(database)
    # Only first-time setup may create the last directory, via Vault.bind.
    # A missing sync root or disconnected catalog must never be recreated on startup.
    if setup and not root.is_dir() and not os.path.lexists(local):
        if os.path.lexists(root) or not root.parent.is_dir():
            raise ValueError("Enter a new vault folder under an existing directory.")
    elif not root.is_dir() or (not setup and not local.is_file()):
        raise ValueError("Vault or catalog unavailable. Check Edit → Preferences → Croft PLM.")
    old = _controller.library.catalog if _controller else None
    if old is not None:
        if old.vault.database == Path(database).resolve() and old.vault.root == Path(vault).resolve():
            old.vault.bind(old.workspace)
            return _controller
    from . import plm, plm_work
    catalog = plm.open_catalog(vault, database=database)
    previous = None
    if (old is not None and not old.read_only and catalog.read_only
            and catalog.workspace == old.workspace):
        # The candidate has passed validation. Release our writer lease before
        # reopening it so switching to a recovered copy can enable editing.
        previous = (str(old.vault.root), str(old.vault.database))
        catalog.close()
        catalog = None
        stop()
    try:
        if catalog is None:
            catalog = plm.open_catalog(vault, database=database)
        library = plm_work.Library(catalog, preferences())
        from .plm_controller import Controller
        new = Controller(library)
    except Exception as error:
        if catalog is not None:
            catalog.close()
        if previous is not None:
            try:
                start(*previous)
            except Exception as recovery_error:
                raise ValueError(f"{error}\nCould not reconnect the previous catalog: {recovery_error}") from error
        raise
    stop()
    _controller = new
    new.sync_workspace_tools()
    return new


def stop():
    global _controller
    if _controller:
        current, _controller = _controller, None
        try:
            current.close()
        except Exception as exc:
            App.Console.PrintError(f"Croft PLM close or backup failed: {exc}\n")


def launch(name, row=None, startup=False):
    if not enabled():
        return
    try:
        p = preferences()
        ctrl = _controller or start(p.GetString("Vault"), p.GetString("Database"))
        if name:
            ctrl.dispatch(name, component=row)
    except Exception as exc:
        if startup:
            App.Console.PrintError(f"Croft PLM unavailable: {exc}\n")
        else:
            W.QMessageBox.warning(Gui.getMainWindow(), "Croft PLM", str(exc))


def launch_start_page():
    if enabled():
        p = preferences()
        vault = p.GetString("Vault")
        database = p.GetString("Database")
        if vault and database:
            try:
                controller = _controller or start(vault, database)
                controller.show_workspace()
                return
            except Exception as exc:
                App.Console.PrintError(f"Croft PLM unavailable: {exc}\n")
    import StartGui  # Registers Start_Start.
    Gui.runCommand("Start_Start")


def install():
    # Preferences looks up its category icon by normalized page name.
    key = "preferences-croft_plm"
    if not Gui.isIconCached(key) and C.QFile.exists(":/icons/document-open.svg"):
        Gui.addIcon(key, ":/icons/document-open.svg")
    Gui.addPreferencePage(Preferences, "Croft PLM")
    app = W.QApplication.instance()
    app.setProperty("FreeCADPlusManagesStartPage", True)
    app.aboutToQuit.connect(stop)
    C.QTimer.singleShot(600, launch_start_page)


def context(menu, actions):
    if not enabled():
        return
    actions[menu.addAction("Show in Croft PLM")] = lambda row: launch("Browser", row)


_GROUPS = (
    ("Manage", (("Projects", "Dir"), ("Search", "FileDialogContentsView"),
                ("Import", "ArrowDown"))),
    ("Component", (("New Part", "File"), ("Open", "DialogOpenButton"), ("Properties", "FileDialogInfoView"),
                   ("Duplicate", "FileDialogNewFolder"))),
    ("Lifecycle", (("Effectivity", "FileDialogDetailedView"),)),
    ("Assembly", (("BOM", "FileDialogListView"), ("Where Used", "ArrowUp"),
                  ("Available Updates", "BrowserReload"), ("Replace Revision", "ArrowRight"))),
    ("Review", (("Compare", "FileDialogDetailedView"), ("Change History", "FileDialogInfoView"),
                ("Change Sets", "Dir"), ("Resume New", "DialogOpenButton"))),
    ("Exchange", (("Export Package", "DriveHD"),)),
)


def tool(name, icon, large=False):
    widget = W.QToolButton()
    widget.setObjectName("Croft" + name.replace(" ", ""))
    widget.setAutoRaise(True)
    widget.setText(name)
    widget.setToolTip("Croft PLM  /  " + name)
    if name in WRITE_ACTIONS:
        widget.setProperty("CroftWriteAction", True)
        widget.setEnabled(not (_controller and _controller.c.read_only))
    widget.setIcon(widget.style().standardIcon(getattr(W.QStyle, "SP_" + icon + "Icon", None)
                                               or getattr(W.QStyle, "SP_" + icon)))
    widget.setIconSize(C.QSize(31, 31) if large else C.QSize(16, 16))
    widget.setToolButtonStyle(C.Qt.ToolButtonTextUnderIcon if large else C.Qt.ToolButtonTextBesideIcon)
    widget.clicked.connect(lambda checked=False: launch(name))
    return widget


def common(row):
    if enabled():
        widget = tool("Browser", "DirOpen")
        widget.setText("Croft PLM")
        row.addWidget(widget)
        if _controller:
            C.QTimer.singleShot(0, _controller.sync_workspace_tools)


def page(row):
    for title, entries in _GROUPS:
        panel = W.QWidget()
        grid = W.QGridLayout(panel)
        grid.setContentsMargins(6, 0, 6, 0)
        grid.setSpacing(1)
        for i, (name, icon) in enumerate(entries):
            if not i:
                grid.addWidget(tool(name, icon, True), 0, 0, 3, 1)
            else:
                grid.addWidget(tool(name, icon), i - 1, 1, C.Qt.AlignLeft)
        caption = W.QLabel(title)
        caption.setAlignment(C.Qt.AlignCenter)
        grid.addWidget(caption, 3, 0, 1, 2)
        row.addWidget(panel)
        line = W.QFrame()
        line.setFrameShape(W.QFrame.VLine)
        row.addWidget(line)
