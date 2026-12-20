# SPDX-License-Identifier: LGPL-2.1-or-later
"""Exercise native FreeCAD Plus save controls with independent .cadprt fixtures."""

import json
from pathlib import Path
import time
import traceback
import zipfile

import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore, QtTest, QtWidgets

from freecad_plus import document, ui_modes
from ui_events import Ui


def archive_has_label(path, label):
    with zipfile.ZipFile(path) as archive:
        return any(
            label.encode("ascii") in archive.read(name)
            for name in archive.namelist()
            if name.endswith("Document.xml")
        )


def save_as(ui, destination):
    def type_filename(dialog):
        if not isinstance(dialog, QtWidgets.QFileDialog):
            raise AssertionError(f"Expected a file chooser, got {dialog.windowTitle()}")
        editor = dialog.findChild(QtWidgets.QLineEdit, "fileNameEdit")
        if editor is None:
            raise AssertionError("File chooser has no filename field")
        if Path(dialog.directory().absolutePath()).resolve() != destination.parent.resolve():
            raise AssertionError("Save As did not open in the original document's directory")
        ui.click(editor)
        QtTest.QTest.keyClick(editor, QtCore.Qt.Key_A, QtCore.Qt.ControlModifier)
        QtTest.QTest.keyClicks(editor, destination.name)
        if editor.text() != destination.name:
            raise AssertionError("File chooser did not receive the typed filename")
        buttons = dialog.findChild(QtWidgets.QDialogButtonBox)
        accept = next(
            (button for button in buttons.buttons()
             if buttons.buttonRole(button) == QtWidgets.QDialogButtonBox.AcceptRole),
            None,
        ) if buttons is not None else None
        if accept is None:
            raise AssertionError("File chooser has no Save button")
        ui.click(accept)

    ui.dialog_after(lambda: ui.menu("&File", "Std_SaveAs"), type_filename)


def check_save(ui, directory, route):
    directory.mkdir()

    def record(message):
        with (directory / "steps.log").open("a", encoding="utf-8") as log:
            print(message, file=log)

    timeout = QtCore.QTimer()
    timeout.setSingleShot(True)
    blocked = []

    def dismiss_blocker():
        widget = (QtWidgets.QApplication.activeModalWidget()
                  or QtWidgets.QApplication.activePopupWidget())
        if widget is not None:
            blocked.append(widget.windowTitle() or widget.objectName())
            widget.grab().save(str(directory / "blocked.png"))
            if isinstance(widget, QtWidgets.QDialog):
                widget.reject()
            else:
                widget.close()

    timeout.timeout.connect(dismiss_blocker)
    doc = document.new_document("Save Fixture")
    try:
        probe = document.validate(doc).Definitions[0].newObject("Part::Box", "SaveProbe")
        probe.Label = "UI fixture before save"
        doc.recompute()
        original = directory / "original.cadprt"
        record("Saving fixture baseline")
        document.save_document(doc, original)
        before = original.read_bytes()
        marker = "UI fixture after save"
        probe.Label = marker
        doc.recompute()
        record("Waiting for document controls")
        QtTest.QTest.qWait(100)
        if App.ActiveDocument != doc:
            raise AssertionError("The disposable CAD document is not active")

        destination = original
        timeout.start(8000)
        record(f"Sending input via {route}")
        if route == "file-menu":
            ui.menu("&File", "Std_Save")
        elif route == "toolbar":
            ui.toolbar("Std_Save")
        elif route == "ctrl-s":
            viewport = Gui.activeDocument().activeView().graphicsView().viewport()
            viewport.setFocus()
            ui.shortcut(QtCore.Qt.Key_S, QtCore.Qt.ControlModifier)
        elif route == "save-as":
            destination = directory / "saved-as.cadprt"
            save_as(ui, destination)

        record("Checking the saved archive")
        if blocked:
            raise AssertionError(f"Unexpected window blocked the save: {blocked[0]}")
        if not destination.is_file() or not archive_has_label(destination, marker):
            raise AssertionError(f"Edited label was not saved to {destination.name}")
        if Path(doc.FileName).resolve() != destination.resolve():
            raise AssertionError(f"Active document path did not follow {destination.name}")
        if route == "save-as" and original.read_bytes() != before:
            raise AssertionError("Save As changed the original archive")
    except Exception:
        popup = QtWidgets.QApplication.activePopupWidget()
        panel = QtWidgets.QApplication.activeModalWidget() or popup or ui.main
        panel.grab().save(str(directory / "failure.png"))
        if popup is not None:
            popup.close()
        raise
    finally:
        timeout.stop()
        App.closeDocument(doc.Name)


def run(output):
    result = {"ok": False, "freecad": list(App.Version()), "checks": []}
    try:
        App.ParamGet("User parameter:BaseApp/Preferences/Dialog").SetBool("DontUseNativeDialog", True)
        App.ParamGet("User parameter:BaseApp/Preferences/Document").SetBool("DisableVersionCheckOnSave", True)
        QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_DontUseNativeDialogs, True)
        Gui.activateWorkbench("PartDesignWorkbench")
        ui_modes.apply_modes()
        ui = Ui(Gui.getMainWindow())
        if App.listDocuments():
            raise AssertionError("The isolated test instance must start without open documents")
        for route in ("file-menu", "toolbar", "ctrl-s", "save-as"):
            check = {"name": route}
            started = time.monotonic()
            try:
                check_save(ui, output / route, route)
            except Exception:
                check.update(status="fail", error=traceback.format_exc())
            else:
                check.update(status="pass")
            check["seconds"] = round(time.monotonic() - started, 3)
            result["checks"].append(check)
            (output / "results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        result["ok"] = all(check["status"] == "pass" for check in result["checks"])
    except Exception:
        result["error"] = traceback.format_exc()
    finally:
        (output / "results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        QtCore.QTimer.singleShot(0, QtWidgets.QApplication.quit)


def start(output):
    QtCore.QTimer.singleShot(1500, lambda: run(Path(output)))
