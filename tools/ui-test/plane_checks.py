# SPDX-License-Identifier: LGPL-2.1-or-later
"""Guided plane definitions in a disposable component on the isolated desktop."""
import math

import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore, QtTest, QtWidgets

from freecad_plus import document, plane_task, planes, sketch_task


def check_planes(ui, output, progress):
    wait = QtTest.QTest.qWait
    V = App.Vector
    doc = document.new_document('Plane methods')
    try:
        owner, = document.validate(doc).Definitions

        def source(name, shape):
            obj = owner.newObject('Part::Feature', name)
            obj.Shape = shape
            return obj

        side = source('SideSheet', Part.makePlane(20, 20, V(), V(1,0,0)))
        xy = source('BaseSheet', Part.makePlane(20, 20))
        top = source('UpperSheet', Part.makePlane(20, 20, V(0, 0, 10)))
        x = source('XAxisEdge', Part.makeLine(V(), V(10, 0, 0)))
        y = source('YAxisEdge', Part.makeLine(V(), V(0, 10, 0)))
        other = source('ParallelEdge', Part.makeLine(V(0, 5, 0), V(10, 5, 0)))
        skew = source('SkewEdge', Part.makeLine(V(0, 0, 2), V(0, 10, 2)))
        arc = source('CircleEdge', Part.makeCircle(5))
        a, b, c, p, q = [source('PickPoint', Part.Vertex(V(*coords))) for coords in
                         [(0,0,0), (5,0,0), (0,4,0), (2,3,7), (10,0,0)]]
        doc.recompute()
        Gui.activeDocument().activeView().fitAll()
        wait(400)
        cases = [
            ('ParallelPoint', [p, xy], V(0,0,1), V(2,3,7)),
            ('ParallelPoint', [xy, p], V(0,0,1), V(2,3,7)),
            ('Offset', [xy], V(0,0,1), V(0,0,4)),
            ('ThreePoints', [a,b,c], V(0,0,1), V()),
            ('TwoLines', [x,y], V(0,0,1), V()),
            ('TwoLines', [x,other], V(0,0,1), V()),
            ('ThroughLine', [x,c], V(0,0,1), V()),
            ('NormalLine', [p,x], V(1,0,0), V(2,3,7)),
            ('Midplane', [xy,top], V(0,0,1), V(0,0,5)),
            ('Angle', [xy,x], V(0,-0.5,math.sqrt(3)/2), V()),
            ('NormalCurve', [arc,b], V(0,1,0), V(5,0,0)),
        ]

        def verify(placement, direction, through):
            normal = placement.Rotation.multVec(V(0,0,1))
            assert normal.cross(direction).Length < 1e-6, (normal, direction)
            assert abs((placement.Base-through).dot(normal)) < 1e-6, (placement, through)

        def pick(obj):
            sub = {'Face':'Face1', 'Edge':'Edge1', 'Vertex':'Vertex1'}[obj.Shape.ShapeType]
            Gui.Selection.addSelection(doc.Name, obj.Name, sub)
            wait(180)

        def select(task, method):
            combo = task.method_box
            assert combo.isVisible() and combo.count() == 9 and combo.currentIndex() == 0
            if method != 'ParallelPoint':
                ui.click(combo)
                wait(350)
                popup = combo.view()
                QtTest.QTest.keyClick(popup, QtCore.Qt.Key_Home)
                for _ in range(combo.findData(method)):
                    QtTest.QTest.keyClick(popup, QtCore.Qt.Key_Down)
                QtTest.QTest.keyClick(popup, QtCore.Qt.Key_Return)
                wait(180)
            assert combo.currentData() == method, combo.currentText()
            assert task.distance_box.isVisible() == (method == 'Offset')
            assert task.angle_box.isVisible() == (method == 'Angle')

        saved = []
        for index, (method, picks, normal, through) in enumerate(cases):
            progress(output, 'step', action='plane-' + method + '-' + str(index))
            Gui.Selection.clearSelection()
            Gui.runCommand('PartDesign_Plane')
            wait(380)
            task = plane_task._active
            assert task and task.form.isVisible()
            select(task, method)
            for obj in picks:
                pick(obj)
                if method == 'ParallelPoint' and len(task.refs) == 1:
                    assert bool(task.fields[0].field.text()) == (obj == xy)
                    assert bool(task.fields[1].field.text()) == (obj == p)
                    assert not task.completion.done.isEnabled()
            if method in ('Offset','Angle'):
                field = task.offset if method == 'Offset' else task.angle
                from p51_sections import reveal
                field = task.shared.editors[field].formula
                reveal(field)
                QtWidgets.QApplication.setActiveWindow(ui.main)
                ui.click(field)
                QtTest.QTest.keyClick(field, QtCore.Qt.Key_A, QtCore.Qt.ControlModifier)
                QtTest.QTest.keyClicks(field, '4' if method == 'Offset' else '30')
                task.method_box.setFocus(QtCore.Qt.TabFocusReason)
                wait(500)
                assert task.revisions >= 2, (task.status.text(), method, field.hasFocus(), ui.main.isActiveWindow())
            wait(400)
            if index == 0:
                ui.screenshot().save(str(output / 'panel.png'))
            assert task.valid and task.completion.done.isEnabled(), (task.status.text(), task.refs)
            verify(task.preview_placement, normal, through)
            ui.click(task.completion.done)
            wait(260)
            assert not plane_task._active, task.status.text()
            obj = task.result
            assert obj.PlaneMethod == method and not obj.PlaneError
            verify(obj.Placement, normal, through)
            saved.append(obj.Name)

        invalid = [
            ('ParallelPoint', [xy], 'point'),
            ('Offset', [p], 'plane'),
            ('ThreePoints', [a,b,q], 'collinear'),
            ('TwoLines', [x,skew], 'skew'),
            ('ThroughLine', [x,b], 'line'),
            ('NormalLine', [x,y], 'point'),
            ('Midplane', [xy,side], 'parallel'),
            ('Angle', [xy,skew], 'axis'),
            ('NormalCurve', [arc,p], 'curve'),
        ]
        for method, picks, message in invalid:
            progress(output, 'step', action='reject-' + method)
            Gui.Selection.clearSelection()
            Gui.runCommand('PartDesign_Plane')
            wait(240)
            task = plane_task._active
            select(task, method)
            for obj in picks:
                pick(obj)
            wait(200)
            assert not task.completion.done.isEnabled(), method
            assert not task.valid, method
            hint = task.plane.status.text() or task.status.text()
            assert message in hint.lower(), (method, hint)
            ui.click(task.completion.cancel)
            wait(220)
            assert not plane_task._active

        progress(output, 'step', action='origin-plane-shortcuts')
        Gui.Selection.clearSelection()
        Gui.runCommand('PartDesign_Plane')
        wait(300)
        task = plane_task._active
        pick(p)
        for text in ('XY', 'XZ', 'YZ'):
            button = next(btn for btn in task.quick_planes.findChildren(QtWidgets.QToolButton)
                          if btn.text() == text)
            ui.click(button)
            wait(160)
            assert task.valid and task.slots_by_role[1] == (p, 'Vertex1'), task.status.text()
            assert task.slots_by_role[0][0].Role == text + '_Plane'
        ui.click(task.fields[1].clear_button)
        wait(180)
        assert not task.valid and len(task.refs) == 1
        pick(p)
        assert task.valid
        ui.click(task.completion.cancel)
        wait(220)

        progress(output, 'step', action='preselection-and-method-change')
        Gui.Selection.clearSelection()
        pick(p)
        pick(xy)
        Gui.runCommand('PartDesign_Plane')
        wait(410)
        task = plane_task._active
        assert task.method == 'ParallelPoint' and task.valid, task.status.text()
        verify(task.preview_placement, V(0,0,1), V(2,3,7))
        select(task, 'Offset')
        assert task.refs == [(xy, 'Face1')], task.refs
        assert task.valid
        ui.click(task.completion.cancel)
        wait(250)
        progress(output, 'step', action='sketch-plane-smoke')
        sketch = sketch_task.show()
        wait(280)
        assert not sketch.form.findChild(QtWidgets.QComboBox, 'PlaneMethod')
        sketch.choose('XY Plane')
        wait(260)
        assert sketch.valid, sketch.status.text()
        from p51_sections import zoom_out
        def guide_scale():
            return sketch.guide_scale.scaleFactor.getValue()[0]
        # Std_ViewZoomOut routes to the focused view. The plane picker
        # can still own focus after choosing the sketch support.
        graphics = sketch.view.graphicsView()
        QtWidgets.QApplication.setActiveWindow(ui.main)
        graphics.setFocus(QtCore.Qt.TabFocusReason)
        wait(100)
        focus = QtWidgets.QApplication.focusWidget()
        assert focus and (focus == graphics or graphics.isAncestorOf(focus)), str(focus)
        initial = guide_scale()
        zoom_out(ui)
        wait(450)
        assert guide_scale() > initial * 1.01
        viewport = sketch.view.graphicsView().viewport()
        camera = sketch.view.getCameraNode()
        span = camera.height.getValue() if hasattr(camera, "height") else (
            2 * abs((sketch.guide_origin - V(*camera.position.getValue().getValue())).dot(
                sketch.view.getCameraOrientation().multVec(V(0, 0, -1))))
            * math.tan(camera.heightAngle.getValue()/2))
        assert abs(guide_scale() * min(viewport.width(), viewport.height()) / span - 1) < .001
        ui.click(sketch.completion.cancel)
        wait(260)

        progress(output, 'step', action='plane-save-reopen')
        path = output / 'PlaneMethods.cadprt'
        document.save_document(doc, path)
        App.closeDocument(doc.Name)
        doc = document.open_document(path)
        wait(1100)  # Allow the standard camera animation to finish.
        eye = Gui.activeDocument().activeView().getCameraOrientation().multVec(V(0, 0, 1))
        assert (eye - V(1, -1, 1) / math.sqrt(3)).Length < 1e-5, eye
        doc.recompute()
        for name, (method, picks, normal, through) in zip(saved, cases):
            obj = doc.getObject(name)
            obj.touch()
            doc.recompute()
            assert obj.PlaneMethod == method and not obj.PlaneError, obj.PlaneError
            verify(obj.Placement, normal, through)
            progress(output, 'step', action='edit-' + method)
            plane_task.show(obj)
            wait(300)
            task = plane_task._active
            assert task.method == method and task.valid, (task.method,task.status.text())
            verify(task.preview_placement, normal, through)
            ui.click(task.completion.done)
            wait(200)
            assert not plane_task._active
            verify(obj.Placement, normal, through)
        progress(output, 'step', action='legacy-line-and-point')
        for i in (6, 7):
            old = doc.getObject(saved[i])
            original = old.Placement
            old.removeProperty('PlaneMethod')
            old.removeProperty('PlaneAngle')
            if i == 6:
                old.removeProperty('NormalToLine')
            old.touch()
            doc.recompute()
            assert old.Placement.Base.isEqual(original.Base, 1e-6) and old.Placement.Rotation.isSame(original.Rotation, 1e-6)
            plane_task.show(old)
            wait(240)
            task = plane_task._active
            assert task.method == cases[i][0], task.method
            verify(task.preview_placement, cases[i][2], cases[i][3])
            ui.click(task.completion.cancel)
            wait(250)
            assert 'PlaneMethod' not in old.PropertiesList
        point = doc.getObject(saved[0]).PlaneReferences[-1][0]
        point.Placement = App.Placement(V(0,0,3), App.Rotation())
        doc.recompute()
        for name in saved[:2]:
            verify(doc.getObject(name).Placement, V(0,0,1), V(2,3,10))
        progress(output, 'step', action='drive-saved-plane-dimensions')
        offset = doc.getObject(saved[2])
        # Inline dimensions are native expressions. Change the driving formula
        # rather than assigning a transient value over an existing expression.
        offset.setExpression('Offset', '-6 mm')
        angled = doc.getObject(saved[9])
        angled.setExpression('PlaneAngle', '90 deg')
        doc.recompute()
        verify(offset.Placement, V(0,0,1), V(0,0,-6))
        verify(angled.Placement, V(0,-1,0), V())
        progress(output, 'step', action='switch-offset-to-parallel')
        task = plane_task.show(offset)
        wait(320)
        ui.click(task.method_box)
        wait(350)
        QtTest.QTest.keyClick(task.method_box.view(), QtCore.Qt.Key_Home)
        QtTest.QTest.keyClick(task.method_box.view(), QtCore.Qt.Key_Return)
        wait(240)
        assert task.method == 'ParallelPoint' and not task.distance_box.isVisible()
        pick(point)
        assert task.valid, task.status.text()
        verify(task.preview_placement, V(0,0,1), V(2,3,10))
        ui.click(task.completion.done)
        wait(300)
        assert not plane_task._active, task.status.text()
        assert not offset.Offset.Value and not offset.PlaneError, offset.PlaneError
        verify(offset.Placement, V(0,0,1), V(2,3,10))
    finally:
        if plane_task._active:
            plane_task._active.reject()
        if doc.Name in App.listDocuments():
            App.closeDocument(doc.Name)
