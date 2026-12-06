# SPDX-License-Identifier: LGPL-2.1-or-later
"""Library contract regressions. GUI cases require an isolated FreeCAD GUI host."""
import os
import unittest
from freecad_plus.task_panel import (
    ContextGuard, GeometryPreview, Issue, Operation, PreviewController, PreviewMode,
    ReferenceCollector, ResourceScope, TaskController, TemporaryState, ValidationFailure,
)
from freecad_plus.task_panel.handles import DimensionHandle
from freecad_plus.task_panel.preview import ADD_TARGET_STYLE, overlay_style
from freecad_plus.task_panel.resources import CleanupFailure


class FakeOperation:
    def __init__(self):
        self.pending = ['profile']
        self.saved = []
        self.events = []
        self.issues = ()
        self.fail = ''

    def has_pending(self): return bool(self.pending)
    def flush(self):
        self.events.append('flush')
        if self.fail == 'flush': raise ValidationFailure(Issue('Bad expression', 'size', 'length'))
    def validate(self): return self.issues
    def commit(self):
        self.events.append('commit')
        if self.fail == 'commit': raise ValueError('Kernel failed')
        self.saved.append(tuple(self.pending))
        return True
    def reset_after_apply(self):
        self.events.append('reset')
        if self.fail == 'reset': raise ValueError('Reset failed')
        self.pending.clear()
    def discard_pending(self): self.pending.clear()
    def close(self): self.events.append('close')


class TestLifecycle(unittest.TestCase):
    def setUp(self):
        self.operation = FakeOperation()
        self.reports = []
        self.task = TaskController(self.operation, report=self.reports.append)

    def test_apply_then_cancel_keeps_committed_result(self):
        self.assertTrue(self.task.apply())
        self.assertFalse(self.task.closed)
        self.operation.pending.append('next')
        self.assertTrue(self.task.cancel())
        self.assertEqual(self.operation.saved, [('profile',)])
        self.assertEqual(self.operation.pending, [])

    def test_done_applies_once_and_closes(self):
        self.assertTrue(self.task.done())
        self.assertTrue(self.task.closed)
        self.assertEqual(self.operation.events, ['flush', 'commit', 'reset', 'close'])

    def test_done_after_apply_does_not_create_another_result(self):
        self.task.apply()
        self.assertTrue(self.task.done())
        self.assertEqual(len(self.operation.saved), 1)

    def test_invalid_fields_keep_inputs_and_section(self):
        self.operation.fail = 'flush'
        self.assertFalse(self.task.done())
        self.assertEqual(self.task.issues[0].section, 'size')
        self.assertEqual(self.operation.pending, ['profile'])
        self.assertFalse(self.task.closed)
        self.assertEqual(self.operation.saved, [])

    def test_failed_kernel_keeps_inputs_and_recovers(self):
        self.operation.fail = 'commit'
        self.assertFalse(self.task.apply())
        self.assertEqual(self.operation.pending, ['profile'])
        self.operation.fail = ''
        self.assertTrue(self.task.apply())
        self.assertEqual(self.task.issues, ())

    def test_warning_does_not_block_but_error_does(self):
        self.operation.issues = (Issue('Warning', blocking=False),)
        self.assertTrue(self.task.validate())
        self.operation.issues += (Issue('Missing axis', 'axis'),)
        self.assertFalse(self.task.apply())
        self.assertEqual(self.operation.saved, [])

    def test_post_commit_reset_failure_never_duplicates_commit(self):
        self.operation.fail = 'reset'
        self.assertFalse(self.task.apply())
        self.assertTrue(self.task.needs_reset)
        self.assertIn('was applied', self.task.issues[0].message)
        self.operation.fail = ''
        self.assertTrue(self.task.done())
        self.assertEqual(len(self.operation.saved), 1)

    def test_busy_blocks_reentry_and_cancel(self):
        self.task.busy = True
        self.assertFalse(self.task.apply())
        self.assertFalse(self.task.cancel())
        self.assertFalse(self.task.done())
        self.assertEqual(self.operation.saved, [])

    def test_changed_context_blocks_commit_but_allows_cancel(self):
        context = ['doc1']
        guard = ContextGuard(lambda: tuple(context))
        self.task.check_context = guard.check
        context[0] = 'doc2'
        self.assertFalse(self.task.apply())
        self.assertEqual(self.operation.saved, [])
        self.assertTrue(self.task.cancel())

    def test_deleted_input_while_checking_pending_is_reported(self):
        def missing(): raise ReferenceError('Input was deleted')
        self.operation.has_pending = missing
        self.assertFalse(self.task.done())
        self.assertEqual(self.task.issues[0].message, 'Input was deleted')
        self.assertFalse(self.task.closed)


class TestCollectors(unittest.TestCase):
    def collector(self, multiple=True):
        def validate(ref):
            if ref == 'invalid': raise ValueError('Ineligible reference')
        return ReferenceCollector(key=str.lower, canonical=str.strip, validate=validate,
                                  multiple=multiple)

    def test_order_duplicate_and_shift_missing(self):
        field = self.collector()
        field.pick(' Edge1 ')
        field.pick('edge1')
        field.pick('Edge2')
        field.pick('Edge3', remove=True)
        self.assertEqual(field.references, ('Edge1', 'Edge2'))
        field.pick('edge1', remove=True)
        self.assertEqual(field.references, ('Edge2',))

    def test_replacement_is_atomic(self):
        field = self.collector()
        field.pick('Edge1')
        with self.assertRaises(ValueError):field.replace(['Edge2', 'invalid'])
        self.assertEqual(field.references, ('Edge1',))

    def test_single_reference_replaces_and_only_matching_shift_clears(self):
        field = self.collector(False)
        field.pick('Face1'); field.pick('Face2')
        field.pick('Face1', remove=True)
        self.assertEqual(field.references, ('Face2',))
        field.pick('face2', remove=True)
        self.assertEqual(field.references, ())

    def test_remove_and_clear(self):
        field = self.collector()
        field.replace(['Edge1', 'Edge2', 'Edge3'])
        field.remove([0, 2])
        self.assertEqual(field.references, ('Edge2',))
        field.clear()
        self.assertEqual(field.references, ())


class Backend:
    def __init__(self): self.calls = []
    def clear_geometry(self): self.calls.append(('clear',))
    def show_inputs(self, refs): self.calls.append(('inputs', refs))
    def show_overlay(self, shape, style): self.calls.append(('overlay', shape, style))
    def show_result(self, shape): self.calls.append(('result', shape))
    def show_target(self, target, style): self.calls.append(('target', target, style))
    def close(self): self.calls.append(('close',))


class TestPreviews(unittest.TestCase):
    def setUp(self):
        self.backend = Backend()
        self.preview = PreviewController(self.backend)
        self.count = 0

    def evaluate(self):
        self.count += 1
        return GeometryPreview('result', 'tool')

    def update(self, **options):
        args = dict(key=1, evaluate=self.evaluate, inputs=('Edge1',),
                    mode=PreviewMode.OVERLAY, operation=Operation.ADD, target='target')
        args.update(options)
        self.preview.update(**args)

    def test_presentation_and_selection_updates_do_not_recompute(self):
        self.update()
        self.update(mode=PreviewMode.RESULT, inputs=('Edge2',))
        self.assertEqual(self.count, 1)
        self.assertIn(('result', 'result'), self.backend.calls)
        self.assertEqual(self.backend.calls[-1], ('inputs', ('Edge2',)))

    def test_final_result_never_falls_back_to_tool(self):
        self.update(mode=PreviewMode.RESULT, evaluate=lambda: GeometryPreview(None, 'tool'))
        self.assertFalse(any(call[0] in ('overlay', 'result') for call in self.backend.calls))
        self.assertEqual(self.backend.calls[-1], ('inputs', ('Edge1',)))

    def test_failure_clears_geometry_retains_inputs_and_caches_failure(self):
        self.update()
        def fail():
            self.count += 1
            raise ValueError('Kernel failed')
        self.update(key=2, evaluate=fail)
        self.update(key=2, evaluate=fail)
        self.assertEqual(self.count, 2)
        self.assertIsNone(self.preview.geometry)
        self.assertIsInstance(self.preview.error, ValueError)
        self.assertEqual(self.backend.calls[-1], ('inputs', ('Edge1',)))
        self.update(key=2, refresh=True)
        self.assertIsNone(self.preview.error)

    def test_manual_update_discards_stale_result_until_refresh(self):
        self.update()
        self.backend.calls.clear()
        self.update(key=2, automatic=False)
        self.assertTrue(self.preview.pending)
        self.assertFalse(any(c[0] in ('result', 'overlay') for c in self.backend.calls))
        self.update(key=2, automatic=False, refresh=True)
        self.assertFalse(self.preview.pending)
        self.assertEqual(self.count, 2)

    def test_off_retains_highlights_without_evaluation(self):
        self.update(mode=PreviewMode.OFF)
        self.assertEqual(self.count, 0)
        self.assertEqual(self.backend.calls[-1], ('inputs', ('Edge1',)))

    def test_add_target_and_operation_edge_contrast(self):
        self.update()
        self.assertIn(('target', 'target', ADD_TARGET_STYLE), self.backend.calls)
        for operation in Operation:
            style = overlay_style(operation)
            self.assertTrue(style.show_edges)
            self.assertTrue(all(edge <= face for face, edge in zip(style.face, style.edge)))
            self.assertLess(sum(style.edge),sum(style.face)*.5)
        self.assertEqual(overlay_style(Operation.MODIFY).face,(1.,0.,1.))
        self.assertEqual(overlay_style(Operation.TRANSFORM).face,(.65,.4,.85))
        self.assertGreater(ADD_TARGET_STYLE.face[0], ADD_TARGET_STYLE.face[2])
        self.update(target=None)
        self.assertIn(('target', None, None), self.backend.calls)

    def test_invalid_result_keeps_tool_only_in_overlay(self):
        error=ValueError('Tool does not contact target')
        geometry=GeometryPreview(overlay='tool',error=error)
        self.update(evaluate=lambda:geometry)
        self.assertIs(self.preview.error,error)
        self.assertIn(('overlay','tool',overlay_style(Operation.ADD)),self.backend.calls)
        self.backend.calls.clear()
        self.update(mode=PreviewMode.RESULT)
        self.assertFalse(any(call[0] in ('result','overlay') for call in self.backend.calls))
        self.assertEqual(self.backend.calls[-1],('inputs',('Edge1',)))

    def test_closed_preview_cannot_redraw(self):
        self.preview.close(); self.preview.close(); self.update()
        self.assertEqual(self.backend.calls, [('close',)])

    def test_renderer_failure_still_refreshes_input_layer(self):
        def fail(*args): raise RuntimeError('Renderer failure')
        self.backend.show_overlay = fail
        with self.assertRaises(RuntimeError):self.update()
        self.assertEqual(self.backend.calls[-1], ('inputs', ('Edge1',)))


class TestResources(unittest.TestCase):
    def test_cleanup_attempts_all_resources_once_in_reverse_order(self):
        calls = []
        scope = ResourceScope()
        scope.add(lambda: calls.append('first'))
        def bad():
            calls.append('second')
            raise ValueError('Deleted object')
        scope.add(bad)
        scope.add(lambda: calls.append('third'))
        with self.assertRaises(CleanupFailure):scope.close()
        scope.close()
        self.assertEqual(calls, ['third', 'second', 'first'])

    def test_temporary_state_preserves_deliberate_changes(self):
        values = {'visibility': True, 'color': [1, 2, 3]}
        state = TemporaryState()
        for key in values:
            state.capture(key, lambda key=key: values[key],
                          lambda value, key=key: values.__setitem__(key, value))
        values['visibility'] = False
        state.retain('visibility')
        values['color'][0] = 9
        state.restore()
        self.assertEqual(values, {'visibility': False, 'color': [1, 2, 3]})

    def test_handle_respects_formula_lock_and_uses_red(self):
        values = [2.]
        editable = [False]
        calls = []
        handle = DimensionHandle(read=lambda: values[0], write_draft=lambda v: values.__setitem__(0, v),
                                 editable=lambda: editable[0], position=lambda: 'placement',
                                 draw=lambda *args: calls.append(args), release=lambda: calls.append('closed'))
        self.assertFalse(handle.drag(5))
        editable[0] = True
        self.assertTrue(handle.drag(5))
        self.assertEqual(calls[-1], ('placement', 5., (1., 0., 0.), True))
        with self.assertRaises(ValueError):handle.drag(float('nan'))
        handle.close(); handle.close()
        self.assertFalse(handle.drag(6))


@unittest.skipUnless(os.environ.get('FREECADPLUS_TASK_PANEL_GUI_TESTS') == '1', 'Requires isolated FreeCAD GUI')
class TestGuiControls(unittest.TestCase):
    def setUp(self):
        import FreeCAD as App
        from PySide6 import QtWidgets
        from freecad_plus import document, editing
        self.doc = document.new_document('TaskPanelLibraryTest')
        self.owner = document.validate(self.doc).Definitions[0]
        editing.edit((document.validate(self.doc).Group[0],))
        self.host = QtWidgets.QWidget()
        self.layout = QtWidgets.QVBoxLayout(self.host)

    def tearDown(self):
        import FreeCAD as App
        self.host.close()
        self.host.deleteLater()
        App.closeDocument(self.doc.Name)

    def test_section_errors_expand_and_fallback_and_clear(self):
        from freecad_plus.task_panel.controls import Section, SectionErrors, TaskStatus
        section = Section('Dimensions', expanded=False)
        self.layout.addWidget(section)
        status = TaskStatus(); self.layout.addWidget(status)
        errors = SectionErrors(status); errors.register('size', section)
        errors.present([Issue('Bad length', 'size'), Issue('Cross-section failure')])
        self.assertTrue(section.header.isChecked())
        self.assertEqual(section.status.text(), 'Bad length')
        self.assertIn('#bd780b', section.status.styleSheet())
        self.assertEqual(status.text(), 'Cross-section failure')
        self.assertIs(section.layout.itemAt(section.layout.count()-1).widget(), section.status)
        errors.present([])
        self.assertTrue(section.status.isHidden())
        self.assertTrue(status.isHidden())

    def test_footer_binds_and_has_no_default_commit(self):
        from freecad_plus.task_panel.controls import CompletionButtons
        operation = FakeOperation()
        controller = TaskController(operation, report=lambda issues: None)
        footer = CompletionButtons(); self.layout.addWidget(footer); footer.bind(controller)
        footer.set_state(valid=True, pending=True)
        self.assertFalse(footer.done.autoDefault()); self.assertFalse(footer.apply.isDefault())
        footer.apply.click()
        self.assertEqual(operation.saved, [('profile',)])
        footer.set_state(valid=True, pending=False)
        self.assertFalse(footer.apply.isEnabled()); self.assertTrue(footer.done.isEnabled())
        footer.done.click(); self.assertTrue(controller.closed)

    def test_geometry_list_and_single_picker(self):
        from freecad_plus.task_panel.controls import GeometryField
        collector = ReferenceCollector(key=str)
        field = GeometryField('Edges', collector); self.layout.addWidget(field)
        field.accept_pick('Edge1', remove=False); field.accept_pick('Edge2', remove=False)
        field.accept_pick('Edge3', remove=True)
        field.field.item(0).setSelected(True); field.remove_selected()
        self.assertEqual(collector.references, ('Edge2',))
        field.clear(); self.assertEqual(field.field.count(), 0)
        single = GeometryField('Axis', ReferenceCollector(key=str, multiple=False))
        self.layout.addWidget(single)
        single.accept_pick('X', remove=False); single.accept_pick('Y', remove=False)
        self.assertEqual(single.field.text(), 'Y')

    def test_result_name_draft_survives_refresh(self):
        from freecad_plus.task_panel.controls import ResultNames
        names = ResultNames(self.layout, self.owner, 'Feature')
        names.field.setText('My result')
        names.sync([('result', 'Result name', 'Another automatic default')])
        self.assertEqual(names.value(), 'My result')

    def test_dimension_reuses_formula_measure_variable_controls(self):
        from freecad_plus.task_panel.controls import dimension
        field, editor = dimension(self.layout, 'Length', value=2, unit='mm')
        self.assertIs(field._formula_controller, editor)
        self.assertEqual(editor.fx.objectName(), 'FormulaDimension')
        self.assertEqual(editor.measure.objectName(), 'MeasureDimension')
        self.assertEqual(editor.variable.objectName(), 'VariableDimension')
        editor.formula.setPlainText('0.5 in + 2 mm')
        self.assertTrue(editor.valid, editor.status.text())
        self.assertAlmostEqual(field.value(), 14.7)
        editor.formula.setPlainText('2 deg')
        self.assertFalse(editor.valid)

    def test_preview_scheduler_coalesces_and_cancels(self):
        from PySide6 import QtTest
        from freecad_plus.task_panel.controls import PreviewScheduler
        calls = []
        scheduler = PreviewScheduler(lambda: calls.append('run'), self.host, delay=1)
        scheduler.request(); scheduler.request(); scheduler.request()
        QtTest.QTest.qWait(20)
        self.assertEqual(calls, ['run'])
        scheduler.request(); scheduler.close(); QtTest.QTest.qWait(20)
        self.assertEqual(calls, ['run'])

    def test_dimension_errors_aggregate_in_section_without_erasing_other_errors(self):
        from freecad_plus.task_panel.controls import Section, SectionErrors, TaskStatus, dimension, DimensionFields
        section = Section('Dimensions'); self.layout.addWidget(section)
        fallback = TaskStatus(); self.layout.addWidget(fallback)
        errors = SectionErrors(fallback); errors.register('size', section)
        registry = DimensionFields(self.doc, self.owner)
        a, first = dimension(section.body, 'Length')
        b, second = dimension(section.body, 'Width')
        registry.add('Length', a, first, section='size', errors=errors)
        registry.add('Width', b, second, section='size', errors=errors)
        first.formula.setPlainText('2 deg'); second.formula.setPlainText('3 deg')
        errors.present([Issue('Operation error')])
        with self.assertRaises(ValidationFailure):registry.flush()
        self.assertEqual(len(registry.issues()), 2)
        self.assertFalse(section.status.isHidden())
        first.formula.setPlainText('4 mm'); registry.entries['Length'][1].commit()
        self.assertEqual(len(registry.issues()), 1)
        self.assertFalse(section.status.isHidden())
        self.assertEqual(fallback.text(), 'Operation error')
        second.formula.setPlainText('0.5 in'); registry.flush()
        self.assertEqual(registry.issues(), ())
        self.assertTrue(section.status.isHidden())
        self.assertAlmostEqual(b.value(), 12.7)
        self.assertIn('Length', registry.metadata())

    def test_formula_recovery_does_not_override_unrelated_button_validation(self):
        from freecad_plus.task_panel.controls import dimension, CompletionButtons
        footer = CompletionButtons(); self.layout.addWidget(footer)
        footer.set_state(valid=False, pending=True)
        field, editor = dimension(self.layout, 'Length')
        editor.formula.setPlainText('2 deg')
        editor.formula.setPlainText('2 mm')
        self.assertTrue(editor.valid)
        self.assertFalse(footer.apply.isEnabled())
        self.assertFalse(footer.done.isEnabled())


if __name__ == '__main__':
    unittest.main()
