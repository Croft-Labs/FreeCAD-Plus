# SPDX-License-Identifier: LGPL-2.1-or-later
"""Construct the P-51 station reference and mirrored spline through GUI input."""

import json
from pathlib import Path

import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore as C, QtGui, QtTest, QtWidgets as W
from shiboken6 import isValid

from p51_checks import type_value, visible_row


STATIONS = tuple("ABCDEFGHJKL")


def visible(ui, widget_type, name):
    return next((w for w in ui.main.findChildren(widget_type, name) if w.isVisible()), None)


def button(ui, label):
    matches = [w for w in ui.main.findChildren(W.QPushButton) if w.isVisible() and w.text() == label]
    assert len(matches) == 1, (label, len(matches))
    return matches[0]


def tool(ui, command):
    ribbon = visible(ui, W.QToolBar, "FreeCADPlusRibbon")
    choices = [w for w in ribbon.findChildren(W.QToolButton) if w.isVisible() and w.defaultAction()
               and w.defaultAction().objectName() == command]
    assert len(choices) == 1, command
    control = choices[0]
    ui.click(control, C.QRect(0, 0, control.width(), min(48, control.height())))
    QtTest.QTest.qWait(160)


def ribbon_tab(ui, label):
    ribbon = visible(ui, W.QToolBar, "FreeCADPlusRibbon")
    tabs, = [bar for bar in ribbon.findChildren(W.QTabBar)
             if any(bar.tabText(i) == label for i in range(bar.count()))]
    index = next(i for i in range(tabs.count()) if tabs.tabText(i) == label)
    if tabs.currentIndex() != index:
        ui.click(tabs, tabs.tabRect(index))
        QtTest.QTest.qWait(180)


def tree_row(ui, label):
    QtTest.QTest.qWait(250)
    dock = ui.main.findChild(W.QDockWidget, "Model")
    assert dock is not None and dock.isVisible()
    for tree in dock.findChildren(W.QTreeWidget):
        if not tree.isVisible():
            continue
        rows = tree.findItems(label, C.Qt.MatchExactly | C.Qt.MatchRecursive)
        for row in rows:
            if not isValid(row) or tree.visualItemRect(row).isEmpty():
                continue
            try:
                return tree, visible_row(tree, row)
            except (RuntimeError, AssertionError):
                continue
    raise AssertionError(f"Could not reach the visible Model row for {label}")


def task_field(ui, field, value):
    from freecad_plus.dimension_formula import Editor
    parent = field.parentWidget()
    while parent is not None and not isinstance(parent, Editor):
        parent = parent.parentWidget()
    if parent is not None and parent.formula.isVisible():
        field = parent.formula
    reveal(field)
    ui.click(field)
    editor = field if isinstance(field, (W.QLineEdit, W.QPlainTextEdit)) else field.findChild(W.QLineEdit)
    assert editor is not None
    QtTest.QTest.keyClick(editor, C.Qt.Key_A, C.Qt.ControlModifier)
    QtTest.QTest.keyClicks(editor, str(value))
    if field is not editor or isinstance(field, W.QPlainTextEdit):
        QtTest.QTest.keyClick(editor, C.Qt.Key_Tab)


def reveal(widget):
    ancestor = widget.parentWidget()
    while ancestor is not None and (
        not isinstance(ancestor, W.QAbstractScrollArea) or not ancestor.verticalScrollBar().maximum()
    ):
        ancestor = ancestor.parentWidget()
    if ancestor is None:
        return
    viewport = ancestor.viewport()
    scrollbar = ancestor.verticalScrollBar()
    window = widget.window()
    for _ in range(25):
        center = widget.mapTo(viewport, widget.rect().center())
        hit = window.childAt(widget.mapTo(window, widget.rect().center()))
        if hit is widget or hit is not None and widget.isAncestorOf(hit):
            return
        delta = 120 if center.y() < viewport.height() / 2 else -120
        p = viewport.rect().center()
        previous = scrollbar.value()
        event = QtGui.QWheelEvent(C.QPointF(p), C.QPointF(viewport.mapToGlobal(p)), C.QPoint(),
                                  C.QPoint(0, delta), C.Qt.NoButton, C.Qt.NoModifier,
                                  C.Qt.NoScrollPhase, False)
        W.QApplication.sendEvent(viewport, event)
        QtTest.QTest.qWait(35)
        if scrollbar.value() == previous:
            break


def choose_plane(combo, label):
    index = combo.findText(label)
    assert index >= 0, label
    QtTest.QTest.keyClick(combo, C.Qt.Key_Home)
    for _ in range(index):
        QtTest.QTest.keyClick(combo, C.Qt.Key_Down)
    assert combo.currentText() == label


def attach_reference(ui, doc, station, plane, frame_sign, spec, asset):
    from freecad_plus.reference_image_ui import Form

    prior = {obj.Name for obj in doc.Objects}
    ribbon_tab(ui, "View")
    tool(ui, "Plus_ReferenceImage")
    form = next((w for w in ui.main.findChildren(Form) if w.isVisible()), None)
    assert form is not None, "Reference image task did not open"

    def choose_file(dialog):
        filename = dialog.findChild(W.QLineEdit, "fileNameEdit")
        assert filename is not None
        type_value(ui, filename, str(asset))
        QtTest.QTest.keyClick(filename, C.Qt.Key_Return)

    ui.dialog_after(lambda: ui.click(form.browse), choose_file)
    choose_plane(form.plane, plane.Label)
    task_field(ui, form.width, f'{spec["width"]:.4f} mm')
    caption = next((w for w in ui.main.findChildren(W.QAbstractButton)
                    if w.isVisible() and w.text() == "Offsets and rotation"), None)
    if caption is not None and not form.positions[1].isVisible():
        reveal(caption)
        ui.click(caption)
    task_field(ui, form.positions[1], f'{frame_sign * spec["thrust_wl"]:.4f} mm')
    done = button(ui, "Done")
    reveal(done)
    ui.click(done)
    QtTest.QTest.qWait(200)
    image, = [obj for obj in doc.Objects if obj.Name not in prior and obj.TypeId == "Image::ImagePlane"]
    assert image.AttachmentSupport[0][0] == plane
    assert abs(image.XSize.Value - spec["width"]) < .03
    position = image.getGlobalPlacement().Base
    assert abs(position.x) < .02 and abs(position.y - plane.getGlobalPlacement().Base.y) < .02
    assert abs(position.z - spec["thrust_wl"]) < .03
    return image


def viewport_click(ui, viewport, point):
    ui.click(viewport, C.QRect(point, C.QSize(1, 1)))


def hover(viewport, point):
    event = QtGui.QMouseEvent(C.QEvent.MouseMove, C.QPointF(point), C.QPointF(viewport.mapToGlobal(point)),
                              C.Qt.NoButton, C.Qt.NoButton, C.Qt.NoModifier)
    W.QApplication.sendEvent(viewport, event)


def zoom_out(ui):
    bar = ui.main.menuBar()
    entry = ui.action(bar, "&View")
    ui.click(bar, bar.actionGeometry(entry))
    menu = entry.menu()
    zoom = next(a for a in menu.actions() if a.menu() is not None and a.text().replace("&", "") == "Zoom")
    rect = menu.actionGeometry(zoom)
    hover(menu, rect.center())
    QtTest.QTest.qWait(330)
    submenu = zoom.menu()
    if not submenu.isVisible():
        ui.click(menu, rect)
    assert submenu.isVisible(), "View > Zoom did not open"
    action = ui.action(submenu, "Std_ViewZoomOut")
    ui.click(submenu, submenu.actionGeometry(action))


def section_sketch(ui, doc, station, plane):
    from freecad_plus import sketch_task
    ribbon_tab(ui, "Modeling")
    tree, rect = tree_row(ui, plane.Label)
    ui.click(tree.viewport(), rect)
    tool(ui, "Sketcher_NewSketch")
    dialog = sketch_task._active
    assert dialog is not None and Gui.Control.activeDialog(), "New Sketch placement task did not open"
    if not dialog.refs:
        tree, rect = tree_row(ui, plane.Label)
        ui.click(tree.viewport(), rect)
    assert dialog.refs and dialog.refs[0][0] == plane
    task_field(ui, dialog.names.field, f"Station {station} fuselage section")
    done = dialog.shared.completion.done
    assert done.isEnabled(), "The native sketch placement inputs are incomplete"
    reveal(done)
    ui.click(done)
    QtTest.QTest.qWait(300)
    edit = Gui.activeDocument().getInEdit()
    assert edit is not None and edit.Object.Label == f"Station {station} fuselage section"
    assert abs(edit.Object.getGlobalPlacement().Base.y - plane.getGlobalPlacement().Base.y) < .02
    return edit.Object


def trace_and_mirror(ui, sketch, plane, coordinates):
    view = Gui.activeDocument().activeView()
    viewport = view.graphicsView().viewport()
    fs = plane.getGlobalPlacement().Base.y
    world = [App.Vector(bl, fs, wl) for bl, wl in coordinates]

    def project(point):
        x, y = view.getPointOnViewport(point)
        ratio = viewport.devicePixelRatioF()
        return C.QPoint(round(x / ratio), round((viewport.height() * ratio - y - 1) / ratio))

    QtTest.QTest.keyClick(viewport, C.Qt.Key_V)
    QtTest.QTest.keyClick(viewport, C.Qt.Key_F)
    QtTest.QTest.qWait(200)
    def trace_box():
        shown = [project(p) for p in world + [App.Vector(-p.x, p.y, p.z) for p in world]]
        return C.QRect(C.QPoint(min(p.x() for p in shown), min(p.y() for p in shown)),
                       C.QPoint(max(p.x() for p in shown), max(p.y() for p in shown))).adjusted(-40, -40, 40, 40)

    box = trace_box()
    for _ in range(12):
        if viewport.rect().contains(box):
            break
        vp = viewport.rect()
        if box.width() > vp.width() - 20 or box.height() > vp.height() - 20:
            zoom_out(ui)
            QtTest.QTest.qWait(160)
            box = trace_box()
            continue
        movement = vp.center() - box.center()
        movement = C.QPoint(max(-vp.width() // 3, min(vp.width() // 3, movement.x())),
                            max(-vp.height() // 3, min(vp.height() // 3, movement.y())))
        ui.drag(viewport, vp.center(), vp.center() + movement, button=C.Qt.MiddleButton)
        QtTest.QTest.qWait(150)
        box = trace_box()
    assert viewport.rect().contains(box), box
    QtTest.QTest.keyClick(viewport, C.Qt.Key_B, C.Qt.ControlModifier)
    ui.drag(viewport, box.topLeft(), box.bottomRight())
    QtTest.QTest.qWait(180)
    ribbon_tab(ui, "Sketch")
    tool(ui, "Sketcher_CreateBSpline")
    ui.click(button(ui, "Through points"))
    for point in world:
        viewport_click(ui, viewport, project(point))
    points = visible(ui, W.QListWidget, "BSplineCreationPoints")
    assert points is not None and points.count() == len(world)
    ui.click(visible(ui, W.QPushButton, "BSplineFinish"))
    QtTest.QTest.qWait(180)
    assert sketch.GeometryCount == 1

    mid = (world[0].z + world[-1].z) / 2
    axis_pick = project(App.Vector(0, fs, mid))
    for vertex, pole in (("Vertex1", 0), ("Vertex2", -1)):
        current = sketch.Geometry[0].getPoles()[pole]
        if abs(current.x) < 1e-5:
            continue
        corner = project(sketch.getGlobalPlacement().multVec(current))
        for dx, dy in ((0, 0), (-1, 0), (1, 0), (0, 1), (0, -1)):
            point = corner + C.QPoint(dx, dy)
            hover(viewport, point)
            if any(name.split(".")[-1] == vertex for name in Gui.Selection.getPreselection().SubElementNames):
                viewport_click(ui, viewport, point)
                break
        else:
            raise AssertionError(f"Could not pick {vertex} for the BL 0 constraint")
        for dx in (0, -1, 1, -3, 3):
            target = axis_pick + C.QPoint(dx, 0)
            hover(viewport, target)
            if any(name.split(".")[-1] == "V_Axis" for name in Gui.Selection.getPreselection().SubElementNames):
                ui.click(viewport, C.QRect(target, C.QSize(1, 1)), modifiers=C.Qt.ControlModifier)
                break
        selected = [name.split(".")[-1] for entry in Gui.Selection.getSelectionEx()
                    for name in entry.SubElementNames]
        assert set(selected) == {vertex, "V_Axis"}, (vertex, selected)
        count = sketch.ConstraintCount
        tool(ui, "Sketcher_ConstrainCoincidentUnified")
        QtTest.QTest.qWait(110)
        assert abs(sketch.Geometry[0].getPoles()[pole].x) < 1e-5, (
            vertex, sketch.Geometry[0].getPoles()[pole].x, count, sketch.ConstraintCount,
        )

    curve = sketch.Geometry[0]
    for fraction in (.47, .59, .37, .68):
        param = curve.FirstParameter + fraction * (curve.LastParameter - curve.FirstParameter)
        p = project(sketch.getGlobalPlacement().multVec(curve.value(param)))
        hover(viewport, p)
        if any(name.split(".")[-1] == "Edge1" for name in Gui.Selection.getPreselection().SubElementNames):
            ui.click(viewport, C.QRect(p, C.QSize(1, 1)), modifiers=C.Qt.ControlModifier)
            break
    else:
        raise AssertionError("Could not preselect the traced spline in the viewport")
    tool(ui, "Sketcher_Symmetry")
    inputs = visible(ui, W.QListWidget, "SymmetryGeometry")
    assert inputs is not None
    if not inputs.count():
        hover(viewport, p)
        viewport_click(ui, viewport, p)
    assert inputs.count() == 1 and inputs.item(0).data(C.Qt.UserRole) == 0
    axis = visible(ui, W.QLineEdit, "SymmetryAxis")
    assert axis is not None, "Mirror task did not open"
    ui.click(axis)
    for dx in (0, -1, 1, -3, 3):
        target = axis_pick + C.QPoint(dx, 0)
        hover(viewport, target)
        viewport_click(ui, viewport, target)
        if axis.text() == "Vertical sketch axis":
            break
    assert axis.text() == "Vertical sketch axis", axis.text()
    done = button(ui, "Done")
    assert done.isEnabled(), "The Mirror task could not use the selected spline and axis"
    reveal(done)
    ui.click(done)
    QtTest.QTest.qWait(180)
    assert sketch.GeometryCount == 2, "Mirror did not create a second spline"

    first, second = (curve.getPoles() for curve in sketch.Geometry)
    assert len(first) == len(second)
    if abs(first[0].y - second[0].y) > abs(first[0].y - second[-1].y):
        second.reverse()
    error = max((App.Vector(-a.x, a.y, a.z) - b).Length for a, b in zip(first, second))
    assert error < .01, error
    join_gap = max((first[0] - second[0]).Length, (first[-1] - second[-1]).Length)
    assert join_gap < .01, join_gap
    ui.click(button(ui, "Exit Sketch"))
    QtTest.QTest.qWait(200)
    return {"poles": len(first), "reflection_error_mm": error, "join_gap_mm": join_gap}


def create_sections(ui, output, progress, doc, plan_path, *, require_complete=False):
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    assert tuple(plan) == STATIONS if require_complete else set(plan).issubset(STATIONS)
    evidence = {}
    for label, spec in plan.items():
        progress(output, "step", action=f"attach-station-{label}-reference")
        plane, = doc.getObjectsByLabel(f"Station {label}")
        frame = plane.getGlobalPlacement()
        sign = 1 if frame.Rotation.multVec(App.Vector(0, 1, 0)).z > 0 else -1
        asset = plan_path.parent / Path(spec["file"]).name
        try:
            attach_reference(ui, doc, label, plane, sign, spec, asset)
        except Exception:
            ui.screenshot().save(str(output / "station-reference-failure.png"))
            raise
        progress(output, "step", action=f"trace-and-mirror-station-{label}")
        sketch = section_sketch(ui, doc, label, plane)
        evidence[label] = trace_and_mirror(ui, sketch, plane, spec["points"])
        (output / "p51-sections.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    previous = Path(doc.FileName).stat().st_mtime_ns
    ui.menu("&File", "Std_Save")
    assert Path(doc.FileName).stat().st_mtime_ns > previous
