# SPDX-License-Identifier: LGPL-2.1-or-later
"""Context actions for the active component's History and file coordinates."""
import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtGui, QtWidgets

from . import appearance, appearance_task, component_batch, document, history_group_task
from . import history_groups, measurements, panel, part_identity, planes, reference_image


def _group(row):
    return row.label, tuple(panel.lookup(child.ref) for child in row.children)


def _group_of(item):
    parent = item.parent()
    if parent is not None:
        row = parent.data(0, panel._ROLE)
        if row.kind == 'feature_group':
            return _group(row)
    return None


def _open_appearance(owner, row, obj, initial):
    if row.kind == 'history_component':
        return appearance_task.open_task(owner, initial)
    Gui.Selection.clearSelection()
    Gui.Selection.addSelection(*(row.selection or (obj.Document.Name, obj.Name, '')))
    return appearance_task.open_task(owner, ((panel.identity(obj), ''),))


def history_menu(dock, tree, point, item):
    row = item.data(0, panel._ROLE)
    _, obj = dock._checked(row)
    binding = dock._binding
    owner, path = dock._context(*binding)
    initial = getattr(dock, '_appearance_selection', None)
    dock._appearance_selection = None
    if initial is None:
        initial = appearance_task.selection_snapshot()

    items = tuple(tree.selectedItems()) if item.isSelected() else (item,)
    rows = tuple(entry.data(0, panel._ROLE) for entry in items)
    single = len(rows) == 1
    ordered = set(document.history(owner.Document, owner)) if owner is not None else set()
    features = tuple(panel.lookup(entry.ref) for entry in rows if entry.kind == 'history')
    modeling_items = len(features) == len(rows) and all(feature in ordered for feature in features)
    measurement = single and modeling_items and measurements.is_measurement(obj)
    image = single and modeling_items and reference_image.is_image(obj)
    datum = single and modeling_items and (planes.is_plane(obj) or obj.isDerivedFrom('Part::Datum'))
    busy = bool(Gui.Control.activeDialog() or App.getActiveTransaction() or
                Gui.getDocument(binding[0].Name).getInEdit())
    history_kinds = ('history', 'history_group', 'measurement_group', 'feature_group')

    menu = QtWidgets.QMenu(dock)
    menu.setObjectName('PlusHistoryContextMenu')
    actions = {}

    def add(title, invoke, *, enabled=True, icon=None):
        action = menu.addAction(icon, title) if icon is not None else menu.addAction(title)
        action.setEnabled(enabled)
        actions[action] = invoke

    def separate():
        existing = menu.actions()
        if existing and not existing[-1].isSeparator():
            menu.addSeparator()

    def show_or_hide():
        if owner is None:
            dock.set_file_origin_visibility(rows, panel.history_will_show(row, row.visible))
        elif not any(dock.layers.explain_hidden(dock._maps[2][entry.key]) for entry in rows):
            dock.toggle_history_rows(row, rows)

    def ungroup():
        dock._clipboard_guard()
        history_groups.ungroup(owner, _group(row)[1])
        dock.refresh()

    try:
        if single and row.kind == 'history_component':
            add('Rename', lambda: dock.rename_row(row), enabled=not busy)
            add('Copy Part Number', lambda: QtWidgets.QApplication.clipboard().setText(part_identity.number(obj)))
        if single and row.kind == 'feature_group':
            add('Edit Group…', lambda: history_group_task.show(dock, group=_group(row)), enabled=not busy)
        if single and modeling_items:
            if measurement:
                add('Edit Measurement…', lambda: dock.edit_row(row), enabled=not busy)
            elif image:
                add('Edit Reference Image…', lambda: dock.edit_row(row), enabled=not busy)
            else:
                if obj.TypeId != 'Mesh::Feature':
                    title = 'Edit Sketch' if obj.isDerivedFrom('Sketcher::SketchObject') else 'Edit Feature'
                    add(title, lambda: dock.edit_row(row), enabled=not busy)
                if row.technical:
                    add('Edit Nickname…', lambda: dock.edit_nickname(row), enabled=not busy)
        if single and owner is not None and (row.kind == 'history_component' or
                                            modeling_items and not (measurement or image or datum)):
            targets = appearance.results(owner, include_history=True)
            if row.kind == 'history_component' or obj in targets:
                if row.kind == 'history_component':
                    separate()
                add('Appearance…', lambda: _open_appearance(owner, row, obj, initial),
                    icon=QtGui.QIcon(':/icons/Std_SetAppearance.svg'), enabled=bool(targets) and not busy)
        if all(entry.kind in history_kinds and entry.visible is not None for entry in rows):
            shown = panel.history_row_visible(owner, row) if owner is not None else row.visible
            add('Show' if panel.history_will_show(row, shown) else 'Hide', show_or_hide)
        if single and row.children:
            expanded = item.isExpanded()
            add('Collapse' if expanded else 'Expand',
                lambda: dock._maps[2][row.key].setExpanded(not expanded))
        if modeling_items and not any(measurements.is_measurement(feature) for feature in features):
            groups = tuple(_group_of(entry) for entry in items)
            if all(group is None for group in groups):
                separate()
                add('Group History Items…', lambda: history_group_task.show(dock, rows=rows), enabled=not busy)
            elif groups[0] is not None and all(group == groups[0] for group in groups):
                separate()
                add('Edit Group…', lambda: history_group_task.show(dock, group=groups[0]), enabled=not busy)
        if single and row.kind == 'feature_group':
            separate()
            add('Ungroup History Items', ungroup, enabled=not busy)
        if modeling_items and (single or not any(component_batch.history_result_needs_review(feature)
                                                for feature in features)):
            separate()
            title = 'Delete Measurement' if measurement else 'Delete'
            add(title, lambda: component_batch.remove_history(dock, rows), enabled=not busy)
        if not actions:
            return
        chosen = menu.exec(tree.viewport().mapToGlobal(point))
        if chosen not in actions:
            return
        if dock._current() != binding or dock._context(*binding) != (owner, path):
            raise ValueError('The active component changed. Reopen the History menu.')
        for entry in rows:
            current = dock._maps[2].get(entry.key)
            if current is None:
                raise ValueError('History changed. Reopen the menu.')
            latest = current.data(0, panel._ROLE)
            if latest.selection != entry.selection or (entry.kind == 'feature_group'
                                                       and _group(latest) != _group(entry)):
                raise ValueError('History changed. Reopen the menu.')
            dock._checked(entry)
        actions[chosen]()
    finally:
        menu.deleteLater()
