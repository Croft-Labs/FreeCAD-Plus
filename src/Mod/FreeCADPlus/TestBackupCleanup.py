# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native save/close regressions; all files belong to temporary test models."""
import hashlib
import os
import stat
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore, QtWidgets, QtTest
from freecad_plus import backup_cleanup, document


class TestBackupCleanup(unittest.TestCase):
    def setUp(self):
        backup_cleanup.install()
        self.before = set(App.listDocuments())
        self.temp = tempfile.TemporaryDirectory(dir=os.environ.get('PLUS_TEST_DIR'))
        self.out = Path(self.temp.name)
        self.prefs = App.ParamGet('User parameter:BaseApp/Preferences/Document')
        self.old = [(name, self.prefs.GetBool(name, True)) for name in
                    ('BackupPolicy', 'CreateBackupFiles', 'UseFCBakExtension')]
        for name, _ in self.old:
            self.prefs.SetBool(name, True)

    def tearDown(self):
        for name in set(App.listDocuments()) - self.before:
            App.closeDocument(name)
        for name, value in self.old:
            self.prefs.SetBool(name, value)
        self.temp.cleanup()

    def model(self, name='Part', plus=False):
        doc = document.new_document(name) if plus else App.newDocument(name)
        if not plus:
            doc.addObject('Part::Box', 'Box')
            doc.recompute()
        path = self.out / (name + ('.cadprt' if plus else '.FCStd'))
        if plus:
            document.save_document(doc, path)
        else:
            doc.saveAs(str(path))
        self.save(doc)
        self.assertTrue(list(self.out.glob(name + '.*.FCBak')))
        return doc, path

    def save(self, doc):
        App.setActiveDocument(doc.Name)
        Gui.getDocument(doc.Name).Modified = True
        Gui.runCommand('Std_Save', 0)
        self.assertFalse(Gui.getDocument(doc.Name).Modified)

    def backup(self, path, stamp='old', suffix='.FCBak'):
        backup = path.with_name(path.stem + '.' + stamp + suffix)
        backup.write_bytes(b'recovery data')
        return backup

    def close_choice(self, doc, choice, application=False):
        App.setActiveDocument(doc.Name)
        clicks = []
        timer = QtCore.QTimer()
        timer.setInterval(20)

        def respond():
            dialog = QtWidgets.QApplication.activeModalWidget()
            if isinstance(dialog, QtWidgets.QMessageBox):
                button = dialog.button(choice)
                if button is not None:
                    clicks.append(True)
                    button.click()
                    timer.stop()

        timer.timeout.connect(respond)
        timer.start()
        watchdog = QtCore.QTimer()
        watchdog.setSingleShot(True)
        watchdog.timeout.connect(lambda: QtWidgets.QApplication.activeModalWidget().reject()
                                 if QtWidgets.QApplication.activeModalWidget() else None)
        watchdog.start(5000)
        try:
            if application:
                Gui.getMainWindow().close()
            else:
                Gui.runCommand('Std_CloseActiveWindow', 0)
        finally:
            timer.stop()
            watchdog.stop()
        self.assertTrue(clicks, 'Expected native save confirmation')
        QtTest.QTest.qWait(100)

    def test_clean_close_removes_only_exact_backups_and_preserves_model(self):
        doc, path = self.model('Part.with.dots')
        matching = [self.backup(path), self.backup(path, '20261210-123456-2', '.fcbak')]
        unrelated = [self.out / name for name in
                     ('Other.old.FCBak', 'Part.with.dots.extra.old.FCBak',
                      'Part.with.dots.FCStd1', 'Part.with.dots.FCBak', 'notes.txt')]
        for item in unrelated:
            item.write_bytes(b'keep')
        subdir = self.out / 'Part.with.dots.directory.FCBak'
        subdir.mkdir()
        original = hashlib.sha256(path.read_bytes()).hexdigest()
        Gui.runCommand('Std_CloseActiveWindow', 0)
        QtTest.QTest.qWait(100)
        self.assertFalse(any(item.exists() for item in matching))
        self.assertFalse(list(self.out.glob('Part.with.dots.20*.FCBak')))
        self.assertTrue(all(item.read_bytes() == b'keep' for item in unrelated))
        self.assertTrue(subdir.is_dir())
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), original)
        reopened = App.openDocument(str(path))
        self.assertAlmostEqual(reopened.Box.Shape.Volume, 1000)

    def test_plus_document_save_and_close(self):
        doc, path = self.model(plus=True)
        backup = self.backup(path)
        App.closeDocument(doc.Name)
        self.assertFalse(backup.exists())
        reopened = document.open_document(path)
        document.validate(reopened)

    def test_unicode_basename_matching_preserves_dotted_neighbors(self):
        doc, path = self.model('\u0130')
        backup = self.backup(path)
        unrelated = self.backup(path, '.neighbor')
        App.closeDocument(doc.Name)
        self.assertFalse(backup.exists())
        self.assertTrue(unrelated.exists())

    def test_save_alone_retains_backups(self):
        doc, path = self.model()
        self.assertTrue(list(self.out.glob('*.FCBak')))
        self.assertIn(doc.Name, App.listDocuments())

    def test_cancelled_close_preserves_backups(self):
        doc, path = self.model()
        backup = self.backup(path)
        doc.Box.Length = 12
        self.close_choice(doc, QtWidgets.QMessageBox.Cancel)
        self.assertIn(doc.Name, App.listDocuments())
        self.assertTrue(backup.exists())

    def test_discarded_edits_preserve_backups(self):
        doc, path = self.model()
        backup = self.backup(path)
        name = doc.Name
        doc.Box.Length = 12
        self.close_choice(doc, QtWidgets.QMessageBox.Discard)
        self.assertNotIn(name, App.listDocuments())
        self.assertTrue(backup.exists())

    def test_cancelled_application_exit_preserves_all_backups(self):
        clean, clean_path = self.model('Clean')
        dirty, dirty_path = self.model('Dirty')
        backups = self.backup(clean_path), self.backup(dirty_path)
        dirty.Box.Length = 12
        self.close_choice(dirty, QtWidgets.QMessageBox.Cancel, application=True)
        self.assertTrue(all(backup.exists() for backup in backups))
        self.assertIn(clean.Name, App.listDocuments())
        self.assertIn(dirty.Name, App.listDocuments())

    def test_save_from_close_prompt_cleans_backups(self):
        doc, path = self.model()
        name = doc.Name
        doc.Box.Length = 12
        doc.recompute()
        self.close_choice(doc, QtWidgets.QMessageBox.Save)
        self.assertNotIn(name, App.listDocuments())
        self.assertFalse(list(self.out.glob('*.FCBak')))
        reopened = App.openDocument(str(path))
        self.assertEqual(reopened.Box.Length.Value, 12)

    def test_failed_save_invalidates_previous_success(self):
        doc, path = self.model()
        backup = self.backup(path)
        # Native save rejects a read-only destination before replacing it.
        path.chmod(stat.S_IREAD)
        try:
            with self.assertRaises(Exception):
                doc.save()
        finally:
            path.chmod(stat.S_IREAD | stat.S_IWRITE)
        Gui.getDocument(doc.Name).Modified = False
        App.closeDocument(doc.Name)
        self.assertTrue(backup.exists())

    def test_save_as_only_cleans_current_destination(self):
        doc, old = self.model()
        original_backup = self.backup(old)
        new = self.out / 'Renamed.FCStd'
        doc.saveAs(str(new))
        self.save(doc)
        current_backup = self.backup(new)
        App.closeDocument(doc.Name)
        self.assertTrue(original_backup.exists())
        self.assertFalse(current_backup.exists())

    def test_save_copy_does_not_authorize_cleanup(self):
        doc, path = self.model()
        backup = self.backup(path)
        copy = self.out / 'Copy.FCStd'
        doc.saveCopy(str(copy))
        copy_backup = self.backup(copy)
        App.closeDocument(doc.Name)
        self.assertTrue(backup.exists())
        self.assertTrue(copy_backup.exists())

    def test_reopen_without_saving_preserves_recovery_history(self):
        doc, path = self.model()
        App.closeDocument(doc.Name)
        backup = self.backup(path)
        doc = App.openDocument(str(path))
        App.closeDocument(doc.Name)
        self.assertTrue(backup.exists())

    def test_missing_or_changed_saved_file_preserves_backups(self):
        for missing in (True, False):
            doc, path = self.model('Missing' if missing else 'Changed')
            backup = self.backup(path)
            if missing:
                path.unlink()
            else:
                path.write_bytes(b'external replacement')
            App.closeDocument(doc.Name)
            self.assertTrue(backup.exists())

    def test_same_stem_native_models_are_ambiguous(self):
        doc, path = self.model()
        backup = self.backup(path)
        path.with_suffix('.cadprt').write_bytes(b'another model')
        App.closeDocument(doc.Name)
        self.assertTrue(backup.exists())

    def test_view_edits_and_pending_transactions_preserve_backups(self):
        for pending in (False, True):
            doc, path = self.model('Pending' if pending else 'View')
            backup = self.backup(path)
            if pending:
                doc.openTransaction('Pending edit')
                doc.Box.Length = 12
            else:
                doc.Box.ViewObject.ShapeColor = (0.5, 0.6, 0.7)
            self.assertTrue(Gui.getDocument(doc.Name).Modified)
            App.closeDocument(doc.Name)
            self.assertTrue(backup.exists())

    def test_removal_failure_does_not_block_close_or_other_backups(self):
        doc, path = self.model()
        backup = self.backup(path, 'locked')
        removable = self.backup(path, 'removable')
        unlink = Path.unlink

        def guarded(item, *args, **kwargs):
            if item == backup:
                raise PermissionError('Synthetic locked backup')
            return unlink(item, *args, **kwargs)

        name = doc.Name
        with patch.object(Path, 'unlink', guarded):
            App.closeDocument(name)
        self.assertNotIn(name, App.listDocuments())
        self.assertTrue(backup.exists())
        self.assertFalse(removable.exists())

    def test_multiple_document_closes_clean_only_saved_models(self):
        first, path1 = self.model('First')
        second, path2 = self.model('Second')
        backup1, backup2 = self.backup(path1), self.backup(path2)
        second.Box.Length = 17
        App.closeDocument(first.Name)
        App.closeDocument(second.Name)
        self.assertFalse(backup1.exists())
        self.assertTrue(backup2.exists())
