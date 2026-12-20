# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native handler/header acceptance in disposable GUI documents and profiles."""
import os
import unittest
from pathlib import Path
import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore, QtWidgets, QtTest
from TestConstructionPanels import TestConstructionPanels
from freecad_plus import intersection_task, projection_task


class TestSketchOperationHeader(unittest.TestCase):
    def setUp(self):
        self.fixture=TestConstructionPanels()
        self.fixture.setUp();self.fixture.enter()
        self.win=Gui.getMainWindow()
        self.box=self.win.findChild(QtWidgets.QDialogButtonBox,'SketchOperationControls')
        self.assertIsNotNone(self.box)
        self.done=self.box.findChild(QtWidgets.QPushButton,'SketchCancelAction')
        self.title=self.box.findChild(QtWidgets.QLabel,'SketchActiveOperationTitle')
        self.exit=self.box.button(QtWidgets.QDialogButtonBox.Close)
        self.before=self.geometry()

    def tearDown(self):self.fixture.tearDown()
    def settle(self):self.fixture.settle()
    def geometry(self):return (self.fixture.sketch.GeometryCount,self.fixture.sketch.ConstraintCount)
    def state(self,active=False,full=False):
        self.settle()
        self.assertEqual(self.exit.isVisible(),not active)
        self.assertEqual(self.done.isVisible(),active and not full)
        self.assertEqual(self.title.isVisible(),active and not full)
        if active and not full:
            self.assertEqual(self.done.text(),'Done')
            self.assertTrue(self.title.text().strip())
            self.assertGreaterEqual(self.box.layout().indexOf(self.title),0)
        self.assertIsNotNone(Gui.activeDocument().getInEdit())
    def capture(self,name):
        dock=self.win.findChild(QtWidgets.QDockWidget,'Tasks')
        dock.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/(name+'.png')))

    def test_simple_geometry_and_constraint_handlers(self):
        self.state();self.capture('idle')
        commands=('Sketcher_CreateRectangle','Sketcher_CreatePoint','Sketcher_CreateLine',
                  'Sketcher_CreatePolyline','Sketcher_CreateCircle','Sketcher_CreateArc',
                  'Sketcher_CreateEllipseByCenter','Sketcher_CreateSlot','Sketcher_CreateArcOfEllipse',
                  'Sketcher_CreateArcOfHyperbola','Sketcher_CreateArcOfParabola',
                  'Sketcher_CarbonCopy',
                  'Sketcher_Trimming','Sketcher_Extend','Sketcher_Split',
                  'Sketcher_ConstrainHorizontal','Sketcher_ConstrainVertical',
                  'Sketcher_ConstrainCoincident','Sketcher_ConstrainParallel',
                  'Sketcher_ConstrainPerpendicular','Sketcher_ConstrainEqual',
                  'Sketcher_ConstrainTangent','Sketcher_ConstrainDistance')
        for command in commands:
            with self.subTest(command=command):
                Gui.Selection.clearSelection();Gui.runCommand(command);self.state(True)
                if command=='Sketcher_CreateRectangle':self.capture('rectangle')
                if command=='Sketcher_ConstrainHorizontal':
                    self.assertIn('orizontal',self.title.text());self.capture('constraint')
                QtTest.QTest.mouseClick(self.done,QtCore.Qt.LeftButton);self.settle()
                self.assertEqual(self.geometry(),self.before)
                Gui.runCommand('Sketcher_StopOperation');self.state()

    def test_bspline_creation_in_both_modes(self):
        from PySide6 import QtGui
        sketch = self.fixture.sketch
        sketch.Document.UndoMode = 1
        view = Gui.activeDocument().activeView()
        view.setAnimationEnabled(False)
        view.viewTop()
        view.fitAll()
        sketch.ViewObject.Autoconstraints = False
        widget = view.graphicsView().viewport()
        dock = self.win.findChild(QtWidgets.QDockWidget, 'Tasks')
        left = QtCore.Qt.MouseButton.LeftButton
        no_modifier = QtCore.Qt.KeyboardModifier.NoModifier

        def point(x, y):
            return QtCore.QPoint(round(widget.width() * x), round(widget.height() * y))

        def click(x, y):
            pos = point(x, y)
            self.win.activateWindow()
            widget.setFocus()
            QtGui.QCursor.setPos(widget.mapToGlobal(pos))
            self.settle()
            QtTest.QTest.mouseClick(widget, left, no_modifier, pos)
            self.settle()

        for command in ('Sketcher_CreateBSpline', 'Sketcher_CreateBSplineByInterpolation'):
            with self.subTest(command=command):
                Gui.runCommand(command)
                self.state(True, True)
                points = dock.findChild(QtWidgets.QListWidget, 'BSplineCreationPoints')
                delete = dock.findChild(QtWidgets.QPushButton, 'BSplineDeletePoint')
                done = dock.findChild(QtWidgets.QPushButton, 'BSplineFinish')
                self.assertTrue(points.isVisible())
                self.assertFalse(done.isEnabled())
                for x in (.21, .35, .49, .63, .77):
                    click(x, .57)
                self.assertEqual(points.count(), 5)
                self.assertEqual(self.geometry(), self.before)
                modes = {button.text(): button for button in dock.findChildren(QtWidgets.QPushButton)
                         if button.text() in ('Control poles', 'Through points')}
                expected_mode = 'Through points' if command.endswith('Interpolation') else 'Control poles'
                other_mode = 'Control poles' if expected_mode == 'Through points' else 'Through points'
                self.assertTrue(modes[expected_mode].isChecked())
                QtTest.QTest.mouseClick(modes[other_mode], left)
                self.assertTrue(modes[other_mode].isChecked())
                QtTest.QTest.mouseClick(modes[expected_mode], left)
                self.assertTrue(modes[expected_mode].isChecked())
                points.setCurrentRow(0)
                points.setFocus()
                QtTest.QTest.keyClick(points, QtCore.Qt.Key.Key_Delete)
                self.assertEqual(points.count(), 5)
                self.assertFalse(delete.isEnabled())

                click(.42, .57)
                self.assertEqual(points.count(), 6)
                self.assertEqual(points.currentRow(), 2)
                start, stop = point(.42, .57), point(.55, .57)
                self.assertTrue(widget.rect().contains(start))
                self.assertTrue(widget.rect().contains(stop))
                QtGui.QCursor.setPos(widget.mapToGlobal(start))
                self.settle()
                QtTest.QTest.mousePress(widget, left, no_modifier, start)
                for step in range(1, 6):
                    pos = start + (stop - start) * (step / 5)
                    move = QtGui.QMouseEvent(
                        QtCore.QEvent.Type.MouseMove, QtCore.QPointF(pos),
                        QtCore.QPointF(widget.mapToGlobal(pos)),
                        QtCore.Qt.MouseButton.NoButton, left, no_modifier)
                    QtWidgets.QApplication.sendEvent(widget, move)
                    QtTest.QTest.qWait(20)
                QtTest.QTest.mouseRelease(widget, left, no_modifier, stop)
                self.settle()
                self.assertEqual(points.currentRow(), 3)
                QtTest.QTest.mouseClick(delete, left)
                self.assertEqual(points.count(), 5)
                points.setCurrentRow(1)
                points.setFocus()
                QtTest.QTest.keyClick(points, QtCore.Qt.Key.Key_Delete)
                self.assertEqual(points.count(), 4)
                self.capture(command)
                QtTest.QTest.mouseClick(done, left)
                self.state()
                self.assertEqual(sum(g.TypeId == 'Part::GeomBSplineCurve' for g in sketch.Geometry), 1)
                self.assertEqual(sketch.solve(), 0)
                sketch.Document.undo()
                self.settle()
                self.assertEqual(self.geometry(), self.before)

        Gui.runCommand('Sketcher_CreateBSpline')
        self.state(True, True)
        click(.21, .57)
        click(.77, .57)
        widget.setFocus()
        QtTest.QTest.keyClick(widget, QtCore.Qt.Key.Key_Escape)
        self.state()
        self.assertEqual(self.geometry(), self.before)

    def test_full_native_and_embedded_workflows(self):
        for command,module in (('Sketcher_Projection',projection_task),('Sketcher_Intersection',intersection_task)):
            Gui.runCommand(command);self.state(True,True)
            task=module._active;self.assertIsNotNone(task)
            self.assertTrue(task.shared.completion.cancel.isVisible())
            self.capture(command);task.reject();self.state()
            self.assertEqual(self.geometry(),self.before)
        Gui.runCommand('Sketcher_Translate');self.state(True,True)
        task=self.win.findChild(QtWidgets.QWidget,'SketchPatternPanel')
        self.assertIsNotNone(task);self.capture('pattern')
        task.notify('finish');self.state()
        self.assertEqual(self.geometry(),self.before)
        Gui.runCommand('Sketcher_Symmetry');self.state(True,True)
        Gui.runCommand('Sketcher_StopOperation');self.state()
        self.assertEqual(self.geometry(),self.before)

    def test_embedded_lifetime_tokens_and_rapid_switch(self):
        from freecad_plus.task_panel.session import register_sketch_workflow
        first=QtWidgets.QWidget();second=QtWidgets.QWidget()
        close_first=register_sketch_workflow(first);close_second=register_sketch_workflow(second)
        self.state(True,True);close_first();close_first();self.state(True,True)
        close_second();self.state();first.deleteLater();second.deleteLater();self.settle()
        for command in ('Sketcher_CreateRectangle','Sketcher_ConstrainHorizontal','Sketcher_CreatePoint'):
            Gui.runCommand(command);Gui.runCommand('Sketcher_StopOperation')
        self.state();self.assertEqual(self.geometry(),self.before)

    def test_idle_exit_and_document_close(self):
        self.state();QtTest.QTest.mouseClick(self.exit,QtCore.Qt.LeftButton);self.settle()
        self.assertIsNone(Gui.activeDocument().getInEdit())
        self.assertEqual(self.geometry(),self.before)
        self.fixture.enter();Gui.runCommand('Sketcher_CreateRectangle');self.settle()
        # Closing edit while a deferred header update is pending must not touch deleted widgets.
        Gui.runCommand('Sketcher_StopOperation');Gui.activeDocument().resetEdit();self.settle()
        App.closeDocument(self.fixture.doc.Name);self.settle()

    def test_unfinished_rectangle_done_matches_escape(self):
        from PySide6 import QtGui
        from TestOperationHandles import viewport_point
        view=Gui.activeDocument().activeView();view.setAnimationEnabled(False);view.viewTop();view.fitAll()
        widget=view.graphicsView().viewport();results=[]
        for use_done in (False,True):
            Gui.runCommand('Sketcher_CreateRectangle');self.state(True)
            point=viewport_point(view,App.Vector(6,2,0))
            self.win.raise_();self.win.activateWindow();widget.setFocus()
            QtGui.QCursor.setPos(widget.mapToGlobal(point));self.settle()
            QtTest.QTest.mouseClick(widget,QtCore.Qt.LeftButton,QtCore.Qt.NoModifier,point);self.settle()
            self.assertEqual(self.geometry(),self.before)
            if use_done:QtTest.QTest.mouseClick(self.done,QtCore.Qt.LeftButton)
            else:QtTest.QTest.keyClick(widget,QtCore.Qt.Key_Escape)
            self.settle()
            results.append((self.done.isVisible(),self.exit.isVisible(),self.geometry()))
            self.assertIsNotNone(Gui.activeDocument().getInEdit())
            Gui.runCommand('Sketcher_StopOperation');self.state()
        self.assertEqual(results[0],results[1])
