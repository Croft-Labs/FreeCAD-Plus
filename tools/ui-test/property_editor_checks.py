# SPDX-License-Identifier: LGPL-2.1-or-later
"""Exercise inline quantity editing and native focus loss on a disposable solid."""

import math

import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore, QtTest, QtWidgets

from freecad_plus import document, ui_modes


def check_property_editor(ui, output, progress):
    from shiboken6 import isValid

    from component_checks import item_for
    from freecad_plus import editing, panel

    def step(action):
        progress(output, "step", action=action)

    wait = QtTest.QTest.qWait
    prefs = App.ParamGet("User parameter:BaseApp/Preferences/General")
    prefs.SetInt("TaskPanelUIMode", 0)
    ui_modes.apply_modes()
    doc = document.new_document("Disposable inline dimensions")
    try:
        owner, = document.validate(doc).Definitions
        editing.edit((document.validate(doc).Group[0],))
        box = owner.newObject("Part::Box", "TestBlock")
        box.Length, box.Width, box.Height = 10, 6, 4
        box.addProperty("App::PropertyInteger", "Iterations", "Box")
        doc.recompute()
        dock = panel.show_panel()
        dock.refresh()
        tabs = dock.tabs.tabBar()
        ui.click(tabs, tabs.tabRect(2))
        wait(300)
        history = dock.trees[2]
        node = item_for(history, box)
        ui.click(history.viewport(), history.visualItemRect(node))
        wait(450)

        def cells():
            for view in ui.main.findChildren(QtWidgets.QTreeView):
                if not view.isVisible() or not view.inherits("Gui::PropertyEditor::PropertyEditor"):
                    continue
                model = view.model()
                for group in range(model.rowCount()):
                    parent = model.index(group, 0)
                    for row in range(model.rowCount(parent)):
                        yield view, model.index(row, 0, parent).data(), model.index(row, 1, parent)

        def edit(label, draft):
            step("inline-" + label + "-" + draft)
            view, _, column = next(row for row in cells() if row[1] == label)
            rect = view.visualRect(column).intersected(view.viewport().rect())
            assert rect.width() > 4, rect
            ui.click(view.viewport(), rect)
            wait(250)
            field = next(w for w in view.findChildren(QtWidgets.QPlainTextEdit, "PlusDimensionFormula")
                         if w.isVisible())
            ui.click(field.viewport())
            ui.shortcut(QtCore.Qt.Key_A, QtCore.Qt.ControlModifier)
            QtTest.QTest.keyClicks(field, draft)
            wait(120)
            assert field.toPlainText().strip() == draft, field.toPlainText()
            return field

        def check(value):
            wait(430)
            assert math.isclose(box.Length.Value, value), (value, box.Length.Value)
            assert math.isclose(box.Shape.BoundBox.XLength, value), box.Shape.BoundBox
            assert not doc.HasPendingTransaction
            assert not QtWidgets.QApplication.activeModalWidget()

        def accept(label, text):
            field = edit(label, text)
            QtTest.QTest.keyClick(field, QtCore.Qt.Key_Return)

        def cancel(label, text):
            field = edit(label, text)
            QtTest.QTest.keyClick(field, QtCore.Qt.Key_Escape)
            wait(120)
            assert not isValid(field) or not field.isVisible(), "Escape left the editor open"

        def click_label():
            tree, _, value = next(row for row in cells() if row[1] == "Width")
            ui.click(tree.viewport(), tree.visualRect(value.siblingAtColumn(0)))
            wait(240)

        accept("Length", "18 mm")
        check(18)
        cancel("Length", "42 mm")
        check(18)
        for value in (20, 25, 14):
            accept("Length", f"{value} mm")
            check(value)
            cancel("Length", "99 mm")
            click_label()
            check(value)
        accept("Length", "2 * 9 mm")
        check(18)
        previous = (list(box.ExpressionEngine), dict(box.QuantityPresentationUnits))
        cancel("Length", "67 mm")
        click_label()
        check(18)
        assert (list(box.ExpressionEngine), dict(box.QuantityPresentationUnits)) == previous
        field = edit("Length", "13 +")
        QtTest.QTest.keyClick(field, QtCore.Qt.Key_Return)
        wait(170)
        assert isValid(field) and field.isVisible()
        QtTest.QTest.keyClick(field, QtCore.Qt.Key_Escape)
        check(18)
        accept("Width", "9 mm")
        check(18)
        assert box.Width.Value == 9 and box.Shape.BoundBox.YLength == 9
        cancel("Width", "56 mm")
        check(18)
        assert box.Width.Value == 9 and box.Shape.BoundBox.YLength == 9

        step("native-focus-out-during-editor-deletion")
        view, _, value = next(row for row in cells() if row[1] == "Iterations")
        ui.click(view.viewport(), view.visualRect(value))
        wait(230)
        editor = view.indexWidget(value)
        assert editor and editor.isVisible()
        ui.shortcut(QtCore.Qt.Key_A, QtCore.Qt.ControlModifier)
        QtTest.QTest.keyClicks(QtWidgets.QApplication.focusWidget(), "17")
        wait(200)
        recomputed = []

        class Probe:
            def slotRecomputedDocument(self, changed):
                if changed == doc:
                    recomputed.append(view.indexWidget(value) is None)

        probe = Probe()
        App.addDocumentObserver(probe)
        observed = []

        # Process deleteLater inside the focus-out signal, as in FreeCAD #23726.
        def during_close(widget, _hint):
            if widget == editor:
                QtCore.QCoreApplication.sendPostedEvents(widget, QtCore.QEvent.DeferredDelete)
                observed.append(isValid(widget))

        delegate = view.itemDelegate()
        delegate.closeEditor.connect(during_close)
        try:
            step("focus-out-" + editor.metaObject().className())
            ui.click(history.viewport(), history.visualItemRect(node))
            wait(300)
            assert observed == [True] and not isValid(editor), observed
        finally:
            delegate.closeEditor.disconnect(during_close)
            App.removeDocumentObserver(probe)
        assert box.Iterations == 17, box.Iterations
        assert recomputed and all(recomputed), recomputed
        accept("Length", "21 mm")
        check(21)
        cancel("Length", "97 mm")
        check(21)
        step("history-relationships")
        import Part
        from freecad_plus import sketch_placement
        properties = next(t for t in ui.main.findChildren(QtWidgets.QTabWidget, "propertyTab")
                          if t.isVisible())
        bar = properties.tabBar()
        assert properties.tabPosition() == QtWidgets.QTabWidget.North
        assert [bar.tabText(i) for i in range(bar.count())] == ["View", "Data", "Relationships"]
        assert bar.tabRect(0).left() == 0
        widths = [bar.tabRect(i).width() for i in range(3)]
        assert len(set(widths)) == 1, widths
        ui.click(bar, bar.tabRect(0))
        wait(200)
        assert properties.currentWidget().objectName() == "propertyEditorView"
        plane = next(p for p in owner.Origin.OriginFeatures if p.Role == 'XY_Plane')
        sketch = owner.newObject("Sketcher::SketchObject", "Profile")
        sketch_placement.configure(sketch, [(plane, '')])
        sketch.addGeometry(Part.Circle(App.Vector(), App.Vector(0, 0, 1), 3))
        pad = owner.newObject('Part::Extrusion', 'FirstResult')
        pad.Base = sketch
        pad.Dir = App.Vector(0, 0, 3)
        pad.Solid = True
        copy = owner.newObject('Part::Compound', 'LastResult')
        copy.Links = [pad]
        doc.recompute()
        from freecad_plus import history_operations
        history_operations.set_nickname(pad, "Mounting plate", pad.Name)
        sketch.Visibility = False
        copy.Visibility = False
        pad.Visibility = True
        dock.refresh()
        wait(350)
        ui.click(bar, bar.tabRect(2))
        wait(300)
        tree = properties.currentWidget()
        assert tree.objectName() == 'propertyRelationships'
        # Check automatic sizing before dragging a divider.
        prop_dock = next(w for w in ui.main.findChildren(QtWidgets.QDockWidget)
                         if w.isAncestorOf(properties))
        ui.main.resizeDocks([prop_dock], [570], QtCore.Qt.Horizontal)
        ui.main.resizeDocks([prop_dock], [460], QtCore.Qt.Vertical)
        wait(300)
        header = tree.header()
        assert [tree.headerItem().text(j) for j in range(3)] == [
            'Nickname', 'Feature name', 'Relationship type']
        assert all(header.sectionResizeMode(i) == QtWidgets.QHeaderView.Interactive for i in range(3))
        assert not tree._manual
        split = header.sectionViewportPosition(1)
        grip = QtCore.QPoint(split - 2, header.height() // 2)
        ui.drag(header.viewport(), grip, grip + QtCore.QPoint(-18, 0))
        wait(200)
        assert tree.columnWidth(0) < split - 8, (split, tree.columnWidth(0))
        sizes = [tree.columnWidth(i) for i in range(3)]

        def show_links(feature):
            item = item_for(history, feature)
            history.scrollToItem(item)
            wait(100)
            ui.click(history.viewport(), history.visualItemRect(item))
            wait(350)
            groups = {}
            for i in range(tree.topLevelItemCount()):
                parent = tree.topLevelItem(i)
                groups[parent.text(0)] = [(parent.child(j).text(1), parent.child(j).text(2))
                                           for j in range(parent.childCount())]
            assert list(groups) == ['Attachments', 'Precedents', 'Dependents'], groups
            return groups

        def name(feature):
            row = item_for(history, feature)
            return row.text(history.FEATURE_NAME) or row.text(0)

        groups = show_links(sketch)
        assert groups['Attachments'] == [('XY Plane', 'Sketch plane')], groups
        assert groups['Precedents'] == [('XY Plane', 'Direct')], groups
        assert groups['Dependents'] == [(name(pad), 'Direct'), (name(copy), 'Indirect')], groups
        from freecad_plus import history_selection
        def follow(section, index, feature, column):
            ref = tree.topLevelItem(section).child(index)
            tree.scrollToItem(ref)
            wait(130)
            rect = tree.visualItemRect(ref)
            rect.setLeft(header.sectionViewportPosition(column))
            rect.setWidth(tree.columnWidth(column))
            ui.click(tree.viewport(), rect.intersected(tree.viewport().rect()))
            wait(400)
            match = item_for(history, feature)
            assert history.selectedItems() == [match], [x.text(0) for x in history.selectedItems()]
            assert tree.selectedItems() == [ref] and properties.currentWidget() == tree
            picks = list(history_selection.resolved_picks(dock._selection_refs()))
            assert len(picks) == 1 and picks[0][2] == feature, picks
            assert sizes == [tree.columnWidth(i) for i in range(3)]
            return ref

        step('inspect-links-without-losing-original-profile')
        Gui.activeDocument().activeView().viewAxonometric()
        Gui.activeDocument().activeView().fitAll()
        wait(500)
        feature_row = follow(2, 0, pad, 0)
        assert feature_row.text(0) == 'Mounting plate' and feature_row.text(1) == name(pad)
        assert feature_row.text(2) == 'Direct'
        properties.grab().save(str(output / 'relationships.png'))
        history.grab().save(str(output / 'relationship-history.png'))
        Gui.activeDocument().activeView().fitAll()
        wait(300)
        Gui.activeDocument().activeView().saveImage(str(output / 'relationship-viewport.png'), 850, 660, 'Current')
        follow(2, 1, copy, 1)
        assert not copy.Visibility and tree._overlay is not None
        follow(0, 0, plane, 2)
        assert not plane.Visibility and tree._overlay is not None
        follow(1, 0, plane, 0)
        follow(2, 0, pad, 1)
        assert tree._overlay is None
        assert show_links(pad)['Precedents'][-1] == (name(sketch), 'Direct')
        show_links(sketch)
        step('change-support-with-relationships-open')
        other = next(p for p in owner.Origin.OriginFeatures if p.Role == 'XZ_Plane')
        sketch.PlaneReferences = [(other, [''])]
        doc.recompute()
        wait(550)
        assert tree.topLevelItem(0).child(0).text(0) == 'XZ Plane'
        assert tree.topLevelItem(1).child(0).text(0) == 'XZ Plane'
        groups = show_links(copy)
        assert groups['Precedents'] == [('XZ Plane', 'Indirect'), (name(sketch), 'Indirect'),
                                        (name(pad), 'Direct')], groups
        assert not groups['Dependents'] and not groups['Attachments']
        follow(1, 1, sketch, 1)
        assert not sketch.Visibility and tree._overlay is not None
        assert not any(show_links(box).values())
        assert tree._overlay is None
        assert sizes == [tree.columnWidth(i) for i in range(3)]
        ui.click(bar, bar.tabRect(1))
        wait(200)
        assert properties.currentWidget().objectName() == "propertyEditorData"
    finally:
        App.closeDocument(doc.Name)
