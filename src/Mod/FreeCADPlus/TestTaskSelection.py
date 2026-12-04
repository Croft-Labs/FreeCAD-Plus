# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native GUI regressions for task-owned selection, not Sketcher persistence."""
import unittest
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtTest
from freecad_plus import document, editing, panel, task_selection, selection_scope
from freecad_plus import mesh_task, transform_task, loft_task, extrude_task, projection_task, intersection_task, appearance_task, plane_task


class TestTaskSelection(unittest.TestCase):
    def setUp(self):
        self.before=set(App.listDocuments());self.task=None
        Gui.Selection.clearSelection()
        self.doc=document.new_document('SelectionLifetime')
        self.root=document.validate(self.doc);self.owner=self.root.Definitions[0];self.top=self.root.Group[0]
        self.box=self.owner.newObject('Part::Box','Solid')
        self.source=self.owner.newObject('Sketcher::SketchObject','SourceSketch')
        self.source.addGeometry(Part.LineSegment(App.Vector(20,0,0),App.Vector(30,10,0)),False)
        self.target=self.owner.newObject('Sketcher::SketchObject','TargetSketch')
        self.doc.recompute();editing.edit((self.top,))
        dock=panel.show_panel();dock.activate_assembly(self.owner,(self.top,));self.settle()

    def tearDown(self):
        for module in (mesh_task,transform_task,extrude_task,projection_task,intersection_task,appearance_task,plane_task):
            if module._active:module._active.reject()
        if Gui.editDocument():Gui.editDocument().resetEdit()
        Gui.Control.closeDialog()
        for name in set(App.listDocuments())-self.before:App.closeDocument(name)
        self.settle()

    def settle(self):Gui.updateGui();QtTest.QTest.qWait(130)

    def select(self,refs):
        Gui.Selection.clearSelection()
        for obj,sub in refs:
            Gui.Selection.addSelection(self.doc.Name,self.root.Name,self.top.Name+'.'+obj.Name+'.'+sub)
        self.settle()

    def assert_native_empty(self):
        self.assertFalse(Gui.Selection.getSelectionEx('*',0))

    def test_mixed_mesh_preselection_apply_and_repeat(self):
        for refs in ([(self.source,''),(self.box,'')],[(self.box,''),(self.source,'')]):
            self.select(refs);task=mesh_task.show();self.settle()
            self.assertEqual(task.refs,[(self.box,'')]);self.assert_native_empty()
            self.assertEqual(task_selection.references(task),[(self.box,'')])
            self.assertIsNotNone(task._input_selection.node)
            self.assertGreater(task._input_selection.node.getNumChildren(),4)
            old=selection_scope.current()
            self.assertTrue(task.apply(),task.form.status.text());self.settle()
            self.assertEqual(task.refs,[]);self.assertEqual(task.form.sources.count(),0)
            self.assert_native_empty();self.assertIsNone(task._input_selection.node)
            self.assertNotEqual(old,selection_scope.current())
            task.reject();self.settle()

    def test_transform_failure_retains_inputs_success_clears(self):
        self.select([(self.source,''),(self.box,'')]);task=transform_task.show();self.settle()
        self.assertEqual(task.refs,[(self.box,'')]);self.assert_native_empty()
        # An invalid result name rejects Apply without consuming the draft.
        from unittest.mock import patch
        with patch.object(task.names,'values',side_effect=ValueError('Invalid name')):
            self.assertFalse(task.apply())
        self.assertEqual(task.refs,[(self.box,'')]);self.settle()
        self.assertIsNotNone(task._input_selection.node)
        self.assertTrue(task.apply(),task.form.status.text());self.settle()
        self.assertFalse(task.refs);self.assert_native_empty();self.assertIsNone(task._input_selection.node)

    def test_loft_invalid_first_does_not_drop_later_profile(self):
        invalid=self.box
        self.select([(invalid,''),(self.source,'')]);task=loft_task.show();self.settle()
        self.assertEqual(task.refs,[(self.source,'')]);self.assert_native_empty()

    def test_native_projection_and_intersection_preserve_preselection(self):
        Gui.activeDocument().setEdit(self.target.Name);self.settle()
        for command,module,obj,sub in [('Sketcher_Projection',projection_task,self.source,'Edge1'),
                                       ('Sketcher_Intersection',intersection_task,self.box,'')]:
            Gui.Selection.clearSelection();Gui.Selection.addSelection(obj,sub);self.settle()
            Gui.runCommand(command);self.settle();task=module._active
            self.assertIsNotNone(task);self.assertTrue(task.refs,command)
            self.assert_native_empty();self.assertIsNotNone(task._input_selection.node)
            self.assertTrue(task.apply(),task.status.text());self.settle()
            self.assertFalse(task.refs);self.assert_native_empty();self.assertIsNone(task._input_selection.node)
            task.reject();self.settle()

    def test_cancel_removes_overlay_and_leaves_geometry_unchanged(self):
        shape=self.box.Shape.copy();count=len(self.doc.Objects)
        self.select([(self.box,'')]);task=transform_task.show();self.settle()
        session=task._input_selection;node=session.node;scene=session.scene
        self.assertIsNotNone(node);task.reject();self.settle()
        self.assertEqual(scene.findChild(node),-1);self.assertTrue(session.closed)
        self.assertEqual(len(self.doc.Objects),count);self.assertAlmostEqual(shape.Volume,self.box.Shape.Volume)
        self.assert_native_empty()

    def test_rejected_foreign_input_and_saved_feature_intake(self):
        from freecad_plus import hierarchy
        foreign=hierarchy.create_definition(self.doc,'Other component')
        other=foreign.newObject('Part::Box','OtherSolid');self.doc.recompute()
        Gui.Selection.addSelection(other);task=mesh_task.show();self.settle()
        self.assertFalse(task.refs);self.assert_native_empty()
        task.addSelection(self.doc.Name,self.box.Name,'Face1')
        self.assertTrue(task.apply());feature=task.result;task.reject();self.settle()
        self.select([(self.source,'')]);task=mesh_task.show(feature);self.settle()
        self.assertEqual(task.refs,[(self.box,'Face1')]);self.assert_native_empty()
        self.assertIsNotNone(task._input_selection.node)

    def test_preferences_hidden_inputs_and_exact_subelements(self):
        from freecad_plus import selection_toolbar
        prefs=selection_toolbar.preferences();old=prefs.GetBool('Persistent',True)
        view=App.ParamGet('User parameter:BaseApp/Preferences/View');enabled=view.GetBool('EnableSelection',True)
        try:
            for persistent in (False,True):
                prefs.SetBool('Persistent',persistent);view.SetBool('EnableSelection',True)
                self.select([(self.box,'Face1'),(self.box,'Edge1')]);task=mesh_task.show();self.settle()
                self.assertEqual(task.refs,[(self.box,'Face1')]);self.assert_native_empty()
                self.assertIsNotNone(task._input_selection.node)
                view.SetBool('EnableSelection',False);self.settle();self.assertIsNone(task._input_selection.node)
                self.assertEqual(task.refs,[(self.box,'Face1')])
                view.SetBool('EnableSelection',True);self.box.Visibility=False;self.settle()
                self.assertEqual(task._input_selection.node.getNumChildren(),3)
                self.box.Visibility=True;self.settle()
                self.assertTrue(task.apply());self.assertEqual(prefs.GetBool('Persistent'),persistent)
                task.reject();self.settle()
        finally:prefs.SetBool('Persistent',old);view.SetBool('EnableSelection',enabled)

    def test_pending_callbacks_cannot_repopulate_after_apply(self):
        from PySide6 import QtCore
        self.select([(self.box,'')]);task=transform_task.show();self.settle()
        scope=selection_scope.current()
        def deliver():
            # Same guard used by connected/tangent expansion in curve_selection.
            if scope==selection_scope.current():task.addSelection(self.doc.Name,self.box.Name,'')
        QtCore.QTimer.singleShot(0,deliver)
        self.assertTrue(task.apply());self.settle()
        self.assertFalse(task.refs);self.assert_native_empty();self.assertIsNone(task._input_selection.node)

    def test_actual_open_and_apply_screenshots(self):
        import os
        from pathlib import Path
        out=Path(os.environ['PLUS_TEST_DIR'])
        from PySide6 import QtCore,QtGui,QtWidgets
        win=Gui.getMainWindow();geometry=win.saveGeometry();self.addCleanup(lambda:win.restoreGeometry(geometry))
        win.showNormal();win.resize(1400,1080)
        self.select([(self.source,''),(self.box,'')]);task=transform_task.show();task.form.preview.setChecked(False);self.settle()
        view=Gui.activeDocument().activeView();view.viewAxonometric();view.fitAll();self.settle()
        tasks=win.findChild(QtWidgets.QDockWidget,'Tasks');win.resizeDocks([tasks],[410],QtCore.Qt.Horizontal)
        def capture(name):
            self.settle();view.redraw();view.saveImage(str(out/(name+'-geometry.png')),640,480,'White')
            image=QtGui.QImage(1100,800,QtGui.QImage.Format_RGB32);image.fill(QtGui.QColor('white'))
            painter=QtGui.QPainter(image);painter.drawImage(10,90,QtGui.QImage(str(out/(name+'-geometry.png'))))
            panel_image=tasks.grab().toImage();panel_image.setDevicePixelRatio(1)
            painter.drawImage(670,82,panel_image.scaled(410,695,QtCore.Qt.KeepAspectRatio,QtCore.Qt.SmoothTransformation))
            painter.end();image.save(str(out/(name+'.png')))
        capture('selection-open')
        self.assertTrue(task.apply());self.settle()
        capture('selection-applied')
        self.assert_native_empty();self.assertIsNone(task._input_selection.node)

    def test_mesh_appearance_selection_is_transient(self):
        import Mesh
        mesh=self.owner.newObject('Mesh::Feature','SurfaceMesh');mesh.Mesh=Mesh.Mesh(self.box.Shape.tessellate(.1))
        mesh.Placement.Base=App.Vector(40,0,0);self.doc.recompute()
        self.select([(mesh,'')]);task=appearance_task.open_task(self.owner);self.settle()
        self.assertEqual(task_selection.references(task),[(mesh,'')]);self.assert_native_empty()
        self.assertIsNotNone(task._input_selection.node)
        self.assertGreater(task._input_selection.node.getNumChildren(),3)
        self.assertTrue(task.apply());self.settle()
        self.assertIsNone(task._input_selection.node);self.assert_native_empty()

    def test_named_native_operation_filters_and_finishes_unselected(self):
        from freecad_plus import hierarchy,operation_task
        foreign=hierarchy.create_definition(self.doc,'Foreign')
        other=foreign.newObject('Part::Box','OtherSolid');self.doc.recompute()
        Gui.Selection.addSelection(other);Gui.Selection.addSelection(self.box)
        self.assertTrue(operation_task.dispatch('Part_Compound'));task=operation_task._active
        try:
            self.assertEqual(task.objects,[self.box]);self.assert_native_empty()
            accepted=task.accept()
            self.assertTrue(accepted,task.status.text() if not accepted else '')
            self.assert_native_empty()
        finally:
            if not task.closed:task.reject()

    def test_linked_sketch_pattern_apply_keeps_failure_then_clears_success(self):
        from PySide6 import QtWidgets
        from unittest.mock import patch
        from freecad_plus import sketch_pattern_linked
        Gui.activeDocument().setEdit(self.source.Name);self.settle()
        Gui.Selection.addSelection(self.source,'Edge1');Gui.runCommand('Sketcher_Translate');self.settle()
        task=Gui.getMainWindow().findChild(QtWidgets.QWidget,'SketchPatternPanel')
        self.assertIsNotNone(task);self.assertTrue(task.linked)
        self.assertEqual(task.items.count(),1)
        task.activate_pick(task.d1.reference);Gui.Selection.addSelection(self.source,'H_Axis');self.settle()
        before=task_selection.generation()
        with patch.object(sketch_pattern_linked,'save',side_effect=ValueError('Invalid pattern')):
            self.assertFalse(task.apply_pattern())
        self.assertEqual(task.items.count(),1);self.assertEqual(before,task_selection.generation())
        self.assertTrue(task.apply_pattern(),task.status.text());self.settle()
        self.assertEqual(task.items.count(),0);self.assertFalse(task.d1.reference.text())
        self.assert_native_empty();self.assertGreater(task_selection.generation(),before)
        task.finish_pattern();self.settle()

    def test_plane_mixed_intake_and_reference_fields_survive_consumption(self):
        self.select([(self.source,''),(self.box,'Face6')]);task=plane_task.show();self.settle()
        self.assertEqual(task.refs,[(self.box,'Face6')]);self.assert_native_empty()
        task.pick_target='origin';Gui.Selection.addSelection(self.box,'Vertex1');self.settle()
        self.assertEqual(task.origin_refs,[(self.box,'Vertex1')]);self.assert_native_empty()
        task.pick_target='axis';Gui.Selection.addSelection(self.box,'Edge1');self.settle()
        self.assertEqual(task.axis_refs,[(self.box,'Edge1')]);self.assert_native_empty()
        task.reject();self.assertIsNone(task.highlights)
