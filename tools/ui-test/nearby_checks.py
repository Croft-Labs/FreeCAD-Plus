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

        def move(pt, widget=vp):
            move = QtGui.QMouseEvent(QtCore.QEvent.MouseMove, QtCore.QPointF(pt), QtCore.QPointF(widget.mapToGlobal(pt)), QtCore.Qt.NoButton, QtCore.Qt.NoButton, QtCore.Qt.NoModifier)
            QtWidgets.QApplication.sendEvent(widget, move)
            wait(130)

        def sample(pt, tag):
            frame = ui.screenshot()
            scale = vp.devicePixelRatioF()
            p = vp.mapTo(ui.main, pt)
            crop = frame.copy(round(p.x() * scale) - 10, round(p.y() * scale) - 10, 21, 21)
            crop.save(str(output / (tag + '.png')))
            return crop.pixelColor(10, 10).name()

        def choose(pt, title, tag, probe=None):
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
                    if title.startswith('Constraint'):
                        suffix = '(Constraint ' + title.removeprefix('Constraint') + ')'
                        title_match = next((text for text in opts if text.endswith(suffix)), None)
                        assert title_match, (title, opts)
                    else:
                        title_match = title
                    assert title_match in opts, opts
                    action = sub.actions()[opts.index(title_match)]
                    loc = sub.actionGeometry(action).center()
                    event = QtGui.QMouseEvent(QtCore.QEvent.MouseMove, QtCore.QPointF(loc), QtCore.QPointF(sub.mapToGlobal(loc)), QtCore.Qt.NoButton, QtCore.Qt.NoButton, QtCore.Qt.NoModifier)
                    QtWidgets.QApplication.sendEvent(sub, event)
                    wait(260)
                    pre = Gui.Selection.getPreselection()
                    with (output / 'choices.txt').open('a') as f:
                        print('hover', pre.SubElementNames, file=f)
                    expected = {
                        'Circle 3': 'Edge3', 'Line 7': 'Edge7', 'Point 7': 'Vertex7',
                        'Horizontal axis': 'H_Axis', 'Origin': 'RootPoint',
                    }.get(title, title)
                    assert sub.activeAction() == action
                    assert any((name.split('.')[-1] == expected for name in pre.SubElementNames)), (pre.SubElementNames, expected)
                    if tag == 'endpoint':
                        assert sample(pt, 'endpoint-hover') != idle
                    if tag == 'joint':
                        assert sample(pt, 'joint-hover') != idle
                    if tag == 'block':
                        assert sample(line_probe, 'block-hover') != line_idle
                    if probe:
                        if tag in ('InternalAlignment', 'Weight', 'SnellsLaw'):
                            ui.screenshot().save(str(output / (tag + '-preview.png')))
                        targets, baseline, previews = probe
                        previews.extend(pixels(pt) for pt in targets)
                        changes = [sum(a != b for a, b in zip(base, preview))
                                   for preview, base in zip(previews, baseline)]
                        with (output / 'matrix.txt').open('a') as report:
                            print(tag, title_match, changes, file=report)
                        assert all(changes[:-1]) and not changes[-1], (tag, 'hover', changes)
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
        Gui.Selection.clearSelection()
        s.addGeometry(Part.LineSegment(v(-32, 17, 0), v(-14, 17, 0)), False)
        s.addGeometry(Part.LineSegment(v(-14, 17, 0), v(-8, 26, 0)), False)
        s.addConstraint(Sketcher.Constraint('Coincident', 3, 2, 4, 1))
        s.addConstraint(Sketcher.Constraint('Block', 3))
        spline = Part.BSplineCurve()
        spline.interpolate([v(9, 20, 0), v(17, 24, 0), v(28, 16, 0), v(36, 20, 0)])
        s.addGeometry(spline, False)
        s.addConstraint(Sketcher.Constraint('Block', 5))
        # Put another stroke directly under the Block glyph at both zooms.
        s.addGeometry(Part.LineSegment(v(-23, 10, 0), v(-23, 24, 0)), False)
        doc.recompute()
        assert gui.setEdit(s.Name)
        wait(650)
        view = gui.activeView()
        vp = view.graphicsView().viewport()
        view.fitAll()
        wait(450)
        joint = project(-14, 17)
        line = project(-23, 17)
        move(project(-25, 28))
        ui.screenshot().save(str(output / 'constraints-rest.png'))
        idle = sample(joint, 'joint-rest')
        line_probe = project(-18, 17)
        line_idle = sample(line_probe, 'line-rest')
        move(joint)
        assert sample(joint, 'joint-direct') != idle
        ui.click(vp, QtCore.QRect(joint, QtCore.QSize(1, 1)))
        wait(180)
        move(project(-25, 28))
        assert sample(joint, 'joint-click') != idle
        assert choose(joint, 'Constraint3', 'joint') == ['Constraint3']
        move(project(-25, 28))
        assert sample(joint, 'joint-selected') == idle
        Gui.Selection.clearSelection()
        move(project(-25, 28))
        assert choose(joint, 'Point 7', 'endpoint') == ['Vertex7']
        move(project(-25, 28))
        assert sample(joint, 'endpoint-selected') != idle
        Gui.Selection.clearSelection()
        def click_block(anchor, expected, probe):
            # Find the red icon in the live framebuffer near its intended anchor.
            Gui.Selection.clearSelection()
            move(project(-25, 28))
            frame = ui.screenshot()
            scale = vp.devicePixelRatioF()
            center = vp.mapTo(ui.main, anchor)
            hits = []
            for dx in range(-25, 26):
                for dy in range(-25, 26):
                    color = frame.pixelColor(round((center.x() + dx) * scale),
                                             round((center.y() + dy) * scale))
                    if color.red() > 200 and color.green() < 90 and color.blue() < 90:
                        hits.append((dx, dy))
            assert hits, (expected, anchor)
            offset = QtCore.QPoint(*(round(sum(values) / len(hits)) for values in zip(*hits)))
            target = anchor + offset
            rest = sample(probe, expected + '-rest')
            move(target)
            preview = sample(probe, expected + '-hover')
            pre = Gui.Selection.getPreselection()
            assert [n.split('.')[-1] for n in pre.SubElementNames] == [expected], expected
            assert preview != rest, (expected, 'hover', rest, preview)
            ui.screenshot().save(str(output / (expected + '-highlight.png')))
            ui.click(vp, QtCore.QRect(target, QtCore.QSize(1, 1)))
            wait(200)
            picked = [n.split('.')[-1] for entry in Gui.Selection.getSelectionEx()
                      for n in entry.SubElementNames]
            assert picked == [expected], (expected, picked, offset)
            # Do not move off the symbol before checking restoration.
            clicked = sample(probe, expected + '-clicked')
            assert clicked == rest, (expected, 'after click', rest, clicked)
            ui.screenshot().save(str(output / (expected + '-picked.png')))
            return target

        symbol = click_block(line, 'Constraint4', project(-18, 17))
        Gui.Selection.clearSelection()
        move(project(-25, 28))
        # No mouse move between the preview and the next press.
        # Exercise both directions as well as a click on empty canvas.
        crossing = project(-23, 12)
        blank = project(-25, 28)
        for previous, anchor, before, expected in (
            (symbol, crossing, 'Constraint4', ['Edge7']),
            (crossing, symbol, 'Edge7', ['Constraint4']),
            (symbol, blank, 'Constraint4', []),
        ):
            ui_click = QtCore.QRect(anchor, QtCore.QSize(1, 1))
            move(previous)
            pre = Gui.Selection.getPreselection()
            assert any(s.endswith('.' + before) or s == before for s in pre.SubElementNames), before
            ui.click(vp, ui_click)
            wait(250)
            picked = [n.split('.')[-1] for e in Gui.Selection.getSelectionEx()
                      for n in e.SubElementNames]
            assert picked == expected, (before, expected, picked)
            Gui.Selection.clearSelection()
            move(blank)
        assert choose(symbol, 'Constraint4', 'symbol-over-line') == ['Constraint4']
        assert choose(symbol, 'Line 7', 'line-under-symbol') == ['Edge7']
        Gui.Selection.clearSelection()
        move(project(-25, 28))
        knots = spline.getKnots()
        mid = spline.value((knots[0] + knots[-1]) / 2)
        click_block(project(9, 20), 'Constraint5', project(mid.x, mid.y))
        Gui.Selection.clearSelection()
        move(project(-25, 28))
        assert choose(line, 'Constraint4', 'block') == ['Constraint4']
        assert sample(line_probe, 'line-selected') == line_idle
        assert choose(project(9.3, 20.4), 'Constraint5', 'spline-block') == ['Constraint5']
        move(project(-25, 28))
        ui.screenshot().save(str(output / 'blocked-sketch.png'))
        gui.resetEdit()
        s.Visibility = False
        s = owner.newObject('Sketcher::SketchObject', 'ConstraintMatrix')

        def segment(x, y, x2, y2):
            return s.addGeometry(Part.LineSegment(v(x, y, 0), v(x2, y2, 0)), False)

        def circle(x, y, radius):
            return s.addGeometry(Part.Circle(v(x, y, 0), v(0, 0, 1), radius), False)

        cases = []

        def case(kind, args, pick, *targets):
            index = s.addConstraint(Sketcher.Constraint(kind, *args))
            cases.append((kind, index, pick, targets))

        # Each fixture has a distinct body and a known probe away from its icon.
        a = segment(-70, 42, -70, 58)
        case('Vertical', (a,), (-70, 45), (-70, 55))
        a = segment(-45, 43, -29, 51)
        b = segment(-45, 51, -29, 59)
        case('Parallel', (a, b), (-41, 45), (-33, 49), (-33, 57))
        a = circle(-7, 50, 6)
        b = segment(-17, 44, 4, 44)
        case('Tangent', (a, b), (-14, 44), (-7, 56), (1, 44))
        a = segment(17, 42, 33, 50)
        case('DistanceX', (a, 1, a, 2, 16.), (17, 42), (33, 50))
        a = segment(48, 42, 54, 58)
        case('DistanceY', (a, 1, a, 2, 16.), (48, 42), (54, 58))
        a = segment(-75, 13, -59, 29)
        case('Angle', (a, .7853981633974483), (-71, 17), (-63, 25))
        a = segment(-46, 14, -30, 14)
        b = segment(-36, 19, -36, 30)
        case('Perpendicular', (a, b), (-43, 14), (-33, 14), (-36, 25))
        a = circle(-9, 21, 7)
        case('Radius', (a, 7.), (-16, 21), (-9, 28))
        a = segment(15, 15, 27, 15)
        b = segment(15, 24, 27, 24)
        case('Equal', (a, b), (18, 15), (24, 15), (24, 24))
        a = segment(48, 21, 56, 29)
        b = segment(43, 21, 62, 21)
        case('PointOnObject', (a, 1, b), (48, 21), (48, 21), (57, 21))
        a = segment(-74, -18, -73, -10)
        b = segment(-56, -18, -55, -10)
        c = segment(-65, -18, -66, -25)
        case('Symmetric', (a, 1, b, 1, c, 1), (-74, -18), (-56, -18), (-65, -18))
        a = circle(-36, -16, 7)
        case('Diameter', (a, 14.), (-43, -16), (-36, -9))
        a = segment(-15, -24, -9, -16)
        b = segment(-9, -16, -3, -8)
        c = segment(-19, -16, 2, -16)
        s.addConstraint(Sketcher.Constraint('Coincident', a, 2, b, 1))
        s.addConstraint(Sketcher.Constraint('PointOnObject', a, 2, c))
        case('SnellsLaw', (a, 2, b, 1, c, 1.), (-12, -20), (-12, -20), (-6, -12), (-16, -16))
        ellipse = s.addGeometry(Part.Ellipse(v(21, -16, 0), 9, 5), False)
        s.exposeInternalGeometry(ellipse)
        align = next(i for i, con in enumerate(s.Constraints)
                     if con.Type == 'InternalAlignment' and con.Second == ellipse)
        # Use distinct locations on the ellipse and its major axis, away
        # from the overlapping minor-axis endpoint used for right-click.
        cases.append(('InternalAlignment', align, (21, -11), [(26.4, -12), (15, -16)]))
        spline = Part.BSplineCurve()
        spline.buildFromPolesMultsKnots([v(43, -23, 0), v(49, -9, 0), v(57, -9, 0),
                                         v(63, -23, 0)], [4, 4], [0., 1.], False, 3)
        curve = s.addGeometry(spline, False)
        s.exposeInternalGeometry(curve)
        helper = next(i for i in range(curve + 1, s.GeometryCount)
                      if s.Geometry[i].TypeId == 'Part::GeomCircle')
        weights = [i for i, con in enumerate(s.Constraints) if con.Type == 'Weight']
        weight = weights[0] if weights else s.addConstraint(Sketcher.Constraint('Weight', helper, 1.))
        center = spline.value(.5)
        cases.append(('Weight', weight, (43, -23), [(center.x, center.y)]))
        # Keep one unrelated curve under observation for every preview.
        segment(15, -36, 31, -36)
        doc.recompute()
        assert s.solve() == 0
        assert gui.setEdit(s.Name)
        wait(700)
        view = gui.activeView()
        vp = view.graphicsView().viewport()
        view.fitAll()
        wait(500)
        ui.screenshot().save(str(output / 'matrix.png'))
        def pixels(xy):
            frame = view.getViewer().grabFramebuffer()
            pos = project(*xy)
            scale = vp.devicePixelRatioF()
            x, y = round(pos.x() * scale), round(pos.y() * scale)
            return [frame.pixelColor(x + dx, y + dy).rgb() for dx in range(-3, 4)
                    for dy in range(-3, 4)]

        def check_pick(kind, index, anchor, probes):
            Gui.Selection.clearSelection()
            move(project(34, 32))
            wait(180)
            targets = (*probes, (23, -36))
            before = [pixels(pt) for pt in targets]
            target = 'Constraint' + str(index + 1)
            previews = []
            picked = choose(project(*anchor), target, kind, (targets, before, previews))
            assert picked == [target], (target, picked)
            after = [pixels(pt) for pt in targets]
            return before == after

        # Dimension arrows and selected constraint symbols can overlap the
        # measured pixels. Repeat those picks on the same disposable geometry
        # with only the overlay hidden, and require an exact color match.
        repeat = []
        for fixture in cases:
            if not check_pick(*fixture):
                repeat.append(fixture)
        if repeat:
            Gui.Selection.clearSelection()
            s.setVisibility([item[1] for item in repeat], False)
            doc.recompute()
            wait(450)
            for fixture in repeat:
                assert check_pick(*fixture), (fixture[0], 'geometry kept the preview')
        Gui.Selection.clearSelection()
        move(project(34, 32))
        listing = ui.main.findChild(QtWidgets.QListWidget, 'listWidgetConstraints')
        assert listing
        row = listing.item(0)
        listing.scrollToItem(row)
        wait(250)
        cell = listing.visualItemRect(row)
        assert listing.isVisible() and cell.isValid() and not row.isHidden()
        spot = (-70, 55)
        normal = pixels(spot)
        move(cell.center(), listing.viewport())
        wait(200)
        assert pixels(spot) != normal, 'Vertical constraint row hover'
        ui.click(listing.viewport(), cell)
        wait(250)
        assert pixels(spot) == normal, 'Vertical constraint row click'
        assert any(n.endswith('Constraint1') for e in Gui.Selection.getSelectionEx()
                   for n in e.SubElementNames)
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
        step('switch-history-transaction')
        def switch(button, trigger=None):
            def choose(box):
                assert isinstance(box, W.QMessageBox), box
                assert box.defaultButton().text() == 'Stay'
                box.grab().save(str(output / (button + '.png')))
                ui.click(next(b for b in box.buttons() if b.text() == button))
            ui.dialog_after(trigger or (lambda: dock._edit_clicked(item())), choose)
            wait(350)

        App.setActiveTransaction('Show Fuselage side contours')
        obj.Visibility = True
        switch('Stay')
        assert App.getActiveTransaction() and not reference_image_task._active
        switch('Keep changes and open')
        assert not App.getActiveTransaction() and reference_image_task._active
        reference_image_task._active.reject()
        wait(400)
        App.setActiveTransaction('Hide image')
        obj.Visibility = False
        switch('Discard changes and open')
        assert not App.getActiveTransaction() and reference_image_task._active
        reference_image_task._active.reject()
        wait(350)
        assert obj.Visibility
        step('switch-viewport-transaction')
        import Part
        sketch = editing.new_sketch(doc)
        sketch.addGeometry(Part.LineSegment(App.Vector(-25, 20, 0), App.Vector(25, 20, 0)), False)
        doc.recompute()
        view = Gui.activeDocument().activeView()
        view.viewTop()
        view.fitAll()
        wait(450)
        viewport = view.graphicsView().viewport()
        scale = viewport.devicePixelRatioF()
        x, y = view.getPointOnViewport(sketch.getGlobalPlacement().multVec(App.Vector(7, 20, 0)))
        hit = view.getObjectInfo((x, y))
        assert hit and hit.get('Object') == sketch.Name, (str(hit), sketch.Name, x, y)
        center = QtCore.QPoint(round(x / scale), round(viewport.height() - (y + 1) / scale))
        App.setActiveTransaction('Show sketch')
        switch('Stay', lambda: Q.mouseDClick(viewport, K.LeftButton, K.NoModifier, center))
        assert App.getActiveTransaction() and not reference_image_task._active
        App.closeActiveTransaction(False)
        step('exit-sketch-empty-visibility')
        editing.edit_feature(doc, sketch)
        wait(650)
        gui = Gui.activeDocument()
        assert gui.getInEdit()
        gui.resetEdit()
        wait(650)
        assert not gui.getInEdit() and not Gui.Control.activeDialog()
        assert not App.getActiveTransaction(), App.getActiveTransaction()
        with document.visibility_transaction(doc, 'Hide Fuselage side contours'):
            sketch.Visibility = sketch.Visibility
        assert not doc.HasPendingTransaction and not App.getActiveTransaction(), App.getActiveTransaction()
        outer = App.setActiveTransaction('Live sketch operation')
        try:
            with document.visibility_transaction(doc, 'Show sketch'):
                sketch.Visibility = sketch.Visibility
            assert App.getActiveTransaction()[1] == outer
        finally:
            App.closeActiveTransaction(False, outer)
        step('switch-hidden-task')
        reference_image_task.show()
        wait(350)
        previous = reference_image_task._active
        step('switch-cancel-refused')
        def refuse():
            previous.reject = lambda: False
            try:
                switch('Cancel current task and open')
            finally:
                del previous.reject
        def acknowledge(box):
            assert isinstance(box, W.QMessageBox) and obj.Label in box.text()
            ui.click(box.buttons()[0])
        ui.dialog_after(refuse, acknowledge)
        assert reference_image_task._active is previous and not previous.closed
        switch('Cancel current task and open')
        assert previous.closed and reference_image_task._active.feature == obj
        reference_image_task._active.reject()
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
