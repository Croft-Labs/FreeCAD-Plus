# SPDX-License-Identifier: LGPL-2.1-or-later
"""Persistent reporting integration tests; run with an isolated GUI profile."""
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

import FreeCAD as App
from PySide6 import QtWidgets, QtTest
from freecad_plus import diagnostics as log


class BrokenFeature:
    def execute(self, obj):
        try:
            raise ValueError('Diagnostic fixture: missing source face')
        except ValueError as error:
            if hasattr(obj,'PatchError'):obj.PatchError = str(error)
            else:obj.GeometryError = str(error)
            raise


class TestDiagnostics(unittest.TestCase):
    def setUp(self):
        if 'PLUS_TEST_DIR' not in os.environ:
            self.skipTest('Requires an isolated GUI profile')
        self.temp = tempfile.TemporaryDirectory(dir=os.environ['PLUS_TEST_DIR'])
        self.directory = Path(self.temp.name)
        self.writer = log.Recorder(self.directory/'logs')
        self.original = log._service
        log._service = self.writer
        self.docs = []

    def tearDown(self):
        log._service = self.original
        self.writer.close()
        for doc in self.docs:
            App.closeDocument(doc.Name)
        self.temp.cleanup()

    def document(self, name='DiagnosticsTest'):
        doc = App.newDocument(name)
        self.docs.append(doc)
        return doc

    def entries(self):
        return [json.loads(line) for line in self.writer.path.read_text(encoding='utf-8').splitlines()]

    def shared_panel(self):
        from types import SimpleNamespace
        from freecad_plus.task_panel.native_panel import NativePanel
        from freecad_plus.task_status import TaskStatus
        form = QtWidgets.QWidget()
        self.addCleanup(form.deleteLater)
        task = SimpleNamespace(form=form, status=TaskStatus(), reject=lambda: True)
        QtWidgets.QVBoxLayout(form).addWidget(task.status)
        return NativePanel(task, commit=lambda: True, pending=lambda: True)

    def test_shared_section_records_once_per_occurrence(self):
        from freecad_plus.task_panel import Issue
        panel = self.shared_panel()
        issue = Issue('Missing fixture selection', 'Parameters', 'profile')
        with patch.object(self.writer, 'record', wraps=self.writer.record) as spy:
            for _ in range(100):
                panel.report((issue,))
            self.assertEqual(spy.call_count, 1)
        self.assertFalse(panel.parameters.status.isHidden())
        self.assertTrue(panel.status.isHidden())
        self.assertEqual(panel.status.text(), issue.message)
        self.assertTrue(panel.status.error)
        panel.report(())
        self.assertTrue(panel.parameters.status.isHidden())
        panel.report((issue,))
        self.shared_panel().report((issue,))
        self.assertEqual(len(self.entries()), 3)

    def test_legacy_pick_rejection_has_one_traceback(self):
        from freecad_plus.task_panel import Issue
        from freecad_plus.task_panel.controls import Section, SectionErrors
        from freecad_plus.task_status import TaskStatus
        status, section = TaskStatus(), Section('Profile')
        self.addCleanup(status.deleteLater)
        self.addCleanup(section.deleteLater)
        errors = SectionErrors(status)
        errors.register('Profile', section)
        try:
            raise ValueError('Rejected profile')
        except ValueError as error:
            status.setError(str(error))
        errors.present((Issue(status.text(), 'Profile'),))
        self.assertEqual(len(self.entries()), 1)
        self.assertIn('Rejected profile', self.entries()[0]['traceback'])
        self.assertEqual(section.status.text(), 'Rejected profile')

    def test_repeated_submission_failures_are_retained(self):
        from freecad_plus.task_panel import Issue, ValidationFailure
        panel = self.shared_panel()
        def fail():
            raise ValidationFailure(Issue('Rejected on commit', 'Parameters'))
        panel.commit_native = fail
        self.assertFalse(panel.controller.apply())
        self.assertFalse(panel.controller.apply())
        self.assertFalse(panel.controller.done())
        entries = self.entries()
        self.assertEqual(len(entries), 3)
        self.assertEqual([e['context']['action'] for e in entries], ['Apply', 'Apply', 'Done'])
        self.assertTrue(all(e['exception'] == 'ValidationFailure' for e in entries))
        self.assertFalse(panel.closed)

    def test_pending_input_keeps_blocking_and_separate_submission_records(self):
        from freecad_plus.task_panel import Issue
        panel = self.shared_panel()
        issue = Issue('Pick a direction', 'Parameters', 'axis', pending=True)
        panel.validate = lambda: (issue,)
        self.assertFalse(panel.controller.validate())
        self.assertFalse(panel.controller.validate())
        self.assertTrue(panel.parameters.status.error)
        self.assertFalse(panel.controller.done())
        self.assertFalse(panel.controller.done())
        self.assertEqual([(e['event'], e['level'], e['context']['action']) for e in self.entries()],
                         [('plus_task_input', 'info', ''), ('plus_task_error', 'error', 'Done'),
                          ('plus_task_error', 'error', 'Done')])

    def test_native_rejection_is_not_reported_twice_on_apply(self):
        panel = self.shared_panel()
        def reject():
            try:
                raise ValueError('Geometry fixture failed')
            except ValueError:
                panel.status.setError('Native operation failed')
                return False
        panel.commit_native = reject
        self.assertFalse(panel.controller.apply())
        self.assertEqual(len(self.entries()), 1)
        self.assertEqual(self.entries()[0]['context']['action'], 'Apply')
        self.assertEqual(panel.parameters.status.text(), 'Native operation failed')
        self.assertIn('ValueError: Geometry fixture failed', self.entries()[0]['traceback'])
        self.assertIsNone(panel.commit_cause)

    def test_task_error_preserves_exception_and_background_file_identity(self):
        from freecad_plus.task_status import TaskStatus
        doc = self.document()
        obj = doc.addObject('PartDesign::Feature', 'Extrude')
        obj.Label = 'Extrude \u00b5'
        doc.saveAs(str(self.directory/'Affected \u00b5.cadprt'))
        other = self.document('DifferentActiveFile')
        status = TaskStatus()
        # A real Plus module frame exercises context inference without dumping locals.
        namespace = {'__name__': 'freecad_plus.test_operation', 'status': status, 'feature': obj}
        exec("def apply(feature):\n try:\n  raise ValueError('Invalid profile fixture')\n except ValueError as error:\n  status.setError(str(error))", namespace)
        namespace['apply'](obj)
        entry = self.entries()[-1]
        self.assertEqual(entry['document']['file'], doc.FileName)
        self.assertEqual(entry['active_document']['name'], other.Name)
        self.assertEqual(entry['feature']['label'], obj.Label)
        self.assertEqual(entry['exception'], 'ValueError')
        self.assertIn('Invalid profile fixture', entry['traceback'])
        self.assertEqual(status.text(), 'Invalid profile fixture')
        status.deleteLater()

    def test_surface_patch_error_keeps_feature_identity(self):
        doc=self.document('SurfaceFailure')
        obj=doc.addObject('Part::FeaturePython','SurfacePatch')
        obj.addProperty('App::PropertyString','PatchError')
        obj.Proxy=BrokenFeature()
        App.addDocumentObserver(self.writer)
        doc.recompute()
        self.assertTrue(any(e['event']=='plus_feature_error' and e['feature']['name']==obj.Name
                            and 'missing source face' in e['message'] for e in self.entries()))

    def test_missing_intersection_reports_once_until_repaired(self):
        import Part
        doc = self.document()
        source = doc.addObject('Sketcher::SketchObject', 'Source')
        section = doc.addObject('Sketcher::SketchObject', 'Section')
        section.addProperty('App::PropertyLinkSubListGlobal', 'PlusIntersectionSources')
        edge = Part.LineSegment(App.Vector(), App.Vector(10, 0, 0))
        for expected in (1, 2):
            source.addGeometry(edge)
            doc.recompute()
            section.PlusIntersectionSources = [(source, ['Edge1'])]
            doc.recompute()
            self.writer.slotRecomputedDocument(doc)
            source.delGeometry(0)
            doc.recompute()
            self.writer.slotFinishRestoreDocument(doc)
            self.writer.slotRecomputedDocument(doc)
            warnings = [e for e in self.entries() if e['event'] == 'missing_intersection']
            self.assertEqual(len(warnings), expected, section.PlusIntersectionSources)
            self.assertEqual(warnings[-1]['feature']['name'], section.Name)
            self.assertIn(source.Label, warnings[-1]['message'])

    def test_real_recompute_reports_plus_error_and_native_invalid_object(self):
        doc = self.document()
        obj = doc.addObject('PartDesign::FeaturePython', 'Fixture')
        obj.addProperty('App::PropertyString', 'GeometryError')
        obj.Proxy = BrokenFeature()
        App.addDocumentObserver(self.writer)
        self.document('OtherActive')
        doc.recompute()
        entries = self.entries()
        detailed = next(e for e in entries if e['event'] == 'plus_feature_error')
        self.assertEqual(detailed['feature']['name'], obj.Name)
        self.assertEqual(detailed['document']['name'], doc.Name)
        self.assertIn('missing source face', detailed['traceback'])
        self.assertTrue(any(e['event'] == 'recompute_error' for e in entries))
        # An untouched native operation supplies only its native status.
        native = doc.addObject('Part::Extrusion', 'NativeExtrusion')
        doc.recompute()
        self.assertTrue(any(e['event'] == 'recompute_error' and e['feature']['name'] == native.Name
                            for e in self.entries()))

    def test_transaction_error_is_logged_before_original_rollback(self):
        from freecad_plus import document
        doc = self.document()
        doc.UndoMode = 1
        with self.assertRaisesRegex(ValueError, 'transaction fixture'):
            with document.transaction(doc, 'Create diagnostic fixture'):
                doc.addObject('Part::Feature', 'Temporary')
                raise ValueError('transaction fixture')
        self.assertIsNone(doc.getObject('Temporary'))
        error = next(e for e in self.entries() if e['event'] == 'plus_transaction_error')
        self.assertEqual(error['operation'], 'Create diagnostic fixture')
        self.assertEqual(error['document']['name'], doc.Name)

    def test_native_tail_keeps_traceback_unterminated_errors_and_skips_info(self):
        path = self.directory/'native.log'
        path.write_text('\ufeffMsg: ordinary output\nErr: Traceback:\n  native frame\nValueError: source missing\nWrn: native warning\n', encoding='utf-8')
        self.writer.native_path = path
        self.writer.poll_native()
        entries = self.entries()
        self.assertEqual(len(entries), 2)
        self.assertIn('native frame\nValueError', entries[0]['message'])
        self.assertEqual(entries[0]['attribution'], 'active-context-only')
        self.assertIsNone(entries[0]['feature'])
        with path.open('a', encoding='utf-8') as stream:
            stream.write('Err: no newline')
        self.writer.poll_native()
        self.writer.poll_native()
        self.assertIn('no newline', self.entries()[-1]['message'])
        path.write_text('Err: truncated\n', encoding='utf-8')
        self.writer.poll_native()
        self.assertIn('truncated', self.entries()[-1]['message'])

    def test_native_report_view_captures_actual_console_error(self):
        self.writer.attach_report()
        self.assertIsNotNone(self.writer.report)
        App.Console.PrintError('Diagnostic fixture native console error\n')
        QtTest.QTest.qWait(100)
        self.assertTrue(any('Diagnostic fixture native console error' in e['message'] for e in self.entries()))

    def test_repeat_limits_rotation_and_session_persistence(self):
        self.writer.record('fixture', 'repeat', infer=False)
        for _ in range(20):
            self.writer.record('fixture', 'repeat', infer=False)
        self.assertEqual(len(self.entries()), 1)
        with patch.object(log.time, 'monotonic', return_value=log.time.monotonic()+31):
            self.writer.record('fixture', 'repeat', infer=False)
        self.assertEqual(self.entries()[-1]['repeats_suppressed'], 20)
        self.writer.handler.maxBytes = 3000
        for i in range(30):
            self.writer.record('fixture', '\u00b5' * 200 + str(i), infer=False)
        files = list(self.writer.directory.glob('errors-*.jsonl*'))
        self.assertLessEqual(len(files), 3)
        for file in files:
            self.assertLess(file.stat().st_size, 5000)
            for line in file.read_text(encoding='utf-8').splitlines():
                json.loads(line)
        old_path = self.writer.path
        self.writer.close()
        self.writer = log.Recorder(old_path.parent)
        self.assertNotEqual(old_path, self.writer.path)
        self.assertTrue(old_path.is_file())
        self.assertEqual(json.loads((old_path.parent/'latest.json').read_text())['log'], str(self.writer.path))

    def test_reporting_disk_failure_never_replaces_original_error(self):
        with patch.object(self.writer.handler, 'emit', side_effect=OSError('disk fixture full')):
            try:
                raise ValueError('model failure')
            except ValueError:
                log.report('model failure')
                self.assertEqual(str(sys.exc_info()[1]), 'model failure')
        self.assertIn('disk fixture full', log.last_failure)
        self.writer.record('recovered', 'can write again', infer=False)
        self.assertEqual(self.entries()[-1]['event'], 'recovered')

    def test_exception_hooks_chain_and_worker_uses_snapshot(self):
        seen = []
        self.writer.previous_hook = lambda *args: seen.append(args[1])
        self.writer.exception_hook(ValueError, ValueError('uncaught fixture'), None)
        self.assertEqual(str(seen[-1]), 'uncaught fixture')
        def worker():
            self.writer.record('worker', 'background fixture', infer=False)
        thread = threading.Thread(target=worker)
        thread.start(); thread.join()
        self.assertEqual(self.entries()[-1]['event'], 'worker')
        self.assertIsNone(self.entries()[-1]['document'])

    def test_startup_installs_once_and_native_warning_dialog_is_recorded(self):
        log._service = self.original
        self.assertIsNotNone(self.original)
        self.assertIs(log.install(), self.original)
        self.assertTrue(self.original.timer.isActive())
        box = QtWidgets.QMessageBox(QtWidgets.QMessageBox.Warning, 'Diagnostic fixture', 'Native warning fixture')
        box.show(); QtTest.QTest.qWait(30); box.close()
        entries = [json.loads(line) for line in self.original.path.read_text(encoding='utf-8').splitlines()]
        self.assertTrue(any(e['event'] == 'session_start' for e in entries), log.last_failure)
        self.assertTrue(any(e['event'] == 'warning_dialog' and e['operation'] == 'Diagnostic fixture' for e in entries))
        box.deleteLater()

    def test_retention_does_not_remove_unrelated_files(self):
        directory = self.directory/'retention'; directory.mkdir()
        unrelated = directory/'keep.txt'; unrelated.write_text('owner data')
        for i in range(log.MAX_FILES+5):
            (directory/('errors-old-'+str(i)+'.jsonl')).write_text('{}\n')
        writer = log.Recorder(directory)
        try:
            self.assertLessEqual(len(list(directory.glob('errors-*.jsonl*'))), log.MAX_FILES)
            self.assertEqual(unrelated.read_text(), 'owner data')
        finally:
            writer.close()

    def test_failed_file_open_records_requested_file_before_document_exists(self):
        from freecad_plus import file_workflows
        path = self.directory/'Unreadable.cadprt'
        path.write_text('This is not a CAD archive')
        with self.assertRaises((ValueError, OSError, RuntimeError)):
            file_workflows.open_file(str(path))
        entry = next(e for e in self.entries() if e['event'] == 'plus_file_error')
        self.assertEqual(entry['context']['source_file'], str(path))
        self.assertIn('traceback', entry)
