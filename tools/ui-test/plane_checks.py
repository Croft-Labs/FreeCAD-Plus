# SPDX-License-Identifier: LGPL-2.1-or-later
"""Guided plane definitions in a disposable component on the isolated desktop."""
import math

import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore, QtTest, QtWidgets

from freecad_plus import document, plane_task, planes, sketch_task


def check_planes(ui, output, progress):
    check_plane_returns(ui, output, progress)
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

        progress(output, 'step', action='edit-angle-change-method')
        angled = doc.getObject(saved[9])
        original = list(angled.PlaneReferences)
        original_placement = angled.Placement
        task = plane_task.show(angled)
        wait(300)
        task.method_box.setCurrentIndex(task.method_box.findData('ParallelPoint'))
        wait(250)
        assert task.refs == planes.flatten(original)[:1] and task.slots_by_role[1] is None
        assert not task.valid and not task.completion.done.isEnabled(), task.status.text()
        assert task.fields[1].field.isVisible() and not task.fields[1].field.text()
        assert angled.PlaneMethod == 'Angle' and list(angled.PlaneReferences) == original
        pick(point)
        assert task.valid and task.refs[1][0] == point, task.status.text()
        ui.click(task.completion.cancel)
        wait(250)
        assert angled.PlaneMethod == 'Angle' and list(angled.PlaneReferences) == original
        assert angled.Placement.Base.isEqual(original_placement.Base, 1e-6)
        assert angled.Placement.Rotation.isSame(original_placement.Rotation, 1e-6)
    finally:
        if plane_task._active:
            plane_task._active.reject()
        if doc.Name in App.listDocuments():
            App.closeDocument(doc.Name)


def check_plane_returns(ui, output, progress):
    """Exercise the real collectors, parent saves and rollback on synthetic features."""
    from freecad_plus import (modeling, plane_child, panel, extrude_task, extrusion,
                              reference_image_task as image, trim_task, transform_task)
    from PySide6 import QtGui
    from freecad_plus import axis_picker, transforms, revolve_task, revolution
    import Sketcher

    wait = QtTest.QTest.qWait
    trial = document.new_document('PlaneReturn')
    owner = modeling._context(trial)[0]

    def click(button):
        container = button.parentWidget()
        while container:
            if isinstance(container, QtWidgets.QScrollArea):
                container.ensureWidgetVisible(button)
            container = container.parentWidget()
        wait(90)
        assert button.isVisible() and button.isEnabled(), button.text()
        ui.click(button)
        wait(280)

    def act(parent, field, edit=False, share=False, cancel=False, dist=None):
        if not edit and not field.new.isChecked():
            assert field.existing.isChecked()
            click(field.new)
            assert field.feedback.isVisible() and 'No plane' in field.feedback.text()
            assert field.feedback.size().height() >= field.feedback.fontMetrics().height()
        assert field.history_option.isVisible() == (not edit or (
            plane_child.local(field.read()) and field.read() in parent.plane_session.created))
        assert field.action.text().startswith('Edit' if edit else 'Create')
        click(field.action)
        child = parent.plane_session.child
        assert child and not hasattr(child, 'plane_session')
        if not edit or (plane_child.local(child.feature) and child.feature in parent.plane_session.created):
            assert child.task_history.isVisible()
            assert child.task_history.isChecked() == field.history_option.isChecked()
        else:
            assert child.task_history is None
            assert not child.form.findChildren(QtWidgets.QCheckBox, 'AddPlaneToHistory')
            if not plane_child.local(child.feature):
                assert child.names.field.text() == child.feature.Label
        if cancel:
            click(child.completion.cancel)
            assert parent.plane_session.child is None
            return
        if not edit:
            combo = child.method_box
            ui.click(combo)
            wait(200)
            popup = combo.view()
            QtTest.QTest.keyClick(popup, QtCore.Qt.Key_Home)
            for _ in range(combo.findData('Offset')):
                QtTest.QTest.keyClick(popup, QtCore.Qt.Key_Down)
            QtTest.QTest.keyClick(popup, QtCore.Qt.Key_Return)
            wait(200)
            click(next(b for b in child.quick_planes.findChildren(QtWidgets.QToolButton)
                       if b.text() == 'XY'))
        if dist is not None:
            child.offset.setValue(dist)
            wait(290)
        if share and not child.task_history.isChecked():
            click(child.task_history)
        if share:
            assert child.task_history.isChecked()
        assert child.completion.done.isEnabled(), child.status.text()
        click(child.completion.done)
        assert not parent.plane_session.child and trial.HasPendingTransaction
        if field.new.isChecked():
            assert 'Valid plane' in field.feedback.text()
            assert field.feedback.size().height() >= field.feedback.fontMetrics().height()
        return field.read()

    def check_history(obj, present):
        history = panel.projection(trial, owner)[2]
        assert any(row.ref == panel.identity(obj) for row in history) == present

    try:
        wait(300)
        progress(output, 'step', action='plane-child-sketch-cancel-promote-undo')
        task = sketch_task.show()
        wait(300)
        field = task.support_actions
        act(task, field, cancel=True)
        click(field.history_option)
        act(task, field, cancel=True)
        assert field.history_option.isChecked()
        click(field.history_option)
        assert not trial.HasPendingTransaction
        plane = act(task, field, dist=6)
        assert plane_child.local(plane)
        name = plane.Name
        assert plane.Label == 'Private_Plane_01', plane.Label
        from freecad_plus import history_operations
        assert history_operations.feature_name(plane, owner) == 'Private_Plane_01'
        act(task, field, edit=True, cancel=True)
        assert field.read() == plane and abs(plane.Offset.Value - 6) < 1e-6
        click(task.completion.apply)
        sketch = task.result
        assert sketch.PlaneReferences[0][0] == plane and not trial.HasPendingTransaction
        click(task.completion.cancel)
        check_history(plane, False)
        task = sketch_task.show(sketch)
        wait(280)
        act(task, task.support_actions, edit=True, dist=13)
        assert abs(sketch.Placement.Base.z - 13) < 1e-6
        click(task.completion.cancel)
        assert plane_child.local(plane) and abs(sketch.Placement.Base.z - 6) < 1e-6
        assert not App.getActiveTransaction()
        trial.undo()
        trial.recompute()
        assert trial.getObject(name) is None

        task = sketch_task.show()
        wait(280)
        plane = act(task, task.support_actions, dist=6)
        name = plane.Name
        click(task.support_actions.history_option)
        assert not task.support_actions.history_option.isVisible()
        assert task.support_actions.read() == plane
        assert task.support_actions.existing.isChecked()
        assert not plane_child.local(plane) and plane.Label == 'Plane_01', plane.Label
        assert plane.Name == name
        click(task.completion.apply)
        sketch = task.result
        assert sketch.PlaneReferences[0][0] == plane
        click(task.completion.cancel)
        check_history(plane, True)

        progress(output, 'step', action='shared-plane-new-private-support')
        task = sketch_task.show(sketch)
        wait(320)
        field = task.support_actions
        assert field.existing.isChecked() and field.read() == plane
        assert act(task, field, edit=True) == plane
        assert not plane_child.local(plane) and plane.Label == 'Plane_01'
        replacement = act(task, field, dist=9)
        assert replacement != plane and plane_child.local(replacement)
        assert replacement.Label == 'Private_Plane_01', replacement.Label
        assert not plane_child.local(plane) and task.support_actions.read() == replacement
        click(field.action)
        editor = task.plane_session.child
        click(editor.task_history)
        assert editor.names.field.text() == 'Plane_02'
        editor.names.field.setText('Custom support')
        click(editor.task_history)
        assert editor.names.field.text() == 'Private_Plane_01'
        click(editor.task_history)
        assert editor.names.field.text() == 'Custom support'
        click(editor.completion.cancel)
        assert replacement.Label == 'Private_Plane_01'
        replacement_name = replacement.Name
        click(task.completion.cancel)
        assert trial.getObject(replacement_name) is None and trial.getObject(name) == plane
        assert sketch.PlaneReferences[0][0] == plane and plane.Label == 'Plane_01'
        assert not plane_child.local(plane) and not trial.HasPendingTransaction

        progress(output, 'step', action='existing-plane-view-and-history')
        plane.Visibility = True
        view = Gui.activeDocument().activeView()
        view.viewTop()
        view.fitAll()
        wait(380)
        task = image.show()
        wait(270)
        task.shared_panel.sections['Plane / attachment'].header.setChecked(True)
        wait(260)
        field = task.plane_actions
        assert field.existing.isChecked() and not field.field.text() and task.support() is None
        fn = output/'marker.png'
        pic = QtGui.QImage(120, 80, QtGui.QImage.Format_RGB32)
        pic.fill(QtGui.QColor(120, 91, 133))
        assert pic.save(str(fn))

        task.set_file(fn)
        task.form.width.setValue(165)
        task.form.alpha.setValue(42)
        wait(460)
        assert task.form.preview.isChecked() and task.overlay is not None
        click(field.field)
        view.fitAll()
        wait(300)
        viewport = view.graphicsView().viewport()
        x, y = view.getPointOnViewport(plane.Shape.CenterOfMass)
        ratio = viewport.devicePixelRatioF()
        point = QtCore.QPoint(round(x/ratio), round(viewport.height()-(y+1)/ratio))
        assert view.getObjectInfo((x, y))["Object"] == plane.Name
        ui.click(viewport, QtCore.QRect(point, QtCore.QSize(3, 3)))
        wait(340)
        assert field.read() == plane and field.field.text(), task.form.status.text()
        assert task.form.preview.isChecked() and task.overlay is not None
        assert task.form.alpha.value() == 42 and abs(task.form.width.value() - 165) < 1e-6
        field.clear()
        wait(220)
        start = QtCore.QPoint(round(x/ratio), round(viewport.height()-(y+1)/ratio))
        before = tuple(f.value() for f in task.form.positions)
        ui.drag(viewport, start, start + QtCore.QPoint(24, 0))
        wait(300)
        assert task.support() is None and before != tuple(f.value() for f in task.form.positions)
        assert view.getObjectInfo((x, y))["Object"] == plane.Name
        ui.drag(viewport, start, start + QtCore.QPoint(1, 0))
        wait(340)
        assert field.read() == plane, 'A one-pixel click moved the preview instead of selecting the plane'
        click(field.new)
        assert not task.support() and field.feedback.isVisible() and not field.field.isVisible()
        assert not field.action.text().startswith('Edit')
        replacement = act(task, field, dist=9)
        assert task.support() == replacement and 'Valid plane' in field.feedback.text()
        click(field.existing)
        assert task.support() == plane
        click(field.new)
        assert task.support() == replacement and field.action.text().startswith('Edit')
        click(task.shared_panel.completion.cancel)
        assert not trial.HasPendingTransaction
        task = sketch_task.show()
        wait(260)
        field = task.support_actions
        assert field.existing.isChecked() and not field.field.text()
        click(field.field)
        dock = panel._panel
        dock.show()
        dock.raise_()
        dock.tabs.setCurrentIndex(2)
        wait(230)
        tree = dock.trees[2]
        row = next(r for r in panel.projection(trial, owner)[2] if r.ref == panel.identity(plane))
        item = dock._maps[2][row.key]
        tree.scrollToItem(item)
        wait(190)
        ui.click(tree.viewport(), tree.visualItemRect(item).intersected(tree.viewport().rect()))
        wait(330)
        assert field.read() == plane and field.field.text()
        click(task.completion.cancel)
        trial.undo()
        trial.recompute()
        assert trial.getObject(name) is None
        task = sketch_task.show()
        wait(280)
        draft = act(task, task.support_actions)
        draft_name = draft.Name
        click(task.completion.cancel)
        assert trial.getObject(draft_name) is None and not trial.HasPendingTransaction

        progress(output, 'step', action='plane-child-image-keep-calibration')
        def image_task(feature=None):
            task = image.show(feature)
            wait(240)
            task.shared_panel.sections['Plane / attachment'].header.setChecked(True)
            wait(140)
            return task

        task = image_task()
        task.set_file(fn)
        task.form.width.setValue(165)
        task.form.alpha.setValue(42)
        plane = act(task, task.plane_actions)
        assert task.filename == str(fn) and abs(task.form.width.value() - 165) < 1e-6
        assert task.form.alpha.value() == 42 and task.support() == plane
        for button in (task.plane_actions.action, task.plane_actions.new):
            # No horizontal scrolling should be needed to reopen the plane.
            assert ui.main.childAt(button.mapTo(ui.main, button.rect().center())) == button
        click(task.shared_panel.completion.done)
        assert task.closed and not trial.HasPendingTransaction
        ref = task.result
        assert ref.AttachmentSupport[0][0] == plane and plane_child.local(plane)
        task = image_task(ref)
        assert task.support() == plane
        act(task, task.plane_actions, True, cancel=True)
        act(task, task.plane_actions, edit=True, dist=7)
        click(task.shared_panel.completion.done)
        assert task.closed and plane_child.local(plane) and not trial.HasPendingTransaction
        assert ref.AttachmentSupport[0][0] == plane and abs(plane.Offset.Value - 7) < 1e-6

        progress(output, 'step', action='image-native-close')
        task = image_task(ref)
        task.schedule()
        assert task.timer.isActive()
        Gui.Control.closeDialog()
        wait(350)
        assert task.closed and image._active is None and task.overlay is None
        assert ref.AttachmentSupport[0][0] == plane and not trial.HasPendingTransaction

        progress(output, 'step', action='image-native-close-with-plane')
        task = image_task(ref)
        act(task, task.plane_actions, edit=True, dist=11)
        click(task.plane_actions.action)
        child = task.plane_session.child
        assert child and trial.HasPendingTransaction
        Gui.Control.closeDialog()
        wait(350)
        assert child.closed and task.closed and image._active is None
        assert not trial.HasPendingTransaction and abs(plane.Offset.Value - 7) < 1e-6
        assert ref.AttachmentSupport[0][0] == plane
        task = image_task(ref)
        assert task.support() == plane and task.overlay is not None
        click(task.shared_panel.completion.cancel)

        progress(output, 'step', action='plane-child-trim-mirror')
        with document.transaction(trial, 'Disposable box'):
            source = owner.newObject('Part::Feature', 'Block')
            source.Shape = Part.makeBox(10, 10, 10, App.Vector(-5, -5, -5))
        with document.transaction(trial, 'Axis inputs'):
            axis = owner.newObject('Part::Feature', 'AxisLine')
            axis.Shape = Part.makeLine(App.Vector(15,0,0), App.Vector(15,10,0))
            profile = owner.newObject('Sketcher::SketchObject', 'CircleForAxis')
            profile.addGeometry(Part.Circle(App.Vector(), App.Vector(0,0,1), 2))
            trial.recompute()
        a, b = (axis, 'Vertex1'), (axis, 'Vertex2')
        for invalid in (a, (axis, 'Edge1')):
            try:
                axis_picker.through(owner, a, invalid)
            except ValueError:
                pass
            else:
                raise AssertionError('Invalid pair accepted')
        for kind in ('Linear pattern', 'Polar pattern'):
            progress(output, 'step', action='two-point-'+kind)
            task = transform_task.show(kind)
            wait(380)
            task.pickers['sources'].accept_pick((source, ''))
            task.form.merge.setChecked(False)
            step = task.form.steps[0]
            step.reference.setCurrentIndex(3)
            click(task.pickers[step].field)
            task.addSelection(trial.Name, axis.Name, 'Edge1')
            assert step.ref == (axis, 'Edge1'), task.status.text()
            step.reference.setCurrentIndex(4)
            wait(350)
            click(task.pickers[step, 'start_ref'].field)
            view = Gui.activeDocument().activeView()
            for previous in owner.Group:
                if previous not in (axis, source) and getattr(previous, 'Visibility', False):
                    previous.Visibility = False
            axis.Visibility = True
            axis.ViewObject.PointSize = 8
            view.viewTop()
            view.fitAll()
            wait(340)
            viewport = view.graphicsView().viewport()
            ratio = viewport.devicePixelRatioF()
            for vertex in axis.Shape.Vertexes:
                x, y = view.getPointOnViewport(vertex.Point)
                pt = QtCore.QPoint(round(x/ratio), round(viewport.height()-(y+1)/ratio))
                QtTest.QTest.mouseMove(viewport, pt)
                wait(140)
                hit = view.getObjectInfo((x, y))
                assert hit and hit['Object'] == axis.Name, (pt, hit)
                ui.click(viewport, QtCore.QRect(pt, QtCore.QSize(1,1)))
                wait(220)
            wait(440)
            assert (step.start_ref, step.end_ref) == (a,b), (step.start_ref, step.end_ref, task.status.text())
            from freecad_plus import task_selection
            highlights = task_selection.references(task)
            assert a in highlights and b in highlights and (axis, 'Edge1') not in highlights, highlights
            click(task.pickers[step, 'end_ref'].clear_button)
            assert step.end_ref is None and task.accepts_vertices()
            task.addSelection(trial.Name, axis.Name, 'Vertex1')
            assert step.end_ref is None
            task.addSelection(trial.Name, axis.Name, 'Vertex2')
            assert step.end_ref == b and task.refs == [(source, '')]
            assert not task.accepts_vertices()
            for role in ('start_ref', 'end_ref'):
                picker = task.pickers[step, role]
                for control in (picker.field, picker.clear_button):
                    assert control.height() >= control.sizeHint().height(), (kind, role, control.size())
            step.reference.setCurrentIndex(3)
            assert step.ref == (axis, 'Edge1')
            step.reference.setCurrentIndex(4)
            wait(310)
            click(task.completion.done)
            assert task.closed and task.results, task.status.text()
            saved = transforms.settings(task.results[0])[0]
            assert (saved['ref'], saved['end_ref']) == (a,b)
            task.results[0].touch()
            trial.recompute()
            assert task.results[0].Shape.isValid()
            edit = transform_task.show(feature=task.results[0])
            wait(360)
            restored = edit.form.steps[0]
            assert restored.reference.currentText() == axis_picker.TWO_POINTS
            assert (restored.start_ref, restored.end_ref) == (a,b)
            click(edit.completion.cancel)
            trial.undo()
            trial.recompute()
        progress(output, 'step', action='two-point-revolve')
        task = revolve_task.show()
        wait(380)
        task.pickers['profile'].accept_pick((profile,''))
        task.axis.setCurrentText(axis_picker.TWO_POINTS)
        wait(350)
        click(task.pickers['axis_start'].field)
        for sub in ('Vertex1', 'Vertex2'):
            task.addSelection(trial.Name, axis.Name, sub)
        wait(420)
        assert task.links.get('axis_start') == a and task.links.get('axis_end') == b, task.status.text()
        click(task.pickers['axis_start'].clear_button)
        assert task.accepts_vertices() and 'axis_start' not in task.links
        task.addSelection(trial.Name, axis.Name, 'Vertex1')
        assert task.links['axis_start'] == a and task.links['axis_end'] == b
        task.axis.setCurrentIndex(0)
        assert a not in task_selection.references(task) and b not in task_selection.references(task)
        task.axis.setCurrentText(axis_picker.TWO_POINTS)
        wait(340)
        click(task.completion.done)
        assert task.closed, task.status.text()
        assert revolution.references(task.result)['axis_end'] == b
        key = (task.result.Name, axis.Name, source.Name)
        path = output/'AxisReturn.cadprt'
        document.save_document(trial, path)
        App.closeDocument(trial.Name)
        trial = document.open_document(path)
        result, axis, source = [trial.getObject(name) for name in key]
        owner = revolution.owner(result)
        result.touch()
        trial.recompute()
        assert result.Shape.isValid() and result.Shape.Volume > 0
        task = revolve_task.show(result)
        wait(360)
        assert task.axis.currentText() == axis_picker.TWO_POINTS
        assert task.links['axis_start'] == (axis, 'Vertex1') and task.links['axis_end'] == (axis, 'Vertex2')
        click(task.completion.cancel)
        Gui.activeDocument().activeView().fitAll()
        task = trim_task.show()
        wait(280)
        task.pickers['target'].accept_pick((source, ''))
        task.form.mode.setCurrentIndex(1)
        wait(260)
        plane = act(task, task.plane_actions)
        assert task.plane_ref == (plane, '')
        click(task.completion.done)
        assert not trial.HasPendingTransaction and abs(task.result.Shape.Volume - 500) < 1e-5
        trial.undo()
        trial.recompute()
        task = transform_task.show('Mirror')
        wait(260)
        task.pickers['sources'].accept_pick((source, ''))
        step = task.form.steps[0]
        step.offset.setValue(18)
        task.form.merge.setChecked(False)
        wait(260)
        plane = act(task, step.plane_actions)
        assert step.ref == (plane, '') and step.offset.value() == 18
        click(task.completion.done)
        assert not trial.HasPendingTransaction
        assert len(task.results) == 2 and all(result.Shape.isValid() for result in task.results)
        trial.undo()
        trial.recompute()

        progress(output, 'step', action='plane-child-extrude-independent-limits')
        # Use an uncluttered component for real face clicks from both directions.
        App.closeDocument(trial.Name)
        trial = document.new_document('ExtrudeLimits')
        owner = modeling._context(trial)[0]
        with document.transaction(trial, 'Test profile'):
            support = owner.newObject('Part::Feature', 'LimitBlock')
            support.Shape = Part.makeBox(30, 30, 5, App.Vector(-15, -15, 15))
            sketch = owner.newObject('Sketcher::SketchObject', 'Profile')
            sketch.addGeometry(Part.Circle(App.Vector(), App.Vector(0, 0, 1), 5))
            trial.recompute()
        task = extrude_task.show()
        wait(300)
        task.pickers['profile'].accept_pick((sketch, ''))
        task.start.header.setChecked(True)
        task.start_type.setCurrentIndex(2)
        wait(200)
        def pick_face(face, *, shift=False):
            view = Gui.activeDocument().activeView()
            support.Visibility = True
            if face == 'Face5':
                view.viewBottom()
            else:
                view.viewTop()
            view.fitAll()
            wait(380)
            viewport = view.graphicsView().viewport()
            x, y = view.getPointOnViewport(support.Shape.getElement(face).CenterOfMass + App.Vector(10, 9, 0))
            ratio = viewport.devicePixelRatioF()
            point = QtCore.QPoint(round(x/ratio), round(viewport.height()-(y+1)/ratio))
            hit = view.getObjectInfo((x, y))
            assert hit and hit["Object"] == support.Name, (face, (hit or {}).get('Object'))
            QtTest.QTest.mouseMove(viewport, point)
            wait(140)
            if shift:
                # Qt can retain the synthetic modifier after a mouse-only event.
                QtTest.QTest.keyPress(viewport, QtCore.Qt.Key_Shift)
                try:
                    QtTest.QTest.mouseClick(viewport, QtCore.Qt.LeftButton, QtCore.Qt.ShiftModifier, point)
                finally:
                    QtTest.QTest.keyRelease(viewport, QtCore.Qt.Key_Shift)
            else:
                ui.click(viewport, QtCore.QRect(point, QtCore.QSize(3, 3)))

        start_picker = task.pickers['start'].plane_actions
        assert task.pick == 'start' and start_picker.existing.isChecked() and not start_picker.field.text()
        click(start_picker.field)
        pick_face('Face5')
        wait(230)
        assert task.links['start'] == (support, 'Face5') and 'Face5' in start_picker.field.text()
        QtTest.QTest.keyClick(start_picker.field, QtCore.Qt.Key_Delete)
        wait(230)
        assert 'start' not in task.links and not start_picker.field.text() and task.pick == 'start'
        pick_face('Face5')
        wait(280)
        assert task.links['start'] == (support, 'Face5')
        assert task.refs == [(sketch, '')]
        task.addSelection(trial.Name, support.Name, 'Edge1')
        assert task.links['start'] == (support, 'Face5')
        progress(output, 'step', action='extrude-limit-start')
        first = act(task, task.pickers['start'].plane_actions, dist=-5)
        click(start_picker.existing)
        assert task.links['start'] == (support, 'Face5')
        click(start_picker.new)
        assert task.links['start'][0] == first
        task.start_type.setCurrentIndex(0)
        assert 'start' not in task.links
        task.start_type.setCurrentIndex(2)
        assert task.links['start'][0] == first
        task.extent.header.setChecked(True)
        task.end1['kind'].setCurrentIndex(1)
        wait(250)
        def check_end(end, key):
            progress(output, 'step', action='pick-face-and-shape-'+key)
            picker = task.pickers[key]
            field = picker.plane_actions
            assert task.pick == key, task.pick
            click(field.field)
            pick_face('Face6')
            wait(220)
            assert task.links[key] == (support, 'Face6')
            end['kind'].setCurrentIndex(2)
            wait(280)
            assert picker.field.isVisible() and not field.isVisible()
            assert key not in task.links
            click(picker.field)
            pick_face('Face6')
            wait(210)
            assert task.links[key] == (support, '')
            picker.clear()
            assert key not in task.links
            click(picker.field)
            dock = panel._panel
            dock.show()
            dock.raise_()
            dock.tabs.setCurrentIndex(2)
            wait(230)
            tree = dock.trees[2]
            row = next(r for r in panel.projection(trial, owner)[2] if r.ref == panel.identity(support))
            item = dock._maps[2][row.key]
            tree.scrollToItem(item)
            wait(190)
            ui.click(tree.viewport(), tree.visualItemRect(item).intersected(tree.viewport().rect()))
            wait(330)
            wait(230)
            assert task.links[key] == (support, '') and picker.field.text()
            # Exercise the focus chain that used to redirect the next pick
            # to Profile when Clear disabled itself after a History selection.
            QtWidgets.QWidget.setTabOrder(picker.clear_button, task.profiles)
            picker.window().activateWindow()
            QtWidgets.QApplication.setActiveWindow(picker.window())
            picker.clear_button.setFocus()
            wait(100)
            assert picker.clear_button.hasFocus()
            profile = list(task.refs)
            pick_face('Face6', shift=True)
            wait(250)
            assert key not in task.links and task.pick == key, (key, task.pick)
            pick_face('Face6')
            wait(220)
            assert task.links[key] == (support, '') and task.refs == profile

            picker.clear_button.setFocus()
            assert picker.clear_button.hasFocus()
            # Shift removal updates the collector without invoking Clear.
            from freecad_plus.selection_list import pick_intent
            with pick_intent(True):
                task.addSelection(trial.Name, support.Name, 'Face6')
            wait(220)
            assert key not in task.links and task.pick == key, (key, task.pick)
            assert picker.field.hasFocus() and not picker.clear_button.isEnabled()
            pick_face('Face6')
            wait(220)
            assert task.links[key] == (support, '') and task.refs == profile
            picker.clear_button.setFocus()
            assert picker.clear_button.hasFocus()
            click(picker.clear_button)
            assert key not in task.links and task.pick == key, (key, task.pick)
            assert picker.field.hasFocus() and not picker.clear_button.isEnabled()
            pick_face('Face6')
            wait(220)
            assert task.links[key] == (support, '') and task.refs == profile
            end['kind'].setCurrentIndex(1)
            wait(260)
            assert task.links[key] == (support, 'Face6') and 'Face6' in field.field.text()
            assert field.isVisible() and not picker.field.isVisible()
            assert task.links['start'][0] == first and len(task.refs) == 1

        check_end(task.end1, 'limit')
        progress(output, 'step', action='extrude-limit-first-end')
        last = act(task, task.pickers['limit'].plane_actions, share=True, dist=10)
        assert task.links['start'][0] == first and task.links['limit'][0] == last
        click(task.completion.done)
        assert not trial.HasPendingTransaction
        result = task.result
        key = (result.Name, first.Name, last.Name)
        saved = output/'PlaneSupport.cadprt'
        document.save_document(trial, saved)
        App.closeDocument(trial.Name)
        trial = document.open_document(saved)
        result, first, last = [trial.getObject(n) for n in key]
        result.touch()
        trial.recompute()
        assert plane_child.local(first) and not plane_child.local(last)
        assert first.Label.startswith('Private_Plane_') and last.Label.startswith('Plane_')
        assert first.Name != last.Name
        assert extrusion.references(result)['start'][0] == first and extrusion.references(result)['limit'][0] == last
        assert result.Shape.isValid() and abs(result.Shape.Volume - math.pi * 25 * 15) < 0.005
        owner = extrusion.owner(result)
        check_history(first, False)
        check_history(last, True)
        progress(output, 'step', action='extrude-limit-reopen')
        task = extrude_task.show(result)
        wait(320)
        task.extent.header.setChecked(True)
        task.sides.setCurrentIndex(2)
        task.end2['kind'].setCurrentIndex(1)
        wait(230)
        support = trial.getObject('LimitBlock')
        check_end(task.end2, 'secondlimit')
        progress(output, 'step', action='extrude-limit-second-end')
        second = act(task, task.pickers['secondlimit'].plane_actions, dist=-20)
        assert task.links['secondlimit'][0] == second and task.links['limit'][0] == last
        second_field = task.pickers['secondlimit'].plane_actions
        profile, direction = list(task.refs), task.direction.currentText()
        act(task, second_field, edit=True, dist=-22)
        assert task.refs == profile and task.direction.currentText() == direction
        assert task.links['start'][0] == first and task.links['limit'][0] == last
        task.sides.setCurrentIndex(0)
        assert 'secondlimit' not in task.links
        task.sides.setCurrentIndex(2)
        wait(320)
        assert task.links['secondlimit'][0] == second and second_field.new.isChecked()

        second_name = second.Name
        click(task.completion.cancel)
        assert not trial.HasPendingTransaction and trial.getObject(second_name) is None
        assert extrusion.references(result)['limit'][0] == last
        progress(output, 'step', action='save-and-reopen-two-sided-limits')
        task = extrude_task.show(result)
        wait(320)
        task.extent.header.setChecked(True)
        task.sides.setCurrentIndex(2)
        task.end2['kind'].setCurrentIndex(1)
        wait(260)
        back = act(task, task.pickers['secondlimit'].plane_actions, dist=-22)
        names = (result.Name, first.Name, last.Name, back.Name)
        click(task.completion.done)
        assert task.closed and not trial.HasPendingTransaction, task.status.text()
        saved = output/'TwoSidedLimits.cadprt'
        document.save_document(trial, saved)
        App.closeDocument(trial.Name)
        trial = document.open_document(saved)
        result, first, last, back = [trial.getObject(n) for n in names]
        result.touch()
        trial.recompute()
        refs = extrusion.references(result)
        assert [refs[k][0] for k in ('start', 'limit', 'secondlimit')] == [first, last, back]
        assert result.Shape.isValid() and abs(result.Shape.Volume - math.pi * 25 * 32) < .005, result.Shape.Volume
        progress(output, 'step', action='extrude-limit-apply-reset')
        task = extrude_task.show(result)
        wait(360)
        task.extent.header.setChecked(True)
        wait(230)
        task.end1['kind'].setCurrentIndex(2)
        wait(240)
        task.pickers['limit'].accept_pick((trial.getObject('LimitBlock'), ''))
        task.end1['kind'].setCurrentIndex(1)
        wait(360)
        assert task.links['limit'][0] == last
        task.profile.header.setChecked(False)
        wait(220)
        click(task.completion.apply)
        assert not task.closed and not trial.HasPendingTransaction, task.status.text()
        assert not task.refs and not any(k in task.links for k in ('start', 'limit', 'secondlimit'))
        for limit in task.limits.values():
            assert not limit.drafts and not limit.actions.saved and not limit.actions.draft
        assert task.pick == 'profile', task.pick
        assert task.profiles.isVisible()
        center = task.profiles.viewport().mapTo(ui.main, task.profiles.viewport().rect().center())
        assert ui.main.childAt(center) == task.profiles.viewport(), center
        support = trial.getObject('LimitBlock')
        pick_face('Face6')
        wait(360)
        assert task.refs == [(support, 'Face6')] and 'limit' not in task.links, (task.refs, task.pick)
        for end in (task.end1, task.end2):
            end['kind'].setCurrentIndex(2)
            assert end['key'] not in task.links
            end['kind'].setCurrentIndex(1)
            assert end['key'] not in task.links
        assert not any(limit.drafts for limit in task.limits.values()), [list(slot.drafts) for slot in task.limits.values()]
        progress(output, 'step', action='extrude-repeat-apply')
        task.start_type.setCurrentIndex(0)
        task.sides.setCurrentIndex(0)
        task.end1['kind'].setCurrentIndex(0)
        wait(460)
        click(task.completion.apply)
        assert not trial.HasPendingTransaction and task.pick == 'profile' and not task.refs, task.status.text()
        another = task.result
        assert another != result and another.Shape.isValid() and another.Shape.Volume > 0
        assert not any(key in extrusion.references(another) for key in task.limits)
        assert task.profiles.isVisible() and task.pick == 'profile'
        click(task.completion.cancel)
        assert result.Shape.isValid() and extrusion.references(result)['secondlimit'][0] == back
    finally:
        if Gui.Control.activeDialog():
            active = next((mod._active for mod in (sketch_task, image, trim_task, transform_task,
                                                   extrude_task, revolve_task) if mod._active), None)
            if active:
                if getattr(active, 'plane_session', None) and active.plane_session.child:
                    active.plane_session.child.reject()
                active.reject()
        if trial in App.listDocuments().values():
            App.closeDocument(trial.Name)
