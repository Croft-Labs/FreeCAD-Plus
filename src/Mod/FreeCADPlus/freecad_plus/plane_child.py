# SPDX-License-Identifier: LGPL-2.1-or-later
"""Single-level construction plane editor hosted by a feature task."""
from contextlib import contextmanager

import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore, QtWidgets

from . import document, planes, task_selection, editing, result_names
from .construction_panels import PlanePanel
from .task_panel import Issue, ValidationFailure


def local(obj):
    return bool(getattr(obj, 'PlusLocalPlane', False))


def users(obj):
    return [item for item in obj.InList if item != obj.getParentGeoFeatureGroup()
            and not item.isDerivedFrom('App::DocumentObjectGroup')]


def history_option():
    toggle = QtWidgets.QCheckBox('Add plane to component history')
    toggle.setObjectName('AddPlaneToHistory')
    toggle.setSizePolicy(QtWidgets.QSizePolicy.Maximum, QtWidgets.QSizePolicy.Fixed)
    toggle.setToolTip('Share this plane in component History. Once shared, it stays public.')
    return toggle


def draft_names(owner, feature):
    exclude = (feature,) if feature is not None else ()
    private, public = result_names.defaults(owner, ['Private_Plane', 'Plane'], exclude=exclude)
    if feature is not None:
        # Older automatic private labels used the public Plane_XX pattern.
        # Preserve a custom name, including a name entered in Properties.
        import re
        label = feature.Label
        if not re.fullmatch(r'Plane_[0-9]+', label):
            private = label
            if not re.fullmatch(r'Private_Plane_[0-9]+', label):
                public = label
    return private, public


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
            plane.PlusLocalPlane = not shared
        elif shared and local(plane):
            # Promotion keeps the same object and all existing geometry links.
            plane.PlusLocalPlane = False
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

    def release_child(self):
        """Detach the plane editor even if its host has lost the native form."""
        if self.child is None:
            return None
        task, child = self.task, self.child
        self.child = None
        child.closed = True
        child.shared.close()
        Gui.Selection.removeObserver(child)
        App.removeDocumentObserver(child)
        editing.remove_context_observer(child.context_changed)
        child.origin_visibility.restore()
        task_selection.end(child)
        if Gui.activeDocument() and Gui.activeDocument().activeView() == task.view:
            task.view.setCamera(child.destination.camera)
        child.deleteLater()
        return child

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


class PickPlane(QtWidgets.QLineEdit):
    """A click re-arms the same collector used by viewport and History selection."""
    activated = QtCore.Signal()

    def __init__(self):
        super().__init__()
        self.setReadOnly(True)
        self.setAccessibleName('Existing plane')
        self.setPlaceholderText('Pick in view or History')
        self.setToolTip('Pick a plane in the document window or component History.')

    def focusInEvent(self, event):
        super().focusInEvent(event)
        if event.reason() in (QtCore.Qt.TabFocusReason, QtCore.Qt.BacktabFocusReason):
            self.activated.emit()

    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            self.activated.emit()
        super().mousePressEvent(event)


class PlaneField(QtWidgets.QWidget):
    def __init__(self, parent, title, read, write, container, *, activate=None, datum=None):
        super().__init__()
        self.task, self.title, self.read_ref, self.write = parent, title, read, write
        session = getattr(parent, 'plane_session', None)
        if session is None:
            session = parent.plane_session = PlaneSession(parent)
        self.session = session
        session.fields.append(self)
        self.datum = datum
        self.pick = activate
        self.saved = self.draft = None
        self.updating = False
        self.mode = QtWidgets.QVBoxLayout(self)
        self.mode.setContentsMargins(0, 0, 0, 0)
        self.mode.setSpacing(5)
        # Recompute the row's minimum when the definition and status replace
        # the pick field. The host may be taller than its scroll viewport.
        self.mode.setSizeConstraint(QtWidgets.QLayout.SetMinimumSize)
        options = QtWidgets.QHBoxLayout()
        self.existing = QtWidgets.QRadioButton('Existing Plane')
        self.new = QtWidgets.QRadioButton('New Plane')
        self.existing.setChecked(True)
        options.addWidget(self.existing)
        options.addWidget(self.new)
        options.addStretch()
        self.mode.addLayout(options)
        self.field = PickPlane()
        self.field.setMaximumWidth(242)
        self.field.activated.connect(self.activate)
        clear = self.field.addAction(self.style().standardIcon(QtWidgets.QStyle.StandardPixmap.SP_DialogCloseButton), QtWidgets.QLineEdit.TrailingPosition)
        clear.setToolTip('Clear plane')
        clear.triggered.connect(self.clear)
        self.clear_action = clear
        self.mode.addWidget(self.field)
        result = QtWidgets.QHBoxLayout()
        self.action = QtWidgets.QPushButton('Create Plane…')
        self.action.setAutoDefault(False)
        self.action.setMinimumHeight(self.action.sizeHint().height())
        result.addWidget(self.action)
        self.feedback = QtWidgets.QLabel()
        self.feedback.setTextFormat(QtCore.Qt.PlainText)
        self.feedback.setMinimumHeight(self.feedback.fontMetrics().height() + 4)
        result.addWidget(self.feedback)
        result.addStretch()
        self.mode.addLayout(result)
        self.history_option = history_option()
        self.history_option.clicked.connect(self.publish_draft)
        self.mode.addWidget(self.history_option)
        self.action.clicked.connect(lambda: self.open(self.current()))
        self.new.toggled.connect(self.switch)
        self.existing.clicked.connect(self.activate)
        if datum is not None:
            layout = datum.parentWidget().layout()
            if isinstance(layout, QtWidgets.QFormLayout):
                label = layout.labelForField(datum)
                if label:
                    label.hide()
            datum.hide()
            if parent.feature is None:
                datum.setCurrentIndex(3)
            datum.currentIndexChanged.connect(self.refresh)
        container.addWidget(self)
        self.refresh()
        if parent.feature:
            session.original.update(ob for ob in parent.feature.OutList if local(ob))

    def read(self):
        ref = self.read_ref()
        return ref[0] if ref else None

    def current(self):
        ref = self.read_ref()
        obj = ref[0] if ref else None
        if planes.is_plane(obj) and obj in self.session.owner.Group:
            return obj
        return None

    def activate(self):
        if self.pick and not self.new.isChecked():
            self.pick()

    def clear(self):
        self.saved = None
        self.write(None)
        self.refresh()
        self.activate()

    def switch(self, new):
        if self.updating:
            return
        # The parent owns the active link. Only keep the alternate choice
        # in this task, never in the saved feature's inputs.
        self.write(self.draft if new else self.saved)
        self.refresh()
        if not new:
            self.activate()

    def publish_draft(self, checked):
        plane = self.current()
        if checked and plane is not None and local(plane) and plane in self.session.created:
            self.session.check()
            _, public = draft_names(self.session.owner, plane)
            plane.Label = public
            self.session.remember(plane, True, False)
            self.draft = None
            self.refresh()

    def refresh(self, *args):
        if self.updating:
            return
        self.updating = True
        try:
            ref = self.read_ref()
            plane = self.current()
            if ref:
                draft = bool(plane and (local(plane) or self.draft and plane == self.draft[0]))
                if draft:
                    self.draft = ref
                else:
                    self.saved = ref
                self.new.setChecked(draft)
                self.existing.setChecked(not draft)
            elif not self.new.isChecked():
                self.saved = None
            new = self.new.isChecked()
            self.history_option.setVisible(new and (plane is None or
                                           (local(plane) and plane in self.session.created)))
            self.field.setVisible(not new)
            name = ''
            if not new and ref:
                name = ref[0].Label + ('.' + ref[1] if ref[1] else '')
            self.field.setText(name)
            self.field.setCursorPosition(0)
            self.field.setToolTip(name or 'Pick a plane in the view or component History.')
            self.clear_action.setVisible(bool(ref) and not new)
            self.action.setVisible(new or plane is not None)
            self.action.setText('Edit Plane…' if plane else 'Create Plane…')
            self.feedback.setVisible(new)
            if new:
                if plane is None:
                    message, hint = 'No plane yet', 'Create a plane to continue.'
                elif plane.PlaneError or 'Invalid' in plane.State or plane.Shape.isNull():
                    message, hint = 'Invalid plane', plane.PlaneError or 'Edit the plane to repair it.'
                else:
                    message = 'Valid plane'
                    hint = plane.Label if not local(plane) else 'This plane is local to the feature.'
                self.feedback.setText(message)
                self.feedback.setToolTip(hint)
            self.mode.activate()
        except (ValueError, RuntimeError, ReferenceError):
            self.edit_unavailable()
        finally:
            self.updating = False

    def edit_unavailable(self):
        self.history_option.hide()
        self.field.clear()
        self.feedback.show()
        self.clear_action.setVisible(True)
        self.feedback.setText('Plane unavailable')
        self.action.setVisible(self.new.isChecked())
        self.action.setText('Create Plane…')

    def reset(self):
        self.saved = self.draft = None
        self.history_option.setChecked(False)
        with QtCore.QSignalBlocker(self.new):
            self.existing.setChecked(True)
        self.refresh()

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
            # Only the parent that owns an uncommitted draft can publish it.
            child.task_history = None
            if feature is None or (local(feature) and feature in self.session.created):
                child.task_history = history_option()
                child.method_group.body.addWidget(child.task_history)
                child.configure_sharing()
                child.task_history.setChecked(self.history_option.isChecked())
            elif local(feature):
                child.names.hide()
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
        task = self.task
        child = self.session.release_child()
        child.form.hide()
        task.form.layout().removeWidget(child.form)
        child.form.deleteLater()
        for widget in self.hidden:
            widget.show()
        if self.observed:
            Gui.Selection.addObserver(task, 0)
        task_selection.begin(task)
        if result is not None:
            self.history_option.setChecked(False)
            link = (result, '')
            if self.new.isChecked():
                self.draft = link if local(result) else None
            self.write(link)
        self.refresh()
        if hasattr(task, 'render'):
            task.render(force=True)
        elif hasattr(task, '_render'):
            task._render(refresh=True)
        else:
            task.refresh()

def attach(task, field, title, read, write):
    """Keep the existing collector and route field clicks to its pick target."""
    for widget in field.children():
        if isinstance(widget, QtWidgets.QWidget):
            widget.hide()
    row = PlaneField(task, title, read, write, field.layout(), activate=field.activated.emit)
    field.changed.connect(row.refresh)
    return row


class ChildPlane(PlanePanel):
    def configure_sharing(self):
        toggle = self.task_history
        private, public = draft_names(self.definition, self.feature)
        self.public_label = public
        self.private_label = private
        self.names.hide()
        self.names.field.setText(private)
        toggle.toggled.connect(self.set_shared_name)

    def set_shared_name(self, shared):
        if not shared:
            self.public_label = self.names.field.text()
        self.names.setVisible(shared)
        self.names.field.setText(self.public_label if shared else self.private_label)

    def commit(self):
        self.origin_visibility.restore()
        try:
            parent = self.destination.task
            document.require_predecessors(self.definition, parent.feature,
                                          self.refs + self.origin_refs + self.axis_refs)
            plane = self.save_plane('X' if self.x_choice.isChecked() else 'Y', self.flip.isChecked())
            shared = self.task_history is not None and self.task_history.isChecked()
            self.destination.session.remember(plane, shared, self.feature is None)
            self.result = plane
            return True
        except Exception as error:
            self.origin_visibility.apply()
            raise ValidationFailure(Issue(str(error), 'plane')) from error

    def reset_after_apply(self):
        pass

    def close(self):
        self.destination.finish(getattr(self, 'result', None))
