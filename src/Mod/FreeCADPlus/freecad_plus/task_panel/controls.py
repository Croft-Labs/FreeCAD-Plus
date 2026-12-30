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
from ..numeric_fields import EditorCaption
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
            self.status.displayError('\n'.join(messages))
            self.status.show()
        else:
            self.status.setText('')
            self.status.hide()


class SectionErrors:
    """Unknown/multi-section failures go to the task-level status, never vanish."""
    def __init__(self, fallback, *, operation=None):
        self.fallback = fallback
        self.operation = operation
        self._active = set()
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
        self._render(focus=focus, submitted=True)

    def _render(self, *, focus=False, submitted=False):
        issues = self._operation_issues + tuple(
            Issue(message, section, field) for (section, field), message in self._field_messages.items())
        # A legacy picker can report the exception before forwarding its text
        # to a section. Keep that traceback, without logging the mirror again.
        active = set()
        for issue in issues:
            key = (issue.section, issue.field, issue.message, issue.pending)
            attempt = submitted and issue.action
            if key not in active and (attempt or (
                    key not in self._active and issue.message != self.fallback.reported_error)):
                from .. import diagnostics
                diagnostics.task_issue(issue, self.operation)
            active.add(key)
        self._active = active
        for key, section in self.sections.items():
            section.set_issues(issue for issue in issues if issue.section == key)
        messages = list(dict.fromkeys(issue.message for issue in issues
                                      if issue.section not in self.sections))
        if messages:
            self.fallback.displayError('\n'.join(messages))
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


class _TaskScrollArea(QtWidgets.QScrollArea):
    """Use the body's natural height when it fits and scroll when it doesn't."""

    def __init__(self, body):
        super().__init__()
        self.setObjectName('PlusTaskBodyScrollArea')
        self.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        self.setSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Maximum)
        self.setFocusPolicy(QtCore.Qt.NoFocus)
        self.setWidget(body)
        body.installEventFilter(self)

    def sizeHint(self):
        return self.widget().sizeHint()

    def eventFilter(self, watched, event):
        if watched is self.widget() and event.type() == QtCore.QEvent.LayoutRequest:
            self.updateGeometry()
        return super().eventFilter(watched, event)


def add_task_footer(form, actions):
    """Keep existing action widgets outside their form's scrolling body."""
    fields = form.layout()
    margins, spacing = fields.contentsMargins(), fields.spacing()
    body = QtWidgets.QWidget()
    body.setLayout(fields)
    fields.setContentsMargins(0, 0, 0, 0)
    # A native adapter may have constrained the old top-level form to its
    # content height. The constraint now belongs to the scroll area's body.
    form.setMinimumHeight(0)
    layout = QtWidgets.QVBoxLayout(form)
    layout.setContentsMargins(margins)
    layout.setSpacing(spacing)
    layout.addWidget(_TaskScrollArea(body))
    layout.addWidget(actions)
    layout.addStretch()


class CompletionButtons(QtWidgets.QWidget):
    """Bottom actions and keyboard navigation scoped to their owning task form."""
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
        self._keyboard_busy = False
        self.set_state(valid=False, pending=True)
        # Application filtering runs before formula/item delegates consume keys.
        # QObject destruction automatically removes this filter. No shortcuts are
        # registered on the main window, viewport, or unrelated native dialogs.
        QtWidgets.QApplication.instance().installEventFilter(self)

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

    @staticmethod
    def _control(widget, form):
        """Treat native compound controls as one stop, not their child editors."""
        parent = widget.parentWidget()
        while parent is not None and parent is not form:
            if isinstance(parent, (QtWidgets.QAbstractSpinBox, QtWidgets.QComboBox,
                                   QtWidgets.QAbstractItemView)):
                return parent
            parent = parent.parentWidget()
        return widget.focusProxy() or widget

    def _tab(self, form, focus, backwards):
        controls = []
        for widget in form.findChildren(QtWidgets.QWidget):
            widget = self._control(widget, form)
            if (widget in controls or widget.window() is not form.window()
                    or not widget.isVisibleTo(form) or not widget.isEnabled()
                    or not widget.focusPolicy() & QtCore.Qt.TabFocus):
                continue
            controls.append(widget)
        # Keep footer actions after the fields even when some fields are
        # currently below the scrolling viewport.
        controls.sort(key=lambda w: (self.isAncestorOf(w),
                                     w.mapTo(form, QtCore.QPoint()).y(),
                                     w.mapTo(form, QtCore.QPoint()).x()))
        if not controls:
            return False
        focus = self._control(focus, form)
        index = controls.index(focus) if focus in controls else (0 if backwards else -1)
        target = controls[(index + (-1 if backwards else 1)) % len(controls)]
        target.setFocus(QtCore.Qt.BacktabFocusReason if backwards else QtCore.Qt.TabFocusReason)
        parent = target.parentWidget()
        while parent is not None:
            if isinstance(parent, QtWidgets.QScrollArea):
                parent.ensureWidgetVisible(target)
                break
            parent = parent.parentWidget()
        return True

    def eventFilter(self, obj, event):
        if event.type() not in (QtCore.QEvent.KeyPress, QtCore.QEvent.ShortcutOverride):
            return False
        form = self.parentWidget()
        focus = QtWidgets.QApplication.focusWidget()
        if (form is None or focus is None or obj is not focus or not self.isVisible()
                or not (focus is form or form.isAncestorOf(focus))
                or focus.window() is not form.window()
                or (self._controller is not None and self._controller.closed)):
            return False
        # A popup's Return/Tab completes its choice; it must not finish its host.
        if QtWidgets.QApplication.activePopupWidget() is not None:
            return False
        modal = QtWidgets.QApplication.activeModalWidget()
        if modal is not None and modal is not form.window():
            return False
        completer = getattr(focus, 'completer', None)
        if completer is not None:
            completer = completer() if callable(completer) else completer
            if completer is not None and completer.popup().isVisible():
                return False
        key, modifiers = event.key(), event.modifiers()
        if modifiers & (QtCore.Qt.ControlModifier | QtCore.Qt.AltModifier | QtCore.Qt.MetaModifier):
            return False
        tab = key in (QtCore.Qt.Key_Tab, QtCore.Qt.Key_Backtab)
        enter = key in (QtCore.Qt.Key_Return, QtCore.Qt.Key_Enter) and not modifiers & QtCore.Qt.ShiftModifier
        if not (tab or enter):
            return False
        if event.type() == QtCore.QEvent.ShortcutOverride:
            event.accept()
            return True
        if tab:
            return self._tab(form, focus, key == QtCore.Qt.Key_Backtab or bool(modifiers & QtCore.Qt.ShiftModifier))
        if self._keyboard_busy or event.isAutoRepeat():
            return True
        self._keyboard_busy = True
        try:
            # Validate the draft without emitting editingFinished before Done:
            # that signal can invalidate a preview and disable the button while
            # its refresh is queued. The existing Done path owns flushing/save.
            editor = focus
            while editor is not None and editor is not form:
                if isinstance(editor, ExistingFormulaEditor):
                    try:
                        editor.prepare()
                    except Exception:
                        editor.commit()  # Existing confirmed-error presentation.
                        return True
                    break
                editor = editor.parentWidget()
            if isinstance(focus, QtWidgets.QLineEdit) and not focus.hasAcceptableInput():
                return True
            control = self._control(focus, form)
            if isinstance(control, QtWidgets.QAbstractSpinBox):
                control.interpretText()
            if self.done.isEnabled():
                # Click the actual button, including specialized Use measurement
                # and native Done adapters, instead of bypassing their handlers.
                self.done.click()
        finally:
            self._keyboard_busy = False
        return True


class GeometryField(QtWidgets.QWidget):
    """List/single picker UI; the operation supplies eligibility and pick routing.

    All mutations pass through this widget or its owned collector. When replacing
    collector state directly, call refresh(). Highlight lifetime belongs to the
    preview/input layer, not keyboard focus or selected rows in this widget.
    """
    activated = QtCore.Signal()
    changed = QtCore.Signal()

    def __init__(self, title, collector, *, describe=str, parent=None, fit_contents=False):
        super().__init__(parent)
        self.collector = collector
        self.describe = describe
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QtWidgets.QLabel(title))
        if collector.multiple:
            self.field = SelectionList(fit_contents=fit_contents)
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
        self.set_clear_enabled(bool(self.collector.references))

    def set_clear_enabled(self, enabled):
        # Disabling a focused Clear button advances Qt focus to the next
        # control, which can redirect the next viewport pick to another field.
        if not enabled and self.clear_button.hasFocus():
            self.field.setFocus()
        self.clear_button.setEnabled(enabled)

    def remove_selected(self):
        if self.collector.multiple:
            if self.remove_button.hasFocus():
                self.field.setFocus()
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
    EditorCaption(label, editor.formula)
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
