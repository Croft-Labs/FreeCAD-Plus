# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native reference image crop workflow in a disposable part."""
from pathlib import Path

import FreeCAD as App
from PySide6 import QtCore, QtGui, QtTest, QtWidgets

from freecad_plus import document, editing, panel, reference_image, reference_image_task


def check_reference_crop(ui, output, progress):
    def step(action):
        progress(output, 'action_started', action=action)

    image = QtGui.QImage(64, 32, QtGui.QImage.Format_RGBA8888)
    image.fill(QtCore.Qt.transparent)
    painter = QtGui.QPainter(image)
    painter.fillRect(16, 8, 32, 16, QtGui.QColor('#91a7bc'))
    painter.end()
    filename = str(output / 'reference-crop-source.png')
    assert image.save(filename)
    doc = document.new_document('Disposable reference crop')
    fixture = output / 'Cropped reference.cadprt'
    try:
        root = document.validate(doc)
        owner = root.Definitions[0]
        editing.edit((root.Group[0],))
        original = reference_image.read_image(filename)
        state = dict(reference_image.defaults(), anchor=[.18, .67], custom=True,
                     position=[14., -8., 4.], rotation=[6., 13., 24.])
        feature = reference_image.save(doc, filename, None, 24., 12., state)
        name = feature.Name
        full = feature.Placement
        original_bytes = Path(feature.ImageFile).read_bytes()
        document.save_document(doc, fixture)
        dock = panel._panel

        def reveal(widget):
            parent = widget.parentWidget()
            while parent is not None:
                if isinstance(parent, QtWidgets.QScrollArea):
                    parent.ensureWidgetVisible(widget)
                parent = parent.parentWidget()
            QtTest.QTest.qWait(70)

        def click(widget):
            reveal(widget)
            ui.click(widget)

        def open_crop(target='menu'):
            QtTest.QTest.qWait(200)
            dock.refresh()
            ui.click(dock.tabs.tabBar(), dock.tabs.tabBar().tabRect(2))
            tree = dock.trees[2]
            row = dock._maps[2][('history', panel.identity(feature))]
            tree.scrollToItem(row)
            rect = tree.visualItemRect(row).intersected(tree.viewport().rect())
            x = tree.columnViewportPosition(0) + tree.columnWidth(0) // 2
            point = QtCore.QPoint(x, rect.center().y())

            def edit_image(menu):
                action = next(item for item in menu.actions() if item.text() == 'Edit Reference Image…')
                ui.click(menu, menu.actionGeometry(action))

            if target == 'menu':
                ui.dialog_after(lambda: ui.context_menu(tree.viewport(), point), edit_image, popup=True)
            else:
                cell = tree.visualRect(tree.indexFromItem(row, tree.FEATURE_NAME))
                if target == 'icon':
                    cell = tree.visualRect(tree.indexFromItem(row, tree.NICKNAME))
                    cell.setWidth(tree.style().pixelMetric(QtWidgets.QStyle.PM_SmallIconSize))
                hit = cell.intersected(tree.viewport().rect())
                ui.click(tree.viewport(), hit)
                ui.click(tree.viewport(), hit, double=True)
            QtTest.QTest.qWait(180)
            task = reference_image_task._active
            assert task and task.overlay, (dock.message.text(), task.form.status.text() if task else '')
            click(task.crop_section.header)
            QtTest.QTest.qWait(100)
            assert task.crop_section.header.isChecked() and task.overlay, task.form.status.text()
            return task

        def assert_full():
            assert 'crop' not in reference_image.settings(feature)
            assert (feature.XSize.Value, feature.YSize.Value) == (24., 12.)
            assert (feature.Placement.Base - full.Base).Length < 1e-7
            assert Path(feature.ImageFile).read_bytes() == original_bytes

        def assert_crop(margins):
            state = reference_image.settings(feature)
            assert tuple(state['crop']) == margins
            assert Path(reference_image.source_file(feature)).read_bytes() == original_bytes
            left, right, top, bottom = margins
            width, height = 64 - left - right, 32 - top - bottom
            raster = reference_image.read_image(feature.ImageFile)
            assert raster.size() == QtCore.QSize(width, height)
            assert raster == original.copy(left, top, width, height)
            assert abs(feature.XSize.Value - 24. * width / 64) < 1e-7
            assert abs(feature.YSize.Value - 12. * height / 32) < 1e-7
            for x, y in ((0, 0), (width, 0), (width, height), (0, height)):
                retained = feature.Placement.multVec(App.Vector((x - width / 2) * 24 / 64,
                                                                 (height / 2 - y) * 12 / 32, 0))
                source = full.multVec(App.Vector((left + x - 32) * 24 / 64, (16 - top - y) * 12 / 32, 0))
                assert (retained - source).Length < 1e-7, (retained, source)

        step('drag-reference-crop-edges')
        task = open_crop()
        view = task.view
        viewport = view.graphicsView().viewport()
        ratio = viewport.devicePixelRatioF()

        def point(u, v=.5):
            world = full.multVec(App.Vector((u - .5) * 24., (v - .5) * 12., 0.))
            x, y = view.getPointOnViewport(world)
            return QtCore.QPoint(round(x / ratio), round((viewport.height() * ratio - y - 1) / ratio))

        drags = (
            ((0., .5), (1 / 8, .5), (8, 0, 0, 0)),
            ((1., .5), (7 / 8, .5), (8, 8, 0, 0)),
            ((.5, 1.), (.5, 15 / 16), (8, 8, 2, 0)),
            ((.5, 0.), (.5, 1 / 8), (8, 8, 2, 4)),
        )
        for start, end, expected in drags:
            start = point(*start)
            end = point(*end)
            ui.drag(viewport, start, end)
            QtTest.QTest.qWait(150)
            assert task.margins() == expected, (start, end, expected, task.margins(), task.form.status.text())

        step('trim-transparent-reference-margins')
        click(task.form.trim_crop)
        QtTest.QTest.qWait(140)
        assert task.margins() == (16, 16, 8, 8)
        assert task.form.crop_kept.text() == '32 × 16 px retained' and task.overlay
        assert_full()

        ui.drag(viewport, point(16 / 64), point(21 / 64))
        QtTest.QTest.qWait(160)
        assert task.margins() == (21, 16, 8, 8), (task.margins(), task.form.status.text())
        ui.screenshot().save(str(output / 'reference-crop-controls.png'))
        view.saveImage(str(output / 'reference-crop-viewport.png'), 1000, 640, 'Current')
        top = task.form.margins[2]
        click(top.lineEdit())
        top.lineEdit().selectAll()
        QtTest.QTest.keyClicks(top.lineEdit(), '10')
        QtTest.QTest.keyClick(top.lineEdit(), QtCore.Qt.Key_Tab)
        QtTest.QTest.qWait(100)
        assert task.margins() == (21, 16, 10, 8)
        done = task.shared_panel.completion.done
        top.setValue(28)
        QtTest.QTest.qWait(100)
        assert not done.isEnabled() and 'at least one pixel' in task.form.crop_status.text()
        top.setValue(10)
        QtTest.QTest.qWait(100)
        undo = doc.UndoCount
        click(task.shared_panel.completion.cancel)
        assert doc.UndoCount == undo and reference_image_task._active is None
        assert_full()

        step('save-crop-as-one-undo-step')
        task = open_crop('feature')
        task.set_crop((21, 16, 10, 8))
        QtTest.QTest.qWait(100)
        click(task.shared_panel.completion.done)
        QtTest.QTest.qWait(160)
        assert reference_image_task._active is None, task.form.status.text()
        assert doc.UndoCount == undo + 1
        assert_crop((21, 16, 10, 8))
        ui.menu('&Edit', 'Std_Undo')
        QtTest.QTest.qWait(150)
        assert doc.UndoCount == undo
        assert_full()
        assert doc.RedoCount == 1
        doc.redo()
        doc.recompute()
        QtTest.QTest.qWait(150)
        assert doc.UndoCount == undo + 1
        assert_crop((21, 16, 10, 8))
        ui.menu('&File', 'Std_Save')
        App.closeDocument(doc.Name)
        doc = document.open_document(fixture)
        root = document.validate(doc)
        editing.edit((root.Group[0],))
        feature = doc.getObject(name)
        QtTest.QTest.qWait(220)
        assert_crop((21, 16, 10, 8))

        step('reset-crop-from-reopened-embedded-source')
        task = open_crop('icon')
        assert task.margins() == (21, 16, 10, 8)
        click(task.form.reset_crop)
        QtTest.QTest.qWait(130)
        assert task.margins() == (0, 0, 0, 0)
        assert task.form.crop_kept.text() == '64 × 32 px retained'
        click(task.shared_panel.completion.apply)
        QtTest.QTest.qWait(160)
        assert reference_image_task._active is task and not task.filename
        assert task.margins() == (0, 0, 0, 0) and not task.crop_section.header.isChecked()
        assert_full()
        assert 'OriginalImageFile' not in feature.PropertiesList
        click(task.shared_panel.completion.cancel)
        ui.menu('&Edit', 'Std_Undo')
        QtTest.QTest.qWait(150)
        assert_crop((21, 16, 10, 8))

        step('retain-pixel-position-on-flipped-attachment')
        owner = root.Definitions[0]
        yz = next(plane for plane in owner.Origin.OriginFeatures if plane.Role == 'YZ_Plane')
        state = dict(reference_image.defaults(), position=[14., -8., 4.], rotation=[0., 0., 24.], flip=True)
        feature = reference_image.save(doc, filename, yz, 24., 12., state)
        full = feature.Placement
        margins = (3, 9, 7, 11)
        reference_image.save(doc, feature.ImageFile, yz, 24., 12., dict(state, crop=margins), feature=feature)
        assert feature.MapMode == 'ObjectXY' and feature.AttachmentSupport[0][0] == yz
        assert_crop(margins)
    except Exception:
        ui.screenshot().save(str(output / 'reference-crop-failure.png'))
        raise
    finally:
        if reference_image_task._active is not None:
            reference_image_task._active.reject()
        try:
            App.closeDocument(doc.Name)
        except ReferenceError:
            pass
