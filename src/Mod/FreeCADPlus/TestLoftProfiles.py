# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native GUI coverage for grouped Loft inputs and unchanged kernel behavior."""
import json
import os
import unittest
from pathlib import Path
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore, QtTest, QtWidgets
import TestModelingPanels as panel_tests
from freecad_plus import loft, loft_profiles, loft_task, planes
from freecad_plus.selection_list import pick_intent


@unittest.skipUnless(os.environ.get('FREECADPLUS_TASK_PANEL_GUI_TESTS')=='1','Requires isolated native GUI')
class LoftProfileTests(unittest.TestCase):
    setUp=panel_tests.ModelingPanelTests.setUp
    tearDown=panel_tests.ModelingPanelTests.tearDown
    fixture=panel_tests.ModelingPanelTests.fixture
    open=panel_tests.ModelingPanelTests.open
    settle=panel_tests.ModelingPanelTests.settle

    def rectangles(self,extra=False):
        self.fixture('Loft')
        for index,(sketch,_) in enumerate(self.refs):
            sketch.delGeometry(0)
            w,h=((30,22),(18,14),(26,18))[index]
            points=[App.Vector(-w/2,-h/2),App.Vector(w/2,-h/2),App.Vector(w/2,h/2),App.Vector(-w/2,h/2)]
            for j in range(4):sketch.addGeometry(Part.LineSegment(points[j],points[(j+1)%4]),False)
            if extra:sketch.addGeometry(Part.LineSegment(App.Vector(30,0),App.Vector(35,0)),False)
        self.doc.recompute();self.task=loft_task.show()
        self.task.refs=list(self.refs);self.task.refresh_fields();self.task.changed();self.task.render()
        return self.task

    def test_whole_contour_parity_and_grouped_persistence(self):
        task=self.rectangles();self.assertTrue(task.valid,task.status.text())
        expected,_,_=loft.evaluate(self.owner,self.refs,{},loft.DEFAULTS)
        self.assertAlmostEqual(expected.Volume,task.result_shape.Volume,places=7)
        self.assertAlmostEqual(expected.Area,task.result_shape.Area,places=7)
        self.assertEqual(len(expected.Faces),len(task.result_shape.Faces))
        self.assertTrue(task.controller.apply(),str(task.controller.issues));feature=task.result
        self.assertEqual(json.loads(feature.Loft_profile_sizes),[4,4,4])
        self.assertEqual(len(planes.flatten(feature.LoftCurveReferences)),12)
        self.assertEqual(task.profiles.count(),2);self.assertFalse(task.profile_buttons['Remove'].isEnabled())
        self.assertEqual(task.refs,[]);self.assertTrue(task.controller.done())
        name=feature.Name;filename=Path(os.environ['PLUS_TEST_DIR'])/'grouped-loft.cadprt'
        self.doc.saveAs(str(filename));App.closeDocument(self.doc.Name)
        self.doc=App.openDocument(str(filename));self.docs.append(self.doc.Name)
        feature=self.doc.getObject(name);self.doc.recompute()
        self.assertTrue(feature.Shape.isValid());self.assertFalse(getattr(feature,loft.ERROR))
        self.assertAlmostEqual(feature.Shape.Volume,expected.Volume,places=7)

    def test_subsets_closure_connectivity_and_failure_highlight(self):
        task=self.rectangles(extra=True);self.assertFalse(task.valid)
        for i in range(3):
            task.profiles.setCurrentRow(i);task.curves.item(4).setCheckState(QtCore.Qt.Unchecked)
        task.render();self.assertTrue(task.valid,task.status.text());self.assertEqual(task.backend.input_count,12)
        task.profiles.setCurrentRow(1);task.curves.item(3).setCheckState(QtCore.Qt.Unchecked)
        task.render();self.assertFalse(task.valid);self.assertIn('closed',str(task.preview_controller.error))
        self.assertEqual(task.backend.input_count,11);self.assertFalse(task.completion.apply.isEnabled())
        task.outputs['Sheet'].setChecked(True)
        for i in (0,2):task.profiles.setCurrentRow(i);task.curves.item(3).setCheckState(QtCore.Qt.Unchecked)
        task.render();self.assertTrue(task.valid,task.status.text());self.assertFalse(task.result_shape.Solids)
        task.curves.item(1).setCheckState(QtCore.Qt.Unchecked);task.render()
        self.assertFalse(task.valid);self.assertIn('disconnected',str(task.preview_controller.error))
        self.assertEqual(task.backend.input_count,8)
        task.visible.setChecked(False);task.names.field.setFocus();self.settle();self.assertEqual(task.backend.input_count,8)
        task.visible.setChecked(True);task.display.setCurrentIndex(1);task.render();self.assertIsNone(task.result_shape)
        task.select_curves(False);task.render();self.assertFalse(task.valid);self.assertFalse(task.controller.apply())

    def test_reorder_minimum_and_viewport_selection(self):
        task=self.rectangles();task.profiles.setCurrentRow(0)
        task.curves.item(3).setCheckState(QtCore.Qt.Unchecked);first=task.profile_rows[0]
        task.move_section(1);self.assertIs(task.profile_rows[1],first);self.assertEqual(len(first['curves']),3)
        task.profiles.model().moveRows(QtCore.QModelIndex(),1,1,QtCore.QModelIndex(),0);self.settle()
        self.assertIs(task.profile_rows[0],first)
        task.profiles.setCurrentRow(0);task.pick='curves'
        with pick_intent(False):task.addSelection(self.doc.Name,first['source'][0].Name,'Edge4')
        self.assertEqual(len(first['curves']),4)
        with pick_intent(True):task.addSelection(self.doc.Name,first['source'][0].Name,'Edge2')
        self.assertEqual(len(first['curves']),3)
        task.profiles.setCurrentRow(1);task.profiles.setCurrentRow(0);self.assertEqual(task.curves.item(1).checkState(),QtCore.Qt.Unchecked)
        task.select_curves(True);task.remove_profile();self.assertEqual(task.profiles.count(),2)
        task.remove_profile();self.assertEqual(task.profiles.count(),2);self.assertFalse(task.profile_buttons['Remove'].isEnabled())
        task.append_profile(first['source']);self.assertEqual(task.profiles.count(),3)

    def test_legacy_holes_not_reinterpreted_on_edit(self):
        self.fixture('Loft')
        for sketch,_ in self.refs:sketch.addGeometry(Part.Circle(App.Vector(),App.Vector(0,0,1),2),False)
        self.doc.recompute();feature=loft.save(self.doc,self.refs,{},loft.DEFAULTS);volume=feature.Shape.Volume
        feature.removeProperty('LoftCurveReferences');feature.removeProperty('Loft_profile_sizes')
        self.task=loft_task.show(feature);self.task.render();self.assertTrue(self.task.valid,self.task.status.text())
        self.assertTrue(self.task._legacy_profiles);self.assertEqual(self.task.curves.count(),2)
        self.task.reject();self.assertNotIn('LoftCurveReferences',feature.PropertiesList)
        self.task=loft_task.show(feature);self.task.render();self.assertTrue(self.task.controller.done())
        self.assertEqual(feature.Loft_profile_sizes,'');self.assertAlmostEqual(feature.Shape.Volume,volume,places=6)

    def test_branching_and_source_membership(self):
        self.rectangles();source=self.refs[0];sketch=source[0]
        sketch.addGeometry(Part.LineSegment(App.Vector(-15,-11),App.Vector(-20,-15)),False);self.doc.recompute()
        refs=loft_profiles.available(self.owner,source)
        with self.assertRaisesRegex(ValueError,'branch'):loft_profiles.contour(self.owner,source,refs)
        with self.assertRaisesRegex(ValueError,'this profile'):loft_profiles.contour(self.owner,source,[(self.refs[1][0],'Edge1')])
        face=self.owner.newObject('Part::Feature','FaceSource');face.Shape=Part.makeBox(4,4,4);self.doc.recompute()
        edges=loft_profiles.available(self.owner,(face,'Face1'));self.assertEqual(len(edges),4)
        self.assertTrue(loft_profiles.contour(self.owner,(face,'Face1'),edges).isClosed())

    def test_actual_list_clicks_add_dialog_and_pending_rows(self):
        task=self.rectangles();task.profiles.setCurrentRow(0)
        first=task.curves.item(0);rect=task.curves.visualItemRect(first)
        QtTest.QTest.mouseClick(task.curves.viewport(),QtCore.Qt.LeftButton,QtCore.Qt.ShiftModifier,rect.center())
        self.assertEqual(first.checkState(),QtCore.Qt.Unchecked)
        # QTest's synthetic modifier needs its matching release before later picks.
        QtTest.QTest.keyRelease(task.curves.viewport(),QtCore.Qt.Key_Shift,QtCore.Qt.NoModifier)
        self.assertFalse(QtWidgets.QApplication.keyboardModifiers() & QtCore.Qt.ShiftModifier)
        task.profiles.setCurrentRow(1);self.assertEqual(task.curves.item(0).checkState(),QtCore.Qt.Checked)
        task.profiles.setCurrentRow(0);self.assertEqual(task.curves.item(0).checkState(),QtCore.Qt.Unchecked)
        task.select_curves(True)
        def choose():
            dialog=QtWidgets.QApplication.activeModalWidget()
            self.assertIsInstance(dialog,QtWidgets.QInputDialog);dialog.accept()
        QtCore.QTimer.singleShot(150,choose);task.profile_buttons['Add profile'].click()
        self.assertEqual(task.profiles.count(),4);task.remove_profile();self.assertEqual(task.profiles.count(),3)
        task.render();self.assertTrue(task.valid);task.controller.apply()
        self.assertEqual(task.profiles.count(),2);self.assertFalse(task.completion.apply.isEnabled())
        self.assertTrue(task.completion.done.isEnabled())
        task.append_profile(self.refs[0]);task.render();self.assertFalse(task.completion.done.isEnabled())
        self.assertEqual(task.profiles.count(),2);self.assertEqual(len(task.refs),1)

    def test_grouped_edit_undo_source_recompute_and_cancel(self):
        task=self.rectangles(extra=True)
        for i in range(3):task.profiles.setCurrentRow(i);task.curves.item(4).setCheckState(QtCore.Qt.Unchecked)
        task.render();self.assertTrue(task.controller.done());feature=task.result;identity=feature.ID;volume=feature.Shape.Volume
        sketch=self.refs[1][0];sketch.Placement.Base.z=12;self.doc.recompute()
        self.assertFalse(getattr(feature,loft.ERROR));self.assertTrue(feature.Shape.isValid())
        self.assertNotAlmostEqual(feature.Shape.Volume,volume,places=4);volume=feature.Shape.Volume
        self.task=task=loft_task.show(feature);task.render();self.assertTrue(task.valid)
        self.assertEqual([len(row['curves']) for row in task.profile_rows],[4,4,4])
        task.profiles.setCurrentRow(1);task.select_curves(False);task.reject()
        self.assertAlmostEqual(feature.Shape.Volume,volume);self.assertEqual(feature.ID,identity)
        self.task=task=loft_task.show(feature);task.outputs['Sheet'].setChecked(True)
        for i in range(3):task.profiles.setCurrentRow(i);task.curves.item(3).setCheckState(QtCore.Qt.Unchecked)
        task.render();self.assertTrue(task.controller.done());self.assertFalse(feature.Shape.Solids)
        self.assertEqual(json.loads(feature.Loft_profile_sizes),[3,3,3]);self.assertEqual(feature.ID,identity)
        self.doc.undo();self.doc.recompute();self.assertTrue(feature.Shape.Solids)
        self.assertEqual(json.loads(feature.Loft_profile_sizes),[4,4,4]);self.assertAlmostEqual(feature.Shape.Volume,volume)
        self.doc.redo();self.doc.recompute();self.assertFalse(feature.Shape.Solids)

    def test_multiple_profile_groups_from_one_source(self):
        self.fixture('Loft')
        obj=self.owner.newObject('Part::Feature','SectionCurves')
        obj.Shape=Part.makeCompound([Part.Wire(Part.makeCircle(4,App.Vector(0,0,z))) for z in (0,10,20)])
        self.doc.recompute();refs=[(obj,'')]*3
        links={'curve:'+str(i):(obj,'Edge'+str(i+1)) for i in range(3)}
        values=dict(loft.DEFAULTS,profile_sizes='[1,1,1]')
        expected,_,_=loft.evaluate(self.owner,[(obj,'Edge'+str(i+1)) for i in range(3)],{},loft.DEFAULTS)
        feature=loft.save(self.doc,refs,links,values);self.doc.recompute()
        self.assertFalse(getattr(feature,loft.ERROR));self.assertAlmostEqual(feature.Shape.Volume,expected.Volume,places=6)
        self.assertEqual(planes.flatten(feature.ProfileReferences),refs)
        self.task=task=loft_task.show(feature);task.render();self.assertTrue(task.valid)
        self.assertEqual([row['curves'][0][1] for row in task.profile_rows],['Edge1','Edge2','Edge3'])
