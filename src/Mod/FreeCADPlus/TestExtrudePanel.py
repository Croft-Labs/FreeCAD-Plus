# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native GUI regressions for the opt-in Extrude adapter; disposable documents only."""
import importlib
import json
import os
import tempfile
import unittest


@unittest.skipUnless(os.environ.get('FREECADPLUS_TASK_PANEL_GUI_TESTS')=='1', 'Requires an isolated FreeCAD GUI')
class ExtrudePanelTests(unittest.TestCase):
    def setUp(self):
        global App, Gui, Part, QtCore, QtWidgets, QtTest, document, editing, panel, extrusion, extrude_task
        import FreeCAD as App, FreeCADGui as Gui, Part
        from PySide6 import QtCore, QtWidgets, QtTest
        from freecad_plus import document, editing, panel, extrusion, extrude_task
        from freecad_plus import ui_modes
        Gui.activateWorkbench('PartDesignWorkbench');ui_modes.apply_modes()
        self.doc=document.new_document('ExtrudeRegression');self.root=document.validate(self.doc)
        self.owner=self.root.Definitions[0];self.task=None
        self.body=self.owner.newObject('PartDesign::Body','Body')
        self.base=self.body.newObject('PartDesign::Feature','Base')
        self.base.Shape=Part.makeBox(40,30,20,App.Vector(0,0,-20))
        self.base.ViewObject.DisplayMode='Flat Lines';self.base.ViewObject.Transparency=0
        self.profile=self.sketch('Profile')
        self.doc.recompute();occ=self.root.Group[0];editing.edit((occ,))
        panel.show_panel().activate_assembly(self.owner,(occ,));Gui.Selection.clearSelection();self.settle()

    def sketch(self,name,z=0):
        s=self.owner.newObject('Sketcher::SketchObject',name);s.Placement.Base=App.Vector(0,0,z)
        pts=[App.Vector(10,8,0),App.Vector(30,8,0),App.Vector(30,22,0),App.Vector(10,22,0)]
        for a,b in zip(pts,pts[1:]+pts[:1]):s.addGeometry(Part.LineSegment(a,b),False)
        return s

    def settle(self):Gui.updateGui();QtTest.QTest.qWait(100)

    def open(self,mode='New Solid',feature=None):
        self.task=extrude_task.show(feature)
        if feature is None:
            self.task.ready=False;self.task.refs=[(self.profile,'')]
            self.task.modes[mode].setChecked(True)
            self.task.links={'target':(self.base,'')} if mode!='New Solid' else {}
            self.task.ready=True;self.task.refresh_fields();self.task.changed()
        self.task.render();self.settle()
        return self.task

    def tearDown(self):
        if self.task and not self.task.closed:self.task.reject()
        if Gui.Control.activeDialog():Gui.Control.closeDialog()
        for name in list(App.listDocuments()):App.closeDocument(name)
        self.settle()

    def assert_backend(self,task):
        expected,tool,_=extrusion.evaluate(self.owner,task.refs,task.links,task.settings(),task.feature)
        actual=task.result_shape
        self.assertIsNotNone(actual);self.assertTrue(actual.isValid())
        self.assertAlmostEqual(actual.Volume,expected.Volume,places=7)
        self.assertAlmostEqual(actual.Area,expected.Area,places=7)
        self.assertEqual((len(actual.Faces),len(actual.Edges)),(len(expected.Faces),len(expected.Edges)))

    def test_shorter_visible_side_rounding_perspective_and_fallback(self):
        import math
        from unittest.mock import Mock, patch
        from pivy import coin
        from freecad_plus.viewport_defaults import quarter_view
        view = Mock()
        viewport = view.graphicsView.return_value.viewport
        camera = coin.SoOrthographicCamera()
        view.getCameraNode.return_value = camera
        camera.viewportMapping = coin.SoCamera.ADJUST_CAMERA
        for w, h in ((1200, 600), (600, 1200)):
            viewport.return_value = QtCore.QSize(w, h)
            for visible, expected in ((.4, .1), (39.2, 10), (100, 25), (400, 100), (1000, 250)):
                camera.height.setValue(visible)
                self.assertEqual(quarter_view(view), expected)
        camera.viewportMapping = coin.SoCamera.LEAVE_ALONE
        # Half-width portrait. A quarter of 500 mm rounds to two significant digits.
        self.assertEqual(quarter_view(view), 120)
        camera = coin.SoPerspectiveCamera()
        camera.heightAngle.setValue(math.pi / 2)
        camera.focalDistance.setValue(20)
        view.getCameraNode.return_value = camera
        self.assertEqual(quarter_view(view), 10)
        camera.focalDistance.setValue(0)
        self.assertIsNone(quarter_view(view))
        viewport.return_value = QtCore.QSize(0, 600)
        self.assertIsNone(quarter_view(view))
        self.assertIsNone(quarter_view(None))
        with patch.object(extrude_task, 'quarter_view', return_value=None):
            task = self.open()
            self.assertEqual((task.settings()['length'], task.settings()['length2']), (8, 3))

    def test_view_sized_length_changes_only_on_new_task(self):
        camera = Gui.activeDocument().activeView().getCameraNode()
        camera.height.setValue(40)
        task = self.open()
        self.assertEqual((task.settings()['length'], task.settings()['length2']), (10, 10))
        self.assertAlmostEqual(task.result_shape.Volume, 20 * 14 * 10)
        camera.height.setValue(400)
        self.settle()
        self.assertEqual(task.settings()['length'], 10)
        self.assertTrue(task.controller.done())
        feature = task.result
        task = self.open(feature=feature)
        self.assertEqual(task.settings()['length'], 10)
        task.reject()
        task = self.open()
        self.assertEqual(task.settings()['length'], 100)
        self.assertAlmostEqual(task.result_shape.Volume, 20 * 14 * 100)

    def test_new_add_subtract_preserve_evaluator(self):
        task=self.open()
        for mode in ('New Solid','Add','Subtract'):
            task.ready=False;task.modes[mode].setChecked(True)
            task.links={} if mode=='New Solid' else {'target':(self.base,'')}
            task.reverse.setChecked(mode=='Subtract');task.ready=True;task.changed();task.render()
            self.assert_backend(task)
            self.assertEqual(self.base.ViewObject.Transparency,0)
            self.assertEqual(self.base.ViewObject.DisplayMode,'Flat Lines')

    def test_sheet_symmetric_taper(self):
        task=self.open();task.outputs['Sheet'].setChecked(True);task.sides.setCurrentText('Symmetric')
        task.taper.setValue(3);task.values[task.taper]=3;task.changed();task.render()
        self.assert_backend(task);self.assertEqual(len(task.result_shape.Solids),0)

    def test_keyboard_formula_tab_and_enter_commits_once(self):
        task=self.open();editor=task.end1['length']._formula_controller
        Gui.getMainWindow().activateWindow();QtWidgets.QApplication.setActiveWindow(Gui.getMainWindow())
        editor.formula.setPlainText('12 mm');editor.formula.setFocus();self.settle()
        QtTest.QTest.keyClick(editor.formula,QtCore.Qt.Key_Tab)
        self.assertIs(QtWidgets.QApplication.focusWidget(),editor.fx)
        QtTest.QTest.keyClick(editor.fx,QtCore.Qt.Key_Backtab)
        self.assertIs(QtWidgets.QApplication.focusWidget(),editor.formula)
        expected=Part.Face(self.profile.Shape.Wires[0]).extrude(App.Vector(0,0,12))
        undo=self.doc.UndoCount
        QtTest.QTest.keyClick(editor.formula,QtCore.Qt.Key_Return);self.settle()
        self.assertTrue(task.closed,str(task.controller.issues));self.assertTrue(task.result.Shape.isValid())
        self.assertAlmostEqual(task.result.Shape.Volume,expected.Volume,places=7)
        self.assertEqual(self.doc.UndoCount,undo+1)

    def test_displayed_depth_click_moves_input_out_of_name(self):
        task = self.open()
        editor = task.end1['length']._formula_controller
        QtWidgets.QApplication.setActiveWindow(Gui.getMainWindow())
        name = task.names.field
        name.setFocus()
        name.selectAll()
        QtTest.QTest.keyClicks(name, 'Optical windows')
        # The visible live value and the expression both represent Length.
        QtTest.QTest.mouseClick(editor.result_column, QtCore.Qt.LeftButton)
        focus = QtWidgets.QApplication.focusWidget()
        self.assertIs(focus, editor.formula)
        QtTest.QTest.keyClicks(focus, '1.28')
        QtTest.QTest.keyClick(focus, QtCore.Qt.Key_Tab)
        self.settle()
        task.render()
        self.assertEqual(name.text(), 'Optical windows')
        self.assertAlmostEqual(task.end1['length'].value(), 1.28)
        self.assertTrue(task.accept())
        self.assertEqual(task.result.Label, 'Optical windows')
        self.assertAlmostEqual(task.result.Shape.BoundBox.ZLength, 1.28)

    def test_rapid_name_and_length_paste_via_captions(self):
        task = self.open()
        win = Gui.getMainWindow()
        QtWidgets.QApplication.setActiveWindow(win)
        name = task.names.field
        length = task.end1['length']
        formula = length._formula_controller.formula
        title = task.end1['length_row'].findChild(QtWidgets.QLabel)
        self.assertEqual(title.text(), 'Length')
        name.setFocus()
        for label, editor, value in (
            (title, formula, '2.3'),
            (task.names.rows.labelForField(name), name, 'Optical windows'),
            (title, formula, '1.28'),
        ):
            QtTest.QTest.mouseClick(label, QtCore.Qt.LeftButton)
            focus = QtWidgets.QApplication.focusWidget()
            self.assertIs(focus, editor)
            # Qt's offscreen platform has a private clipboard. Never modify
            # the desktop clipboard when these tests run on Windows.
            if QtWidgets.QApplication.platformName() == 'offscreen':
                QtWidgets.QApplication.clipboard().setText(value)
                QtTest.QTest.keyClick(focus, QtCore.Qt.Key_V, QtCore.Qt.ControlModifier)
            else:
                QtTest.QTest.keyClicks(focus, value)
        QtTest.QTest.keyClick(formula, QtCore.Qt.Key_Tab)
        self.settle()
        self.assertEqual(name.text(), 'Optical windows')
        self.assertAlmostEqual(length.value(), 1.28)
        self.assertTrue(task.accept())
        self.assertEqual(task.result.Label, 'Optical windows')
        self.assertAlmostEqual(task.result.Shape.BoundBox.ZLength, 1.28)

    def test_pending_target_pick_does_not_steal_paste(self):
        body = self.owner.newObject('PartDesign::Body', 'Second')
        second = body.newObject('PartDesign::Feature', 'Other')
        second.Shape = Part.makeBox(5, 5, 2)
        self.doc.recompute()
        task = self.open()
        QtWidgets.QApplication.setActiveWindow(Gui.getMainWindow())
        task.names.field.setText('Optical windows')
        task.names.field.setFocus()
        task.modes['Subtract'].setChecked(True)
        self.assertFalse(task.target_ready())
        editor = task.end1['length']._formula_controller
        editor.formula.setFocus()
        editor.formula.selectAll()
        self.settle()  # deliver the queued target request after the click
        focus = QtWidgets.QApplication.focusWidget()
        self.assertIs(focus, editor.formula)
        mime = QtCore.QMimeData()
        mime.setText('1.28 mm')
        focus.insertFromMimeData(mime)
        QtTest.QTest.keyClick(focus, QtCore.Qt.Key_Tab)
        self.settle()
        self.assertAlmostEqual(task.end1['length'].value(), 1.28)
        self.assertEqual(task.names.value(), 'Optical windows')

    def test_keyboard_invalid_formula_retains_task_inputs(self):
        task=self.open();editor=task.end1['length']._formula_controller
        Gui.getMainWindow().activateWindow();QtWidgets.QApplication.setActiveWindow(Gui.getMainWindow())
        refs=list(task.refs);before=len(self.doc.Objects)
        editor.formula.setPlainText('2 deg');editor.formula.setFocus();self.settle()
        QtTest.QTest.keyClick(editor.formula,QtCore.Qt.Key_Enter);self.settle()
        self.assertFalse(task.closed);self.assertEqual(task.refs,refs)
        self.assertEqual(len(self.doc.Objects),before);self.assertGreater(task.backend.input_count,0)

    def test_selection_preselection_shift_remove_clear(self):
        from freecad_plus.selection_list import pick_intent
        Gui.Selection.addSelection(self.profile)
        task=self.open();self.assertEqual(task.refs,[(self.profile,'')])
        with pick_intent(False):task.addSelection(self.doc.Name,self.profile.Name,'')
        self.assertEqual(len(task.refs),1)
        with pick_intent(True):task.addSelection(self.doc.Name,self.profile.Name,'')
        self.assertEqual(task.refs,[])
        with pick_intent(True):task.addSelection(self.doc.Name,self.profile.Name,'')
        self.assertEqual(task.refs,[])
        with pick_intent(False):task.addSelection(self.doc.Name,self.profile.Name,'Edge1')
        with pick_intent(False):task.addSelection(self.doc.Name,self.profile.Name,'Edge2')
        self.assertEqual(len(task.refs),2)
        task.profiles.selectAll();task.pickers['profile'].remove_selected();self.assertEqual(task.refs,[])
        with pick_intent(False):task.addSelection(self.doc.Name,self.profile.Name,'')
        task.pickers['profile'].clear();self.assertEqual(task.refs,[])

    def test_preview_cache_focus_modes_manual_and_off(self):
        task=self.open('Add');revisions=task.revisions
        task.focus_changed(task.profiles,task.end1['length'])
        task.display.setCurrentIndex(1);self.settle()
        self.assertEqual(task.revisions,revisions);self.assertTrue(task.showing_result)
        self.assertGreater(task.backend.input_count,0)
        task.visible.setChecked(False);self.settle();self.assertGreater(task.backend.input_count,0)
        task.automatic.setChecked(False);task.end1['length'].setValue(12);task.changed();self.settle()
        self.assertIsNone(task.result_shape);self.assertGreater(task.backend.input_count,0)
        task.visible.setChecked(True);task.render();self.assertAlmostEqual(task.tool_shape.Volume,20*14*12)

    def test_missing_target_is_pending_until_submission(self):
        from freecad_plus import diagnostics
        from unittest.mock import patch
        task = self.open('Add')
        target = task.links.pop('target')
        with patch.object(diagnostics._service, 'record') as record:
            task.render()
            task.render()
            self.assertFalse(task.valid)
            self.assertTrue(task.operation.status.error)
            self.assertFalse(task.controller.apply())
            self.assertEqual(task.refs, [(self.profile, '')])
            task.links['target'] = target
            task.render()
            self.assertTrue(task.valid)
            self.assertFalse(task.operation.status.error)
        events = [(args[0], kwargs['level'], kwargs['context']['action'])
                  for args, kwargs in record.call_args_list if args[0].startswith('plus_task_')]
        self.assertEqual(events, [('plus_task_input', 'info', ''), ('plus_task_error', 'error', 'Apply')])

    def test_failure_retains_input_and_has_no_final_fallback(self):
        task=self.open('Add');self.profile.Placement.Base=App.Vector(0,0,25);self.doc.recompute()
        task.display.setCurrentIndex(1);task.render()
        self.assertFalse(task.valid);self.assertIsNone(task.result_shape)
        self.assertGreater(task.backend.input_count,0);self.assertIsNotNone(task.preview_controller.error)
        self.assertTrue(task.operation.status.text());self.assertEqual(self.base.ViewObject.Transparency,0)
        self.assertFalse(task.controller.apply());self.assertEqual(task.refs,[(self.profile,'')])

    def test_apply_done_cancel_repeated_and_names(self):
        task=self.open();task.names.field.setText('First extrusion')
        self.assertTrue(task.controller.apply());first=task.result
        self.assertEqual(first.Label,'First extrusion');self.assertFalse(task.closed)
        self.assertFalse(task.refs);self.assertFalse(task.links);self.assertFalse(task.backend.input_count)
        self.assertFalse(task.names.drafts);self.assertFalse(Gui.Selection.getSelection())
        self.assertTrue(task.completion.done.isEnabled());self.assertFalse(task.completion.apply.isEnabled())
        task.refs=[(self.profile,'')];task.refresh_fields();task.changed();task.render()
        self.assertTrue(task.controller.apply());second=task.result;self.assertNotEqual(first,second)
        self.assertTrue(task.controller.cancel());self.assertIsNotNone(self.doc.getObject(first.Name));self.assertIsNotNone(self.doc.getObject(second.Name))
        first_name,second_name=first.Name,second.Name
        self.doc.undo();self.assertIsNone(self.doc.getObject(second_name));self.assertIsNotNone(self.doc.getObject(first_name))
        self.doc.redo();self.assertIsNotNone(self.doc.getObject(second_name))

    def test_done_after_apply_does_not_create_another_feature(self):
        task=self.open();self.assertTrue(task.controller.apply());count=len(self.doc.Objects)
        self.assertTrue(task.controller.done());self.assertTrue(task.closed);self.assertEqual(len(self.doc.Objects),count)

    def test_edit_identity_cancel_and_apply(self):
        task=self.open();self.assertTrue(task.controller.done());feature=task.result
        name=feature.Name;shape=feature.Shape.Volume;length=feature.Extrude_length
        task=self.open(feature=feature);task.end1['length'].setValue(length+4);task.changed();task.render()
        self.assertTrue(task.controller.cancel());self.assertEqual(feature.Shape.Volume,shape)
        task=self.open(feature=feature);task.end1['length'].setValue(length+4);task.changed();task.render()
        self.assertTrue(task.controller.done());self.assertEqual(task.result.Name,name)
        self.assertAlmostEqual(feature.Extrude_length,length+4)

    def test_formula_error_blocks_all_completion_and_restores(self):
        task=self.open();editor=task.editors[task.end1['length']]
        editor.formula.setPlainText('missing_variable + 2 mm');editor.changed()
        self.assertFalse(task.completion.apply.isEnabled());self.assertFalse(task.controller.apply())
        self.assertTrue(task.refs);self.assertTrue(task.extent.status.text())
        editor.formula.setPlainText('0.5 in');editor.changed();self.assertTrue(editor.commit());task.render()
        self.assertAlmostEqual(task.values[task.end1['length']],12.7)
        self.assertTrue(task.controller.done());self.assertAlmostEqual(task.result.Extrude_length,12.7)
        self.assertEqual(task.result.QuantityPresentationUnits['Extrude_length'],'in')

    def test_native_handle_changes_dimension_without_document_write(self):
        task=self.open();self.assertEqual(len(task.backend.handles),2)  # Length and independent taper.
        handle=task.backend.handles[0];before=len(self.doc.Objects);value=task.values[task.end1['length']]
        handle.start();handle.dragger.translation=(3,0,0);handle.move();handle.finish();self.settle()
        self.assertAlmostEqual(task.values[task.end1['length']],value+3)
        self.assertEqual(len(self.doc.Objects),before)
        task.end1['length']._quantity_reference={'document':str(self.doc.Uid),'object':self.base.Name,'property':'Length'}
        self.assertFalse(task.handle_editable(task.end1['length']))
        task.editors[task.end1['length']].formula.setPlainText('2 * 5 mm')
        task.editors[task.end1['length']].changed()
        self.assertFalse(task.handle_editable(task.end1['length']))

    def test_save_reopen_geometry_properties_and_units(self):
        task=self.open('Add');self.assertTrue(task.controller.done());feature=task.result
        name=feature.Name;expected=feature.Shape.Volume
        with tempfile.TemporaryDirectory() as folder:
            path=os.path.join(folder,'Extrude.cadprt');self.doc.saveAs(path)
            path=self.doc.FileName;self.assertTrue(os.path.exists(path))
            App.closeDocument(self.doc.Name);opened=App.openDocument(path)
            restored=opened.getObject(name);opened.recompute()
            self.assertAlmostEqual(restored.Shape.Volume,expected);self.assertEqual(restored.Extrude_operation,'Add')
            self.assertTrue(restored.ProfileReferences);App.closeDocument(opened.Name)

    def test_actual_viewport_handle_drag(self):
        from PySide6 import QtGui
        win=Gui.getMainWindow();win.showNormal();win.resize(1400,1000);win.show()
        # A 1 mm arrow overlaps the profile after fitting the whole part.
        Gui.activeDocument().activeView().getCameraNode().height.setValue(4)
        task=self.open();view=task.view;view.setAnimationEnabled(False);view.viewAxonometric();QtTest.QTest.qWait(600)
        view.fitAll();QtTest.QTest.qWait(600)
        widget=view.graphicsView().viewport();handle=task.backend.handles[0]
        point,axis=handle.position();before=task.values[task.end1['length']];count=len(self.doc.Objects)
        self.assertEqual(before, 1)
        def screen(point):
            from TestOperationHandles import viewport_point
            return viewport_point(view,point)
        handle.resize_visual();tip=3.5*handle.visual_scales[0].scaleFactor.getValue()[0]
        first,last=screen(point+axis*tip),screen(point+axis*(tip+5))
        self.assertTrue(widget.rect().contains(first))
        win.raise_();win.activateWindow();widget.setFocus();QtGui.QCursor.setPos(widget.mapToGlobal(first));self.settle()
        hover=QtGui.QMouseEvent(QtCore.QEvent.MouseMove,QtCore.QPointF(first),QtCore.QPointF(widget.mapToGlobal(first)),
                               QtCore.Qt.NoButton,QtCore.Qt.NoButton,QtCore.Qt.NoModifier)
        QtWidgets.QApplication.sendEvent(widget,hover);self.settle()
        QtTest.QTest.mousePress(widget,QtCore.Qt.LeftButton,QtCore.Qt.NoModifier,first);self.settle()
        try:
            self.assertTrue(handle.dragging,'The viewport must grab the native arrow; editable='+str(handle.binding.editable()))
            for step in range(1,6):
                pos=first+(last-first)*(step/5)
                event=QtGui.QMouseEvent(QtCore.QEvent.MouseMove,QtCore.QPointF(pos),QtCore.QPointF(widget.mapToGlobal(pos)),
                                       QtCore.Qt.NoButton,QtCore.Qt.LeftButton,QtCore.Qt.NoModifier)
                QtWidgets.QApplication.sendEvent(widget,event);QtTest.QTest.qWait(20)
        finally:QtTest.QTest.mouseRelease(widget,QtCore.Qt.LeftButton,QtCore.Qt.NoModifier,last)
        self.settle();self.assertGreater(task.values[task.end1['length']],before+3)
        self.assertEqual(len(self.doc.Objects),count)

    def test_source_appearance_and_cleanup(self):
        task=self.open('Add');self.base.ViewObject.Transparency=17
        task.changed();task.render();self.assertEqual(self.base.ViewObject.Transparency,17)
        backend=task.backend;task.controller.cancel()
        self.assertEqual(self.base.ViewObject.Transparency,17)
        self.assertIsNone(backend.inputs);self.assertIsNone(backend.geometry);self.assertFalse(backend.handles)
        self.assertTrue(task.resources.closed);self.assertFalse(task.scheduler.timer.isActive())

    def test_other_workflow_classes_keep_legacy_base(self):
        from freecad_plus.extrude_panel import ExtrudePanel
        from freecad_plus import task_visibility
        for module,name in (('revolve_task','RevolveTask'),('dressup_task','DressUpTask'),('loft_task','LoftTask'),
                            ('sweep_task','SweepTask'),('helix_task','HelixTask'),('shell_task','ShellTask'),
                            ('thicken_task','ThickenTask'),('boolean_task','BooleanTask')):
            cls=getattr(importlib.import_module('freecad_plus.'+module),name)
            self.assertFalse(issubclass(cls,ExtrudePanel))
            self.assertIs(cls.presentation_type,task_visibility.ExtrudeDisplay)

    def test_document_close_releases_task(self):
        task=self.open();App.closeDocument(self.doc.Name);self.settle()
        self.assertTrue(task.closed);self.assertTrue(task.resources.closed)
