# SPDX-License-Identifier: LGPL-2.1-or-later
"""Exercise nearby Sketcher picks and label editing with isolated fixtures."""
import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore, QtGui, QtTest, QtWidgets
from freecad_plus import document, ui_modes


def check_nearby_selection(ui, output, progress):
    import Part, Sketcher
    from freecad_plus import editing
    doc = document.new_document('Nearby picks')
    wait = QtTest.QTest.qWait
    try:
        owner = editing.edit((document.validate(doc).Group[0],))
        s = owner.newObject('Sketcher::SketchObject', 'Sketch')
        v = App.Vector
        s.addGeometry(Part.LineSegment(v(-40, 0, 0), v(40, 0, 0)), False)
        s.addGeometry(Part.LineSegment(v(0, -35, 0), v(0, 35, 0)), True)
        s.addGeometry(Part.Circle(v(10, 0, 0), v(0, 0, 1), 10), False)
        s.addConstraint(Sketcher.Constraint('Distance', 0, 80.0))
        s.addConstraint(Sketcher.Constraint('Horizontal', 0))
        doc.recompute()
        gui = Gui.activeDocument()
        assert gui.setEdit(s.Name)
        wait(850)
        view = gui.activeView()
        view.fitAll()
        wait(550)
        group = ui.main.findChild(QtWidgets.QGroupBox, 'PlusLocalDimensions')
        listing = ui.main.findChild(QtWidgets.QListWidget, 'listWidgetConstraints')
        assert group and group.title() == 'Local variables', group
        grid = group.findChild(QtWidgets.QTableWidget)
        assert grid.rowCount() == 1 and grid.item(0, 0).text() == 'L1'
        assert listing and listing.item(0).isHidden() and not listing.item(1).isHidden()
        ui.click(grid.viewport(), grid.visualItemRect(grid.item(0, 2)))
        QtTest.QTest.keyClick(grid, QtCore.Qt.Key_F2)
        wait(120)
        field = grid.findChild(QtWidgets.QLineEdit)
        assert field and field.isVisible()
        QtTest.QTest.keyClick(field, QtCore.Qt.Key_A, QtCore.Qt.ControlModifier)
        QtTest.QTest.keyClicks(field, '8 cm')
        QtTest.QTest.keyClick(field, QtCore.Qt.Key_Return)
        wait(510)
        assert s.Constraints[0].PresentationUnit == 'cm' and abs(s.getDatum(0).Value - 80) < 1e-6
        assert listing.item(0).isHidden() and not listing.item(1).isHidden()
        group.grab().save(str(output / 'local.png'))
        vp = view.graphicsView().viewport()

        def project(x, y):
            px, py = view.getPointOnViewport(gui.EditingTransform.multVec(v(x, y, 0)))
            d = vp.devicePixelRatioF()
            return QtCore.QPoint(round(px / d), round(vp.height() - (py + 1) / d))

        def move(pt):
            move = QtGui.QMouseEvent(QtCore.QEvent.MouseMove, QtCore.QPointF(pt), QtCore.QPointF(vp.mapToGlobal(pt)), QtCore.Qt.NoButton, QtCore.Qt.NoButton, QtCore.Qt.NoModifier)
            QtWidgets.QApplication.sendEvent(vp, move)
            wait(130)

        def choose(pt, title, tag):
            progress(output, 'step', action=tag)
            move(pt)

            def inspect(menu):
                entries = [a for a in menu.actions() if a.isVisible()]
                with (output / 'choices.txt').open('a') as f:
                    print(tag, [a.text() for a in entries], file=f)
                assert entries and entries[0].text() == 'Select…'
                QtTest.QTest.keyClick(menu, QtCore.Qt.Key_Down)
                QtTest.QTest.keyClick(menu, QtCore.Qt.Key_Right)
                wait(250)
                sub = QtWidgets.QApplication.activePopupWidget()
                assert sub != menu
                opts = [a.text() for a in sub.actions()]
                with (output / 'choices.txt').open('a') as f:
                    print(opts, file=f)
                assert not any((' px' in label for label in opts))
                sub.grab().save(str(output / (tag + '.png')))
                if tag == 'crossing':
                    assert opts.index('Line 1') < opts.index('Circle 3') and opts.index('Construction line 2') < opts.index('Vertical axis'), opts
                    assert len(opts) == len(set(opts))
                    assert {'Line 1', 'Construction line 2', 'Circle 3', 'Origin', 'Horizontal axis', 'Vertical axis'} <= set(opts), opts
                if not title:
                    QtTest.QTest.keyClick(sub, QtCore.Qt.Key_Escape)
                    QtTest.QTest.keyClick(menu, QtCore.Qt.Key_Escape)
                else:
                    assert title in opts, opts
                    action = sub.actions()[opts.index(title)]
                    loc = sub.actionGeometry(action).center()
                    event = QtGui.QMouseEvent(QtCore.QEvent.MouseMove, QtCore.QPointF(loc), QtCore.QPointF(sub.mapToGlobal(loc)), QtCore.Qt.NoButton, QtCore.Qt.NoButton, QtCore.Qt.NoModifier)
                    QtWidgets.QApplication.sendEvent(sub, event)
                    wait(260)
                    pre = Gui.Selection.getPreselection()
                    with (output / 'choices.txt').open('a') as f:
                        print('hover', pre.SubElementNames, file=f)
                    expected = {'Circle 3': 'Edge3', 'Horizontal axis': 'H_Axis', 'Origin': 'RootPoint'}[title]
                    assert sub.activeAction() == action
                    assert any((name.split('.')[-1] == expected for name in pre.SubElementNames)), (pre.SubElementNames, expected)
                    ui.click(sub, sub.actionGeometry(action))
            ui.dialog_after(lambda: ui.click(vp, QtCore.QRect(pt, QtCore.QSize(1, 1)), button=QtCore.Qt.RightButton), inspect, popup=True)
            wait(300)
            names = [n.split('.')[-1] for e in Gui.Selection.getSelectionEx() for n in e.SubElementNames]
            with (output / 'choices.txt').open('a') as f:
                print('picked', names, file=f)
            return names

        def distance_gate(offset, within):
            pt = project(-22, 0) + QtCore.QPoint(0, offset)
            move(pt)

            def inspect(menu):
                texts = [a.text() for a in menu.actions()]
                with (output / 'choices.txt').open('a') as f:
                    print('offset', offset, texts[:2], file=f)
                QtTest.QTest.keyClick(menu, QtCore.Qt.Key_Escape)
                assert ('Select…' in texts) == within, (offset, texts)
            ui.dialog_after(lambda: ui.click(vp, QtCore.QRect(pt, QtCore.QSize(1, 1)), button=QtCore.Qt.RightButton), inspect, popup=True)
            wait(170)
        distance_gate(8, True)
        distance_gate(13, False)
        assert choose(project(0, 0) + QtCore.QPoint(4, -2), 'Circle 3', 'crossing') == ['Edge3']
        assert choose(project(14, 0), None, 'dismiss') == ['Edge3']
        assert choose(project(14, 0), 'Horizontal axis', 'axis') == ['H_Axis']
        assert choose(project(0, 0), 'Origin', 'origin') == ['RootPoint']
        gui.resetEdit()
    finally:
        App.closeDocument(doc.Name)


def check_reference_label(ui, output, progress):
    from freecad_plus import editing, panel, reference_image, reference_image_task, document
    W = QtWidgets
    K = QtCore.Qt
    Q = QtTest.QTest
    wait = Q.qWait

    def step(name):
        progress(output, 'step', action=name)
    pref = App.ParamGet('User parameter:BaseApp/Preferences/General')
    for key in ui_modes.KEYS:
        pref.SetInt(key, 0)
    ui_modes.apply_modes()
    ui.main.showMaximized()
    doc = document.new_document('Rename fixture')
    try:
        root = document.validate(doc)
        owner = root.Definitions[0]
        editing.edit((root.Group[0],))
        pic = QtGui.QImage(80, 40, QtGui.QImage.Format_ARGB32)
        pic.fill(QtGui.QColor('#739bb1'))
        src = str(output / 'disposable.png')
        assert pic.save(src)
        obj = reference_image.save(doc, src, None, 20, 10, reference_image.defaults(), result_name='Wing side view')
        if 'PlusHistoryNickname' not in obj.PropertiesList:
            obj.addProperty('App::PropertyString', 'PlusHistoryNickname', 'History')
        obj.PlusHistoryNickname = 'Old nickname'
        obj.setEditorMode('PlusHistoryNickname', 2)
        doc.recompute()
        document.save_document(doc, output / 'Reference starting point.cadprt')
        ident = (obj.Name, obj.ID, obj.ImageName, obj.XSize, obj.YSize, str(obj.Placement))
        dock = panel._panel
        wait(450)
        tabs = dock.tabs.tabBar()
        ui.click(tabs, tabs.tabRect(2))
        wait(390)
        tree = dock.trees[2]

        def item():
            return dock._maps[2]['history', panel.identity(obj)]

        def verify(label):
            wait(420)
            assert item().text(0) == obj.Label == label, (item().text(0), obj.Label, label)
            assert item().text(tree.FEATURE_NAME) == 'Ref_Image_01'
            assert (obj.Name, obj.ID, obj.ImageName, obj.XSize, obj.YSize, str(obj.Placement)) == ident, ident

        def rename(text):
            field = tree.findChild(W.QLineEdit, 'HistoryNicknameEditor')
            assert field and field.isVisible(), dock.message.text()
            Q.keyClicks(field, text)
            Q.keyClick(field, K.Key_Return)

        def menu(action):
            tree.scrollToItem(item())
            pt = tree.visualItemRect(item()).center()
            pt.setX(tree.columnViewportPosition(0) + 82)

            def choose(popup):
                actions = {a.text(): a for a in popup.actions()}
                assert action in actions, actions.keys()
                popup.grab().save(str(output / 'image-menu.png'))
                ui.click(popup, popup.actionGeometry(actions[action]))
            ui.dialog_after(lambda: ui.context_menu(tree.viewport(), pt), choose, popup=True)
            wait(260)
        step('legacy-image-and-rename')
        verify('Wing side view')
        menu('Rename')
        rename('Pilot reference')
        verify('Pilot reference')
        ui.menu('&Edit', 'Std_Undo')
        verify('Wing side view')
        ui.menu('&Edit', 'Std_Redo')
        verify('Pilot reference')
        step('change-data-label')
        with document.transaction(doc, 'Disposable native label'):
            obj.Label = 'Native label'
        verify('Native label')
        menu('Rename')
        rename('Station planes')
        verify('Station planes')
        step('edit-result-name')
        menu('Edit Reference Image…')
        task = reference_image_task._active
        assert task and task.names.field.text() == obj.Label
        field = task.names.field
        box = field.parentWidget()
        while box and (not isinstance(box, W.QScrollArea)):
            box = box.parentWidget()
        if box:
            vp = box.viewport()
            for _ in range(8):
                pos = field.mapTo(vp, field.rect().center())
                if vp.rect().contains(pos):
                    break
                pos = vp.rect().center()
                evt = QtGui.QWheelEvent(QtCore.QPointF(pos), QtCore.QPointF(vp.mapToGlobal(pos)), QtCore.QPoint(), QtCore.QPoint(0, -480), K.NoButton, K.NoModifier, K.NoScrollPhase, False)
                W.QApplication.sendEvent(vp, evt)
                wait(110)
        ui.click(field)
        Q.keyClick(field, K.Key_A, K.ControlModifier)
        Q.keyClicks(field, 'Right wing detail')
        wait(450)
        assert field.text() == 'Right wing detail'
        assert task.shared_panel.completion.done.isEnabled(), task.form.status.text()
        ui.click(task.shared_panel.completion.done)
        wait(530)
        assert task.closed, task.form.status.text()
        verify('Right wing detail')
        ui.screenshot().save(str(output / 'synchronized.png'))
        step('reopen-image-label')
        filename = output / 'Image label.cadprt'
        document.save_document(doc, filename)
        App.closeDocument(doc.Name)
        doc = document.open_document(filename)
        obj = doc.getObject(ident[0])
        editing.edit((document.validate(doc).Group[0],))
        wait(400)
        ui.click(tabs, tabs.tabRect(2))
        verify('Right wing detail')
    finally:
        if reference_image_task._active:
            reference_image_task._active.reject()
        App.closeDocument(doc.Name)
