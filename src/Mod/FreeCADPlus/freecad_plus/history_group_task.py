# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shared Tasks panel for creating and editing History groups."""
import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore, QtGui, QtWidgets
from shiboken6 import isValid

from . import diagnostics, document, history_groups, measurements, panel, reference_image
from .task_panel.controls import CompletionButtons, GeometryField, Section, SectionErrors
from .task_panel.lifecycle import Issue, TaskController
from .task_panel.references import ReferenceCollector
from .task_status import TaskStatus


class BlockedRow(QtWidgets.QStyledItemDelegate):
    def __init__(self, parent):
        super().__init__(parent)
        self.blocked_style = QtWidgets.QStyleFactory.create('Fusion')
        self.blocked_style.setParent(self)

    def paint(self, painter, option, index):
        if not index.data(QtCore.Qt.AccessibleDescriptionRole):
            return super().paint(painter, option, index)
        row = QtWidgets.QStyleOptionViewItem(option)
        self.initStyleOption(row, index)
        row.text += '  ·  Blocked'
        row.palette.setColor(QtGui.QPalette.Highlight, QtGui.QColor('#542b31'))
        row.palette.setColor(QtGui.QPalette.HighlightedText, QtGui.QColor('#ffd0d0'))
        row.palette.setColor(QtGui.QPalette.Text, QtGui.QColor('#ffd0d0'))
        # The application skin overrides selected list colors. Use Qt's base
        # item renderer for the warning row so focus cannot hide its status.
        self.blocked_style.drawControl(QtWidgets.QStyle.CE_ItemViewItem, row, painter)


class Task:
    def __init__(self, dock, owner, items, selected, group=None):
        self.dock, self.binding = dock, dock._binding
        self.owner_ref = panel.identity(owner)
        self.group = group
        self.items = {panel.identity(obj): (obj.Label, obj.ViewObject.Icon) for obj in items}
        self.blockers = {}
        self.form = QtWidgets.QWidget()
        self.form.setWindowTitle('Group History Items' if group is None else 'Edit History Group')
        self.form.setObjectName('PlusHistoryGroupTask')
        layout = QtWidgets.QVBoxLayout(self.form)
        if group is not None:
            name = group[0]
        else:
            name = 'Reference images' if selected and all(
                reference_image.is_image(obj) for obj in selected) else 'History group'
        self.name = QtWidgets.QLineEdit(name)
        self.name.setAccessibleName('Group name')
        self.name.setMaxLength(64)
        fields = QtWidgets.QFormLayout()
        fields.addRow('Group name', self.name)
        layout.addLayout(fields)
        instructions = QtWidgets.QLabel(
            'Pick one item or a consecutive set in History. The group keeps their feature order.')
        instructions.setWordWrap(True)
        layout.addWidget(instructions)
        section = Section('Items in history order')
        collector = ReferenceCollector(key=lambda ref: ref)
        collector.replace(ref for ref in self.items if panel.lookup(ref) in selected)
        self.picker = GeometryField('Items in history order', collector, fit_contents=True,
                                    describe=lambda ref: self.items[ref][0])
        self.picker.layout().itemAt(0).widget().hide()
        self.list = self.picker.field
        self.list.setItemDelegate(BlockedRow(self.list))
        section.body.addWidget(self.picker)
        layout.addWidget(section)
        status = TaskStatus()
        layout.addWidget(status)
        self.errors = SectionErrors(status, operation=self)
        self.controller = TaskController(self, report=self.report, changed=self.action_state)
        self.completion = CompletionButtons()
        self.completion.apply.hide()
        action = 'Create Group' if group is None else 'Save Group'
        self.completion.done.setText(action)
        self.completion.done.setAccessibleName(action)
        self.completion.bind(self.controller)
        layout.addWidget(self.completion)
        layout.addStretch()
        self.name.textChanged.connect(self.update)
        self.picker.changed.connect(self.update)
        self.update()

    def getStandardButtons(self):
        return 0

    def accept(self):
        return self.controller.done()

    def reject(self):
        return self.controller.cancel()

    def owner(self):
        if self.dock._closed or self.dock._current() != self.binding:
            raise ValueError('The active view changed. Reopen Group History Items.')
        owner = panel.lookup(self.owner_ref)
        if self.dock._context(*self.binding)[0] != owner:
            raise ValueError('The edited component changed. Reopen Group History Items.')
        if owner.Document.HasPendingTransaction or App.getActiveTransaction():
            raise ValueError('Finish the current operation before grouping History.')
        return owner

    def selected(self):
        return [panel.lookup(ref) for ref in self.picker.collector.references]

    def pick(self, refs):
        collector = self.picker.collector
        chosen = set(collector.references).union(refs)
        ordered = tuple(ref for ref in self.items if ref in chosen)
        if (ordered == collector.references or self.controller.busy or self.controller.closed
                or self.dock._current() != self.binding):
            return
        collector.replace(ordered)
        self.picker.refresh()
        self.update()

    def validate(self):
        self.blockers = {}
        owner = self.owner()
        ordered = document.history_rows(owner.Document, owner)
        blockers = history_groups.validate(owner, ordered, self.selected(), self.group)
        self.blockers = {panel.identity(obj): message for obj, message in blockers.items() if obj is not None}
        issues = [Issue(message, pending=obj is None) for obj, message in blockers.items()]
        if not self.name.text().strip():
            issues.append(Issue('Enter a group name.', pending=True))
        return tuple(issues)

    def report(self, issues):
        blocker = QtCore.QSignalBlocker(self.list)
        for index, ref in enumerate(self.picker.collector.references):
            row = self.list.item(index)
            message = self.blockers.get(ref)
            row.setIcon(self.items[ref][1])
            row.setBackground(QtGui.QBrush(QtGui.QColor('#542b31')) if message else QtGui.QBrush())
            row.setForeground(QtGui.QBrush(QtGui.QColor('#ffd0d0')) if message else QtGui.QBrush())
            row.setToolTip(message or row.text())
            row.setData(QtCore.Qt.AccessibleDescriptionRole, message or '')
        del blocker
        self.list.resize_rows()
        self.errors.present(issues)

    def update(self, *args):
        self.controller.validate()
        self.action_state()

    def action_state(self):
        if self.controller.closed or not isValid(self.completion.done):
            return
        self.completion.set_state(valid=not any(i.blocking for i in self.controller.issues),
                                  pending=True, busy=self.controller.busy, closed=self.controller.closed)

    def has_pending(self):
        return True

    def flush(self):
        pass

    def commit(self):
        history_groups.write(self.owner(), self.name.text(), self.selected(), self.group)
        return True

    def reset_after_apply(self):
        pass

    def discard_pending(self):
        pass

    def close(self):
        self.detach()
        Gui.Control.closeDialog()
        self.dock.schedule()

    def detach(self, *args):
        if self.dock._history_group_task is self:
            self.dock._history_group_task = None


def show(dock, *, rows=None, group=None):
    dock._clipboard_guard()
    if Gui.Control.activeDialog():
        raise ValueError('Finish the current task before grouping History.')
    if dock._binding is None or dock._current() != dock._binding:
        raise ValueError('Select the active component again before grouping History.')
    owner, _ = dock._context(*dock._binding)
    if owner is None:
        raise ValueError('Edit a component before grouping History.')
    ordered = document.history_rows(owner.Document, owner)
    if group is None:
        items = history_groups.candidates(owner, ordered)
        if not items:
            raise ValueError('This component has no ungrouped History items.')
        if rows is None:
            rows = [item.data(0, panel._ROLE) for item in dock.trees[2].selectedItems()]
        selected = {panel.lookup(row.ref) for row in rows if row.kind == 'history'}.intersection(items)
    else:
        if group not in history_groups.groups(owner, ordered):
            raise ValueError('The History group changed. Reopen Edit Group.')
        items = tuple(obj for obj in ordered if not measurements.is_measurement(obj))
        selected = group[1]
    task = Task(dock, owner, items, selected, group)
    task.form.destroyed.connect(task.detach)
    diagnostics.breadcrumb('Open ' + task.form.windowTitle(), task)
    Gui.Control.showDialog(task)
    dock._history_group_task = task
    task.list.fit_in_task(task.form)
