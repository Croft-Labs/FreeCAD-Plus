# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native acceptance of the shared secondary task panels; isolated documents only."""
import os
import unittest
import tempfile


@unittest.skipUnless(os.environ.get('FREECADPLUS_TASK_PANEL_GUI_TESTS')=='1','Requires isolated native GUI')
class SecondaryPanelTests(unittest.TestCase):
    kinds=('Fillet','Chamfer','Thicken','Boolean','Trim & Slice','Mirror','Linear pattern','Polar pattern','Multi-transform')

    def setUp(self):
        global App,Gui,Part,QtCore,QtWidgets,QtTest,document,editing,panel
        import FreeCAD as App,FreeCADGui as Gui,Part
        from PySide6 import QtCore,QtWidgets,QtTest
        from freecad_plus import document,editing,panel,ui_modes
        Gui.activateWorkbench('PartDesignWorkbench');ui_modes.apply_modes();self.task=None;self.docs=[]

    def settle(self):Gui.updateGui();QtTest.QTest.qWait(100)

    def open(self,kind):
        if self.task and not self.task.closed:self.task.reject()
        from freecad_plus import dressup_task,thicken_task,boolean_task,trim_task,transform_task
        self.doc=document.new_document('Secondary');self.docs.append(self.doc.Name)
        self.root=document.validate(self.doc);self.owner=self.root.Definitions[0]
        body=self.owner.newObject('PartDesign::Body','Body');self.base=body.newObject('PartDesign::Feature','Base');self.base.Shape=Part.makeBox(10,8,12)
        other=self.owner.newObject('PartDesign::Body','Other');self.tool=other.newObject('PartDesign::Feature','Tool');self.tool.Shape=Part.makeBox(8,8,12,App.Vector(5,0,0))
        self.sheet=self.owner.newObject('Part::Feature','Sheet');self.sheet.Shape=Part.makePlane(10,8)
        self.doc.recompute();other.Visibility=False;self.sheet.Visibility=False
        occ=self.root.Group[0];editing.edit((occ,));panel.show_panel().activate_assembly(self.owner,(occ,));Gui.Selection.clearSelection()
        Gui.Selection.addSelection(self.sheet if kind=='Thicken' else self.base,'Edge1' if kind in ('Fillet','Chamfer') else '')
        if kind=='Boolean':Gui.Selection.addSelection(self.tool)
        if kind in ('Fillet','Chamfer'):self.module=dressup_task;task=dressup_task.show(which=kind)
        elif kind=='Thicken':self.module=thicken_task;task=thicken_task.show()
        elif kind=='Boolean':self.module=boolean_task;task=boolean_task.show()
        elif kind=='Trim & Slice':
            self.module=trim_task;task=trim_task.show();task.form.mode.setCurrentIndex(1);task.form.offset.setValue(6)
        else:
            self.module=transform_task;task=transform_task.show(kind)
            if kind=='Multi-transform':task.form.add_step('Mirror');task.form.add_step('Linear pattern')
        self.task=task;task.render();self.settle();return task

    def tearDown(self):
        if self.task and not self.task.closed:self.task.reject()
        if Gui.Control.activeDialog():Gui.Control.closeDialog()
        for name in self.docs:
            if name in App.listDocuments():App.closeDocument(name)
        self.settle()

    def expected(self,task):
        from freecad_plus import trim_body,transforms
        if hasattr(task,'engine'):
            from contextlib import nullcontext
            with task.native_evaluation() if hasattr(task,'native_evaluation') else nullcontext():
                return task.engine.evaluate(task.owner,task.refs,task.links,task.settings(),task.feature)[0]
        if hasattr(task,'target'):
            keep,waste=trim_body.evaluate(task.owner,task.target,task.tools(),task.settings(),task.feature)
            return Part.makeCompound([keep,waste]) if task.form.keep_both.isChecked() else keep
        return Part.makeCompound(transforms.evaluate(task.owner,task.refs,task.settings(),task.form.merge.isChecked(),task.feature))

    def test_linear_pattern_idle_preview_preserves_handles(self):
        task=self.open('Linear pattern')
        task.render()
        self.assertTrue(task.backend.handles)
        handle=task.backend.handles[0]
        task.slotRecomputedDocument(self.doc)
        task.scheduler.flush()
        self.assertIs(task.backend.handles[0],handle)
        task.form.steps[0].value.setValue(15)
        task.form.steps[0].count.setValue(7)
        task.schedule()
        task.scheduler.flush()
        self.assertIsNot(task.backend.handles[0],handle)
        self.assertEqual(len(task.result_shape.Solids),7)

    def test_native_geometry_parity_all_variants(self):
        from freecad_plus.task_panel.controls import CompletionButtons,FormulaEditor
        for kind in self.kinds:
            with self.subTest(kind=kind):
                task=self.open(kind);expected=self.expected(task)
                self.assertTrue(task.valid,str(task.preview_controller.error));self.assertTrue(task.result_shape.isValid())
                self.assertAlmostEqual(task.result_shape.Volume,expected.Volume,places=7)
                self.assertAlmostEqual(task.result_shape.Area,expected.Area,places=7)
                self.assertEqual(len(task.result_shape.Faces),len(expected.Faces))
                self.assertIsInstance(task.completion,CompletionButtons)
                self.assertTrue(all(isinstance(editor,FormulaEditor) for editor in task.editors.values()))
                buttons=task.getStandardButtons()
                self.assertEqual(getattr(buttons,'value',buttons),0);self.assertGreater(task.backend.input_count,0)

    def test_keyboard_done_uses_existing_commit_all_variants(self):
        from unittest.mock import patch
        for kind in self.kinds:
            with self.subTest(kind=kind):
                task=self.open(kind);self.assertTrue(task.valid,task.status.text())
                Gui.getMainWindow().activateWindow();QtWidgets.QApplication.setActiveWindow(Gui.getMainWindow())
                field=task.names.field;field.setFocus();self.settle()
                self.assertIs(QtWidgets.QApplication.focusWidget(),field)
                with patch.object(task,'commit',wraps=task.commit) as commit:
                    QtTest.QTest.keyClick(field,QtCore.Qt.Key_Return);self.settle()
                    self.assertTrue(task.closed,kind);commit.assert_called_once()

    def test_preview_modes_focus_and_source_presentation(self):
        for kind in self.kinds:
            with self.subTest(kind=kind):
                task=self.open(kind);before=(self.base.ViewObject.DisplayMode,self.base.ViewObject.Transparency,tuple(self.base.ViewObject.LineColor),tuple(self.base.ViewObject.ShapeColor))
                revision=task.revisions;task.names.field.setFocus();self.settle()
                self.assertEqual(task.revisions,revision);self.assertGreater(task.backend.input_count,0)
                self.base.getParentGeoFeatureGroup().Visibility=False
                task.display.setCurrentIndex(1);self.settle();self.assertTrue(task.showing_result);self.assertEqual(task.revisions,revision)
                self.assertTrue(task.valid,task.status.text())
                self.assertNotIn(self.base,task.hidden_objects)
                if kind=='Boolean':self.assertNotIn(self.tool,task.hidden_objects)
                task.visible.setChecked(False);self.settle();self.assertGreater(task.backend.input_count,0)
                task.visible.setChecked(True);self.settle();self.assertEqual(task.revisions,revision)
                after=(self.base.ViewObject.DisplayMode,self.base.ViewObject.Transparency,tuple(self.base.ViewObject.LineColor),tuple(self.base.ViewObject.ShapeColor))
                self.assertEqual(before,after)

    def test_apply_cancel_and_done_do_not_duplicate_or_undo(self):
        for kind in self.kinds:
            with self.subTest(kind=kind):
                task=self.open(kind);self.assertTrue(task.controller.apply(),str(task.controller.issues))
                count=len(self.doc.Objects);self.assertFalse(task.has_inputs());self.assertFalse(task.completion.apply.isEnabled())
                self.assertTrue(task.completion.done.isEnabled());self.assertTrue(task.reject());self.assertEqual(len(self.doc.Objects),count)
                task=self.open(kind);self.assertTrue(task.controller.apply(),str(task.controller.issues))
                count=len(self.doc.Objects);self.assertTrue(task.accept());self.assertEqual(len(self.doc.Objects),count)

    def test_invalid_geometry_retains_selected_inputs(self):
        for kind in self.kinds:
            with self.subTest(kind=kind):
                task=self.open(kind);count=len(self.doc.Objects);task.display.setCurrentIndex(1)
                if kind in ('Fillet','Chamfer'):
                    field=task.dimensions['radius' if kind=='Fillet' else 'distance'];field.setValue(1000);task.values[field]=1000
                elif kind=='Thicken':task.modes['Subtract'].setChecked(True);task.links={}
                elif kind=='Boolean':task.links={}
                elif kind=='Trim & Slice':task.form.offset.setValue(1000)
                else:task.form.steps[0].reference.setCurrentIndex(3);task.form.steps[0].ref=None
                task.render();self.settle();self.assertFalse(task.valid);self.assertGreater(task.backend.input_count,0)
                self.assertFalse(task.controller.apply());self.assertEqual(len(self.doc.Objects),count)
                self.assertIsNone(task.result_shape);self.assertFalse(task.showing_result)

    def test_formulas_flush_units_and_lock_handles(self):
        for kind in ('Fillet','Thicken','Boolean','Trim & Slice','Mirror','Linear pattern','Polar pattern'):
            with self.subTest(kind=kind):
                task=self.open(kind);field=next(iter(task.dimension_fields.entries.values()))[0];editor=task.editors[field]
                editor.formula.setPlainText('1 +');editor.changed();self.assertFalse(task.controller.apply());self.assertTrue(task.has_inputs())
                value='45 deg' if kind=='Polar pattern' else '.1 in'
                editor.formula.setPlainText(value);self.assertTrue(editor.commit());task.render()
                self.assertAlmostEqual(field.value(),45 if kind=='Polar pattern' else 2.54)
                editor.formula.setPlainText('2 * '+value);editor.changed();self.assertFalse(task.handle_editable(field))

    def test_all_edges_clear_and_shift_selection(self):
        from freecad_plus.selection_list import pick_intent
        task=self.open('Fillet');task.all_edges.setChecked(True);task.refs=[];task.refresh_fields();task.render()
        self.assertTrue(task.has_inputs());self.assertTrue(task.valid);self.assertEqual(task.backend.input_count,len(self.base.Shape.Edges))
        task.pickers['profile'].clear_button.click();self.assertFalse(task.links);self.assertFalse(task.all_edges.isChecked())
        task=self.open('Mirror');step=task.form.steps[0];step.reference.setCurrentIndex(3);task.activate_picker(step)
        with pick_intent(False):task.addSelection(self.doc.Name,self.base.Name,'Face1')
        self.assertIsNotNone(step.ref);task.activate_picker(step)
        with pick_intent(True):task.addSelection(self.doc.Name,self.base.Name,'Face2')
        self.assertIsNotNone(step.ref)
        with pick_intent(True):task.addSelection(self.doc.Name,self.base.Name,'Face1')
        self.assertIsNone(step.ref)

    def test_all_edges_after_apply_is_a_pending_operation(self):
        task=self.open('Fillet')
        self.assertTrue(task.controller.apply(),str(task.controller.issues))
        task.activate_picker('profile')
        task.addSelection(self.doc.Name,self.tool.Name,'')
        task.all_edges.setChecked(True)
        task.render()
        self.assertTrue(task.valid,str(task.preview_controller.error))
        self.assertFalse(task.refs)
        self.assertTrue(task.has_pending())
        before=len(self.doc.Objects)
        self.assertTrue(task.accept(),str(task.controller.issues))
        self.assertGreater(len(self.doc.Objects),before)

    def test_native_observer_recovery_is_nested_and_balanced(self):
        from unittest.mock import patch
        from freecad_plus import feature_visibility
        task=self.open('Fillet');session=feature_visibility._active
        with patch.object(App,'addDocumentObserver',wraps=App.addDocumentObserver) as app_add, \
             patch.object(App,'removeDocumentObserver',wraps=App.removeDocumentObserver) as app_remove, \
             patch.object(Gui,'addDocumentObserver',wraps=Gui.addDocumentObserver) as gui_add, \
             patch.object(Gui,'removeDocumentObserver',wraps=Gui.removeDocumentObserver) as gui_remove:
            with self.assertRaisesRegex(ValueError,'Injected'):
                with task.native_evaluation():
                    with task.native_evaluation():raise ValueError('Injected preview recovery failure')
            for call in (app_add,app_remove,gui_add,gui_remove):call.assert_called_once_with(session)
        task.render();self.assertTrue(task.valid)
        feature_visibility.toggle(self.owner,((self.sheet,),),True)
        self.assertTrue(task.controller.apply(),str(task.controller.issues))
        self.assertTrue(feature_visibility.read(task.result,self.owner)[self.sheet])

    def test_trim_both_boolean_keep_and_pattern_order(self):
        task=self.open('Trim & Slice');task.form.keep_both.setChecked(True);task.render();self.assertTrue(task.valid)
        self.assertAlmostEqual(task.result_shape.Volume,self.base.Shape.Volume);self.assertEqual(len(task.names.keys),2)
        self.assertTrue(task.controller.apply(),str(task.controller.issues))
        task=self.open('Boolean');task.keep.setChecked(True);task.render();self.assertEqual(len(task.extra_result_shapes()),1)
        self.assertTrue(task.controller.apply(),str(task.controller.issues))
        task=self.open('Multi-transform');task.form.order.setCurrentRow(1);task.form.move_step(-1);task.render()
        self.assertEqual(task.settings()[0]['kind'],'Linear pattern');self.assertAlmostEqual(task.result_shape.Volume,self.expected(task).Volume)
        task.form.remove_step();task.render();self.assertEqual(len(task.dimension_fields.entries),1)

    def test_handles_write_drafts_only(self):
        for kind in ('Fillet','Thicken','Trim & Slice','Mirror','Linear pattern'):
            with self.subTest(kind=kind):
                task=self.open(kind);self.assertTrue(task.backend.handles);count=len(self.doc.Objects)
                handle=task.backend.handles[0];before=handle.binding.read();handle.start();handle.dragger.translation=(.2,0,0);handle.move();handle.finish()
                self.assertAlmostEqual(handle.binding.read(),before+.2/handle.scale);self.assertEqual(len(self.doc.Objects),count)

    def test_edit_cancel_identity_and_persistence(self):
        for kind in self.kinds:
            with self.subTest(kind=kind):
                task=self.open(kind);self.assertTrue(task.accept(),str(task.controller.issues))
                feature=task.results[0] if hasattr(task,'results') else task.result
                if isinstance(feature,(tuple,list)):feature=feature[0]
                identity=feature.ID;volume=feature.Shape.Volume;name=feature.Name
                task=self.task=self.module.show(feature=feature);task.render();self.assertTrue(task.valid,str(task.preview_controller.error))
                task.names.field.setText('Discarded');task.reject();self.assertNotEqual(feature.Label,'Discarded')
                task=self.task=self.module.show(feature=feature);task.render();task.names.field.setText('Edited '+kind)
                self.assertTrue(task.accept(),str(task.controller.issues));self.assertEqual(feature.ID,identity)
                with tempfile.TemporaryDirectory() as folder:
                    path=os.path.join(folder,'Secondary.cadprt');self.doc.saveAs(path);App.closeDocument(self.doc.Name)
                    restored=App.openDocument(path);self.docs.append(restored.Name);restored.recompute()
                    output=restored.getObject(name);self.assertTrue(output.Shape.isValid());self.assertAlmostEqual(output.Shape.Volume,volume)
                    self.assertEqual(output.Label,'Edited '+kind);App.closeDocument(restored.Name)

    def test_document_close_releases_preview(self):
        for kind in self.kinds:
            with self.subTest(kind=kind):
                task=self.open(kind);App.closeDocument(self.doc.Name);self.settle()
                self.assertTrue(task.closed);self.assertFalse(task.backend.handles);self.assertIsNone(task.backend.geometry)

    def test_failed_save_retains_highlight_and_reset_retry_never_recommits(self):
        from unittest.mock import patch
        for kind in ('Trim & Slice','Mirror','Boolean'):
            with self.subTest(kind=kind):
                task=self.open(kind);before=len(self.doc.Objects)
                task.names.field.setText(self.base.Label)
                self.assertFalse(task.controller.apply());self.assertEqual(len(self.doc.Objects),before)
                self.assertTrue(task.has_inputs());self.assertGreater(task.backend.input_count,0)
        task=self.open('Trim & Slice')
        with patch.object(task,'reset_model',side_effect=RuntimeError('Injected reset failure')):
            self.assertFalse(task.controller.apply());self.assertTrue(task.controller.needs_reset)
        count=len(self.doc.Objects);self.assertTrue(task.controller.done(),str(task.controller.issues))
        self.assertEqual(len(self.doc.Objects),count)
