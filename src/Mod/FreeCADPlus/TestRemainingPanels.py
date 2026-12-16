# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native integration checks for the final shared task-panel migration batch."""
import os
from pathlib import Path
import unittest
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore, QtTest, QtWidgets
from freecad_plus import document,editing,panel,shell_task,clone_task,operation_task,variable_task
from freecad_plus.task_panel.controls import CompletionButtons,GeometryField,Section


class TestRemainingPanels(unittest.TestCase):
    def setUp(self):
        if 'PLUS_TEST_DIR' not in os.environ:self.skipTest('Requires an isolated GUI profile')
        self.docs=set(App.listDocuments());self.tasks=[]
        self.doc=document.new_document('RemainingPanels');self.owner=document.validate(self.doc).Definitions[0]
        self.occ=document.validate(self.doc).Group[0];editing.edit((self.occ,))
        self.dock=panel.show_panel()
        self.box=self.owner.newObject('Part::Feature','Box');self.box.Shape=Part.makeBox(20,14,10)
        self.other=self.owner.newObject('Part::Feature','Other');self.other.Shape=Part.makeBox(8,6,4,App.Vector(30,0,0))
        self.doc.recompute();Gui.Selection.clearSelection()
    def tearDown(self):
        for task in reversed(self.tasks):
            if not getattr(task,'closed',False):task.reject()
        Gui.Control.closeDialog();Gui.Selection.clearSelection()
        for name in set(App.listDocuments())-self.docs:App.closeDocument(name)
        QtTest.QTest.qWait(80)
    def shared(self,task):
        self.tasks.append(task);ui=task.shared_panel
        self.assertIsInstance(ui.completion,CompletionButtons)
        self.assertTrue(all(isinstance(section,Section) for section in ui.sections.values()))
        self.assertEqual(task.getStandardButtons(),0)
        return ui
    def capture(self,task,name):
        QtTest.QTest.qWait(100);Gui.updateGui()
        task.form.adjustSize();task.form.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/(name+'-panel.png')))
        view=Gui.activeDocument().activeView();view.setAnimationEnabled(False);view.viewAxonometric();view.fitAll()
        QtTest.QTest.qWait(150);view.saveImage(str(Path(os.environ['PLUS_TEST_DIR'])/(name+'-view.png')),1000,850,'White')
    def test_shell_failure_highlights_apply_done_and_native_result(self):
        body=self.owner.newObject('PartDesign::Body','Body');self.box=body.newObject('PartDesign::AdditiveBox','Solid')
        self.box.Length=20;self.box.Width=14;self.box.Height=10;self.doc.recompute()
        Gui.Selection.addSelection(self.box,'Face6');task=shell_task.show();ui=self.shared(task)
        before=(self.box.ViewObject.ShapeColor,self.box.ViewObject.LineColor,self.box.ViewObject.Transparency,self.box.ViewObject.DisplayMode)
        self.assertIsInstance(ui.pickers['faces'],GeometryField)
        task.value=0;task.render();self.assertFalse(task.valid)
        self.assertEqual(task.backend.input_count,1);self.assertTrue(ui.parameters.status.error)
        task.thickness.setValue(1);task.commit_value();self.assertTrue(task.valid)
        expected=task.result_shape.Volume;self.capture(task,'shell')
        self.assertEqual(before,(self.box.ViewObject.ShapeColor,self.box.ViewObject.LineColor,self.box.ViewObject.Transparency,self.box.ViewObject.DisplayMode))
        self.assertTrue(task.apply(),task.status.text());self.assertAlmostEqual(task.result.Shape.Volume,expected)
        self.assertFalse(task.refs);count=len(self.doc.Objects);undo=self.doc.UndoCount
        self.assertTrue(task.accept());self.assertEqual((len(self.doc.Objects),self.doc.UndoCount),(count,undo))
    def test_extract_shared_picker_failure_retention_apply_cancel(self):
        task=clone_task.show(extract=True);task.form.faces.click();ui=self.shared(task);task.pick(self.box,'Face1');task.refresh()
        self.assertEqual(len(ui.pickers['sources'].collector.references),1)
        self.capture(task,'extract');self.assertTrue(task.apply(),task.form.status.text())
        result=task.results[0];identity=result.ID;count=len(self.doc.Objects)
        task.pick(self.box,'Face2');task.reject()
        self.assertEqual(len(self.doc.Objects),count);self.assertEqual(result.ID,identity)
    def test_compound_native_commit_apply_reselect_and_done(self):
        Gui.Selection.addSelection(self.box);Gui.Selection.addSelection(self.other)
        self.assertTrue(operation_task.dispatch('Part_Compound'));task=operation_task._active;self.shared(task)
        task.names.field.setText('Shared compound');self.capture(task,'compound')
        self.assertTrue(task.apply(),task.status.text());result=task.results[0]
        self.assertEqual(result.TypeId,'Part::Compound');self.assertEqual(result.Label,'Shared compound')
        self.assertEqual(result.Links,[self.box,self.other]);self.assertFalse(task.selection)
        task.addSelection(self.doc.Name,self.box.Name,'');self.assertEqual(len(task.selection),1)
        task.clear_inputs();count=len(self.doc.Objects);self.assertTrue(task.accept());self.assertEqual(len(self.doc.Objects),count)
    def test_variables_apply_then_done_does_not_commit_twice(self):
        task=variable_task.show();self.shared(task)
        row=task.draft.add('panel_pitch','12 mm');task.form.grid.fill()
        self.capture(task,'variables');self.assertTrue(task.apply(),task.form.status.text())
        undo=self.doc.UndoCount;self.assertTrue(task.accept());self.assertEqual(self.doc.UndoCount,undo)

    def test_variable_grid_draft_survives_action_checks_and_flushes_on_apply(self):
        task=variable_task.show();ui=self.shared(task)
        task.draft.add('panel_pitch','12 mm');task.form.grid.fill()
        grid=task.form.grid;item=grid.item(0,1);grid.setCurrentItem(item);grid.editItem(item)
        QtTest.QTest.qWait(60)
        editor=grid.findChild(QtWidgets.QLineEdit);self.assertIsNotNone(editor)
        editor.selectAll();QtTest.QTest.keyClicks(editor,'18 mm')
        ui.action_state();self.assertEqual(grid.state(),QtWidgets.QAbstractItemView.EditingState)
        self.assertEqual(editor.text(),'18 mm')
        self.assertTrue(task.apply(),task.form.status.text());self.assertEqual(task.draft.rows[0]['value'],'18 mm')
        undo=self.doc.UndoCount;self.assertTrue(task.accept());self.assertEqual(self.doc.UndoCount,undo)

    def test_keyboard_done_flushes_native_variable_cell(self):
        task=variable_task.show();self.shared(task)
        Gui.getMainWindow().activateWindow();QtWidgets.QApplication.setActiveWindow(Gui.getMainWindow())
        task.draft.add('keyboard_pitch','12 mm');task.form.grid.fill()
        grid=task.form.grid;item=grid.item(0,1);grid.setCurrentItem(item);grid.editItem(item)
        QtTest.QTest.qWait(60)
        editor=grid.findChild(QtWidgets.QLineEdit);editor.setFocus();editor.selectAll()
        QtTest.QTest.keyClicks(editor,'18 mm')
        undo=self.doc.UndoCount
        QtTest.QTest.keyClick(editor,QtCore.Qt.Key_Return);QtTest.QTest.qWait(100)
        self.assertTrue(task.closed);self.assertEqual(task.draft.rows[0]['value'],'18 mm')
        self.assertEqual(self.doc.UndoCount,undo+1)


class TestRemainingJoints(unittest.TestCase):
    def setUp(self):
        from TestAssemblyConstraints import TestAssemblyConstraints
        TestAssemblyConstraints.setUp(self)
    def tearDown(self):
        from TestAssemblyConstraints import TestAssemblyConstraints
        TestAssemblyConstraints.tearDown(self)
    def test_joint_parameter_visibility_follows_native_joint_type(self):
        import JointObject
        from freecad_plus import constraints
        task=constraints.open_task();ui=task.shared_panel
        for kind in ('Fixed','Distance','Angle','Revolute','Gears'):
            task.jForm.jointType.setCurrentIndex(JointObject.JointTypes.index(kind));task.adaptUi()
            self.assertEqual(task.names.field.text(),task.joint.Label)
            for field,allowed in ((task.jForm.angleSpinbox,JointObject.JointUsingAngle),
                                  (task.jForm.distanceSpinbox,JointObject.JointUsingDistance),
                                  (task.jForm.distanceSpinbox2,JointObject.JointUsingDistance2)):
                self.assertEqual(not ui.editors[field].isHidden(),kind in allowed,(kind,field.objectName()))
        task.jForm.jointType.setCurrentIndex(JointObject.JointTypes.index('Revolute'))
        for enabled in (True,False,True):
            task.jForm.limitCheckbox3.setChecked(enabled);task.adaptUi()
            self.assertEqual(ui.editors[task.jForm.limitRotMinSpinbox].isEnabled(),enabled)
        task.names.field.setText('Custom pivot')
        task.jForm.jointType.setCurrentIndex(JointObject.JointTypes.index('Fixed'))
        self.assertEqual(task.names.field.text(),'Custom pivot')
        task.reject()
    def test_joint_shared_apply_new_draft_cancel_keeps_accepted_joint(self):
        import JointObject
        from freecad_plus import constraints
        task=constraints.open_task();self.assertTrue(hasattr(task,'shared_panel'))
        task.refs=[(self.owner.Origin,['','']),(self.link,['',''])];task.updateJoint()
        task.names.field.setText('Frame lock')
        self.assertTrue(task.apply(),task.status.text());joint=constraints.joints(self.owner)[0];identity=joint.ID
        QtTest.QTest.qWait(100)
        next_task=JointObject.activeTask;self.assertIsNotNone(next_task);self.assertIsNot(next_task,task)
        self.assertTrue(next_task.accept())
        self.assertEqual(tuple(constraints.joints(self.owner)),(joint,));self.assertEqual(joint.ID,identity)
        self.assertEqual(joint.Label,'Frame lock');self.assertFalse(App.getActiveTransaction())
