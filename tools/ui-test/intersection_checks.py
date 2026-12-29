# SPDX-License-Identifier: LGPL-2.1-or-later
"""Intersection curve: real sketch task, disposable source edges, stored point checks."""
import FreeCAD as App
import FreeCADGui as Gui
import Part
import Sketcher
from PySide6 import QtCore, QtGui, QtTest, QtWidgets

from freecad_plus import document, editing, intersection_task, intersections, ui_modes
from p51_checks import open_copy

V = App.Vector
wait = QtTest.QTest.qWait


def fixture(owner):
    cases = []

    def edge(label, shape, expected):
        obj = owner.newObject("Part::Feature", label)
        obj.Shape = shape
        obj.ViewObject.LineWidth = 3
        cases.append((obj.Name, shape.valueAt((shape.FirstParameter + shape.LastParameter) / 2), expected))

    def spline(poles):
        curve = Part.BSplineCurve()
        curve.buildFromPolesMultsKnots(poles, [4, 4], [0., 1.], False, 3)
        return curve

    def expected_hit(start, end):
        # The crossing fixtures are symmetric about z=0.
        if start.z == 0:
            return start
        if end.z == 0:
            return end
        return (start + end) / 2

    for col, (kind, start_z, end_z) in enumerate([
        ("Crossing", -8, 8), ("End", -10, 0), ("Start", 0, 10), ("ReverseEnd", 10, 0)
    ]):
        x = -42 + 25 * col
        start, end = V(x - 6, -18, start_z), V(x + 6, -10, end_z)
        expected = expected_hit(start, end)
        edge("Line" + kind, Part.makeLine(start, end), expected)
        start, end = V(x - 6, 11, start_z), V(x + 6, 19, end_z)
        expected = expected_hit(start, end)
        edge("Spline" + kind, spline([start, V(x - 5, 20, start_z), V(x + 5, 10, end_z), end]).toShape(), expected)
    edge("ArcEnd", Part.Arc(V(48, 9, -8), V(52, 11, -4), V(53, 13, 0)).toShape(), V(53, 13, 0))
    edge("SplineTangentEnd", spline([V(45, -16, 9), V(46, -8, 6), V(50, -9, 0),
                                    V(55, -14, 0)]).toShape(), V(55, -14, 0))
    # Same piecewise cubic and knot multiplicities as the Through points tool.
    through = Part.BSplineCurve()
    through.buildFromPolesMultsKnots(
        [V(-46, 12, 0), V(-42, 10, 0), V(-40, 8, 0), V(-38, 8, 0),
         V(-36, 8, 0), V(-32, 3, 0), V(-29, 0, 0)],
        [4, 3, 4], [0., 1., 2.], False, 3)
    # Earlier sketches live on vertical planes, as in section/profile workflows.
    for label, height, geometry in [
        ('LineSketch', -25, Part.LineSegment(V(-30, -8, 0), V(-16, 0, 0))),
        ('SplineSketch', 28, spline([V(-5, 7, 0), V(1, 10, 0), V(9, 4, 0), V(14, 0, 0)])),
        ('ThroughPointsSketch', 31, through),
    ]:
        source = owner.newObject('Sketcher::SketchObject', label)
        source.Placement = App.Placement(V(0, height, 0), App.Rotation(V(1, 0, 0), 90))
        if label == 'ThroughPointsSketch':
            # Do not assume that VertexN maps to Edge1 or EdgeN.
            source.addGeometry(Part.LineSegment(V(-10, 16, 0), V(-6, 17, 0)))
        source.addGeometry(geometry)
        source.Document.recompute()
        shape = source.Shape.Edges[-1]
        hit = shape.valueAt((shape.FirstParameter + shape.LastParameter) / 2)
        cases.append((source.Name, hit, source.Placement.multVec(geometry.EndPoint)))
    edge("NormalLineEnd", Part.makeLine(V(41, 29, 12), V(41, 29, 0)), V(41, 29, 0))
    return cases


def check_intersections(ui, output, progress):
    def step(action, **values):
        progress(output, "step", action=action, **values)

    def linked_points(sketch, offset=V()):
        info = sketch.externalGeometryInfo()
        points = sketch.ExternalGeo[2:]
        assert sketch.isValid() and sketch.solve() == 0, sketch.State
        assert len(info) == len(points) == len(cases), (info, points)
        assert len({tag for _, tag, _ in info}) == len(info), info
        for point, (name, _, target) in zip(points, cases, strict=True):
            assert not Sketcher.ExternalGeometryFacade(point).testFlag('Missing'), name
            assert point.TypeId == 'Part::GeomPoint', (name, point)
            assert (point.toShape().Point - target - offset).Length < 1e-6, (name, point, target)
        return [tag for _, tag, ref in info]

    prefs = App.ParamGet("User parameter:BaseApp/Preferences/General")
    for key in ('TaskPanelUIMode', 'ModelPanelUIMode', 'ToolbarUIMode'):
        prefs.SetInt(key, 1)
    ui_modes.apply_modes()
    ui.main.showMaximized()
    path = output / 'Intersections.cadprt'
    doc = document.new_document("Disposable intersections")
    doc_name = doc.Name
    try:
        owner, = document.validate(doc).Definitions
        cases = fixture(owner)
        miss = owner.newObject("Part::Feature", "StopsShort")
        miss.Shape = Part.makeLine(V(24, 25, -7), V(35, 28, -0.001))
        miss.Visibility = False
        joint = owner.newObject('Part::Feature', 'SharedEndpoint')
        joint.Shape = Part.makePolygon([V(14, 24, 6), V(20, 26, 0), V(25, 22, 5)])
        joint.Visibility = True
        sketch = owner.newObject('Sketcher::SketchObject', 'Section')
        doc.recompute()
        document.save_document(doc, path)
        try:
            intersections.section(owner, sketch, [(miss, 'Edge1')])
        except ValueError as error:
            assert miss.Label in str(error), error
            step('verified-no-point-short-of-plane')
        else:
            raise AssertionError('A line 0.001 mm short of the plane produced a false point')

        # Admission checks for ambiguous and off-plane vertices must leave
        # the sketch untouched. The actual successful picks below use the UI.
        for obj, sub, message in ((joint, 'Vertex2', 'share this endpoint'),
                                  (miss, 'Vertex2', 'off the sketch plane'),
                                  (doc.LineEnd, 'Vertex1', 'off the sketch plane')):
            try:
                intersections.canonical(owner, sketch, (obj, sub))
            except ValueError as error:
                assert message in str(error), (obj.Name, error)
            else:
                raise AssertionError((obj.Name, sub, "Unexpected endpoint selection"))
        assert not sketch.externalGeometryInfo()
        step('verified-ambiguous-and-off-plane-picks')

        def edge_name(name):
            return 'Edge2' if name == 'ThroughPointsSketch' else 'Edge1'

        # Check the preview independently before committing through the task.
        for name, _, expected in cases:
            shape, = intersections.section(owner, sketch, [(doc.getObject(name), edge_name(name))])
            assert not shape.Edges and len(shape.Vertexes) == 1, (name, shape)
            assert (shape.Vertexes[0].Point - expected).Length < 1e-6, name
            step('preview-' + name)
        editing.edit_feature(doc, sketch)
        wait(650)
        gui = Gui.activeDocument()
        view = gui.activeView()
        view.fitAll()
        wait(650)
        viewport = view.graphicsView().viewport()
        orientation = view.getCameraOrientation()
        assert (orientation.multVec(V(0, 0, 1)) - V(0, 0, 1)).Length < 1e-6, orientation
        def sketch_panels():
            dock = ui.main.findChild(QtWidgets.QDockWidget, 'Tasks')
            return {w.metaObject().className() for w in dock.findChildren(QtWidgets.QWidget)
                    if w.isVisible() and w.metaObject().className().startswith('SketcherGui::TaskSketcher')}

        initial_panels = sketch_panels()
        assert initial_panels
        step('activate-external-intersection', orientation=str(orientation))
        for key in (QtCore.Qt.Key_G, QtCore.Qt.Key_I):
            ui.shortcut(key, QtCore.Qt.NoModifier)
            wait(100)
        wait(480)
        task = intersection_task._active
        assert not sketch_panels(), sketch_panels()
        assert task is not None, "G, I did not start External Intersection"

        def pick(name, hit, expected_kind):
            sx, sy = view.getPointOnViewport(hit)
            scale = viewport.devicePixelRatioF()
            p = QtCore.QPoint(round(sx / scale), round(viewport.height() - sy / scale - 1))
            event = QtGui.QMouseEvent(QtCore.QEvent.MouseMove, QtCore.QPointF(p),
                QtCore.QPointF(viewport.mapToGlobal(p)), QtCore.Qt.NoButton,
                QtCore.Qt.NoButton, QtCore.Qt.NoModifier)
            QtWidgets.QApplication.sendEvent(viewport, event)
            wait(140)
            hovered = Gui.Selection.getPreselection()
            subnames = list(hovered.SubElementNames) if hovered else []
            assert any(sub.rsplit(".", 1)[-1].startswith(expected_kind)
                       and name in sub.split(".")[:-1] for sub in subnames), (name, subnames)
            ui.click(viewport, QtCore.QRect(p, QtCore.QSize(1, 1)))
            wait(310)
            return subnames

        pick(joint.Name, V(20, 26, 0), "Vertex")
        assert not task.refs, task.refs
        assert any("share this endpoint" in item.text() for item in task.form.findChildren(
            QtWidgets.QLabel) if item.isVisible()), task.status.text()
        step("shared-endpoint-guidance")

        for name, middle, endpoint in cases:
            crossing = "Crossing" in name
            subnames = pick(name, middle if crossing else endpoint, "Edge" if crossing else "Vertex")
            selected = [(obj.Name, sub) for obj, sub in task.refs]
            assert (name, edge_name(name)) in selected, (name, selected, task.status.text())
            assert view.getCameraOrientation().isSame(orientation, 1e-7)
            step("picked-" + name, picked=subnames, source=edge_name(name))
        wait(400)
        assert task.valid and len(task.refs) == len(cases), task.status.text()
        ui.screenshot().scaledToWidth(1300).save(str(output / 'intersection-preview.png'))
        assert not sketch_panels(), sketch_panels()
        ui.click(task.done)
        wait(600)
        assert intersection_task._active is None and gui.getInEdit()
        assert sketch_panels() == initial_panels, sketch_panels()
        assert len(sketch.PlusIntersectionSources) == len(cases)
        ids = linked_points(sketch)
        ui.screenshot().scaledToWidth(1300).save(str(output / 'intersection-points.png'))
        step('verified-linked-points', count=len(ids))
        buttons = next(b for b in ui.main.findChildren(QtWidgets.QDialogButtonBox, "SketchOperationControls")
                       if b.isVisible())
        ui.click(buttons.button(QtWidgets.QDialogButtonBox.Close))
        wait(580)
        assert not gui.getInEdit()
        ui.menu("&File", "Std_Save")
        wait(800)
        step("saved-intersections")
        ui.menu("&File", "Std_CloseAllWindows")
        wait(1000)
        step("closed-fixture")
        assert doc_name not in App.listDocuments(), list(App.listDocuments())
        doc = open_copy(ui, path, step)
        sketch = doc.Section
        assert linked_points(sketch) == ids
        step('reopened-linked-points')
        # Supplemental recompute probes use sketch-local coordinates. Rotate
        # the complete fixture to a section plane away from the origin.
        frame = App.Placement(V(7, 38, 11), App.Rotation(V(1, 0, 0), 90))
        for name, _, _ in cases:
            obj = doc.getObject(name)
            obj.Placement = frame.multiply(obj.Placement)
        sketch.Placement = frame
        doc.recompute()
        assert linked_points(sketch) == ids
        step("verified-offset-vertical-plane", count=len(ids))

        delta = V(1.75, -2.5, 0)
        translation = App.Placement(frame.Rotation.multVec(delta), App.Rotation())
        for name, _, _ in cases:
            obj = doc.getObject(name)
            obj.Placement = translation.multiply(obj.Placement)
        doc.recompute()
        assert linked_points(sketch, delta) == ids
        step('followed-source-motion', count=len(ids))

        # Edit only the terminating end of two earlier sketches. A copied
        # coordinate or a projection of the whole curve cannot satisfy this.
        for name in ('LineSketch', 'ThroughPointsSketch'):
            i = next(i for i, case in enumerate(cases) if case[0] == name)
            source = doc.getObject(name)
            geometry = source.Geometry
            segment = geometry[-1]
            before = segment.StartPoint
            moved = segment.EndPoint + V(3, 0, 0)
            if name == 'LineSketch':
                segment.EndPoint = moved
            else:
                segment.setPole(len(segment.getPoles()), moved)
            source.Geometry = geometry
            doc.recompute()
            assert (source.Geometry[-1].StartPoint - before).Length < 1e-6, name
            name, middle, target = cases[i]
            cases[i] = (name, middle, target + V(3, 0, 0))
            assert linked_points(sketch, delta) == ids
            step('followed-endpoint-edit-' + name)

        # Slide a crossing line along the plane normal: the hit must slide along
        # the edge, which distinguishes a live section from a stored point.
        line = doc.LineCrossing
        placement = line.Placement
        placement.move(frame.Rotation.multVec(V(0, 0, 4)))
        line.Placement = placement
        doc.recompute()
        hit = sketch.ExternalGeo[2].toShape().Point
        assert (hit - (V(-45, -16, 0) + delta)).Length < 1e-6, hit
        assert [tag for _, tag, ref in sketch.externalGeometryInfo()] == ids
        step("recomputed-crossing-along-edge")
    finally:
        if App.ActiveDocument:
            App.closeDocument(App.ActiveDocument.Name)
