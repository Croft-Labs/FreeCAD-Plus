# SPDX-License-Identifier: LGPL-2.1-or-later
"""Check startup, project navigation, and the saved PLM revision workflow."""

import json
import os
from pathlib import Path
import shutil
import sys
from xml.etree import ElementTree as ET


def seed(executable, profile, output, state, fixture, *, first_project=False, project_actions=False,
         latest_child=None):
    target = profile / "user.cfg"
    tree = ET.parse(target) if target.exists() else ET.ElementTree(ET.Element("FCParameters"))

    def group(*names):
        parent = tree.getroot()
        for name in ("Root", *names):
            element = parent.find(f"./FCParamGroup[@Name='{name}']")
            parent = element if element is not None else ET.SubElement(parent, "FCParamGroup", Name=name)
        return parent

    storage = group("BaseApp", "Preferences", "Mod", "FreeCADPlus", "CroftPLM")
    ET.SubElement(storage, "FCBool", Name="Enabled", Value="0" if state == "unconfigured" else "1")
    ET.SubElement(storage, "FCBool", Name="Startup", Value="0")
    start = group("BaseApp", "Preferences", "Mod", "Start")
    ET.SubElement(start, "FCBool", Name="ShowOnStartup", Value="0")
    if state != "unconfigured":
        vault, database = output / "Vault", output / "catalog.sqlite"
        ET.SubElement(storage, "FCText", Name="Vault").text = str(vault)
        ET.SubElement(storage, "FCText", Name="Database").text = str(database)
    if state == "configured":
        app = executable.parent.parent
        dlls = [os.add_dll_directory(str(app / name)) for name in ("bin", "lib")] if os.name == "nt" else []
        sys.path.insert(0, str(app / "Mod" / "FreeCADPlus"))
        isolated = {"LOCALAPPDATA": profile / "local", "FREECAD_USER_HOME": profile,
                    "FREECAD_USER_DATA": profile / "data", "FREECAD_USER_TEMP": profile / "temp"}
        previous = {key: os.environ.get(key) for key in isolated}
        os.environ.update({key: str(path) for key, path in isolated.items()})
        try:
            from croft_plm import Catalog
            from freecad_plus import external, plm
            fixture = fixture.resolve()
            graph = external.archive_graph(fixture) if first_project or project_actions else {fixture: {}}
            for path in graph:
                copied = output / path.relative_to(fixture.parent)
                copied.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, copied)
            source = output / fixture.name
            assembly = source if len(graph) > 1 else None
            if assembly:
                assert len(graph) == 2, "The project fixture requires one airframe dependency."
                source = output / next(path.relative_to(fixture.parent) for path in graph if path != fixture)
            with Catalog(database, vault) as catalog:
                batch = plm.prepare(catalog, [source])
                part = batch[0].part_id
                old = catalog.check_in(batch, note="Disposable original")[part]
                later = source
                if latest_child:
                    # Model the P-51 sequence in the disposable catalog. Only the
                    # two versions compared below need distinct native archives.
                    old = catalog.release([old])[old]
                    for _ in range(5):
                        draft = plm.prepare(catalog, [source], bases={part: old})
                        old = catalog.check_in(draft, note="Disposable history")[part]
                    later = output / "follow-up" / source.name
                    later.parent.mkdir()
                    shutil.copyfile(latest_child, later)
                recent_batch = plm.prepare(catalog, [later], bases={part: old})
                new = catalog.check_in(recent_batch, note="Disposable follow-up")[part]
                assert old != new
                recent = catalog.revision(new)
                expected = {"old": old, "new": new, "number": recent["part_number"]}
                opened = [old]
                if project_actions:
                    from croft_plm.workspace import Workspace

                    assert assembly, "Provide a saved assembly with one child."
                    expected["saved_sha"] = catalog.revision(old)["sha256"]
                    expected["latest_sha"] = recent["sha256"]
                    expected["saved_label"] = catalog.revision(old)["label"]
                    expected["latest_label"] = recent["label"]
                    expected["next_label"] = "V01-G" if latest_child else "V00-C"
                    expected["release_label"] = "V02" if latest_child else "V01"
                    if latest_child:
                        assert expected["saved_sha"] != expected["latest_sha"]

                    def save_root(base=None):
                        batch = plm.prepare(catalog, assembly, pins={part: old}, bases=base)
                        rid = batch[0].part_id
                        return rid, catalog.check_in(batch, note="Disposable assembly")[rid]

                    top, a = save_root()
                    _, b = save_root({top: a})
                    Workspace(catalog).pin("P-51", b)
                    _, root = save_root({top: b})
                    expected["project_root"] = root
                    expected["root_number"] = catalog.revision(root)["part_number"]
                elif first_project:
                    if assembly:
                        batch = plm.prepare(catalog, assembly, pins={part: new})
                        root = catalog.check_in(batch, note="Disposable project assembly")[batch[0].part_id]
                    else:
                        root = seed_p51_assembly(catalog, source, output, part, new)
                    opened.extend([root, new])
                    expected["project_root"] = root
                    expected["open_saved_assembly"] = assembly is not None
                ET.SubElement(storage, "FCText", Name="Recent_" + catalog.workspace.replace("-", "")).text = json.dumps(opened)
                (output / "expected-recent.json").write_text(
                    json.dumps(expected), encoding="utf-8",
                )
        finally:
            for key, value in previous.items():
                if value is None:
                    del os.environ[key]
                else:
                    os.environ[key] = value
            for handle in dlls:
                handle.close()
    tree.write(target, encoding="utf-8", xml_declaration=True)


def seed_p51_assembly(catalog, source, output, part, revision):
    import FreeCAD as App
    from freecad_plus import document, hierarchy, plm

    child = document.open_document(source, hidden=True)
    parent = document.new_document("P51Project", split=True)
    root = document.validate(parent).Definitions[0]
    root.Label = "P-51"
    root_id = root.PlusPartId
    path = output / "P-51.cadprt"
    try:
        document.save_document(parent, path)
        hierarchy.add_child(root, document.validate(child).Definitions[0])
        document.save_document(parent)
    finally:
        App.closeDocument(parent.Name)
        App.closeDocument(child.Name)
    batch = plm.prepare(catalog, path, pins={part: revision})
    return catalog.check_in(batch, note="Disposable project assembly")[root_id]


def verify_selected_tabs(ui, screenshot, output):
    """Catch solid-color labels in the saved screenshot, away from borders and icons."""
    from PySide6 import QtCore, QtGui, QtWidgets

    scale = ui.main.devicePixelRatioF()
    samples = []
    for bar in ui.main.findChildren(QtWidgets.QTabBar):
        index = bar.currentIndex()
        if not bar.isVisible() or bar.window() != ui.main or index < 0 or not bar.tabText(index).strip():
            continue
        rect = bar.tabRect(index)
        if not bar.visibleRegion().contains(rect.center()):
            continue
        origin = bar.mapTo(ui.main, rect.topLeft()) * scale
        tab = screenshot.copy(QtCore.QRect(origin, rect.size() * scale))
        w, h = tab.width(), tab.height()
        middle = tab.copy(w // 4, h // 4, w // 2, h // 2).convertToFormat(QtGui.QImage.Format_Grayscale8)
        rows = middle.constBits()
        stride = middle.bytesPerLine()
        pixels = b"".join(rows[y:y + middle.width()] for y in range(0, len(rows), stride))
        samples.append({"rect": [origin.x(), origin.y(), w, h], "min": min(pixels), "max": max(pixels)})

    (output / "selected-tabs.json").write_text(json.dumps(samples, indent=2), encoding="utf-8")
    assert samples, "No selected tabs visible in the P-51 window"
    for sample in samples:
        assert sample["max"] > sample["min"], f"Selected tab label area is a solid color: {sample}"


def verify_p51_snapshot(ui, area, output):
    import FreeCAD as App
    import FreeCADGui as Gui
    import Sketcher
    from PySide6 import QtCore, QtGui
    from freecad_plus import panel
    from pivy import coin

    sub = area.activeSubWindow()
    assert sub.property("FreeCADPlusSavedRevision"), sub.windowTitle()
    assert panel._panel is not None and panel._panel.recovery_actions.isHidden(), (
        panel._panel.message.text() if panel._panel else "Components panel unavailable")
    view = Gui.activeDocument().activeView()
    viewport = view.graphicsView().viewport()
    scale = viewport.devicePixelRatioF()
    origin = viewport.mapTo(ui.main, QtCore.QPoint()) * scale
    frame = view.getViewer().grabFramebuffer()
    expected = QtCore.QSize(int(viewport.width() * scale), int(viewport.height() * scale))
    assert not frame.isNull() and frame.size() == expected, (frame.size(), expected)
    assert frame.save(str(output / "p51-viewport.png"))
    path = output / "plm-p51-open.png"
    assert ui.screenshot().save(str(path))
    after = view.getViewer().grabFramebuffer()
    screenshot = QtGui.QImage(str(path))
    captured = screenshot.copy(QtCore.QRect(origin, frame.size()))
    scan = coin.SoGetBoundingBoxAction(coin.SbViewportRegion(800, 600))
    scan.apply(view.getSceneGraph())
    extent = tuple(scan.getBoundingBox().getSize())
    camera = view.getCameraNode()
    height = camera.height.getValue() if hasattr(camera, "height") else None
    (output / "p51-view-diagnostics.json").write_text(
        json.dumps({"camera_height": height, "scene_extent": extent,
                    "viewport_pixels": [origin.x(), origin.y(), frame.width(), frame.height()],
                    "device_pixel_ratio": scale, "screenshot_matches": captured == frame,
                    "frame_unchanged": after == frame}, indent=2), encoding="utf-8")
    assert captured == frame, "Saved P-51 screenshot differs from the native viewport"
    assert after == frame, "Screenshot changed the P-51 framebuffer"
    verify_selected_tabs(ui, screenshot, output)
    assert max(extent) > 100, f"The saved P-51 airframe is missing from the scene: {extent}"
    assert height is None or height > 100, f"Fit All did not frame the P-51 airframe: {height}"
    # A late-loaded source can resolve successfully after an erroneous first
    # lookup. Inspect both the restore diagnostics and the final native links.
    links = []
    for doc in App.ActiveDocument.getDependentDocuments():
        for sketch in doc.Objects:
            if not sketch.isDerivedFrom("Sketcher::SketchObject"):
                continue
            for source, subs in getattr(sketch, "PlusIntersectionSources", ()):
                if not source.isDerivedFrom("Sketcher::SketchObject"):
                    continue
                assert "Invalid" not in sketch.State and "Invalid" not in source.State
                for sub in subs:
                    assert any(owner == source and sub in elements for owner, elements in sketch.ExternalGeometry)
                    assert source.getSubObject(sub) is not None
                    links.append([sketch.Name, source.Name, sub])
    (output / "sketch-restore.json").write_text(
        json.dumps({"module": str(Sketcher.__file__), "links": links}, indent=2), encoding="utf-8")
    messages = (output / "freecad.log").read_text(encoding="utf-8", errors="replace")
    assert "cannot find subname" not in messages, "Sketcher reported an unresolved subname during project open"


def seed_through_component(catalog, output, expected):
    """Create a disposable split component with a five-anchor, four-span cubic."""
    import FreeCAD as App
    import Part
    from freecad_plus import document, plm

    doc = document.new_document("Through Point Fixture", split=True)
    try:
        owner, = document.validate(doc).Definitions
        sketch = owner.newObject("Sketcher::SketchObject", "DisposableSpline")
        points = [App.Vector(x, y, 0) for x, y in ((-4, -1), (-2, 2), (-.8, -1.5), (1.6, 1.5), (3.7, -1))]
        poles = [points[0]]
        tangents = [(points[min(i + 1, 4)] - points[max(i - 1, 0)]) / 6 for i in range(5)]
        for i in range(4):
            poles.extend((points[i] + tangents[i], points[i + 1] - tangents[i + 1], points[i + 1]))
        curve = Part.BSplineCurve()
        curve.buildFromPolesMultsKnots(poles, [4, 3, 3, 3, 4], [0., 1., 2., 3., 4.], False, 3)
        sketch.addGeometry(curve, False)
        doc.recompute()
        path = output / "ThroughFixture.cadprt"
        document.save_document(doc, path)
        batch = plm.prepare(catalog, [path])
        revision = catalog.check_in(batch, note="Disposable child spline")[owner.PlusPartId]
        expected["new"] = revision
        expected["number"] = catalog.revision(revision)["part_number"]
    finally:
        App.closeDocument(doc.Name)


def edit_child_spline(ui, dock, sketch, step, offset=None, *, save_in_sketch=False):
    """Open History in the assembly view; optionally drag the middle through point."""
    import FreeCADGui as Gui
    from PySide6 import QtCore as C, QtGui as G, QtTest, QtWidgets as W
    from component_checks import item_for

    def widget(kind, name):
        return next(w for w in ui.main.findChildren(kind, name) if w.isVisible())

    area = ui.main.findChild(W.QMdiArea)
    host = area.activeSubWindow()
    windows = len(area.subWindowList())
    was_modified = Gui.activeDocument().Modified
    step("open-child-sketch" if offset is None else "move-child-through-point")
    tabs = dock.tabs.tabBar()
    ui.click(tabs, tabs.tabRect(2))
    QtTest.QTest.qWait(300)
    tree = dock.trees[2]
    item = item_for(tree, sketch)
    rect = tree.visualRect(tree.indexFromItem(item, tree.FEATURE_NAME)).intersected(tree.viewport().rect())
    assert rect.width() > 8
    ui.click(tree.viewport(), rect)
    QtTest.QTest.qWait(130)
    ui.click(tree.viewport(), rect, double=True)
    QtTest.QTest.qWait(430)

    gui_doc = Gui.activeDocument()
    view = gui_doc.activeView()
    viewport = view.graphicsView().viewport()
    assert gui_doc.Document != sketch.Document
    assert area.activeSubWindow() == host and len(area.subWindowList()) == windows, (
        "Editing the linked sketch opened a separate window")
    assert gui_doc.Modified == was_modified, "Opening the child sketch changed the parent status"

    def project(point):
        x, y = view.getPointOnViewport(gui_doc.EditingTransform.multVec(point))
        ratio = viewport.devicePixelRatioF()
        return C.QPoint(round(x / ratio), round((viewport.height() * ratio - y - 1) / ratio))

    curve = sketch.Geometry[0]
    knots = curve.getKnots()
    anchor = curve.value(knots[2])
    if offset is not None:
        pos = project(curve.value(knots[1] + .43 * (knots[2] - knots[1])))
        assert viewport.rect().contains(pos)
        move = G.QMouseEvent(C.QEvent.MouseMove, C.QPointF(pos), C.QPointF(viewport.mapToGlobal(pos)),
                             C.Qt.NoButton, C.Qt.NoButton, C.Qt.NoModifier)
        W.QApplication.sendEvent(viewport, move)
        QtTest.QTest.qWait(120)
        assert any(name.endswith("DisposableSpline.Edge1")
                   for name in Gui.Selection.getPreselection().SubElementNames)
        ui.click(viewport, C.QRect(pos, C.QSize(1, 1)), double=True)
        QtTest.QTest.qWait(250)
        assert widget(W.QListWidget, "BSplineCreationPoints").count() == 5
        task = widget(W.QDockWidget, "Tasks")
        assert any(w.isVisible() and w.text().replace("&", "") == "Through points" and w.isChecked()
                   for w in task.findChildren(W.QAbstractButton))
        start = project(anchor)
        goal = start + C.QPoint(9, offset)
        assert viewport.rect().contains(start) and viewport.rect().contains(goal)
        ui.drag(viewport, start, goal)
        QtTest.QTest.qWait(200)
        ui.click(widget(W.QPushButton, "BSplineFinish"))
        QtTest.QTest.qWait(300)
        edited = sketch.Geometry[0].value(knots[2])
        assert (edited - anchor).Length > .0001 and (project(edited) - goal).manhattanLength() <= 6
    if save_in_sketch:
        step("toolbar-save-while-child-sketch-open")
        assert Gui.getDocument(sketch.Document.Name).Modified
        ui.toolbar("Std_Save")
        QtTest.QTest.qWait(550)
        assert not Gui.getDocument(sketch.Document.Name).Modified
        assert gui_doc.Modified == was_modified
    box = widget(W.QDialogButtonBox, "SketchOperationControls")
    ui.click(box.button(W.QDialogButtonBox.Close))
    QtTest.QTest.qWait(450)
    assert gui_doc.getInEdit() is None
    return viewport


def rename_component(ui, tree, component, value):
    from PySide6 import QtCore as C, QtTest, QtWidgets as W
    from freecad_plus import part_identity
    from component_checks import item_for

    row = item_for(tree, component)
    rect = tree.visualItemRect(row)

    def choose(menu):
        command = next(a for a in menu.actions() if a.text() == "Rename")
        ui.click(menu, menu.actionGeometry(command))

    def enter(dialog):
        assert dialog.windowTitle() == "Rename Component", dialog.windowTitle()
        field = dialog.findChild(W.QLineEdit)
        ui.click(field)
        QtTest.QTest.keyClick(field, C.Qt.Key_A, C.Qt.ControlModifier)
        QtTest.QTest.keyClicks(field, value)
        buttons = dialog.findChild(W.QDialogButtonBox)
        ui.click(buttons.button(W.QDialogButtonBox.Ok))

    ui.dialog_after(lambda: ui.dialog_after(
        lambda: ui.context_menu(tree.viewport(), rect.center()), choose, popup=True), enter)
    QtTest.QTest.qWait(150)
    assert part_identity.name(component) == value


def check_launch(ui, output, progress, route):
    from PySide6 import QtCore as C, QtTest, QtWidgets as W

    def step(action):
        progress(output, "step", action=action)

    area = ui.main.findChild(W.QMdiArea)
    plus = ui.main.findChild(W.QToolButton, "newStartTabButton")
    assert area is not None and plus is not None
    configured = route in ("launch-configured", "launch-checkout-readonly", "launch-save-snapshot",
                           "launch-child-sketch", "launch-project-actions")
    expected = "Croft PLM" if configured else "Start"
    step("inspect-startup-document-tab")
    deadline = C.QDeadlineTimer(9000)
    while not deadline.hasExpired():
        active = area.activeSubWindow()
        if active is not None and active.windowTitle() == expected:
            break
        QtTest.QTest.qWait(100)
    titles = [window.windowTitle() for window in area.subWindowList()]
    assert titles == [expected], (expected, titles)
    for count in (1, 2):
        step("click-new-start-tab")
        ui.click(plus)
        QtTest.QTest.qWait(140)
        assert area.activeSubWindow().windowTitle() == "Start"
        assert len(area.subWindowList()) == 1 + count
    if not configured:
        return

    tabs = next(bar for bar in area.findChildren(W.QTabBar)
                if any(bar.tabText(i) == "Croft PLM" for i in range(bar.count())))
    index = next(i for i in range(tabs.count()) if tabs.tabText(i) == "Croft PLM")
    ui.click(tabs, tabs.tabRect(index))
    catalog = ui.main.findChild(W.QWidget, "CroftWorkspace")
    if module_path := os.environ.get("PLUS_TEST_MODULE_PATH"):
        workspace_module = sys.modules[type(catalog).__module__]
        assert Path(workspace_module.__file__).resolve().is_relative_to(Path(module_path)), (
            "The UI did not load the requested source overlay")
    expected = json.loads((output / "expected-recent.json").read_text(encoding="utf-8"))

    def navigate(label):
        nav = catalog.nav
        roots = [nav.topLevelItem(i) for i in range(nav.topLevelItemCount())]
        assert [node.text(0) for node in roots] == ["Projects", "Collections", "All Components", "Recent Files"]
        item = next(node for node in roots if node.text(0) == label)
        ui.click(nav.viewport(), nav.visualItemRect(item))
        QtTest.QTest.qWait(120)
        assert catalog.title.text().startswith(label)

    def recent_ids():
        return [catalog.tree.topLevelItem(i).data(0, C.Qt.UserRole)["id"]
                for i in range(catalog.tree.topLevelItemCount())]

    def edited_column():
        header = catalog.tree.headerItem()
        return next(i for i in range(catalog.tree.columnCount()) if header.text(i) == "Last Edited")

    def action(parent, label):
        button, = (w for w in parent.findChildren(W.QPushButton) if w.isVisible() and w.text() == label)
        return button

    def menu_command(button, label):
        def choose(menu):
            item, = (a for a in menu.actions() if a.text() == label and a.isEnabled())
            ui.click(menu, menu.actionGeometry(item))

        ui.dialog_after(lambda: ui.click(action(catalog.details, button)), choose, popup=True)

    def type_and_save(dialog, field_label, name, save_label, revision=None):
        form = dialog.layout()
        field = next(form.itemAt(i, W.QFormLayout.FieldRole).widget() for i in range(form.rowCount())
                     if (label := form.itemAt(i, W.QFormLayout.LabelRole)) is not None
                     and label.widget().text() == field_label)
        ui.click(field)
        QtTest.QTest.keyClicks(field, name)
        if revision is not None:
            choice = dialog.findChild(W.QComboBox)
            if choice.currentData() != revision and expected.get("subassemblies"):
                target = choice.findData(revision)
                assert target >= 0, revision
                search = next(d for d in dialog.findChildren(W.QLineEdit) if d.isVisible() and d != field)
                ui.click(search)
                QtTest.QTest.keyClicks(search, choice.itemText(target).split()[0])
                QtTest.QTest.qWait(120)
            assert choice.currentData() == revision, choice.currentText()
        ui.click(action(dialog, save_label))

    root = expected.get("project_root")
    if route == "launch-project-actions":
        try:
            step("inspect-rolling-project")
            navigate("Projects")
            tree = catalog.tree
            assert tree.headerItem().text(1) == "Top-level part number"
            project = tree.topLevelItem(0)
            assert project.text(1) == expected["root_number"]
            ui.click(tree.viewport(), tree.visualItemRect(project).intersected(tree.viewport().rect()))
            assert ui.screenshot().save(str(output / "projects.png"))
            ui.click(action(catalog.details, "View Project"))
            QtTest.QTest.qWait(150)
            latest = "Latest at all levels"
            saved_label, latest_label = expected["saved_label"], expected["latest_label"]
            assert catalog.configuration.currentText() == latest
            assert tree.topLevelItem(0).text(2) == "V00-C"
            assert tree.topLevelItem(0).data(0, C.Qt.UserRole)["id"] == root
            step("inspect-history-and-return-to-latest")
            configuration = catalog.configuration

            def choose_configuration(label):
                def select(popup):
                    options = configuration.view()
                    choice = configuration.findText(label)
                    assert choice >= 0 and options.window() == popup
                    assert options.hasFocus()
                    QtTest.QTest.keyClick(options, C.Qt.Key_Home)
                    for _ in range(choice):
                        QtTest.QTest.keyClick(options, C.Qt.Key_Down)
                    assert options.currentIndex().data() == label
                    QtTest.QTest.keyClick(options, C.Qt.Key_Return)

                ui.dialog_after(lambda: ui.click(configuration), select, popup=True)
                QtTest.QTest.qWait(100)

            from freecad_plus import document, panel
            import FreeCAD as App
            import FreeCADGui as Gui
            from croft_plm import digest

            def rename_active(value):
                dock = panel._panel
                tab = dock.tabs.tabBar()
                ui.click(tab, tab.tabRect(1))
                QtTest.QTest.qWait(250)
                part = document.validate(App.ActiveDocument).Definitions[0]
                rename_component(ui, dock.trees[1], part, value)

            def verify_files(code, *, edit_parent=False):
                step("open-project-" + code)
                menu_command("Project Actions", "Open Top-level Component")
                QtTest.QTest.qWait(500)
                assert area.activeSubWindow().property("FreeCADPlusSavedRevision"), catalog.note.text()
                assert expected[code] in {digest(Path(d.FileName)) for d in App.ActiveDocument.getDependentDocuments()
                                          if d.FileName}, "The requested child file was not opened"
                if code == "latest_sha" and expected["number"] == "P51D-72-OML":
                    verify_p51_snapshot(ui, area, output)
                close, = (button for button in tabs.findChildren(W.QToolButton)
                          if button.accessibleName() == "Close read-only part tab" and button.isVisible())
                if code == "checked_in_sha":
                    step("close-edited-parent" if edit_parent else "close-untouched-latest-parent")
                    assert not Gui.activeDocument().Modified, "Latest child marked the read-only parent modified"
                    if edit_parent:
                        rename_active("Disposable parent edit")
                        assert Gui.activeDocument().Modified

                        def discard(dialog):
                            assert isinstance(dialog, W.QMessageBox)
                            assert App.ActiveDocument.Label in dialog.text(), dialog.text()
                            assert dialog.grab().save(str(output / "edited-parent-prompt.png"))
                            ui.click(dialog.button(W.QMessageBox.Discard))

                        ui.dialog_after(lambda: ui.click(close), discard)
                    else:
                        assert ui.screenshot().save(str(output / "latest-after-check-in.png"))
                        ui.click(close)
                else:
                    ui.click(close)
                QtTest.QTest.qWait(200)
                idx = next(i for i in range(tabs.count()) if tabs.tabText(i) == "Croft PLM")
                ui.click(tabs, tabs.tabRect(idx))
                QtTest.QTest.qWait(350)
                assert not any(d.FileName for d in App.listDocuments().values())

            assert tree.topLevelItem(0).child(0).text(2) == latest_label
            verify_files("latest_sha")
            choose_configuration("V00-C · As saved")
            assert tree.topLevelItem(0).child(0).text(2) == saved_label
            saved_node = tree.topLevelItem(0).child(0)
            ui.click(tree.viewport(), tree.visualItemRect(saved_node).intersected(tree.viewport().rect()))
            assert saved_node.text(5) == "Superseded" and action(catalog.details, "Check Out").isEnabled()
            assert ui.screenshot().save(str(output / "as-saved.png"))
            verify_files("saved_sha")
            choose_configuration("V00-B")
            assert configuration.currentText() == "V00-B" and tree.topLevelItem(0).text(2) == "V00-B"
            assert tree.topLevelItem(0).child(0).text(2) == saved_label
            choose_configuration(latest)
            assert configuration.currentText() == latest and tree.topLevelItem(0).text(2) == "V00-C"
            for label in ("Bill of Materials", "Component List", "Component Structure"):
                ui.click(action(catalog.tools.parentWidget(), label))
                QtTest.QTest.qWait(150)
                node = tree.topLevelItem(0)
                if label != "Bill of Materials":
                    node = node.child(0)
                assert node.text(2) == latest_label, label

            def inspect_child(revision=latest_label):
                node = tree.currentItem()
                assert node.parent() and node.text(0) == expected["number"]
                assert node.text(2) == revision, node.text(2)
                return [w.text() for w in catalog.details.findChildren(W.QLabel) if w.isVisible()]

            step("checkout-latest-project-child")
            node = tree.topLevelItem(0).child(0)
            ui.click(tree.viewport(), tree.visualItemRect(node).intersected(tree.viewport().rect()))
            assert any("Latest" in s and latest_label in s for s in inspect_child())
            assert ui.screenshot().save(str(output / "structure.png"))
            ui.click(action(catalog.details, "Check Out"))
            QtTest.QTest.qWait(500)
            assert area.activeSubWindow().windowTitle() != "Croft PLM", catalog.note.text()
            distinct_child = expected["latest_sha"] != expected["saved_sha"]
            if distinct_child:
                # A real save gives the child a new native link timestamp.
                assert Path(App.ActiveDocument.FileName).resolve().is_relative_to(output.resolve())
                rename_active("Disposable child edit")
                ui.menu("&File", "Std_Save")
                QtTest.QTest.qWait(500)
            idx = next(i for i in range(tabs.count()) if tabs.tabText(i) == "Croft PLM")
            ui.click(tabs, tabs.tabRect(idx))
            QtTest.QTest.qWait(200)
            assert any("Checked out by you" in s and latest_label in s for s in inspect_child())
            assert ui.screenshot().save(str(output / "owned.png"))
            step("cancel-check-in-and-retry")
            ui.dialog_after(lambda: ui.click(action(catalog.details, "Check In")),
                            lambda dialog: ui.click(action(dialog, "Cancel")))
            assert action(catalog.details, "Open Working Copy").isEnabled()

            def check_in(dialog):
                table = dialog.findChild(W.QTableWidget)
                assert table.item(0, 1).text() == expected["number"]
                assert table.item(0, 3).text() == expected["next_label"]
                name = next(e for e in dialog.findChildren(W.QLineEdit) if e.placeholderText() == "Change set title")
                ui.click(name)
                QtTest.QTest.keyClicks(name, "Disposable child revision")
                ui.click(action(dialog, "Check In (1)"))

            ui.dialog_after(lambda: ui.click(action(catalog.details, "Check In")), check_in)
            QtTest.QTest.qWait(200)
            assert any("Latest" in s and expected["next_label"] in s for s in inspect_child(expected["next_label"]))
            checked_in = tree.topLevelItem(0).child(0).data(0, C.Qt.UserRole)["id"]
            expected["checked_in_sha"] = catalog.ctrl.c.revision(checked_in)["sha256"]
            if any(d.FileName for d in App.listDocuments().values()):
                idx = next(i for i in range(tabs.count()) if tabs.tabText(i) not in ("Croft PLM", "Start", "+"))
                ui.click(tabs, tabs.tabRect(idx))
                ui.click(tabs.tabButton(idx, W.QTabBar.RightSide))
                QtTest.QTest.qWait(250)
                idx = next(i for i in range(tabs.count()) if tabs.tabText(i) == "Croft PLM")
                ui.click(tabs, tabs.tabRect(idx))
                QtTest.QTest.qWait(300)
            assert not any(d.FileName for d in App.listDocuments().values())
            if distinct_child:
                assert expected["checked_in_sha"] != expected["latest_sha"]
                verify_files("checked_in_sha")
                verify_files("checked_in_sha", edit_parent=True)
                assert catalog.ctrl.c.bom(root) == {expected["old"]: 1}
                assert not catalog.ctrl.c.checkouts()
                node = tree.topLevelItem(0).child(0)
                ui.click(tree.viewport(), tree.visualItemRect(node).intersected(tree.viewport().rect()))
            step("release-new-child-and-review-next-checkout")

            def release(dialog):
                table = dialog.findChild(W.QTableWidget)
                checked = [i for i in range(table.rowCount()) if table.item(i, 0).checkState() == C.Qt.Checked]
                assert len(checked) == 1 and table.item(checked[0], 1).text() == expected["number"]
                ui.click(action(dialog, "Release (1)"))

            ui.dialog_after(lambda: ui.click(action(catalog.details, "Release…")), release)
            QtTest.QTest.qWait(150)
            released = expected["release_label"]
            assert any(released in s and "Released" in s for s in inspect_child(released))
            assert ui.screenshot().save(str(output / "released.png"))
            ui.dialog_after(lambda: ui.click(action(catalog.details, "Check Out for New Revision…")),
                            lambda dialog: ui.click(action(dialog, "Cancel")))
            assert tree.topLevelItem(0).text(2) == "V00-C"
            assert action(catalog.details, "Check Out for New Revision…").isEnabled()
            step("checkout-project-root-and-verify-released-child")
            top = tree.topLevelItem(0)
            ui.click(tree.viewport(), tree.visualItemRect(top).intersected(tree.viewport().rect()))
            ui.click(action(catalog.details, "Check Out"))
            QtTest.QTest.qWait(500)
            assert not area.activeSubWindow().property("FreeCADPlusSavedRevision")
            work = catalog.ctrl.library
            assert work.binding(App.ActiveDocument.FileName)["revision"] == root, catalog.note.text()
            child, = (d for d in App.ActiveDocument.getDependentDocuments() if d != App.ActiveDocument and d.FileName)
            assert digest(Path(child.FileName)) == expected["checked_in_sha"]
            child_revision = work.binding(child.FileName)["revision"]
            assert work.catalog.revision(child_revision)["label"] == released
            assert work.catalog.bom(root) == {expected["old"]: 1}
            step("record-new-parent-without-rewriting-prior-revision")
            if Gui.activeDocument().Modified:
                # The writable checkout must still save its new link stamp.
                assert Path(App.ActiveDocument.FileName).resolve().is_relative_to(output.resolve())
                ui.menu("&File", "Std_Save")
                QtTest.QTest.qWait(500)
                assert not Gui.activeDocument().Modified
            idx = next(i for i in range(tabs.count()) if tabs.tabText(i) == "Croft PLM")
            ui.click(tabs, tabs.tabRect(idx))
            QtTest.QTest.qWait(300)

            def check_in_root(dialog):
                table = dialog.findChild(W.QTableWidget)
                checked = [i for i in range(table.rowCount()) if table.item(i, 0).checkState() == C.Qt.Checked]
                assert len(checked) == 1 and table.item(checked[0], 1).text() == expected["root_number"]
                ui.click(action(dialog, "Check In (1)"))

            ui.dialog_after(lambda: ui.click(action(catalog.details, "Check In")), check_in_root)
            QtTest.QTest.qWait(200)
            current = tree.topLevelItem(0)
            assert current.text(2) == "V00-D" and current.child(0).text(2) == released
            assert work.catalog.bom(current.data(0, C.Qt.UserRole)["id"]) == {child_revision: 1}
            assert work.catalog.bom(root) == {expected["old"]: 1}
        except Exception:
            ui.screenshot().save(str(output / "project-failure.png"))
            raise
        return
    if route in ("launch-save-snapshot", "launch-child-sketch"):
        # Create the assembly with a real GUI document so the snapshot has
        # the native view providers needed by the Components dock on restore.
        from freecad_plus import display, document, hierarchy, part_identity, plm
        import FreeCAD as App

        if route == "launch-child-sketch":
            seed_through_component(catalog.ctrl.c, output, expected)
        child_row = catalog.ctrl.c.revision(expected["new"])
        child = document.open_document(output / child_row["filename"])
        # Pin each disposable assembly to its immediate child, from the leaf up.
        depth = int(os.environ.get("PLUS_NESTED_DEPTH", "1")) if route == "launch-child-sketch" else 1
        assert depth in (1, 2, 3)
        expected["subassemblies"] = []
        active_revision = expected["new"]
        intermediates = []
        for level in reversed(range(1, depth)):
            sub = document.new_document(f"Subassembly {level}", split=True)
            owner = document.validate(sub).Definitions[0]
            title = f"Level {level} assembly"
            part_identity.set_name(owner, title)
            path = output / f"Level{level}.cadprt"
            document.save_document(sub, path)
            previous = document.validate(child).Definitions[0]
            link = hierarchy.add_child(owner, previous)
            display.set_state(owner, link, part_type="Full Component")
            document.save_document(sub)
            batch = plm.prepare(catalog.ctrl.c, path, pins={previous.PlusPartId: active_revision})
            active_revision = catalog.ctrl.c.check_in(batch, note=title)[owner.PlusPartId]
            expected["subassemblies"].insert(0, active_revision)
            intermediates.append(child.Name)
            child = sub
        released = document.new_document("Released fixture", split=True)
        released_part = document.validate(released).Definitions[0]
        part_identity.set_name(released_part, "Released fixture")
        released_file = output / "Released fixture.cadprt"
        document.save_document(released, released_file)
        released_id = released_part.PlusPartId
        frozen = catalog.ctrl.c.check_in(plm.prepare(catalog.ctrl.c, released_file))[released_id]
        live = catalog.ctrl.c.release([frozen])[frozen]
        expected["released_part"] = released_id
        parent = document.new_document("Snapshot assembly", split=True)
        owner = document.validate(parent).Definitions[0]
        parent_path = output / "Snapshot assembly.cadprt"
        try:
            document.save_document(parent, parent_path)
            occurrence = hierarchy.add_child(owner, document.validate(child).Definitions[0])
            display.set_state(owner, occurrence, part_type="Full Component")
            occurrence = hierarchy.add_child(owner, released_part)
            display.set_state(owner, occurrence, part_type="Full Component")
            document.save_document(parent)
        finally:
            App.closeDocument(parent.Name)
            if child.Name in App.listDocuments():
                App.closeDocument(child.Name)
            if released.Name in App.listDocuments():
                App.closeDocument(released.Name)
        part = child_row["part_id"]
        for name in reversed(intermediates):
            if name in App.listDocuments():
                App.closeDocument(name)
        immediate = catalog.ctrl.c.revision(active_revision)["part_id"]
        batch = plm.prepare(catalog.ctrl.c, parent_path, pins={immediate: active_revision, released_id: live})
        root = catalog.ctrl.c.check_in(batch, note="Disposable assembly")[batch[0].part_id]
        expected["project_root"] = root
        ui.click(tabs, tabs.tabRect(index))
        navigate("All Components")
        navigate("Projects")
        ui.dialog_after(lambda: ui.click(action(catalog, "New Project")),
                        lambda dialog: type_and_save(dialog, "Project name", "Fixture", "Save Project", root))

        def select_project():
            if tabs.tabText(tabs.currentIndex()) != "Croft PLM":
                current = next(i for i in range(tabs.count()) if tabs.tabText(i) == "Croft PLM")
                ui.click(tabs, tabs.tabRect(current))
                QtTest.QTest.qWait(150)
            if catalog.title.text() != "Projects":
                navigate("Projects")
            tree = catalog.tree
            project = tree.topLevelItem(0)
            ui.click(tree.viewport(), tree.visualItemRect(project).intersected(tree.viewport().rect()))
            for label in ("View Project", "Check Out", "More Actions", "Release…"):
                action(ui.main, label)
            assert ui.screenshot().save(str(output / "project-actions.png"))

        def open_project():
            select_project()
            ui.click(action(ui.main, "Open Project"))
            QtTest.QTest.qWait(400)

        def check_in_child():
            current = next(i for i in range(tabs.count()) if tabs.tabText(i) == "Croft PLM")
            ui.click(tabs, tabs.tabRect(current))
            navigate("All Components")
            tree = catalog.tree
            child = next(tree.topLevelItem(i) for i in range(tree.topLevelItemCount())
                         if tree.topLevelItem(i).data(0, C.Qt.UserRole)["id"] == expected["new"])
            ui.click(tree.viewport(), tree.visualItemRect(child).intersected(tree.viewport().rect()))

            def commit(dialog):
                fields = [edit for edit in dialog.findChildren(W.QLineEdit) if edit.isVisible()]
                for field in fields:
                    ui.click(field)
                    QtTest.QTest.keyClicks(field, "Record saved edits")
                ui.click(action(dialog, "Check In (1)"))

            ui.dialog_after(lambda: ui.click(action(ui.main, "Check In")), commit)
            QtTest.QTest.qWait(250)

        def edit_root_number():
            from freecad_plus import part_identity
            select_project()
            number = "TOP-TEST-72"

            def enter(dialog):
                editor = dialog.findChild(W.QLineEdit)
                ui.click(editor)
                QtTest.QTest.keyClick(editor, C.Qt.Key_A, C.Qt.ControlModifier)
                QtTest.QTest.keyClicks(editor, number)
                QtTest.QTest.keyClick(editor, C.Qt.Key_Return)

            ui.dialog_after(lambda: menu_command("More Actions", "Edit Part Number…"), enter)
            QtTest.QTest.qWait(350)
            top = catalog.ctrl.c.revision(root)
            checkout = catalog.ctrl.c.checkouts()[top["part_id"]]
            assert checkout["revision_id"] == root
            assert Path(App.ActiveDocument.FileName).resolve() == Path(checkout["working_path"]).resolve()
            assert part_identity.number(document.validate(App.ActiveDocument).Definitions[0]) == number
            assert catalog.ctrl.c.revision(root)["part_number"] == top["part_number"]

        open_project()
        try:
            verify_snapshot_save(ui, area, catalog.ctrl, expected, output, step, open_project,
                                 check_in_child, edit_root_number, sketch_fixture=route == "launch-child-sketch")
        except Exception:
            ui.screenshot().save(str(output / "snapshot-save-failure.png"))
            raise
        finally:
            for name in list(App.listDocuments()):
                if name in App.listDocuments():
                    App.closeDocument(name)
            QtTest.QTest.qWait(100)
        return
    if root:
        navigate("Projects")
        assert catalog.tree.topLevelItemCount() == 0
        step("cancel-first-project-dialog")
        ui.dialog_after(lambda: ui.click(action(catalog, "New Project")),
                        lambda dialog: ui.click(action(dialog, "Cancel")))
        assert catalog.tree.topLevelItemCount() == 0
        step("create-first-p51-project")
        ui.dialog_after(lambda: ui.click(action(catalog, "New Project")),
                        lambda dialog: type_and_save(dialog, "Project name", "P-51", "Save Project", root))
        assert catalog.title.text() == "P-51"
        assembly = catalog.tree.topLevelItem(0)
        assert assembly.data(0, C.Qt.UserRole)["id"] == root
        assert assembly.child(0).data(0, C.Qt.UserRole)["id"] == expected["new"]
        if expected["open_saved_assembly"]:
            step("open-p51-top-level-component")
            menu_command("Project Actions", "Open Top-level Component")
            QtTest.QTest.qWait(500)
            verify_p51_snapshot(ui, area, output)
            step("close-p51-read-only-tab")
            close, = (button for button in tabs.findChildren(W.QToolButton)
                      if button.accessibleName() == "Close read-only part tab" and button.isVisible())
            ui.click(close)
            QtTest.QTest.qWait(200)
            index = next(i for i in range(tabs.count()) if tabs.tabText(i) == "Croft PLM")
            ui.click(tabs, tabs.tabRect(index))
        navigate("Projects")
        assert catalog.tree.topLevelItemCount() == 1
        row = catalog.tree.topLevelItem(0)
        assert row.text(0) == "P-51" and row.data(0, C.Qt.UserRole)["root_id"] == root
        assert row.text(edited_column()) == C.QDateTime.currentDateTimeUtc().date().toString("yyyy-MM-dd")
        assert ui.screenshot().save(str(output / "plm-projects.png"))

        step("verify-collection-last-edited")
        navigate("Collections")
        ui.click(action(catalog, "Add Starter Folders"))
        assert catalog.tree.topLevelItemCount() > 0
        assert catalog.tree.topLevelItem(0).text(edited_column()) == (
            C.QDateTime.currentDateTimeUtc().date().toString("yyyy-MM-dd"))
        assert ui.screenshot().save(str(output / "plm-collections.png"))

    step("open-recent-files")
    navigate("Recent Files")
    expected_order = [root, expected["new"]] if root else [expected["new"]]
    assert recent_ids() == expected_order, recent_ids()

    assert all(catalog.tree.topLevelItem(i).text(edited_column()) ==
               catalog.tree.topLevelItem(i).data(0, C.Qt.UserRole)["recorded_at"][:10]
               for i in range(catalog.tree.topLevelItemCount()))
    if root:
        assert ui.screenshot().save(str(output / "plm-recent-files.png"))
    step("open-current-revision-in-freecad")
    navigate("All Components")
    tree = catalog.tree
    record = next(tree.topLevelItem(i) for i in range(tree.topLevelItemCount())
                  if tree.topLevelItem(i).data(0, C.Qt.UserRole)["id"] == expected["new"])
    ui.click(tree.viewport(), tree.visualItemRect(record).intersected(tree.viewport().rect()))
    open_button, = (button for button in ui.main.findChildren(W.QPushButton)
                    if button.isVisible() and button.text() == "Open in FreeCAD")
    ui.click(open_button)
    QtTest.QTest.qWait(400)
    assert area.activeSubWindow().windowTitle() != "Croft PLM"
    if route == "launch-checkout-readonly":
        import FreeCAD as App
        from freecad_plus import plm_controller

        if module_path := os.environ.get("PLUS_TEST_MODULE_PATH"):
            assert Path(plm_controller.__file__).resolve().is_relative_to(Path(module_path))
        readonly = area.activeSubWindow()
        assert "Read-only" in readonly.windowTitle()
        close = tabs.tabButton(tabs.currentIndex(), W.QTabBar.RightSide)
        assert close is not None and close.isVisible()
        snapshot = Path(App.ActiveDocument.FileName).resolve()
        revision = record.data(0, C.Qt.UserRole)["id"]
        controller = catalog.ctrl
        part = controller.c.revision(revision)["part_id"]
        index = next(i for i in range(tabs.count()) if tabs.tabText(i) == "Croft PLM")
        ui.click(tabs, tabs.tabRect(index))
        navigate("All Components")
        record = next(tree.topLevelItem(i) for i in range(tree.topLevelItemCount())
                      if tree.topLevelItem(i).data(0, C.Qt.UserRole)["id"] == revision)
        ui.click(tree.viewport(), tree.visualItemRect(record).intersected(tree.viewport().rect()))

        def answer(dialog, yes):
            assert isinstance(dialog, W.QMessageBox)
            assert "Close these read-only tabs" in dialog.text(), dialog.text()
            dialog.grab().save(str(output / "checkout-readonly-prompt.png"))
            ui.click(dialog.button(W.QMessageBox.Yes if yes else W.QMessageBox.No))

        step("decline-closing-readonly-tab")
        ui.dialog_after(lambda: ui.click(action(ui.main, "Check Out")), lambda dialog: answer(dialog, False))
        assert readonly in area.subWindowList()
        assert part not in controller.c.checkouts()
        step("confirm-checkout-after-readonly-open")
        ui.dialog_after(lambda: ui.click(action(ui.main, "Check Out")), lambda dialog: answer(dialog, True))
        QtTest.QTest.qWait(300)
        assert readonly not in area.subWindowList()
        working = Path(App.ActiveDocument.FileName).resolve()
        assert working != snapshot and working.is_file()
        state = controller.c.checkouts()[part]
        assert state["revision_id"] == revision and Path(state["working_path"]).resolve() == working
        assert "Read-only" not in area.activeSubWindow().windowTitle()
        working_tab = area.activeSubWindow()
        step("close-working-copy-from-tab")
        close = tabs.tabButton(tabs.currentIndex(), W.QTabBar.RightSide)
        assert close is not None and close.isVisible(), working_tab.windowTitle()
        tabs.grab().save(str(output / "checkout-working-tab.png"))
        ui.click(close)
        QtTest.QTest.qWait(180)
        assert working_tab not in area.subWindowList()
        return
    step("verify-recent-order-after-reopen")
    index = next(i for i in range(tabs.count()) if tabs.tabText(i) == "Croft PLM")
    ui.click(tabs, tabs.tabRect(index))
    navigate("Recent Files")
    assert recent_ids() == expected_order, recent_ids()


def verify_snapshot_save(ui, area, controller, expected, output, step, open_project,
                         check_in_child, edit_root_number, *, sketch_fixture=False):
    from zipfile import ZipFile

    import FreeCAD as App
    from PySide6 import QtCore as C, QtTest, QtWidgets as W
    from freecad_plus import document, panel, part_identity
    from component_checks import item_for

    QtTest.QTest.qWait(350)
    readonly = area.activeSubWindow()
    assert readonly.property("FreeCADPlusSavedRevision")
    tabs = area.findChild(W.QTabBar, "mdiAreaTabBar")
    index = tabs.currentIndex()
    close = tabs.tabButton(index, W.QTabBar.RightSide)
    assert close is not None and close.isVisible()
    assembly = App.ActiveDocument
    original = expected["new"]
    part = controller.c.revision(original)["part_id"]
    definition = next(document.validate(d).Definitions[0] for d in assembly.getDependentDocuments()
                      if d != assembly and document.validate(d).Definitions[0].PlusPartId == part)
    source = Path(definition.Document.FileName)
    baseline = source.read_bytes()
    pins = controller.c.placements(expected["project_root"])
    dock = panel._panel
    tab = dock.tabs.tabBar()
    ui.click(tab, tab.tabRect(1))
    QtTest.QTest.qWait(170)
    tree = dock.trees[1]
    top = tree.topLevelItem(0)
    if top is not None and not top.isExpanded():
        ui.click(tree.viewport(), tree.visualItemRect(top))
        QtTest.QTest.keyClick(tree, C.Qt.Key_Right)
        QtTest.QTest.qWait(150)

    levels = [expected["project_root"], *expected["subassemblies"]]
    placements = {r: controller.c.placements(r) for r in levels}

    def owners():
        by_part = {part.PlusPartId: part for d in assembly.getDependentDocuments()
                   for part in document.validate(d).Definitions}
        return [by_part[controller.c.revision(r)["part_id"]] for r in levels]

    def expand_chain():
        for owner in owners()[1:]:
            node = item_for(tree, owner)
            if not node.isExpanded():
                ui.click(tree.viewport(), tree.visualItemRect(node))
                QtTest.QTest.keyClick(tree, C.Qt.Key_Right)
                QtTest.QTest.qWait(220)

    expand_chain()

    def rename(value, *, component=None):
        rename_component(ui, tree, definition if component is None else component, value)

    def save(button, note=""):
        def choose(dialog):
            assert dialog.objectName() == "CroftSaveSnapshotEdit", dialog.windowTitle()
            assert expected["number"] in " ".join(w.text() for w in dialog.findChildren(W.QLabel))
            if note:
                editor = dialog.findChild(W.QLineEdit)
                ui.click(editor)
                QtTest.QTest.keyClicks(editor, note)
            if button == "Check Out && Save":
                dialog.grab().save(str(output / "save-readonly-child.png"))
            control = next(w for w in dialog.findChildren(W.QPushButton) if w.text() == button)
            ui.click(control)
            if dialog.isVisible():
                raise AssertionError([w.text() for w in dialog.findChildren(W.QLabel) if w.isVisible()])

        ui.dialog_after(lambda: ui.menu("&File", "Std_Save"), choose)

    def saved_name(path, name):
        with ZipFile(path) as archive:
            assert name.encode("ascii") in archive.read("Document.xml")

    step("edit-child-in-readonly-assembly")
    rename("Snapshot Save Fixture First")
    save("Cancel")
    assert part not in controller.c.checkouts() and source.read_bytes() == baseline

    step("checkout-and-save-live-edit")
    save("Check Out && Save")
    state = controller.c.checkouts()[part]
    assert state["revision_id"] == original
    working = Path(state["working_path"])
    saved_name(working, "Snapshot Save Fixture First")
    assert controller.c.head(part)["id"] == original

    step("repeat-save-without-check-in")
    rename("Snapshot Save Fixture Repeated")
    ui.shortcut(C.Qt.Key_S, C.Qt.ControlModifier)
    QtTest.QTest.qWait(200)
    saved_name(working, "Snapshot Save Fixture Repeated")
    assert controller.c.checkouts()[part]["id"] == state["id"]
    assert controller.c.head(part)["id"] == original
    assert source.read_bytes() == baseline and controller.c.placements(expected["project_root"]) == pins
    assert area.activeSubWindow() is readonly
    if top:
        ui.click(tree.viewport(), tree.visualItemRect(top).intersected(tree.viewport().rect()))
    ui.click(tab, tab.tabRect(0))
    QtTest.QTest.qWait(200)
    parts = dock.trees[0]
    checked = item_for(parts, definition)
    assert "Checked out by you" in checked.toolTip(0)
    assert "Checked out" not in checked.text(1)
    assert not checked.icon(0).isNull()
    released = next(document.validate(d).Definitions[0] for d in assembly.getDependentDocuments()
                    if d != assembly and document.validate(d).Definitions[0].PlusPartId == expected["released_part"])
    draft = document.validate(assembly).Definitions[0]
    assert item_for(parts, released).toolTip(0) == "Released"
    assert item_for(parts, draft).toolTip(0) == "Draft"
    assert dock.plm_legend.isVisible()
    ui.screenshot().save(str(output / "parts-checkout.png"))
    assert area.activeSubWindow() is readonly
    ui.click(tab, tab.tabRect(1))
    QtTest.QTest.qWait(150)
    assert "Checked out by you" in item_for(tree, definition).toolTip(0)
    assert "Released" in item_for(tree, released).toolTip(0)
    assert "Draft" in item_for(tree, draft).toolTip(0)
    assert dock.plm_legend.isVisible()
    ui.screenshot().save(str(output / "assembly-status-icons.png"))

    step("history-component-lifecycle-icons")
    history = dock.trees[2]

    def check_history_header(component, status):
        row = item_for(tree, component)
        expected_icon = row.icon(0).pixmap(20, 20).toImage()
        caption = row.text(1)

        def edit_component(menu):
            edit = next(a for a in menu.actions() if a.text() == "Edit within assembly")
            ui.click(menu, menu.actionGeometry(edit))

        ui.dialog_after(lambda: ui.context_menu(tree.viewport(), tree.visualItemRect(row).center()),
                        edit_component, popup=True)
        QtTest.QTest.qWait(230)
        ui.click(tab, tab.tabRect(2))
        QtTest.QTest.qWait(160)
        header = history.topLevelItem(0)
        assert header.data(0, panel._ROLE).kind == "history_component"
        assert header.text(history.NICKNAME) == part_identity.name(component)
        assert header.text(history.FEATURE_NAME) == caption, (header.text(history.FEATURE_NAME), caption)
        assert header.data(0, panel._PLM_STATUS) == status, header.toolTip(0)
        assert header.data(0, C.Qt.AccessibleDescriptionRole) == status
        assert status in header.toolTip(0) and header.icon(1).isNull()
        assert header.icon(history.NICKNAME).pixmap(20, 20).toImage() == expected_icon
        assert area.activeSubWindow() is readonly
        assert history.grab().save(str(output / ("history-" + status.split()[0].lower() + ".png")))
        ui.click(tab, tab.tabRect(1))
        QtTest.QTest.qWait(160)

    check_history_header(draft, "Draft")
    check_history_header(released, "Released")
    check_history_header(definition, "Checked out by you")

    step("reopen-project-with-child-checkout")
    prompts = []

    def answer_close(save_label=None):
        dialog = W.QApplication.activeModalWidget()
        if dialog:
            prompts.append(dialog.text() if isinstance(dialog, W.QMessageBox) else dialog.windowTitle())
            dialog.grab().save(str(output / "close-dialog.png"))
            discard = dialog.button(W.QMessageBox.Discard) if isinstance(dialog, W.QMessageBox) else None
            if discard:
                for box in dialog.findChildren(W.QCheckBox):
                    if box.isVisible() and box.isChecked() and box.text().replace("&", "") == "Apply to all":
                        ui.click(box, C.QRect(2, 2, 12, box.height() - 4))
                if save_label and f"'{save_label}'" in dialog.text():
                    ui.click(dialog.button(W.QMessageBox.Save))
                else:
                    ui.click(discard)
            else:
                QtTest.QTest.keyClick(dialog, C.Qt.Key_Escape)

    C.QTimer.singleShot(400, answer_close)
    ui.click(close)
    QtTest.QTest.qWait(500)
    assert not prompts, prompts
    assert readonly not in area.subWindowList()
    open_project()
    readonly = area.activeSubWindow()
    assembly = App.ActiveDocument
    definition = next(document.validate(d).Definitions[0] for d in assembly.getDependentDocuments()
                      if d != assembly and document.validate(d).Definitions[0].PlusPartId == part)
    source = Path(definition.Document.FileName)
    assert part_identity.name(definition) == "Snapshot Save Fixture Repeated"
    assert controller.c.checkouts()[part]["id"] == state["id"]
    assert controller.c.head(part)["id"] == original
    assert controller.c.placements(expected["project_root"]) == pins

    step("save-resumed-child")
    ui.click(tab, tab.tabRect(1))
    QtTest.QTest.qWait(250)
    tree = dock.trees[1]
    top = tree.topLevelItem(0)
    if top and not top.isExpanded():
        ui.click(tree.viewport(), tree.visualItemRect(top))
        QtTest.QTest.keyClick(tree, C.Qt.Key_Right)
        QtTest.QTest.qWait(150)
    expand_chain()
    rename("Snapshot Save Fixture Resumed")
    ui.shortcut(C.Qt.Key_S, C.Qt.ControlModifier)
    QtTest.QTest.qWait(300)
    saved_name(working, "Snapshot Save Fixture Resumed")
    assert controller.c.checkouts()[part]["id"] == state["id"]
    assert controller.c.head(part)["id"] == original
    assert controller.c.placements(expected["project_root"]) == pins

    import FreeCADGui as Gui
    assert not Gui.getDocument(assembly.Name).Modified, "Saving the child dirtied its parent"
    assert not Gui.getDocument(definition.Document.Name).Modified

    step("verify-active-child-tab")
    child = item_for(tree, definition)
    def edit_in_assembly(menu):
        edit = next(a for a in menu.actions() if a.text() == "Edit within assembly")
        ui.click(menu, menu.actionGeometry(edit))

    project_tabs = tabs.count()
    ui.click(tree.viewport(), tree.visualItemRect(child))
    QtTest.QTest.qWait(100)
    ui.click(tree.viewport(), tree.visualItemRect(child), double=True)
    QtTest.QTest.qWait(350)
    assert area.activeSubWindow() is readonly and tabs.count() == project_tabs
    assert expected["number"] in tabs.tabText(tabs.currentIndex()), (
        tabs.tabText(tabs.currentIndex()), area.activeSubWindow().windowTitle(),
        area.activeSubWindow().widget().windowTitle())
    assert controller.c.revision(original)["label"] in tabs.tabText(tabs.currentIndex())
    ui.screenshot().save(str(output / "active-child.png"))

    step("keep-document-after-history-component-header")
    history = dock.trees[2]
    for column in (history.NICKNAME, history.FEATURE_NAME):
        ui.click(tab, tab.tabRect(2))
        QtTest.QTest.qWait(150)
        header = history.topLevelItem(0)
        assert header.data(0, panel._ROLE).kind == "history_component"
        rect = history.visualRect(history.indexFromItem(header, column)).intersected(history.viewport().rect())
        ui.click(history.viewport(), rect)
        QtTest.QTest.qWait(150)
        assert area.activeSubWindow() is readonly, "History component header activated another document tab"
        ui.click(tab, tab.tabRect(1))
        QtTest.QTest.qWait(200)
        assert dock.tabs.currentIndex() == 1
        assert area.activeSubWindow() is readonly, "History to Assembly activated another document tab"

    if sketch_fixture:
        def check_revisions():
            assert controller.c.checkouts()[part]["id"] == state["id"]
            assert controller.c.head(part)["id"] == original
            assert controller.c.placements(expected["project_root"]) == pins
            parent_part = controller.c.revision(expected["project_root"])["part_id"]
            assert parent_part not in controller.c.checkouts()
            assert controller.c.head(parent_part)["id"] == expected["project_root"]

        def close_snapshot(*, edited=(), save_child=False):
            prompts.clear()
            titles = [owners()[index].Document.Label for index in edited]
            button = tabs.tabButton(tabs.currentIndex(), W.QTabBar.RightSide)
            assert area.activeSubWindow() is readonly
            timer = C.QTimer()
            child_label = definition.Document.Label if save_child else None
            if save_child:
                titles.append(child_label)
            timer.timeout.connect(lambda: answer_close(child_label))
            timer.start(150)
            try:
                if os.environ.get("PLUS_NESTED_CLOSE", "tab") == "all":
                    ui.menu("&File", "Std_CloseAllWindows")
                else:
                    ui.click(button)
                QtTest.QTest.qWait(650)
            finally:
                timer.stop()
            assert len(prompts) == len(titles), (titles, prompts)
            for title in titles:
                assert sum(f"'{title}'" in prompt for prompt in prompts) == 1, prompts
            assert not App.listDocuments(), list(App.listDocuments())
            check_revisions()

        def reopen_snapshot():
            nonlocal readonly, assembly, definition, tree
            open_project()
            readonly = area.activeSubWindow()
            assert readonly.property("FreeCADPlusSavedRevision")
            assembly = App.ActiveDocument
            definition, = [document.validate(d).Definitions[0] for d in assembly.getDependentDocuments()
                           if d != assembly and document.validate(d).Definitions[0].PlusPartId == part]
            ui.click(tab, tab.tabRect(1))
            QtTest.QTest.qWait(260)
            tree = dock.trees[1]
            first = tree.topLevelItem(0)
            if first and not first.isExpanded():
                ui.click(tree.viewport(), tree.visualItemRect(first))
                QtTest.QTest.keyClick(tree, C.Qt.Key_Right)
                QtTest.QTest.qWait(170)
            expand_chain()
            assert "Checked out by you" in item_for(tree, definition).toolTip(0)
            assert not Gui.getDocument(assembly.Name).Modified
            check_revisions()

        def edit_child(offset=None, *, route="file"):
            row = item_for(tree, definition)
            ui.dialog_after(lambda: ui.context_menu(tree.viewport(), tree.visualItemRect(row).center()),
                            edit_in_assembly, popup=True)
            QtTest.QTest.qWait(380)
            assert area.activeSubWindow() is readonly
            assert expected["number"] in tabs.tabText(tabs.currentIndex())
            sketch = definition.Document.getObject("DisposableSpline")
            viewport = edit_child_spline(ui, dock, sketch, step, offset, save_in_sketch=route == "toolbar")
            assert area.activeSubWindow() is readonly and tabs.count() == project_tabs
            if offset is not None and route == "file":
                step("save-checked-out-child")
                assert Gui.getDocument(sketch.Document.Name).Modified
                ui.click(viewport, C.QRect(30, 30, 6, 6))
                QtTest.QTest.qWait(210)
                if offset > 0:
                    ui.shortcut(C.Qt.Key_S, C.Qt.ControlModifier)
                else:
                    ui.menu("&File", "Std_Save")
                QtTest.QTest.qWait(550)
                assert not Gui.getDocument(sketch.Document.Name).Modified
                check_revisions()
            return sketch.Geometry[0].getPoles()

        def verify_child(poles):
            curve = definition.Document.getObject("DisposableSpline").Geometry[0]
            assert len(curve.getKnots()) == 5
            for before, after in zip(poles, curve.getPoles(), strict=True):
                assert (before - after).Length < 1e-10

        if len(levels) > 1:
            from itertools import combinations

            def dirty_levels():
                return [i for i, owner in enumerate(owners()) if Gui.getDocument(owner.Document.Name).Modified]

            def verify_clean_graph():
                for revision in levels:
                    uid = controller.c.revision(revision)["part_id"]
                    assert controller.c.head(uid)["id"] == revision and uid not in controller.c.checkouts()
                    assert controller.c.placements(revision) == placements[revision]
                assert not dirty_levels(), dirty_levels()

            def exercise(case, edited, delta):
                step("nested-close-" + case)
                verify_clean_graph()
                files = [Path(owner.Document.FileName) for owner in owners()]
                baseline_files = [path.read_bytes() for path in files]
                for index in edited:
                    rename(f"Intentional assembly {index}", component=owners()[index])
                assert dirty_levels() == list(edited)
                before = working.read_bytes()
                poles = edit_child(delta)
                assert (working.read_bytes() != before) == (delta is not None)
                assert dirty_levels() == list(edited)
                assert [path.read_bytes() for path in files] == baseline_files
                close_snapshot(edited=edited)
                reopen_snapshot()
                verify_child(poles)
                verify_clean_graph()
                assert all(not part_identity.name(o).startswith("Intentional assembly") for o in owners())

            exercise("clean", (), 26)
            exercise("view", (), None)
            for size in range(1, len(levels) + 1):
                for subset in combinations(range(len(levels)), size):
                    exercise("".join(map(str, subset)), subset, 26 if subset in ((1,), (1, 2)) else -27)
            close_snapshot()
            return

        step("close-after-saving-only-the-child")
        before = working.read_bytes()
        poles = edit_child(31)
        assert working.read_bytes() != before
        assert not Gui.getDocument(assembly.Name).Modified
        close_snapshot()
        step("reopen-without-check-in")
        reopen_snapshot()
        verify_child(poles)
        edit_child()
        close_snapshot()

        # Editing a linked sketch creates a child view without a standalone tab.
        # Check the checkout on disk before closing so a fallback prompt cannot
        # mask a toolbar Save that silently targeted the assembly.
        for route, offset in (("close", -24), ("toolbar", 23)):
            step("child-save-" + route)
            reopen_snapshot()
            prior = working.read_bytes()
            poles = edit_child(offset, route=route)
            assert not Gui.getDocument(assembly.Name).Modified
            assert Gui.getDocument(definition.Document.Name).Modified == (route == "close")
            assert (working.read_bytes() != prior) == (route == "toolbar")
            close_snapshot(save_child=route == "close")
            assert working.read_bytes() != prior
            step("reopen-child-save-" + route)
            reopen_snapshot()
            verify_child(poles)
            close_snapshot()

        step("preserve-a-real-parent-edit-before-saving-child")
        reopen_snapshot()
        owner = document.validate(assembly).Definitions[0]
        rename("Explicit parent change", component=owner)
        assert Gui.getDocument(assembly.Name).Modified
        poles = edit_child(-27)
        assert Gui.getDocument(assembly.Name).Modified
        close_snapshot(edited=[0])
        step("verify-child-after-discarding-parent-edit")
        reopen_snapshot()
        verify_child(poles)
        assert part_identity.name(document.validate(assembly).Definitions[0]) != "Explicit parent change"
        close_snapshot()
        return

    step("check-in-saved-child-separately")
    check_in_child()
    head = controller.c.head(part)
    assert head["id"] != original and head["base_id"] == original and head["draft"]
    assert part not in controller.c.checkouts()
    saved_name(controller.c.vault.blob(head["sha256"]), "Snapshot Save Fixture Resumed")
    assert controller.c.placements(expected["project_root"]) == pins

    current = next(i for i in range(tabs.count()) if expected["number"] in tabs.tabText(i))
    ui.click(tabs, tabs.tabRect(current))
    QtTest.QTest.qWait(300)
    baseline = source.read_bytes()
    step("edit-parent-before-saving-child")
    owner = document.validate(assembly).Definitions[0]
    rename("Modified parent fixture", component=owner)
    assert Gui.getDocument(assembly.Name).Modified
    step("checkout-save-and-check-in-without-an-active-checkout")
    rename("Snapshot Save Fixture Third")
    save("Check Out, Save && Check In", "Check in directly")
    newest = controller.c.head(part)
    assert newest["base_id"] == head["id"] and newest["note"] == "Check in directly"
    assert part not in controller.c.checkouts()
    saved_name(controller.c.vault.blob(newest["sha256"]), "Snapshot Save Fixture Third")
    assert source.read_bytes() == baseline and controller.c.placements(expected["project_root"]) == pins

    assert Gui.getDocument(assembly.Name).Modified
    assert not Gui.getDocument(definition.Document.Name).Modified
    step("conflict-save-open-child-as-next-draft")
    from unittest.mock import patch
    live = definition.Document
    gui = Gui.getDocument(live.Name)
    rename("Earlier working file")
    save("Check Out && Save")
    ticket = controller.c.checkouts()[part]
    checkout = Path(ticket["working_path"])
    saved_name(checkout, "Earlier working file")
    # Simulate a reopened read-only tab which has no session fingerprint.
    controller.saved_edits[source] = (newest["id"], None)
    rename("Recovered current edits")
    prior_bytes = checkout.read_bytes()
    recoveries = controller.library.working.parent / "Recovery"

    def conflict(choice, *, expected_error=None):
        def choose(box):
            assert box.objectName() == "CroftSaveDraftConflict", box.windowTitle()
            assert expected["number"] in " ".join(w.text() for w in box.findChildren(W.QLabel))
            if choice == "blocked":
                assert box.draft is None and box.copy.isEnabled()
                box.grab().save(str(output / "draft-blocked.png"))
                ui.click(box.cancel)
                return
            assert box.draft and box.draft.isEnabled()
            assert box.cancel.isDefault()
            box.grab().save(str(output / "draft-conflict.png"))
            if choice == "cancel":
                ui.click(box.cancel)
                return
            if choice == "copy":
                ui.click(box.copy)
            else:
                ui.click(box.note)
                QtTest.QTest.keyClicks(box.note, "Recover my open edits")
                if choice == "race":
                    checkout.write_bytes(baseline)
                    try:
                        ui.click(box.draft)
                        assert checkout.read_bytes() == baseline
                    finally:
                        checkout.write_bytes(prior_bytes)
                else:
                    ui.click(box.draft)
            QtTest.QTest.qWait(180)
            info = box.status.text()
            assert box.status.isVisible(), info
            if expected_error:
                assert expected_error in info, info
                assert not box.draft.isEnabled()
                box.grab().save(str(output / "draft-failed.png"))
                ui.click(box.cancel)
            else:
                assert Path(box.location.text()).is_file(), info
                box.grab().save(str(output / ("draft-" + choice + ".png")))
                ui.click(next(w for w in box.findChildren(W.QPushButton) if w.text() == "Continue Editing"))
        ui.dialog_after(lambda: ui.menu("&File", "Std_Save"), choose)
        QtTest.QTest.qWait(260)
        assert live.Name in App.listDocuments() and Path(live.FileName) == source
        assert part_identity.name(definition) == "Recovered current edits"
        assert source.read_bytes() == baseline and controller.c.placements(expected["project_root"]) == pins
        assert Gui.getDocument(assembly.Name).Modified
        if choice != "draft" or expected_error:
            assert gui.Modified and checkout.read_bytes() == prior_bytes
            assert controller.c.checkouts()[part]["id"] == ticket["id"]
            assert controller.c.head(part)["id"] == newest["id"]

    conflict("cancel")
    step("recover-separately-and-keep-editing")
    conflict("copy")
    copies = list(recoveries.glob("*/Current/**/" + checkout.name))
    assert len(copies) == 1, copies
    saved_name(copies[0], "Recovered current edits")
    step("other-owner-and-stale-checkout-allow-recovery-only")
    foreign = dict(ticket, actor_id="another-actor")
    with patch.object(controller.c, "checkouts", return_value={part: foreign}):
        conflict("blocked")
    assert controller.library.snapshot_conflict(head, None)[1] is None
    with patch.object(controller.library, "_checkout_open", return_value=True):
        conflict("blocked")
    assert controller.library.snapshot_conflict(newest, (checkout, ticket["id"], "replaced"))[1] is None
    step("working-copy-changed-after-prompt")
    conflict("race", expected_error="checkout changed")
    step("draft-failure-restores-previous-work")
    with patch.object(controller.library, "check_in", side_effect=ValueError("Injected check-in failure")):
        conflict("draft", expected_error="Injected check-in failure")
    step("check-in-recovery-without-closing")
    conflict("draft")
    draft = controller.c.head(part)
    assert draft["base_id"] == newest["id"] and draft["draft"] == newest["draft"] + 1
    assert draft["note"] == "Recover my open edits"
    assert controller.saved_edits[source] == (draft["id"], None)
    assert part not in controller.c.checkouts() and not gui.Modified
    saved_name(controller.c.vault.blob(draft["sha256"]), "Recovered current edits")
    assert controller.library.snapshot_conflict(newest, None)[1] is None
    backups = list(recoveries.glob("*/Previous/**/" + checkout.name))
    assert len(backups) == 2 and all(p.read_bytes() == prior_bytes for p in backups)
    step("continue-editing-after-draft")
    rename("Follow-up after draft")
    save("Cancel")
    assert gui.Modified and controller.c.head(part)["id"] == draft["id"]
    assert part_identity.name(definition) == "Follow-up after draft"
    # The fixture's pending-close check expects the parent alone to be edited.
    live.undo()
    QtTest.QTest.qWait(200)
    assert part_identity.name(definition) == "Recovered current edits"
    gui.Modified = False

    assembly_label = assembly.Label
    step("edit-top-level-part-number")
    close = tabs.tabButton(tabs.currentIndex(), W.QTabBar.RightSide)
    C.QTimer.singleShot(400, answer_close)
    ui.click(close)
    QtTest.QTest.qWait(550)
    assert len(prompts) == 1 and assembly_label in prompts[0], prompts
    edit_root_number()
