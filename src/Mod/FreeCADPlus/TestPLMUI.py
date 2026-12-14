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
