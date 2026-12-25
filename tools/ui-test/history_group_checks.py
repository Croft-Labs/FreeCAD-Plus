# SPDX-License-Identifier: LGPL-2.1-or-later
"""History grouping and viewport selection via the disposable UI harness."""
from zipfile import ZipFile

import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore, QtGui, QtTest, QtWidgets

from freecad_plus import document, editing, history_groups, panel, reference_image


def check_history_groups(ui, output, progress):
    def step(action):
        progress(output, 'action_started', action=action)

    doc = document.new_document('Disposable History groups')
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
        image = QtGui.QImage(64, 32, QtGui.QImage.Format_RGB32)
        image.fill(QtGui.QColor('#91a7bc'))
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
            ui.click(tree.viewport(), QtCore.QRect(point(obj), QtCore.QSize(1, 1)), modifiers=modifiers)

        def task():
            form = ui.main.findChild(QtWidgets.QWidget, 'PlusHistoryGroupTask')
            assert form is not None and form.isVisible(), dock.message.text()
            return form, form.findChild(QtWidgets.QListWidget), next(
                button for button in form.findChildren(QtWidgets.QPushButton) if button.text() == 'Create Group')

        def select_pick(listing, label):
            item, = listing.findItems(label, QtCore.Qt.MatchExactly)
            rect = listing.visualItemRect(item).intersected(listing.viewport().rect())
            ui.click(listing.viewport(), rect)
            return item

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
        click_row(sketches[2])
        QtTest.QTest.keyClick(tree, QtCore.Qt.Key_A, QtCore.Qt.ControlModifier)
        QtTest.QTest.qWait(200)
        assert listing.count() == len(ordered)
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
        ui.main.grab().save(str(output / 'history-group-list-fit.png'))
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
        ui.main.grab().save(str(output / 'history-group-blocked.png'))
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
        ui.main.grab().save(str(output / 'history-sketch-selection.png'))

        step('viewport-and-history-image-selection')
        pick(images[0].getGlobalPlacement().Base, images[0])
        assert item_for(images[0]).isSelected()
        assert dock._image_outline.node is not None
        first = dock._image_outline.frames
        rect = tree.visualItemRect(item_for(images[1])).intersected(tree.viewport().rect())
        ui.click(tree.viewport(), QtCore.QRect(tree.columnViewportPosition(0) + tree.columnWidth(0) // 2,
                                               rect.center().y(), 1, 1))
        QtTest.QTest.qWait(150)
        assert item_for(images[1]).isSelected()
        assert dock._image_outline.frames and dock._image_outline.frames != first
        ui.main.grab().save(str(output / 'history-image-selection.png'))
        capture = str(output / 'history-image-viewport.png')
        view.saveImage(capture, 800, 520, 'Current')
        pixels = QtGui.QImage(capture).convertToFormat(QtGui.QImage.Format_RGBA8888)
        assert not pixels.isNull()
        data = pixels.constBits()
        orange = sum(r > 210 and 80 < g < 190 and b < 90 for r, g, b in zip(data[0::4], data[1::4], data[2::4]))
        assert orange > 75, f'Expected an orange image outline, found {orange} orange pixels'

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

        step('save-history-groups')
        ui.menu('&File', 'Std_Save')
        with ZipFile(fixture) as archive:
            xml = archive.read('Document.xml')
            assert all(value in xml for value in (b'PlusHistoryGroups', b'History group', b'Reference images',
                                                  b'Single sketch'))
        assert document.history(doc, owner) == ordered
    except Exception:
        ui.main.grab().save(str(output / 'history-group-failure.png'))
        raise
    finally:
        if panel._panel._history_group_task is not None:
            panel._panel._history_group_task.reject()
        App.closeDocument(doc.Name)
