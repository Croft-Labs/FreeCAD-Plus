# SPDX-License-Identifier: LGPL-2.1-or-later
"""Real FreeCAD controls, synthetic independent files and a disposable profile."""
from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch

import FreeCAD as App
from PySide6 import QtCore as C, QtTest, QtWidgets as W

import TestPLMAdapter as fixtures
from freecad_plus import document, editing, plm_dialogs as forms, plm_ui, plm_work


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
        form.project.setCurrentText("A")
        form.show()
        QtTest.QTest.mouseClick(form.submit, C.Qt.LeftButton)
        result, warning = form.result_data
        row = self.c.revision(result[pin.PlusPartId])
        self.assertEqual(row["note"], "Pin length")
        self.assertEqual(row["change_note"], "Fit\nClearance")
        self.assertEqual(self.c.projects(), {"A": set(rows)})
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
        revision, _ = self.lib.replace_child(parent, child, new, "Update both pins")
        self.assertEqual(self.c.bom(revision), {new: 2})
        self.assertEqual(self.c.bom(parent), {child: 2})
        self.assertAlmostEqual(plm_work.inspect_shape(self.lib, revision).Volume, 4000)
        self.assertFalse(App.listDocuments())
        self.lib.abandon(revision, "Trial ended")
        self.assertEqual(self.c.status(revision), "abandoned")
        self.assertAlmostEqual(plm_work.inspect_shape(self.lib, parent).Volume, 2400)

    def test_managed_new_duplicate_and_unmanaged_save(self):
        from croft_plm import digest
        from freecad_plus import part_identity
        with patch.object(W.QInputDialog, "getText", return_value=("Bracket", True)):
            original = self.ctrl.new_part()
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

    def test_manual_number_and_cancel(self):
        self.ctrl.prefs.SetBool("Auto", False)
        self.addCleanup(self.ctrl.prefs.SetBool, "Auto", True)
        with patch.object(W.QInputDialog, "getText", side_effect=[("Bracket", True), ("", False)]):
            self.assertIsNone(self.ctrl.new_part())
        self.assertFalse(App.listDocuments())
        with patch.object(W.QInputDialog, "getText", side_effect=[("Bracket", True), ("BR-010", True)]):
            doc = self.ctrl.new_part()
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
