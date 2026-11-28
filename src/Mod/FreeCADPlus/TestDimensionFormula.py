# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shared formulas in real task fields and the native Properties delegate."""
import json,os,unittest
from pathlib import Path
import FreeCAD as App,FreeCADGui as Gui,Part
from PySide6 import QtCore,QtGui,QtWidgets,QtTest
from freecad_plus import document,editing,variables,quantity_fields,dimension_formula,dimension_actions


class TestDimensionFormula(unittest.TestCase):
    def setUp(self):
        self.before=set(App.listDocuments());self.doc=document.new_document('DimensionFormulas');self.owner=document.validate(self.doc).Definitions[0]
        editing.edit((document.validate(self.doc).Group[0],));self.widgets=[]
        draft=variables.Draft(self.doc,self.owner);self.pitch=draft.add('Pitch','0.5 in');draft.add('Copies','2');draft.add('Tilt','15 deg');draft.apply()
        self.box=self.owner.newObject('Part::Box','Box');self.box.Length=2;self.doc.recompute()
    def tearDown(self):
        from freecad_plus import variable_task,measurement_task,transform_task
        if variable_task._popup:variable_task._popup.close()
        if measurement_task._popup:measurement_task._popup.reject()
        if transform_task._active:transform_task._active.reject()
        if Gui.Control.activeDialog():Gui.Control.closeDialog()
        for editor in list(dimension_formula._property_editors.values()):editor.close_cell(True)
        Gui.Selection.clearSelection()
        for widget in self.widgets:widget.close()
        QtTest.QTest.qWait(30)
        for name in set(App.listDocuments())-self.before:App.closeDocument(name)
        QtTest.QTest.qWait(30)
    def field(self,unit='mm'):
        dialog=QtWidgets.QDialog();layout=QtWidgets.QFormLayout(dialog);field=quantity_fields.QuantityNumber();field.setSuffix(unit);field.setRange(-1e6,1e6);field.setValue(1);layout.addRow('Dimension',field)
        button=QtWidgets.QPushButton('Apply');layout.addRow(button);self.widgets.append(dialog);dialog.show();dimension_actions.attach(field);QtTest.QTest.qWait(25)
        return field,field._formula_controller,button
    def formula(self,editor,text):
        editor.fx.setChecked(True);editor.formula.setPlainText(text);QtTest.QTest.qWait(10)
    def test_task_formula_completion_units_invalid_and_reset(self):
        field,e,apply=self.field();field.setSuffix('in');self.formula(e,'Pitch * Copies + 2 mm')
        self.assertTrue(e.valid,e.status.text());self.assertAlmostEqual(field.value(),27.4);self.assertTrue(apply.isEnabled());self.assertIn('in',e.result.text())
        e.formula.setPlainText('Pit');cursor=e.formula.textCursor();cursor.movePosition(QtGui.QTextCursor.End);e.formula.setTextCursor(cursor);e.formula.suggest();QtTest.QTest.keyClick(e.formula,QtCore.Qt.Key_Tab);self.assertEqual(e.formula.toPlainText(),'Pitch')
        e.formula.setPlainText('Tilt');self.assertFalse(e.valid);self.assertFalse(apply.isEnabled())
        with self.assertRaises(ValueError):quantity_fields.units({'Length':field})
        e.formula.setPlainText('Pitch');self.assertTrue(apply.isEnabled())
        e.formula.setPlainText('Tilt');self.assertFalse(apply.isEnabled())
        field.setValue(5);self.assertFalse(getattr(field,'_quantity_reference',None));self.assertNotIn('Tilt',e.formula.toPlainText())
        self.assertTrue(apply.isEnabled())
    def test_native_expression_save_rename_reopen_and_undo(self):
        field,e,_=self.field();field.setSuffix('in');self.formula(e,'Pitch * Copies + 2 mm')
        self.doc.openTransaction('Dimension');quantity_fields.save(self.box,quantity_fields.units({'Length':field}));self.doc.recompute();self.doc.commitTransaction()
        self.assertAlmostEqual(self.box.Length.Value,27.4);self.assertIn('V_',dict(self.box.ExpressionEngine)['Length'])
        self.doc.undo();self.assertAlmostEqual(self.box.Length.Value,2);self.doc.redo()
        d=variables.Draft(self.doc,self.owner);d.rename(self.pitch['id'],'PinPitch');d.apply();self.doc.recompute()
        quantity_fields.restore(self.box,{'Length':field});self.assertIn('PinPitch',e.formula.toPlainText());self.assertEqual(field._unit,'in')
        path=Path(os.environ['PLUS_TEST_DIR'])/'dimension-formulas.cadprt';document.save_document(self.doc,path);name=self.box.Name;App.closeDocument(self.doc.Name)
        self.doc=document.open_document(path);self.box=self.doc.getObject(name);self.assertAlmostEqual(self.box.Length.Value,27.4);self.assertIn('V_',dict(self.box.ExpressionEngine)['Length'])
    def test_pattern_recipe_formula_updates_and_reopens(self):
        from freecad_plus import transform_task
        task=transform_task.show('Linear pattern');task.addSelection(self.doc.Name,self.box.Name,'');QtTest.QTest.qWait(40)
        field=task.form.steps[0].value;dimension_actions.attach(field);e=field._formula_controller;self.formula(e,'Pitch * Copies')
        task.form.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'task-inline-formula.png'))
        self.assertTrue(task.apply(),task.form.status.text());feature=task.results[0];task.reject();before=feature.Shape.BoundBox.XLength
        var=self.doc.getObject(self.pitch['object']);setattr(var,self.pitch['property'],25.4);self.doc.recompute();self.assertGreater(feature.Shape.BoundBox.XLength,before)
        task=transform_task.show(feature=feature);QtTest.QTest.qWait(30);field=task.form.steps[0].value;dimension_actions.attach(field)
        self.assertIn('Pitch',field._formula_controller.formula.toPlainText());task.reject()
    def test_angle_formula_and_scalar_exclusion(self):
        field,e,_=self.field('deg');self.formula(e,'Tilt * Copies');self.assertTrue(e.valid,e.status.text());self.assertAlmostEqual(field.value(),30)
        scalar=QtWidgets.QDoubleSpinBox();self.assertFalse(hasattr(scalar,'_formula_controller'))
    def test_pending_popup_variables_materialize_with_formula_only_on_apply(self):
        from freecad_plus import variable_task
        field,e,_=self.field();popup=variable_task.Popup(field);self.widgets.append(popup)
        row=popup.draft.add('Clearance','0.25 in','Edge gap');popup.form.grid.fill();popup.form.grid.selectRow(len(popup.draft.rows)-1);popup.use()
        self.assertTrue(e.valid,e.status.text());self.assertAlmostEqual(field.value(),6.35);self.assertNotIn('Clearance',[r['name'] for r in variables.rows(self.doc)])
        e.formula.setPlainText('Pitch + Clearance');self.doc.openTransaction('Formula with variable');quantity_fields.save(self.box,quantity_fields.units({'Length':field}));self.doc.recompute();self.doc.commitTransaction()
        self.assertAlmostEqual(self.box.Length.Value,19.05);self.doc.undo();self.assertNotIn('Clearance',[r['name'] for r in variables.rows(self.doc)])
    def test_popup_rename_updates_other_inline_fields(self):
        from freecad_plus import variable_task
        field,e,_=self.field();other=quantity_fields.QuantityNumber();other.setRange(0,1e6);e.window().layout().addRow('Other',other);other.show();dimension_actions.attach(other)
        self.formula(e,'Pitch * Copies');self.formula(other._formula_controller,'Pitch')
        popup=variable_task.Popup(other);self.widgets.append(popup);popup.draft.rename(self.pitch['id'],'PinPitch');popup.form.grid.fill();popup.form.grid.selectRow(0)
        other._formula_controller.formula.selectAll();popup.use()
        self.assertIn('PinPitch',e.formula.toPlainText());self.assertTrue(e.valid,e.status.text());self.assertAlmostEqual(field.value(),25.4)
    def test_popup_swapped_names_keep_both_field_identities(self):
        from freecad_plus import variable_task
        field,e,_=self.field();other=quantity_fields.QuantityNumber();other.setRange(0,1e6);e.window().layout().addRow('Other',other);other.show();dimension_actions.attach(other)
        self.formula(e,'Pitch * Copies');self.formula(other._formula_controller,'Pitch')
        original=field._quantity_reference['expression'];popup=variable_task.Popup(other);self.widgets.append(popup)
        copies=next(r for r in popup.draft.rows if r['name']=='Copies')
        popup.draft.rename(self.pitch['id'],'Temporary');popup.draft.rename(copies['id'],'Pitch');popup.draft.rename(self.pitch['id'],'Copies')
        popup.form.grid.fill();popup.form.grid.selectRow(0);other._formula_controller.formula.selectAll();popup.use()
        self.assertEqual(e.formula.toPlainText(),'Copies * Pitch');self.assertEqual(field._quantity_reference['expression'],original)
        self.assertTrue(e.valid,e.status.text());self.assertAlmostEqual(field.value(),25.4)
    def test_move_component_input_accepts_formula_without_changing_move_semantics(self):
        from TestMoveWorkflow import TestMoveWorkflow
        fixture=TestMoveWorkflow();fixture.setUp()
        try:
            draft=variables.Draft(fixture.doc,fixture.parent);row=draft.add('Travel','0.5 in')
            task=fixture.task(fixture.first);dimension_actions.scan();e=task.distance._formula_controller;e.use_variable(draft,row);self.formula(e,'Travel * 2');self.assertTrue(e.valid,e.status.text())
            self.assertFalse(variables.rows(fixture.doc))
            self.assertTrue(e.commit(),e.status.text());task.apply();self.assertAlmostEqual(fixture.first.LinkPlacement.Base.Length,25.4)
            self.assertEqual(variables.rows(fixture.doc)[0]['name'],'Travel');fixture.doc.undo();self.assertFalse(variables.rows(fixture.doc))
        finally:fixture.tearDown()
    def test_bound_native_formula_button_uses_inline_editor(self):
        view,index,e=self.property_cell();icon=next(w for w in e.field.findChildren(QtWidgets.QLabel) if w.inherits('ExpressionLabel'))
        QtTest.QTest.mouseClick(icon,QtCore.Qt.LeftButton)
        self.assertTrue(e.fx.isChecked());self.assertFalse(any(w.isVisible() and 'ExpressionInput' in w.metaObject().className() for w in QtWidgets.QApplication.topLevelWidgets()));e.close_cell(True)
    def test_modal_dimension_releases_viewer_for_measurement_and_restores_cancel(self):
        from freecad_plus import measurement_task
        field,e,_=self.field();dialog=e.window();dialog.hide();dialog.setModal(True);dialog.show();before=field.value()
        e.open_measure();self.assertEqual(dialog.windowModality(),QtCore.Qt.NonModal);self.assertFalse(dialog.isEnabled())
        measurement_task._popup.reject();self.assertEqual(dialog.windowModality(),QtCore.Qt.ApplicationModal);self.assertTrue(dialog.isEnabled());self.assertEqual(field.value(),before)
    def property_cell(self,name='Length'):
        Gui.Selection.clearSelection();QtTest.QTest.qWait(100);Gui.Selection.addSelection(self.box);QtTest.QTest.qWait(250)
        def find(model,parent=QtCore.QModelIndex()):
            for row in range(model.rowCount(parent)):
                idx=model.index(row,0,parent)
                if str(idx.data()).replace(' ','')==name:return model.index(row,1,parent)
                found=find(model,idx)
                if found.isValid():return found
            return QtCore.QModelIndex()
        for view in Gui.getMainWindow().findChildren(QtWidgets.QTreeView):
            if not view.inherits('Gui::PropertyEditor::PropertyEditor'):continue
            index=find(view.model())
            if not index.isValid():continue
            view.expandAll();view.scrollTo(index,QtWidgets.QAbstractItemView.PositionAtCenter);QtTest.QTest.qWait(30);QtTest.QTest.mouseClick(view.viewport(),QtCore.Qt.LeftButton,QtCore.Qt.NoModifier,view.visualRect(index).center());QtTest.QTest.qWait(50)
            editor=view.findChild(QtWidgets.QWidget,'PlusInlineDimension')
            if not editor:
                view.openPersistentEditor(index);QtTest.QTest.qWait(30);editor=view.findChild(QtWidgets.QWidget,'PlusInlineDimension')
            if editor:return view,index,editor
        self.fail('No inline Properties editor for '+name+'; '+str([(w.objectName(),w.property('quantityBindingProperty'),w.property('unit')) for w in Gui.getMainWindow().findChildren(QtWidgets.QWidget) if w.inherits('Gui::QuantitySpinBox')]))
    def test_real_properties_enter_escape_reopen_and_height(self):
        view,index,e=self.property_cell();self.assertIsInstance(e,dimension_formula.Editor)
        self.formula(e,'Pitch * Copies + 2 mm');self.assertTrue(e.valid,e.status.text());QtTest.QTest.qWait(40)
        self.assertGreater(view.visualRect(index).height(),70);view.scrollTo(index,QtWidgets.QAbstractItemView.PositionAtCenter);QtTest.QTest.qWait(80)
        view.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'properties-inline-formula.png'));e.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'property-editor.png'))
        QtTest.QTest.keyClick(e.formula,QtCore.Qt.Key_Return);QtTest.QTest.qWait(60);self.assertAlmostEqual(self.box.Length.Value,27.4)
        view,index,e=self.property_cell();self.assertIn('Pitch',e.formula.toPlainText())
        self.formula(e,'Pitch * 3');QtTest.QTest.keyClick(e.formula,QtCore.Qt.Key_Escape);QtTest.QTest.qWait(40);self.assertAlmostEqual(self.box.Length.Value,27.4)
        self.doc.undo();self.assertAlmostEqual(self.box.Length.Value,2)
    def test_properties_formula_to_literal_and_invalid_close(self):
        view,index,e=self.property_cell();self.formula(e,'Pitch * 2');QtTest.QTest.keyClick(e.formula,QtCore.Qt.Key_Return);QtTest.QTest.qWait(30)
        view,index,e=self.property_cell();e.fx.setChecked(False);e.formula.setPlainText('2 in');QtTest.QTest.keyClick(e.formula,QtCore.Qt.Key_Return);QtTest.QTest.qWait(30)
        self.assertAlmostEqual(self.box.Length.Value,50.8);self.assertIn('Length',dict(self.box.ExpressionEngine))
        view,index,e=self.property_cell();self.formula(e,'Tilt');self.assertFalse(e.close_property());self.assertAlmostEqual(self.box.Length.Value,50.8);e.close_cell(True)
    def test_properties_placement_angle(self):
        view,index,e=self.property_cell('Angle');self.formula(e,'Tilt * Copies');self.assertTrue(e.valid,e.status.text())
        QtTest.QTest.keyClick(e.formula,QtCore.Qt.Key_Return);QtTest.QTest.qWait(30)
        self.assertAlmostEqual(self.box.Placement.Rotation.Angle,3.141592653589793/6)
    def test_bound_native_task_formula_cancel(self):
        dialog=QtWidgets.QDialog();layout=QtWidgets.QVBoxLayout(dialog);field=Gui.UiLoader().createWidget('Gui::QuantitySpinBox');layout.addWidget(field);self.widgets.append(dialog)
        Gui.ExpressionBinding(field).bind(self.box,'Length');field.setProperty('unit','mm');field.setProperty('rawValue',2);dialog.show();dimension_actions.attach(field)
        self.doc.openTransaction('Native task');e=field._formula_controller;self.formula(e,'Pitch * 2');self.assertTrue(e.commit(),e.status.text());self.assertAlmostEqual(self.box.Length.Value,25.4)
        self.doc.abortTransaction();self.assertAlmostEqual(self.box.Length.Value,2)
    def test_unbound_native_dimension_dialog_and_empty_document(self):
        empty=App.newDocument('EmptyDimensions');dialog=QtWidgets.QDialog();layout=QtWidgets.QVBoxLayout(dialog);field=Gui.UiLoader().createWidget('Gui::QuantitySpinBox');field.setProperty('unit','mm');layout.addWidget(field);self.widgets.append(dialog)
        dialog.show();dimension_actions.attach(field);e=field._formula_controller;self.formula(e,'1 in + 2 mm');self.assertTrue(e.valid,e.status.text());self.assertAlmostEqual(field.property('rawValue'),27.4)
        obj=empty.addObject('Part::Box','NewBox');quantity_fields.save(obj,quantity_fields.native_units({'Length':field}));empty.recompute();self.assertAlmostEqual(obj.Length.Value,27.4)

    def test_compact_arithmetic_and_fx_are_one_persisted_expression(self):
        field,e,_=self.field('in');e.formula.setPlainText('2 * 2.5')
        self.assertFalse(e.fx.isChecked());self.assertTrue(e.valid,e.status.text());self.assertAlmostEqual(field.value(),127)
        ref=dict(field._quantity_reference);e.fx.setChecked(True);expanded=e.formula.height();e.fx.setChecked(False)
        self.assertLess(e.formula.height(),expanded);self.assertEqual(field._quantity_reference,ref);self.assertEqual(e.formula.toPlainText(),'2 * 2.5')
        quantity_fields.save(self.box,quantity_fields.units({'Length':field}));self.doc.recompute()
        self.assertAlmostEqual(self.box.Length.Value,127);self.assertIn('*',dict(self.box.ExpressionEngine)['Length'])
        path=Path(os.environ['PLUS_TEST_DIR'])/'compact-expression.cadprt';name=self.box.Name;document.save_document(self.doc,path);App.closeDocument(self.doc.Name)
        self.doc=document.open_document(path);self.box=self.doc.getObject(name);quantity_fields.restore(self.box,{'Length':field})
        self.assertEqual(field._unit,'in');self.assertEqual(e.formula.toPlainText(),'2 * 2.5');self.assertAlmostEqual(field.value(),127)

    def test_compact_mixed_units_whitespace_and_precise_literals(self):
        field,e,_=self.field()
        for text,value,unit in [('2mm + .1in',4.54,'mm'),('2 * 2.5 mm',5,'mm'),('1.123456789in',28.5358024406,'in'),('2',50.8,'in')]:
            e.formula.setPlainText(text);self.assertTrue(e.valid,e.status.text());self.assertAlmostEqual(field.value(),value);self.assertEqual(field._unit,unit)
            quantity_fields.save(self.box,quantity_fields.units({'Length':field}));quantity_fields.restore(self.box,{'Length':field})
            self.assertEqual(e.formula.toPlainText(),text)

    def test_properties_compact_bare_value_and_formula_reopen(self):
        view,index,e=self.property_cell();e.formula.setPlainText('1in');QtTest.QTest.keyClick(e.formula,QtCore.Qt.Key_Return);QtTest.QTest.qWait(40)
        view,index,e=self.property_cell();self.assertEqual(e.formula.toPlainText(),'1in');self.assertEqual(e.unit(),'in')
        e.formula.setPlainText('2 * 2.5');QtTest.QTest.keyClick(e.formula,QtCore.Qt.Key_Return);QtTest.QTest.qWait(40)
        self.assertAlmostEqual(self.box.Length.Value,127)
        view,index,e=self.property_cell();self.assertEqual(e.formula.toPlainText(),'2 * 2.5');self.assertFalse(e.fx.isChecked())
        QtTest.QTest.qWait(60);self.assertGreaterEqual(e.height(),e.property('PlusEditorHeight'))
        e.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'property-compact-expression.png'));e.fx.setChecked(True);QtTest.QTest.qWait(60)
        e.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'property-expanded-expression.png'));e.close_cell(True)

    def test_compact_angle_and_invalid_collapse(self):
        field,e,apply=self.field('deg');e.formula.setPlainText('15 * 2');self.assertAlmostEqual(field.value(),30)
        e.formula.setPlainText('2 mm');e.fx.setChecked(True);e.fx.setChecked(False)
        self.assertFalse(e.valid);self.assertFalse(apply.isEnabled());self.assertEqual(e.formula.toPlainText(),'2 mm')

    def test_initial_native_value_keeps_precision_without_edit(self):
        self.box.Length=28.4866471234567;self.doc.recompute();view,index,e=self.property_cell()
        self.assertAlmostEqual(e.field.property('rawValue'),28.4866471234567,12);e.close_cell()
        self.assertAlmostEqual(self.box.Length.Value,28.4866471234567,12)

    def test_rename_refreshes_open_properties_and_other_windows_by_identity(self):
        field,other,_=self.field();self.formula(other,'Pitch * Copies + 2 mm')
        quantity_fields.save(self.box,quantity_fields.units({'Length':field}));self.doc.recompute()
        view,index,editor=self.property_cell();self.formula(editor,'Pitch * Copies + 2 mm')
        before=other.field.value();native=dict(self.box.ExpressionEngine)['Length'];identity=self.pitch['id'];prop=self.pitch['property']
        self.doc.openTransaction('Rename variable');draft=variables.Draft(self.doc,self.owner);draft.rename(identity,'PinPitch');draft.apply();self.doc.commitTransaction();QtTest.QTest.qWait(60)
        self.assertEqual(other.formula.toPlainText(),'PinPitch * Copies + 2 mm')
        self.assertEqual(editor.formula.toPlainText(),'PinPitch * Copies + 2 mm')
        self.assertIn('PinPitch',str(index.data()));self.assertNotIn(prop,str(index.data()))
        view.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'properties-variable-renamed.png'))
        editor.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'variable-renamed-editor.png'))
        self.assertEqual(dict(self.box.ExpressionEngine)['Length'],native);self.assertAlmostEqual(self.box.Length.Value,before)
        self.assertEqual(variables.identity(self.doc.getObject(self.pitch['object']),prop),identity)
        self.doc.undo();QtTest.QTest.qWait(60);self.assertIn('Pitch *',other.formula.toPlainText());self.assertNotIn('PinPitch',other.formula.toPlainText())
        self.doc.redo();QtTest.QTest.qWait(60);self.assertIn('PinPitch',other.formula.toPlainText());editor.close_cell(True)

    def test_reusing_old_name_does_not_retarget_an_open_formula(self):
        field,editor,_=self.field();self.formula(editor,'Pitch * 2')
        original=field._quantity_reference['expression'];draft=variables.Draft(self.doc,self.owner)
        draft.rename(self.pitch['id'],'OriginalPitch');draft.add('Pitch','8 in');draft.apply()
        editor.prepare()  # Also safe before the queued repaint runs.
        self.assertEqual(editor.formula.toPlainText(),'OriginalPitch * 2')
        self.assertEqual(field._quantity_reference['expression'],original);self.assertAlmostEqual(field.value(),25.4)

    def test_pending_variable_draft_rebases_a_committed_rename_only(self):
        field,editor,_=self.field();draft=variables.Draft(self.doc,self.owner);row=draft.add('Gap','1 mm')
        editor.use_variable(draft,row);editor.formula.setPlainText('Pitch + Gap')
        rename=variables.Draft(self.doc,self.owner);rename.rename(self.pitch['id'],'PinPitch');rename.apply();QtTest.QTest.qWait(40)
        self.assertEqual(editor.formula.toPlainText(),'PinPitch + Gap');self.assertAlmostEqual(field.value(),13.7)
        quantity_fields.save(self.box,quantity_fields.units({'Length':field}));self.doc.recompute()
        self.assertAlmostEqual(self.box.Length.Value,13.7);self.assertEqual(variables.rows(self.doc)[0]['name'],'PinPitch')
