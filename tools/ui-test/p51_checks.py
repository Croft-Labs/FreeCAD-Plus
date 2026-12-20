# SPDX-License-Identifier: LGPL-2.1-or-later
"""Drive one existing P-51 sketch dimension through the visible FreeCAD UI."""

import math
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore, QtGui, QtTest, QtWidgets

from freecad_plus import document, ui_modes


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


def edit_sketch(ui, doc, name=SKETCH):
    matches = []
    for tree in ui.main.findChildren(QtWidgets.QTreeWidget):
        if tree.isVisible():
            matches.extend((tree, item) for item in tree.findItems(
                doc.getObject(name).Label, QtCore.Qt.MatchExactly | QtCore.Qt.MatchRecursive,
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
    if edited is None or edited.Object.Name != name:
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


def check_through_spline_editor(ui, output, progress):
    import Part

    def step(action):
        progress(output, "step", action=action)

    def control(name, widget_type=QtWidgets.QWidget, *, visible=True):
        widgets = ui.main.findChildren(widget_type, name)
        widget = next((w for w in widgets if w.isVisible()), None)
        if visible:
            assert widget is not None, f"{name} is not visible"
        return widget

    prefs = App.ParamGet("User parameter:BaseApp/Preferences/General")
    prefs.SetInt("ModelPanelUIMode", 1)
    prefs.SetInt("ToolbarUIMode", 0)
    prefs.SetInt("TaskPanelUIMode", 1)
    ui_modes.apply_modes()
    ui.main.showMaximized()
    doc = document.open_document(output / "P51-disposable.cadprt")
    try:
        sketch = doc.getObject(SKETCH)
        step("prepare-redundant-constraints-in-disposable-sketch")
        for _ in range(8):
            status = sketch.solve()
            if status == 0:
                break
            assert status == -2 and sketch.RedundantConstraints, status
            for index in sorted(sketch.RedundantConstraints, reverse=True):
                sketch.delConstraint(index - 1)
        else:
            raise AssertionError("The disposable sketch still has redundant constraints")
        step("seed-editable-through-spline-in-disposable-p51-sketch")
        outline = [p for curve in sketch.Geometry if curve.TypeId == "Part::GeomBSplineCurve"
                   for p in curve.getPoles()]
        xmin, xmax = min(p.x for p in outline), max(p.x for p in outline)
        ymax = max(p.y for p in outline)
        width = xmax - xmin
        anchors = [App.Vector(xmin + width * x, ymax + width * y, 0)
                   for x, y in ((.22, .09), (.36, .14), (.57, .11), (.73, .17))]
        tangent = [(anchors[min(i + 1, 3)] - anchors[max(i - 1, 0)]) / 6 for i in range(4)]
        poles = [anchors[0]]
        for index in range(3):
            poles.extend((anchors[index] + tangent[index], anchors[index + 1] - tangent[index + 1],
                          anchors[index + 1]))
        fixture = Part.BSplineCurve()
        fixture.buildFromPolesMultsKnots(poles, [4, 3, 3, 4], [0., 1., 2., 3.], False, 3)
        before = sketch.addGeometry(fixture, False)
        doc.recompute()
        step("open-disposable-p51-spline-test-sketch")
        edit_sketch(ui, doc)
        view = Gui.activeDocument().activeView()
        viewport = view.graphicsView().viewport()

        def hit(position):
            return QtCore.QRect(position, QtCore.QSize(1, 1))

        def project(p):
            world = Gui.activeDocument().EditingTransform.multVec(p)
            x, y = view.getPointOnViewport(world)
            ratio = viewport.devicePixelRatioF()
            return QtCore.QPoint(round(x / ratio), round((viewport.height() * ratio - y - 1) / ratio))

        def geometry():
            return sketch.Geometry[before]

        assert geometry().getMultiplicities() == [4, 3, 3, 4]

        def span_at(index, fraction=.5):
            curve = geometry()
            knots = curve.getKnots()
            return project(curve.value(knots[index] + fraction * (knots[index + 1] - knots[index])))

        def hover(position):
            event = QtGui.QMouseEvent(
                QtCore.QEvent.MouseMove, QtCore.QPointF(position),
                QtCore.QPointF(viewport.mapToGlobal(position)),
                QtCore.Qt.NoButton, QtCore.Qt.NoButton, QtCore.Qt.NoModifier,
            )
            QtWidgets.QApplication.sendEvent(viewport, event)

        step("drag-handle-with-tasks-closed")
        position = span_at(1)
        hover(position)
        edge = f"Edge{before + 1}"
        assert any(name.split(".")[-1] == edge for name in Gui.Selection.getPreselection().SubElementNames), (
            position, Gui.Selection.getPreselection().SubElementNames,
        )
        ui.click(viewport, hit(position))
        assert control("BSplineCreationPoints", visible=False) is None
        QtTest.QTest.qWait(80)
        control("SketchCancelAction")
        previous = geometry().getPoles()[4]
        anchor = geometry().getPoles()[3]
        square = project(previous)
        ui.drag(viewport, square, square + QtCore.QPoint(9, -17))
        control("SketchCancelAction")
        assert (geometry().getPoles()[4] - previous).Length > 0.1
        assert (geometry().getPoles()[3] - anchor).Length < 1e-6

        step("double-click-open-tasks-and-drag-handle")
        position = span_at(1)
        hover(position)
        ui.click(viewport, hit(position), double=True)
        points = control("BSplineCreationPoints", QtWidgets.QListWidget)
        assert points.count() == 4
        old_incoming = (geometry().getPoles()[2] - geometry().getPoles()[3]).Length
        ui.click(points.viewport(), points.visualItemRect(points.item(1)))
        assert points.currentRow() == 1
        point_type = control("BSplinePointType", QtWidgets.QComboBox)
        assert [point_type.itemText(i) for i in range(point_type.count())] == [
            "Smooth Point", "Straight Point", "Corner Point",
        ]
        QtTest.QTest.keyClick(point_type, QtCore.Qt.Key_Down)
        QtTest.QTest.qWait(30)
        assert point_type.currentText() == "Straight Point"
        pole = project(geometry().getPoles()[4])
        ui.drag(viewport, pole, pole + QtCore.QPoint(15, 18))
        assert points.currentRow() == 1
        ui.click(control("BSplineCloseTasks"))
        assert control("BSplineCreationPoints", visible=False) is None
        poles = geometry().getPoles()
        incoming, outgoing = poles[2] - poles[3], poles[4] - poles[3]
        assert abs(incoming.Length - old_incoming) < 1e-5
        assert incoming.dot(outgoing) < 0 and incoming.cross(outgoing).Length < 1e-4

        step("straighten-segment-and-check-tangent-join")
        def straighten(span):
            position = span_at(span)
            def choose(menu):
                action = next(a for a in menu.actions() if a.text() == "Make Segment Straight")
                ui.click(menu, menu.actionGeometry(action))
            ui.dialog_after(lambda: ui.click(viewport, hit(position), button=QtCore.Qt.RightButton),
                            choose, popup=True)

        straighten(1)
        position = span_at(1)
        hover(position)
        ui.click(viewport, hit(position), double=True)
        points = control("BSplineCreationPoints", QtWidgets.QListWidget)
        ui.click(points.viewport(), points.visualItemRect(points.item(1)))
        point_type = control("BSplinePointType", QtWidgets.QComboBox)
        assert [point_type.itemText(i) for i in range(point_type.count())] == [
            "Smooth/Straight Point", "Corner Point",
        ]
        ui.click(control("BSplineCloseTasks"))
        poles = geometry().getPoles()
        chord = poles[6] - poles[3]
        assert (poles[4] - poles[3] - chord / 3).Length < 1e-6
        assert (poles[5] - poles[3] - chord * (2 / 3)).Length < 1e-6
        assert (poles[3] - poles[2]).cross(chord).Length < 1e-4

        step("make-line-to-curve-join-a-corner")
        position = span_at(1)
        hover(position)
        ui.click(viewport, hit(position), double=True)
        points = control("BSplineCreationPoints", QtWidgets.QListWidget)
        ui.click(points.viewport(), points.visualItemRect(points.item(1)))
        point_type = control("BSplinePointType", QtWidgets.QComboBox)
        QtTest.QTest.keyClick(point_type, QtCore.Qt.Key_Down)
        assert point_type.currentText() == "Corner Point"
        pole = project(poles[2])
        ui.drag(viewport, pole, pole + QtCore.QPoint(12, 24))
        ui.click(control("BSplineCloseTasks"))
        poles = geometry().getPoles()
        chord = poles[6] - poles[3]
        assert (poles[3] - poles[2]).cross(chord).Length > .1
        assert (poles[4] - poles[3] - chord / 3).Length < 1e-6

        step("enforce-corner-between-two-straight-segments")
        straighten(0)
        position = span_at(1)
        hover(position)
        ui.click(viewport, hit(position), double=True)
        points = control("BSplineCreationPoints", QtWidgets.QListWidget)
        ui.click(points.viewport(), points.visualItemRect(points.item(1)))
        point_type = control("BSplinePointType", QtWidgets.QComboBox)
        assert point_type.currentText() == "Corner Point" and not point_type.isEnabled()
        ui.main.grab().save(str(output / "p51-straight-join.png"))
        ui.click(control("BSplineFinish"))
    except Exception:
        ui.main.grab().save(str(output / "p51-spline-failure.png"))
        raise
    finally:
        App.closeDocument(doc.Name)


def check_spline_toolbar(ui):
    from freecad_plus import editing

    App.ParamGet("User parameter:BaseApp/Preferences/General").SetInt("ToolbarUIMode", 0)
    ui_modes.apply_modes()
    doc = document.new_document("Disposable spline toolbar")
    try:
        owner, = document.validate(doc).Definitions
        sketch = owner.newObject("Sketcher::SketchObject", "SplineToolbarFixture")
        doc.recompute()
        editing.edit_feature(doc, sketch)
        QtTest.QTest.qWait(350)
        ribbon = ui.main.findChild(QtWidgets.QToolBar, "FreeCADPlusRibbon")
        assert ribbon is not None and ribbon.isVisible()
        buttons = [button for button in ribbon.findChildren(QtWidgets.QToolButton)
                   if button.isVisible() and button.defaultAction() is not None
                   and button.defaultAction().objectName() == "Sketcher_CreateBSpline"]
        assert len(buttons) == 1 and buttons[0].isEnabled(), [button.text() for button in buttons]
        ui.click(buttons[0])
        blank = ui.main.findChild(QtWidgets.QListWidget, "BSplineCreationPoints")
        assert blank is not None and blank.isVisible() and blank.count() == 0
        ui.shortcut(QtCore.Qt.Key_Escape, QtCore.Qt.NoModifier)
        assert sketch.GeometryCount == 0
    finally:
        App.closeDocument(doc.Name)
