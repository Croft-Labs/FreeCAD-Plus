# SPDX-License-Identifier: LGPL-2.1-or-later
"""Dimension drafts stay quiet; validation and acceptance remain strict."""
import os,unittest
from pathlib import Path
import FreeCAD as App,FreeCADGui as Gui
from PySide6 import QtCore,QtGui,QtWidgets,QtTest
from freecad_plus import dimension_actions
from TestDimensionFormula import TestDimensionFormula
from TestVariables import TestVariables

def settle():QtTest.QTest.qWait(80)
def focus(field):
    field.window().show();field.window().raise_();field.window().activateWindow()
    QtWidgets.QApplication.setActiveWindow(field.window());field.setFocus();settle()

class TestDimensionErrors(unittest.TestCase):
    setUp=TestDimensionFormula.setUp
    tearDown=TestDimensionFormula.tearDown
    field=TestDimensionFormula.field
    property_cell=TestDimensionFormula.property_cell

    def test_task_draft_errors_wait_for_focus_exit(self):
        field,e,apply=self.field();focus(e.formula);self.assertTrue(e.formula.hasFocus())
        for text in ('-', '1 +', 'Tilt', '1 / 0'):
            e.formula.setPlainText(text);settle()
            self.assertFalse(e.valid);self.assertFalse(apply.isEnabled());self.assertTrue(e.status.isHidden())
            self.assertTrue(getattr(field,'_formula_error',None));self.assertAlmostEqual(self.box.Length.Value,2)
        e.fx.setFocus();settle();self.assertTrue(e.status.isVisible());self.assertTrue(e.status.error)
        self.assertEqual(e.status.text(),field._formula_error)

    def test_correcting_before_blur_discards_pending_error(self):
        field,e,apply=self.field();focus(e.formula);e.formula.setPlainText('1 +');settle()
        self.assertTrue(e.status.isHidden());e.formula.setPlainText('1.123456789 mm');settle()
        e.fx.setFocus();settle();self.assertTrue(e.status.isHidden());self.assertTrue(e.valid)
        self.assertTrue(apply.isEnabled());self.assertAlmostEqual(field.value(),1.123456789,places=9)

    def test_reentry_hides_old_error_and_confirmation_still_validates(self):
        field,e,apply=self.field();focus(e.formula);e.formula.setPlainText('Tilt');e.fx.setFocus();settle()
        self.assertTrue(e.status.isVisible());focus(e.formula);self.assertTrue(e.status.isHidden())
        QtTest.QTest.keyClick(e.formula,QtCore.Qt.Key_Return);settle()
        self.assertTrue(e.status.isVisible());self.assertFalse(e.valid);self.assertFalse(apply.isEnabled())
        e.formula.setPlainText('2 in');settle();self.assertTrue(e.status.isHidden())
        self.assertTrue(e.commit());self.assertAlmostEqual(field.value(),50.8)

    def test_background_validation_does_not_reveal_focused_draft(self):
        field,e,_=self.field();focus(e.formula);e.formula.setPlainText('Pitch *');settle()
        e.changed(mark_dirty=False)
        with self.assertRaises(ValueError):e.prepare()
        settle();self.assertTrue(e.formula.hasFocus());self.assertTrue(e.status.isHidden())
        e.fx.setFocus();settle();self.assertTrue(e.status.isVisible())

    def test_completion_popup_is_part_of_active_edit(self):
        field,e,_=self.field();focus(e.formula);e.formula.setPlainText('Pit');e.formula.moveCursor(QtGui.QTextCursor.End)
        e.formula.suggest();settle();self.assertTrue(e.formula.completer.popup().isVisible())
        self.assertTrue(e.status.isHidden())
        QtTest.QTest.keyClick(e.formula,QtCore.Qt.Key_Tab);settle()
        self.assertEqual(e.formula.toPlainText(),'Pitch');self.assertTrue(e.valid);self.assertTrue(e.status.isHidden())

    def test_native_bound_field_does_not_apply_invalid_draft(self):
        dialog=QtWidgets.QDialog();layout=QtWidgets.QVBoxLayout(dialog)
        field=Gui.UiLoader().createWidget('Gui::QuantitySpinBox');layout.addWidget(field);self.widgets.append(dialog)
        Gui.ExpressionBinding(field).bind(self.box,'Length');field.setProperty('unit','mm');field.setProperty('rawValue',2)
        dialog.show();dimension_actions.attach(field);e=field._formula_controller;focus(e.formula)
        e.formula.setPlainText('Tilt');settle();self.assertTrue(e.status.isHidden());self.assertAlmostEqual(self.box.Length.Value,2)
        e.fx.setFocus();settle();self.assertTrue(e.status.isVisible());self.assertFalse(e.commit())
        self.assertAlmostEqual(self.box.Length.Value,2)

    def test_property_cell_retains_invalid_text_and_cancel(self):
        view,index,e=self.property_cell();focus(e.formula);e.formula.setPlainText('Pitch +');settle()
        self.assertTrue(e.status.isHidden());e.fx.setFocus();settle()
        self.assertTrue(e.status.isVisible());self.assertEqual(e.formula.toPlainText(),'Pitch +')
        self.assertFalse(e.close_property());self.assertAlmostEqual(self.box.Length.Value,2)
        e.close_cell(True);settle();self.assertAlmostEqual(self.box.Length.Value,2)

    def test_unfocused_errors_still_appear_and_queued_close_is_safe(self):
        field,e,_=self.field();e.fx.setFocus();settle();e.formula.setPlainText('Tilt');settle()
        self.assertTrue(e.status.isVisible());focus(e.formula);self.assertTrue(e.status.isHidden())
        e.fx.setFocus();e.window().close();settle()

class TestSketchDimensionErrors(unittest.TestCase):
    setUp=TestVariables.setUp
    tearDown=TestVariables.tearDown
    sketch=TestVariables.sketch
    editor=TestVariables.editor

    def test_sketch_error_waits_for_blur_and_recovers(self):
        sketch=self.sketch();e=self.editor(sketch);focus(e.formula);value=sketch.getDatum(0).Value
        e.formula.setPlainText('1 +');settle();self.assertFalse(e.ok.isEnabled());self.assertTrue(e.status.isHidden())
        self.assertAlmostEqual(sketch.getDatum(0).Value,value)
        e.publish_toggle.setFocus();settle();self.assertTrue(e.status.isVisible());self.assertTrue(e.status.error)
        focus(e.formula);self.assertTrue(e.status.isHidden());e.formula.setPlainText('12.3456789 mm');settle()
        self.assertTrue(e.ok.isEnabled());self.assertFalse(e.status.error);e.publish_toggle.setFocus();settle()
        self.assertFalse(e.status.error);e.dialog.reject();self.assertAlmostEqual(sketch.getDatum(0).Value,value)

    def test_sketch_enter_reports_error_without_accepting(self):
        sketch=self.sketch();e=self.editor(sketch);focus(e.formula);e.formula.setPlainText('10 deg');settle()
        self.assertTrue(e.status.isHidden());QtTest.QTest.keyClick(e.formula,QtCore.Qt.Key_Return);settle()
        self.assertTrue(e.dialog.isVisible());self.assertTrue(e.status.isVisible());self.assertTrue(e.status.error)
        self.assertFalse(e.native.property('PlusInlineDatum'));e.dialog.reject()
