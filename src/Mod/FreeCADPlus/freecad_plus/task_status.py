# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shared prominent inline errors, with bounded reveal and ordinary status recovery."""
from PySide6 import QtCore, QtWidgets


class DimensionError(QtCore.QObject):
    """Keep draft validation active, but reveal its message on blur or confirmation."""
    def __init__(self, field, status, resize):
        super().__init__(field)
        self.field=field;self.status=status;self.resize=resize;self.pending=None
        field.installEventFilter(self)
        self.popup=field.completer.popup()
        self.popup.installEventFilter(self)

    def editing(self):
        return self.field.hasFocus() or self.popup.isVisible()

    def clear(self):
        self.pending=None;self.status.setText('');self.status.hide()

    def setError(self, text, *, confirmed=False):
        self.pending=text
        if not confirmed and self.editing():self.status.hide()
        else:self.status.setError(text);self.status.show()
        self.resize()

    def reveal(self):
        try:
            if self.pending is not None and not self.editing():self.setError(self.pending)
        except RuntimeError:pass  # The editor can close before the queued blur.

    def eventFilter(self, obj, event):
        if obj==self.field and event.type()==QtCore.QEvent.FocusIn and self.pending is not None:
            self.status.hide();self.resize()
        if (obj==self.field and event.type()==QtCore.QEvent.FocusOut
                or obj==self.popup and event.type()==QtCore.QEvent.Hide):
            QtCore.QTimer.singleShot(0,self.reveal)
        return False


class TaskStatus(QtWidgets.QLabel):
    def __init__(self, text=''):
        super().__init__(text)
        self.setWordWrap(True)
        self.setTextFormat(QtCore.Qt.PlainText)
        self.error=False
        self.reported_error=None

    def setText(self, text):
        self.error=False
        self.reported_error=None
        self.setStyleSheet('')
        super().setText(text)

    def setError(self, text):
        from . import diagnostics
        diagnostics.report(text, event='plus_task_error')
        self.displayError(text)
        self.reported_error=text

    def displayError(self, text):
        """Render an error that the submitting task already recorded."""
        self.reported_error=None
        reveal=not self.error or self.text()!=text
        self.error=True
        self.setStyleSheet('QLabel { border: 2px solid #bd780b; border-radius: 3px; '
                          'background: #fff3d6; color: #875300; padding: 8px; font-weight: 600; }')
        super().setText(text)
        if reveal:QtCore.QTimer.singleShot(50,self.revealError)

    def revealError(self, settle=True):
        try:
            if not self.error or not self.isVisible():return
            parent=self.parentWidget()
            while parent is not None:
                if isinstance(parent,QtWidgets.QScrollArea):
                    viewport=parent.viewport()
                    top=self.mapTo(viewport,QtCore.QPoint()).y()
                    bottom=top+self.height()
                    # For an unusually long message, reveal its beginning so
                    # the user can read downward through the remaining text.
                    if self.height()>viewport.height()-24:
                        delta=top-12
                    else:
                        delta=bottom+12-viewport.height() if bottom+12>viewport.height() else min(0,top-12)
                    bar=parent.verticalScrollBar()
                    bar.setValue(bar.value()+delta)
                    # Native task groups can resize once more after scrolling.
                    if settle:QtCore.QTimer.singleShot(50,lambda:self.revealError(False))
                    return
                parent=parent.parentWidget()
        except RuntimeError:
            pass  # Task was closed before the queued UI update.
