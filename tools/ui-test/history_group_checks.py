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

        def task():
            form = ui.main.findChild(QtWidgets.QWidget, 'PlusHistoryGroupTask')
            assert form is not None and form.isVisible(), dock.message.text()
            return form, form.findChild(QtWidgets.QListWidget), next(
                button for button in form.findChildren(QtWidgets.QPushButton) if button.text() == 'Create Group')

        def change_check(listing, label):
            item, = listing.findItems(label, QtCore.Qt.MatchExactly)
            rect = listing.visualItemRect(item).intersected(listing.viewport().rect())
            ui.click(listing.viewport(), rect)
            QtTest.QTest.keyClick(listing, QtCore.Qt.Key_Space)
            return item

        step('blocked-history-group')
        ui.click(dock.group_history)
        QtTest.QTest.qWait(250)
        form, listing, create = task()
        for obj in (*sketches, dependent):
            blocked = change_check(listing, obj.Label)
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
        change_check(listing, dependent.Label)
        assert create.isEnabled()
        ui.click(create)
        QtTest.QTest.qWait(250)
        assert history_groups.groups(owner, ordered) == (('History group', tuple(sketches)),)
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

        step('save-history-groups')
        ui.menu('&File', 'Std_Save')
        with ZipFile(fixture) as archive:
            xml = archive.read('Document.xml')
            assert all(value in xml for value in (b'PlusHistoryGroups', b'History group', b'Reference images'))
        assert document.history(doc, owner) == ordered
    except Exception:
        ui.main.grab().save(str(output / 'history-group-failure.png'))
        raise
    finally:
        if panel._panel._history_group_task is not None:
            panel._panel._history_group_task.reject()
        App.closeDocument(doc.Name)
