# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native Plus GUI tests. Use a disposable user profile and PLUS_TEST_DIR."""
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore as C, QtWidgets as W, QtTest

from freecad_plus import document, editing, layers, layer_ui, panel, toolbars
import TestComponentPanel as fixtures
from TestUnusedModels import visibility


def settle():
    QtTest.QTest.qWait(140)


def reopen(out):
    doc = document.open_document(Path(out) / 'LayerTest.cadprt')
    try:
        root = document.validate(doc)
        model = layers.Catalog(root)
        assert model.rows[model.active].name == 'Build'
        assert model.rows[model.key(doc.Pad)].name == 'Cover'
        assert not model.rows[model.key(doc.Pad)].shown
        assert model.key(doc.Sketch001) == layers.BASE
        assert doc.Pad.Visibility and not doc.Sketch001.Visibility
        editing.edit((root.Group[0], root.Group[0].LinkedObject.Group[0]))
        panel.show_panel().refresh()
        settle()
        assert panel._panel.layers.model.active == model.active
        assert not panel._panel.layers.dock.isHidden()
        assert not panel._panel._recovery
    finally:
        App.closeDocument(doc.Name)


class TestDesignLayers(unittest.TestCase):
    def setUp(self):
        fixtures.TestComponentPanel.setUp(self)
        self.ctrl = self.widget.layers
        self.widget.tabs.setCurrentIndex(2)
        for definition in self.root.Definitions:
            definition.Origin.Visibility = False
        self.widget.refresh()
        settle()

    tearDown = fixtures.TestComponentPanel.tearDown

    def model(self):
        return layers.Catalog(self.root)

    def hit(self, x, y=.3):
        view = Gui.activeDocument().activeView()
        return view.getObjectInfoRay(App.Vector(x, y, 30), App.Vector(0, 0, -1))

    def test_base_and_ownership(self):
        self.assertNotIn(layers.CATALOG, self.root.PropertiesList)
        self.assertEqual(self.model().active, layers.BASE)
        for op in (lambda: self.model().delete(layers.BASE),
                   lambda: self.model().rename(layers.BASE, 'Floor'),
                   lambda: self.model().create('base'),
                   lambda: self.model().create(' ')):
            self.assertRaises(ValueError, op)
        key = self.model().create('Hardware')
        self.assertRaises(ValueError, self.model().move, [self.pad, self.child.Origin], key)
        self.assertRaises(ValueError, self.model().move, [self.first], key)
        self.assertEqual(self.model().key(self.pad), layers.BASE)
        body = self.pad.getParentGeoFeatureGroup()
        self.assertEqual(self.model().move([body, self.pad, self.pad], key), 1)
        self.assertEqual(self.model().counts[key], 1)
        self.assertEqual(self.model().key(self.sketch), layers.BASE)
        self.assertEqual(self.model().key(self.pad), key)
        self.assertIn('NoRecompute', body.getPropertyStatus(layers.MEMBER))
        self.assertIn('NoRecompute', self.root.getPropertyStatus(layers.CATALOG))
        self.assertNotIn(layers.MEMBER, self.pad.PropertiesList)
        self.model().rename(key, 'Sockets')
        self.assertEqual(self.model().rows[self.model().key(self.pad)].name, 'Sockets')
        self.assertEqual(self.model().move([self.pad], key), 0)

    def test_active_and_delete_undo(self):
        key = self.model().create('Cover', True)
        count = self.doc.UndoCount
        with document.transaction(self.doc, 'New details'):
            feature = self.child.newObject('Part::Feature', 'Detail')
            feature.Shape = Part.makeBox(3, 4, 5)
        self.assertEqual(self.doc.UndoCount, count + 1)
        self.assertEqual(self.model().key(feature), key)
        sketch = editing.new_sketch(self.doc)
        self.assertEqual(self.model().key(sketch), key)
        self.assertEqual(self.model().key(self.pad), layers.BASE)
        self.assertRaises(ValueError, self.model().visibility, key, False)
        self.model().delete(key)
        self.assertEqual(self.model().active, layers.BASE)
        self.assertEqual(self.model().key(feature), layers.BASE)
        self.assertEqual(feature.Shape.Volume, 60)
        self.doc.undo()
        self.doc.recompute()
        self.assertEqual(self.model().key(feature), key)
        self.assertEqual(self.model().active, key)
        self.doc.redo()
        self.doc.recompute()
        self.assertNotIn(key, self.model().rows)
        self.assertEqual(self.model().key(feature), layers.BASE)

    def test_visibility_across_occurrences(self):
        key = self.model().create('Cover')
        self.model().move([self.pad], key)
        settle()
        vis = visibility(self.doc)
        for x in (.3, 25.3):
            self.assertIsNotNone(self.hit(x))
        self.model().visibility(key, False)
        settle()
        self.assertFalse(self.widget._recovery, self.widget.message.text())
        for x in (.3, 25.3):
            self.assertIsNone(self.hit(x))
        self.assertEqual(vis, visibility(self.doc))
        self.doc.undo()
        self.doc.recompute()
        settle()
        self.assertIsNotNone(self.hit(.3))
        self.doc.redo()
        self.doc.recompute()
        settle()
        self.assertIsNone(self.hit(.3))
        self.pad.Visibility = False
        self.model().show_all()
        settle()
        self.assertFalse(self.pad.Visibility)
        self.assertFalse(self.sketch.Visibility)

    def test_separately_layered_nested_sketch(self):
        body = self.pad.getParentGeoFeatureGroup()
        sketch = body.newObject('Sketcher::SketchObject', 'Layout')
        sketch.addGeometry(Part.LineSegment(App.Vector(6, -2, 1), App.Vector(6, 2, 1)), False)
        body.Tip = self.pad
        self.doc.recompute()
        sketch.Visibility = self.pad.Visibility = True
        key = self.model().create('Shell')
        self.model().move([self.pad], key)
        settle()
        self.assertIsNotNone(self.hit(31, 0))
        self.model().visibility(key, False)
        settle()
        self.assertFalse(self.widget._recovery, self.widget.message.text())
        self.assertIsNone(self.hit(25.3))
        self.assertIsNotNone(self.hit(31, 0))
        self.assertTrue(sketch.Visibility and self.pad.Visibility)
        self.model().show_all()
        self.model().move([sketch], key)
        self.model().move([self.pad], layers.BASE)
        self.model().visibility(key, False)
        settle()
        self.assertIsNotNone(self.hit(25.3))
        self.assertIsNone(self.hit(31, 0))

    def test_persist(self):
        key = self.model().create('Cover')
        self.model().create('Build', True)
        self.model().move([self.pad], key)
        self.model().visibility(key, False)
        document.save_document(self.doc, Path(os.environ['PLUS_TEST_DIR']) / 'LayerTest.cadprt')

    def test_toolbar_dock_and_history(self):
        def button(name):
            return toolbars._controller.common.findChild(W.QToolButton, 'Plus' + name)
        tree = self.widget.trees[2]
        self.assertFalse(tree.isHeaderHidden())
        self.assertTrue(tree.isColumnHidden(2))
        button('Layers').click()
        settle()
        dock = self.ctrl.dock
        self.assertTrue(dock.isVisible())
        self.assertFalse(Gui.Control.activeDialog())
        self.assertEqual(dock.table.topLevelItemCount(), 1)
        key = self.model().create('Cover')
        settle()
        self.assertFalse(tree.isHeaderHidden())
        self.assertEqual(tree.headerItem().text(2), 'Layer')
        self.assertFalse(button('MoveToLayer').isEnabled())
        body = self.pad.getParentGeoFeatureGroup()
        path = '.'.join(o.Name for o in (self.second, self.nested, body, self.pad)) + '.Face1'
        Gui.Selection.addSelection(self.doc.Name, self.root.Name, path)
        settle()
        move = button('MoveToLayer')
        self.assertTrue(move.isEnabled())
        move.menu().aboutToShow.emit()
        next(a for a in move.menu().actions() if a.text() == 'Cover').trigger()
        settle()
        self.assertEqual(self.model().key(self.pad), key)
        self.assertEqual(self.model().active, layers.BASE)
        self.assertEqual(dock.table.topLevelItem(1).text(3), '1')
        row = dock.table.topLevelItem(1)
        pos = dock.table.visualItemRect(row).center()
        pos.setX(12)
        QtTest.QTest.mouseClick(dock.table.viewport(), C.Qt.LeftButton, pos=pos)
        settle()
        item = self.widget._maps[2][('history', panel.identity(self.pad))]
        self.assertFalse(item.data(2, layer_ui.LAYER).shown)
        dock.fold.click()
        self.assertFalse(dock.table.isVisible())
        self.assertIn('Cover hidden', dock.summary.text())
        self.assertLess(dock.height(), 44)
        self.assertTrue(self.pad.Visibility)
        pos = tree.visualItemRect(item).center()
        pos.setX(tree.header().sectionViewportPosition(2) + 9)
        for approve in (False, True):
            with patch.object(self.ctrl, 'confirm', return_value=approve) as dialog:
                QtTest.QTest.mouseClick(tree.viewport(), C.Qt.LeftButton, pos=pos)
                settle()
                dialog.assert_called_once()
                self.assertEqual(self.model().rows[key].shown, approve)
        self.assertTrue(self.pad.Visibility)
        self.model().delete(key)
        settle()
        self.assertFalse(tree.isHeaderHidden())
        self.assertTrue(tree.isColumnHidden(2))

    def test_multiple_hidden_and_closed_toolbar(self):
        one = self.model().create('Shell')
        two = self.model().create('Profiles')
        self.model().move([self.pad], one)
        self.model().move([self.sketch], two)
        self.model().visibility(one, False)
        self.model().visibility(two, False)
        settle()
        self.ctrl.open()
        self.ctrl.toggle()
        dock = self.ctrl.dock
        self.assertEqual(dock.summary.text(), '2 hidden')
        self.assertEqual(dock.show_all.text(), 'Show all')
        self.ctrl.dismiss()
        settle()
        button = toolbars._controller.common.findChild(W.QToolButton, 'PlusLayers')
        self.assertIn('2 hidden', button.text())
        self.assertTrue(dock.isHidden())
        self.assertFalse(self.widget.trees[2].isColumnHidden(2))
        button.click()
        dock.show_all.click()
        settle()
        self.assertEqual(dock.summary.text(), 'All shown')
        self.assertFalse(self.sketch.Visibility)
        self.assertTrue(self.pad.Visibility)
        self.doc.undo()
        self.doc.recompute()
        settle()
        self.assertEqual(dock.summary.text(), '2 hidden')

    def test_create_from_options_and_activate(self):
        self.ctrl.open()
        dock = self.ctrl.dock
        errors = []
        def name():
            dialog = W.QApplication.activeModalWidget()
            try:
                field = dialog.findChild(W.QLineEdit)
                button = dialog.findChild(W.QDialogButtonBox).button(W.QDialogButtonBox.Ok)
                field.setText('Base')
                button.click()
                self.assertTrue(dialog.isVisible())
                self.assertTrue(any('already exists' in l.text() for l in dialog.findChildren(W.QLabel)))
                field.setText('Fixtures')
                dialog.findChild(W.QCheckBox).setChecked(True)
                button.click()
            except Exception as exc:
                errors.append(str(exc))
                if dialog:
                    dialog.reject()
        def choose():
            menu = W.QApplication.activePopupWidget()
            try:
                actions = menu.actions()
                self.assertFalse(actions[1].isEnabled())
                self.assertFalse(actions[2].isEnabled())
                C.QTimer.singleShot(100, name)
                QtTest.QTest.mouseClick(menu, C.Qt.LeftButton, pos=menu.actionGeometry(actions[0]).center())
            except Exception as exc:
                errors.append(str(exc))
                if menu:
                    menu.close()
        C.QTimer.singleShot(120, choose)
        dock.more.click()
        settle()
        self.assertFalse(errors, errors)
        key = self.model().active
        self.assertEqual(self.model().rows[key].name, 'Fixtures')
        active = toolbars._controller.common.findChild(W.QToolButton, 'PlusChangeActiveLayer')
        active.menu().aboutToShow.emit()
        self.assertTrue(active.menu().actions()[1].isChecked())
        active.menu().actions()[0].trigger()
        settle()
        self.assertEqual(self.model().active, layers.BASE)
        item = dock.table.topLevelItem(1)
        self.ctrl.dock.activate(item, 1)
        settle()
        self.assertEqual(self.model().active, key)
        item = dock.table.topLevelItem(1)
        with patch.object(self.ctrl, 'confirm', return_value=False):
            dock.click(item, 0)
        self.assertTrue(self.model().rows[key].shown)
        with patch.object(self.ctrl, 'confirm', return_value=True):
            dock.click(item, 0)
        self.assertFalse(self.model().rows[key].shown)
        self.assertEqual(self.model().active, layers.BASE)

    def test_switch_document_and_stale_selection(self):
        key = self.model().create('Cover')
        self.model().move([self.pad], key)
        self.model().visibility(key, False)
        settle()
        stale = self.model()
        self.model().rename(key, 'Lid')
        self.assertRaises(ValueError, stale.delete, key)
        other = document.new_document('LayerOther')
        settle()
        self.assertTrue(self.widget.trees[2].isHeaderHidden())
        self.assertTrue(self.ctrl.dock.isHidden())
        self.assertNotIn(layers.CATALOG, document.validate(other).PropertiesList)
        self.assertRaises(ValueError, self.ctrl.current().move, [self.pad], layers.BASE)
        App.closeDocument(other.Name)
        App.setActiveDocument(self.doc.Name)
        settle()
        self.assertTrue(self.ctrl.dock.isVisible())
        self.assertEqual(self.ctrl.dock.summary.text(), 'Lid hidden')

    def test_base_visibility_and_no_reassignment(self):
        self.child.Origin.Visibility = True
        key = self.model().create('Build', True)
        self.model().move([self.pad], key)
        self.model().visibility(layers.BASE, False)
        settle()
        self.assertTrue(self.child.Origin.Visibility)
        self.assertTrue(self.pad.Visibility)
        self.assertFalse(self.widget._recovery, self.widget.message.text())
        self.model().delete(key)
        self.assertTrue(self.model().rows[layers.BASE].shown)
        self.assertEqual(self.model().key(self.pad), layers.BASE)
        self.assertNotIn(layers.MEMBER, self.child.Origin.PropertiesList)

    def test_explicit_owner_when_supported(self):
        import inspect
        if 'split' not in inspect.signature(document.new_document).parameters:
            self.assertEqual(self.root.PlusSchema, 10)
            return
        other = document.new_document('LayerOwner', split=True)
        root = document.validate(other)
        key = layers.Catalog(root).create('Independent', True)
        sketch = editing.new_sketch(other)
        self.assertEqual(layers.Catalog(root).key(sketch), key)
        self.assertNotIn(key, self.model().rows)
        document.save_document(other, self.output / 'LayerOwner.cadprt')
        self.assertEqual(root.PlusSchema, 11)
