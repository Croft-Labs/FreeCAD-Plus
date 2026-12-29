# SPDX-License-Identifier: LGPL-2.1-or-later
"""Send Qt input to visible controls in the disposable application's windows."""

from PySide6 import QtCore, QtGui, QtTest, QtWidgets
from shiboken6 import isValid


class Ui:
    def __init__(self, main_window, *, show_pointer=False):
        self.main = main_window
        self.show_pointer = show_pointer

    def screenshot(self):
        """Capture the main window without asking Qt to repaint the GL viewport."""
        import FreeCADGui as Gui

        doc = Gui.activeDocument()
        view = doc.activeView() if doc else None
        if not hasattr(view, "getViewer") or not hasattr(view, "graphicsView"):
            return self.main.grab().toImage()
        viewport = view.graphicsView().viewport()
        if not viewport.isVisible() or viewport.window() != self.main:
            return self.main.grab().toImage()

        # QWidget.grab() forces a GL paint before FreeCAD's queued redraw.
        # Read the existing native frame and let Qt draw only the surrounding UI.
        origin = viewport.mapTo(self.main, QtCore.QPoint())
        visible = viewport.visibleRegion().translated(origin)
        frame = view.getViewer().grabFramebuffer()
        if frame.isNull():
            raise AssertionError("FreeCAD returned an empty viewport framebuffer")
        scale = self.main.devicePixelRatioF()
        image = QtGui.QImage(self.main.size() * scale, QtGui.QImage.Format_RGB32)
        image.setDevicePixelRatio(scale)
        image.fill(QtCore.Qt.black)
        surrounding = QtGui.QRegion(self.main.rect()).subtracted(visible)
        self.main.render(image, QtCore.QPoint(), surrounding)
        # QuarterWidget truncates fractional dimensions. Keep the native
        # pixel grid even when Qt rounds the widget size up by one pixel.
        frame.setDevicePixelRatio(scale)
        painter = QtGui.QPainter(image)
        try:
            painter.setClipRegion(visible)
            painter.drawImage(origin, frame)
        finally:
            painter.end()
        return image

    def click(self, widget, rect=None, *, double=False, modifiers=QtCore.Qt.NoModifier,
              button=QtCore.Qt.LeftButton):
        if not widget.isVisible() or not widget.isEnabled():
            raise AssertionError(f"Unavailable control: {widget.objectName() or type(widget).__name__}")
        region = widget.rect() if rect is None else rect
        if region.isEmpty():
            raise AssertionError(f"No visible hit area: {widget.objectName()}")
        point = region.center()
        window = widget.window()
        position = widget.mapTo(window, point)
        hit = window.childAt(position)
        if not widget.rect().contains(point) or (
            widget != window and hit != widget and (hit is None or not widget.isAncestorOf(hit))
        ):
            raise AssertionError(f"Click target is clipped or covered: {widget.objectName()}")
        modal = QtWidgets.QApplication.activeModalWidget()
        if modal is not None and modal != window and not modal.isAncestorOf(window):
            raise AssertionError(f"Unexpected modal blocks the click: {modal.windowTitle()}")
        popup = QtWidgets.QApplication.activePopupWidget()
        if popup is not None and popup != window:
            raise AssertionError(f"Unexpected popup blocks the click: {popup.objectName()}")
        target = hit or window
        if self.show_pointer:
            pointer = QtWidgets.QLabel("●", window)
            pointer.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
            pointer.setStyleSheet("color: #ff8214; font-size: 20px; background: transparent")
            pointer.setAlignment(QtCore.Qt.AlignCenter)
            pointer.setGeometry(position.x() - 12, position.y() - 12, 24, 24)
            pointer.raise_()
            pointer.show()
            QtCore.QTimer.singleShot(900, pointer.deleteLater)
        send = QtTest.QTest.mouseDClick if double else QtTest.QTest.mouseClick
        send(target, button, modifiers, pos=target.mapFrom(window, position))

    def drag(self, widget, start, end, *, button=QtCore.Qt.LeftButton):
        for point in (start, end):
            if not widget.isVisible() or not widget.rect().contains(point):
                raise AssertionError("Drag has no visible start or end")
        modifiers = QtCore.Qt.NoModifier
        QtTest.QTest.mousePress(widget, button, modifiers, pos=start)
        try:
            for part in range(1, 7):
                point = start + (end - start) * (part / 6)
                event = QtGui.QMouseEvent(
                    QtCore.QEvent.MouseMove, QtCore.QPointF(point),
                    QtCore.QPointF(widget.mapToGlobal(point)),
                    QtCore.Qt.NoButton, button, modifiers,
                )
                QtWidgets.QApplication.sendEvent(widget, event)
        finally:
            QtTest.QTest.mouseRelease(widget, button, modifiers, pos=end)

    def context_menu(self, widget, point):
        # QTest mouse events bypass the platform dispatch that normally adds
        # a QContextMenuEvent for a right-click on a Qt view.
        window = widget.window()
        hit = window.childAt(widget.mapTo(window, point))
        if not widget.rect().contains(point) or hit != widget:
            raise AssertionError("Context-menu target is clipped or covered")
        event = QtGui.QContextMenuEvent(QtGui.QContextMenuEvent.Mouse, point, widget.mapToGlobal(point))
        QtWidgets.QApplication.sendEvent(widget, event)

    def menu(self, menu_id, action_id):
        bar = self.main.menuBar()
        entry = self.action(bar, menu_id)
        self.click(bar, bar.actionGeometry(entry))
        popup = QtWidgets.QApplication.activePopupWidget()
        if popup is None or popup != entry.menu():
            raise AssertionError(f"Click did not open menu {menu_id}")
        action = self.action(popup, action_id)
        self.click(popup, popup.actionGeometry(action))

    @staticmethod
    def action(container, action_id):
        for action in container.actions():
            if action.objectName() == action_id and action.isVisible() and action.isEnabled():
                return action
        raise AssertionError(f"Visible, enabled action not found: {action_id}")

    def toolbar(self, action_id):
        for button in self.main.findChildren(QtWidgets.QToolButton):
            action = button.defaultAction()
            if action is not None and action.objectName() == action_id and button.isVisible():
                self.click(button)
                return
        raise AssertionError(f"Visible toolbar button not found: {action_id}")

    def shortcut(self, key, modifiers):
        if QtWidgets.QApplication.activeModalWidget() or QtWidgets.QApplication.activePopupWidget():
            raise AssertionError("A dialog or popup has captured keyboard input")
        target = QtWidgets.QApplication.focusWidget()
        if target is None or target.window() != self.main:
            raise AssertionError("The main application window has no focused control")
        QtTest.QTest.keyClick(target, key, modifiers)

    def dialog_after(self, trigger, interact, *, popup=False):
        """Drive the dialog in the event loop entered by the initiating click."""
        timer = QtCore.QTimer()
        timer.setInterval(25)
        deadline = QtCore.QDeadlineTimer(5000)
        result = []

        def poll():
            dialog = (QtWidgets.QApplication.activePopupWidget() if popup
                      else QtWidgets.QApplication.activeModalWidget())
            if dialog is None and not deadline.hasExpired():
                return
            timer.stop()
            try:
                if dialog is None:
                    raise AssertionError("No popup opened" if popup else "No modal dialog opened")
                interact(dialog)
                # Commands that rebuild a dock can destroy the originating menu.
                if isValid(dialog) and dialog.isVisible():
                    raise AssertionError(f"Dialog remained open: {dialog.windowTitle()}")
            except Exception as error:
                result.append(error)
                if isinstance(dialog, QtWidgets.QDialog):
                    dialog.reject()
                elif dialog is not None and popup and isValid(dialog):
                    dialog.close()
            else:
                result.append(None)

        timer.timeout.connect(poll)
        timer.start()
        try:
            trigger()
            while not result and not deadline.hasExpired():
                QtTest.QTest.qWait(25)
        finally:
            timer.stop()
        if not result:
            raise AssertionError("No popup opened" if popup else "No modal dialog opened")
        if result[0] is not None:
            raise result[0]
