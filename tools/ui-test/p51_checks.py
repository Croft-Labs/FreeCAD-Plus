# SPDX-License-Identifier: LGPL-2.1-or-later
"""Drive one existing P-51 sketch dimension through the visible FreeCAD UI."""

import math
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore, QtGui, QtTest, QtWidgets

from freecad_plus import ui_modes


SKETCH = "Sketch003"
EDGE_INDEX = 82
VALUE_MM = 140.04


def type_value(ui, editor, text, *, field=None):
    ui.click(editor)
    window = editor.window()
    focus = window.focusWidget()
    for _ in range(6):
        if focus is not None and (focus == editor or focus == field):
            break
        QtTest.QTest.keyClick(focus or window, QtCore.Qt.Key_Tab)
        focus = window.focusWidget()
    else:
        raise AssertionError("The field did not receive keyboard focus")
    QtTest.QTest.keyClick(focus, QtCore.Qt.Key_A, QtCore.Qt.ControlModifier)
    QtTest.QTest.keyClicks(focus, text)


def open_copy(ui, path, step):
    def enter_filename(dialog):
        editor = dialog.findChild(QtWidgets.QLineEdit, "fileNameEdit")
        if not isinstance(dialog, QtWidgets.QFileDialog) or editor is None:
            raise AssertionError("Expected the native Open workflow's Qt file chooser")
        step("file-chooser-ready")
        type_value(ui, editor, str(path))
        step("submit-disposable-filename")
        QtTest.QTest.keyClick(editor, QtCore.Qt.Key_Return)

    ui.dialog_after(lambda: ui.menu("&File", "Std_Open"), enter_filename)
    doc = App.ActiveDocument
    if doc is None or Path(doc.FileName).resolve() != path:
        raise AssertionError("The disposable P-51 file did not become the active document")
    return doc


def visible_row(tree, item):
    viewport = tree.viewport()
    for _ in range(18):
        rect = tree.visualItemRect(item)
        visible = rect.intersected(viewport.rect())
        if visible.height() >= 6 and visible.width() >= 10:
            return visible
        if not rect.isValid():
            break
        point = viewport.rect().center()
        distance = rect.center().y() - point.y()
        ticks = min(10, max(1, abs(distance) // max(1, viewport.height())))
        delta = (120 if distance < 0 else -120) * ticks
        wheel = QtGui.QWheelEvent(
            QtCore.QPointF(point), QtCore.QPointF(viewport.mapToGlobal(point)),
            QtCore.QPoint(), QtCore.QPoint(0, delta), QtCore.Qt.NoButton,
            QtCore.Qt.NoModifier, QtCore.Qt.NoScrollPhase, False,
        )
        QtWidgets.QApplication.sendEvent(viewport, wheel)
    raise AssertionError("The target row could not be reached by scrolling its visible list")


def tree_hit_area(tree, item):
    rect = visible_row(tree, item)
    return QtCore.QRect(rect.left() + 5, rect.top(), min(38, rect.width() - 5), rect.height())


def edit_sketch(ui, doc):
    matches = []
    for tree in ui.main.findChildren(QtWidgets.QTreeWidget):
        if tree.isVisible():
            matches.extend((tree, item) for item in tree.findItems(
                doc.getObject(SKETCH).Label, QtCore.Qt.MatchExactly | QtCore.Qt.MatchRecursive,
            ))
    if len(matches) != 1:
        raise AssertionError(f"Expected one sketch row in the model tree, found {len(matches)}")
    tree, item = matches[0]
    ancestors = []
    parent = item.parent()
    while parent is not None:
        ancestors.insert(0, parent)
        parent = parent.parent()
    for parent in ancestors:
        if not parent.isExpanded():
            ui.click(tree.viewport(), tree_hit_area(tree, parent))
            QtTest.QTest.keyClick(tree, QtCore.Qt.Key_Right)
    rect = tree_hit_area(tree, item)
    ui.click(tree.viewport(), rect)
    ui.click(tree.viewport(), rect, double=True)
    QtTest.QTest.qWait(450)
    edited = Gui.activeDocument().getInEdit()
    if edited is None or edited.Object.Name != SKETCH:
        raise AssertionError("Double-clicking the sketch did not enter Sketcher edit mode")


def select_line(ui, sketch, step):
    line = sketch.Geometry[EDGE_INDEX]
    view = Gui.activeDocument().activeView()
    viewport = view.graphicsView().viewport()
    ratio = viewport.devicePixelRatioF()
    edge = f"Edge{EDGE_INDEX + 1}"
    clicked = False
    for fraction in (0.5, 0.35, 0.65):
        midpoint = sketch.Placement.multVec(line.StartPoint + (line.EndPoint - line.StartPoint) * fraction)
        x, y = view.getPointOnViewport(midpoint)
        hit = view.getObjectInfo((x, y)) or {}
        if hit.get("Object") == SKETCH and hit.get("Component") == edge:
            point = QtCore.QPoint(round(x / ratio), round((round(viewport.height() * ratio) - y - 1) / ratio))
            if viewport.rect().contains(point):
                ui.click(viewport, QtCore.QRect(point, QtCore.QSize(1, 1)))
                clicked = True
                break
    if not clicked:
        step("locate-line-in-sketcher-elements")
        elements = ui.main.findChild(QtWidgets.QListWidget, "listWidgetElements")
        if elements is None or not elements.isVisible():
            raise AssertionError("The projected line was covered and Sketcher Elements was unavailable")
        items = [elements.item(index) for index in range(elements.count())]
        match = [item for item in items if item.data(QtCore.Qt.UserRole) == EDGE_INDEX]
        if len(match) != 1:
            raise AssertionError("The target sketch line did not have a unique Elements row")
        rect = visible_row(elements, match[0])
        label = QtCore.QRect(rect.center().x(), rect.top(), rect.right() - rect.center().x(), rect.height())
        ui.click(elements.viewport(), label)
    selected = Gui.Selection.getSelectionEx()
    if (len(selected) != 1 or selected[0].ObjectName != SKETCH
            or tuple(selected[0].SubElementNames) != (edge,)):
        raise AssertionError("The click did not select the expected sketch line")


def enter_dimension(ui):
    def enter_datum(dialog):
        quantity = dialog.findChild(QtWidgets.QWidget, "labelEdit")
        reference = dialog.findChild(QtWidgets.QCheckBox, "cbDriving")
        buttons = dialog.findChild(QtWidgets.QDialogButtonBox, "buttonBox")
        if quantity is None or reference is None or buttons is None:
            raise AssertionError("Unexpected horizontal dimension dialog")
        editor = quantity.findChild(QtWidgets.QLineEdit)
        if editor is None:
            raise AssertionError("The dimension dialog has no editable value field")
        if reference.isVisible() and reference.isChecked():
            ui.click(reference)
        type_value(ui, editor, f"{VALUE_MM:.2f} mm", field=quantity)
        ui.click(buttons.button(QtWidgets.QDialogButtonBox.Ok))

    ui.dialog_after(lambda: ui.shortcut(QtCore.Qt.Key_L, QtCore.Qt.NoModifier), enter_datum)


def save_copy(ui, model):
    controls = ui.main.findChild(QtWidgets.QDialogButtonBox, "SketchOperationControls")
    exit_sketch = controls.button(QtWidgets.QDialogButtonBox.Close) if controls else None
    if exit_sketch is None or not exit_sketch.isVisible():
        exits = [button for button in ui.main.findChildren(QtWidgets.QPushButton)
                 if button.isVisible() and button.text().replace("&", "") == "Exit Sketch"]
        if len(exits) != 1:
            raise AssertionError("The Sketcher Exit Sketch button was not uniquely visible")
        exit_sketch = exits[0]
    ui.click(exit_sketch)
    if Gui.activeDocument().getInEdit() is not None:
        raise AssertionError("The Exit Sketch button did not finish editing")
    ui.menu("&File", "Std_Save")
    with zipfile.ZipFile(model) as archive:
        root = ET.fromstring(archive.read("Document.xml"))
    constraints = root.findall(
        f"./ObjectData/Object[@name='{SKETCH}']/Properties/Property[@name='Constraints']"
        "/ConstraintList/Constrain",
    )
    if (not constraints or constraints[-1].get("Type") != "7" or constraints[-1].get("IsDriving") != "1"
            or constraints[-1].get("First") != str(EDGE_INDEX)
            or not math.isclose(float(constraints[-1].get("Value")), VALUE_MM)):
        raise AssertionError("The disposable archive did not contain the verified driving dimension")


def check_horizontal_dimension(ui, output, progress):
    def step(action):
        progress(output, "step", action=action)

    prefs = App.ParamGet("User parameter:BaseApp/Preferences/General")
    for key in ui_modes.KEYS:
        prefs.SetInt(key, 1)
    ui_modes.apply_modes()
    ui.main.showMaximized()
    appearance = App.ParamGet("User parameter:BaseApp/Preferences/MainWindow")
    progress(output, "display_theme", theme=appearance.GetString("Theme"),
             window_lightness=ui.main.palette().color(QtGui.QPalette.Window).lightness())
    model = (output / "P51-disposable.cadprt").resolve()
    step("open-disposable-model")
    doc = open_copy(ui, model, step)
    try:
        sketch = doc.getObject(SKETCH)
        if sketch is None or len(sketch.Geometry) <= EDGE_INDEX:
            raise AssertionError("The expected P-51 sketch or line is unavailable")
        initial = sketch.ConstraintCount
        step("edit-sketch")
        edit_sketch(ui, doc)
        step("locate-and-click-sketch-line")
        select_line(ui, sketch, step)
        step("enter-driving-horizontal-dimension")
        enter_dimension(ui)
        if sketch.ConstraintCount != initial + 1:
            raise AssertionError("Exactly one dimension should have been added")
        added = sketch.Constraints[-1]
        if (added.Type != "DistanceX" or added.First != EDGE_INDEX or not sketch.getDriving(initial)
                or not math.isclose(added.Value, VALUE_MM, abs_tol=0.001)):
            raise AssertionError("The applied dimension did not match the expected line, mode, and value")
        progress(output, "constraint_verified", constraint_type="DistanceX", driving=True,
                 sketch=SKETCH, edge=f"Edge{EDGE_INDEX + 1}", value_mm=added.Value)
        QtTest.QTest.qWait(1800)
        step("save-disposable-model")
        save_copy(ui, model)
    finally:
        App.closeDocument(doc.Name)
