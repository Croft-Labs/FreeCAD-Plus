# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native part identities, shared definitions, and view-only column sorting."""
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore, QtWidgets, QtTest

from freecad_plus import (assembly_ui, component_columns, document, editing, file_actions,
                         hierarchy, panel, part_identity as ids)


class TestPartIdentity(unittest.TestCase):
    def setUp(self):
        if not os.environ.get('PLUS_TEST_DIR'):
            self.skipTest('Run with an isolated profile and PLUS_TEST_DIR.')
        self.before = set(App.listDocuments())
        self.path = Path(os.environ['PLUS_TEST_DIR']) / (self._testMethodName + '.cadprt')
        self.doc = document.new_document('Wing')
        self.root = document.validate(self.doc)
        self.wing = self.root.Definitions[0]
        hierarchy.rename_definition(self.wing, 'Wing')
        self.a = hierarchy.create_definition(self.doc, 'Flanged bushing')
        self.b = hierarchy.create_definition(self.doc, 'Flanged bushing')
        self.pin = hierarchy.create_definition(self.doc, 'Pin')
        # Each test can share a profile without reusing another part's numbers.
        prefix = self.wing.Id + '-'
        for part, suffix in [(self.wing, 'W'), (self.a, '02'), (self.b, '01'), (self.pin, '03')]:
            ids.renumber(part, prefix + suffix)
        self.first = hierarchy.add_instance(self.wing, self.a)
        self.second = hierarchy.add_instance(self.wing, self.a)
        hierarchy.add_instance(self.wing, self.b)
        hierarchy.add_instance(self.wing, self.pin)
        editing.edit((self.root.Group[0],))
        self.dock = panel.show_panel()
        self.dock.activate_assembly(self.wing, path=(self.root.Group[0],))
        self.dock.refresh()
        QtTest.QTest.qWait(120)

    def tearDown(self):
        Gui.Selection.clearSelection()
        for name in reversed(list(App.listDocuments())):
            if name not in self.before:
                App.closeDocument(name)
        QtTest.QTest.qWait(100)

    def test_independent_title_follows_definition_across_undo_and_storage(self):
        original = 'Barometer BMP180, I2C, 4 pin'
        revised = 'Barometer BMP180, HW-415, 5 pin'
        doc = document.new_document(original, split=True)
        part = document.validate(doc).Definitions[0]
        identity = ids.auto_number(part), ids.number(part), str(doc.Uid)
        document.save_document(doc, self.path)
        hierarchy.rename_definition(part, revised)
        self.assertEqual(doc.Label, revised)
        mdi = Gui.getMainWindow().findChild(QtWidgets.QMdiArea)
        QtTest.QTest.qWait(100)
        self.assertIn(ids.number(part), mdi.activeSubWindow().windowTitle())
        self.assertNotIn(revised, mdi.activeSubWindow().windowTitle())
        self.assertEqual(Gui.getMainWindow().windowTitle(), 'FreeCAD Plus ' + '.'.join(App.Version()[:3]))
        doc.undo()
        self.assertEqual(doc.Label, original)
        doc.redo()
        self.assertEqual(doc.Label, revised)
        document.save_document(doc)
        from xml.etree import ElementTree
        from zipfile import ZipFile
        with ZipFile(self.path) as archive:
            xml = ElementTree.fromstring(archive.read('Document.xml'))
        self.assertEqual(xml.find("./Properties/Property[@name='Label']/String").get('value'), revised)
        App.closeDocument(doc.Name)
        doc = document.open_document(self.path)
        part = document.validate(doc).Definitions[0]
        QtTest.QTest.qWait(100)
        self.assertIn(ids.number(part), mdi.activeSubWindow().windowTitle())
        self.assertEqual(doc.Label, revised)
        self.assertEqual((ids.auto_number(part), ids.number(part), str(doc.Uid)), identity)
        self.assertEqual(Path(doc.FileName), self.path)
        legacy = self.doc.Label
        hierarchy.rename_definition(self.wing, 'New wing')
        self.assertEqual(self.doc.Label, legacy)

    def test_tab_and_history_follow_part_number_without_changing_document_label(self):
        doc = document.new_document('Plate', split=True)
        part = document.validate(doc).Definitions[0]
        editing.edit((document.validate(doc).Group[0],))
        mdi = Gui.getMainWindow().findChild(QtWidgets.QMdiArea)
        old = ids.number(part)
        new = old + '-NEW'
        ids.renumber(part, new)
        for index, value in enumerate((new, old, new)):
            if index == 1:
                doc.undo()
            elif index == 2:
                doc.redo()
            QtTest.QTest.qWait(200)
            item = self.dock.trees[2].topLevelItem(0)
            self.assertEqual(item.text(panel.HistoryTree.FEATURE_NAME), value)
            self.assertEqual(item.text(panel.HistoryTree.NICKNAME), 'Plate')
            self.assertIn(value, mdi.activeSubWindow().windowTitle())
            self.assertEqual(doc.Label, 'Plate')
            self.assertEqual(Gui.getMainWindow().windowTitle(), 'FreeCAD Plus ' + '.'.join(App.Version()[:3]))

    def test_duplicate_names_roundtrip(self):
        def state(part):
            return ids.auto_number(part), ids.number(part), ids.name(part)
        expected = [state(p) for p in self.root.Definitions]
        self.assertEqual(len({x[0] for x in expected}), 4)
        self.assertEqual(len({x[1] for x in expected}), 4)
        self.assertEqual([x[2] for x in expected[1:3]], ['Flanged bushing'] * 2)
        self.assertIn('Hidden', self.a.getEditorMode('PlusAutoNumber'))
        self.assertIn('ReadOnly', self.a.getEditorMode('PlusAutoNumber'))
        document.save_document(self.doc, self.path)
        App.closeDocument(self.doc.Name)
        doc = document.open_document(self.path)
        root = document.validate(doc)
        self.assertEqual([state(p) for p in root.Definitions], expected)
        self.assertEqual([link.LinkedObject for link in root.Definitions[0].Group][:2],
                         [root.Definitions[1]] * 2)

    def test_renumber_and_undo(self):
        key, old = ids.auto_number(self.a), self.a.Id
        row = next(i.data(0, panel._ROLE) for i in self.dock._maps[0].values()
                   if i.data(0, panel._ROLE).ref == panel.identity(self.a))
        new = old + '-A'
        with patch.object(QtWidgets.QInputDialog, 'getText', return_value=(new, True)):
            self.assertTrue(self.dock.renumber_row(row))
        self.assertEqual(self.first.LinkedObject.Id, new)
        self.assertEqual(self.second.LinkedObject.Id, new)
        self.assertEqual(ids.auto_number(self.a), key)
        self.doc.undo()
        self.assertEqual(self.a.Id, old)
        self.doc.redo()
        self.assertEqual(self.a.Id, new)
        undo = self.doc.UndoCount
        for invalid in (' ', ' ' + new.lower() + ' ', new):
            with self.assertRaises(ValueError):
                ids.renumber(self.b, invalid)
            self.assertIsNone(App.getActiveTransaction())
        self.assertEqual(self.doc.UndoCount, undo)
        before = self.b.Id
        self.b.Id = new.lower()
        self.assertEqual(self.b.Id, before)

    def test_closed_file_conflict(self):
        value = self.a.Id
        ids.renumber(self.a, value + '-PCB')
        document.save_document(self.doc, self.path)
        App.closeDocument(self.doc.Name)
        other = document.new_document('Other')
        part = document.validate(other).Definitions[0]
        original, count = part.Id, other.UndoCount
        with self.assertRaisesRegex(ValueError, 'already assigned'):
            ids.renumber(part, value.lower())
        self.assertEqual((part.Id, other.UndoCount), (original, count))
        self.assertFalse(other.HasPendingTransaction)
        self.assertIsNone(App.getActiveTransaction())
        self.dock._clipboard_guard()
        token = App.setActiveTransaction('Existing editor')
        try:
            with self.assertRaisesRegex(ValueError, 'Finish the current operation'):
                ids.renumber(part, value + '-retry')
            self.assertEqual(App.getActiveTransaction()[1], token)
        finally:
            App.closeActiveTransaction(True, token)
        self.assertTrue(ids.renumber(part, value + '-retry'))
        other.undo()
        self.assertEqual(part.Id, original)
        other.redo()
        self.assertEqual(part.Id, value + '-retry')

    def test_independent_copy(self):
        copied, = file_actions.copy_parts(self.doc, [self.a])
        self.assertNotEqual(ids.auto_number(copied), ids.auto_number(self.a))
        self.assertNotEqual(ids.number(copied), self.a.Id)
        self.assertEqual(self.first.LinkedObject, self.a)
        self.assertEqual(self.second.LinkedObject, self.a)

    def test_shared_name_copy_and_selection(self):
        copied, = file_actions.copy_parts(self.doc, [self.a], name=ids.name(self.a))
        self.assertEqual(ids.name(copied), ids.name(self.a))
        self.assertNotEqual(ids.number(copied), self.a.Id)
        assembly_ui.state(self.dock)[None] = False
        self.dock.refresh()
        self.dock.tabs.setCurrentIndex(1)
        tree = self.dock.trees[1]
        Gui.Selection.clearSelection()
        path = (self.root.Group[0], self.second)
        Gui.Selection.addSelection(self.doc.Name, self.root.Name, hierarchy.subname(path))
        QtTest.QTest.qWait(90)
        key = ('occurrence', tuple(panel.identity(link) for link in path))
        target = self.dock._maps[1][key]
        self.assertTrue(target.isSelected())
        self.sort(tree, 1, True)
        self.assertIs(self.dock._maps[1][key], target)
        self.assertTrue(target.isSelected())
        self.assertEqual(len(tree.selectedItems()), 1)
        self.assertEqual(target.text(1), self.a.Id)
        self.assertEqual(target.text(0), 'Flanged bushing (2)')

    def test_numberless_legacy(self):
        # An older App::Part may lack both the hidden key and a native Id.
        legacy = self.doc.addObject('App::Part', 'Legacy')
        self.root.Definitions = [*self.root.Definitions, legacy]
        old = ids.auto_number(legacy), ids.number(legacy)
        self.assertNotIn('PlusAutoNumber', legacy.PropertiesList)
        self.assertEqual(legacy.Id, '')
        document.save_document(self.doc, self.path)
        App.closeDocument(self.doc.Name)
        doc = document.open_document(self.path)
        restored = document.validate(doc).Definitions[-1]
        self.assertEqual((ids.auto_number(restored), ids.number(restored)), old)
        ids.renumber(restored, old[1] + '-L')
        self.assertEqual(ids.auto_number(restored), old[0])

    def sort(self, tree, column, descending):
        header = tree.header()
        point = QtCore.QPoint(header.sectionViewportPosition(column) + 10, 12)
        actions = []
        def choose():
            menu = QtWidgets.QApplication.activePopupWidget()
            if isinstance(menu, QtWidgets.QMenu):
                actions.extend(a.text() for a in menu.actions())
                action = menu.actions()[int(descending)]
                QtTest.QTest.mouseClick(menu, QtCore.Qt.LeftButton,
                                        pos=menu.actionGeometry(action).center())
        QtCore.QTimer.singleShot(40, choose)
        header.customContextMenuRequested.emit(point)
        self.assertEqual(actions, ['Sort A–Z', 'Sort Z–A'])
        self.assertEqual(header.sortIndicatorSection(), column)
        self.assertEqual(header.sortIndicatorOrder(),
                         component_columns.DESC if descending else component_columns.ASC)

    def test_sort_both_headers(self):
        assembly_ui.state(self.dock)[None] = True
        self.dock.refresh()
        before = self.doc.UndoCount, tuple(self.wing.Group), editing.context_path(self.doc)
        for index in (0, 1):
            self.dock.tabs.setCurrentIndex(index)
            tree = self.dock.trees[index]
            QtTest.QTest.qWait(60)
            header = tree.header()
            self.assertEqual(tree.columnCount(), 2)
            self.assertEqual([tree.headerItem().text(header.logicalIndex(i)) for i in (0, 1)],
                             ['Part Number', 'Part Name'])
            self.assertFalse(header.isHidden())
            parent = tree.topLevelItem(0) if index else tree.invisibleRootItem()
            for column in (1, 0):
                for descending in (False, True):
                    self.sort(tree, column, descending)
                    items = [parent.child(i) for i in range(parent.childCount())]
                    self.assertEqual(len(items), 3 if index else 4)
                    values = [ids.name(panel.lookup(it.data(0, panel._ROLE).ref)) if not column
                              else it.text(1) for it in items]
                    self.assertEqual(values, sorted(values, reverse=descending))
                    if column == 0:
                        self.assertEqual([it.text(1) for it in items if it.text(0).startswith('Flanged')],
                                         [self.b.Id, self.a.Id])
                    if index:
                        self.assertIs(tree.topLevelItem(0), parent)
                        self.assertEqual(parent.text(1), self.wing.Id)
                        self.assertEqual(sum('×2' in it.text(0) for it in items), 1)
        self.assertEqual(before, (self.doc.UndoCount, tuple(self.wing.Group), editing.context_path(self.doc)))
        self.assertFalse(self.dock.trees[2].isSortingEnabled())
        self.assertEqual(self.dock.trees[2].headerItem().text(0), 'Nickname')
        self.sort(self.dock.trees[1], 1, False)
        self.assertEqual(self.dock.trees[0].header().sortIndicatorSection(), 0)
