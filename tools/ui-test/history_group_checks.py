# SPDX-License-Identifier: LGPL-2.1-or-later
"""History grouping and viewport selection via the disposable UI harness."""
import json
from xml.etree import ElementTree
from zipfile import ZipFile

import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore, QtGui, QtTest, QtWidgets

from freecad_plus import document, editing, history_groups, measurements, panel, part_identity, planes, reference_image


def check_history_groups(ui, output, progress):
    def step(action):
        progress(output, 'action_started', action=action)

    doc = document.new_document('Disposable History groups')
    doc_name = doc.Name
    try:
        root = document.validate(doc)
        owner = root.Definitions[0]
        editing.edit((root.Group[0],))
        sketches = [owner.newObject('Sketcher::SketchObject', name) for name in ('Nose', 'Canopy', 'Tail')]
        solid = owner.newObject('Part::Box', 'SupportBody')
        solid.Label = 'Fuselage body'
        solid.addProperty('App::PropertyLink', 'ProfileForOrder')
        solid.ProfileForOrder = sketches[0]
        solid.Placement.Base = App.Vector(24, 0, 0)
        dependent = owner.newObject('Sketcher::SketchObject', 'IntakeTrim')
        dependent.addProperty('App::PropertyLink', 'ParentSurface')
        dependent.ParentSurface = solid
        for _ in range(40):
            owner.newObject('Sketcher::SketchObject', 'Filler').Visibility = False
        station = owner.newObject('Sketcher::SketchObject', 'StationLayout')
        station.addGeometry(Part.LineSegment(App.Vector(-14, 0, 0), App.Vector(-6, 0, 0)), False)
        doc.recompute()
        image = QtGui.QImage(64, 32, QtGui.QImage.Format_RGBA8888)
        image.fill(QtCore.Qt.transparent)
        painter = QtGui.QPainter(image)
        painter.fillRect(16, 8, 32, 16, QtGui.QColor('#91a7bc'))
        painter.end()
        filename = str(output / 'history-reference.png')
        assert image.save(filename)
        images = [reference_image.save(doc, filename, None, 24, 12,
                  dict(reference_image.defaults(), position=[x, -24., 0.]), result_name=name)
                  for x, name in ((0., 'Side reference'), (32., 'Top reference'))]
        fixture = output / 'Grouped features.cadprt'
        document.save_document(doc, fixture)
        ordered = document.history(doc, owner)
        dock = panel._panel
        QtTest.QTest.qWait(200)
        view = Gui.activeDocument().activeView()
        view.viewTop()
        view.fitAll()
        QtTest.QTest.qWait(200)
        tabs, tree = dock.tabs.tabBar(), dock.trees[2]
        ui.click(tabs, tabs.tabRect(2))
        properties = next(item for item in ui.main.findChildren(QtWidgets.QDockWidget)
                          if item.isVisible() and item.windowTitle() == 'Properties')
        ratio = dock.height() / (dock.height() + properties.height())
        assert .60 < ratio < .73, (dock.height(), properties.height())

        def item_for(obj):
            return dock._maps[2][('history', panel.identity(obj))]

        x = tree.columnViewportPosition(0) + tree.columnWidth(0) // 2

        def point(obj, bottom=False):
            rect = tree.visualItemRect(item_for(obj))
            return QtCore.QPoint(x, rect.bottom() - 2 if bottom else rect.center().y())

        def click_row(obj, modifiers=QtCore.Qt.NoModifier):
            tree.scrollToItem(item_for(obj))
            ui.click(tree.viewport(), QtCore.QRect(point(obj), QtCore.QSize(1, 1)), modifiers=modifiers)

        def task(action='Create Group'):
            form = ui.main.findChild(QtWidgets.QWidget, 'PlusHistoryGroupTask')
            assert form is not None and form.isVisible(), dock.message.text()
            return form, form.findChild(QtWidgets.QListWidget), next(
                button for button in form.findChildren(QtWidgets.QPushButton) if button.text() == action)

        def select_pick(listing, label):
            item, = listing.findItems(label, QtCore.Qt.MatchExactly)
            rect = listing.visualItemRect(item).intersected(listing.viewport().rect())
            ui.click(listing.viewport(), rect)
            return item

        step('feature-identifiers-and-descriptive-nicknames')
        from freecad_plus import result_names
        assert images[0].Label == 'Side reference' and images[1].Label == 'Top reference'
        assert result_names.defaults(owner, ['Plane', 'Plane']) == ['Plane_01', 'Plane_02']
        assert result_names.defaults(owner, ['Reference image'] * 3)[2] == 'Ref_Image_03'
        form = QtWidgets.QWidget()
        names = result_names.Names(QtWidgets.QVBoxLayout(form), owner, 'Plane')
        names.field.selectAll()
        QtTest.QTest.keyClicks(names.field, 'Station A section')
        assert names.field.text() == names.value() == 'Station A section'
        names.field.selectAll()
        QtWidgets.QApplication.clipboard().setText('Wing rib 3')
        QtTest.QTest.keyClick(names.field, QtCore.Qt.Key_V, QtCore.Qt.ControlModifier)
        assert names.field.text() == names.value() == 'Wing rib 3'
        form.deleteLater()

        step('history-nickname-first-and-feature-name-second')
        nick, feature = tree.NICKNAME, tree.FEATURE_NAME
        assert [tree.header().logicalIndex(i) for i in range(4)] == [1, nick, feature, 2]
        assert [tree.headerItem().text(i) for i in (nick, feature)] == ['Nickname', 'Feature name']
        assert tree.treePosition() == nick and tree.isColumnHidden(2)
        header = tree.topLevelItem(0)
        assert header.text(nick) == part_identity.name(owner) and header.text(feature) == part_identity.number(owner)
        assert not header.icon(nick).isNull() and header.icon(1).isNull()
        assert not header.data(nick, panel._PLM_STATUS)
        original = sketches[0].Name, sketches[0].Label
        first = item_for(sketches[0])
        assert first.text(feature) == 'Sketch_01' and not first.icon(nick).isNull()
        assert first.icon(feature).isNull()
        assert item_for(images[0]).text(feature) == 'Ref_Image_01'
        assert item_for(images[1]).text(feature) == 'Ref_Image_02'

        def editor():
            field = tree.findChild(QtWidgets.QLineEdit, 'HistoryNicknameEditor')
            assert field and field.isVisible(), dock.message.text()
            # A hidden desktop can deactivate the window when a popup closes.
            assert field.window().focusWidget() == field, field.window().focusWidget()
            return field

        click_row(sketches[0])
        delay = QtWidgets.QApplication.doubleClickInterval() + 120
        QtTest.QTest.qWait(delay)
        assert not tree.findChild(QtWidgets.QLineEdit, 'HistoryNicknameEditor')
        click_row(sketches[0])
        QtTest.QTest.qWait(delay)
        field = editor()
        assert field.selectedText() == original[1]
        QtTest.QTest.keyClicks(field, 'Guide profile')
        QtTest.QTest.keyClick(field, QtCore.Qt.Key_Return)
        QtTest.QTest.qWait(180)
        first = item_for(sketches[0])
        assert (first.text(nick), first.text(feature)) == ('Guide profile', 'Sketch_01')
        assert (sketches[0].Name, sketches[0].Label) == (original[0], 'Guide profile')
        tree.grab().save(str(output / 'history-nickname-first.png'))
        QtTest.QTest.keyClick(tree, QtCore.Qt.Key_F2)
        field = editor()
        QtTest.QTest.keyClicks(field, 'Discard this')
        QtTest.QTest.keyClick(field, QtCore.Qt.Key_Escape)
        QtTest.QTest.qWait(120)
        assert item_for(sketches[0]).text(nick) == 'Guide profile'
        ui.menu('&Edit', 'Std_Undo')
        QtTest.QTest.qWait(150)
        assert item_for(sketches[0]).text(nick) == sketches[0].Label == original[1]

        step('reorder-selected-history-features')
        click_row(sketches[0])
        click_row(sketches[1], QtCore.Qt.ControlModifier)
        assert all(item_for(obj).isSelected() for obj in sketches[:2])
        ui.drag(tree.viewport(), point(sketches[0]), point(sketches[2], bottom=True))
        reordered = [sketches[2], *sketches[:2], *ordered[3:]]
        assert document.history(doc, owner) == reordered
        assert all(item_for(obj).isSelected() for obj in sketches[:2])
        ui.drag(tree.viewport(), point(sketches[0]), point(solid, bottom=True))
        assert document.history(doc, owner) == reordered
        assert 'depends on' in dock.message.text() and solid.Label in dock.message.text()
        ordered = reordered

        step('fit-history-picker-to-task-window')
        click_row(sketches[2])
        ui.click(dock.group_history)
        QtTest.QTest.qWait(250)
        form, listing, create = task()
        assert listing.count() == 1 and create.isEnabled()
        short = listing.height()
        for obj in ordered[1:]:
            click_row(obj)
        QtTest.QTest.qWait(200)
        assert listing.count() == len(ordered), (listing.count(), len(ordered))
        assert listing.height() > short * 3, (
            short, listing.height(), listing.minimumHeight(), listing.maximumHeight(), listing._fit_limit,
            listing._fit_host.metaObject().className(), listing._fit_host.height(),
            form.height(), form.sizeHint().height(), form.layout().totalHeightForWidth(form.width()),
            form.mapTo(listing._fit_host, QtCore.QPoint()).y())
        assert listing.verticalScrollBar().maximum() > 0
        assert listing.visualItemRect(listing.item(0)).height() * listing.count() > listing.height()
        full = listing.height()
        QtTest.QTest.qWait(250)
        assert abs(listing.height() - full) <= 2, (full, listing.height(), listing._fit_limit)
        dock_bottom = listing._fit_host.contentsRect().bottom()
        footer_bottom = create.mapTo(listing._fit_host, QtCore.QPoint(0, create.height())).y()
        assert 0 <= dock_bottom - footer_bottom <= 80, (dock_bottom, footer_bottom)
        ui.screenshot().save(str(output / 'history-group-list-fit.png'))
        cancel = next(b for b in form.findChildren(QtWidgets.QPushButton) if b.text() == 'Cancel')
        ui.click(cancel)
        QtTest.QTest.qWait(150)
        QtTest.QTest.keyClick(tree, QtCore.Qt.Key_Home)

        step('blocked-history-group')
        click_row(sketches[0])
        ui.click(dock.group_history)
        QtTest.QTest.qWait(250)
        form, listing, create = task()
        assert listing.count() == 1 and listing.item(0).text() == sketches[0].Label
        for obj in (sketches[1], sketches[2], dependent):
            click_row(obj)
        QtTest.QTest.qWait(200)
        assert [listing.item(i).text() for i in range(listing.count())] == [
            obj.Label for obj in (*ordered[:3], dependent)]
        blocked = select_pick(listing, dependent.Label)
        assert 'depends on Fuselage body' in blocked.toolTip(), blocked.toolTip()
        assert blocked.background().color().red() > blocked.background().color().green()
        assert not create.isEnabled()
        row_rect = listing.visualItemRect(blocked)
        sample = listing.viewport().grab().toImage()
        scale = sample.devicePixelRatio()
        color = sample.pixelColor(round((row_rect.left() + .8 * row_rect.width()) * scale),
                                  round(row_rect.center().y() * scale))
        assert color.red() > color.green() and color.red() > color.blue(), color.name()
        ui.screenshot().save(str(output / 'history-group-blocked.png'))
        QtTest.QTest.keyClick(listing, QtCore.Qt.Key_Delete)
        assert listing.count() == 3
        QtTest.QTest.qWait(100)
        select_pick(listing, sketches[0].Label)
        remove = next(b for b in form.findChildren(QtWidgets.QPushButton) if b.text() == 'Remove')
        ui.click(remove)
        assert listing.count() == 2 and not create.isEnabled()
        click_row(sketches[0])
        assert create.isEnabled()
        ui.click(create)
        QtTest.QTest.qWait(250)
        assert history_groups.groups(owner, ordered) == (('History group', tuple(ordered[:3])),)
        assert document.history(doc, owner) == ordered

        step('history-expansion-per-component')
        coordinate_key = ('history-group', panel.identity(owner.Origin), 'Coordinate System')
        axes_key = ('history-group', panel.identity(owner.Origin), 'Axes')
        group_key = ('feature_group', panel.identity(ordered[0]))
        assert not dock._maps[2][group_key].isExpanded()
        assert not dock._maps[2][coordinate_key].isExpanded()
        dock._maps[2][coordinate_key].setExpanded(True)
        dock._maps[2][axes_key].setExpanded(True)
        dock._maps[2][group_key].setExpanded(False)
        editing.edit_file(doc)
        QtTest.QTest.qWait(300)
        assert group_key not in dock._maps[2]
        editing.edit((root.Group[0],))
        QtTest.QTest.qWait(300)
        assert dock._maps[2][coordinate_key].isExpanded()
        assert dock._maps[2][axes_key].isExpanded()
        assert not dock._maps[2][group_key].isExpanded()
        assert document.history(doc, owner) == ordered
        dock._maps[2][group_key].setExpanded(True)
        dock._maps[2][coordinate_key].setExpanded(False)

        def click_eye(item):
            tree.scrollToItem(item)
            QtTest.QTest.qWait(60)
            eye_x = tree.columnViewportPosition(1) + tree.columnWidth(1) // 2
            row_y = tree.visualItemRect(item).center().y()
            ui.click(tree.viewport(), QtCore.QRect(eye_x, row_y, 1, 1))

        def assert_sketch_visibility(expected):
            assert tuple(panel.history_visible(owner, sketch) for sketch in sketches) == expected

        def menu_for(item, expected, choose=None, keyboard=False):
            tree.scrollToItem(item)
            QtTest.QTest.qWait(60)
            rect = tree.visualItemRect(item)
            point = QtCore.QPoint(tree.columnViewportPosition(0) + tree.columnWidth(0) // 2, rect.center().y())

            def trigger():
                if keyboard:
                    ui.click(tree.viewport(), QtCore.QRect(point, QtCore.QSize(1, 1)))
                    QtTest.QTest.keyClick(tree, QtCore.Qt.Key_F10, QtCore.Qt.ShiftModifier)
                else:
                    ui.context_menu(tree.viewport(), point)

            def interact(menu):
                assert menu.objectName() == 'PlusHistoryContextMenu'
                actions = {action.text(): action for action in menu.actions() if not action.isSeparator()}
                assert tuple(actions) == expected, tuple(actions)
                if choose is None:
                    QtTest.QTest.keyClick(menu, QtCore.Qt.Key_Escape)
                else:
                    assert actions[choose].isEnabled(), choose
                    ui.click(menu, menu.actionGeometry(actions[choose]))

            ui.dialog_after(trigger, interact, popup=True)
            QtTest.QTest.qWait(130)

        def pick(world, obj):
            viewport = view.graphicsView().viewport()
            ratio = viewport.devicePixelRatioF()
            x, y = view.getPointOnViewport(world)
            hit = view.getObjectInfo((x, y)) or {}
            assert hit.get('Object') == obj.Name or obj.Name in hit.get('Component', ''), (obj.Name, hit)
            point = QtCore.QPoint(round(x / ratio), round((viewport.height() * ratio - y - 1) / ratio))
            ui.click(viewport, QtCore.QRect(point, QtCore.QSize(1, 1)))
            QtTest.QTest.qWait(160)

        step('viewport-selection-reveals-sketch')
        ui.click(tabs, tabs.tabRect(0))
        pick(App.Vector(-10, 0, 0), station)
        assert dock.tabs.currentIndex() == 2
        assert item_for(station).isSelected()
        assert tree.visualItemRect(item_for(station)).intersects(tree.viewport().rect())
        assert tree.verticalScrollBar().value() > 0
        ui.screenshot().save(str(output / 'history-sketch-selection.png'))

        step('viewport-and-history-image-selection')
        prefs = App.ParamGet('User parameter:BaseApp/Preferences/View')
        prefs.SetUnsigned('SelectionColor', 0xE63084FF)
        prefs.SetUnsigned('HighlightColor', 0x139DFAFF)
        route = item_for(images[0]).data(0, panel._ROLE).selection
        parent = App.getDocument(route[0]).getObject(route[1])
        Gui.Selection.setPreselection(parent, route[2])
        QtTest.QTest.qWait(100)
        outline = dock._image_outline
        assert outline.hover_frame is not None and not outline.frames
        branch = outline.node.getChild(outline.node.getNumChildren() - 1)
        r, g, b = branch.getChild(0).diffuseColor[0].getValue()
        assert r < .1 and .59 < g < .64 and b > .96, (r, g, b)
        Gui.Selection.clearPreselection()
        assert outline.hover_frame is None
        pick(images[0].getGlobalPlacement().Base, images[0])
        assert item_for(images[0]).isSelected()
        assert dock._image_outline.node is not None
        first = dock._image_outline.frames
        frame, = first
        assert abs((App.Vector(*frame[1]) - App.Vector(*frame[0])).Length - 12.) < .001
        assert abs((App.Vector(*frame[2]) - App.Vector(*frame[1])).Length - 6.) < .001
        rect = tree.visualItemRect(item_for(images[1])).intersected(tree.viewport().rect())
        ui.click(tree.viewport(), QtCore.QRect(tree.columnViewportPosition(0) + tree.columnWidth(0) // 2,
                                               rect.center().y(), 1, 1))
        QtTest.QTest.qWait(150)
        assert item_for(images[1]).isSelected()
        assert dock._image_outline.frames and dock._image_outline.frames != first
        ui.screenshot().save(str(output / 'history-image-selection.png'))
        capture = str(output / 'history-image-viewport.png')
        view.saveImage(capture, 800, 520, 'Current')
        pixels = QtGui.QImage(capture).convertToFormat(QtGui.QImage.Format_RGBA8888)
        assert not pixels.isNull()
        data = pixels.constBits()
        selected_color = sum(r > 205 and g < 75 and 105 < b < 160
                             for r, g, b in zip(data[0::4], data[1::4], data[2::4]))
        assert selected_color > 75, f'Expected the configured selection outline, found {selected_color} pixels'
        prefs.SetBool('EnableSelection', False)
        dock.refresh()
        assert not outline.frames
        prefs.SetBool('EnableSelection', True)
        dock.refresh()

        step('hidden-history-selection-color')
        Gui.Selection.clearSelection()
        station.Visibility = images[1].Visibility = False
        doc.recompute()
        dock.refresh()
        QtTest.QTest.qWait(270)
        before = (doc.UndoCount, doc.HasPendingTransaction)
        def selected_pixels(label):
            QtTest.QTest.qWait(340)
            path = str(output / (label+'.png'))
            view.saveImage(path, 800, 520, 'Current')
            shot = QtGui.QImage(path).convertToFormat(QtGui.QImage.Format_RGBA8888)
            rgba = shot.constBits()
            return sum(r > 205 and g < 75 and 105 < blue < 160
                       for r, g, blue in zip(rgba[0::4], rgba[1::4], rgba[2::4]))

        baseline = selected_pixels('no-history-pick')
        click_row(station)
        sketch_pixels = selected_pixels('hidden-sketch')
        assert sketch_pixels > baseline + 24, (sketch_pixels, baseline, item_for(station).isSelected(), dock._selection_refs())
        assert not station.Visibility and not images[1].Visibility
        ui.click(tabs, tabs.tabRect(0))
        QtTest.QTest.qWait(230)
        assert dock._history_preview.node is None
        ui.click(tabs, tabs.tabRect(2))
        QtTest.QTest.qWait(230)
        assert dock._history_preview.node is not None
        click_row(images[1])
        image_pixels = selected_pixels('hidden-image')
        assert image_pixels > baseline + 110, (image_pixels, baseline)
        assert not station.Visibility and not images[1].Visibility
        # Check the tint inside the alpha bounds, not just a rectangle.
        tinted = QtGui.QImage(str(output / 'hidden-image.png'))
        def in_tint(x, y):
            color = tinted.pixelColor(x, y)
            return color.red() > 120 and color.green() < 90 and color.blue() > 50
        assert any(all(in_tint(x+dx, y+dy) for dx, dy in ((0, 0), (-5, 0), (5, 0), (0, -5), (0, 5)))
                   for x in range(10, tinted.width()-10, 10) for y in range(10, tinted.height()-10, 10))

        click_row(station, QtCore.Qt.ControlModifier)
        assert selected_pixels('both-hidden') > image_pixels + 24
        Gui.Selection.clearSelection()
        assert selected_pixels('cleared-hidden') <= baseline + 5
        assert not station.Visibility and not images[1].Visibility
        assert before == (doc.UndoCount, doc.HasPendingTransaction)
        click_row(station)
        QtTest.QTest.qWait(290)
        click_eye(item_for(station))
        QtTest.QTest.qWait(330)
        assert station.Visibility and dock._history_preview.node is None
        Gui.Selection.clearSelection()
        assert station.Visibility
        images[1].Visibility = True
        dock.refresh()
        click_row(images[1])
        QtTest.QTest.qWait(260)

        step('group-reference-images')
        rect = tree.visualItemRect(item_for(images[0]))
        x = tree.columnViewportPosition(0) + tree.columnWidth(0) // 2
        ui.click(tree.viewport(), QtCore.QRect(x, rect.center().y(), 1, 1),
                 modifiers=QtCore.Qt.ControlModifier)
        ui.click(dock.group_history)
        QtTest.QTest.qWait(250)
        _, _, create = task()
        assert create.isEnabled()
        ui.click(create)
        QtTest.QTest.qWait(250)
        assert history_groups.groups(owner, ordered)[-1] == ('Reference images', tuple(images))
        assert document.history(doc, owner) == ordered
        group = item_for(images[0]).parent()
        rect = tree.visualItemRect(group)
        ui.click(tree.viewport(), QtCore.QRect(x, rect.center().y(), 1, 1))
        QtTest.QTest.keyClick(tree, QtCore.Qt.Key_Left)
        assert not group.isExpanded()
        # A viewport pick should reveal the image without saving the reveal
        # as an explicit expansion for the next session.
        group.setExpanded(True)
        group.setExpanded(False)
        pick(App.Vector(29, 5, 10), solid)
        assert item_for(solid).isSelected()
        assert dock._image_outline.node is None
        pick(images[0].getGlobalPlacement().Base, images[0])
        assert item_for(images[0]).parent().isExpanded()
        assert item_for(images[0]).isSelected()

        step('group-single-history-item')
        ui.click(dock.group_history)
        QtTest.QTest.qWait(200)
        form, listing, create = task()
        assert listing.count() == 0
        pick(App.Vector(-10, 0, 0), station)
        assert listing.count() == 1 and create.isEnabled()
        name = form.findChild(QtWidgets.QLineEdit)
        ui.click(name)
        QtTest.QTest.keyClick(name, QtCore.Qt.Key_A, QtCore.Qt.ControlModifier)
        QtTest.QTest.keyClicks(name, 'Single sketch')
        ui.click(create)
        QtTest.QTest.qWait(200)
        assert history_groups.groups(owner, ordered)[-1] == ('Single sketch', (station,))
        assert item_for(station).parent().text(0) == 'Single sketch'

        step('restore-mixed-history-group-visibility')
        group = item_for(sketches[0]).parent()
        assert_sketch_visibility((True, True, True))
        click_eye(item_for(sketches[1]))
        assert_sketch_visibility((True, False, True))
        assert group.toolTip(1).startswith('Hide ')
        click_eye(group)
        assert_sketch_visibility((False, False, False))
        assert group.toolTip(1).startswith('Show ')
        click_eye(group)
        assert_sketch_visibility((True, False, True))
        click_eye(item_for(sketches[0]))
        click_eye(item_for(sketches[1]))
        click_eye(group)
        assert_sketch_visibility((False, False, False))
        click_eye(group)
        assert_sketch_visibility((False, True, True))

        step('save-history-groups')
        names = tuple(sketch.Name for sketch in sketches)
        click_eye(item_for(sketches[0]).parent())
        assert_sketch_visibility((False, False, False))
        ui.menu('&File', 'Std_Save')
        with ZipFile(fixture) as archive:
            xml = archive.read('Document.xml')
            assert all(value in xml for value in (b'PlusHistoryGroups', b'History group', b'Reference images',
                                                  b'Single sketch', b'PlusHistoryGroupVisibility'))
        assert document.history(doc, owner) == ordered

        step('reopen-hidden-history-group')
        Gui.Selection.clearSelection()
        QtTest.QTest.qWait(200)
        undo = doc.UndoCount
        assert not Gui.activeDocument().Modified
        item_for(sketches[0]).parent().setExpanded(True)
        dock._maps[2][coordinate_key].setExpanded(True)
        dock._maps[2][axes_key].setExpanded(True)
        dock._maps[2][coordinate_key].setExpanded(False)
        assert not Gui.activeDocument().Modified and doc.UndoCount == undo
        image_name = images[0].Name
        App.closeDocument(doc_name)
        doc = document.open_document(fixture)
        doc_name = doc.Name
        root = document.validate(doc)
        owner = root.Definitions[0]
        sketches = [doc.getObject(name) for name in names]
        editing.edit((root.Group[0],))
        QtTest.QTest.qWait(250)
        ui.click(tabs, tabs.tabRect(2))
        assert item_for(sketches[0]).parent().isExpanded()
        assert not item_for(doc.getObject(image_name)).parent().isExpanded()
        assert not dock._maps[2][('history-group', panel.identity(owner.Origin), 'Coordinate System')].isExpanded()
        assert dock._maps[2][('history-group', panel.identity(owner.Origin), 'Axes')].isExpanded()
        assert_sketch_visibility((False, False, False))
        click_eye(item_for(sketches[0]).parent())
        assert_sketch_visibility((False, True, True))

        def drag_row(source, target, edge):
            tree.scrollToItem(target)
            tree.scrollToItem(source)
            rect = tree.visualItemRect(target)
            y = {'top': rect.top() + 1, 'center': rect.center().y(), 'bottom': rect.bottom() - 2}[edge]
            column = tree.columnViewportPosition(0) + tree.columnWidth(0) // 2
            start = QtCore.QPoint(column, tree.visualItemRect(source).center().y())
            ui.drag(tree.viewport(), start, QtCore.QPoint(column, y))
            QtTest.QTest.qWait(120)

        def drag_to(obj, target, edge):
            drag_row(item_for(obj), target, edge)

        def group_state():
            order = document.history(doc, owner)
            return order, history_groups.groups(owner, order)

        def undo_drop():
            ui.menu('&Edit', 'Std_Undo')
            QtTest.QTest.qWait(170)

        step('drop-into-history-group-and-undo')
        ordered, original_groups = group_state()
        members = original_groups[0][1]
        group = item_for(members[0]).parent()
        solid = doc.getObject('SupportBody')
        dependent = doc.getObject('IntakeTrim')
        independent = ordered[5]
        undo = doc.UndoCount
        drag_to(dependent, group, 'center')
        assert dependent.Label in dock.message.text() and solid.Label in dock.message.text(), dock.message.text()
        assert group_state() == (ordered, original_groups) and doc.UndoCount == undo
        drag_to(independent, item_for(members[-1]), 'top')
        moved = [*ordered[:2], independent, *ordered[2:5], *ordered[6:]]
        assert group_state()[0] == moved
        assert group_state()[1][0][1] == tuple(moved[:4])
        assert item_for(independent).parent() == item_for(members[0]).parent()
        assert doc.UndoCount == undo + 1
        undo_drop()
        assert group_state() == (ordered, original_groups) and doc.UndoCount == undo

        step('drop-history-members-out-as-one-block')
        click_row(members[1])
        click_row(members[2], QtCore.Qt.ControlModifier)
        assert item_for(members[1]).isSelected() and item_for(members[2]).isSelected()
        drag_to(members[1], item_for(members[0]).parent(), 'top')
        moved = [members[1], members[2], members[0], *ordered[3:]]
        assert group_state() == (moved, ((original_groups[0][0], (members[0],)), *original_groups[1:]))
        assert all(item_for(obj).parent() is None and item_for(obj).isSelected() for obj in members[1:])
        assert doc.UndoCount == undo + 1
        undo_drop()
        assert group_state() == (ordered, original_groups) and doc.UndoCount == undo

        step('add-to-hidden-history-group-without-reordering')
        group = item_for(members[0]).parent()
        click_eye(group)
        snapshot = history_groups.visibility_snapshot(owner)
        click_row(solid)
        undo = doc.UndoCount
        drag_to(solid, group, 'center')
        assert group_state()[0] == ordered
        assert group_state()[1][0][1] == (*members, solid)
        assert not solid.Visibility and doc.UndoCount == undo + 1
        undo_drop()
        assert group_state() == (ordered, original_groups) and doc.UndoCount == undo
        assert solid.Visibility and history_groups.visibility_snapshot(owner) == snapshot
        click_eye(item_for(members[0]).parent())
        assert_sketch_visibility((False, True, True))

        step('drop-last-history-member-out')
        station = doc.getObject('StationLayout')
        click_row(station)
        undo = doc.UndoCount
        drag_to(station, item_for(station).parent(), 'top')
        assert group_state() == (ordered, original_groups[:-1])
        assert item_for(station).parent() is None and doc.UndoCount == undo + 1
        undo_drop()
        assert group_state() == (ordered, original_groups) and doc.UndoCount == undo

        step('move-whole-history-group-by-header')
        group = item_for(members[0]).parent()
        undo = doc.UndoCount
        drag_to(independent, group, 'top')
        preceding = [independent, *ordered[:5], *ordered[6:]]
        assert group_state() == (preceding, original_groups)
        moved = [*ordered[:3], independent, *ordered[3:5], *ordered[6:]]
        baseline = doc.UndoCount
        drag_row(group, item_for(independent), 'top')
        assert group_state() == (moved, original_groups) and doc.UndoCount == baseline + 1
        assert all(item_for(obj).parent() == group for obj in members)
        assert group.isExpanded()
        assert_sketch_visibility((False, True, True))
        drag_row(group, item_for(solid), 'bottom')
        assert solid.Label in dock.message.text() and 'depends on' in dock.message.text(), dock.message.text()
        assert group_state() == (moved, original_groups) and doc.UndoCount == baseline + 1
        undo_drop()
        assert group_state() == (preceding, original_groups) and doc.UndoCount == baseline

        step('move-collapsed-history-group-by-header')
        menu_for(group, ('Edit Group…', 'Hide', 'Collapse', 'Ungroup History Items'), 'Collapse')
        assert not group.isExpanded()
        drag_row(group, item_for(independent), 'top')
        assert group_state() == (moved, original_groups) and doc.UndoCount == baseline + 1
        assert not group.isExpanded()
        undo_drop()
        assert group_state() == (preceding, original_groups) and doc.UndoCount == baseline
        assert not group.isExpanded()
        menu_for(group, ('Edit Group…', 'Hide', 'Expand', 'Ungroup History Items'), 'Expand')
        undo_drop()
        assert group_state() == (ordered, original_groups) and doc.UndoCount == undo

        step('reject-singleton-header-drop-at-another-group')
        history_groups.create(owner, 'Trim sketch', (dependent,))
        dock.refresh()
        trim_group = item_for(dependent).parent()
        singleton = group_state()
        undo = doc.UndoCount
        drag_row(trim_group, group, 'bottom')
        assert solid.Label in dock.message.text() and 'depends on' in dock.message.text(), dock.message.text()
        assert group_state() == singleton and doc.UndoCount == undo
        undo_drop()
        assert group_state() == (ordered, original_groups)

        step('move-several-history-groups-and-undo')
        nearby = tuple(ordered[5:7])
        history_groups.create(owner, 'Nearby sketches', nearby)
        dock.refresh()
        nearby_group = item_for(nearby[0]).parent()
        assert not nearby_group.isExpanded()

        def click_header(item, modifiers=QtCore.Qt.NoModifier):
            tree.scrollToItem(item)
            rect = tree.visualItemRect(item)
            column = tree.columnViewportPosition(0) + tree.columnWidth(0) // 2
            ui.click(tree.viewport(), QtCore.QRect(column, rect.center().y(), 1, 1), modifiers=modifiers)

        click_header(nearby_group)
        click_header(group, QtCore.Qt.ControlModifier)
        assert set(tree.selectedItems()) == {group, nearby_group}
        click_header(group, QtCore.Qt.ControlModifier)
        assert tuple(tree.selectedItems()) == (nearby_group,)
        click_header(group, QtCore.Qt.ControlModifier)
        before_batch = group_state()
        undo = doc.UndoCount
        # Start on the later header even though the earlier group must move first.
        drag_row(nearby_group, item_for(solid), 'top')
        moved = [*members, *nearby, *ordered[3:5], *ordered[7:]]
        assert group_state() == (moved, before_batch[1]) and doc.UndoCount == undo + 1
        assert set(tree.selectedItems()) == {group, nearby_group}
        assert group.isExpanded() and not nearby_group.isExpanded()
        assert all(item_for(obj).parent() == group for obj in members)
        assert all(item_for(obj).parent() == nearby_group and not obj.Visibility for obj in nearby)
        assert_sketch_visibility((False, True, True))

        step('reject-dependency-breaking-history-group-batch')
        drag_row(group, item_for(solid), 'bottom')
        assert solid.Label in dock.message.text() and 'depends on' in dock.message.text(), dock.message.text()
        assert group_state() == (moved, before_batch[1]) and doc.UndoCount == undo + 1
        assert set(tree.selectedItems()) == {group, nearby_group}
        undo_drop()
        assert group_state() == before_batch and doc.UndoCount == undo
        assert set(tree.selectedItems()) == {group, nearby_group}
        assert group.isExpanded() and not nearby_group.isExpanded()
        undo_drop()
        assert group_state() == (ordered, original_groups)

        step('edit-hidden-history-group-from-menu')
        ordered = document.history(doc, owner)
        solid = doc.getObject('SupportBody')
        dependent = doc.getObject('IntakeTrim')
        img_obj = next(obj for obj in ordered if reference_image.is_image(obj))
        group = item_for(sketches[0]).parent()
        click_eye(group)
        hidden_menu = ('Edit Group…', 'Show', 'Collapse', 'Ungroup History Items')
        menu_for(group, hidden_menu, 'Edit Group…', keyboard=True)
        form, listing, save = task('Save Group')
        assert [listing.item(i).text() for i in range(listing.count())] == [obj.Label for obj in ordered[:3]]
        click_row(dependent)
        blocked = select_pick(listing, dependent.Label)
        assert 'depends on Fuselage body' in blocked.toolTip() and not save.isEnabled()
        QtTest.QTest.keyClick(listing, QtCore.Qt.Key_Delete)
        click_row(img_obj)
        occupied = select_pick(listing, img_obj.Label)
        assert 'already belongs to Reference images' in occupied.toolTip() and not save.isEnabled()
        QtTest.QTest.keyClick(listing, QtCore.Qt.Key_Delete)
        click_row(solid)
        assert save.isEnabled()
        name = form.findChild(QtWidgets.QLineEdit)
        ui.click(name)
        QtTest.QTest.keyClick(name, QtCore.Qt.Key_A, QtCore.Qt.ControlModifier)
        QtTest.QTest.keyClicks(name, 'Fuselage setup')
        ui.click(save)
        QtTest.QTest.qWait(250)
        assert ('Fuselage setup', tuple(ordered[:4])) in history_groups.groups(owner, ordered)
        assert document.history(doc, owner) == ordered
        assert not solid.Visibility and item_for(solid).parent() == item_for(sketches[0]).parent()
        menu_for(item_for(solid).parent(), hidden_menu, 'Show')
        assert_sketch_visibility((False, True, True))
        assert solid.Visibility
        ui.menu('&File', 'Std_Save')
        with ZipFile(fixture) as archive:
            xml = ElementTree.fromstring(archive.read('Document.xml'))
        records = xml.findall(".//Property[@name='PlusHistoryGroups']/StringList/String")
        assert ['Fuselage setup', [document._history_key(obj) for obj in ordered[:4]]] in [
            json.loads(record.attrib['value']) for record in records]

        step('remove-history-group-members')
        solid_menu = ('Edit Feature', 'Rename', 'Appearance…', 'Hide', 'Edit Group…', 'Delete')
        sketch_menu = ('Edit Sketch', 'Rename', 'Show', 'Edit Group…', 'Delete')
        menu_for(item_for(sketches[0]), sketch_menu, 'Rename')
        QtTest.QTest.keyClicks(editor(), 'Temporary')
        QtTest.QTest.keyClick(editor(), QtCore.Qt.Key_Return)
        QtTest.QTest.qWait(150)
        assert item_for(sketches[0]).text(nick) == 'Temporary'
        QtTest.QTest.keyClick(tree, QtCore.Qt.Key_F2)
        QtTest.QTest.keyClick(editor(), QtCore.Qt.Key_Backspace)
        QtTest.QTest.keyClick(editor(), QtCore.Qt.Key_Return)
        QtTest.QTest.qWait(150)
        assert item_for(sketches[0]).text(nick) == item_for(sketches[0]).text(feature)
        for commit in (False, True):
            menu_for(item_for(solid), solid_menu, 'Edit Group…')
            form, listing, save = task('Save Group')
            select_pick(listing, solid.Label)
            remove = next(b for b in form.findChildren(QtWidgets.QPushButton) if b.text() == 'Remove')
            ui.click(remove)
            assert listing.count() == 3 and save.isEnabled()
            done = save if commit else next(b for b in form.findChildren(QtWidgets.QPushButton)
                                            if b.text() == 'Cancel')
            ui.click(done)
            QtTest.QTest.qWait(200)
            assert ('Fuselage setup', tuple(ordered[:3 if commit else 4])) in history_groups.groups(owner, ordered)
            assert (item_for(solid).parent() is None) == commit
            assert document.history(doc, owner) == ordered

        step('history-context-menus-by-type')
        header = tree.topLevelItem(0)
        menu_for(header, ('Rename', 'Copy Part Number', 'Appearance…'))
        coordinate = tree.topLevelItem(1)
        coord_state = 'Collapse' if coordinate.isExpanded() else 'Expand'
        coordinate_row = coordinate.data(0, panel._ROLE)
        coord_visibility = panel.history_row_visible(owner, coordinate_row)
        menu_for(coordinate, (('Show' if coord_visibility is not True else 'Hide'), coord_state))
        coordinate.setExpanded(True)
        axes = next(coordinate.child(i) for i in range(coordinate.childCount()) if coordinate.child(i).text(0) == 'Axes')
        axes.setExpanded(True)
        x_axis = axes.child(0)
        axis_state = panel.history_row_visible(owner, x_axis.data(0, panel._ROLE))
        menu_for(x_axis, ('Hide' if axis_state else 'Show',))
        xy = next(obj for obj in owner.Origin.OriginFeatures if obj.Role == 'XY_Plane')
        datum = planes.save(doc, [(xy, '')], offset=10.)
        datum.Visibility = True
        first_measurement = measurements.save(doc, owner, [(solid, 'Edge1')], 'Length', 'mm')
        measurements.save(doc, owner, [(solid, 'Edge2')], 'Length', 'mm')
        QtTest.QTest.qWait(200)
        menu_for(item_for(datum), ('Edit Feature', 'Rename', 'Hide', 'Group History Items…', 'Delete'))
        menu_for(item_for(first_measurement), ('Edit Measurement…', 'Rename', 'Hide', 'Delete Measurement'))
        menu_for(item_for(first_measurement).parent(), ('Hide', 'Collapse'))
        menu_for(item_for(img_obj), ('Edit Reference Image…', 'Rename', 'Hide', 'Edit Group…', 'Delete'))
        click_row(dependent)
        click_row(datum, QtCore.Qt.ControlModifier)
        menu_for(item_for(datum), ('Hide', 'Group History Items…', 'Delete'))
        group = item_for(sketches[0]).parent()
        menu_for(group, ('Edit Group…', 'Hide', 'Collapse', 'Ungroup History Items'), 'Collapse')
        assert not group.isExpanded()
        menu_for(group, ('Edit Group…', 'Hide', 'Expand', 'Ungroup History Items'), 'Ungroup History Items')
        assert item_for(sketches[0]).parent() is None and doc.getObject(sketches[0].Name) == sketches[0]
        step('reference-image-before-attached-plane')
        with document.transaction(doc, 'Unrelated feature between plane and image'):
            gap = owner.newObject('Sketcher::SketchObject', 'OrderGap')
            gap.Visibility = False
        attached = reference_image.save(doc, filename, datum, 24, 12,
                                        reference_image.defaults(), result_name='Side scan')
        QtTest.QTest.qWait(370)
        dock.refresh()

        def blocked_drop(feature, target, edge):
            click_row(feature)
            QtTest.QTest.qWait(210)
            tree.scrollToItem(item_for(target))
            tree.scrollToItem(item_for(feature))
            QtTest.QTest.qWait(150)
            rect = tree.visualItemRect(item_for(target))
            point = QtCore.QPoint(tree.columnViewportPosition(0) + tree.columnWidth(0) // 2,
                                  rect.top() + 1 if edge == 'top' else rect.bottom() - 2)
            tree.payload = dock.prepare_history_move((item_for(feature).data(0, panel._ROLE),))
            try:
                position, group, _ = tree._drop_target(point, tree.payload.sequence)
                assert tree._drop_blocked(position, group), 'Dependency violation marked as a legal drop'
            finally:
                tree._finish_drag()
            messages = []
            watcher = QtCore.QTimer()
            def read_warning():
                popup = QtWidgets.QApplication.activeModalWidget()
                if isinstance(popup, QtWidgets.QMessageBox):
                    messages.append((popup.icon(), popup.text()))
                    if feature == attached:
                        popup.grab().save(str(output / 'reference-image-order.png'))
                    popup.accept()
            watcher.timeout.connect(read_warning)
            watcher.start(140)
            try:
                drag_to(feature, item_for(target), edge)
                QtTest.QTest.qWait(490)
            finally:
                watcher.stop()
            assert len(messages) == 1 and messages[0][0] == QtWidgets.QMessageBox.Warning, messages
            notice = messages[0][1]
            assert notice == dock.message.text() and dock.message.isVisible(), (notice, dock.message.text())
            assert 'attached to plane' in notice and attached.Label in notice and datum.Label in notice, notice
            assert attached.AttachmentSupport[0][0] == datum
            return notice

        # This drop crosses independent items. Stop at the nearest legal row.
        original_order = document.history(doc, owner)
        snapshot = doc.UndoCount
        report = blocked_drop(attached, datum, 'top')
        order = document.history(doc, owner)
        assert order.index(attached) == order.index(datum) + 1
        assert original_order.index(datum) < original_order.index(gap) < original_order.index(attached)
        assert order.index(gap) > order.index(attached) and 'immediately after' in report, report
        assert doc.UndoCount == snapshot + 1
        snapshot = doc.UndoCount
        for feature, target, edge in ((attached, datum, 'top'), (datum, attached, 'bottom')):
            assert 'unchanged' in blocked_drop(feature, target, edge)
            assert document.history(doc, owner) == order and doc.UndoCount == snapshot

        step('move-image-with-private-offset-plane')
        # A private support can have the same nickname as a different,
        # earlier History plane. Only the actual links constrain this drop.
        private = planes.save(doc, [(xy, '')], offset=-20.)
        with document.transaction(doc, 'Mark feature-local plane'):
            private.addProperty('App::PropertyBool', 'PlusLocalPlane', 'Plane')
            private.PlusLocalPlane = True
            private.Label = datum.Label
            private.Visibility = False
        floating = reference_image.save(doc, filename, private, 24, 12,
                                        reference_image.defaults(), result_name='Front view')
        QtTest.QTest.qWait(330)
        dock.refresh()
        start_order = document.history(doc, owner)
        visible = document.history_rows(doc, owner)
        assert private not in visible and datum in visible
        click_row(floating)
        QtTest.QTest.qWait(230)
        snapshot = doc.UndoCount
        drag_to(floating, item_for(datum), 'top')
        QtTest.QTest.qWait(340)
        moved = document.history(doc, owner)
        assert moved.index(private) + 1 == moved.index(floating) == moved.index(datum) - 1, dock.message.text()
        assert not dock.message.text() and doc.UndoCount == snapshot + 1
        assert floating.AttachmentSupport[0][0] == private and not private.Visibility
        undo_drop()
        assert document.history(doc, owner) == start_order
        assert floating.AttachmentSupport[0][0] == private
        with document.transaction(doc, 'Change support to reference public plane'):
            private.PlaneReferences = [(datum, [''])]
            doc.recompute()
        rows = document.history_rows(doc, owner)
        assert datum in document._history_dependencies(owner, rows)[floating]
        assert private not in document._history_dependencies(owner, rows)[floating]

        step('double-click-nickname-opens-sketch')
        tree.scrollToItem(item_for(sketches[0]))
        QtTest.QTest.qWait(150)
        hit = QtCore.QRect(point(sketches[0]), QtCore.QSize(1, 1))
        ui.click(tree.viewport(), hit)
        ui.click(tree.viewport(), hit, double=True)
        QtTest.QTest.qWait(950)
        assert Gui.activeDocument().getInEdit().Object == sketches[0]
        controls = next(w for w in ui.main.findChildren(QtWidgets.QDialogButtonBox, 'SketchOperationControls')
                        if w.isVisible())
        ui.click(controls.button(QtWidgets.QDialogButtonBox.Close))
        QtTest.QTest.qWait(800)
        assert not Gui.activeDocument().getInEdit()
    except Exception:
        ui.screenshot().save(str(output / 'history-group-failure.png'))
        raise
    finally:
        if panel._panel._history_group_task is not None:
            panel._panel._history_group_task.reject()
        if doc_name in App.listDocuments():
            App.closeDocument(doc_name)
