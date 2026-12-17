# SPDX-License-Identifier: LGPL-2.1-or-later
"""Defer typed numeric input; native spin steps publish immediately.

Native unit-aware InputField/QuantitySpinBox implement the same rule in C++.
Keep text editing and validation native; defer only the public value notification.
"""
from PySide6 import QtCore, QtGui, QtWidgets

_filter = None


class EditorCaption(QtCore.QObject):
    """Route a click on an explicitly bound label to its visible editor."""
    def __init__(self, label, editor):
        super().__init__(label)
        label.setBuddy(editor)
        label.setCursor(QtCore.Qt.IBeamCursor)
        label.installEventFilter(self)

    def eventFilter(self, label, event):
        if (event.type() == QtCore.QEvent.MouseButtonPress
                and event.button() == QtCore.Qt.LeftButton):
            editor = label.buddy()
            if editor and editor.isEnabled() and editor.isVisible() and not editor.isReadOnly():
                editor.setFocus(QtCore.Qt.MouseFocusReason)
                if editor.hasFocus():
                    editor.selectAll()
                return True
        return False


def _on_view_quantity(widget):
    """Identify the transient dimension editors in the 3D view, outside task panels."""
    if (not widget.inherits('Gui::QuantitySpinBox')
            or widget.focusPolicy() != QtCore.Qt.ClickFocus
            or widget.buttonSymbols() != QtWidgets.QAbstractSpinBox.NoButtons):
        return False
    parent = widget.parentWidget()
    while parent is not None:
        if parent.inherits('Gui::View3DInventor'):
            return True
        parent = parent.parentWidget()
    return False


class NumericCommitFilter(QtCore.QObject):
    def eventFilter(self, widget, event):
        ordinary = isinstance(widget, (QtWidgets.QSpinBox, QtWidgets.QDoubleSpinBox))
        numeric = ordinary or (isinstance(widget, QtWidgets.QWidget) and
                               (widget.inherits('Gui::QuantitySpinBox') or widget.inherits('Gui::InputField')))
        if not numeric:
            return False
        if (event.type() == QtCore.QEvent.KeyPress
                and event.key() in (QtCore.Qt.Key_Tab, QtCore.Qt.Key_Return, QtCore.Qt.Key_Enter)
                and _on_view_quantity(widget)):
            # QuantitySpinBox defers typed values until focus leaves. Publish the
            # pending edit before EditableDatumLabel decides whether to lock it.
            # An inserted/pasted draft can be edited before Sketcher has seen
            # a digit key. Its native Tab path would cycle without locking.
            if event.isAutoRepeat():
                return True
            if widget.property('presentationEdited') and widget.hasFocus():
                if not widget.hasAcceptableInput():
                    return True
                widget.clearFocus()
                if not widget.isVisible():
                    return True
                widget.setProperty('presentationEdited', False)
                widget.setFocus()
                if event.key() == QtCore.Qt.Key_Tab and not event.modifiers():
                    QtCore.QCoreApplication.sendEvent(widget, QtGui.QKeyEvent(
                        QtCore.QEvent.KeyPress, QtCore.Qt.Key_Return, QtCore.Qt.NoModifier))
                    return True
            return False
        if isinstance(widget, QtWidgets.QDoubleSpinBox) and event.type() in (QtCore.QEvent.Polish, QtCore.QEvent.FocusIn):
            if widget.decimals() < 6:
                widget.setDecimals(6)
        if event.type() == QtCore.QEvent.KeyPress and event.key() in (QtCore.Qt.Key_Return, QtCore.Qt.Key_Enter):
            controller=getattr(widget,'_formula_controller',None)
            if controller and controller.property_cell:
                if widget.property('acceptableInput') is False:return True
                widget.clearFocus()
                if controller.commit():controller.close_cell()
                return True
            dialog = widget.window()
            if widget.objectName()=='PlusSketchValue' and isinstance(dialog,QtWidgets.QDialog):
                if event.isAutoRepeat() or not widget.hasAcceptableInput():return True
                button=dialog.findChild(QtWidgets.QPushButton,'PlusSketchAccept')
                if button and button.isEnabled():widget.interpretText();button.click()
                return True
            if (isinstance(dialog, QtWidgets.QDialog)
                    and dialog.objectName() in ('SketcherGui__InsertDatum', 'SketcherGui::InsertDatum')
                    and widget.objectName() == 'labelEdit'):
                # Validate before blur: native focus-out restores the last valid
                # value for invalid text, which must not silently accept it.
                if event.isAutoRepeat() or not widget.property('acceptableInput'):
                    return True
                box = dialog.findChild(QtWidgets.QDialogButtonBox, 'buttonBox')
                button = box.button(QtWidgets.QDialogButtonBox.Ok) if box else None
                if button and button.isVisible() and button.isEnabled():
                    widget.focusNextChild()  # Publish the native pending quantity first.
                    button.click()          # Retain native validation and transaction handling.
                return True
            widget.focusNextChild()
            return True
        if not ordinary:
            return False
        if event.type() == QtCore.QEvent.FocusIn:
            # Qt already distinguishes text editing from explicit spin steps.
            # Blocking all signals here also blocked arrow clicks and autorepeat.
            widget.setKeyboardTracking(False)
        return False


def install():
    global _filter
    if _filter is None:
        app = QtWidgets.QApplication.instance()
        _filter = NumericCommitFilter(app)
        app.installEventFilter(_filter)
