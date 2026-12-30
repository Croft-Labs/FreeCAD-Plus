# SPDX-License-Identifier: LGPL-2.1-or-later
"""Exercise native FreeCAD Plus save controls with independent .cadprt fixtures."""

import json
import os
from pathlib import Path
import time
import traceback
import zipfile

import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore, QtTest, QtWidgets

from freecad_plus import document, ui_modes
from ui_events import Ui


def progress(output, event, **fields):
    # This journal carries fixed workflow labels and exception types only.
    with (output / "progress.jsonl").open("a", encoding="utf-8") as journal:
        print(json.dumps({"event": event, "unix_time": time.time(), **fields}), file=journal)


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


def check_file_menu(ui):
    bar = ui.main.menuBar()
    entry = ui.action(bar, "&File")
    ui.click(bar, bar.actionGeometry(entry))
    popup = QtWidgets.QApplication.activePopupWidget()
    if popup is None or popup != entry.menu():
        raise AssertionError("The File menu did not open")
    QtTest.QTest.keyClick(popup, QtCore.Qt.Key_Escape)
    if popup.isVisible():
        raise AssertionError("Escape did not close the File menu")


def check_task_footer(ui, output):
    from freecad_plus.task_panel import controls

    overlay = os.environ.get("PLUS_TEST_MODULE_PATH")
    if overlay and not Path(controls.__file__).resolve().is_relative_to(Path(overlay).resolve()):
        raise AssertionError("The task controls were not loaded from the source overlay")
    # Set up a short window and a disposable document before opening the task.
    ui.main.showNormal()
    ui.main.resize(1200, 560)
    doc = document.new_document("Task footer fixture")
    try:
        QtTest.QTest.qWait(300)
        ui.toolbar("PartDesign_Pad")
        QtTest.QTest.qWait(350)
        body = next((widget for widget in ui.main.findChildren(
            QtWidgets.QScrollArea, "PlusTaskBodyScrollArea") if widget.isVisible()), None)
        if body is None:
            raise AssertionError("Extrude's scrollable fields did not open")
        actions = {button.text(): button for button in body.parentWidget().findChildren(
            QtWidgets.QPushButton) if button.isVisible() and not body.isAncestorOf(button)}
        buttons = [actions[label] for label in ("Done", "Apply", "Cancel")]

        def action_positions():
            positions = []
            for button in buttons:
                window = button.window()
                point = button.mapTo(window, button.rect().center())
                hit = window.childAt(point)
                if hit != button and (hit is None or not button.isAncestorOf(hit)):
                    raise AssertionError(f"{button.text()} is clipped or covered")
                positions.append(point)
            return positions

        scroll = body.verticalScrollBar()
        if scroll.maximum() <= scroll.minimum() or not scroll.isVisible():
            raise AssertionError("The task fields do not overflow the test window")
        before = action_positions()
        old_value = scroll.value()
        ui.click(scroll, QtCore.QRect(0, scroll.height() - 14, scroll.width(), 12))
        QtTest.QTest.qWait(150)
        if scroll.value() == old_value or action_positions() != before:
            raise AssertionError("The fields and completion actions did not scroll independently")
        body.parentWidget().grab().save(str(output / "task-footer-overflow.png"))

        while scroll.value() > scroll.minimum():
            previous = scroll.value()
            ui.click(scroll, QtCore.QRect(0, 0, scroll.width(), 12))
            if scroll.value() >= previous:
                raise AssertionError("Could not return to the top of the task")
        headers = [button for button in body.widget().findChildren(QtWidgets.QToolButton)
                   if button.isVisible() and button.isEnabled()
                   and button.isCheckable() and button.isChecked()
                   and button.arrowType() == QtCore.Qt.DownArrow]
        for header in headers:
            ui.click(header)
            QtTest.QTest.qWait(50)
        if not headers or scroll.maximum() != scroll.minimum():
            raise AssertionError("Collapsing the task sections did not remove overflow")
        compact = action_positions()
        if compact[0].y() >= before[0].y():
            raise AssertionError("The action row did not move up to the compact fields")
        body.parentWidget().grab().save(str(output / "task-footer-fits.png"))
        ui.click(actions["Cancel"])
        if Gui.Control.activeDialog():
            raise AssertionError("Cancel left the Extrude task open")
    finally:
        App.closeDocument(doc.Name)


def check_save(ui, directory, route):
    directory.mkdir()

    def record(message):
        with (directory / "steps.log").open("a", encoding="utf-8") as log:
            print(message, file=log)
        progress(directory.parent, "step", action=message, route=route)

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


def run(output, routes, stall, p51):
    result = {"ok": False, "freecad": list(App.Version()), "checks": []}
    try:
        progress(output, "app_ready", app_version=list(App.Version()[:3]),
                 app_revision=str(App.Version()[7]) if len(App.Version()) > 7 else None)
        App.ParamGet("User parameter:BaseApp/Preferences/Dialog").SetBool("DontUseNativeDialog", True)
        App.ParamGet("User parameter:BaseApp/Preferences/Document").SetBool("DisableVersionCheckOnSave", True)
        QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_DontUseNativeDialogs, True)
        ui = Ui(Gui.getMainWindow(), show_pointer=p51)
        if App.listDocuments():
            raise AssertionError("The isolated test instance must start without open documents")
        if stall:
            progress(output, "action_started", action="controlled-stall")
            time.sleep(30)
            raise AssertionError("The launcher did not cancel the controlled stall")
        if not p51 and routes != ("file-menu-smoke",):
            Gui.activateWorkbench("PartDesignWorkbench")
            ui_modes.apply_modes()
        for route in routes:
            check = {"name": route}
            started = time.monotonic()
            progress(output, "action_started", action=route)
            try:
                if route == "file-menu-smoke":
                    check_file_menu(ui)
                elif route == "task-footer":
                    check_task_footer(ui, output)
                elif route in ("assembly-batch", "history-batch"):
                    from component_checks import check_batch
                    check_batch(ui, output, progress, route)
                elif route == "history-groups":
                    from history_group_checks import check_history_groups
                    check_history_groups(ui, output, progress)
                elif route == "reference-crop":
                    from reference_crop_checks import check_reference_crop
                    check_reference_crop(ui, output, progress)
                elif route.startswith("launch-"):
                    from launch_checks import check_launch
                    check_launch(ui, output, progress, route)
                elif route == "p51-attach":
                    from p51_checks import check_oml_attachment
                    check_oml_attachment(ui, output, progress)
                elif route == "p51-point-roundtrip":
                    from p51_checks import check_oml_point_type
                    check_oml_point_type(ui, output, progress)
                elif route == "p51-bspline":
                    from p51_checks import check_through_spline_editor
                    check_through_spline_editor(ui, output, progress)
                elif route in ("p51-plm-profile", "p51-plm-inlet", "p51-plm-upper", "p51-plm-sections"):
                    from p51_checks import inspect_plm_side_profile
                    inspect_plm_side_profile(ui, output, progress, route=route)
                elif route == "spline-toolbar":
                    from p51_checks import check_spline_toolbar
                    check_spline_toolbar(ui)
                elif route == "property-editor":
                    from property_editor_checks import check_property_editor
                    check_property_editor(ui, output, progress)
                elif route == "external-intersection":
                    from intersection_checks import check_intersections
                    check_intersections(ui, output, progress)
                elif route == "picker-focus":
                    from picker_checks import check_picker_focus
                    check_picker_focus(ui, output, progress)
                elif route == "plane-methods":
                    from plane_checks import check_planes
                    check_planes(ui, output, progress)
                elif route == "nearby-selection":
                    from nearby_checks import check_nearby_selection
                    check_nearby_selection(ui, output, progress)
                elif route == "image-label":
                    from nearby_checks import check_reference_label
                    check_reference_label(ui, output, progress)
                elif route == "sketch-guide-priority":
                    from p51_checks import check_sketch_guide_priority
                    check_sketch_guide_priority(ui, output, progress)
                elif route == "spline-creation":
                    from p51_checks import check_spline_creation
                    check_spline_creation(ui, output, progress)
                elif p51:
                    from p51_checks import check_horizontal_dimension
                    check_horizontal_dimension(ui, output, progress)
                else:
                    check_save(ui, output / route, route)
            except Exception as error:
                if route == "launch-checkout-readonly":
                    ui.screenshot().save(str(output / (route + "-failure.png")))
                check.update(status="fail", error=traceback.format_exc())
                progress(output, "action_failed", action=route, error_type=type(error).__name__)
            else:
                check.update(status="pass")
                progress(output, "action_completed", action=route,
                         elapsed_seconds=round(time.monotonic() - started, 3))
            check["seconds"] = round(time.monotonic() - started, 3)
            result["checks"].append(check)
            (output / "results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        result["ok"] = all(check["status"] == "pass" for check in result["checks"])
    except Exception as error:
        result["error"] = traceback.format_exc()
        progress(output, "suite_failed", error_type=type(error).__name__)
    finally:
        (output / "results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        QtCore.QTimer.singleShot(0, QtWidgets.QApplication.quit)


def start(output, routes, stall, p51=False):
    QtCore.QTimer.singleShot(1500, lambda: run(Path(output), routes, stall, p51))
