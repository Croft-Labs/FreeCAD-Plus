# SPDX-License-Identifier: LGPL-2.1-or-later
"""Drive one existing P-51 sketch dimension through the visible FreeCAD UI."""

import json
import math
import os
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


def check_oml_attachment(ui, output, progress):
    """Reattach Station A in an isolated linked occurrence; never save the input file."""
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
    from freecad_plus import document, panel, editing, sketch_task, hierarchy, external
    assembly = None
    try:
        wait = QtTest.QTest.qWait
        wait(1100)
        assert Path(doc.FileName).resolve() == model and model.parent == output.resolve()
        # History starts at 01. Native Sketch006 is Sketch_07, not Sketch007.
        owner = doc.Part001
        assembly = document.new_document('Disposable OML parent')
        document.save_document(assembly, output / 'DisposableParent.cadprt')
        external.import_file(assembly, doc)
        root = document.validate(assembly)
        link = hierarchy.add_instance(root, owner, App.Placement())
        assembly.recompute()
        App.setActiveDocument(assembly.Name)
        editing.edit((link,))
        wait(430)
        dock = panel._panel
        Gui.activateWorkbench('SketcherWorkbench')
        wait(450)
        dock.tabs.setCurrentIndex(2)
        dock.show()
        dock.raise_()
        dock.refresh()
        wait(550)
        tree = dock.trees[2]

        def verify_names():
            for obj, expected in [(doc.Sketch006, 'Sketch_07'), (doc.Plane, 'Plane_01'),
                                  (doc.Plane001, 'Plane_02'), (doc.ReferenceImage002, 'Ref_Image_03')]:
                row = dock._maps[2][('history', panel.identity(obj))]
                assert row.text(tree.FEATURE_NAME) == expected, row.text(tree.FEATURE_NAME)
                assert row.text(tree.NICKNAME) == obj.Label, row.text(tree.NICKNAME)
            for item in dock._maps[2].values():
                row = item.data(0, panel._ROLE)
                if row.technical:
                    assert not any(ch.isspace() for ch in item.text(tree.FEATURE_NAME)), item.text(tree.FEATURE_NAME)
        verify_names()

        def choose(obj, mods=QtCore.Qt.NoModifier):
            item = dock._maps[2][('history', panel.identity(obj))]
            tree.scrollToItem(item)
            wait(140)
            rect = tree.visualItemRect(item)
            rect.setLeft(tree.columnViewportPosition(0)+tree.columnWidth(0)//2)
            rect.setWidth(8)
            ui.click(tree.viewport(), rect, modifiers=mods)
            wait(450)

        assert doc.Sketch006.PlaneReferences[0][0] == doc.Plane
        originals = [(s.Name, s.Label, s.GeometryCount, s.ConstraintCount) for s in (doc.Sketch006, doc.Sketch007)]

        def attachment(expected):
            assert Gui.isCommandActive('Sketcher_MapSketch'), 'assembly command disabled'
            ui.toolbar('Sketcher_MapSketch')
            wait(750)
            task = sketch_task._active
            assert task and task.feature == doc.Sketch006, str(Gui.Selection.getSelection())
            assert task.refs == [(expected, '')], task.refs
            assert task.form.windowTitle() == 'Attach Sketch'
            assert task.definition == owner
            assert App.ActiveDocument == assembly
            assert assembly.getObject('Sketch006') is None
            def expected_title(obj):
                row = dock._maps[2][('history', panel.identity(obj))]
                name = row.text(tree.FEATURE_NAME)
                nick = row.text(tree.NICKNAME)
                return f'{nick} ({name})' if nick and nick != name else name

            heading = expected_title(task.feature)
            labels = [label.text() for label in task.form.findChildren(QtWidgets.QLabel)]
            support = task.references.item(0).text()
            assert heading in labels, labels
            assert support == expected_title(expected), support
            progress(output, 'attachment_labels', sketch=heading, plane=support)
            return task

        step('review-change-and-cancel')
        choose(doc.Sketch006)
        task = attachment(doc.Plane)
        assert not task.names.field.isVisible()
        choose(doc.Plane001)
        wait(400)
        assert task.refs == [(doc.Plane001, '')], task.refs
        assert doc.Sketch006.PlaneReferences[0][0] == doc.Plane
        assert task.valid, task.status.text()
        ui.click(task.completion.cancel)
        wait(350)
        assert not sketch_task._active
        assert doc.Sketch006.PlaneReferences[0][0] == doc.Plane

        def check(target):
            sketch = doc.Sketch006
            assert len(sketch.PlaneReferences) == 1
            assert sketch.SketchPlaneOffset.Value == 0
            assert target not in sketch.InListRecursive
            assert not sketch.MapMode or sketch.MapMode == 'Deactivated', sketch.MapMode
            assert sketch.PlaneReferences[0][0] == target, sketch.PlaneReferences
            assert sketch.Placement.Base.isEqual(target.Placement.Base, 1e-6), (sketch.Placement, target.Placement)
            assert sketch.Placement.Rotation.isSame(target.Placement.Rotation, 1e-6)
            assert [(s.Name, s.Label, s.GeometryCount, s.ConstraintCount) for s in (doc.Sketch006, doc.Sketch007)] == originals
            assert not sketch.Shape.isNull() and 'Invalid' not in sketch.State, sketch.State
            assert doc.Sketch007.PlaneReferences[0][0] == doc.Plane001

        def reopen(target):
            nonlocal doc, assembly, owner, link
            step('save-and-reopen-' + target)
            Gui.Selection.clearSelection()
            source = Path(doc.FileName).resolve()
            parent = Path(assembly.FileName).resolve()
            assert output.resolve() in source.parents and output.resolve() in parent.parents
            document.save_document(doc)
            document.save_document(assembly)
            child_name = doc.Name
            App.closeDocument(assembly.Name)
            if child_name in App.listDocuments():
                App.closeDocument(child_name)
            wait(420)
            assert not App.listDocuments()
            assembly = document.open_document(parent)
            wait(720)
            doc = next(d for d in App.listDocuments().values() if Path(d.FileName).resolve() == source)
            owner = doc.Part001
            link = next(o for o in document.validate(assembly).Group if o.TypeId == 'App::Link' and o.LinkedObject == owner)
            App.setActiveDocument(assembly.Name)
            editing.edit((link,))
            wait(440)
            dock.tabs.setCurrentIndex(2)
            dock.refresh()
            wait(430)
            doc.recompute()
            check(doc.getObject(target))
            verify_names()

        check(doc.Plane)
        for target in ('Plane001', 'Plane'):
            step('map-history-sketch-to-' + target)
            if target == 'Plane':
                choose(doc.Plane)
                choose(doc.Sketch006, QtCore.Qt.ControlModifier)
            else:
                choose(doc.Sketch006)
                choose(doc.getObject(target), QtCore.Qt.ControlModifier)
            task = attachment(doc.getObject(target))
            assert task.valid, task.status.text()
            ui.screenshot().save(str(output / (target + '-panel.png')))
            if target == 'Plane001':
                ui.click(task.completion.apply)
                wait(600)
                assert task.feature == doc.Sketch006 and not task.refs
                check(doc.Plane001)
            ui.click(task.completion.done)
            wait(700)
            assert not sketch_task._active, 'Done did not close Attach Sketch'
            check(doc.getObject(target))
            reopen(target)
    finally:
        if sketch_task._active:
            sketch_task._active.reject()
        if assembly is not None and assembly in App.listDocuments().values():
            App.closeDocument(assembly.Name)
        if doc in App.listDocuments().values():
            App.closeDocument(doc.Name)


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


def check_oml_point_type(ui, output, progress):
    """Round-trip an existing constrained curve without preparing or repairing geometry."""
    def step(action):
        progress(output, "step", action=action)

    def control(kind, name):
        return next(w for w in ui.main.findChildren(kind, name) if w.isVisible())

    path = output / "P51-disposable.cadprt"
    curve_id = 27
    wait = QtTest.QTest.qWait

    def stored_constraints():
        with zipfile.ZipFile(path) as archive:
            root = ET.fromstring(archive.read("Document.xml"))
        return [c.attrib for c in root.findall(
            f"./ObjectData/Object[@name='{SKETCH}']/Properties/Property[@name='Constraints']"
            "/ConstraintList/Constrain")]

    def constraints(sketch):
        return [(c.Type, c.First, c.FirstPos, c.Second, c.SecondPos, c.Third, c.ThirdPos,
                 c.Name, c.Driving, c.IsActive, c.Value) for c in sketch.Constraints]

    def edit_point(doc, expected, target):
        edit_sketch(ui, doc)
        gui = Gui.activeDocument()
        view = gui.activeView()
        viewport = view.graphicsView().viewport()
        wait(600)
        curve = doc.getObject(SKETCH).Geometry[curve_id]
        # Frame the actual curve independently of the much larger reference image.
        center = gui.EditingTransform.multVec(curve.value(curve.getKnots()[1]))
        camera = view.getCameraNode()
        distance = camera.focalDistance.getValue()
        if hasattr(camera, "height"):
            camera.height = 450
        else:
            distance = 225 / math.tan(camera.heightAngle.getValue() / 2)
            camera.focalDistance = distance
        camera.position = tuple(center + view.getCameraOrientation().multVec(App.Vector(0, 0, distance)))
        wait(350)
        knots = curve.getKnots()
        assert curve.getMultiplicities() == [4, 3, 4]

        def project(p):
            x, y = view.getPointOnViewport(gui.EditingTransform.multVec(p))
            ratio = viewport.devicePixelRatioF()
            pos = QtCore.QPoint(round(x / ratio), round(viewport.height() - (y + 1) / ratio))
            assert viewport.rect().contains(pos), pos
            move = QtGui.QMouseEvent(
                QtCore.QEvent.MouseMove, QtCore.QPointF(pos),
                QtCore.QPointF(viewport.mapToGlobal(pos)), QtCore.Qt.NoButton,
                QtCore.Qt.NoButton, QtCore.Qt.NoModifier)
            QtWidgets.QApplication.sendEvent(viewport, move)
            wait(130)
            return QtCore.QRect(pos, QtCore.QSize(1, 1))

        for fraction in (.4, .6, .25, .75, .5):
            span = project(curve.value(knots[0] + fraction * (knots[1]-knots[0])))
            if any(n.split('.')[-1] == f'Edge{curve_id+1}' for n in Gui.Selection.getPreselection().SubElementNames):
                break
        else:
            raise AssertionError("Could not pick the existing OML spline")
        ui.click(viewport, span, double=True)
        wait(320)
        points = control(QtWidgets.QListWidget, "BSplineCreationPoints")
        assert points.count() == 3
        rect = project(curve.value(knots[1]))

        def inspect(menu):
            labels = [a.text() for a in menu.actions()]
            assert menu.objectName() == "BSplinePointMenu", labels
            assert [a.text() for a in menu.actions() if a.isChecked()] == [expected], labels
            ui.screenshot().save(str(output / (expected + "-panel.png")))
            menu.grab().save(str(output / (expected + "-menu.png")))
            if target:
                action = next(a for a in menu.actions() if a.text() == target)
                ui.click(menu, menu.actionGeometry(action))
            else:
                QtTest.QTest.keyClick(menu, QtCore.Qt.Key_Escape)

        ui.dialog_after(lambda: ui.click(viewport, rect, button=QtCore.Qt.RightButton),
                        inspect, popup=True)
        wait(220)
        assert points.currentRow() == 1
        combo = control(QtWidgets.QComboBox, "BSplinePointType")
        assert combo.currentText() == (target or expected) + " Point", combo.currentText()
        if target:
            ui.click(control(QtWidgets.QPushButton, "BSplineFinish"))
            wait(300)
            controls = control(QtWidgets.QDialogButtonBox, "SketchOperationControls")
            ui.click(controls.button(QtWidgets.QDialogButtonBox.Close))
            wait(500)
            assert gui.getInEdit() is None and gui.Modified
            ui.click(viewport, QtCore.QRect(30, 30, 6, 6))

    prefs = App.ParamGet("User parameter:BaseApp/Preferences/General")
    prefs.SetInt("ModelPanelUIMode", 1)
    prefs.SetInt("ToolbarUIMode", 0)
    prefs.SetInt("TaskPanelUIMode", 1)
    ui_modes.apply_modes()
    ui.main.showMaximized()
    original = stored_constraints()
    doc = document.open_document(path)
    try:
        sketch = doc.getObject(SKETCH)
        baseline = constraints(sketch)
        assert len(baseline) == len(original) == 76
        assert any(curve_id in c[1:7:2] for c in baseline)
        anchors = sketch.Geometry[curve_id].getPoles()[::3]
        step("existing-oml-edge28-straight-to-smooth")
        edit_point(doc, "Straight", "Smooth")
        assert constraints(sketch) == baseline, "Constraints changed on Apply"
        poles = sketch.Geometry[curve_id].getPoles()
        assert all((a-b).Length < 1e-6 for a, b in zip(anchors, poles[::3], strict=True))
        assert (poles[2] + poles[4] - 2*poles[3]).Length < 1e-6
        step("save-oml-and-compare-constraint-records")
        ui.menu("&File", "Std_Save")
        wait(600)
        assert not Gui.activeDocument().Modified
        saved = stored_constraints()
        assert saved == original, [i for i,(a,b) in enumerate(zip(original,saved)) if a!=b]
        ui.menu("&File", "Std_CloseActiveWindow")
        wait(400)
        assert not App.listDocuments()
        doc = open_copy(ui, path, step)
        wait(850)
        sketch = doc.getObject(SKETCH)
        assert constraints(sketch) == baseline
        assert all((a-b).Length < 1e-6 for a,b in zip(
            poles, sketch.Geometry[curve_id].getPoles(), strict=True))
        step("reopen-existing-oml-edge28-and-check-smooth-menu")
        edit_point(doc, "Smooth", None)
        step("verified-oml-smooth-and-76-constraints")
    except Exception:
        ui.screenshot().save(str(output / "oml-point-failure.png"))
        raise
    finally:
        if App.ActiveDocument:
            App.closeDocument(App.ActiveDocument.Name)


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

        step("single-click-selects-without-editing")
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
        assert any(name.split(".")[-1] == edge for s in Gui.Selection.getSelectionEx()
                   for name in s.SubElementNames)
        previous = geometry().getPoles()[4]
        anchor = geometry().getPoles()[3]
        square = project(previous)
        ui.drag(viewport, square, square + QtCore.QPoint(9, -17))
        control("SketchCancelAction")
        assert (geometry().getPoles()[4] - previous).Length < 1e-6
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
        ui.click(control("BSplineFinish"))
        assert control("BSplineCreationPoints", visible=False) is None
        poles = geometry().getPoles()
        incoming, outgoing = poles[2] - poles[3], poles[4] - poles[3]
        assert abs(incoming.Length - old_incoming) < 1e-5
        assert incoming.dot(outgoing) < 0 and incoming.cross(outgoing).Length < 1e-4

        step("straighten-segment-and-check-tangent-join")
        def straighten(span):
            position = span_at(span)
            hover(position)
            ui.click(viewport, hit(position), double=True)
            control("BSplineCreationPoints", QtWidgets.QListWidget)

            def choose(menu):
                action = next(a for a in menu.actions() if a.text() == "Make Segment Straight")
                ui.click(menu, menu.actionGeometry(action))
            ui.dialog_after(lambda: ui.click(viewport, hit(position), button=QtCore.Qt.RightButton),
                            choose, popup=True)
            ui.click(control("BSplineFinish"))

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
        ui.click(control("BSplineFinish"))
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
        ui.click(control("BSplineFinish"))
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
        ui.screenshot().save(str(output / "p51-straight-join.png"))
        ui.click(control("BSplineFinish"))
    except Exception:
        ui.screenshot().save(str(output / "p51-spline-failure.png"))
        raise
    finally:
        App.closeDocument(doc.Name)


def inspect_plm_side_profile(ui, output, progress, *, route="p51-plm-profile"):
    repair = route != "p51-plm-profile"
    prefs = App.ParamGet("User parameter:BaseApp/Preferences/General")
    prefs.SetInt("ModelPanelUIMode", 1)
    prefs.SetInt("TaskPanelUIMode", 0 if route == "p51-plm-sections" else 1)
    ui_modes.apply_modes()

    progress(output, "step", action="locate-croft-plm-workspace")
    workspace = None
    deadline = QtCore.QDeadlineTimer(8000)
    while not deadline.hasExpired():
        workspace = ui.main.findChild(QtWidgets.QWidget, "CroftWorkspace")
        if workspace is not None and workspace.isVisible():
            break
        QtTest.QTest.qWait(100)
    assert workspace is not None and workspace.isVisible(), "Croft PLM did not open"

    progress(output, "step", action="find-current-p51-revision")
    nav = workspace.nav
    entry = next(nav.topLevelItem(i) for i in range(nav.topLevelItemCount())
                 if nav.topLevelItem(i).text(0) == "All Components")
    ui.click(nav.viewport(), nav.visualItemRect(entry))
    ui.click(workspace.search)
    QtTest.QTest.keyClicks(workspace.search, "P51D-72-OML")
    QtTest.QTest.qWait(400)
    tree = workspace.tree
    row = next(tree.topLevelItem(i) for i in range(tree.topLevelItemCount())
               if tree.topLevelItem(i).data(0, QtCore.Qt.UserRole)["part_number"] == "P51D-72-OML")
    record = row.data(0, QtCore.Qt.UserRole)
    expected_revision = os.environ.get("PLUS_P51_EXPECTED_REVISION")
    if expected_revision is not None:
        assert record["id"] == expected_revision, "The live P-51 revision changed since inspection"
    ui.click(tree.viewport(), visible_row(tree, row))
    action = "Check Out" if repair else "Open in FreeCAD"
    open_part = next(button for button in ui.main.findChildren(QtWidgets.QPushButton)
                     if button.isVisible() and button.text() == action)
    ui.click(open_part)
    QtTest.QTest.qWait(700)
    doc = App.ActiveDocument
    assert doc is not None and doc.getObject(SKETCH), "PLM did not open the P-51 native document"
    try:
        if route == "p51-plm-sections":
            from p51_sections import create_sections
            create_sections(ui, output, progress, doc, Path(os.environ["PLUS_P51_SECTION_PLAN"]),
                            require_complete=expected_revision is not None)
            if expected_revision is not None:
                check_in_profile(ui, output, progress, workspace, record, "P-51 fuselage station sections",
                                 "Align the native section references to stations A through L and mirror each trace at BL 0.")
            return
        progress(output, "step", action="inspect-fuselage-side-contours")
        edit_sketch(ui, doc)
        sketch = doc.getObject(SKETCH)
        curves = [
            {"geometry": i, "degree": curve.Degree, "poles": [tuple(p) for p in curve.getPoles()]}
            for i, curve in enumerate(sketch.Geometry) if curve.TypeId == "Part::GeomBSplineCurve"
        ]
        redundant = list(sketch.RedundantConstraints)
        if repair:
            if route == "p51-plm-upper":
                repair_upper_profile(ui, output, progress, sketch)
                title = "P-51 upper fuselage and tail profile"
                reason = "Improve the fit to the gear-up side reference while keeping the station J cusp."
            else:
                repair_inlet(ui, output, progress, sketch)
                title = "P-51 lower nose inlet spline"
                reason = "Remove the lower inlet overshoot while preserving the adjoining endpoints and aft fuselage contour."
            if expected_revision is not None:
                check_in_profile(ui, output, progress, workspace, record, title, reason)
        info = {"part": record["part_number"], "revision_id": record["id"],
                "redundant_constraints": redundant, "curves": curves}
        (output / "p51-side-profile.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
        ui.screenshot().save(str(output / "p51-side-profile.png"))
    finally:
        if doc.Name in App.listDocuments():
            App.closeDocument(doc.Name)


def repair_inlet(ui, output, progress, sketch):
    """Move two interior poles of the inlet lip while retaining its endpoints."""
    progress(output, "step", action="verify-inlet-and-aft-contour")
    inlet_index = 109
    lip = sketch.Geometry[inlet_index]
    poles = lip.getPoles()
    aft = [tuple(p) for p in sketch.Geometry[91].getPoles()]
    landing = sketch.Geometry[102].getPoles()
    assert lip.Degree == 3 and len(poles) == 4
    assert abs(poles[0].x - 114.265) < .1 and abs(poles[-1].x - 127.362) < .1
    assert (poles[-1] - landing[0]).Length < .01

    view = Gui.activeDocument().activeView()
    viewport = view.graphicsView().viewport()

    def project(p):
        x, y = view.getPointOnViewport(Gui.activeDocument().EditingTransform.multVec(p))
        ratio = viewport.devicePixelRatioF()
        return QtCore.QPoint(round(x / ratio), round((viewport.height() * ratio - y - 1) / ratio))

    def hover(position):
        event = QtGui.QMouseEvent(
            QtCore.QEvent.MouseMove, QtCore.QPointF(position),
            QtCore.QPointF(viewport.mapToGlobal(position)),
            QtCore.Qt.NoButton, QtCore.Qt.NoButton, QtCore.Qt.NoModifier,
        )
        QtWidgets.QApplication.sendEvent(viewport, event)

    def click_at(position, *, double=False):
        ui.click(viewport, QtCore.QRect(position, QtCore.QSize(1, 1)), double=double)

    # Start centered on the constrained nose, then magnify until the two poles
    # have separate clickable regions.
    point = lip.value((lip.FirstParameter + lip.LastParameter) / 2)
    for _ in range(3):
        if (project(poles[1]) - project(poles[2])).manhattanLength() >= 22:
            break
        center = project(point)
        assert viewport.rect().contains(center)
        bounds = QtCore.QRect(project(poles[0]), project(poles[-1])).normalized().adjusted(-28, -28, 28, 28)
        assert viewport.rect().contains(bounds)
        QtTest.QTest.keyClick(viewport, QtCore.Qt.Key_B, QtCore.Qt.ControlModifier)
        ui.drag(viewport, bounds.topLeft(), bounds.bottomRight())
        QtTest.QTest.qWait(200)
    else:
        raise AssertionError("Could not separate the inlet poles in the viewport")

    progress(output, "step", action="open-existing-inlet-spline-editor")
    edge = f"Edge{inlet_index + 1}"
    for fraction in (.45, .65, .32, .75):
        position = project(lip.value(lip.FirstParameter + fraction * (lip.LastParameter - lip.FirstParameter)))
        hover(position)
        if any(name.split(".")[-1] == edge for name in Gui.Selection.getPreselection().SubElementNames):
            click_at(position, double=True)
            break
    else:
        elements = ui.main.findChild(QtWidgets.QListWidget, "listWidgetElements")
        assert elements is not None and elements.isVisible()
        row = next(elements.item(i) for i in range(elements.count())
                   if elements.item(i).data(QtCore.Qt.UserRole) == inlet_index)
        rect = visible_row(elements, row)
        cell = QtCore.QRect(rect.center().x(), rect.top(), max(3, rect.width() // 3), rect.height())
        ui.click(elements.viewport(), cell)
        ui.click(elements.viewport(), cell, double=True)

    editor = ui.main.findChild(QtWidgets.QListWidget, "BSplineCreationPoints")
    assert editor is not None and editor.isVisible() and editor.count() == 4
    progress(output, "step", action="relax-two-inlet-poles")
    tangent = landing[1] - landing[0]
    tangent.normalize()
    targets = {1: App.Vector(121.5, 288.6, 0), 2: poles[-1] - tangent * 10.8}
    for index in (1, 2):
        ui.drag(viewport, project(poles[index]), project(targets[index]))
        assert editor.currentRow() == index, f"Expected to drag pole {index + 1}"
    apply = ui.main.findChild(QtWidgets.QPushButton, "BSplineFinish")
    ui.click(apply)
    QtTest.QTest.qWait(250)
    assert not editor.isVisible(), "Sketcher constraints prevented applying the inlet edit"
    after = sketch.Geometry[inlet_index].getPoles()
    assert (after[0] - poles[0]).Length < .05 and (after[-1] - poles[-1]).Length < .05
    assert [tuple(p) for p in sketch.Geometry[91].getPoles()] == aft
    assert max(after[1].y, after[2].y) < after[0].y, "The inlet still overshoots the nose baseline"
    assert (after[2] - poles[2]).Length > 1.0
    saved = save_p51_checkout(ui, output, progress, sketch)
    (output / "p51-inlet-repair.json").write_text(json.dumps({
        "before": [tuple(p) for p in poles], "after": [tuple(p) for p in after],
        "checkout": str(saved),
    }, indent=2), encoding="utf-8")


def save_p51_checkout(ui, output, progress, sketch):
    progress(output, "step", action="save-checked-out-p51")
    close = next(button for button in ui.main.findChildren(QtWidgets.QPushButton)
                 if button.isVisible() and button.text() == "Exit Sketch")
    ui.click(close)
    QtTest.QTest.qWait(200)
    path = Path(sketch.Document.FileName)
    previous_save = path.stat().st_mtime_ns
    ui.menu("&File", "Std_Save")
    assert path.stat().st_mtime_ns > previous_save, "The checked-out document was not saved"
    return path


def repair_upper_profile(ui, output, progress, sketch):
    """Match the upper contour to the embedded gear-up drawing through GUI edits."""
    reference = sketch.Document.getObject("ReferenceImage002")
    assert reference is not None and reference.ImageName == "P-51D Side View Gear Up Aligned.png"
    assert abs(reference.XSize.Value - 3272.1) < .02 and abs(reference.YSize.Value - 1272.56) < .02

    # Pixel picks follow the contour on the original 2399 Ãƒâ€” 933 aligned drawing.
    # The canopy covers the fuselage in the omitted interval.
    reference_samples = {
        12: [(1310, 163), (1340, 157.5), (1380, 151.4), (1422, 146), (1465, 142.3),
             (1510, 140.3), (1565, 139.1), (1624, 138.6), (1900, 143.8), (1935, 145.3),
             (1967, 146.9), (2006, 149.7), (2047, 153.7)],
        63: [(2084, 150.1), (2105, 145.4), (2132, 139), (2153, 134.2), (2170, 130.2),
             (2185, 127.2), (2198, 121.3), (2211, 110.1)],
        79: [(2335, 5.8), (2338, 6.1), (2341, 7), (2344, 8.3), (2346, 10),
             (2348, 12.2), (2350, 18.5)],
    }

    def rms_error(index):
        curve = sketch.Geometry[index]
        dx, dy = reference.XSize.Value / 2399, reference.YSize.Value / 933
        errors = []
        for pixel_x, pixel_y in reference_samples[index]:
            target_x = (pixel_x - 1199.5) * dx
            left, right = curve.FirstParameter, curve.LastParameter
            for _ in range(35):
                mid = (left + right) / 2
                if curve.value(mid).x < target_x:
                    left = mid
                else:
                    right = mid
            y = curve.value((left + right) / 2).y
            errors.append((466.5 - y / dy - pixel_y) ** 2)
        return math.sqrt(sum(errors) / len(errors))

    def poles(index):
        return sketch.Geometry[index].getPoles()

    def join_angle(left, right):
        incoming, outgoing = poles(left), poles(right)
        return (incoming[-1] - incoming[-2]).getAngle(outgoing[1] - outgoing[0])

    progress(output, "step", action="measure-upper-profile-and-station-j")
    before = {i: rms_error(i) for i in reference_samples}
    before_poles = {i: [tuple(p) for p in poles(i)] for i in before}
    aft = [tuple(p) for p in poles(91)]
    j = poles(12)[-1]
    cusp = join_angle(12, 63)
    assert 1180 < j.x < 1181 and (j - poles(63)[0]).Length < .02
    assert math.degrees(cusp) > 10

    view = Gui.activeDocument().activeView()
    viewport = view.graphicsView().viewport()

    def project(point):
        world = Gui.activeDocument().EditingTransform.multVec(point)
        x, y = view.getPointOnViewport(world)
        ratio = viewport.devicePixelRatioF()
        return QtCore.QPoint(round(x / ratio), round((viewport.height() * ratio - y - 1) / ratio))

    def fit_all():
        QtTest.QTest.keyClick(viewport, QtCore.Qt.Key_V)
        QtTest.QTest.keyClick(viewport, QtCore.Qt.Key_F)
        QtTest.QTest.qWait(250)

    def move_poles(index, targets):
        fit_all()
        original = poles(index)
        points = [project(original[pole]) for pole in targets]
        points.extend(project(target) for target in targets.values())
        box = QtCore.QRect(
            QtCore.QPoint(min(p.x() for p in points), min(p.y() for p in points)),
            QtCore.QPoint(max(p.x() for p in points), max(p.y() for p in points)),
        ).adjusted(-42, -42, 42, 42)
        assert viewport.rect().contains(box), (index, box)
        QtTest.QTest.keyClick(viewport, QtCore.Qt.Key_B, QtCore.Qt.ControlModifier)
        ui.drag(viewport, box.topLeft(), box.bottomRight())
        QtTest.QTest.qWait(170)

        elements = ui.main.findChild(QtWidgets.QListWidget, "listWidgetElements")
        assert elements is not None and elements.isVisible()
        item = next(elements.item(i) for i in range(elements.count())
                    if elements.item(i).data(QtCore.Qt.UserRole) == index)
        rect = visible_row(elements, item)
        cell = QtCore.QRect(rect.center().x(), rect.top(), max(3, rect.width() // 3), rect.height())
        ui.click(elements.viewport(), cell)
        ui.click(elements.viewport(), cell, double=True)
        editor = ui.main.findChild(QtWidgets.QListWidget, "BSplineCreationPoints")
        assert editor is not None and editor.isVisible() and editor.count() == len(original)
        for pole, target in targets.items():
            ui.drag(viewport, project(original[pole]), project(target))
            assert editor.currentRow() == pole, (index, pole, editor.currentRow())
        apply = ui.main.findChild(QtWidgets.QPushButton, "BSplineFinish")
        ui.click(apply)
        QtTest.QTest.qWait(180)
        assert not editor.isVisible(), f"Sketcher rejected spline {index}"

    # The pole coordinates are in the sketch plane. They were fitted to the
    # reference picks with fixed ends and tangent directions at the joins.
    progress(output, "step", action="smooth-upper-fuselage-without-the-canopy")
    move_poles(12, {2: App.Vector(298.39, 442.87, 0)})
    move_poles(12, {8: App.Vector(1047.08, 438.29, 0)})
    progress(output, "step", action="smooth-leading-tail-rise-and-trailing-shoulder")
    move_poles(63, {2: App.Vector(1297.639, 454.429, 0), 3: App.Vector(1351.119, 460.473, 0)})
    move_poles(79, {1: App.Vector(1563.209, 626.845, 0), 2: App.Vector(1567.053, 624.990, 0)})

    progress(output, "step", action="verify-reference-fit-and-preserved-cusp")
    after = {i: rms_error(i) for i in reference_samples}
    angle = join_angle(12, 63)
    metrics = {
        "before_rms_reference_pixels": before, "after_rms_reference_pixels": after,
        "station_j_before_degrees": math.degrees(cusp), "station_j_after_degrees": math.degrees(angle),
        "before_curves": before_poles, "curves": {i: [tuple(p) for p in poles(i)] for i in before},
    }
    evidence = output / "p51-upper-repair.json"
    evidence.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    assert all(after[i] < before[i] for i in before), (before, after)
    assert (poles(12)[-1] - j).Length < .05 and (poles(63)[0] - j).Length < .05
    assert abs(math.degrees(angle - cusp)) < .4, (math.degrees(cusp), math.degrees(angle))
    assert [tuple(p) for p in poles(91)] == aft
    saved = save_p51_checkout(ui, output, progress, sketch)
    metrics["checkout"] = str(saved)
    evidence.write_text(json.dumps(metrics, indent=2), encoding="utf-8")


def check_in_profile(ui, output, progress, workspace, base, title, reason):
    progress(output, "step", action="return-to-croft-plm-to-check-in-p51")
    area = ui.main.findChild(QtWidgets.QMdiArea)
    tabs = next(bar for bar in area.findChildren(QtWidgets.QTabBar)
                if any(bar.tabText(i) == "Croft PLM" for i in range(bar.count())))
    index = next(i for i in range(tabs.count()) if tabs.tabText(i) == "Croft PLM")
    ui.click(tabs, tabs.tabRect(index))
    QtTest.QTest.qWait(200)
    tree = workspace.tree
    row = next(tree.topLevelItem(i) for i in range(tree.topLevelItemCount())
               if tree.topLevelItem(i).data(0, QtCore.Qt.UserRole)["id"] == base["id"])
    ui.click(tree.viewport(), visible_row(tree, row))
    action = next(button for button in ui.main.findChildren(QtWidgets.QPushButton)
                  if button.isVisible() and button.isEnabled() and button.text() == "Check In")

    def confirm(dialog):
        assert dialog.windowTitle() == "Check in changes"
        table = dialog.findChild(QtWidgets.QTableWidget)
        assert table is not None
        selected = [table.item(i, 1).text() for i in range(table.rowCount())
                    if table.item(i, 0).checkState() == QtCore.Qt.Checked]
        assert selected == ["P51D-72-OML"], selected
        fields = {entry.placeholderText(): entry for entry in dialog.findChildren(QtWidgets.QLineEdit)}
        for placeholder, text in (
            ("Change set title", title),
            ("Why are you making this change?", reason),
        ):
            ui.click(fields[placeholder])
            QtTest.QTest.keyClicks(fields[placeholder], text)
        submit = next(button for button in dialog.findChildren(QtWidgets.QPushButton)
                      if button.isVisible() and button.text() == "Check In (1)")
        ui.click(submit)

    progress(output, "step", action="check-in-only-the-p51-draft")
    ui.dialog_after(lambda: ui.click(action), confirm)
    QtTest.QTest.qWait(350)
    head = next(tree.topLevelItem(i).data(0, QtCore.Qt.UserRole) for i in range(tree.topLevelItemCount())
                if tree.topLevelItem(i).data(0, QtCore.Qt.UserRole)["part_number"] == "P51D-72-OML")
    assert head["id"] != base["id"], "PLM still shows the starting revision"
    (output / "p51-checked-in.json").write_text(json.dumps(
        {"part": head["part_number"], "label": head.get("label"), "id": head["id"],
         "base": base["id"]}, indent=2), encoding="utf-8")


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


def spline_scene_counts(view):
    """Inspect the sketch rendering independently of the solver geometry."""
    from pivy import coin

    counts = {}
    for name in ("PointsCoordinate0", "EditMarkersCoordinate", "CurvesCoordinate2"):
        search = coin.SoSearchAction()
        search.setName(coin.SbName(name))
        search.setInterest(coin.SoSearchAction.FIRST)
        search.setSearchingAll(True)
        search.apply(view.getSceneGraph())
        path = search.getPath()
        assert path is not None, name
        counts[name] = path.getTail().point.getNum()
    return counts


def check_sketch_scene(ui, output, progress):
    from PySide6 import QtGui as G, QtWidgets as W, QtCore as C
    from freecad_plus import panel, reference_image, editing
    from pivy import coin
    from component_checks import item_for
    step=lambda action:progress(output,'step',action=action)
    wait = QtTest.QTest.qWait
    step('fixture-reference')
    img=G.QImage(128,64,G.QImage.Format_RGBA8888)
    img.fill(G.QColor('#CFC7AF'))
    raster=str(output/'reference.png')
    assert img.save(raster)
    doc=document.new_document('SketchScene')
    path=output/"Scene.cadprt"
    root=document.validate(doc)
    owner=root.Definitions[0]
    editing.edit((root.Group[0],))
    a=owner.newObject('Sketcher::SketchObject','Target')
    b=owner.newObject('Sketcher::SketchObject','Guide')
    import Part
    b.addGeometry(Part.LineSegment(App.Vector(-23.,7.,0.),App.Vector(23.,8.,0.)),False)
    img=reference_image.save(doc,raster,None,54.,29.,dict(reference_image.defaults(),position=[0.,0.,.1]),result_name="Side reference")
    a.Visibility=False
    b.Visibility=True
    img.Visibility=False
    doc.recompute()
    document.save_document(doc,path)
    wait(500)

    def row(obj):
        node=item_for(tree,obj)
        tree.scrollToItem(node)
        wait(110)
        return tree.visualItemRect(node)

    def eye(o):
        rect=row(o)
        ui.click(tree.viewport(),C.QRect(tree.columnViewportPosition(1)+tree.columnWidth(1)//2,rect.center().y(),1,1))
        wait(345)

    def check_guides():
        def node(name):
            scan=coin.SoSearchAction()
            scan.setName(coin.SbName(name))
            scan.setInterest(coin.SoSearchAction.FIRST)
            scan.setSearchingAll(True)
            scan.apply(Gui.activeDocument().activeView().getSceneGraph())
            return scan.getPath().getTail()
        points = node("RootCrossCoordinate").point.getValues()
        assert points[0][0] < points[1][0] and points[2][1] < points[3][1]
        assert list(node("OriginPointMaterial").diffuseColor[0]) == [0., 0., 0.]
        assert node("EditMarkersCoordinate").point.getNum() == 0

    for index in range(3):
        step("enter-sketch-"+str(index))
        dock=panel._panel
        tabs=dock.tabs.tabBar()
        ui.click(tabs,tabs.tabRect(2))
        wait(320)
        tree=dock.trees[2]
        if index == 1:
            assert Gui.activeDocument().setEdit(a.Name)
        else:
            rect=row(a)
            rect.setLeft(rect.center().x())
            ui.click(tree.viewport(),rect)
            wait(150)
            ui.click(tree.viewport(),rect,double=True)
        wait(900)
        assert Gui.activeDocument().getInEdit()
        step('empty-sketch-geometry-' + str(index))
        scene = spline_scene_counts(Gui.activeDocument().activeView())
        assert scene["PointsCoordinate0"] == 0 and scene["CurvesCoordinate2"] == 0, scene
        if not index:
            eye(b)
            eye(img)
        step('inspect-scene-'+str(index))
        check_guides()
        if index:
            assert not b.Visibility and img.Visibility and not doc.LaterSketch.Visibility, 'Sketch edit leaked modeling visibility'
        ui.screenshot().save(str(output/('view'+str(index)+'.png')))
        box=next(w for w in ui.main.findChildren(W.QDialogButtonBox,"SketchOperationControls") if w.isVisible())
        ui.click(box.button(W.QDialogButtonBox.Close))
        wait(830)
        assert not Gui.activeDocument().getInEdit()
        if index == 0:
            late=owner.newObject('Sketcher::SketchObject','LaterSketch')
            late.Visibility=True
            doc.recompute()
            wait(330)
        if index == 1:
            step('save-doc')
            ui.menu("&File","Std_Save")
            wait(400)
            assert not Gui.getDocument(doc.Name).Modified
            names=(a.Name,b.Name,img.Name)
            ui.menu("&File","Std_CloseActiveWindow")
            wait(510)
            assert not App.listDocuments()
            doc=open_copy(ui,path,step)
            owner=document.validate(doc).Definitions[0]
            a,b,img=[doc.getObject(name) for name in names]
            wait(320)
    ui.menu("&File","Std_CloseAllWindows")
    wait(320)
    assert not App.listDocuments()


def check_nurbs_constraints(ui, output, progress):
    """Exercise the native command on a selection containing spline construction geometry."""
    import Part
    import Sketcher
    from freecad_plus import editing

    progress(output, "step", action="fixture-constrained-spline-and-poles")
    doc = document.new_document("Disposable NURBS constraint check")
    try:
        owner, = document.validate(doc).Definitions
        sketch = owner.newObject("Sketcher::SketchObject", "NurbsFixture")
        spline = Part.BSplineCurve()
        spline.interpolate([App.Vector(5, 2, 0), App.Vector(12, 14, 0), App.Vector(24, 3, 0)])
        index = sketch.addGeometry(spline)
        sketch.exposeInternalGeometry(index)
        dimension = sketch.addConstraint(Sketcher.Constraint("DistanceX", index, 1, 5.0))
        sketch.renameConstraint(dimension, "StartOffset")
        line = sketch.addGeometry(Part.LineSegment(App.Vector(35, 2, 0), App.Vector(40, 10, 0)))
        source = owner.newObject("Part::Feature", "Source")
        source.Shape = spline.toShape()
        doc.recompute()
        sketch.addExternal(source.Name, "Edge1")
        doc.recompute()
        assert sketch.solve() == 0
        helpers = [i for i in range(line) if sketch.Geometry[i].TypeId == "Part::GeomCircle"]
        assert helpers and sketch.ConstraintCount > 1

        def signature():
            return [(c.Type, c.First, c.FirstPos, c.Second, c.SecondPos,
                     c.Third, c.ThirdPos, c.Value, c.Name) for c in sketch.Constraints]

        types = [geo.TypeId for geo in sketch.Geometry]
        constraints = signature()
        poles = sketch.Geometry[index].getPoles()
        knots = sketch.Geometry[index].getKnots()

        def unchanged():
            assert signature()[:len(constraints)] == constraints, signature()
            assert [g.TypeId for g in sketch.Geometry[:line]] == types[:line]
            curve = sketch.Geometry[index]
            assert curve.getKnots() == knots and curve.getPoles() == poles
            assert sketch.solve() == 0

        editing.edit_feature(doc, sketch)
        QtTest.QTest.qWait(350)

        def convert(*edges):
            Gui.Selection.clearSelection()
            for edge in edges:
                Gui.Selection.addSelection(doc.Name, sketch.Name, edge)
            QtTest.QTest.qWait(130)
            names = {name for obj in Gui.Selection.getSelectionEx() for name in obj.SubElementNames}
            assert set(edges) <= names, names
            Gui.runCommand("Sketcher_BSplineConvertToNURBS", 0)
            QtTest.QTest.qWait(240)

        progress(output, "step", action="mixed-nurbs-selection")
        convert(*(f"Edge{i + 1}" for i in range(line + 1)))
        assert sketch.Geometry[line].TypeId == "Part::GeomBSplineCurve"
        unchanged()
        progress(output, "step", action="protected-pole-only")
        before = signature()
        count = sketch.GeometryCount
        convert(f"Edge{helpers[0] + 1}")
        assert sketch.GeometryCount == count and signature() == before
        unchanged()
        progress(output, "step", action="convert-external-spline-copy")
        convert("ExternalEdge1")
        assert sketch.GeometryCount > count
        assert sketch.Geometry[count].TypeId == "Part::GeomBSplineCurve"
        assert sketch.Geometry[count].getPoles() == poles and len(sketch.ExternalGeometry) == 1
        assert signature()[:len(before)] == before
        before = signature()
        count = sketch.GeometryCount
        Gui.Selection.clearSelection()
        controls = next(w for w in ui.main.findChildren(
            QtWidgets.QDialogButtonBox, "SketchOperationControls") if w.isVisible())
        ui.click(controls.button(QtWidgets.QDialogButtonBox.Close))
        QtTest.QTest.qWait(450)
        assert Gui.activeDocument().getInEdit() is None
        progress(output, "step", action="direct-nurbs-guard")
        for geo_id in range(line):
            sketch.convertToNURBS(geo_id)
            assert sketch.GeometryCount == count and signature() == before
            unchanged()
        progress(output, "step", action="roundtrip-nurbs-constraints")
        path = output / "ConstrainedConversion.cadprt"
        name = sketch.Name
        document.save_document(doc, path)
        ui.menu("&File", "Std_CloseActiveWindow")
        QtTest.QTest.qWait(350)
        assert not App.listDocuments()
        doc = open_copy(ui, path, lambda action: progress(output, "step", action=action))
        sketch = doc.getObject(name)
        assert sketch.GeometryCount == count and signature() == before
        unchanged()
    finally:
        if App.ActiveDocument is not None:
            App.closeDocument(App.ActiveDocument.Name)


def check_spline_snaps(ui, output, progress):
    from freecad_plus import editing
    import Part
    import Sketcher
    from shiboken6 import isValid
    wait = QtTest.QTest.qWait

    def step(name):
        progress(output, "step", action=name)

    def widget(cls, name):
        return next(w for w in ui.main.findChildren(cls, name) if isValid(w) and w.isVisible())

    step("spline-snap-scene")
    prefs = App.ParamGet("User parameter:BaseApp/Preferences/General")
    prefs.SetInt("TaskPanelUIMode", 1)
    prefs.SetInt("ToolbarUIMode", 0)
    prefs.SetInt("ModelPanelUIMode", 1)
    ui_modes.apply_modes()
    style = App.ParamGet("User parameter:BaseApp/Preferences/View")
    selection = style.GetUnsigned("SelectionColor")
    highlight = style.GetUnsigned("HighlightColor")
    style.SetUnsigned("SelectionColor", 0xFF22CCFF)
    style.SetUnsigned("HighlightColor", 0x18C4DFFF)
    path = output / "SplineRelations.cadprt"
    doc = document.new_document("Disposable through-point attachments")
    try:
        owner, = document.validate(doc).Definitions
        sketch = owner.newObject("Sketcher::SketchObject", "AttachedSpline")
        name = sketch.Name
        V = App.Vector
        for a, b in [((-48, 10), (-28, 10)), ((4, 7), (4, 34))]:
            ref = sketch.addGeometry(Part.LineSegment(V(*a, 0), V(*b, 0)), True)
            sketch.addConstraint(Sketcher.Constraint("DistanceX", ref, 1, a[0]))
            sketch.addConstraint(Sketcher.Constraint("DistanceY", ref, 1, a[1]))
            sketch.addConstraint(Sketcher.Constraint("Distance", ref, (V(*a, 0)-V(*b, 0)).Length))
            angle = math.atan2(b[1]-a[1], b[0]-a[0])
            sketch.addConstraint(Sketcher.Constraint("Angle", ref, angle))
        doc.recompute()
        arc = sketch.addGeometry(Part.Circle(V(42, 4, 0), V(0, 0, 1), 10), True)
        sketch.addConstraint(Sketcher.Constraint('Block', arc))
        doc.recompute()
        document.save_document(doc, path)
        editing.edit_feature(doc, sketch)
        wait(550)
        gui_doc = Gui.activeDocument()
        view = gui_doc.activeView()
        view.fitAll()
        wait(550)
        viewport = view.graphicsView().viewport()

        def project(x, y):
            sx, sy = view.getPointOnViewport(gui_doc.EditingTransform.multVec(V(x, y, 0)))
            scale = viewport.devicePixelRatioF()
            return QtCore.QPoint(round(sx / scale), round((viewport.height() * scale - sy - 1) / scale))

        def pick(x, y):
            p = project(x, y)
            assert viewport.rect().contains(p), (p, viewport.rect())
            move = QtGui.QMouseEvent(QtCore.QEvent.MouseMove, QtCore.QPointF(p),
                QtCore.QPointF(viewport.mapToGlobal(p)), QtCore.Qt.NoButton,
                QtCore.Qt.NoButton, QtCore.Qt.NoModifier)
            QtWidgets.QApplication.sendEvent(viewport, move)
            wait(160)
            ui.click(viewport, QtCore.QRect(p, QtCore.QSize(1, 1)))
            wait(200)
            step("placement-" + str(listing.count()))

        def choose(i, direction):
            ui.click(listing.viewport(), listing.visualItemRect(listing.item(i)))
            wait(130)
            combo = widget(QtWidgets.QComboBox, "BSplineDirection")
            assert combo.isEnabled(), [listing.item(k).text() for k in range(listing.count())]
            ui.click(combo, QtCore.QRect(combo.width()-15, combo.height()//2, 2, 2))
            wait(530)
            popup = combo.view()
            region = popup.visualRect(combo.model().index(direction, 0))
            assert popup.isVisible() and region.width() > 10
            ui.click(popup.viewport(), region)
            wait(320)
            assert combo.currentIndex() == direction, combo.currentText()

        step("activate-through")
        ui.toolbar("Sketcher_CreateBSpline")
        wait(240)
        task = ui.main.findChild(QtWidgets.QDockWidget, "Tasks")
        mode = next(w for w in task.findChildren(QtWidgets.QAbstractButton)
                    if isValid(w) and w.isVisible() and w.text() == "Through points")
        assert mode.isChecked(), "New open B-splines must start in Through points"
        listing = widget(QtWidgets.QListWidget, "BSplineCreationPoints")
        up = widget(QtWidgets.QPushButton, "BSplineMoveUp")
        down = widget(QtWidgets.QPushButton, "BSplineMoveDown")
        delete = widget(QtWidgets.QPushButton, "BSplineDeletePoint")
        finish = widget(QtWidgets.QPushButton, "BSplineFinish")

        def row(i):
            return listing.visualItemRect(listing.item(i))

        step("delete-first-last-and-only-point")
        pick(-21, 5)
        pick(-13, 17)
        pick(-10, 8)
        ui.click(listing.viewport(), row(0))
        assert not up.isEnabled() and down.isEnabled()
        ui.click(delete)
        assert listing.count() == 2 and finish.isEnabled()
        ui.click(listing.viewport(), row(1))
        assert not down.isEnabled() and up.isEnabled()
        QtTest.QTest.keyClick(listing, QtCore.Qt.Key_Delete)
        assert listing.count() == 1 and not finish.isEnabled()
        QtTest.QTest.keyClick(listing, QtCore.Qt.Key_Return)
        wait(100)
        assert sketch.GeometryCount == 3 and listing.isVisible()
        ui.click(delete)
        assert listing.count() == 0 and not delete.isEnabled() and not finish.isEnabled()

        step("reorder-snapped-points")
        pick(-28, 10)
        pick(17, 13)
        pick(4, 24)
        pick(32, 4)
        assert listing.count() == 4
        ui.drag(listing.viewport(), row(2).center(), row(1).center())
        assert listing.currentRow() == 1, listing.currentRow()
        step("set-direction")
        choose(0, 1)
        choose(1, 2)
        choose(3, 1)
        choose(1, 2)
        ui.click(listing.viewport(), row(0))
        ui.click(down)
        assert listing.currentRow() == 1
        assert widget(QtWidgets.QComboBox, "BSplineDirection").currentIndex() == 1
        ui.click(up)
        assert listing.currentRow() == 0
        ui.drag(listing.viewport(), row(1).center(), row(3).center())
        assert listing.currentRow() == 3
        assert widget(QtWidgets.QComboBox, "BSplineDirection").currentIndex() == 2
        ui.click(up)
        ui.click(up)
        assert listing.currentRow() == 1
        step("check-reordered-directions")
        ui.screenshot().scaledToWidth(1250).save(str(output / "relations.png"))
        from pivy import coin

        def colors(key):
            search = coin.SoSearchAction()
            search.setName(coin.SbName(key))
            search.setInterest(coin.SoSearchAction.FIRST)
            search.setSearchingAll(True)
            search.apply(view.getSceneGraph())
            assert search.getPath(), key
            return [list(c) for c in search.getPath().getTail().diffuseColor.getValues()]

        anchors = colors("EditMarkersMaterials")
        assert colors("SplineGuideInk")[0] == anchors[0]
        assert all(abs(a-b)<.005 for a, b in zip(anchors[0], (24/255, 196/255, 223/255)))
        assert all(abs(a-b)<.005 for a, b in zip(anchors[1], (1, 34/255, 204/255)))
        assert anchors[0] == anchors[2] == anchors[3] and anchors[1] != anchors[0], anchors
        step("point-menu-over-draft")
        location = project(4, 24)
        pick_position = QtCore.QRect(location, QtCore.QSize(1, 1))
        for label in ("Corner", "Straight", "Smooth"):
            def change_type(menu):
                assert menu.objectName() == "BSplinePointMenu"
                assert [a.text() for a in menu.actions()] == ["Smooth", "Straight", "Corner"]
                assert sum(a.isChecked() for a in menu.actions()) == 1
                action = next(a for a in menu.actions() if a.text() == label)
                ui.click(menu, menu.actionGeometry(action))
            ui.dialog_after(
                lambda: ui.click(viewport, pick_position, button=QtCore.Qt.RightButton),
                change_type, popup=True)
            wait(100)
            assert listing.currentRow() == 1 and listing.count() == 4
            assert widget(QtWidgets.QComboBox, "BSplinePointType").currentText() == label + " Point"
        step("finish-relations")
        ui.click(widget(QtWidgets.QPushButton, "BSplineFinish"))
        wait(1000)
        assert sketch.GeometryCount > 3
        assert sketch.Geometry[3].TypeId == "Part::GeomBSplineCurve"
        step("place-last-point-on-y-axis")
        ui.toolbar("Sketcher_CreateBSpline")
        wait(300)
        listing = widget(QtWidgets.QListWidget, "BSplineCreationPoints")
        pick(-40, 18)
        pick(-36, 24)
        pick(-18, 30)
        pick(-12, 21)
        ui.click(listing.viewport(), row(0))
        ui.click(widget(QtWidgets.QPushButton, "BSplineDeletePoint"))
        ui.click(listing.viewport(), row(2))
        QtTest.QTest.keyClick(listing, QtCore.Qt.Key_Delete)
        assert listing.count() == 2
        pick(0, 18)
        assert listing.count() == 3
        axis_id = sketch.GeometryCount
        ui.click(widget(QtWidgets.QPushButton, "BSplineFinish"))
        wait(650)

        def verify_axis():
            endpoint = sketch.Geometry[axis_id].EndPoint
            assert abs(endpoint.x) < 1e-5 and abs(endpoint.y - 18) < .6, endpoint
            assert any(c.Type == 'PointOnObject' and c.First == axis_id and c.FirstPos == 2
                       and c.Second == -2 for c in sketch.Constraints), sketch.Constraints

        verify_axis()
        box = widget(QtWidgets.QDialogButtonBox, "SketchOperationControls")
        ui.click(box.button(QtWidgets.QDialogButtonBox.Close))
        wait(660)
        ui.menu("&File", "Std_Save")
        wait(400)
        ui.menu("&File", "Std_CloseActiveWindow")
        wait(520)
        assert not App.listDocuments()
        doc = open_copy(ui, path, step)
        sketch = doc.getObject(name)
        assert sketch.solve() == 0
        verify_axis()
        step("verified-axis-after-reopen")
        curve = sketch.Geometry[3]
        poles = curve.getPoles()
        assert (curve.StartPoint - sketch.Geometry[0].EndPoint).Length < 1e-5
        assert abs(poles[3].x - 4) < 1e-5 and abs((poles[9]-sketch.Geometry[2].Center).Length-10) < 1e-5
        assert abs((poles[9]-poles[8]).dot(poles[9]-sketch.Geometry[2].Center)) < 1e-5
        assert max(abs(poles[a].y - poles[b].y) for a, b in [(1, 0), (2, 3), (4, 3)]) < 1e-5
        step("change-reference-angle-and-location")
        sketch.setDatum(0, App.Units.Quantity("-45 mm"))
        sketch.setDatum(3, App.Units.Quantity("10 deg"))
        sketch.setDatum(4, App.Units.Quantity("6 mm"))
        sketch.setDatum(7, App.Units.Quantity("105 deg"))
        doc.recompute()
        assert sketch.solve() == 0
        curve = sketch.Geometry[3]
        after = curve.getPoles()
        line = sketch.Geometry[0]
        ref = sketch.Geometry[1]
        assert (curve.StartPoint-line.EndPoint).Length < 1e-5
        assert (curve.StartPoint-poles[0]).Length > 1
        assert (after[3]-poles[3]).Length > .1

        def unit(vec):
            return vec / vec.Length

        assert abs(unit(after[1]-after[0]).cross(unit(line.EndPoint-line.StartPoint)).Length) < 1e-6
        for i in (2, 4):
            assert abs(unit(after[3]-after[i]).dot(unit(ref.EndPoint-ref.StartPoint))) < 1e-6
        assert unit(ref.EndPoint-ref.StartPoint).cross(after[3]-ref.StartPoint).Length < 1e-6
        assert abs((after[9]-sketch.Geometry[2].Center).Length-10) < 1e-5
        assert abs((after[9]-after[8]).dot(after[9]-sketch.Geometry[2].Center)) < 1e-5

        step("reorder-reopened-axis-endpoint")
        def edit_axis_curve():
            nonlocal gui_doc, view, viewport, listing
            editing.edit_feature(doc, sketch)
            wait(650)
            gui_doc = Gui.activeDocument()
            view = gui_doc.activeView()
            view.fitAll()
            wait(550)
            viewport = view.graphicsView().viewport()
            spline = sketch.Geometry[axis_id]
            hit = spline.value(.5)
            ui.click(viewport, QtCore.QRect(project(hit.x, hit.y), QtCore.QSize(1, 1)), double=True)
            wait(420)
            listing = widget(QtWidgets.QListWidget, "BSplineCreationPoints")
            assert listing.count() == 3
            return spline.getPoles()[::3]

        original = edit_axis_curve()
        ui.drag(listing.viewport(), row(2).center(), row(1).center())
        assert listing.currentRow() == 1
        ui.click(widget(QtWidgets.QPushButton, "BSplineFinish"))
        wait(650)
        assert sketch.solve() == 0
        reordered = sketch.Geometry[axis_id].getPoles()[::3]
        assert all((reordered[i] - original[j]).Length < 1e-5 for i, j in enumerate([0, 2, 1])), (
            original, reordered)
        assert any(c.Type == "PointOnObject" and c.Second == -2 and any(
            a.Type == "InternalAlignment" and a.First == c.First and a.Second == axis_id
            and (sketch.Geometry[c.First].Center - reordered[1]).Length < 1e-5
            for a in sketch.Constraints)
            for c in sketch.Constraints), sketch.Constraints
        step("verified-reopened-reorder")
        # An extra save verifies the axis link survives the endpoint becoming a join.
        box = widget(QtWidgets.QDialogButtonBox, "SketchOperationControls")
        ui.click(box.button(QtWidgets.QDialogButtonBox.Close))
        wait(650)
        ui.menu("&File", "Std_Save")
        wait(400)
        ui.menu("&File", "Std_CloseActiveWindow")
        wait(550)
        doc = open_copy(ui, path, step)
        sketch = doc.getObject(name)
        assert sketch.solve() == 0
        current = sketch.Geometry[axis_id].getPoles()[::3]
        assert all((a - b).Length < 1e-5 for a, b in zip(current, reordered, strict=True))
        assert any(c.Type == "PointOnObject" and c.Second == -2 and c.First >= 0
                   and (sketch.Geometry[c.First].Center - current[1]).Length < 1e-5
                   for c in sketch.Constraints), sketch.Constraints
        step("verified-saved-axis-join")

        step("delete-saved-endpoints-and-recover-from-one")
        edit_axis_curve()
        apply = widget(QtWidgets.QPushButton, "BSplineFinish")
        delete = widget(QtWidgets.QPushButton, "BSplineDeletePoint")
        ui.click(listing.viewport(), row(0))
        ui.click(delete)
        assert listing.count() == 2 and apply.isEnabled()
        ui.click(listing.viewport(), row(1))
        ui.click(delete)
        assert listing.count() == 1 and not apply.isEnabled()
        pick(-22, 26)
        assert listing.count() == 2 and apply.isEnabled()
        ui.click(apply)
        wait(550)
        assert not isValid(listing) or not listing.isVisible()
        assert sketch.solve() == 0
        shortened = sketch.Geometry[axis_id]
        assert (shortened.StartPoint - current[1]).Length < 1e-5, shortened.StartPoint
        assert (shortened.EndPoint - V(-22, 26, 0)).Length < .6, shortened.EndPoint
        step("verified-saved-endpoint-deletes")
    finally:
        style.SetUnsigned("SelectionColor", selection)
        style.SetUnsigned("HighlightColor", highlight)
        if App.ActiveDocument:
            App.closeDocument(App.ActiveDocument.Name)


def check_sketch_guide_priority(ui, output, progress):
    """Click through coincident sketch guides, then verify the exposed guides."""
    import Part
    from freecad_plus import editing

    doc = document.new_document("Sketch guide priority")
    try:
        owner = editing.edit((document.validate(doc).Group[0],))
        sketch = owner.newObject("Sketcher::SketchObject", "Sketch")
        vector = App.Vector
        sketch.addGeometry(Part.LineSegment(vector(-40, 0, 0), vector(40, 0, 0)), False)
        sketch.addGeometry(Part.LineSegment(vector(0, 10, 0), vector(0, 35, 0)), True)
        sketch.addGeometry(Part.LineSegment(vector(0, -24, 0), vector(24, -24, 0)), False)
        gui = Gui.activeDocument()
        view = gui.activeView()
        viewport = view.graphicsView().viewport()

        def enter():
            doc.recompute()
            assert gui.setEdit(sketch.Name)
            QtTest.QTest.qWait(700)
            view.fitAll()
            QtTest.QTest.qWait(400)

        def pick(x, y, expected):
            progress(output, "step", action=f"pick-{expected}-at-{x}-{y}")
            Gui.Selection.clearSelection()
            px, py = view.getPointOnViewport(gui.EditingTransform.multVec(vector(x, y, 0)))
            ratio = viewport.devicePixelRatioF()
            point = QtCore.QPoint(round(px / ratio), round(viewport.height() - (py + 1) / ratio))
            move = QtGui.QMouseEvent(
                QtCore.QEvent.MouseMove, QtCore.QPointF(point),
                QtCore.QPointF(viewport.mapToGlobal(point)),
                QtCore.Qt.NoButton, QtCore.Qt.NoButton, QtCore.Qt.NoModifier,
            )
            QtWidgets.QApplication.sendEvent(viewport, move)
            QtTest.QTest.qWait(150)
            ui.click(viewport, QtCore.QRect(point, QtCore.QSize(1, 1)))
            QtTest.QTest.qWait(200)
            hits = [name.split(".")[-1] for entry in Gui.Selection.getSelectionEx()
                    for name in entry.SubElementNames]
            with (output / "picks.txt").open("a") as report:
                print(x, y, expected, hits, file=report)
            assert hits == [expected], (x, y, expected, hits)

        enter()
        frame = ui.screenshot()
        ratio = viewport.devicePixelRatioF()
        middle = viewport.mapTo(ui.main, viewport.rect().center())
        frame.copy(round(middle.x() * ratio) - 430, round(middle.y() * ratio) - 260,
                   860, 520).save(str(output / "overlap.png"))
        pick(18, 0, "Edge1")
        pick(0, 0, "Edge1")
        pick(0, 21, "Edge2")
        pick(0, -24, "Vertex5")
        pick(0, -12, "V_Axis")
        gui.resetEdit()
        sketch.addGeometry(Part.Point(vector(0, 0, 0)), False)
        enter()
        pick(0, 0, "Vertex7")
        gui.resetEdit()
        sketch.delGeometry(3)
        sketch.delGeometry(0)
        enter()
        pick(0, 0, "RootPoint")
        pick(14, 0, "H_Axis")
        gui.resetEdit()
    finally:
        App.closeDocument(doc.Name)


def check_spline_creation(ui, output, progress):
    from freecad_plus import editing
    from shiboken6 import isValid

    check_nurbs_constraints(ui, output, progress)
    check_sketch_scene(ui, output, progress)
    progress(output, "step", action="prepare-blank-sketch")
    prefs = App.ParamGet("User parameter:BaseApp/Preferences/General")
    prefs.SetInt("ModelPanelUIMode", 1)
    prefs.SetInt("ToolbarUIMode", 0)
    prefs.SetInt("TaskPanelUIMode", 1)
    ui_modes.apply_modes()
    doc = document.new_document("Disposable B-spline creation")
    try:
        owner, = document.validate(doc).Definitions
        sketch = owner.newObject("Sketcher::SketchObject", "SplineFixture")
        sketch_name = sketch.Name
        path = output / "ThroughPointsRoundTrip.cadprt"
        document.save_document(doc, path)
        doc.recompute()
        editing.edit_feature(doc, sketch)
        QtTest.QTest.qWait(350)
        gui_doc = Gui.activeDocument()
        view = gui_doc.activeView()
        viewport = view.graphicsView().viewport()

        def widget(kind, name):
            return next(w for w in ui.main.findChildren(kind, name) if isValid(w) and w.isVisible())

        def position(x, y):
            return QtCore.QPoint(round(x * viewport.width()), round(y * viewport.height()))

        def project(point):
            x, y = view.getPointOnViewport(gui_doc.EditingTransform.multVec(point))
            scale = viewport.devicePixelRatioF()
            return QtCore.QPoint(round(x / scale), round((viewport.height() * scale - y - 1) / scale))

        def pick(point, *, double=False):
            move = QtGui.QMouseEvent(
                QtCore.QEvent.MouseMove, QtCore.QPointF(point),
                QtCore.QPointF(viewport.mapToGlobal(point)),
                QtCore.Qt.NoButton, QtCore.Qt.NoButton, QtCore.Qt.NoModifier,
            )
            QtWidgets.QApplication.sendEvent(viewport, move)
            ui.click(viewport, QtCore.QRect(point, QtCore.QSize(1, 1)), double=double)
            QtTest.QTest.qWait(50)

        def check_editor(mode, count):
            listing = widget(QtWidgets.QListWidget, "BSplineCreationPoints")
            assert listing.count() == count, (mode, listing.count(), count)
            selected = [w.text() for w in ui.main.findChildren(QtWidgets.QRadioButton)
                        if isValid(w) and w.isVisible() and w.isChecked()
                        and w.text() in ("Through points", "By poles")]
            assert selected == [mode], selected

        def check_resting_splines(count):
            scene = spline_scene_counts(view)
            # This fixture contains only open splines and their support geometry.
            assert scene["PointsCoordinate0"] == 2 * count, scene
            assert scene["CurvesCoordinate2"] == 0, scene
            assert scene["EditMarkersCoordinate"] == 0, scene

        for mode, slug in (("By poles", "control-poles"), ("Through points", "through-points")):
            progress(output, "step", action="draw-" + slug)
            initial = sketch.GeometryCount
            ui.toolbar("Sketcher_CreateBSpline")
            QtTest.QTest.qWait(80)
            points = widget(QtWidgets.QListWidget, "BSplineCreationPoints")
            finish = widget(QtWidgets.QPushButton, "BSplineFinish")
            task = ui.main.findChild(QtWidgets.QDockWidget, "Tasks")
            modes = {w.text(): w for w in task.findChildren(QtWidgets.QAbstractButton)
                     if isValid(w) and w.isVisible() and w.isCheckable()}
            assert mode in modes, (mode, tuple(modes))
            through, poles = modes["Through points"], modes["By poles"]
            assert all(isinstance(w, QtWidgets.QRadioButton) for w in (through, poles))
            assert through.x() < poles.x()
            assert not task.findChild(QtWidgets.QCheckBox, "BSplineShowPrevious").isVisible()
            assert modes["Through points"].isChecked(), "Through points must be the default"
            mode_button = modes[mode]
            if not mode_button.isChecked():
                ui.click(mode_button)
            assert mode_button.isChecked() and not finish.isEnabled()
            picks = [position(x, y) for x, y in ((.21, .53), (.35, .37), (.49, .54), (.63, .36), (.77, .53))]
            for point in picks:
                pick(point)
            assert points.count() == len(picks), (mode, points.count())
            assert sketch.GeometryCount == initial, "Draft picks committed sketch geometry"
            moved = picks[2] + QtCore.QPoint(0, 28)
            ui.drag(viewport, picks[2], moved)
            assert points.currentRow() == 2, f"{mode}: dragging did not target the third entry"
            ui.click(points.viewport(), points.visualItemRect(points.item(1)))
            QtTest.QTest.keyClick(points, QtCore.Qt.Key_Delete)
            assert points.count() == 4, f"{mode}: Delete did not remove an interior entry"
            ui.screenshot().save(str(output / (slug + ".png")))
            ui.click(finish)
            QtTest.QTest.qWait(160)
            curves = [curve for curve in sketch.Geometry if curve.TypeId == "Part::GeomBSplineCurve"]
            expected = 1 if slug == "control-poles" else 2
            assert len(curves) == expected, (mode, len(curves))
            check_resting_splines(expected)
            curve = curves[-1]
            saved = (curve.getPoles() if slug == "control-poles"
                     else [curve.value(knot) for knot in curve.getKnots()])
            assert len(saved) == 4
            tolerance = 9
            for actual, expected_point in zip(saved, (picks[0], moved, picks[3], picks[4]), strict=True):
                projected = project(actual)
                assert (projected - expected_point).manhattanLength() <= tolerance, (
                    mode, projected, expected_point,
                )
        progress(output, "step", action="keep-through-points-on-nurbs-conversion")
        before_conversion = sketch.GeometryCount
        sketch.convertToNURBS(before_conversion - 1)
        assert sketch.GeometryCount == before_conversion
        assert sketch.Geometry[-1].getKnots() == curve.getKnots()
        assert sketch.Geometry[-1].getPoles() == curve.getPoles()
        progress(output, "step", action="select-and-explicitly-edit-through-spline")
        assert not sketch.Shape.isNull(), "Finish left the sketch without pickable geometry"
        edge = f"Edge{sketch.GeometryCount}"
        knots = curve.getKnots()
        location = project(curve.value((knots[1] + knots[2]) / 2))
        original = curve.getPoles()
        pick(location)
        QtTest.QTest.qWait(QtWidgets.QApplication.doubleClickInterval() + 50)
        assert any(name.split(".")[-1] == edge for s in Gui.Selection.getSelectionEx()
                   for name in s.SubElementNames)
        assert not any(isValid(w) and w.isVisible() for w in ui.main.findChildren(
            QtWidgets.QListWidget, "BSplineCreationPoints"))
        assert sketch.Geometry[-1].getPoles() == original
        progress(output, "step", action="right-click-selected-spline-in-edit-view")

        def dismiss_sketch_menu(menu):
            assert isinstance(menu, QtWidgets.QMenu)
            assert menu.parentWidget() == viewport
            assert any(action.text().replace("&", "") == "Edit" for action in menu.actions())
            QtTest.QTest.keyClick(menu, QtCore.Qt.Key_Escape)

        hit = QtCore.QRect(location, QtCore.QSize(1, 1))
        ui.dialog_after(lambda: ui.click(viewport, hit, button=QtCore.Qt.RightButton),
                        dismiss_sketch_menu, popup=True)
        assert gui_doc.getInEdit() and sketch.Geometry[-1].getPoles() == original
        ui.click(viewport, hit, double=True)
        QtTest.QTest.qWait(150)
        listing = widget(QtWidgets.QListWidget, "BSplineCreationPoints")
        assert listing.count() == len(saved)
        assert spline_scene_counts(view)["EditMarkersCoordinate"] >= len(saved)
        previous = widget(QtWidgets.QCheckBox, "BSplineShowPrevious")
        task.grab().save(str(output / 'spline-edit.png'))
        assert not previous.isChecked()
        assert spline_scene_counts(view)["PointsCoordinate0"] == 2, spline_scene_counts(view)
        ui.click(previous, QtCore.QRect(0, 0, 18, previous.height()))
        QtTest.QTest.qWait(120)
        assert previous.isChecked() and spline_scene_counts(view)["PointsCoordinate0"] == 4, spline_scene_counts(view)
        assert sketch.Geometry[-1].getPoles() == original
        ui.click(previous, QtCore.QRect(0, 0, 18, previous.height()))
        QtTest.QTest.qWait(120)
        assert not previous.isChecked() and spline_scene_counts(view)["PointsCoordinate0"] == 2, spline_scene_counts(view)
        assert widget(QtWidgets.QPushButton, "BSplineFinish").text() == "Apply"
        ui.click(widget(QtWidgets.QPushButton, "BSplineFinish"))
        QtTest.QTest.qWait(150)
        assert sketch.Geometry[-1].getPoles() == original
        check_resting_splines(2)
        progress(output, "step", action="cancel-hidden-original")
        ui.click(viewport, hit, double=True)
        QtTest.QTest.qWait(180)
        assert not widget(QtWidgets.QCheckBox, "BSplineShowPrevious").isChecked()
        assert spline_scene_counts(view)["PointsCoordinate0"] == 2
        ui.shortcut(QtCore.Qt.Key_Escape, QtCore.Qt.NoModifier)
        QtTest.QTest.qWait(190)
        assert sketch.Geometry[-1].getPoles() == original
        check_resting_splines(2)
        progress(output, "step", action="delete-through-spline-from-elements")
        tree = widget(QtWidgets.QListWidget, "listWidgetElements")
        def through_row():
            return next(tree.item(i) for i in range(tree.count())
                        if tree.item(i).data(QtCore.Qt.UserRole) == sketch.GeometryCount - 1)

        def delete_curve(menu):
            commands = {a.text().replace("&", ""): a for a in menu.actions()}
            assert commands["Edit"].isEnabled() and commands["Delete"].isEnabled()
            ui.click(menu, menu.actionGeometry(commands["Delete"]))

        rect = visible_row(tree, through_row())
        rect.setLeft(rect.center().x())
        ui.dialog_after(lambda: ui.context_menu(tree.viewport(), rect.center()), delete_curve, popup=True)
        QtTest.QTest.qWait(200)
        assert sketch.GeometryCount == initial
        assert len([g for g in sketch.Geometry if g.TypeId == "Part::GeomBSplineCurve"]) == 1
        ui.shortcut(QtCore.Qt.Key_Z, QtCore.Qt.ControlModifier)
        QtTest.QTest.qWait(200)
        assert sketch.Geometry[-1].getPoles() == original
        progress(output, "step", action="cancel-b-spline-draft")
        before = sketch.GeometryCount
        ui.toolbar("Sketcher_CreateBSpline")
        pick(position(.24, .72))
        pick(position(.62, .74))
        ui.shortcut(QtCore.Qt.Key_Escape, QtCore.Qt.NoModifier)
        assert sketch.GeometryCount == before
        assert not any(isValid(w) and w.isVisible() for w in ui.main.findChildren(
            QtWidgets.QListWidget, "BSplineCreationPoints"))

        check_resting_splines(2)
        # Exercise the same saved component twice. A clean second Save or a stale
        # file must not pass as a persisted edit.
        for route, offset in (("menu", 24), ("shortcut", -32)):
            progress(output, "step", action="edit-through-point-before-" + route)
            curve = sketch.Geometry[-1]
            pick(project(curve.value(knots[1] + .43 * (knots[2] - knots[1]))), double=True)
            QtTest.QTest.qWait(150)
            listing = widget(QtWidgets.QListWidget, "BSplineCreationPoints")
            assert listing.count() == len(saved)
            assert not widget(QtWidgets.QCheckBox, "BSplineShowPrevious").isChecked()
            origin = project(curve.value(knots[2]))
            goal = origin + QtCore.QPoint(8, offset)
            ui.drag(viewport, origin, goal)
            QtTest.QTest.qWait(120)
            ui.click(widget(QtWidgets.QPushButton, "BSplineFinish"))
            QtTest.QTest.qWait(200)
            curve = sketch.Geometry[-1]
            assert (project(curve.value(knots[2])) - goal).manhattanLength() <= 6
            expected_poles = curve.getPoles()
            expected_anchors = [curve.value(k) for k in knots]
            controls = widget(QtWidgets.QDialogButtonBox, "SketchOperationControls")
            ui.click(controls.button(QtWidgets.QDialogButtonBox.Close))
            QtTest.QTest.qWait(300)
            assert gui_doc.getInEdit() is None and gui_doc.Modified
            progress(output, "step", action="save-edited-spline-" + route)
            ui.click(viewport, QtCore.QRect(30, 30, 6, 6))
            QtTest.QTest.qWait(200)
            if route == "menu":
                ui.menu("&File", "Std_Save")
            else:
                ui.shortcut(QtCore.Qt.Key_S, QtCore.Qt.ControlModifier)
            QtTest.QTest.qWait(250)
            assert not gui_doc.Modified
            ui.menu("&File", "Std_CloseActiveWindow")
            QtTest.QTest.qWait(300)
            assert not App.listDocuments()
            doc = open_copy(ui, path, lambda action: progress(output, "step", action=action))
            sketch = doc.getObject(sketch_name)
            assert not sketch.Shape.isNull()
            curve = sketch.Geometry[-1]
            assert curve.getKnots() == knots
            key = "SketcherBSplineThroughPointCount"
            assert curve.getExtensionOfName(key).Value == len(saved)
            by_poles = next(g for g in sketch.Geometry if g.TypeId == "Part::GeomBSplineCurve")
            assert by_poles.getExtensionOfName(key).Value == 0
            for anchor, knot in zip(expected_anchors, knots, strict=True):
                assert (anchor - curve.value(knot)).Length < 1e-10
            for before_save, reopened in zip(expected_poles, curve.getPoles(), strict=True):
                assert (before_save - reopened).Length < 1e-10, route
            edit_sketch(ui, doc, name=sketch_name)
            gui_doc = Gui.activeDocument()
            view = gui_doc.activeView()
            viewport = view.graphicsView().viewport()
            if route == "shortcut":
                # The two curves overlap in projection. Target the exact Elements row.
                tree = widget(QtWidgets.QListWidget, "listWidgetElements")

                def edit_curve(menu):
                    action = next(a for a in menu.actions() if a.text().replace("&", "") == "Edit")
                    ui.click(menu, menu.actionGeometry(action))

                def open_editor(index):
                    item = next(tree.item(i) for i in range(tree.count())
                                if tree.item(i).data(QtCore.Qt.UserRole) == index)
                    rect = visible_row(tree, item)
                    rect.setLeft(rect.center().x())
                    ui.dialog_after(lambda: ui.context_menu(tree.viewport(), rect.center()),
                                    edit_curve, popup=True)
                    QtTest.QTest.qWait(180)

                open_editor(sketch.GeometryCount - 1)
                check_editor("Through points", len(saved))
                ui.screenshot().save(str(output / "through-points-reopened.png"))
                ui.shortcut(QtCore.Qt.Key_Escape, QtCore.Qt.NoModifier)
                QtTest.QTest.qWait(200)
                # A four-pole cubic has the same shape in either mode.
                pole_index = next(i for i, g in enumerate(sketch.Geometry)
                                  if g.TypeId == "Part::GeomBSplineCurve")
                open_editor(pole_index)
                check_editor("By poles", 4)
                ui.click(next(w for w in ui.main.findChildren(QtWidgets.QRadioButton)
                              if isValid(w) and w.isVisible() and w.text() == "Through points"))
                check_editor("Through points", 2)
                ui.click(widget(QtWidgets.QPushButton, "BSplineFinish"))
                QtTest.QTest.qWait(200)
                assert sketch.Geometry[pole_index].getExtensionOfName(key).Value == 2
                open_editor(pole_index)
                check_editor("Through points", 2)
                ui.shortcut(QtCore.Qt.Key_Escape, QtCore.Qt.NoModifier)
                QtTest.QTest.qWait(200)
    except Exception:
        ui.screenshot().save(str(output / "spline-creation-failure.png"))
        raise
    finally:
        if App.ActiveDocument is not None:
            App.closeDocument(App.ActiveDocument.Name)

    check_spline_snaps(ui, output, progress)
