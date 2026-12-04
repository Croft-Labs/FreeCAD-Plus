# SPDX-License-Identifier: LGPL-2.1-or-later
"""Parts activation membership, acknowledgement and per-user suppression."""
import unittest
from unittest.mock import patch
import FreeCAD as App, FreeCADGui as Gui
from PySide6 import QtCore, QtWidgets, QtTest
from freecad_plus import assembly, assembly_activation_ui, document, editing, external, hierarchy, panel
from TestComponentPanel import TestComponentPanel, settle


class TestAssemblyActivation(unittest.TestCase):
    rows = TestComponentPanel.rows
    model = TestComponentPanel.model
    click = TestComponentPanel.click
    tearDown = TestComponentPanel.tearDown

    def setUp(self):
        TestComponentPanel.setUp(self)
        self.activation_prefs.SetBool('SuppressAssemblyActivationNotice', False)
        self.widget.activate_assembly(self.parent)

    def active_assembly(self):
        return self.widget._assembly_context(self.widget._current())[0]

    def row(self, part):
        self.widget.refresh()
        return self.model(part).data(0, panel._ROLE)

    def notice(self, action, *, checked=True, close=None, inspect=None):
        seen = []
        timer = QtCore.QTimer()
        def respond():
            dialog = QtWidgets.QApplication.activeModalWidget()
            if not isinstance(dialog, assembly_activation_ui.ActivationNotice):
                return
            timer.stop()
            try:
                self.assertTrue(dialog.checkBox().isChecked())
                self.assertEqual(dialog.standardButtons(), QtWidgets.QMessageBox.Ok)
                dialog.checkBox().setChecked(checked)
                if inspect: inspect(dialog)
                dialog.grab().save(str(self.output/'notice.png'))
                if close == 'escape': QtTest.QTest.keyClick(dialog, QtCore.Qt.Key_Escape)
                elif close == 'window': dialog.close()
                else: dialog.button(QtWidgets.QMessageBox.Ok).click()
                seen.append(True)
            except BaseException as exc:
                seen.append(exc)
                dialog.reject()
        timer.timeout.connect(respond)
        timer.start(30)
        try: action()
        finally: timer.stop()
        self.assertEqual(seen, [True])
        settle()

    def test_double_click_promotes_only_after_acknowledgement_and_suppresses(self):
        before = editing.context_path(self.doc)
        objects = [(o.ID, str(getattr(o, 'Placement', ''))) for o in self.doc.Objects]
        undo = self.doc.UndoCount
        def inspect(dialog):
            self.assertEqual(self.active_assembly(), self.parent)
            self.assertEqual(editing.context_path(self.doc), before)
            self.assertIn(self.unused.Label, dialog.text())
            self.assertIn(self.parent.Label, dialog.text())
        self.notice(lambda: self.click(0, self.model(self.unused), double=True), inspect=inspect)
        self.assertEqual(self.active_assembly(), self.unused)
        self.assertEqual(editing.context_path(self.doc)[0], self.unused)
        self.assertTrue(self.activation_prefs.GetBool('SuppressAssemblyActivationNotice'))
        self.assertEqual(objects, [(o.ID, str(getattr(o, 'Placement', ''))) for o in self.doc.Objects])
        self.assertEqual(undo, self.doc.UndoCount)
        with patch.object(assembly_activation_ui, 'notice', side_effect=AssertionError('Suppressed notice')):
            self.widget.edit_row(self.row(self.parent))
        self.assertEqual(self.active_assembly(), self.parent)

    def test_actual_right_click_activation_and_unchecked_notice_repeats(self):
        self.widget.tabs.setCurrentIndex(0)
        tree = self.widget.trees[0]
        item = self.model(self.unused)
        tree.setCurrentItem(item)
        timer = QtCore.QTimer()
        clicked = []
        def choose():
            menu = QtWidgets.QApplication.activePopupWidget()
            if not isinstance(menu, QtWidgets.QMenu): return
            timer.stop()
            action = next(a for a in menu.actions() if a.text() == 'Edit within assembly')
            clicked.append(action.isEnabled())
            QtTest.QTest.mouseClick(menu, QtCore.Qt.LeftButton, QtCore.Qt.NoModifier,
                                   menu.actionGeometry(action).center())
        timer.timeout.connect(choose); timer.start(30)
        try:
            self.notice(lambda: self.widget._menu(tree, tree.visualItemRect(item).center()), checked=False)
        finally: timer.stop()
        self.assertEqual(clicked, [True])
        self.assertEqual(self.active_assembly(), self.unused)
        self.assertFalse(self.activation_prefs.GetBool('SuppressAssemblyActivationNotice'))
        self.notice(lambda: self.widget.edit_row(self.row(self.parent)), checked=False)
        self.assertEqual(self.active_assembly(), self.parent)

    def test_root_direct_nested_hidden_and_repeated_members_do_not_warn(self):
        leaf = hierarchy.create_definition(self.doc, 'Nested leaf')
        hierarchy.add_instance(self.child, leaf)
        repeated = hierarchy.add_instance(self.parent, self.child)
        repeated.Visibility = False
        self.doc.recompute(); self.widget.refresh()
        with patch.object(assembly_activation_ui, 'notice', side_effect=AssertionError('Member notice')):
            for part in (self.parent, self.child, leaf):
                self.widget.edit_row(self.row(part))
                self.assertEqual(self.active_assembly(), self.parent)
                self.assertEqual(editing.context_path(self.doc)[0], part)
            self.widget.edit_row(self.row(leaf), mode='isolation')
            self.assertEqual(self.active_assembly(), self.parent)

    def test_escape_and_window_close_preserve_context_and_preference(self):
        context = editing.context_path(self.doc)
        metadata = dict(self.doc.Meta)
        for close in ('escape', 'window'):
            self.notice(lambda: self.widget.edit_row(self.row(self.unused)), close=close)
            self.assertEqual(self.active_assembly(), self.parent)
            self.assertEqual(editing.context_path(self.doc), context)
            self.assertEqual(dict(self.doc.Meta), metadata)
            self.assertFalse(self.activation_prefs.GetBool('SuppressAssemblyActivationNotice'))

    def test_failed_edit_pending_task_and_stale_notice_do_not_promote(self):
        context = editing.context_path(self.doc)
        with patch.object(editing, 'edit_unused', side_effect=ValueError('Entry failed')):
            with self.assertRaisesRegex(ValueError, 'Entry failed'):
                self.notice(lambda: self.widget.edit_row(self.row(self.unused)))
        self.assertEqual(self.active_assembly(), self.parent)
        self.assertEqual(editing.context_path(self.doc), context)
        self.assertFalse(self.activation_prefs.GetBool('SuppressAssemblyActivationNotice'))
        self.doc.openTransaction('Pending operation')
        try:
            with patch.object(assembly_activation_ui, 'notice', side_effect=AssertionError('Pending notice')):
                with self.assertRaisesRegex(ValueError, 'Finish'):
                    self.widget.edit_row(self.row(self.unused))
        finally: self.doc.abortTransaction(); App.closeActiveTransaction()
        with self.assertRaisesRegex(ValueError, 'context changed'):
            self.notice(lambda: self.widget.edit_row(self.row(self.unused)),
                        inspect=lambda dialog: self.widget.activate_assembly(self.child))
        self.assertEqual(self.active_assembly(), self.child)
        self.assertEqual(editing.context_path(self.doc), context)
        self.assertFalse(self.activation_prefs.GetBool('SuppressAssemblyActivationNotice'))

    def test_other_file_during_notice_is_not_activated_or_suppressed(self):
        other = document.new_document('Another file')
        App.setActiveDocument(self.doc.Name); settle(); self.widget.refresh()
        with self.assertRaisesRegex(ValueError, 'file tab changed'):
            self.notice(lambda: self.widget.edit_row(self.row(self.unused)),
                        inspect=lambda dialog: App.setActiveDocument(other.Name))
        self.assertEqual(App.ActiveDocument, other)
        self.assertFalse(self.activation_prefs.GetBool('SuppressAssemblyActivationNotice'))
        App.setActiveDocument(self.doc.Name); settle(); self.widget.refresh()
        self.assertEqual(self.active_assembly(), self.parent)

    def test_isolation_and_saved_assembly_bookmark(self):
        self.notice(lambda: self.widget.edit_row(self.row(self.unused), mode='isolation'))
        self.assertEqual(self.active_assembly(), self.unused)
        document.save_document(self.doc, self.output/'Activation.cadprt')
        self.assertEqual(assembly.recalled(self.doc), self.unused)
        name = self.unused.Name
        App.closeDocument(self.doc.Name)
        self.doc = document.open_document(self.output/'Activation.cadprt'); settle()
        self.widget.refresh()
        self.assertEqual(self.active_assembly(), self.doc.getObject(name))
        self.assertEqual(editing.context_path(self.doc)[0], self.doc.getObject(name))

    def test_member_of_unplaced_assembly_uses_its_own_occurrence(self):
        link = hierarchy.add_instance(self.unused, self.child)
        self.widget.activate_assembly(self.unused)
        with patch.object(assembly_activation_ui, 'notice', side_effect=AssertionError('Nested notice')):
            self.widget.edit_row(self.row(self.child))
        self.assertEqual(self.active_assembly(), self.unused)
        self.assertEqual(editing.context_path(self.doc)[0], self.child)
        from freecad_plus import isolation
        session = isolation.current(Gui.activeDocument().activeView())
        self.assertEqual(session.anchor_definition(), self.unused)
        self.assertEqual(tuple(isolation._resolve(ref) for ref in session.edit_path), (link,))

    def test_imported_nested_member_and_unplaced_outsider(self):
        document.save_document(self.doc, self.output/'Host.cadprt')
        source = document.new_document('Source catalog')
        child = document.validate(source).Definitions[0]; child.Label = 'Imported child'
        spare = hierarchy.create_definition(source, 'Imported spare')
        document.save_document(source, self.output/'Source.cadprt')
        external.import_file(self.doc, source)
        hierarchy.add_instance(self.child, child)
        App.setActiveDocument(self.doc.Name); settle(); self.widget.refresh()
        with patch.object(assembly_activation_ui, 'notice', side_effect=AssertionError('Imported member notice')):
            self.widget.edit_row(self.row(child))
        self.assertEqual(App.ActiveDocument, self.doc)
        self.assertEqual(self.active_assembly(), self.parent)
        self.notice(lambda: self.widget.edit_row(self.row(spare)))
        self.assertEqual(App.ActiveDocument, self.doc)
        self.assertEqual(self.active_assembly(), spare)
        self.assertEqual(editing.context_path(self.doc)[0], spare)
