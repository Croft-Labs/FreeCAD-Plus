# SPDX-License-Identifier: LGPL-2.1-or-later
"""Naming-only popup for an independent editable part copy."""
from PySide6 import QtWidgets,QtCore
from . import naming, part_copy


class CopyPartDialog(QtWidgets.QDialog):
    def __init__(self, host, source, guard, parent=None):
        super().__init__(parent)
        self.host=host;self.source=source;self.guard=guard;self.copied=None
        self.setWindowTitle('Copy part');self.setMinimumWidth(380)
        root=QtWidgets.QVBoxLayout(self)
        self.source_label=QtWidgets.QLabel('Copying: '+source.Label)
        self.source_label.setTextFormat(QtCore.Qt.PlainText);self.source_label.setWordWrap(True)
        root.addWidget(self.source_label)
        root.addWidget(QtWidgets.QLabel('New part name'))
        self.name=QtWidgets.QLineEdit(part_copy.default_name(host,source));root.addWidget(self.name)
        from .task_status import TaskStatus
        self.status=TaskStatus();self.status.hide();root.addWidget(self.status)
        self.buttons=QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Cancel)
        self.create=self.buttons.addButton('Create copy',QtWidgets.QDialogButtonBox.AcceptRole)
        self.create.setDefault(True)
        self.buttons.accepted.connect(self.accept);self.buttons.rejected.connect(self.reject)
        root.addWidget(self.buttons)
        self.name.textChanged.connect(self.sync);self.sync();self.name.selectAll();self.name.setFocus()

    def sync(self):
        try:naming.check_name(self.host,self.name.text().strip())
        except (ValueError,RuntimeError,ReferenceError) as error:
            self.create.setEnabled(False);self.status.setError(str(error));self.status.show()
        else:self.create.setEnabled(True);self.status.hide()

    def accept(self):
        try:
            self.guard()
            self.copied=part_copy.copy(self.host,self.source,self.name.text())
        except (ValueError,RuntimeError,ReferenceError) as error:
            self.status.setError(str(error));self.status.show();return
        super().accept()
