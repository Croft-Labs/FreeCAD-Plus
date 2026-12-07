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
                  'Sketcher_CreateBSpline','Sketcher_CreatePeriodicBSpline','Sketcher_CarbonCopy',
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
