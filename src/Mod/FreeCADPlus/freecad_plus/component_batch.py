# SPDX-License-Identifier: LGPL-2.1-or-later
"""Confirmation and atomic removal for a Components selection."""

import FreeCADGui as Gui
from PySide6 import QtCore, QtWidgets

from . import document, extrude_outputs, instance_remove, panel


def confirm(dock, title, effect, labels, action):
    tree = dock.trees[dock.tabs.currentIndex()]
    dialog = QtWidgets.QDialog(dock)
    dialog.setWindowTitle(title)
    dialog.resize(440, 240)
    layout = QtWidgets.QVBoxLayout(dialog)
    description = QtWidgets.QLabel(effect)
    description.setWordWrap(True)
    layout.addWidget(description)
    items = QtWidgets.QListWidget()
    items.setAccessibleName('Affected objects')
    items.addItems(labels)
    layout.addWidget(items)
    buttons = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Cancel)
    accept = buttons.addButton(action, QtWidgets.QDialogButtonBox.DestructiveRole)
    accept.setAutoDefault(False)
    accept.clicked.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    cancel = buttons.button(QtWidgets.QDialogButtonBox.Cancel)
    cancel.setDefault(True)
    cancel.setFocus(QtCore.Qt.OtherFocusReason)
    accepted = dialog.exec() == QtWidgets.QDialog.Accepted
    tree.setFocus(QtCore.Qt.OtherFocusReason)
    dialog.deleteLater()
    return accepted


def remove_assembly(dock, rows):
    plans = {}
    for row in rows:
        plan = instance_remove.plan(dock, row)
        if plan.blocked:
            raise ValueError('\n'.join(plan.blocked))
        if plan.shared or plan.constraints or plan.clones:
            raise ValueError('Select this placement on its own to review shared or dependent objects.')
        plans[plan.link] = plan
    reviewed = tuple(plans.values())
    if len({panel.lookup(plan.owner).Document for plan in reviewed}) != 1:
        raise ValueError('Select placements from one defining file')
    labels = [
        f'{plan.row.label} ({plan.siblings.index(plan.link) + 1} of {len(plan.siblings)})'
        f' — {panel.lookup(plan.owner).Label}'
        for plan in reviewed
    ]
    if confirm(dock, 'Remove selected instances?',
               'This removes the selected placements from the assembly. '
               'Their source components and history are kept.', labels, 'Remove'):
        instance_remove.remove_many(dock, reviewed)


def history_plan(dock, rows):
    instance_remove.guard(dock)
    host, view = dock._binding
    owner, _ = dock._context(host, view)
    if owner is None:
        raise ValueError('Edit a component before deleting its History features')
    order = document.history(owner.Document, owner)
    targets = {}
    for row in rows:
        if row.kind != 'history':
            raise ValueError('Select individual History features to delete')
        _, obj = dock._checked(row)
        if obj not in order or obj.Document != owner.Document:
            raise ValueError('Select features from the active component History')
        if history_result_needs_review(obj):
            raise ValueError('Delete generated results individually to review their related outputs')
        route = document.owned_path(owner, obj)
        if not route:
            raise ValueError('The selected feature left the active component')
        targets[obj] = (owner, *route[:-1])
    for obj, parents in targets.items():
        dependent = instance_remove.linked_dependencies([obj]) - targets.keys() - set(parents)
        if dependent:
            labels = ', '.join(sorted(item.Label for item in dependent))
            raise ValueError(f'{obj.Label} is used by {labels}. Review those references first.')
    return owner, tuple(obj for obj in reversed(order) if obj in targets)


def history_result_needs_review(obj):
    return (obj.TypeId == 'Part::Compound' or panel._solid_transform(obj)
            or panel._union_output(obj) or bool(extrude_outputs.others(obj)))


def remove_history(dock, rows):
    if len(rows) == 1 and rows[0].kind == 'history':
        _, obj = dock._checked(rows[0])
        if history_result_needs_review(obj):
            instance_remove.guard(dock)
            return dock._remove_history_result(rows[0])
    owner, features = history_plan(dock, rows)
    labels = [feature.Label for feature in reversed(features)]
    if not confirm(dock, 'Delete selected features?',
                   'This deletes the selected features from the component history. '
                   'Review the affected objects before confirming.', labels, 'Delete'):
        return
    if history_plan(dock, rows) != (owner, features) or labels != [obj.Label for obj in reversed(features)]:
        raise ValueError('The History selection changed. Review it again.')
    doc = owner.Document
    original, keep = instance_remove.selection_without(set(features))
    try:
        with document.transaction(doc, 'Delete selected History features'):
            Gui.Selection.clearSelection()
            names = [feature.Name for feature in features]
            for name in names:
                if doc.getObject(name) is not None:
                    doc.removeObject(name)
            if any(doc.getObject(name) is not None for name in names):
                raise ValueError('The selected features could not be deleted completely')
    except Exception:
        instance_remove.restore_selection(original)
        raise
    instance_remove.restore_selection(keep)
    dock.refresh()
