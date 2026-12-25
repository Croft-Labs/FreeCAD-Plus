# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native profile collector with five complete rows at any current font/DPI."""
from contextlib import contextmanager
from PySide6 import QtCore, QtWidgets


# Shared with native TaskDressUpParameters. An override carries the original
# gesture across delayed chain expansion even after the user releases Shift.
_INTENT = 'FreeCADPlusSelectionRemove'


def reference_key(ref):
    """Compare native mapped and ordinary element names without dropping saved maps."""
    import Part
    obj, sub = ref
    return obj, Part.splitSubname(sub)[2]


def removing():
    app = QtWidgets.QApplication.instance()
    value = app.property(_INTENT)
    return bool(QtWidgets.QApplication.keyboardModifiers() & QtCore.Qt.ShiftModifier) if value is None else bool(value)


@contextmanager
def pick_intent(remove):
    app = QtWidgets.QApplication.instance()
    previous = app.property(_INTENT)
    app.setProperty(_INTENT, bool(remove))
    try:
        yield
    finally:
        app.setProperty(_INTENT, previous)


def feature_picker_active():
    """Only feature collectors own History clicks; ordinary trees stay native."""
    import FreeCADGui as Gui
    import sys
    popup=getattr(sys.modules.get('freecad_plus.measurement_task'),'_popup',None)
    if popup is not None and not popup.closed:return True
    for name in ('trace_task', 'text_task', 'transform_task', 'mesh_task', 'intersection_task', 'projection_task', 'trim_task', 'measurement_task'):
        task = getattr(sys.modules.get('freecad_plus.' + name), '_active', None)
        if task is not None and not task.closed:return True
    from . import extrude_task, plane_task, sketch_task, clone_task, appearance_task, transform_task
    if any(task is not None and not task.closed for task in
           (extrude_task._active, plane_task._active, sketch_task._active, clone_task._active, appearance_task._active, transform_task._active)):
        return True
    # Native component dress-up collectors expose this control only in Plus docs.
    return any(widget.isVisible() for widget in
               Gui.getMainWindow().findChildren(QtWidgets.QPushButton, 'clearReferences'))


class SelectionList(QtWidgets.QListWidget):
    def __init__(self, parent=None, *, fit_contents=False):
        super().__init__(parent)
        self.fit_contents = fit_contents
        self._fit_limit = None
        self._fit_form = self._fit_host = None
        self._fit_scroll = None
        self._fit_timer = None
        self.setVerticalScrollMode(QtWidgets.QAbstractItemView.ScrollMode.ScrollPerItem)
        self.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAsNeeded)
        self.horizontalScrollBar().rangeChanged.connect(self.resize_rows)
        self.model().rowsInserted.connect(self.resize_rows)
        self.model().rowsRemoved.connect(self.resize_rows)
        self.resize_rows()

    def resize_rows(self, *args):
        height = max(self.sizeHintForRow(0), self.fontMetrics().height() + 4)
        scroll = self.style().pixelMetric(QtWidgets.QStyle.PixelMetric.PM_ScrollBarExtent)
        chrome = 2 * self.frameWidth() + (scroll if self.horizontalScrollBar().maximum() else 0)
        if self.fit_contents:
            minimum = height + chrome
            maximum = max(1, self.count()) * height + chrome
            if self._fit_limit is not None:
                maximum = max(minimum, min(maximum, self._fit_limit))
            if self.maximumHeight() != maximum:
                self.setFixedHeight(maximum)
        else:
            self.setFixedHeight(5 * height + chrome)
            for i in range(self.count()):
                self.item(i).setToolTip(self.item(i).text())

    def fit_in_task(self, form):
        """Keep a growing list inside the dock, including its sibling controls."""
        host = form.parentWidget()
        while host is not None and not isinstance(host, QtWidgets.QDockWidget):
            if self._fit_scroll is None and isinstance(host, QtWidgets.QScrollArea):
                self._fit_scroll = host
            host = host.parentWidget()
        self._fit_form, self._fit_host = form, host or form.window()
        self._fit_timer = QtCore.QTimer(self)
        self._fit_timer.setSingleShot(True)
        self._fit_timer.timeout.connect(self._fit_task_height)
        self._fit_form.installEventFilter(self)
        self._fit_host.installEventFilter(self)
        self._fit_timer.start(0)

    def _task_controls_height(self, widget):
        """Measure the vertical control stack independently of the list height."""
        layout = QtWidgets.QWidget.layout(widget)
        margins = layout.contentsMargins()
        width = widget.width() - margins.left() - margins.right()
        heights = []
        for index in range(layout.count()):
            item = layout.itemAt(index)
            if item.isEmpty():
                continue
            child = item.widget()
            if child is self:
                heights.append(0)
            elif child is not None and child.isAncestorOf(self):
                heights.append(self._task_controls_height(child))
            else:
                wrapped = item.heightForWidth(width) if item.hasHeightForWidth() else -1
                heights.append(wrapped if wrapped >= 0 else item.sizeHint().height())
        return margins.top() + margins.bottom() + sum(heights) + max(0, len(heights) - 1) * max(0, layout.spacing())

    def _fit_task_height(self):
        form, host = self._fit_form, self._fit_host
        if not self.isVisible():
            return
        top = form.mapTo(host, QtCore.QPoint()).y()
        if self._fit_scroll is not None:
            top += self._fit_scroll.verticalScrollBar().value()
        limit = host.contentsRect().bottom() + 1 - max(0, top) - self._task_controls_height(form) - 16
        if limit != self._fit_limit:
            self._fit_limit = limit
            self.resize_rows()

    def eventFilter(self, watched, event):
        if (watched in (self._fit_form, self._fit_host)
                and event.type() in (QtCore.QEvent.LayoutRequest, QtCore.QEvent.Resize, QtCore.QEvent.Show)):
            self._fit_timer.start(0)
        return super().eventFilter(watched, event)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (QtCore.QEvent.FontChange, QtCore.QEvent.StyleChange):
            QtCore.QTimer.singleShot(0, self, self.resize_rows)
