# SPDX-License-Identifier: LGPL-2.1-or-later
"""Real FreeCAD controls, synthetic independent files and a disposable profile."""
from pathlib import Path
import json
import os
import shutil
import tempfile
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

import FreeCAD as App
import numpy as np
from PySide6 import QtCore as C, QtTest, QtWidgets as W

import TestPLMAdapter as fixtures
from freecad_plus import document, editing, hierarchy, part_identity, plm_dialogs as forms
from freecad_plus import plm_thumbnail_queue, plm_ui, plm_viewer, plm_work


class TestPreviewMeshCache(unittest.TestCase):
    def test_strip_thumbnail_retains_full_length_and_enlarges_detail_only_in_grid(self):
        low = np.array(((0, 0, 0), (600, 0, 0), (600, 10, 0), (0, 10, 0)), dtype=float)
        faces = np.array(((0, 1, 2), (0, 2, 3)))
        normals = np.tile([0., 0., 1.], (4, 1))
        colors = np.tile([.2, .5, .25], (4, 1))
        strip = plm_viewer.Mesh(low, faces, normals, colors)
        image = plm_viewer.thumbnail_image(strip).toImage()
        self.assertEqual((image.width(), image.height()), (320, 210))
        self.assertLess(image.pixelColor(160, 63).green(), 200)
        self.assertLess(image.pixelColor(160, 165).green(), 200)
        self.assertEqual(image.pixelColor(15, 126).name(), '#637c91')
        normal = plm_viewer.Mesh(low * (1, 50, 1), faces, normals, colors)
        self.assertEqual(plm_viewer.thumbnail_image(normal).toImage(),
                         plm_viewer.images([normal], size=(320, 210))[0].toImage())

    def test_existing_thumbnail_still_queues_missing_preview(self):
        key = str(uuid4())
        row = {"id": key, "sha256": "fixture"}
        library = Mock()
        library.catalog.workspace = "fixture"
        library.catalog.revision.return_value = row
        with tempfile.TemporaryDirectory() as temporary:
            images = Path(temporary) / "v1"
            images.mkdir()
            with patch.object(plm_viewer, "thumbnail_directory", return_value=images):
                plm_viewer.thumbnail_path(library, row).touch()
                queue = Mock(library=library, jobs=Path(temporary) / "jobs")
                self.assertTrue(plm_thumbnail_queue.ThumbnailQueue.enqueue(queue, [key]))
                self.assertTrue((queue.jobs / (key + ".job")).exists())

    def test_saved_geometry_reuses_only_its_own_pinned_revision_and_recovers_bad_cache(self):
        points = np.array(((0, 0, 0), (1, 0, 0), (0, 1, 0)), dtype=np.float32)
        mesh = plm_viewer.Mesh(points, np.array(((0, 1, 2),)), points, points)
        library = Mock()
        library.catalog.workspace = "fixture"
        library.catalog.revision.side_effect = lambda key: {"id": key, "sha256": "same-source-bytes"}

        def read_snapshot(*args, on_snapshot, **kwargs):
            on_snapshot((mesh, 2))
            return mesh, 2

        with tempfile.TemporaryDirectory() as temporary:
            images = Path(temporary) / "v1"
            with patch.object(plm_work, "inspect_revision", side_effect=read_snapshot) as read:
                plm_viewer.load_mesh(library, "first", thumbnail_dir=images)
                cached, count = plm_viewer.load_mesh(library, "first", with_count=True, thumbnail_dir=images)
                np.testing.assert_array_equal(cached.faces, mesh.faces)
                self.assertEqual(count, 2)
                self.assertEqual(read.call_count, 1)
                plm_viewer.load_mesh(library, "second", thumbnail_dir=images)
                self.assertEqual(read.call_count, 2)
                path = plm_viewer.mesh_path(library, library.catalog.revision("first"), thumbnail_dir=images)
                path.write_bytes(b"malformed")
                with patch.object(plm_viewer.diagnostics, "report"):
                    plm_viewer.load_mesh(library, "first", thumbnail_dir=images)
                self.assertEqual(read.call_count, 3)


class TestPendingFolders(unittest.TestCase):
    """Use only temporary path markers, without opening a CAD document."""
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.catalog = Mock(workspace="test")
        self.catalog.vault.database = Path(tmp.name).resolve() / "demo.sqlite"
        self.catalog.vault.root = self.catalog.vault.database.parent / "Vault"
        self.catalog.head.return_value = None
        self.catalog.checkouts.return_value = {}
        self.prefs = Mock()
        self.values = {}
        self.prefs.GetString.side_effect = self.values.get
        self.prefs.SetString.side_effect = self.values.__setitem__
        self.lib = self.restart()

    def restart(self):
        return plm_work.Library(self.catalog, self.prefs)

    def marker(self, depth):
        path = self.lib.folder().joinpath(*(["parent"] * depth), "Sample-abcd0123.cadprt")
        path.parent.mkdir(parents=True)
        path.touch()
        return path

    def track(self, path):
        header = dict(display=("EX", "Example"), part_id=str(uuid4()), uid=str(uuid4()))
        with patch.object(plm_work.external, "archive_graph", return_value={path: header}):
            self.lib.track_new(path)
        return plm_work.file_contract.PartIdentity(header["part_id"], header["uid"])

    def test_distinct_duplicate_paths_survive_restart(self):
        paths = [self.marker(depth) for depth in (0, 1, 1, 2)]
        expected = {p: self.track(p) for p in paths}
        lib = self.restart()
        self.assertEqual(len(lib.pending), 4)
        with patch.object(document, "open_document") as opening:
            for path, identity in expected.items():
                lib.resume_new(path.parent.relative_to(lib.working).as_posix())
                opening.assert_called_with(path, expected=identity)

    def test_picker_never_borrows_another_owners_label_or_loses_recovery_entries(self):
        paths = [self.marker(depth) for depth in (0, 1, 2)]
        for path in paths:
            self.track(path)
        lib = self.restart()
        expected = [(key, item["label"]) for key, item in lib.pending.items()]
        paths[0].unlink()
        self.assertEqual(list(lib.pending_labels()), expected)  # missing and unreadable
        item = list(lib.pending.values())[1]
        for changed in ("part_id", "uid"):
            header = dict(display=("WRONG", "Other"), part_id=item["part"], uid=item["uid"])
            header[changed] = str(uuid4())
            with patch.object(plm_work.external, "archive_graph", return_value={paths[1]: header}):
                self.assertEqual(list(lib.pending_labels()), expected)

    def legacy(self):
        path = self.marker(2)
        identity = self.track(path)
        item, = self.lib.pending.values()
        self.values[self.lib.pending_key] = json.dumps({"parent": item})
        return path, identity

    def test_legacy_key_migrates_only_after_identity_checked_open(self):
        path, expected = self.legacy()
        lib = self.restart()
        with patch.object(document, "open_document", side_effect=ValueError("identity changed")):
            with self.assertRaisesRegex(ValueError, "identity changed"):
                lib.resume_new("parent")
        self.assertIn("parent", self.restart().pending)
        with patch.object(document, "open_document") as opening:
            lib.resume_new("parent")
            opening.assert_called_once_with(path, expected=expected)
        self.assertEqual(list(self.restart().pending), [path.parent.relative_to(lib.working).as_posix()])

    def test_ambiguous_or_missing_legacy_file_never_opens(self):
        path, _ = self.legacy()
        other = self.marker(1)
        with patch.object(document, "open_document") as opening:
            with self.assertRaisesRegex(ValueError, "uniquely"):
                self.restart().resume_new("parent")
            path.unlink()
            other.unlink()
            with self.assertRaisesRegex(ValueError, "uniquely"):
                self.restart().resume_new("parent")
            opening.assert_not_called()

    def test_reject_unmanaged_folder_and_filenames(self):
        path = self.marker(1)
        self.track(path)
        key, = self.lib.pending
        item = self.lib.pending[key]
        invalid = {key: dict(item, file="../Sample-abcd0123.cadprt"),
                   key + "/..": item, key + "/other": item, str(path.parent): item}
        self.values[self.lib.pending_key] = json.dumps(invalid)
        self.assertFalse(self.restart().pending)


class TestPLMUI(unittest.TestCase):
    def setUp(self):
        if (not os.environ.get("PLUS_TEST_DIR") or App.listDocuments() or plm_ui.enabled()
                or not Path(App.getUserAppDataDir()).resolve().is_relative_to(
                    Path(os.environ["PLUS_TEST_DIR"]).resolve())):
            self.skipTest("Use an empty disposable Plus GUI profile")
        self.root = Path(tempfile.mkdtemp(dir=os.environ["PLUS_TEST_DIR"]))
        self.vault = self.root / "Vault"
        self.vault.mkdir()
        self.db = self.root / "Local" / "db.sqlite"
        self.fixture = fixtures.TestPLMAdapter()
        self.fixture.parts = self.root / "Working" / "Parts"
        self.fixture.parts.mkdir(parents=True)
        self.addCleanup(self.disable)
        self.addCleanup(self.fixture.close)
        self.page = plm_ui.Preferences()
        self.page.enable.setChecked(True)
        self.page.vault.setText(str(self.vault))
        self.page.database.setText(str(self.db))
        self.page.saveSettings()
        self.ctrl = plm_ui._controller
        self.lib = self.ctrl.library
        self.c = self.lib.catalog
        self.assertTrue(plm_ui.enabled())

    def disable(self):
        self.page.enable.setChecked(False)
        self.page.saveSettings()
        QtTest.QTest.qWait(60)
        self.assertIsNone(plm_ui._controller)

    def assembly(self):
        wing, pin, washer = self.fixture.assembly()
        self.pid, self.cid = wing.PlusPartId, pin.PlusPartId
        self.path = Path(wing.Document.FileName)
        self.plan = self.lib.plan(self.path)
        self.assertEqual(set(self.plan), {self.pid, self.cid})
        self.pin = pin
        self.drafts, warning = self.lib.check_in(self.plan, {self.pid: "", self.cid: "12 mm"}, "Wing", "Initial")
        self.assertFalse(warning)
        return self.drafts[self.pid], self.drafts[self.cid]

    def released(self):
        parent, child = self.assembly()
        result, warning = self.lib.release([parent, child])
        self.assertFalse(warning)
        return result[parent], result[child]

    def purchase_views(self):
        from croft_plm.workspace import Workspace
        parent, child = self.released()
        self.fixture.close()
        w = Workspace(self.c)
        project, = w.projects()
        w.pin(project['name'], parent, project)
        self.ctrl.show_workspace(True)
        QtTest.QTest.qWait(100)
        tab = self.ctrl.workspace.widget()
        tab.go("All Components")
        return tab, self.ctrl.show(child), parent, child

    def test_checkout_from_protected_snapshot_preserves_other_documents(self):
        import FreeCADGui as Gui

        parent, _ = self.assembly()
        self.fixture.close()
        keep = App.newDocument("KeepCheckoutTest")
        self.ctrl.show_workspace(True)
        self.ctrl.open_saved_document(parent)
        paths, _ = self.ctrl.saved_graphs[parent]
        opened = {Path(d.FileName).resolve(): d.Name for d in App.listDocuments().values()
                  if d.FileName and Path(d.FileName).resolve() in paths}
        self.assertEqual(set(opened), set(paths))
        root = next(name for path, name in opened.items() if paths[path] == parent)
        view = Gui.getDocument(root)
        view.Modified = True
        with patch.object(W.QMessageBox, "question") as confirm:
            with self.assertRaisesRegex(ValueError, "changed read-only tab"):
                self.ctrl.working_copy(parent)
            confirm.assert_not_called()
        view.Modified = False
        with patch.object(W.QMessageBox, "question", return_value=W.QMessageBox.No):
            self.assertIsNone(self.ctrl.working_copy(parent))
        self.assertIn(parent, self.ctrl.saved_documents)
        self.assertFalse(self.c.checkouts())
        with patch.object(W.QMessageBox, "question", return_value=W.QMessageBox.Yes):
            checked_out = self.ctrl.working_copy(parent)
        self.assertIn(keep.Name, App.listDocuments())
        self.assertNotIn(parent, self.ctrl.saved_documents)
        self.assertFalse(any(path.exists() for path in paths))
        self.assertEqual(self.c.checkouts()[self.pid]["revision_id"], parent)
        self.assertTrue(self.lib.binding(checked_out.FileName)["edit"])
        QtTest.QTest.qWait(40)
        self.assertIn(checked_out.Name, App.listDocuments())

    def test_component_labels_show_bound_revisions_in_all_tabs(self):
        from freecad_plus import panel

        parent, child = self.released()
        with patch.object(W.QMessageBox, "question", return_value=W.QMessageBox.Yes):
            working = self.ctrl.working_copy(parent, self.cid)
        self.pin.Document.Stock.Length = 20
        document.save_document(self.pin.Document)
        plan = self.lib.plan(self.pin.Document.FileName)
        drafts, _ = self.lib.check_in(plan, {self.cid: ""}, "Wing", "Longer pin")
        self.assertNotEqual(self.c.head(self.cid)["id"], child)
        path = working.FileName
        self.fixture.close()
        self.lib.end_work(path)
        self.ctrl.show_workspace(True)
        self.ctrl.open_saved_document(parent)

        root = document.validate(App.ActiveDocument)
        editing.edit((root.Group[0],))
        widget = panel._panel
        widget.refresh()
        parent_row = self.c.revision(parent)
        child_row = self.c.revision(child)
        parent_caption = f"{parent_row['part_number']} · {parent_row['label']}"
        child_caption = f"{child_row['part_number']} · {child_row['label']}"
        for index, kind, column, caption in ((0, "model", 1, parent_caption),
                                              (1, "assembly", 1, parent_caption),
                                              (2, "history_component", panel.HistoryTree.FEATURE_NAME, parent_caption)):
            self.assertIn(caption, [item.text(column) for item in widget._maps[index].values()
                                    if item.data(0, panel._ROLE).kind == kind])
        self.assertEqual([item.text(1) for item in widget._maps[1].values()
                          if item.data(0, panel._ROLE).kind == "occurrence"], [child_caption, child_caption])
        self.assertEqual(self.ctrl.saved_documents[parent].windowTitle(), parent_caption + " · Read-only")

        with patch.object(W.QMessageBox, "question", return_value=W.QMessageBox.Yes):
            working = self.ctrl.working_copy(parent)
        widget.refresh()
        area = self.ctrl.window.findChild(W.QMdiArea)
        self.assertTrue(area.activeSubWindow().windowTitle().startswith(parent_caption))
        self.assertEqual(document.validate(working).Definitions[0].Id, parent_row["part_number"])

    def test_open_saved_child_replaces_only_conflicting_snapshot(self):
        parent, child = self.released()
        self.fixture.close()
        self.ctrl.show_workspace(True)
        self.ctrl.open_saved_document(parent)
        with patch.object(W.QMessageBox, "question", return_value=W.QMessageBox.Yes):
            self.ctrl.open_saved_document(child)
        QtTest.QTest.qWait(40)
        self.assertEqual(set(self.ctrl.saved_documents), {child})
        self.assertFalse(self.c.checkouts())

    def test_workspace_error_records_the_action_and_displayed_cause(self):
        from freecad_plus import plm_workspace

        self.ctrl.show_workspace(True)
        tab = self.ctrl.workspace.widget()

        def fail():
            raise ValueError("Save the working component before checking in")

        with patch.object(plm_workspace.diagnostics, "report") as report:
            tab.safe(fail, operation="Check In")
        self.assertEqual(tab.note.text(), "Save the working component before checking in")
        report.assert_called_once_with(tab.note.text(), event="plm_workspace_error",
                                       operation="Check In", context={"page": tab.view})

    def test_purchase_edits_in_both_browsers_preserve_bom(self):
        from freecad_plus.plm_purchase_columns import HEADERS, LABEL
        tab, browser, parent, child = self.purchase_views()
        tree, table = tab.tree, browser.parts
        def node():
            return next(tree.topLevelItem(i) for i in range(tree.topLevelItemCount())
                        if tree.topLevelItem(i).data(0, C.Qt.UserRole)["id"] == child)
        def edit(view, index, text, mouse=False):
            view.setCurrentIndex(index)
            view.scrollTo(index)
            view.setFocus()
            QtTest.QTest.qWait(60)
            if mouse:
                QtTest.QTest.mouseDClick(view.viewport(), C.Qt.LeftButton, C.Qt.NoModifier,
                                         view.visualRect(index).center())
            else:
                QtTest.QTest.keyClick(view, C.Qt.Key_F2)
            editor = view.findChild(W.QLineEdit)
            self.assertIsNotNone(editor)
            editor.selectAll()
            QtTest.QTest.keyClicks(editor, text)
            QtTest.QTest.keyClick(editor, C.Qt.Key_Return)
            QtTest.QTest.qWait(100)
        self.assertEqual(tuple(tree.headerItem().text(i) for i in range(5, 9)), HEADERS)
        self.assertEqual(tuple(table.horizontalHeaderItem(i).text() for i in range(6, 10)), HEADERS)
        edit(tree, tree.indexFromItem(node(), 6), '8.49', mouse=True)
        edit(tree, tree.indexFromItem(node(), 7), '100')
        self.assertEqual(node().data(8, LABEL), '$0.0849')
        browser.show_revision(child)
        self.assertEqual(table.item(table.currentRow(), 9).data(LABEL), '$0.0849')
        edit(table, table.model().index(table.currentRow(), 7), '4.50')
        self.assertEqual(node().data(8, LABEL), '$0.045')
        self.assertEqual(self.c.bom(parent), {child: 2})
        self.assertFalse(self.ctrl.previews)
        tab.go('All Components')
        self.assertEqual(tree.columnCount(), 9)
        row = next(tree.topLevelItem(i) for i in range(tree.topLevelItemCount())
                   if tree.topLevelItem(i).data(0, C.Qt.UserRole)['id'] == child)
        self.assertEqual(row.data(8, LABEL), '$0.045')
        tab.go('Projects')
        self.assertEqual(tree.columnCount(), 3)

    def test_purchase_link_paste_copy_and_invalid_values(self):
        from PySide6 import QtGui as G
        from freecad_plus.plm_purchase_columns import LABEL
        from freecad_plus.plm_purchasing import purchases
        tab, browser, parent, child = self.purchase_views()
        table = browser.parts
        clipboard = Mock()
        address = 'https://www.digikey.com/example'
        def paste(column, value):
            browser.show_revision(child)
            table.setCurrentCell(table.currentRow(), column)
            clipboard.text.return_value = value
            QtTest.QTest.keyClick(table, C.Qt.Key_V, C.Qt.ControlModifier)
            QtTest.QTest.qWait(100)
        with patch.object(W.QApplication, 'clipboard', return_value=clipboard), \
                patch.object(G.QDesktopServices, 'openUrl', return_value=True) as launch, \
                patch.object(W.QMessageBox, 'warning') as warning:
            paste(6, address)
            browser.show_revision(child)
            table.setCurrentCell(table.currentRow(), 6)
            self.assertEqual(table.currentItem().data(LABEL), 'DigiKey')
            QtTest.QTest.keyClick(table, C.Qt.Key_C, C.Qt.ControlModifier)
            clipboard.setText.assert_called_once_with(address)
            QtTest.QTest.mouseClick(table.viewport(), C.Qt.LeftButton, C.Qt.NoModifier,
                                    table.visualRect(table.currentIndex()).center())
            launch.assert_called_once_with(C.QUrl(address))
            paste(6, 'file:///private')
            paste(8, '0')
            paste(9, '100')
            self.assertEqual(warning.call_count, 2)
            self.assertEqual(purchases(self.c)[self.cid, None].url, address)
            self.assertIsNone(purchases(self.c)[self.cid, None].count)
            self.assertFalse(self.ctrl.previews)

    def test_private_number_never_enters_the_package_or_views(self):
        from freecad_plus import plm_inventory
        tab, browser, parent, child = self.purchase_views()
        secret = 'private-example-number-799'
        self.ctrl.set_inventory_reference(child, secret)
        self.assertEqual(self.ctrl.inventory_reference(child), secret)
        self.assertIsNone(self.ctrl.inventory_reference(parent))
        self.assertTrue(plm_inventory._path(self.c).is_relative_to(Path(os.environ['PLUS_TEST_DIR'])))
        self.assertNotIn(secret, str(tab.tree.topLevelItem(0).child(0).data(0, C.Qt.UserRole)))
        self.assertNotIn(secret, str(browser.all_rows))
        self.lib.package(parent, self.root / 'Export')
        for file in (self.root / 'Export').rglob('*'):
            if file.is_file():
                self.assertNotIn(secret.encode(), file.read_bytes())
        self.ctrl.set_inventory_reference(child, None)
        self.assertIsNone(self.ctrl.inventory_reference(child))

    def test_workspace_shares_the_modeling_dock_geometry(self):
        from freecad_plus import panel

        App.newDocument("DockLayoutPart")
        window = self.ctrl.window
        area = window.findChild(W.QMdiArea)
        modeling = area.activeSubWindow()
        left = panel.show_panel()
        right = window.findChild(W.QDockWidget, "Tasks")
        for dock in (left, right):
            was_visible = not dock.isHidden()
            self.addCleanup(dock.setVisible, was_visible)
            dock.show()
        QtTest.QTest.qWait(350)
        left_width = left.width()
        right_bounds = C.QRect(right.mapTo(window, C.QPoint()), right.size())
        mdi_bounds = area.geometry()
        tab = self.ctrl.show_workspace()
        QtTest.QTest.qWait(80)
        docks = self.ctrl.workspace_docks
        tabs = area.findChild(W.QTabBar)
        order = [tabs.tabText(i) for i in range(tabs.count())]
        positions = [tabs.tabRect(i) for i in range(tabs.count())]
        self.assertIn("Croft PLM", order)
        self.assertFalse(area.tabsMovable())
        self.assertTrue(docks.navigation.isVisible())
        self.assertEqual(docks.navigation.width(), left_width)
        self.assertEqual(docks.actions.geometry(), right_bounds)
        self.assertEqual(area.geometry(), mdi_bounds)
        self.assertFalse(left.widget().isEnabled())
        self.assertFalse(right.widget().isEnabled())
        tab.nav.itemActivated.emit(tab.nav.topLevelItem(1), 0)
        self.assertEqual(tab.view, "Collections")
        area.setActiveSubWindow(modeling)
        QtTest.QTest.qWait(80)
        self.assertFalse(docks.navigation.isVisible())
        self.assertFalse(docks.actions.isVisible())
        self.assertTrue(left.widget().isEnabled())
        self.assertTrue(right.widget().isEnabled())
        self.assertEqual(area.geometry(), mdi_bounds)
        self.assertEqual([tabs.tabText(i) for i in range(tabs.count())], order)
        self.assertEqual([tabs.tabRect(i) for i in range(tabs.count())], positions)
        area.setActiveSubWindow(self.ctrl.workspace)
        QtTest.QTest.qWait(80)
        self.assertEqual(tab.view, "Collections")
        self.assertEqual(docks.actions.geometry(), right_bounds)

    def test_workspace_project_and_mesh(self):
        from croft_plm.workspace import Workspace
        parent, child = self.released()
        self.fixture.close()
        w = Workspace(self.c)
        p, = w.projects()
        w.pin(p['name'], parent, p)
        self.ctrl.show_workspace(True)
        QtTest.QTest.qWait(100)
        tab = self.ctrl.workspace.widget()
        self.assertEqual(tab.tree.topLevelItemCount(), 1)
        tab.activate(tab.tree.topLevelItem(0))
        self.assertEqual(tab.view, "Project")
        node = tab.tree.topLevelItem(0).child(0)
        self.assertEqual(node.text(3), "2")
        tab.tree.setCurrentItem(node)
        self.assertEqual(tab.focus, child)
        for name in ("Revisions", "Where Used", "Change History", "Overview"):
            tab.show_detail(name)
            QtTest.QTest.qWait(10)
        self.ctrl.publish_mesh(child)
        self.assertGreater(w.plate(child).stat().st_size, 80)
        tab.set_mode("Bill of Materials")
        self.assertEqual(tab.tree.topLevelItem(0).text(3), "2")
        tab.set_mode("Part Tree")
        tab.tree.setCurrentItem(tab.tree.topLevelItem(0).child(0))
        area = self.ctrl.workspace.mdiArea()
        windows = set(area.subWindowList())
        tab.open_revision(child)
        self.assertEqual(tab.view, "Open")
        QtTest.QTest.qWait(100)
        image = tab.preview.grabFramebuffer().scaled(32, 32)
        self.assertGreater(len({image.pixel(x, y) for x in range(32) for y in range(32)}), 1)
        pair = tab.compare_images(child, child)
        self.assertEqual([p.size() for p in pair], [C.QSize(560, 360)] * 2)
        self.assertEqual(set(area.subWindowList()), windows)
        self.assertIn(child, self.ctrl.loaded_previews())
        tab.back()
        self.assertEqual(tab.view, "Project")
        self.assertEqual(tab.focus, child)
        self.assertNotIn(child, self.ctrl.loaded_previews())
        for _ in range(3):
            # Retain the prior item's wrapper across Back. The listing
            # must detach the old row before the new tree is populated.
            prior = tab.tree.currentItem()
            tab.open_revision(child)
            tab.back()
            self.assertIsNone(prior.treeWidget())
            self.assertEqual(tab.focus, child)
            self.assertEqual(set(area.subWindowList()), windows)
        tab.search.setText("missing")
        self.assertIsNone(tab.selection)
        tab.search.clear()
        self.assertIsNotNone(tab.selection)
        self.ctrl.show_workspace(True)
        self.assertEqual(tab.view, "Projects")
        tab.activate(tab.tree.topLevelItem(0))
        self.assertEqual(tab.focus, parent)

    def test_workspace_collection_nesting_and_legacy_project_filter(self):
        from freecad_plus.plm_catalog import retired_project_ids

        parent, child = self.released()
        self.fixture.close()
        tab = self.ctrl.show_workspace(True)
        self.assertEqual(tab.tree.topLevelItemCount(), 0)
        tab.kind.setCurrentText("Legacy groups")
        self.assertEqual(tab.tree.topLevelItem(0).text(0), "Wing")
        folders = tab.collections
        folders.add_starters()
        starter_count = len(folders.folders())
        folders.add_starters()
        self.assertEqual(len(folders.folders()), starter_count)
        root = next(key for key, row in folders.folders().items() if row["name"] == "Batteries and holders")
        nested = next(key for key, row in folders.folders().items() if row["name"] == "AAA holders")
        folders.add(nested, child)
        folders.add(nested, child, pinned=True)
        self.assertEqual(folders.members(root, True), [child])
        stale = folders.folders()[root]
        with self.assertRaisesRegex(ValueError, "cannot contain"):
            folders.update(stale, name="Batteries and holders", parent=nested)
        self.assertEqual(self.c.bom(parent), {child: 2})
        tab.go("Collection", root)
        self.assertEqual(tab.tree.topLevelItemCount(), 2)
        tab.nested.setChecked(False)
        self.assertEqual(tab.tree.topLevelItemCount(), 1)
        legacy = tab.w.projects()[0]
        with self.assertRaisesRegex(ValueError, "Copy all components"):
            with folders.workspace.write():
                folders.retire_legacy_groups([legacy["id"]])
        folders.add(root, parent)
        with folders.workspace.write():
            folders.retire_legacy_groups([legacy["id"]])
        tab.go("Projects")
        tab.kind.setCurrentText("Legacy groups")
        self.assertEqual(tab.tree.topLevelItemCount(), 0)
        self.assertEqual(retired_project_ids(self.c), {legacy["id"]})
        self.assertEqual(tab.w.projects(), [legacy])
        self.assertEqual(self.c.bom(parent), {child: 2})


    def test_new_vault_only_on_explicit_setup(self):
        self.disable()
        root = self.root / "NewVault"
        db = self.db.with_name("new.sqlite")
        for folder, setup in ((root, False), (root / "missing", True), (self.db, True)):
            with self.assertRaises(ValueError):
                plm_ui.start(str(folder), str(db), setup=setup)
            self.assertFalse(root.exists())
            self.assertFalse(db.exists())
        self.page.enable.setChecked(True)
        self.page.vault.setText(str(root))
        self.page.database.setText(str(db))
        self.page.saveSettings()
        self.assertTrue((root / ".croft-plm").is_file())
        self.assertTrue(db.is_file())
        plm_ui.stop()
        missing = self.root / "Offline"
        with self.assertRaises(ValueError):
            plm_ui.start(str(missing), str(db), setup=True)
        self.assertFalse(missing.exists())
        plm_ui.start(str(root), str(db))

    def test_preferences_context_and_reconnect(self):
        menu, actions = W.QMenu(), {}
        plm_ui.context(menu, actions)
        self.assertIn("Check In", [a.text() for a in actions])
        key, _ = self.released()
        plm_ui.stop()
        library = plm_ui.start(str(self.vault), str(self.db)).library
        self.assertEqual(library.binding(self.path)["revision"], key)
        with self.assertRaises(ValueError):
            plm_ui.start(str(self.vault), str(self.root / "missing.sqlite"))
        self.assertFalse((self.root / "missing.sqlite").exists())
        self.assertIs(plm_ui._controller.library, library)
        self.disable()
        actions.clear()
        plm_ui.context(menu, actions)
        self.assertFalse(actions)

    def test_check_in_selection_and_notes(self):
        wing, pin, unused = self.fixture.assembly()
        form = forms.CheckIn(self.ctrl, self.lib.plan(wing.Document.FileName))
        rows = forms.checked(form.table)
        self.assertEqual(len(rows), 2)
        i = rows[pin.PlusPartId]
        form.table.item(i, 0).setCheckState(C.Qt.Unchecked)
        form.submit.click()
        self.assertIn("Include", form.error.text())
        self.assertFalse(self.c.components())
        form.table.item(i, 0).setCheckState(C.Qt.Checked)
        form.table.cellWidget(i, 4).setText("Pin length")
        form.change.setText("Fit")
        form.reason.setText("Clearance")
        form.show()
        QtTest.QTest.mouseClick(form.submit, C.Qt.LeftButton)
        result, warning = form.result_data
        row = self.c.revision(result[pin.PlusPartId])
        self.assertEqual(row["note"], "Pin length")
        self.assertEqual(row["change_note"], "Fit\nClearance")
        self.assertEqual(self.c.projects(), {})
        self.assertFalse(warning)
        self.assertEqual(forms.Changes(self.ctrl).parts.rowCount(), 2)

    def test_browser_revision_filters_and_release_guard(self):
        parent, child = self.assembly()
        form = forms.Release(self.ctrl, self.c.components(), parent)
        i = forms.checked(form.table)[child]
        form.table.item(i, 0).setCheckState(C.Qt.Unchecked)
        self.assertFalse(form.submit.isEnabled())
        form.table.item(i, 0).setCheckState(C.Qt.Checked)
        form.limited.setChecked(True)
        form.end.setDate(form.start.date())
        form.submit.click()
        self.assertIn("end date", form.error.text())
        form.limited.setChecked(False)
        form.submit.click()
        released, _ = form.result_data
        b = self.ctrl.show(released[parent])
        self.assertEqual(b.focus_id, released[parent])
        self.assertEqual(b.bom.item(0, 0).text(), "2")
        b.show_revision(released[child])
        self.assertEqual(forms.selected(b.history), released[child])
        self.assertEqual(b.parents.rowCount(), 1)
        b.history.selectRow(1)
        self.assertEqual(b.focus_id, child)
        b.search.setText("Wing")
        self.assertEqual(b.parts.rowCount(), 1)
        b.search.clear()
        b.select_scope("project:Wing")
        self.assertEqual(b.parts.rowCount(), 2)
        b.select_scope("obsolete")
        self.assertIsNone(b.focus_id)
        self.assertTrue(forms.Compare(self.ctrl, self.c.revision(released[parent])).table.rowCount())

    def test_working_bytes_and_stale_selection(self):
        self.assembly()
        plan = self.lib.plan(self.pin.Document.FileName)
        with document.transaction(self.pin.Document, "Longer"):
            self.pin.Document.Stock.Length = 23
        with self.assertRaisesRegex(ValueError, "Save"):
            self.lib.plan(self.pin.Document.FileName)
        document.save_document(self.pin.Document)
        with self.assertRaisesRegex(ValueError, "changed"):
            self.lib.check_in(plan, {self.cid: ""}, "Wing", "")
        self.assertEqual(len(self.c.history(self.cid)), 1)

    def test_scoped_checkout_and_package(self):
        parent, child = self.released()
        self.fixture.close()
        shape = plm_work.inspect_shape(self.lib, parent)
        self.assertAlmostEqual(shape.Volume, 2400)
        self.assertFalse(App.listDocuments())
        doc = self.ctrl.working_copy(parent, self.cid)
        self.assertEqual(editing.context_path(doc)[0].PlusPartId, self.cid)
        plan = self.lib.plan(doc.FileName)
        self.assertTrue(all(self.lib.selected(snap) for snap in plan.values()))
        drafts, _ = self.lib.check_in(plan, {k: "" for k in plan}, "Wing", "Trial")
        self.assertEqual(self.c.bom(drafts[self.pid]), {drafts[self.cid]: 2})
        self.assertEqual(self.c.bom(parent), {child: 2})
        self.lib.package(parent, self.root / "Export")
        self.assertEqual(len(list((self.root / "Export").rglob("*.cadprt"))), 2)

    def test_repeated_native_bom_keeps_placed_reference_saveable(self):
        import FreeCADGui as Gui
        import AssemblyGui  # register the native task resources
        import CommandCreateBom as bom
        from croft_plm import digest
        from freecad_plus import derived_geometry, panel

        _, key = self.assembly()
        self.fixture.close()
        doc = self.lib.new_part("Board")
        path = Path(doc.FileName)
        owner = doc.File.Definitions[0]
        editing.edit((doc.File.Group[0],))
        source = self.lib.placement_source(key, owner)
        local = Path(source.Document.FileName)
        self.assertFalse(self.lib.binding(local)["edit"])
        link = hierarchy.add_child(owner, source)
        placed = App.Placement(App.Vector(2, 3, 4), App.Rotation(App.Vector(1, 0, 0), 90))
        editor = Gui.TaskPlacement()
        editor.setPlacementAndBindObject(link, "LinkPlacement")
        editor.open()
        link.LinkPlacement = placed
        editor.clicked(W.QDialogButtonBox.Apply.value)
        pending = App.getActiveTransaction()
        self.assertTrue(pending)
        command = bom.CommandCreateBom()
        self.assertFalse(command.IsActive())
        command.Activated()
        self.assertEqual(App.getActiveTransaction(), pending)
        editor.accept()
        QtTest.QTest.qWait(60)

        before = [(o.Name, o.ID) for o in doc.Objects], doc.UndoCount
        self.assertTrue(command.IsActive())
        command.Activated()
        task = command.panel
        try:
            self.assertTrue(Gui.Control.activeDialog())
            self.assertFalse(Gui.isCommandActive("Assembly_CreateBom"))
            command.Activated()
            self.assertIs(command.panel, task)
            self.assertFalse(task.accept())  # No component owner for a native sheet
            self.assertTrue(Gui.Control.activeDialog())
            document.validate(doc)

            def verify_export(sheet):
                self.assertTrue(sheet.Document.Temporary)
                self.assertEqual(App.ActiveDocument, doc)
                document.validate(doc)
                sheet.recompute()
                self.assertEqual(sheet.getContents("B2").lstrip("'"), doc.File.Label)
                self.assertEqual(Path(sheet.getContents("D2").lstrip("'")), path)

            opened = set(App.listDocuments())
            with patch.object(task, "exportSheet", side_effect=verify_export) as export:
                task.export()
                export.assert_called_once()
            self.assertEqual(set(App.listDocuments()), opened)
            self.assertEqual(App.ActiveDocument, doc)
        finally:
            task.reject()
        dock = panel.show_panel()
        dock.refresh()
        self.assertFalse(dock._recovery)
        self.assertFalse(Gui.Control.activeDialog())
        self.assertIsNone(App.getActiveTransaction())
        self.assertFalse(doc.HasPendingTransaction)
        self.assertEqual(([(o.Name, o.ID) for o in doc.Objects], doc.UndoCount), before)
        self.assertEqual(link.LinkPlacement, placed)
        self.assertTrue(Gui.getDocument(doc.Name).Modified)
        clone, = derived_geometry.save(doc, [(link, "Stock.")])
        self.assertAlmostEqual(clone.Shape.Volume, 1200)
        document.save_document(doc)
        result, _ = self.lib.check_in(self.lib.plan(path), {owner.PlusPartId: ""}, "Board", "Place pin")
        self.assertEqual(self.c.bom(result[owner.PlusPartId]), {key: 1})
        self.assertEqual(digest(local), self.c.revision(key)["sha256"])
        self.assertFalse(self.c.checkouts())
        name = link.Name
        self.fixture.close()
        reopened = document.open_document(path)
        document.validate(reopened)
        self.assertEqual(reopened.getObject(name).LinkPlacement, placed)
        self.assertAlmostEqual(reopened.Clone.Shape.Volume, 1200)

    def test_add_preview_source_without_edit_checkout(self):
        from PySide6.QtGui import QAccessible
        from croft_plm import digest
        from freecad_plus import component_add, derived_geometry, display, instance_task
        _, key = self.assembly()
        self.fixture.close()
        self.ctrl.inspect(key)
        QtTest.QTest.qWait(80)
        self.assertFalse(App.listDocuments())
        self.assertEqual(self.ctrl.loaded_previews(), {key: 0})
        window, = self.ctrl.previews
        self.addCleanup(window.close)
        doc = self.lib.new_part('Keypad')
        path = Path(doc.FileName)
        owner = doc.File.Definitions[0]
        editing.edit((doc.File.Group[0],))
        picker = component_add.Picker(self.ctrl.window)
        self.addCleanup(picker.deleteLater)
        group, = [picker.choices.topLevelItem(i) for i in range(picker.choices.topLevelItemCount())
                  if picker.choices.topLevelItem(i).childCount()]
        self.assertEqual(group.child(0).text(0), 'Pin')
        self.assertEqual(len(App.listDocuments()), 1)
        group.child(0).setCheckState(0, C.Qt.Checked)
        picker.accept()
        self.assertEqual(picker.result(), W.QDialog.Accepted, picker.status.text())
        source, = picker.selected_definitions
        local = Path(source.Document.FileName)
        self.assertTrue(local.is_relative_to(self.lib.working))
        self.assertFalse(self.c.checkouts())
        self.assertFalse(self.lib.binding(local)['edit'])
        self.assertEqual(self.lib.binding(local)['revision'], key)
        task = instance_task.open_task(picker.selected_definitions, opened=picker.opened)
        try:
            ui = task.shared_panel
            QtTest.QTest.qWait(150)
            offsets = (-3.81, -13.5, 1.6)
            for field, value in zip(task.form.positions['quantity'], offsets):
                edit = ui.editors[field].formula
                edit.setFocus()
                QAccessible.queryAccessibleInterface(edit).setText(QAccessible.Text.Value, f'{value} mm')
                QtTest.QTest.qWait(145)
            QtTest.QTest.keyClick(edit, C.Qt.Key_Tab)
            QtTest.QTest.qWait(250)
            self.assertNotIn(W.QApplication.focusWidget(), task.form.units.values())
            done = ui.completion.done
            self.assertTrue(done.isEnabled())
            point = done.mapToGlobal(done.rect().center())
            QtTest.QTest.mousePress(done, C.Qt.LeftButton)
            QtTest.QTest.qWait(120)
            # Release at the original screen point even if the task reflowed.
            QtTest.QTest.mouseRelease(done, C.Qt.LeftButton, C.Qt.NoModifier, done.mapFromGlobal(point))
            QtTest.QTest.qWait(150)
            self.assertTrue(task.closed)
            link, = task.created
            self.assertEqual([item for item in owner.Group if item.TypeId == 'App::Link'], [link])
            for actual, expected in zip(link.Placement.Base, offsets):
                self.assertAlmostEqual(actual, expected)
        finally:
            if not task.closed:
                task.finish()
        clone, = derived_geometry.save(doc, [(link, 'Stock.')])
        display.set_state(owner, link, part_type='Excluded')
        document.save_document(doc)
        self.assertAlmostEqual(clone.Shape.Volume, 1200)
        self.assertEqual(digest(local), self.c.revision(key)['sha256'])
        plan = self.lib.plan(path)
        self.assertFalse(self.lib.selected(plan[self.cid]))
        with self.assertRaisesRegex(ValueError, 'reference copy'):
            self.lib.check_in(plan, {self.cid: ''}, 'Keys', 'Unexpected source edit')
        result, _ = self.lib.check_in(self.lib.plan(path), {owner.PlusPartId: ''}, 'Keys', 'Reuse pin')
        self.assertEqual(self.c.bom(result[owner.PlusPartId]), {key: 1})
        self.assertFalse(self.c.checkouts())
        self.assertEqual(self.c.head(self.cid)['id'], key)
        self.fixture.close()
        reopened = document.open_document(path)
        self.assertEqual(len(App.listDocuments()), 1)
        self.assertAlmostEqual(reopened.Clone.Shape.Volume, 1200)

    def test_preview_cancel_and_stale_selection_keep_owner_clean(self):
        from freecad_plus import component_add, instance_task
        parent, _ = self.released()
        self.fixture.close()
        self.ctrl.inspect(parent)
        window, = self.ctrl.previews
        doc = self.lib.new_part('Fixture')
        editing.edit((doc.File.Group[0],))
        count = doc.UndoCount

        def select():
            picker = component_add.Picker(self.ctrl.window)
            self.addCleanup(picker.deleteLater)
            group, = [picker.choices.topLevelItem(i) for i in range(picker.choices.topLevelItemCount())
                      if picker.choices.topLevelItem(i).childCount()]
            self.assertEqual(group.child(0).text(1), '2')
            group.child(0).setCheckState(0, C.Qt.Checked)
            return picker

        picker = select()
        picker.accept()
        self.assertEqual(picker.result(), W.QDialog.Accepted, picker.status.text())
        task = instance_task.open_task(picker.selected_definitions, opened=picker.opened)
        task.reject()
        self.assertEqual(list(App.listDocuments()), [doc.Name])
        self.assertEqual(doc.UndoCount, count)
        # A retry resolves the same validated files without another export.
        files = set(self.lib.files)
        retry = select()
        retry.accept()
        self.assertEqual(retry.result(), W.QDialog.Accepted, retry.status.text())
        self.assertEqual(set(self.lib.files), files)
        retry.reject()
        stale = select()
        window.close()
        QtTest.QTest.qWait(80)
        stale.accept()
        self.assertIn('preview changed', stale.status.text())
        self.assertFalse(self.c.checkouts())
        self.assertEqual(list(App.listDocuments()), [doc.Name])
        self.assertEqual(doc.UndoCount, count)

    def test_open_working_file_and_revision_replacement(self):
        parent, child = self.released()
        with patch.object(W.QMessageBox, "question", return_value=W.QMessageBox.Yes):
            doc = self.ctrl.working_copy(parent, self.cid)
        self.assertEqual(Path(doc.FileName), self.path)
        with document.transaction(self.pin.Document, "Edit pin"):
            self.pin.Document.Stock.Length = 20
        document.save_document(self.pin.Document)
        plan = self.lib.plan(self.pin.Document.FileName)
        drafts, _ = self.lib.check_in(plan, {self.cid: ""}, "Wing", "Longer")
        promoted, _ = self.lib.release(drafts.values())
        new = promoted[drafts[self.cid]]
        self.assertEqual(self.lib.updates(parent), {child: new})
        self.fixture.close()
        # The separate pin replacement must not supersede a checked-out parent.
        with self.assertRaisesRegex(ValueError, "working copy"):
            self.lib.replace_child(parent, child, new, "Update both pins")
        self.lib.end_work(self.path)
        revision, _ = self.lib.replace_child(parent, child, new, "Update both pins")
        self.assertEqual(self.c.bom(revision), {new: 2})
        self.assertEqual(self.c.bom(parent), {child: 2})
        self.assertAlmostEqual(plm_work.inspect_shape(self.lib, revision).Volume, 4000)
        self.assertFalse(App.listDocuments())
        self.lib.abandon(revision, "Trial ended")
        self.assertEqual(self.c.status(revision), "abandoned")
        self.assertAlmostEqual(plm_work.inspect_shape(self.lib, parent).Volume, 2400)

    def create_in_dialog(self, action):
        errors = []
        original = forms.NewPart.exec

        def run(form):
            def interact():
                try:
                    action(form)
                    self.assertFalse(form.isVisible(), form.conflict.text() or form.error.text())
                except BaseException as error:
                    errors.append(error)
                    form.reject()

            C.QTimer.singleShot(60, interact)
            return original(form)

        with patch.object(forms.NewPart, "exec", run):
            result = self.ctrl.new_part()
        if errors:
            raise errors[0]
        return result

    def test_search_source_by_multiple_terms(self):
        from freecad_plus import procurement_ui, procurement as p
        src=self.lib.new_part('Aluminum extrusion','EXT-SEARCH-036',
                              procurement=p.Record(kind='Purchased',manufacturer='Mill',dimensions='36 inches'))
        pid=src.File.Definitions[0].PlusPartId
        checked,_=self.lib.check_in(self.lib.plan(Path(src.FileName)),{pid:''},'Test','Source')
        App.closeDocument(src.Name)
        row=self.c.revision(checked[pid])
        rows=[row]+[dict(row,id=str(i),part_id=str(i),part_number=f'BAR-{i}',part_name='Blank')
                    for i in range(1023)]
        errors=[]
        def interact():
            dialog=W.QApplication.activeModalWidget()
            try:
                search=dialog.findChild(W.QLineEdit)
                grid=dialog.findChild(W.QTableWidget)
                self.assertEqual(grid.rowCount(),1024)
                search.setText('unknown item')
                self.assertIsNone(forms.selected(grid))
                search.setText('36  ext  Mill')
                dialog.findChild(W.QComboBox).setCurrentText('Mill')
                self.assertEqual(forms.selected(grid),checked[pid])
                dialog.findChild(W.QDialogButtonBox).button(W.QDialogButtonBox.Ok).click()
            except Exception as e:
                errors.append(e)
                if dialog:dialog.reject()
        C.QTimer.singleShot(100,interact)
        with patch.object(self.c,'components',return_value=rows):
            picked=procurement_ui.select_source(None,self.c)
        if errors:raise errors[0]
        self.assertEqual(picked,checked[pid])

    def test_modified_source_is_a_single_pinned_reference(self):
        from freecad_plus import procurement as p, display, part_identity
        for value in ('A B','A.B','A/B','A*B','A(B)','A,B'):
            with self.assertRaises(ValueError):
                self.lib.new_part('Bad',value)
        src=self.lib.new_part('Aluminum extrusion','EXT-002',procurement=p.Record(kind='Purchased'))
        pid=src.File.Definitions[0].PlusPartId
        plan=self.lib.plan(Path(src.FileName))
        revisions,warning=self.lib.check_in(plan,{pid:''},'Test','Stock')
        self.assertFalse(warning)
        App.closeDocument(src.Name)
        rid=revisions[pid]
        rec=p.Record(kind=p.MODIFIED,source=rid,material=1200,labor=325)
        doc=self.lib.new_part('Rail','CNC-001',procurement=rec)
        owner=doc.File.Definitions[0]
        self.assertEqual(part_identity.number(owner),'CNC-001(EXT-002)')
        link,=[o for o in owner.Group if o.TypeId=='App::Link']
        self.assertEqual(display.state(link)[0],'Reference')
        self.assertFalse(any(hasattr(o,'DerivedOperation') for o in owner.Group))
        self.assertEqual(link.LinkedObject.PlusPartId,pid)
        from freecad_plus import physical_material as pm
        pm.override(owner,42.,[1.,2.,3.])
        document.save_document(doc)
        uid=owner.PlusPartId
        path=Path(doc.FileName)
        pending,=self.lib.pending
        App.closeDocument(doc.Name)
        doc=self.lib.resume_new(pending)
        self.assertEqual(len([o for o in doc.File.Definitions[0].Group if o.TypeId=='App::Link']),1)
        plan=self.lib.plan(path)
        parent,warning=self.lib.check_in(plan,{uid:''},'Test','Modified')
        self.assertFalse(warning)
        info=p.read(self.c)
        self.assertEqual(self.c.bom(parent[uid]),{rid:1})
        from PySide6 import QtWidgets,QtCore
        from freecad_plus import plm_purchasing as data,plm_purchase_columns as ui
        import shiboken6
        purchase=data.Purchase('https://example.com/rail',2500,3)
        data.save(self.c,(pid,None),data.Purchase(),purchase)
        view=QtWidgets.QTreeWidget()
        view.setColumnCount(5)
        cols=ui.Columns(view,self.c)
        cols.load(1)
        self.assertEqual(cols.displayed((uid,None)).url,purchase.url)
        self.assertIsNone(cols.displayed((uid,None)).cost)
        custom=data.Purchase('https://example.com/override')
        for before,after,expected in [(data.Purchase(),custom,custom),(custom,data.Purchase(),purchase)]:
            data.save(self.c,(uid,None),before,after)
            cols.load(1)
            self.assertEqual(cols.displayed((uid,None)).url,expected.url)
        shiboken6.delete(view)
        self.assertIsNone(cols.view)
        self.assertFalse(cols.eventFilter(None,QtCore.QEvent(QtCore.QEvent.Hide)))
        self.assertIn('42.000 g measured',p.physical_description(self.c,self.c.revision(parent[uid])))
        self.assertEqual(p.component_type(self.c,parent[uid],info),'Part')
        self.assertEqual(p.physical(self.c,parent[uid],info),{})
        lists=p.work_lists(self.c,parent[uid],info)
        self.assertEqual(lists['Shopping'],{rid:1})
        self.assertEqual(lists['Modification'],{parent[uid]:1})
        self.assertEqual(str(info[uid].costs(self.c,{},uid)[-1]),'15.25')
        released,_=self.lib.release([rid,parent[uid]],note='Released pair')
        self.assertTrue(p.source_pin(self.c,info[uid],released[rid]))
        self.assertEqual(p.work_lists(self.c,released[parent[uid]],info)['Shopping'],{released[rid]:1})

    def test_new_part_defaults_and_number_only(self):
        shown = []

        def automatic(form):
            self.assertFalse(form.number.text() or form.name.text())
            shown.append(form.number.placeholderText())
            self.assertRegex(shown[0], r"^P-[A-Z2-7]{8}$")
            self.assertEqual(form.name.placeholderText(), shown[0])
            form.grab().save(str(Path(os.environ["PLUS_TEST_DIR"]) / "new-part-auto.png"))
            QtTest.QTest.keyClick(form.number, C.Qt.Key_Return)

        doc = self.create_in_dialog(automatic)
        part = doc.File.Definitions[0]
        self.assertEqual((part.Id, part.Label), (shown[0], shown[0]))
        self.assertEqual(part.Id, plm_work.part_identity._default(part.PlusAutoNumber))
        self.assertEqual(doc.Label, shown[0])
        App.closeDocument(doc.Name)
        key, = self.lib.pending
        reopened = self.lib.resume_new(key)
        self.assertEqual(reopened.File.Definitions[0].Id, shown[0])

        def number_only(form):
            form.number.setText("  123-456  ")
            self.assertEqual(form.name.placeholderText(), "123-456")
            form.number.clear()
            self.assertEqual(form.name.placeholderText(), form.number.placeholderText())
            form.number.setText("123-456")
            form.submit.click()

        doc = self.create_in_dialog(number_only)
        owner = doc.File.Definitions[0]
        self.assertEqual((owner.Id, owner.Label), ("123-456", "123-456"))
        self.lib.check_in(self.lib.plan(doc.FileName), {owner.PlusPartId: ""}, "Parts", "")
        self.assertEqual(self.c.by_number("123-456")["part_name"], "123-456")

    def test_new_part_conflict_recovery(self):
        old = self.lib.new_part("Mounting plate", "BR-100")
        pid = old.File.Definitions[0].PlusPartId
        self.lib.check_in(self.lib.plan(old.FileName), {pid: ""}, "Parts", "")
        App.closeDocument(old.Name)
        pending = self.lib.new_part("Spacer", "BR-102")
        App.closeDocument(pending.Name)

        def edit(form):
            form.name.setText("Motor bracket")
            form.number.setText(" br-100 ")
            self.assertFalse(form.submit.isEnabled())
            self.assertIn("Mounting plate", form.conflict.text())
            form.number.setText("BR-100")
            QtTest.QTest.qWait(100)
            form.grab().save(str(Path(os.environ["PLUS_TEST_DIR"]) / "new-part-conflict.png"))
            form.number.setText("br-102")
            self.assertIn("Spacer", form.conflict.text())
            self.assertFalse(form.submit.isEnabled())
            form.number.setText("BR-104")
            self.assertEqual(form.name.text(), "Motor bracket")
            self.assertTrue(form.submit.isEnabled())
            self.assertFalse(form.conflict.text())
            form.grab().save(str(Path(os.environ["PLUS_TEST_DIR"]) / "new-part-custom.png"))
            form.submit.click()

        doc = self.create_in_dialog(edit)
        part = doc.File.Definitions[0]
        self.assertEqual((part.Id, part.Label), ("BR-104", "Motor bracket"))
        self.assertEqual(len(self.lib.pending), 2)
        with patch.object(document, "new_document") as create:
            for number in ("br-100", "br-102", " BR-104 "):
                with self.assertRaises(plm_work.PartNumberConflict):
                    self.lib.new_part("Also valid", number)
            create.assert_not_called()

    def test_new_part_rechecks_on_ok_and_cancel_does_not_reserve(self):
        proposed = []

        def edit(form):
            proposed.append(form.number.placeholderText())
            form.name.setText("Motor bracket")
            form.number.setText("TRY-001")
            self.assertTrue(form.submit.isEnabled())
            with patch.object(self.c, "by_number", return_value={"part_name": "Another part"}), \
                    patch.object(document, "new_document") as create:
                form.submit.click()
                create.assert_not_called()
            self.assertTrue(form.isVisible())
            self.assertIn("Another part", form.conflict.text())
            self.assertEqual((form.number.text(), form.name.text()), ("TRY-001", "Motor bracket"))
            self.assertFalse(form.submit.isEnabled())
            form.number.clear()
            self.assertTrue(form.submit.isEnabled())
            QtTest.QTest.keyClick(form, C.Qt.Key_Escape)

        self.assertIsNone(self.create_in_dialog(edit))
        self.assertFalse(App.listDocuments() or self.lib.pending or self.c.components())
        self.assertFalse(list(self.lib.working.rglob("*.cadprt")))
        for number in ("TRY-001", proposed[0]):
            self.assertFalse(plm_work.part_identity.reserved_locally(number))

    def test_new_part_retries_auto_and_blocks_closed_number(self):
        from freecad_plus import part_identity
        doc = self.lib.new_part("Panel", "UNUSED-401")
        part = doc.File.Definitions[0]
        part_identity.renumber(part, "NEXT-401")
        document.save_document(doc)
        App.closeDocument(doc.Name)
        with self.assertRaises(plm_work.PartNumberConflict):
            self.lib.new_part("Duplicate", "unused-401")
        choices = [part_identity.InitialNumber("NEXT-401"), part_identity.InitialNumber()]
        with patch.object(part_identity, "InitialNumber", side_effect=choices):
            suggestion = self.lib.suggest_number(self.lib.pending_numbers())
        self.assertIs(suggestion, choices[1])
        other = self.lib.new_part("Panel", suggestion=suggestion)
        self.assertEqual(other.File.Definitions[0].Id, suggestion.value)
        self.assertEqual(other.File.Definitions[0].Label, "Panel")

    def test_managed_new_duplicate_and_unmanaged_save(self):
        from croft_plm import digest
        from freecad_plus import part_identity
        def named(form):
            form.name.setText("Bracket")
            form.submit.click()

        original = self.create_in_dialog(named)
        first = original.File.Definitions[0]
        path = Path(original.FileName)
        self.assertTrue(path.is_relative_to(self.lib.working))
        self.assertTrue(path.is_file())
        self.assertFalse(self.c.components())
        plan = self.lib.plan(path)
        saved, _ = self.lib.check_in(plan, {first.PlusPartId: ""}, "Aircraft", "")
        key = saved[first.PlusPartId]
        before = digest(path)
        with patch.object(W.QInputDialog, "getText", return_value=("Bracket", True)):
            doc = self.ctrl.working_copy(key, duplicate=True)
        second = doc.File.Definitions[0]
        self.assertEqual(part_identity.name(first), part_identity.name(second))
        self.assertNotEqual(part_identity.number(first), part_identity.number(second))
        self.assertNotEqual(part_identity.auto_number(first), part_identity.auto_number(second))
        self.assertNotEqual(first.PlusPartId, second.PlusPartId)
        self.assertEqual(digest(path), before)
        self.assertEqual(len(self.c.components()), 1)
        self.assertIn(original.Name, App.listDocuments())
        with document.transaction(original, "Unpublished edit"):
            first.newObject("Part::Box", "Stock")
        with self.assertRaisesRegex(ValueError, "Save"):
            self.lib.duplicate(key, "Refuse unsaved changes")
        self.assertEqual(digest(path), before)

    def test_browser_collection_pins_filtered_revisions(self):
        from croft_plm import digest
        from freecad_plus import collection_store
        parent, child = self.assembly()
        self.fixture.close()
        browser = self.ctrl.show()
        browser.search.setText("Pin")
        self.assertEqual(browser.listed_revisions(), (child,))
        with patch.object(W.QInputDialog, "getText", return_value=("Fasteners", True)):
            browser.save_list.click()
        self.assertEqual(browser.scope(), "snapshot:Fasteners")
        path = self.vault / "collections" / "Fasteners" / "Fasteners.cadcol"
        member, = collection_store.resolve(collection_store.read(path))
        self.assertFalse(member.error)
        self.assertEqual(digest(member.path), self.c.revision(child)["sha256"])
        self.assertFalse(self.c.checkouts())
        with self.assertRaises(FileExistsError):
            self.lib.save_collection("Fasteners", [parent])
        with self.assertRaises(ValueError):
            self.lib.save_collection("../Other", [child])
        with self.assertRaises(ValueError):
            self.lib.save_collection("Repeated", [child, child])
        self.lib.release([parent, child])
        browser.refresh()
        self.assertEqual(browser.listed_revisions(), (child,))
        self.assertEqual(self.lib.saved_collections(), {"Fasteners": (child,)})

    @unittest.skipUnless(os.name == "nt", "Windows directory rename sharing rules")
    def test_collection_recovers_from_open_member_without_rebuilding(self):
        from croft_plm import digest
        from freecad_plus import collection_store, diagnostics
        parent, child = self.assembly()
        self.fixture.close()
        rename = Path.rename
        attempts = []
        reader = None

        def publish(source, target):
            nonlocal reader
            if source.name == "snapshot":
                attempts.append(source)
                if reader is None:
                    reader = next(source.rglob("*.cadprt")).open("rb")
                    self.addCleanup(reader.close)
                self.assertFalse(target.exists())
            return rename(source, target)

        def wait(delay):
            if len(attempts) == 2:
                reader.close()

        with patch.object(Path, "rename", publish), patch.object(plm_work, "sleep", wait), \
                patch.object(self.lib, "package", wraps=self.lib.package) as build, \
                patch.object(diagnostics, "report") as report:
            path = self.lib.save_collection("Wing set", [parent, child])
        self.assertEqual(attempts, [attempts[0]] * 3)
        self.assertEqual(build.call_count, 2)
        self.assertEqual(report.call_args.kwargs["event"], "collection_publish_recovered")
        self.assertEqual(report.call_args.kwargs["context"]["attempts"], 3)
        self.assertEqual(self.lib.saved_collections(), {"Wing set": (parent, child)})
        members = collection_store.resolve(collection_store.read(path))
        self.assertEqual([digest(m.path) for m in members],
                         [self.c.revision(k)["sha256"] for k in (parent, child)])
        self.assertEqual(list(self.lib.collection_directory.iterdir()), [path.parent])

    def test_collection_publish_bounds_retries_and_reports_failure(self):
        from freecad_plus import diagnostics
        package, target = self.root / "snapshot", self.root / "Intended"
        package.mkdir()
        for code in (5, 32, 33, 112):
            error = OSError("test publication failure")
            error.winerror = code
            with self.subTest(code=code), patch.object(Path, "rename", side_effect=error) as move, \
                    patch.object(plm_work, "sleep") as wait, patch.object(diagnostics, "report") as report:
                with self.assertRaises(OSError) as raised:
                    plm_work._publish_collection(package, target, 31)
                self.assertIs(raised.exception, error)
                self.assertEqual(move.call_count, 1 if code == 112 else 7)
                self.assertEqual(wait.call_count, move.call_count - 1)
                self.assertEqual(report.call_args.kwargs["event"], "collection_publish_failed")
                self.assertEqual(report.call_args.kwargs["context"]["winerror"], code)
                self.assertFalse(target.exists())
                self.assertTrue(package.is_dir())

    def test_collection_publish_preserves_new_destination_during_wait(self):
        package, target = self.root / "snapshot", self.root / "Intended"
        package.mkdir()
        error = PermissionError("temporary lock")
        error.winerror = 5

        def competing_save(delay):
            target.mkdir()
            (target / "revisions.json").write_bytes(b"other snapshot")

        with patch.object(Path, "rename", side_effect=error) as move, \
                patch.object(plm_work, "sleep", competing_save), self.assertRaises(FileExistsError):
            plm_work._publish_collection(package, target, 46)
        self.assertEqual(move.call_count, 1)
        self.assertEqual((target / "revisions.json").read_bytes(), b"other snapshot")

    def test_renamed_pending_owner_keeps_title_and_identity_on_check_in(self):
        title = 'Barometer BMP180, HW-415, 5 pin'
        doc = self.lib.new_part('Barometer BMP180, I2C, 4 pin')
        path = Path(doc.FileName)
        part = doc.File.Definitions[0]
        pid = part.PlusPartId
        part_identity.renumber(part, 'BAR-BMP180')
        hierarchy.rename_definition(part, title)
        document.save_document(doc)
        App.closeDocument(doc.Name)
        self.lib = self.ctrl.library = plm_work.Library(self.c, self.ctrl.prefs)
        label = 'BAR-BMP180    /    ' + title
        with patch.object(W.QInputDialog, 'getItem', return_value=(label, True)) as picker:
            reopened = self.ctrl.resume_new()
        self.assertEqual(picker.call_args.args[3], [label])
        self.assertEqual(Path(reopened.FileName), path)
        self.assertEqual(reopened.Label, title)
        self.assertEqual(reopened.File.Definitions[0].PlusPartId, pid)
        self.lib.check_in(self.lib.plan(path), {pid: ''}, 'Sensors', 'Correct pin count')
        row, = self.c.components()
        self.assertEqual((row['part_id'], row['part_number'], row['part_name']), (pid, 'BAR-BMP180', title))

    def test_check_in_follows_active_tab_after_resume(self):
        self.ctrl.show_workspace(True)
        doc = self.lib.new_part("Terminal")
        pid = doc.File.Definitions[0].PlusPartId
        App.closeDocument(doc.Name)
        with patch.object(W.QInputDialog, 'getItem', side_effect=lambda *args: (args[3][0], True)):
            self.ctrl.resume_new()
        QtTest.QTest.qWait(150)
        self.assertTrue(self.ctrl.workspace.isVisible())
        self.assertNotEqual(self.ctrl.workspace.mdiArea().activeSubWindow(), self.ctrl.workspace)
        reviews = []

        def review(form):
            reviews.append(set(forms.checked(form.table)))
            return False

        check_in = plm_ui.tool("Check In", "ArrowUp")
        with patch.object(forms.CheckIn, "exec", review), patch.object(self.ctrl, "import_files") as files:
            check_in.click()
            self.assertEqual(reviews, [{pid}])
            files.assert_not_called()
            self.ctrl.show_workspace(True)
            check_in.click()
            files.assert_called_once_with()
        self.assertFalse(self.c.components())

    def test_isometric_shortcut_stays_unique_after_resuming_and_reusing_view(self):
        import FreeCADGui as Gui
        from PySide6 import QtGui as G
        self.ctrl.show_workspace(True)
        doc = self.lib.new_part("Pin")
        App.closeDocument(doc.Name)
        with patch.object(W.QInputDialog, 'getItem', side_effect=lambda *args: (args[3][0], True)):
            self.ctrl.resume_new()
        main = Gui.getMainWindow()
        view = Gui.activeDocument().activeView()
        viewport = view.graphicsView().viewport()
        group = main.findChild(G.QAction, 'Std_ViewGroup')
        iso = main.findChild(G.QAction, 'Std_ViewIsometric')
        original = group.shortcut()
        self.addCleanup(group.setShortcut, original)
        # Check the final native camera direction, never a frame mid-animation.
        def wait_for(rotation):
            for _ in range(80):
                QtTest.QTest.qWait(40)
                if view.getCameraOrientation().isSame(rotation, 1e-5):
                    return
            self.fail(f"Camera stayed at {view.getCameraOrientation()} instead of {rotation}")

        expected = App.Rotation(App.Vector(1, 1, 0), App.Vector(), App.Vector(1, -1, 1), 'ZXY')
        for shortcut in (original, G.QKeySequence('Ctrl+Alt+Shift+9')):
            group.setShortcut(shortcut)
            for _ in range(2):
                view.viewTop()
                wait_for(App.Rotation())
                viewport.setFocus()
                QtTest.QTest.keyClick(viewport, C.Qt.Key_0)
                wait_for(expected)
                self.assertEqual(group.shortcut(), shortcut)
                self.assertEqual([a for a in main.findChildren(G.QAction)
                                  if a.isEnabled() and G.QKeySequence('0') in a.shortcuts()], [iso])

    def test_sketcher_tool_preference_preserves_saved_views_and_real_edits(self):
        import FreeCADGui as Gui
        import Part
        import SketcherGui  # register native preference pages
        from freecad_plus import modeling
        prefs = App.ParamGet('User parameter:BaseApp/Preferences/Mod/Sketcher/Tools')
        key = 'OnViewParameterVisibility'
        self.addCleanup(prefs.SetInt, key, prefs.GetInt(key, 1))
        prefs.SetInt(key, 2)
        documents = []
        for index in range(3):
            doc = self.lib.new_part('Holder' + str(index))
            sketch = modeling.new_sketch(doc)
            sketch.addGeometry(Part.Circle(App.Vector(), App.Vector(0, 0, 1), 2), False)
            doc.recompute()
            pad = modeling.extrude_new_solid(doc, sketch, 6)
            pad.ViewObject.Deviation = 0.37
            sketch.ViewObject.HideDependent = False
            document.save_document(doc)
            if index < 2:
                pid = doc.File.Definitions[0].PlusPartId
                self.lib.check_in(self.lib.plan(doc.FileName), {pid: ''}, 'Holders', 'First draft')
            documents.append((doc, sketch, pad))
        QtTest.QTest.qWait(180)

        def state():
            return [(Gui.getDocument(d.Name).Modified, d.UndoCount, s.ViewObject.HideDependent,
                     p.ViewObject.Deviation, s.ViewObject.LineColor, s.ViewObject.Transparency)
                    for d, s, p in documents]

        def apply(index):
            errors = []
            completed = []

            def edit(retries=60):
                dialog = next((w for w in W.QApplication.topLevelWidgets()
                               if 'DlgPreferencesImp' in w.metaObject().className() and w.isVisible()), None)
                if dialog is None:
                    if retries:
                        C.QTimer.singleShot(50, lambda: edit(retries - 1))
                    return
                try:
                    box = dialog.findChild(W.QComboBox, 'ovpVisibility')
                    self.assertEqual(box.currentIndex(), prefs.GetInt(key))
                    box.setCurrentIndex(index)
                    dialog.findChild(W.QDialogButtonBox).button(W.QDialogButtonBox.Ok).click()
                    completed.append(True)
                except Exception as error:
                    errors.append(error)
                    dialog.reject()

            C.QTimer.singleShot(250, edit)
            Gui.showPreferences('Sketcher', 0)
            QtTest.QTest.qWait(550)
            if errors:
                raise errors[0]
            self.assertTrue(completed)
            self.assertEqual(prefs.GetInt(key), index)

        before = state()
        self.assertEqual([s[0] for s in before], [False] * 3)
        apply(1)
        self.assertEqual(state(), before)
        doc, sketch, pad = documents[0]
        with document.transaction(doc, 'Edit label'):
            pad.Label = 'Unsaved edit'
        edited = state()
        self.assertEqual([s[0] for s in edited], [True, False, False])
        apply(2)
        self.assertEqual(state(), edited)
        doc.undo()
        self.assertNotEqual(pad.Label, 'Unsaved edit')

    def test_resume_before_first_check_in(self):
        doc = self.lib.new_part("Panel")
        path = Path(doc.FileName)
        pid = doc.File.Definitions[0].PlusPartId
        App.closeDocument(doc.Name)
        lib = plm_work.Library(self.c, self.ctrl.prefs)
        key, = lib.pending
        reopened = lib.resume_new(key)
        self.assertEqual(reopened.File.Definitions[0].PlusPartId, pid)
        self.assertEqual(Path(reopened.FileName), path)
        self.assertFalse(self.c.components())
        lib.check_in(lib.plan(path), {pid: ""}, "Panels", "Initial")
        self.assertFalse(lib.pending)
        with self.assertRaises(ValueError):
            lib.resume_new(key)
        self.assertFalse(plm_work.Library(self.c, self.ctrl.prefs).pending)

    def test_manual_number_and_cancel(self):
        self.ctrl.prefs.SetBool("Auto", False)
        self.addCleanup(self.ctrl.prefs.SetBool, "Auto", True)
        def cancel(form):
            form.name.setText("Bracket")
            self.assertFalse(form.submit.isEnabled())
            form.reject()

        def enter(form):
            form.name.setText("Bracket")
            form.number.setText("BR-010")
            form.submit.click()

        self.assertIsNone(self.create_in_dialog(cancel))
        self.assertFalse(App.listDocuments())
        doc = self.create_in_dialog(enter)
        self.assertEqual(doc.File.Definitions[0].Id, "BR-010")
        plan = self.lib.plan(doc.FileName)
        self.lib.check_in(plan, {doc.File.Definitions[0].PlusPartId: ""}, "Aircraft", "")
        with self.assertRaises(ValueError):
            self.lib.new_part("Other", "br-010")
        self.assertEqual(len(App.listDocuments()), 1)

    def test_duplicate_closed_assembly_keeps_child_pins(self):
        parent, child = self.released()
        self.fixture.close()
        out = self.lib.duplicate(parent, "Second wing")
        self.assertFalse(App.listDocuments())
        self.assertEqual(len(list(self.lib.working.rglob("*.cadprt"))), 2)
        plan = self.lib.plan(out)
        self.assertEqual(len(plan), 2)
        new_id, = set(plan) - {self.cid}
        self.assertNotEqual(new_id, self.pid)
        self.assertEqual(plan[new_id].name, "Second wing")
        result, _ = self.lib.check_in(plan, {new_id: ""}, "Workshop", "Alternate assembly")
        self.assertEqual(self.c.bom(result[new_id]), {child: 2})
        self.assertEqual(self.c.bom(parent), {child: 2})
        self.assertAlmostEqual(plm_work.inspect_shape(self.lib, result[new_id]).Volume, 2400)

    def test_browser_recents_projects_and_collection(self):
        parent, child = self.released()
        b = self.ctrl.show(parent)
        self.assertIn("Wing", b.details.text())
        self.lib.remember(child)
        self.lib.remember(parent)
        self.lib.remember(child)
        b.refresh()
        b.select_scope("recent")
        self.assertEqual(b.parts.rowCount(), 2)
        self.assertEqual(b.parts.item(0, 0).data(C.Qt.UserRole), child)
        self.assertEqual(b.parts.item(1, 0).data(C.Qt.UserRole), parent)
        restored = plm_work.Library(self.c, self.ctrl.prefs)
        self.assertEqual(restored.recent, [child, parent])
        path = self.fixture.parts / "Library.cadcol"
        with patch.object(W.QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            self.ctrl.collections(b)
        b.refresh()
        self.assertEqual(b.scope(), "members")
        self.assertEqual(b.parts.rowCount(), 1)
        self.assertEqual(b.focus_id, child)
        b.search.setText("unmatched")
        self.assertIsNone(b.focus_id)
        self.ctrl.execute("Search", None, None, False)
        self.assertEqual(b.scope(), "all")
        self.assertEqual(b.parts.rowCount(), 2)
        b.search.setText(self.c.revision(child)["part_number"].lower())
        self.assertEqual(b.focus_id, child)

    def test_import_review_and_export_selected_revision(self):
        from croft_plm import digest
        wing, pin, washer = self.fixture.assembly()
        paths = [wing.Document.FileName, washer.Document.FileName]
        originals = {p: digest(p) for p in paths}
        with patch.object(W.QFileDialog, "getOpenFileNames", return_value=(paths, "")):
            with patch.object(forms.CheckIn, "exec", return_value=False):
                self.ctrl.import_files()
            self.assertFalse(self.c.components())

            def submit(form):
                form.submit.click()
                return form.result()
            with patch.object(forms.CheckIn, "exec", submit):
                self.ctrl.import_files()
        self.assertEqual(len(self.c.components()), 3)
        self.assertEqual({p: digest(p) for p in paths}, originals)
        key = self.c.head(wing.PlusPartId)["id"]
        folder = self.root / "Export"
        folder.mkdir()
        with patch.object(W.QFileDialog, "getExistingDirectory", return_value=str(folder)):
            self.ctrl.execute("Export Package", key, None, True)
            with self.assertRaises(FileExistsError):
                self.ctrl.execute("Export Package", key, None, True)
        exported = {f.name: digest(f) for f in folder.rglob("*.cadprt")}
        self.assertEqual(exported, {"Wing.cadprt": digest(wing.Document.FileName),
                                    "Pin.cadprt": digest(pin.Document.FileName)})

    def independent_checkouts(self):
        originals = [self.fixture.part(name) for name in ("Lug", "Spacer", "Shaft")]
        paths = [p.Document.FileName for p in originals]
        keys = [p.PlusPartId for p in originals]
        plan = self.lib.plan(paths)
        drafts, _ = self.lib.check_in(plan, {k: "" for k in keys}, "Aircraft", "Originals")
        self.fixture.close()
        working = [self.lib.checkout(drafts[k], self.root / ("Trial" + str(i))) for i, k in enumerate(keys)]
        return keys, drafts, working

    def test_three_checkouts_two_changes_one_excluded(self):
        keys, drafts, paths = self.independent_checkouts()
        a, b, other = keys
        form = forms.CheckIn(self.ctrl, self.lib.review([paths[0]]))
        self.assertEqual(form.table.rowCount(), 3)
        self.assertEqual(set(forms.checked(form.table)), {a})
        indexes = {form.table.item(i, 0).data(C.Qt.UserRole): i for i in range(3)}
        form.table.item(indexes[b], 0).setCheckState(C.Qt.Checked)
        form.table.cellWidget(indexes[b], 4).setText("Adjust fit")
        form.change.setText("Fit trial")
        form.reason.setText("Verify clearance")
        form.submit.click()
        self.assertFalse(form.error.text())
        result, _ = form.result_data
        self.assertEqual(set(result), {a, b})
        events = self.c.changes()
        self.assertEqual({e["number"] for e in events[-2:]}, {"CS-000002"})
        self.assertEqual(self.c.revision(result[b])["note"], "Adjust fit")
        self.assertEqual(events[-1]["reason"], "Verify clearance")
        self.assertEqual(set(self.c.checkouts()), {other})
        self.assertEqual(self.c.head(other)["id"], drafts[other])
        self.assertFalse(self.lib.binding(paths[0])["edit"])
        self.assertTrue(self.lib.binding(paths[2])["edit"])
        b = self.ctrl.show(result[a])
        self.assertIn("CS-000002", b.details.text())
        b.select_scope("work")
        self.assertEqual(b.focus_id, drafts[other])
        self.assertIn("Checked out", b.details.text())
        history = forms.Changes(self.ctrl)
        self.assertIn("CS-000002", history.groups.item(0, 1).text())
        self.assertEqual(history.parts.rowCount(), 2)

    def test_end_checkout_cancel_confirm_and_reconnect(self):
        from croft_plm import digest
        keys, drafts, paths = self.independent_checkouts()
        row = self.c.revision(drafts[keys[0]])
        doc = document.open_document(paths[0])
        with document.transaction(doc, "Trial"):
            doc.File.Definitions[0].newObject("Part::Box", "Box")
        document.save_document(doc)
        before = digest(paths[0])
        plan = self.lib.plan(paths[0])
        with patch.object(W.QMessageBox, "question", return_value=W.QMessageBox.No):
            self.ctrl.retire(row, "Abandon")
        self.assertEqual(len(self.c.checkouts()), 3)
        with patch.object(W.QMessageBox, "question", return_value=W.QMessageBox.Yes):
            self.ctrl.retire(row, "Abandon")
        self.assertEqual(set(self.c.checkouts()), set(keys[1:]))
        self.assertEqual(digest(paths[0]), before)
        self.assertEqual(self.c.status(row["id"]), "in_work")
        with self.assertRaisesRegex(ValueError, "Checkout changed"):
            self.lib.check_in(plan, {keys[0]: ""}, "Aircraft", "")
        self.fixture.close()
        plm_ui.stop()
        self.ctrl.prefs.SetString(self.lib.key, "{}")
        restored = plm_ui.start(str(self.vault), str(self.db)).library
        self.assertEqual(set(restored.catalog.checkouts()), set(keys[1:]))
        self.assertTrue(restored.binding(paths[1])["edit"])
        self.assertFalse(restored.binding(paths[0]))
        self.assertEqual(digest(paths[0]), before)

    def test_abandon_draft_preserves_history_and_bytes(self):
        from croft_plm import digest
        pin = self.fixture.part("Sample")
        path = pin.Document.FileName
        plan = self.lib.plan(path)
        pid = pin.PlusPartId
        drafts, _ = self.lib.check_in(plan, {pid: ""}, "Trial", "Review")
        rid = drafts[pid]
        before = digest(path)
        def confirm(dialog):
            dialog.setTextValue("Wrong part")
            return True
        with patch.object(W.QInputDialog, "exec", confirm):
            self.ctrl.retire(self.c.revision(rid), "Abandon")
        self.assertEqual(self.c.status(rid), "abandoned")
        self.assertEqual(self.c.changes()[-1]["note"], "Wrong part")
        self.assertEqual(digest(path), before)
        self.assertEqual(digest(self.lib.package(rid, self.root / "History")), before)
        self.assertFalse(self.c.components())
        with self.assertRaisesRegex(ValueError, "abandoned"):
            self.ctrl.working_copy(rid)

    def test_unrelated_missing_working_file_does_not_block_check_in(self):
        keys, drafts, paths = self.independent_checkouts()
        paths[1].rename(paths[1].with_suffix(".moved"))
        plan = self.lib.review([paths[0]])
        self.assertEqual(plan.unavailable, [paths[1].name])
        self.assertEqual(set(plan), {keys[0], keys[2]})
        self.lib.check_in(plan, {keys[0]: ""}, "Aircraft", "Only lug")
        self.assertIn(keys[1], self.c.checkouts())
        self.lib.end_work(paths[1])
        self.assertEqual(set(self.c.checkouts()), {keys[2]})

    def test_release_filter_and_review_checked_drafts(self):
        from croft_plm.workspace import Workspace

        parent, child = self.assembly()
        workspace = Workspace(self.c)
        workspace.pin("Wing", parent, workspace.projects()[0])
        rows = [self.c.revision(key) for key in (parent, child)]
        form = forms.Release(self.ctrl, rows)
        self.addCleanup(form.close)
        form.projectBox.setCurrentText("Wing")
        self.assertGreater(form.projectBox.currentIndex(), 0)
        form.typeBox.setCurrentText("Without subcomponents")
        form.findDraft.setText(self.c.change_number(rows[1]["change_id"]).lower())
        self.assertTrue(form.table.isRowHidden(0))
        self.assertFalse(form.table.isRowHidden(1))
        self.assertEqual(form.selectShown.text(), "Select All Shown")
        form.selectShown.click()
        self.assertEqual(set(forms.checked(form.table)), {child})
        form.typeBox.setCurrentText("With subcomponents")
        form.selectShown.click()
        self.assertIn("1 hidden", form.stats.text())
        self.assertFalse(form.submit.isEnabled())
        with self.assertRaises(ValueError):
            form.commit()
        form.review.click()
        self.assertTrue(form.submit.isEnabled())
        self.assertFalse(form.table.isRowHidden(1))
        form.clearSelection.click()
        self.assertFalse(forms.checked(form.table))
        form.findDraft.setText(rows[0]["part_number"])
        self.assertFalse(form.table.isRowHidden(0))
        form.resetFilters.click()
        self.assertEqual(form.selectShown.text(), "Select All")
        form.selectShown.click()
        self.assertEqual(set(forms.checked(form.table)), {parent, child})
        form.submit.click()
        self.assertEqual(set(form.result_data[0]), {parent, child})

    def test_unrelated_draft_and_active_checkout_are_not_released(self):
        parent, child = self.assembly()
        released, _ = self.lib.release([child])
        drafts = [self.c.revision(parent)]
        form = forms.Release(self.ctrl, drafts, released[child])
        self.assertFalse(forms.checked(form.table))
        self.assertFalse(form.submit.isEnabled())
        self.lib.checkout(parent, self.root / "Working copy")
        form = forms.Release(self.ctrl, drafts, parent)
        self.assertFalse(form.submit.isEnabled())
        self.assertIn("checkout", form.error.text())
        self.assertEqual(self.c.status(parent), "in_work")

    def test_scheduled_child_start_and_date_boundaries(self):
        parent, child = self.assembly()
        day = C.QDate.currentDate().addDays(7)
        released, _ = self.lib.release([child], on=day.toPython())
        form = forms.Release(self.ctrl, [self.c.revision(parent)], parent)
        self.assertFalse(form.submit.isEnabled())
        self.assertIn("pinned child", form.error.text())
        form.start.setDate(day)
        form.limited.setChecked(True)
        self.assertFalse(form.submit.isEnabled())
        form.end.setDate(day.addDays(1))
        self.assertTrue(form.submit.isEnabled())
        form.note.setText("One day trial")
        form.submit.click()
        key = form.result_data[0][parent]
        self.assertEqual(self.c.bom(key), {released[child]: 2})
        self.assertEqual(self.c.status(key), "scheduled")
        self.assertEqual(self.c.status(key, day.toPython()), "released")
        self.assertEqual(self.c.status(key, day.addDays(1).toPython()), "obsolete")
        self.assertEqual(self.c.revision(key)["change_note"], "One day trial")

    def test_schedule_assembly_and_keep_prior_pins(self):
        parent, child = self.released()
        self.fixture.close()
        path = self.lib.checkout(parent, self.root / "Trial", edit_part=self.cid)
        drafts, _ = self.lib.check_in(self.lib.plan(path), {self.pid: "", self.cid: ""}, "Wing", "Revise")
        day = C.QDate.currentDate().addDays(7)

        def schedule(form):
            self.assertEqual(set(forms.checked(form.table)), set(drafts.values()))
            form.start.setDate(day)
            self.assertIn("replaces", form.summary.text())
            form.submit.click()
            return form.result()

        b = self.ctrl.show(drafts[self.pid])
        with patch.object(forms.Release, "exec", schedule):
            self.ctrl.execute("Release", drafts[self.pid], None, True)
        key = b.focus_id
        self.assertIn("Scheduled 2", b.footer.text())
        self.assertEqual(self.c.status(key), "scheduled")
        self.assertEqual(self.c.effective(self.pid)["id"], parent)
        self.assertEqual(self.c.effective(self.pid, day.toPython())["id"], key)
        self.assertEqual(self.c.bom(parent), {child: 2})
        self.assertEqual(self.c.bom(key), {self.c.head(self.cid)["id"]: 2})
        self.ctrl.execute("Effectivity", key, None, True)
        self.assertEqual(b.tabs.currentIndex(), 1)
        self.assertIn("V01", b.footer.text())
        self.assertIn("V02 from " + day.toString("yyyy-MM-dd"), b.footer.text())
        self.assertEqual(b.history.item(0, 2).text(), day.toString("yyyy-MM-dd"))
        b.show_revision(parent)
        self.assertIn("until " + day.toString("yyyy-MM-dd"), b.details.text())
        self.assertAlmostEqual(plm_work.inspect_shape(self.lib, parent).Volume, 2400)

    def test_end_limited_release_early_and_revise_old_component(self):
        parent, child = self.assembly()
        end = C.QDate.currentDate().addDays(14)
        result, _ = self.lib.release([parent, child], until=end.toPython())
        old = result[child]
        self.fixture.close()
        with patch.object(W.QInputDialog, "exec", return_value=False):
            self.ctrl.retire(self.c.revision(old), "Obsolete")
        self.assertEqual(self.c.status(old), "released")

        def confirm(dialog):
            self.assertIn(end.toString("yyyy-MM-dd"), dialog.labelText())
            dialog.setTextValue("Change clearance")
            return True

        with patch.object(W.QInputDialog, "exec", confirm):
            self.ctrl.retire(self.c.revision(old), "Obsolete")
        self.assertEqual(self.c.status(old), "obsolete")
        self.assertIsNone(self.c.effective(self.cid))
        self.assertIn("Originally until", self.ctrl.browser.details.text())
        self.assertEqual(self.c.changes(self.cid)[-1]["part_note"], "Change clearance")
        form = forms.Revise(self.ctrl, self.c.revision(old))
        self.assertEqual(form.table.item(0, 3).text(), "V01-A")
        path = self.lib.checkout(old, self.root / "Rework")
        drafts, _ = self.lib.check_in(self.lib.plan(path), {self.cid: ""}, "Wing", "Rework")
        self.assertEqual(self.c.revision(drafts[self.cid])["base_id"], old)
        self.assertEqual(self.c.bom(result[parent]), {old: 2})
        self.assertAlmostEqual(plm_work.inspect_shape(self.lib, result[parent]).Volume, 2400)

    def nested_releases(self):
        wing, pin, washer = self.fixture.assembly()
        with document.transaction(washer.Document, "Stock"):
            washer.newObject("Part::Box", "Stock").Length = 7
        document.save_document(washer.Document)
        hierarchy.add_child(wing, washer)
        document.save_document(wing.Document)
        frame = self.fixture.part("Frame", Path(wing.Document.FileName).parent)
        hierarchy.add_child(frame, wing)
        document.save_document(frame.Document)
        parts = [part.PlusPartId for part in (frame, wing, pin, washer)]
        plan = self.lib.plan(frame.Document.FileName)
        drafts, _ = self.lib.check_in(plan, {k: "" for k in parts}, "Aircraft", "Initial fit")
        released, _ = self.lib.release(drafts.values())
        for part, length in ((pin, 20), (washer, 10)):
            with document.transaction(part.Document, "Change length"):
                part.Document.Stock.Length = length
            document.save_document(part.Document)
        plan = self.lib.plan([pin.Document.FileName, washer.Document.FileName])
        trial, _ = self.lib.check_in(plan, {k: "" for k in parts[2:]}, "Aircraft", "Test sizes")
        revised, _ = self.lib.release(trial.values())
        self.fixture.close()
        return [released[drafts[k]] for k in parts] + [revised[trial[k]] for k in parts[2:]]

    def test_nested_update_dialog_releases_both_assemblies_together(self):
        root, wing, pin, washer, pin2, washer2 = self.nested_releases()
        b = self.ctrl.show(root)
        self.assertEqual(self.lib.updates(root), {pin: pin2, washer: washer2})
        initial = self.c.changes()
        with patch.object(W.QInputDialog, "getItem", return_value=("", False)):
            self.ctrl.execute("Available Updates", root, None, True)
        self.assertEqual(initial, self.c.changes())

        def together(window, action, prompt, names, *args):
            self.assertEqual(len(names), 3)
            self.assertTrue(any("Qty 2" in name for name in names))
            return next(name for name in names if "Together" in name), True

        with patch.object(W.QInputDialog, "getItem", together):
            self.ctrl.execute("Available Updates", root, None, True)
        top = b.focus_id
        sub, = self.c.bom(top)
        self.assertEqual(self.c.bom(sub), {pin2: 2, washer2: 1})
        self.assertEqual(self.c.revision(top)["change_id"], self.c.revision(sub)["change_id"])
        self.assertEqual(self.c.revision(sub)["base_id"], wing)
        form = forms.Release(self.ctrl, [r for r in self.c.components() if r["draft"]], top)
        self.assertEqual(set(forms.checked(form.table)), {top, sub})
        form.submit.click()
        result, _ = form.result_data
        self.assertEqual(self.c.bom(result[top]), {result[sub]: 1})
        self.assertEqual(self.c.bom(wing), {pin: 2, washer: 1})
        self.assertEqual(self.c.bom(root), {wing: 1})
        history = forms.Changes(self.ctrl)
        self.assertIn("Released", history.groups.item(0, 1).text())
        self.assertEqual(history.groups.item(0, 2).text(), "2")
        self.assertEqual(history.parts.rowCount(), 4)
        self.assertAlmostEqual(plm_work.inspect_shape(self.lib, root).Volume, 3100)
        self.assertAlmostEqual(plm_work.inspect_shape(self.lib, result[top]).Volume, 5000)
        self.assertFalse(App.listDocuments())

    def test_detached_assembly_identity_follows_the_full_archives(self):
        root, wing, pin, washer, pin2, washer2 = self.nested_releases()
        updated, _ = self.lib.replace_child(root, pin, pin2, "Longer pin")
        self.assertEqual(self.c.revision(root)["sha256"], self.c.revision(updated)["sha256"])
        self.assertEqual(self.c.bom(updated, recursive=True)[washer], 1)
        for name, rid in (("old", root), ("new", updated)):
            path = self.lib.package(rid, self.root / name)
            part = self.c.revision(rid)["part_id"]
            self.assertEqual(self.lib.resolve(part, path)["id"], rid)
            leaf = next(p for p in self.lib.graph(rid, path) if p.name == "Pin.cadprt")
            leaf.rename(leaf.with_suffix(".missing"))
            self.assertIsNone(self.lib.resolve(part, path))

    def test_replace_revision_selects_an_exact_obsolete_component(self):
        root, wing, pin, washer, pin2, washer2 = self.nested_releases()
        new, _ = self.lib.replace_child(wing, pin, pin2, "Test pin")
        b = self.ctrl.show(new)

        def choose(window, action, prompt, names, *args):
            return next(name for name in names if "Obsolete" in name and "Qty 2" in name), True

        with patch.object(W.QInputDialog, "getItem", choose):
            self.ctrl.execute("Replace Revision", new, None, True)
        self.assertEqual(self.c.bom(b.focus_id), {pin: 2, washer: 1})
        self.assertEqual(self.c.bom(new), {pin2: 2, washer: 1})
        self.assertEqual(self.c.bom(root), {wing: 1})

    def test_native_validation_failure_rolls_back_all_owner_drafts(self):
        root, wing, pin, washer, pin2, washer2 = self.nested_releases()
        before = self.c.changes()
        with patch.object(plm_work.external, "archive_graph", side_effect=ValueError("Broken link")):
            with self.assertRaisesRegex(ValueError, "Broken link"):
                self.lib.replace_child(root, pin, pin2, "Test")
        self.assertEqual(before, self.c.changes())
        self.assertEqual(set(self.lib.review_heads(root).values()), {root, wing})

    def test_checkout_nested_leaf_locks_only_its_owners(self):
        root, wing, pin, washer, pin2, washer2 = self.nested_releases()
        child = self.c.revision(pin)["part_id"]
        path = self.lib.checkout(root, self.root / "Edit", edit_part=child)
        self.assertEqual({r["revision_id"] for r in self.c.checkouts().values()}, {root, wing, pin})
        self.assertFalse(self.lib.binding(next(p for p, r in self.lib.graph(root, path).items()
                                               if r == washer))["edit"])
        with self.assertRaisesRegex(ValueError, "working copy"):
            self.lib.replace_child(root, washer, washer2, "Pending edits")

    def test_bom_and_where_used_follow_saved_nested_revisions(self):
        root, wing, pin, washer, pin2, washer2 = self.nested_releases()
        self.ctrl.execute("BOM", root, None, True)
        b = self.ctrl.browser
        self.assertEqual(b.tabs.currentIndex(), 2)
        self.assertEqual(b.bom.rowCount(), 3)
        rows = {b.bom.item(i, 0).data(C.Qt.UserRole): i for i in range(b.bom.rowCount())}
        self.assertEqual(set(rows), {pin, wing, washer})
        self.assertEqual(b.bom.item(rows[pin], 0).text(), "2")
        self.assertIn("via", b.bom.item(rows[pin], 0).toolTip())
        b.bom.selectRow(rows[pin])
        b.bom.cellDoubleClicked.emit(rows[pin], 1)
        self.assertEqual(b.focus_id, pin)
        self.ctrl.execute("Where Used", pin, None, True)
        self.assertEqual(b.tabs.currentIndex(), 3)
        uses = {b.parents.item(i, 0).data(C.Qt.UserRole): i for i in range(b.parents.rowCount())}
        self.assertEqual(set(uses), {wing, root})
        self.assertEqual(b.parents.item(uses[root], 0).text(), "2")
        b.parents.selectRow(uses[root])
        b.parents.cellDoubleClicked.emit(uses[root], 1)
        self.assertEqual(b.focus_id, root)
        b.show_revision(pin2)
        self.assertEqual(b.parents.rowCount(), 0)

    def test_compare_release_pair_and_filter_unchanged_components(self):
        root, wing, pin, washer, pin2, washer2 = self.nested_releases()
        top, _ = self.lib.replace_child(root, pin, pin2, "Use long pins")
        sub, = self.c.bom(top)
        releases, _ = self.lib.release([top, sub], note="Match bracket")
        latest = releases[top]
        form = forms.Compare(self.ctrl, self.c.revision(latest))
        self.assertEqual((form.left.currentData(), form.right.currentData()), (root, latest))
        self.assertIn("Same root file", form.subtitle.text())
        self.assertIn("2 changed", form.subtitle.text())
        self.assertIn("Match bracket", form.change.text())
        self.assertEqual(form.table.rowCount(), 3)
        form.only.setChecked(True)
        self.assertEqual(form.table.rowCount(), 2)
        for i in range(2):
            self.assertEqual(form.table.item(i, 3).text(), "V01")
            self.assertEqual(form.table.item(i, 4).text(), "V02")
            self.assertEqual(form.table.item(i, 5).text(), "Revised")
        form.first.click()
        self.assertEqual(form.result_data, root)
        self.assertAlmostEqual(plm_work.inspect_shape(self.lib, form.result_data).Volume, 3100)
        other = forms.Compare(self.ctrl, self.c.revision(root))
        other.second.click()
        self.assertEqual(other.result_data, latest)
        self.assertAlmostEqual(plm_work.inspect_shape(self.lib, latest).Volume, 4700)
        self.assertFalse(App.listDocuments())

    def test_compare_leaf_keeps_file_properties_and_notes(self):
        root, wing, pin, washer, pin2, washer2 = self.nested_releases()
        form = forms.Compare(self.ctrl, self.c.revision(pin2))
        self.assertEqual(form.table.columnCount(), 3)
        self.assertEqual(form.left.currentData(), pin)
        form.only.setChecked(True)
        fields = {form.table.item(i, 0).text() for i in range(form.table.rowCount())}
        self.assertIn("Sha256", fields)
        self.assertNotIn("Part number", fields)
        form.left.setCurrentIndex(form.right.currentIndex())
        self.assertEqual(form.table.rowCount(), 0)

    def test_reconstruct_offline_catalog_snapshot_without_editing(self):
        import json
        from croft_plm import digest
        root, wing, pin, washer, pin2, washer2 = self.nested_releases()
        before = self.c.changes()
        self.fixture.parts.parent.rename(self.root / "Offline")
        folder = self.root / "Historical"
        path = self.lib.package(root, folder)
        record = json.loads((folder / "croft-plm.json").read_text("utf8"))
        self.assertEqual(folder / record["root"], path)
        self.assertEqual(len(record["files"]), 4)
        self.assertFalse(list(folder.rglob("*.cadcol")))
        for item in record["files"]:
            self.assertEqual(item["revision"], "V01")
            self.assertEqual(digest(folder / item["path"]), item["sha256"])
        self.assertAlmostEqual(plm_work.inspect_shape(self.lib, root).Volume, 3100)
        self.assertEqual(self.c.changes(), before)
        self.assertFalse(self.c.checkouts())
        self.assertFalse(App.listDocuments())

    def test_invalid_archive_prevents_export_and_view(self):
        root, child = self.released()
        self.fixture.close()
        output = self.root / "Blocked"
        with patch.object(plm_work.external, "archive_graph", side_effect=ValueError("Broken link")):
            with self.assertRaisesRegex(ValueError, "Broken link"):
                self.lib.package(root, output)
            with self.assertRaisesRegex(ValueError, "Broken link"):
                plm_work.inspect_shape(self.lib, root)
        self.assertFalse(output.exists())
        self.assertFalse(App.listDocuments())
        self.assertFalse(self.c.checkouts())

    def converted(self):
        from TestFileContract import BASELINE
        from croft_plm import digest
        from freecad_plus import legacy_split
        source = self.root / "Original"
        shutil.copytree(BASELINE, source)
        manifest = legacy_split.convert(source / "Aircraft.cadprt", self.root / "Converted")
        hashes = json.loads((source / "sha256.json").read_text("utf-8"))
        self.assertEqual({p.name: digest(p) for p in source.glob("*.cadprt")}, hashes)
        source.rename(self.root / "OriginalOffline")
        return manifest

    def test_conversion_review_cancel_import_release_restore_and_export(self):
        from croft_plm import restore_database
        manifest = self.converted()
        data = json.loads(manifest.read_text("utf-8"))
        filename = next(s["primary"] for s in data["sources"] if Path(s["path"]).name == "Aircraft.cadprt")

        def accept(dialog):
            dialog.change.setText("Migrate")
            dialog.submit.click()
            self.assertTrue(dialog.result_data, dialog.error.text())
            return dialog.result()

        with patch.object(W.QFileDialog, "getOpenFileNames", return_value=([str(manifest)], "")):
            with patch.object(forms.CheckIn, "exec", return_value=0):
                self.ctrl.import_files()
            self.assertFalse(self.c.components())
            with patch.object(forms.CheckIn, "exec", accept):
                self.ctrl.import_files()
        rows = self.c.components()
        self.assertEqual(len(rows), 7)
        self.assertEqual(self.c.projects(), {})
        plan = self.lib.import_plan([manifest])
        self.assertFalse(any(self.lib.selected(snap) for snap in plan.values()))
        primary = next(r["id"] for r in rows if r["filename"] == filename)
        released, _ = self.lib.release([r["id"] for r in rows])
        top = released[primary]
        before = self.c.revision(top)
        bom = self.c.bom(top, recursive=True)
        self.assertEqual(len(bom), 5)
        backup = self.c.backup()
        plm_ui.stop()
        manifest.parent.rename(self.root / "ConvertedOffline")
        restored = restore_database(backup, self.root / "Recovered" / "db.sqlite", self.vault)
        library = plm_ui.start(str(self.vault), str(restored)).library
        library.catalog.verify()
        self.assertEqual(library.catalog.revision(top), before)
        self.assertEqual(library.catalog.bom(top, recursive=True), bom)
        target = self.root / "Reconstructed"
        library.package(top, target)
        self.assertEqual(len(list(target.rglob("*.cadprt"))), 6)
        self.assertAlmostEqual(plm_work.inspect_shape(library, top).Volume, 2552.6990816987245, places=5)
        self.assertFalse(App.listDocuments())

    def test_conversion_rejects_changed_map_identity_and_content(self):
        manifest = self.converted()
        original = manifest.read_bytes()
        data = json.loads(original)
        record = data["sources"][0]["parts"][0]
        path = manifest.parent / record["file"]
        with self.assertRaisesRegex(ValueError, "one conversion"):
            self.lib.import_plan([manifest, path])
        plan = self.lib.import_plan([manifest])
        record["part_id"] = "wrong"
        manifest.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "map changed"):
            self.lib.check_in(plan, dict.fromkeys(plan, ""), "Aircraft", "Migrate")
        with self.assertRaisesRegex(ValueError, "identity"):
            self.lib.import_plan([manifest])
        record["file"] = "../Unexpected.cadprt"
        manifest.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "filename"):
            self.lib.import_plan([manifest])
        manifest.write_bytes(original)
        path.write_bytes(b"edited after review")
        with self.assertRaisesRegex(ValueError, "changed after conversion"):
            self.lib.check_in(plan, dict.fromkeys(plan, ""), "Aircraft", "Migrate")
        self.assertFalse(self.c.components())

    def test_restored_catalog_does_not_inherit_newer_recents_or_bindings(self):
        from croft_plm import restore_database
        parent, child = self.assembly()
        self.fixture.close()
        backup = self.c.backup()
        released, _ = self.lib.release([parent, child])
        self.lib.remember(released[parent])
        plm_ui.stop()
        restored = restore_database(backup, self.root / "Recovery" / "catalog.sqlite", self.vault)
        library = plm_ui.start(str(self.vault), str(restored)).library
        self.assertFalse(library.recent)
        self.assertIsNone(library.binding(self.path))
        self.assertEqual(library.catalog.head(self.pid)["id"], parent)
        plm_ui.stop()
        old = plm_ui.start(str(self.vault), str(self.db)).library
        self.assertEqual(old.recent[0], released[parent])
        self.assertEqual(old.binding(self.path)["revision"], released[parent])

    def test_rebuild_checkout_from_catalog_after_local_cache_damage(self):
        parent, _ = self.released()
        self.fixture.close()
        path = self.lib.checkout(parent, self.root / "Trial")
        token = self.lib.binding(path)["token"]
        prefs = self.lib.prefs
        plm_ui.stop()
        prefs.SetString(self.lib.key, "[invalid")
        prefs.SetString(self.lib.recent_key, '["stale"]')
        lib = plm_ui.start(str(self.vault), str(self.db)).library
        self.assertEqual(prefs.GetString("Invalid_" + self.lib.key), "[invalid")
        self.assertFalse(lib.recent)
        self.assertEqual(lib.binding(path)["token"], token)
        path.rename(path.with_suffix(".offline"))
        lib.end_work(path)
        self.assertFalse(lib.catalog.checkouts())

    def backup_window(self, vault=None):
        from freecad_plus.plm_recovery import Backups
        dialog = Backups(self.page.form, str(vault or self.vault), self.c if plm_ui._controller else None)
        self.addCleanup(dialog.deleteLater)
        return dialog

    def test_native_manual_backup_and_retry(self):
        from croft_plm import list_backups
        dialog = self.backup_window()
        self.assertTrue(dialog.backup.isEnabled())
        self.assertFalse(dialog.restore.isEnabled())
        self.assertIn("No backups", dialog.message.text())
        with patch.object(self.c, "backup", side_effect=OSError("Offline")):
            dialog.backup.click()
        self.assertIn("Offline", dialog.note.text())
        self.assertFalse(list_backups(self.vault))
        self.released()
        before = list_backups(self.vault)
        dialog.backup.click()
        after = list_backups(self.vault)
        self.assertEqual(len(after), len(before) + 1)
        self.assertEqual(dialog.selection()["revisions"], 4)
        self.assertNotIn(dialog.selection()["path"], [r["path"] for r in before])
        self.assertTrue(dialog.restore.isEnabled())
        self.assertIn("Backup saved", dialog.note.text())
        dialog.list.clearSelection()
        self.assertFalse(dialog.restore.isEnabled())

    def test_native_recovery_offline_vault_browse_and_unreadable_selection(self):
        from croft_plm import Catalog
        self.c.backup()
        missing = self.root / "Missing"
        dialog = self.backup_window(missing)
        self.assertFalse(missing.exists())
        self.assertFalse(dialog.restore.isEnabled())
        self.assertFalse(dialog.backup.isEnabled())
        alternate = self.root / "OtherVault"
        with Catalog(self.root / "other.sqlite", alternate) as other:
            other.backup()
        with patch.object(W.QFileDialog, "getExistingDirectory", return_value=str(alternate)):
            dialog.browse()
        self.assertFalse(dialog.backup.isEnabled())
        self.assertTrue(dialog.restore.isEnabled())
        self.assertEqual(self.page.vault.text(), str(self.vault))
        bad = alternate / "backups" / "bad.sqlite"
        bad.write_bytes(b"incomplete backup")
        dialog.refresh()
        dialog.list.selectRow(next(i for i, entry in enumerate(dialog.entries) if entry["path"] == bad))
        self.assertFalse(dialog.restore.isEnabled())
        self.assertIn("Cannot read", dialog.message.text())
        self.assertIs(plm_ui._controller, self.ctrl)

    def test_native_restore_rejects_occupied_unsafe_and_changed_paths(self):
        from freecad_plus.plm_recovery import RestoreCopy
        backup = self.c.backup()
        manager = self.backup_window()
        dialog = RestoreCopy(manager, manager.selection(), self.vault)
        before = backup.read_bytes()
        for path in (self.db, backup, self.vault / "inside.sqlite", "relative.sqlite"):
            dialog.path.setText(str(path))
            dialog.submit.click()
            self.assertIn("Restore failed", dialog.message.text())
            self.assertIsNone(dialog.recovered)
        self.assertEqual(before, backup.read_bytes())
        target = self.root / "Fresh.db"
        with patch.object(W.QFileDialog, "getSaveFileName", return_value=(str(target), "")):
            dialog.browse()
        os.utime(backup, (1000000000, 1000000000))
        dialog.submit.click()
        self.assertIn("refresh", dialog.message.text())
        self.assertFalse(target.exists())
        self.c.verify()

    def test_native_restore_requires_cad_content_and_preserves_active_catalog(self):
        from freecad_plus.plm_recovery import RestoreCopy
        parent, _ = self.released()
        self.fixture.close()
        manager = self.backup_window()
        dialog = RestoreCopy(manager, manager.selection(), self.vault)
        target = self.root / "Copy.sqlite"
        dialog.path.setText(str(target))
        blob = self.c.vault.blob(self.c.revision(parent)["sha256"])
        offline = blob.with_suffix(".offline")
        blob.rename(offline)
        try:
            dialog.submit.click()
            self.assertIn("Missing or damaged", dialog.message.text())
            self.assertFalse(target.exists())
        finally:
            offline.rename(blob)
        with patch.object(dialog, "confirm", return_value=False):
            dialog.submit.click()
        self.assertTrue(target.is_file())
        self.assertFalse(dialog.result())
        self.assertEqual(self.page.database.text(), str(self.db))
        self.assertIs(plm_ui._controller, self.ctrl)
        self.c.verify()

    def test_native_recovery_while_disabled_and_explicit_apply(self):
        from freecad_plus import plm_recovery as recovery
        from croft_plm import digest
        parent, _ = self.released()
        self.fixture.close()
        self.disable()
        saved = digest(self.db)
        target = self.root / "Recovered" / "catalog.sqlite"
        self.assertTrue(self.page.backups.isEnabled())

        def choose(window):
            self.assertFalse(window.backup.isEnabled())
            self.assertTrue(window.restore.isEnabled())
            window.review()
            return window.result()

        def recover(window):
            window.path.setText(str(target))
            window.submit.click()
            return window.result()

        with patch.object(recovery.Backups, "exec", choose), patch.object(recovery.RestoreCopy, "exec", recover), \
                patch.object(recovery.RestoreCopy, "confirm", return_value=True):
            self.page.show_recovery()
        self.assertIsNone(plm_ui._controller)
        self.assertFalse(plm_ui.enabled())
        self.assertEqual(plm_ui.preferences().GetString("Database"), str(self.db))
        self.assertEqual(self.page.database.text(), str(target))
        self.assertTrue(self.page.enable.isChecked())
        self.page.saveSettings()
        restored = plm_ui._controller.library.catalog
        self.assertEqual(restored.vault.database, target)
        self.assertEqual(restored.head(self.pid)["id"], parent)
        self.assertEqual(digest(self.db), saved)
        restored.verify()

    def test_native_apply_refuses_open_documents_and_missing_copy(self):
        self.released()
        target = self.root / "Unavailable" / "catalog.sqlite"
        for message in ("Close open documents", "unavailable"):
            self.page.database.setText(str(target))
            self.page._recovered = target
            with patch.object(W.QMessageBox, "warning") as warning:
                self.page.saveSettings()
            self.assertIn(message, warning.call_args.args[2])
            self.assertIs(plm_ui._controller, self.ctrl)
            self.assertFalse(target.exists())
            self.assertEqual(self.page.database.text(), str(self.db))
            self.fixture.close()
