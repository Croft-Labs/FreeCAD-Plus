# SPDX-License-Identifier: LGPL-2.1-or-later
"""Confirm an interrupted History or viewport edit before changing editors."""
import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore, QtWidgets
from . import document, editing, feature_visibility


def _state():
    documents = App.listDocuments().values()
    editors = tuple((doc.Name, edit.Object.Name) for doc in documents
                    if (edit := Gui.getDocument(doc.Name).getInEdit()))
    pending = tuple(doc.Name for doc in documents if doc.HasPendingTransaction)
    return Gui.Control.activeDialog(), editors, App.getActiveTransaction(), pending


def _ask(label, operation, task):
    box = QtWidgets.QMessageBox(Gui.getMainWindow())
    box.setWindowTitle('Switch feature')
    box.setTextFormat(QtCore.Qt.PlainText)
    box.setText(f'Open {label}?')
    stay = box.addButton('Stay', QtWidgets.QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(stay)
    box.setEscapeButton(stay)
    if task:
        box.setInformativeText(f'Leaving cancels unapplied changes in {operation}.')
        leave = box.addButton('Cancel current task and open', QtWidgets.QMessageBox.ButtonRole.DestructiveRole)
    else:
        box.setInformativeText(f'“{operation}” is still open. Keeping completes this transaction. '
                               'Discarding undoes all changes in it.')
        keep = box.addButton('Keep changes and open', QtWidgets.QMessageBox.ButtonRole.AcceptRole)
        leave = box.addButton('Discard changes and open', QtWidgets.QMessageBox.ButtonRole.DestructiveRole)
    box.exec()
    if box.clickedButton() == leave:
        return 'cancel' if task else 'discard'
    if not task and box.clickedButton() == keep:
        return 'keep'
    return 'stay'


def open_feature(doc, feature, *, viewport=False):
    state = _state()
    dialog, editors, transaction, pending = state
    if any(state):
        gui = Gui.getDocument(doc.Name)
        view = gui.activeView()
        owner, route = editing.context_path(doc, allow_native=True)
        if feature not in document.history(owner.Document, owner):
            raise ValueError('Select a feature in the edited component.')
        session = feature_visibility.session_for(owner)
        if (session and session.feature == feature) or (doc.Name, feature.Name) in editors:
            return
        task = bool(dialog or editors or session)
        if any(name != doc.Name for name, _ in editors) or any(
                name not in (doc.Name, owner.Document.Name) for name in pending):
            raise ValueError('Finish the edit in the other document first.')
        if not task and not transaction:
            raise ValueError('The pending edit has no active transaction. Finish it in its document.')
        operation = transaction[0] if transaction else 'the current task'
        if session and session.feature is not None:
            operation = session.feature.Label
        label = feature.Label
        choice = _ask(label, operation, task)
        if choice == 'stay':
            return
        if (App.ActiveDocument != doc or gui.activeView() != view or _state() != state
                or feature_visibility.session_for(owner) is not session
                or editing.context_path(doc, allow_native=True) != (owner, route)):
            raise ValueError('The current edit changed. Select the feature again.')
        if task:
            # Plus panels often have no standard buttons. Run their own Cancel
            # handler so preview, observers and visibility are restored.
            if session and not session.native and callable(getattr(session.token, 'reject', None)):
                session.token.reject()
            elif dialog:
                Gui.Control.activeTaskDialog().reject()
            elif editors:
                gui.resetEdit()
        else:
            App.closeActiveTransaction(choice == 'discard', transaction[1])
        if any(_state()) or feature_visibility.session_for(owner):
            QtWidgets.QMessageBox.warning(Gui.getMainWindow(), 'Feature still busy',
                f'{label} stayed closed. FreeCAD could not finish {operation}.')
            return
        if (App.ActiveDocument != doc or gui.activeView() != view
                or editing.context_path(doc) != (owner, route)
                or feature not in document.history(owner.Document, owner)):
            raise ValueError('The selected feature changed. Select it again.')
    if viewport:
        Gui.Selection.clearSelection()
    return editing.edit_feature(doc, feature)
