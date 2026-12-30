# SPDX-License-Identifier: LGPL-2.1-or-later
"""Single-level construction plane editor hosted by a feature task."""
from contextlib import contextmanager

import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore, QtWidgets

from . import document, planes, task_selection, editing
from .construction_panels import PlanePanel
from .task_panel import Issue, ValidationFailure


def local(obj):
    return bool(getattr(obj, 'PlusLocalPlane', False))


def users(obj):
    return [item for item in obj.InList if item != obj.getParentGeoFeatureGroup()
            and not item.isDerivedFrom('App::DocumentObjectGroup')]


class PlaneSession:
    """Keep the plane and its consumer in the same native Undo record."""
    def __init__(self, task):
        self.task = task
        self.owner = task.owner
        self.doc = self.owner.Document
        self.token = None
        self.created = []
        self.child = None
        self.fields = []
        self.original = set()

    def check(self):
        current = App.getActiveTransaction()
        if self.token is not None and (not current or current[1] != self.token):
            raise ValueError('The pending plane transaction ended. Cancel and reopen this task.')

    @contextmanager
    def stage(self, doc, label):
        if doc != self.doc:
            raise ValueError('The active component changed.')
        first = self.token is None
        if first:
            if doc.HasPendingTransaction or App.getActiveTransaction():
                raise ValueError('Finish the current operation before defining a plane.')
            self.token = App.setActiveTransaction(self.task.form.windowTitle() + ' with plane', True)
            document._pending_plane = (self.doc, self.token)
        try:
            self.check()
            yield
        except Exception:
            if first:
                self.cancel()
            raise

    def remember(self, plane, shared, new):
        if new:
            self.created.append(plane)
            plane.addProperty('App::PropertyBool', 'PlusLocalPlane', 'Plane')
            plane.setEditorMode('PlusLocalPlane', 2)
            plane.Visibility = shared
        if 'PlusLocalPlane' in plane.PropertiesList:
            plane.PlusLocalPlane = not shared
        feature = self.task.feature
        if new and feature is not None:
            # Insert the support before the feature being edited, even in a
            # component with an explicit drag-and-drop History order.
            ordered = document.history(self.doc, self.owner)
            ordered.remove(plane)
            ordered.insert(ordered.index(feature), plane)
            if 'PlusHistoryOrder' not in self.owner.PropertiesList:
                self.owner.addProperty('App::PropertyStringList', 'PlusHistoryOrder', 'History')
                self.owner.setEditorMode('PlusHistoryOrder', 2)
            self.owner.PlusHistoryOrder = [document._history_key(item) for item in ordered]

    def cancel(self):
        if self.token is None:
            return
        token, self.token = self.token, None
        if document._pending_plane == (self.doc, token):
            document._pending_plane = None
        self.created.clear()
        if App.getActiveTransaction() and App.getActiveTransaction()[1] == token:
            App.closeActiveTransaction(True, token)
            if self.doc in App.listDocuments().values():
                self.doc.recompute()

    def remove_unused(self):
        # Switching supports or disabling a limit can detach a local plane.
        # Wait until the parent has stored its final links before pruning it.
        for plane in (*self.created, *self.original):
            if local(plane) and not users(plane):
                self.doc.removeObject(plane.Name)

    def commit(self, method, *args, **kwargs):
        self.check()
        try:
            with document.join_plane_transaction(self):
                result = method(self.task, *args, **kwargs)
        except Exception:
            # Native save failures may already have rolled back the whole group.
            if self.token is not None and not document.owns_plane_transaction(self.doc):
                self.cancel()
            raise
        if not result:
            return result
        if getattr(self.task, 'drawing_transaction', None):
            self.remove_unused()
        elif self.token is not None:
            App.closeActiveTransaction(False, self.token)
        if self.token is not None:
            document._pending_plane = None
        self.original.clear()
        self.token = None
        self.created.clear()
        return result


class PlaneField(QtWidgets.QWidget):
    def __init__(self, parent, title, read, write, container):
        super().__init__()
        self.task, self.title, self.read, self.write = parent, title, read, write
        session = getattr(parent, 'plane_session', None)
        if session is None:
            session = parent.plane_session = PlaneSession(parent)
        self.session = session
        session.fields.append(self)
        row = QtWidgets.QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        self.create = QtWidgets.QPushButton('Create Plane…')
        self.edit = QtWidgets.QPushButton('Edit Plane…')
        for button in (self.create, self.edit):
            row.addWidget(button)
            button.setAutoDefault(False)
        # A wide image form can scroll horizontally in a narrow task dock.
        # Keep both actions together at the leading edge of the picker.
        row.addStretch(1)
        self.create.clicked.connect(lambda: self.open(None))
        self.edit.clicked.connect(lambda: self.open(self.current()))
        container.addWidget(self)
        self.refresh()
        if parent.feature:
            session.original.update(ob for ob in parent.feature.OutList if local(ob))

    def current(self):
        try:
            obj = self.read()
            if planes.is_plane(obj) and obj in self.session.owner.Group:
                return obj
        except (ValueError, RuntimeError, ReferenceError):
            pass
        return None

    def refresh(self, *args):
        plane = self.current()
        self.edit.setEnabled(plane is not None)
        self.edit.setToolTip('Edit the selected component plane' if plane and not local(plane)
                             else 'Edit this feature’s plane' if plane
                             else 'Choose a created plane to edit its definition')

    def open(self, feature):
        if self.session.child is not None:
            return
        parent = self.task
        try:
            self.session.check()
            task_selection.clear_native(parent)
            child = ChildPlane(feature)
            self.session.child = child
            child.destination = self
            self.suspend()
            child.task_history = QtWidgets.QCheckBox('Add to component history')
            child.task_history.setObjectName('AddPlaneToHistory')
            child.task_history.setSizePolicy(QtWidgets.QSizePolicy.Maximum, QtWidgets.QSizePolicy.Fixed)
            child.task_history.setChecked(feature is not None and not local(feature))
            child.task_history.setEnabled(feature is None or local(feature))
            child.task_history.setToolTip('Share this plane with other features. Otherwise it belongs to this feature.')
            child.method_group.body.addWidget(child.task_history)
            child.names.setVisible(child.task_history.isChecked())
            child.task_history.toggled.connect(child.names.setVisible)
            heading = QtWidgets.QLabel(self.title + '  /  ' + ('Edit Plane' if feature else 'Create Plane'))
            heading.setWordWrap(True)
            child.form.layout().insertWidget(0, heading)
            if feature and not local(feature):
                affected = ', '.join(sorted({o.Label for o in users(feature) if o != parent.feature}))
                if affected:
                    note = QtWidgets.QLabel('Also used by ' + affected)
                    note.setWordWrap(True)
                    note.setTextFormat(QtCore.Qt.PlainText)
                    child.form.layout().insertWidget(1, note)
            if child.previous_position is not None:
                child.previous_position.hide()
            child.completion.apply.hide()
            child.completion.done.setText('Use Plane && Return')
            child.completion.cancel.setText('Cancel && Return')
            parent.form.layout().addWidget(child.form)
            child.form.show()
            task_selection.begin(child, highlight=False)
            child.render()
        except Exception as error:
            if self.session.child is not None:
                self.finish(None)
            status = getattr(parent, 'status', None) or getattr(parent.form, 'status', None)
            if status is not None:
                status.setError(str(error))
            else:
                App.Console.PrintError(str(error) + '\n')

    def suspend(self):
        task = self.task
        self.camera = task.view.getCamera()
        self.hidden = [w for w in task.form.children()
                       if isinstance(w, QtWidgets.QWidget) and not w.isHidden()]
        for widget in self.hidden:
            widget.hide()
        self.observed = hasattr(task, 'addSelection')
        if self.observed:
            Gui.Selection.removeObserver(task)
        task_selection.end(task)
        if hasattr(task, 'stop_pick'):
            task.timer.stop()
            task.clear_preview()
        else:
            task.scheduler.timer.stop()
            task.backend.clear_geometry()
            if hasattr(task, 'shared'):
                task.shared.clear_handles()
            else:
                for handle in task.backend.handles:
                    handle.close()
                task.backend.handles.clear()

    def finish(self, result):
        task, child = self.task, self.session.child
        self.session.child = None
        child.closed = True
        child.shared.close()
        Gui.Selection.removeObserver(child)
        App.removeDocumentObserver(child)
        editing.remove_context_observer(child.context_changed)
        child.origin_visibility.restore()
        task_selection.end(child)
        if Gui.activeDocument() and Gui.activeDocument().activeView() == task.view:
            task.view.setCamera(self.camera)
        child.form.hide()
        task.form.layout().removeWidget(child.form)
        child.form.deleteLater()
        child.deleteLater()
        for widget in self.hidden:
            widget.show()
        if self.observed:
            Gui.Selection.addObserver(task, 0)
        task_selection.begin(task)
        if result is not None:
            self.write(result)
        self.refresh()
        if hasattr(task, 'render'):
            task.render(force=True)
        elif hasattr(task, '_render'):
            task._render(refresh=True)
        else:
            task.refresh()

def attach(task, field, title, read, write):
    """Attach actions to one picker, without changing its native picking rules."""
    row = PlaneField(task, title, read, write, field.layout())
    field.changed.connect(row.refresh)
    return row


class ChildPlane(PlanePanel):
    def commit(self):
        self.origin_visibility.restore()
        try:
            parent = self.destination.task
            document.require_predecessors(self.definition, parent.feature,
                                          self.refs + self.origin_refs + self.axis_refs)
            plane = self.save_plane('X' if self.x_choice.isChecked() else 'Y', self.flip.isChecked())
            self.destination.session.remember(plane, self.task_history.isChecked(), self.feature is None)
            self.result = plane
            return True
        except Exception as error:
            self.origin_visibility.apply()
            raise ValidationFailure(Issue(str(error), 'plane')) from error

    def reset_after_apply(self):
        pass

    def close(self):
        self.destination.finish(getattr(self, 'result', None))
