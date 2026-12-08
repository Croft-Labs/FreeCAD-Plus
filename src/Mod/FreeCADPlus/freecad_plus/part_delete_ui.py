# SPDX-License-Identifier: LGPL-2.1-or-later
"""Reviewed Parts deletion; Cancel is default and acceptance revalidates scope."""
from PySide6 import QtCore, QtWidgets
from . import part_delete, panel
from .task_panel.controls import TaskStatus


class DeleteDialog(QtWidgets.QDialog):
    def __init__(self, dock, row):
        super().__init__(dock)
        self.dock = dock
        self.plan = part_delete.plan(dock, row)
        definition = panel.lookup(self.plan.definition)
        self.setWindowTitle('Delete part')
        self.resize(620, 355)
        layout = QtWidgets.QVBoxLayout(self)
        layout.setSpacing(12)
        def note(text, bold=False):
            label = QtWidgets.QLabel(text)
            label.setTextFormat(QtCore.Qt.PlainText)
            label.setWordWrap(True)
            font = label.font(); font.setBold(bold); label.setFont(font)
            layout.addWidget(label)
        note('Delete ' + definition.Label + '?', True)
        total = len(self.plan.instances)
        note('This removes the part, its geometry and history, and the following '
             + ('instance' if total == 1 else 'instances') + ' from this file:')
        table = QtWidgets.QTreeWidget()
        table.setHeaderLabels(['Assembly', 'Instance to delete'])
        table.setRootIsDecorated(False)
        table.header().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        table.setMaximumHeight(86)
        counts = {}
        for ref in self.plan.instances:
            link = panel.lookup(ref)
            owner = next(o for o in link.InList if o.TypeId == 'App::Part' and link in o.Group)
            counts[owner] = counts.get(owner, 0) + 1
            item = QtWidgets.QTreeWidgetItem(table, [owner.Label,
                definition.Label + ' — instance ' + str(counts[owner])])
            item.setToolTip(1, link.Name)
        layout.addWidget(table)
        note(str(total) + (' instance will' if total == 1 else ' instances will')
             + ' be removed. Other parts and their placements stay unchanged.')
        note('Undo restores the part, its geometry and ' + ('the instance.' if total == 1 else 'the instances.'))
        self.status = TaskStatus()
        layout.addWidget(self.status)
        if self.plan.blocked:
            self.status.setError('\n'.join(self.plan.blocked))
        else:
            self.status.hide()
        layout.addStretch()
        buttons = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Cancel)
        self.delete = buttons.addButton('Delete part', QtWidgets.QDialogButtonBox.AcceptRole)
        self.delete.setAutoDefault(False)
        self.delete.setEnabled(not self.plan.blocked)
        cancel = buttons.button(QtWidgets.QDialogButtonBox.Cancel)
        cancel.setDefault(True); cancel.setFocus()
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)

    def accept(self):
        if not self.delete.isEnabled():
            return
        try:
            part_delete.delete(self.dock, self.plan)
        except (ValueError, RuntimeError, ReferenceError) as error:
            self.status.setError(str(error)); self.status.show()
            return
        super().accept()


def open_dialog(dock, row):
    dialog = DeleteDialog(dock, row)
    try:
        return dialog.exec()
    finally:
        dialog.deleteLater()
