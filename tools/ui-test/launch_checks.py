# SPDX-License-Identifier: LGPL-2.1-or-later
"""Check startup, the document-tab plus button, and exact recent PLM revisions."""

import json
import os
from pathlib import Path
import shutil
import sys
from xml.etree import ElementTree as ET


def seed(executable, profile, output, state, fixture):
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
        previous = os.environ.get("LOCALAPPDATA")
        os.environ["LOCALAPPDATA"] = str(profile / "local")
        try:
            from croft_plm import Catalog
            from freecad_plus import plm
            source = output / "Recent-fixture.cadprt"
            shutil.copyfile(fixture, source)
            with Catalog(database, vault) as catalog:
                batch = plm.prepare(catalog, [source])
                part = batch[0].part_id
                old = catalog.check_in(batch, note="Disposable original")[part]
                recent_batch = plm.prepare(catalog, [source], bases={part: old})
                new = catalog.check_in(recent_batch, note="Disposable follow-up")[part]
                assert old != new
                recent = catalog.revision(new)
                ET.SubElement(storage, "FCText", Name="Recent_" + catalog.workspace.replace("-", "")).text = json.dumps([old])
                (output / "expected-recent.json").write_text(
                    json.dumps({"old": old, "new": new, "number": recent["part_number"]}),
                    encoding="utf-8",
                )
        finally:
            if previous is None:
                del os.environ["LOCALAPPDATA"]
            else:
                os.environ["LOCALAPPDATA"] = previous
            for handle in dlls:
                handle.close()
    tree.write(target, encoding="utf-8", xml_declaration=True)


def check_launch(ui, output, progress, route):
    from PySide6 import QtCore as C, QtTest, QtWidgets as W

    def step(action):
        progress(output, "step", action=action)

    area = ui.main.findChild(W.QMdiArea)
    plus = ui.main.findChild(W.QToolButton, "newStartTabButton")
    assert area is not None and plus is not None
    expected = "Croft PLM" if route == "launch-configured" else "Start"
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
    if route != "launch-configured":
        return

    tabs = next(bar for bar in area.findChildren(W.QTabBar)
                if any(bar.tabText(i) == "Croft PLM" for i in range(bar.count())))
    index = next(i for i in range(tabs.count()) if tabs.tabText(i) == "Croft PLM")
    ui.click(tabs, tabs.tabRect(index))
    catalog = ui.main.findChild(W.QWidget, "CroftWorkspace")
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

    step("open-recent-files")
    navigate("Recent Files")
    assert recent_ids() == [expected["old"]], recent_ids()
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
    step("verify-exact-recent-order")
    index = next(i for i in range(tabs.count()) if tabs.tabText(i) == "Croft PLM")
    ui.click(tabs, tabs.tabRect(index))
    navigate("Recent Files")
    assert recent_ids() == [expected["new"], expected["old"]], recent_ids()
