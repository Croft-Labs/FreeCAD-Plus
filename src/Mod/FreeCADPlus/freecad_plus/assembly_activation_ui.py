# SPDX-License-Identifier: LGPL-2.1-or-later
"""Explain the active-assembly change before activating an unrelated part."""
from PySide6 import QtCore, QtWidgets


class ActivationNotice(QtWidgets.QMessageBox):
    # QMessageBox treats its sole OK button as an escape action by default.
    # Closing this pre-activation notice must instead leave both contexts intact.
    def closeEvent(self, event):
        QtWidgets.QDialog.reject(self)
        event.accept()

    def keyPressEvent(self, event):
        if event.key() == QtCore.Qt.Key_Escape:
            QtWidgets.QDialog.reject(self)
        else:
            super().keyPressEvent(event)


def notice(parent, part_name, assembly_name):
    dialog = ActivationNotice(parent)
    dialog.setWindowTitle('Active assembly will change')
    dialog.setIcon(QtWidgets.QMessageBox.Warning)
    dialog.setTextFormat(QtCore.Qt.PlainText)
    dialog.setText(f'"{part_name}" is not in "{assembly_name}" or any of its subassemblies.')
    dialog.setInformativeText(
        f'To make "{part_name}" the active part, FreeCAD Plus will also make it '
        'the active assembly.')
    checkbox = QtWidgets.QCheckBox("Don't show me this again", dialog)
    checkbox.setChecked(True)
    dialog.setCheckBox(checkbox)
    dialog.setStandardButtons(QtWidgets.QMessageBox.Ok)
    dialog.setDefaultButton(QtWidgets.QMessageBox.Ok)
    return dialog
