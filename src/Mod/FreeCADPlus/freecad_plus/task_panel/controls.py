# SPDX-License-Identifier: LGPL-2.1-or-later
"""Opt-in Qt composition of existing Plus controls; no command registration.

Import only from GUI code. Controls are inert until a task explicitly constructs
and connects them. Existing operation forms are intentionally untouched.
"""
from PySide6 import QtCore, QtWidgets
from ..plane_task import Section as ExistingSection
from ..selection_list import SelectionList, removing
from ..task_status import TaskStatus
from ..result_names import Names as ResultNames
from ..quantity_fields import QuantityNumber
from ..dimension_formula import Editor as ExistingFormulaEditor
from .lifecycle import Issue, ValidationFailure


class Section(ExistingSection):
    """Existing collapsible presentation, with an error area below its fields."""
    def __init__(self, title, expanded=True):
        super().__init__(title, expanded)
        holder = QtWidgets.QWidget()
        self.body = QtWidgets.QVBoxLayout(holder)
        self.body.setContentsMargins(0, 0, 0, 0)
        self.layout.addWidget(holder)
        self.status = TaskStatus()
        self.layout.addWidget(self.status)
        self.status.hide()

    def set_issues(self, issues):
        messages = list(dict.fromkeys(issue.message for issue in issues))
        if messages:
            self.header.setChecked(True)
            self.status.setError('\n'.join(messages))
            self.status.show()
        else:
            self.status.setText('')
            self.status.hide()


class SectionErrors:
    """Unknown/multi-section failures go to the task-level status, never vanish."""
    def __init__(self, fallback):
        self.fallback = fallback
        self.sections = {}
        self.fields = {}
        self._operation_issues = ()
        self._field_messages = {}

    def register(self, key, section):
        if not key or key in self.sections:
            raise ValueError('Use a unique nonempty section key.')
        self.sections[key] = section

    def register_field(self, section, key, field):
        self.fields[section, key] = field

    def present(self, issues, *, focus=False):
        self._operation_issues = tuple(issues)
        self._render(focus=focus)

    def _render(self, *, focus=False):
        issues = self._operation_issues + tuple(
            Issue(message, section, field) for (section, field), message in self._field_messages.items())
        for key, section in self.sections.items():
            section.set_issues(issue for issue in issues if issue.section == key)
        messages = list(dict.fromkeys(issue.message for issue in issues
                                      if issue.section not in self.sections))
        if messages:
            self.fallback.setError('\n'.join(messages))
            self.fallback.show()
        else:
            self.fallback.setText('')
            self.fallback.hide()
        if focus:
            for issue in issues:
                field = self.fields.get((issue.section, issue.field))
                if issue.blocking and field is not None:
                    field.setFocus()
                    break

    def field_status(self, section, field):
        """Route the canonical formula editor's deferred errors to its section."""
        if section not in self.sections:
            raise ValueError('Register the owning section before its fields.')
        router = self
        class Status:
            def __init__(self): self.message = ''
            def text(self): return self.message
            def setText(self, text):
                self.message = text
                if not text:self.hide()
            def setError(self, text):
                self.message = text
                self.show()
            def show(self):
                if self.message:router._field_messages[section, field] = self.message
                router._render()
            def hide(self):
                router._field_messages.pop((section, field), None)
                router._render()
        return Status()


class CompletionButtons(QtWidgets.QWidget):
    """Place at the bottom. No implicit Enter/default-button commit."""
    def __init__(self, parent=None):
        super().__init__(parent)
        row = QtWidgets.QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        self.done = QtWidgets.QPushButton('Done')
        self.apply = QtWidgets.QPushButton('Apply')
        self.cancel = QtWidgets.QPushButton('Cancel')
        for button in (self.done, self.apply, self.cancel):
            button.setAutoDefault(False)
            button.setDefault(False)
            button.setAccessibleName(button.text())
            row.addWidget(button)
        self._controller = None
        self.set_state(valid=False, pending=True)

    def bind(self, controller):
        if self._controller is not None:
            raise RuntimeError('Completion buttons are already bound.')
        self._controller = controller
        self.done.clicked.connect(controller.done)
        self.apply.clicked.connect(controller.apply)
        self.cancel.clicked.connect(controller.cancel)

    def set_state(self, *, valid, pending, busy=False, closed=False):
        enabled = not busy and not closed
        self.apply.setEnabled(enabled and pending and valid)
        self.done.setEnabled(enabled and (not pending or valid))
        self.cancel.setEnabled(enabled)


class GeometryField(QtWidgets.QWidget):
    """List/single picker UI; the operation supplies eligibility and pick routing.

    All mutations pass through this widget or its owned collector. When replacing
    collector state directly, call refresh(). Highlight lifetime belongs to the
    preview/input layer, not keyboard focus or selected rows in this widget.
    """
    activated = QtCore.Signal()
    changed = QtCore.Signal()

    def __init__(self, title, collector, *, describe=str, parent=None):
        super().__init__(parent)
        self.collector = collector
        self.describe = describe
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QtWidgets.QLabel(title))
        if collector.multiple:
            self.field = SelectionList()
            self.field.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
            self.field.viewport().installEventFilter(self)
        else:
            self.field = QtWidgets.QLineEdit()
            self.field.setReadOnly(True)
        self.field.setAccessibleName(title)
        self.field.installEventFilter(self)
        layout.addWidget(self.field)
        row = QtWidgets.QHBoxLayout()
        self.remove_button = QtWidgets.QPushButton('Remove')
        self.clear_button = QtWidgets.QPushButton('Clear')
        for button in (self.remove_button, self.clear_button):
            button.setAutoDefault(False)
            row.addWidget(button)
        self.remove_button.setVisible(collector.multiple)
        layout.addLayout(row)
        self.remove_button.clicked.connect(self.remove_selected)
        self.clear_button.clicked.connect(self.clear)
        self.setFocusProxy(self.field)
        self.refresh()

    def accept_pick(self, reference, *, remove=None):
        before = self.collector.references
        self.collector.pick(reference, remove=removing() if remove is None else remove)
        self.refresh()
        if before != self.collector.references:
            self.changed.emit()

    def refresh(self):
        if self.collector.multiple:
            self.field.clear()
            for reference in self.collector.references:
                self.field.addItem(self.describe(reference))
        else:
            refs = self.collector.references
            self.field.setText(self.describe(refs[0]) if refs else '')
        self.clear_button.setEnabled(bool(self.collector.references))

    def remove_selected(self):
        if self.collector.multiple:
            self.collector.remove(self.field.row(item) for item in self.field.selectedItems())
            self.refresh()
            self.changed.emit()

    def clear(self):
        self.collector.clear()
        self.refresh()
        self.changed.emit()

    def eventFilter(self, obj, event):
        if event.type() in (QtCore.QEvent.FocusIn, QtCore.QEvent.MouseButtonPress):
            self.activated.emit()
        if event.type() in (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress) and event.key() == QtCore.Qt.Key_Delete:
            if event.type() == QtCore.QEvent.KeyPress:
                self.remove_selected() if self.collector.multiple else self.clear()
            event.accept()
            return True
        return super().eventFilter(obj, event)


class FormulaEditor(ExistingFormulaEditor):
    """Keep canonical formula tools; shared validation owns button availability."""
    validityChanged = QtCore.Signal(bool)

    def enable_actions(self):
        self.validityChanged.emit(self.valid)


class DimensionFields:
    """Explicit field registry for units, context and section-aware validation."""
    def __init__(self, doc, owner=None, target=None):
        self.context = (str(doc.Uid), owner.Name if owner else None,
                        target.Name if target else None, doc.Name)
        self.entries = {}

    def add(self, key, field, editor, *, section, errors=None):
        if key in self.entries:
            raise ValueError('Use a unique dimension property key.')
        self.entries[key] = field, editor, section
        editor.variable_context = self.context
        if errors is not None:
            errors.register_field(section, key, editor.formula)
            editor.status.hide()
            editor.errors.status = errors.field_status(section, key)
        editor.reload()

    def issues(self):
        return tuple(Issue(getattr(field, '_formula_error', None) or 'Correct the dimension expression.', section, key)
                     for key, (field, editor, section) in self.entries.items() if not editor.valid)

    def flush(self):
        issues = []
        for key, (field, editor, section) in self.entries.items():
            if not editor.commit():
                issues.append(Issue(getattr(field, '_formula_error', None) or 'Correct the dimension expression.', section, key))
        if issues:
            raise ValidationFailure(*issues)

    def metadata(self):
        from ..quantity_fields import units
        return units({key: entry[0] for key, entry in self.entries.items()})

    def restore(self, feature):
        from ..quantity_fields import restore
        restore(feature, {key: entry[0] for key, entry in self.entries.items()})


def dimension(layout, title, *, value=0., unit='mm', minimum=-100000., maximum=100000.):
    """Use the canonical formula/measure/variable editor, never a second parser.

    Returns (QuantityNumber, FormulaEditor). Task adapters pin expression context,
    restore/export existing quantity metadata, and validate/flush before Apply.
    """
    holder = QtWidgets.QWidget()
    row = QtWidgets.QHBoxLayout(holder)
    row.setContentsMargins(0, 0, 0, 0)
    label = QtWidgets.QLabel(title)
    row.addWidget(label)
    field = QuantityNumber(holder)
    field.setRange(minimum, maximum)
    field.setSuffix(unit)
    field.setValue(value)
    field.setAccessibleName(title)
    field.setProperty('PlusPreferenceDecimals', True)
    editor = FormulaEditor(field)
    row.addWidget(editor, 1)
    label.setBuddy(editor)
    layout.addWidget(holder)
    return field, editor


class PreviewScheduler(QtCore.QObject):
    """Coalesce geometry changes; display-only updates bypass this evaluator."""
    def __init__(self, callback, parent=None, delay=60):
        super().__init__(parent)
        self.callback = callback
        self.closed = False
        self.timer = QtCore.QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(delay)
        self.timer.timeout.connect(self._run)

    def request(self):
        if not self.closed:
            self.timer.start()

    def flush(self):
        if not self.closed:
            self.timer.stop()
            self._run()

    def _run(self):
        if not self.closed:
            self.callback()

    def close(self):
        self.closed = True
        self.timer.stop()
