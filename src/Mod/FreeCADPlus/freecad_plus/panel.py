# SPDX-License-Identifier: LGPL-2.1-or-later
"""Component panel foundation; rows project native ownership, never own it.

Placed and unused definitions share Edit and History. Temporary isolation is view-only;
component tabs reuse native views; other confirmed actions remain separate increments.
"""
from dataclasses import dataclass, replace
from functools import cache
from pathlib import Path

import FreeCAD as App
import FreeCADGui as Gui
from PySide import QtCore, QtGui
from shiboken6 import isValid
try:
    from PySide import QtWidgets
except ImportError:
    QtWidgets = QtGui

from . import document, editing, external, hierarchy, isolation, display, assembly, constraints
from . import component_columns, part_identity

_ROLE = QtCore.Qt.UserRole
_ACTIVE = _ROLE + 1
_EDITED = _ROLE + 2
_PLM_STATUS = _ROLE + 12
_panel = None


def identity(obj):
    return (obj.Document.Name, str(obj.Document.Uid), obj.Name, obj.ID)


def lookup(ref):
    doc = App.listDocuments().get(ref[0])
    obj = doc.getObject(ref[2]) if doc and str(doc.Uid) == ref[1] else None
    if obj is None or obj.ID != ref[3]:
        raise ValueError("This item is no longer available; select it again")
    return obj


def component_pick(obj, sub, definitions):
    """Project a native feature/element pick without changing its selection."""
    if sub and obj.getSubObject(sub, 1) is None:return None
    chain = obj.getSubObjectList(sub) if sub else [obj]
    if not chain:return None
    def owner(value):
        if value.TypeId == 'App::Link':value = value.LinkedObject
        while value is not None:
            if identity(value) in definitions:return value
            value = value.getParentGeoFeatureGroup()
        return None
    part = owner(chain[-1])
    if part is None:return None
    links = tuple(value for value in chain if value.TypeId == 'App::Link')
    anchor = obj.getParentGeoFeatureGroup() if obj.TypeId == 'App::Link' else obj
    if anchor is not None and anchor.TypeId != 'App::Part':anchor = owner(anchor)
    return identity(part), identity(anchor) if anchor else (), tuple(identity(o) for o in links)


def component_selection(selected, model_rows, assembly_rows):
    """Definition highlight plus unambiguous occurrence, including relative picks."""
    definitions = {row.ref for row in model_rows if row.kind == 'model'}
    parts, occurrences = set(), set()
    for docname, name, sub in selected:
        doc = App.listDocuments().get(docname)
        obj = doc.getObject(name) if doc else None
        if obj is None:continue
        try:
            picked = component_pick(obj, sub, definitions)
            if picked is None:continue
            part, anchor, route = picked;parts.add(part);matches=[]
            for row in assembly_rows:
                if row.kind not in ('assembly', 'occurrence') or row.ref != part:continue
                source_doc, source_name, source_sub = row.selection
                source = App.getDocument(source_doc).getObject(source_name)
                chain = source.getSubObjectList(source_sub) if source_sub else [source]
                links = [o for o in chain if o.TypeId == 'App::Link']
                anchors = [source, *(link.LinkedObject for link in links)]
                if any(identity(base) == anchor and tuple(identity(o) for o in links[i:]) == route
                       for i, base in enumerate(anchors)):
                    matches.append(row.key)
            # A definition-only pick cannot choose one of several instances.
            if len(matches) == 1:occurrences.add(matches[0])
        except (ValueError, AttributeError, RuntimeError, ReferenceError):
            continue  # Deleted/stale native picks must not blank the trees.
    return parts, occurrences


@dataclass(frozen=True)
class Row:
    key: tuple
    kind: str
    label: str
    ref: tuple
    path: tuple = ()
    selection: tuple = ()
    children: tuple = ()
    visible: object = None
    anchor: tuple = ()
    number: str = ""
    catalog: tuple = ()
    family: tuple = ()
    technical: str = ""

    @property
    def group_ref(self):
        return self.family or self.ref


@dataclass(frozen=True)
class HistoryDrag:
    binding: tuple
    owner: tuple
    path: tuple
    selected: tuple
    sequence: tuple
    groups: tuple
    source_groups: tuple = ()


def _history_group_ref(row):
    return row.label, tuple(child.ref for child in row.children)


def _resolve_history_group(group):
    return group[0], tuple(lookup(ref) for ref in group[1])


def instance_rows(rows, condensed=False, parent_key=()):
    """Present repeated siblings without changing occurrence keys or selection routes."""
    siblings = {}
    for row in rows:
        if row.kind == 'occurrence':
            siblings.setdefault(row.group_ref, []).append(row)
    numbered, emitted, result = {}, set(), []
    for row in rows:
        members = siblings.get(row.group_ref, ()) if row.kind == 'occurrence' else ()
        if len(members) > 1:
            if (condensed.get((parent_key, row.group_ref), condensed.get(None, False)) if isinstance(condensed, dict) else condensed):
                if row.group_ref in emitted:
                    continue
                emitted.add(row.group_ref)
                children = tuple(replace(member, label=member.label + ' (' + str(index) + ')',
                                         children=instance_rows(member.children, condensed, member.key))
                                 for index, member in enumerate(members, 1))
                result.append(Row(('instance_group', parent_key, row.group_ref), 'instance_group',
                                  row.label + ' \u00d7' + str(len(members)), row.ref, children=children, family=row.family))
                continue
            numbered[row.group_ref] = numbered.get(row.group_ref, 0) + 1
            row = replace(row, label=row.label + ' (' + str(numbered[row.group_ref]) + ')')
        result.append(replace(row, children=instance_rows(row.children, condensed, row.key)))
    return tuple(result)


def projection(doc, active=None, active_path=(), assembly_root=None, assembly_path=(), condensed=False):
    """Build immutable, identity-qualified rows from a validated component graph."""
    root = document.validate(doc)
    def models(group, ancestry=()):
        current = group['document']
        rows = [Row(('model', ancestry, identity(d)), 'model',
                    external.qualified_label(d, doc), identity(d)) for d in group['definitions']]
        for imported in group['imports']:
            other = imported['document']
            other_root = document.validate(other)
            branch = (*ancestry, str(other.Uid))
            rows.append(Row(('import', branch), 'import', Path(other.FileName).stem,
                            identity(other_root), children=tuple(models(imported, branch))))
        return rows
    from .single_tab import _split
    def display_name(part):
        return part_identity.name(part) if _split(root) else assembly.label(part, doc)

    def occurrences(owner, path=(), anchor=None):
        rows = []
        members = constraints.joints(owner)
        if members:
            refs = tuple(identity(item) for item in path)
            group = constraints.group_for(constraints.solver_for(owner))
            children = tuple(Row(('constraint', identity(joint), refs), 'constraint',
                                 joint.Label, identity(joint)) for joint in members)
            rows.append(Row(('constraints', identity(owner), refs), 'constraints',
                            'Assembly constraints', identity(group), children=children))
        for link in owner.Group:
            if link.TypeId != 'App::Link':
                continue
            route = (*path, link)
            refs = tuple(identity(item) for item in route)
            target = link.LinkedObject
            rows.append(Row(('occurrence', refs), 'occurrence',
                            display_name(target), identity(target), refs,
                            ((anchor.Document.Name, anchor.Name, hierarchy.subname(route)) if anchor
                             else (doc.Name, root.Name, hierarchy.subname(route))),
                            tuple(occurrences(target, route, anchor)),
                            anchor=identity(anchor) if anchor else (),
                            family=(link.PlusTargetPartId,) if 'PlusTargetPartId' in link.PropertiesList else ()))
        return rows
    assembly_rows = ()
    if assembly_root is not None:
        anchor = None if assembly_path else assembly_root
        assembly_rows = (Row(('assembly', identity(assembly_root)), 'assembly',
                             display_name(assembly_root), identity(assembly_root),
                             tuple(identity(item) for item in assembly_path),
                             (doc.Name, root.Name, hierarchy.subname(assembly_path)) if assembly_path
                             else (assembly_root.Document.Name, assembly_root.Name, ''),
                             tuple(occurrences(assembly_root, assembly_path, anchor))),)
    def history_row(obj, label=None, children=()):
        if active is None:
            sub = root.Origin.Name + '.'
            if obj != root.Origin:
                sub += obj.Name + '.'
        else:
            sub = hierarchy.subname(active_path)
            sub += ''.join(member.Name + '.' for member in document.owned_path(active, obj))
        shown = history_visible(active, obj) if active is not None else bool(obj.Visibility)
        if active is not None and 'ExtrudeSolids' in obj.PropertiesList:
            from .extrude_outputs import others
            shown = aggregate_visibility([shown, *(history_visible(active, part) for part in others(obj))])
        return Row(('history', identity(obj)), 'history', label or obj.Label, identity(obj),
                   selection=((doc.Name, root.Name, sub) if active is None or active_path
                              else (active.Document.Name, active.Name, sub)),
                   children=children, visible=shown)
    history_doc = active.Document if active and _split(root) else doc
    from .history_operations import automatic_name
    from .measurements import is_measurement
    history = []
    counts = {}
    ordered = document.history_rows(history_doc, active)
    for obj in ordered:
        row = history_row(obj)
        if active is not None:
            row = replace(row, technical=automatic_name(obj, counts))
        history.append(row)
    if active is not None and getattr(active, 'PlusHistoryGroups', ()):
        from .history_groups import groups
        by_ref = {row.ref: row for row in history}
        presentation = {}
        for name, members in groups(active, ordered):
            children = tuple(by_ref[identity(obj)] for obj in members)
            first = children[0]
            group = replace(first, key=('feature_group', first.ref), kind='feature_group',
                            label=name, technical='', children=children)
            presentation[first.ref] = replace(group, visible=history_row_visible(active, group))
            presentation.update({row.ref: None for row in children[1:]})
        history = [row for row in (presentation.get(row.ref, row) for row in history) if row is not None]
    measures = [row for row in history if is_measurement(lookup(row.ref))]
    if len(measures) > 1:
        position = history.index(measures[0])
        history = [row for row in history if row not in measures]
        history.insert(position, replace(measures[0], key=('measurements', identity(active)),
                       kind='measurement_group', label='Measurements ('+str(len(measures))+')',
                       children=tuple(measures), selection=(),
                       visible=aggregate_visibility(row.visible for row in measures)))
    if active is not None:
        features = {obj.Role: obj for obj in active.Origin.OriginFeatures}
        roles = ('X_Axis', 'Y_Axis', 'Z_Axis', 'XY_Plane', 'XZ_Plane', 'YZ_Plane')
        def group(label, children):
            row = history_row(active.Origin, label, children)
            return replace(row, key=('history-group', identity(active.Origin), label),
                           kind='history_group', visible=aggregate_visibility(c.visible for c in children))
        point = next(obj for obj in features.values() if obj.TypeId == 'App::Point')
        axes = group('Axes', tuple(history_row(features[role], role.replace('_', ' ')) for role in roles[:3]))
        planes = group('Planes', tuple(history_row(features[role], role.replace('_', ' ')) for role in roles[3:]))
        history.insert(0, group('Coordinate System', (history_row(point, 'Origin'), axes, planes)))
        history.insert(0, Row(('history-component', identity(active)), 'history_component',
                              part_identity.name(active), identity(active),
                              tuple(identity(item) for item in active_path), number=part_identity.number(active)))
    if _split(root):
        parts = tuple(Row(('model', (), identity(part)), 'model', part_identity.name(part),
                          identity(part)) for part in external.available_definitions(root))
    else:
        parts = tuple(models(external.catalog(doc)))
    return (parts, instance_rows(assembly_rows, condensed), tuple(history))


def _union_output(obj):
    from . import boolean
    return boolean.is_boolean(obj) and boolean.settings(obj)['kind'] == 'Union'


def _solid_transform(obj):
    return obj.TypeId == 'PartDesign::FeaturePython' and bool(getattr(obj, 'TransformGroup', None))


def history_visible(definition, obj):
    """Visibility within the component, independent of catalog/occurrence hiding."""
    route = document.owned_path(definition, obj)
    drawing = _panel._sketch_drawing if _panel is not None else None
    if drawing is not None and drawing.definition == definition and drawing.sketch == obj:
        return True  # Native Sketcher draws an edit overlay while TempoVis hides the saved shape.
    return route is not None and all(member.Visibility and not (
        drawing is not None and drawing.definition == definition and drawing.hides(member)) for member in route)


def aggregate_visibility(states):
    states = tuple(states)
    return True if all(s is True for s in states) else False if all(s is False for s in states) else 'mixed'


def history_group_members(definition, row):
    drawing = _panel._sketch_drawing if _panel is not None else None
    edited = drawing.sketch if drawing is not None and drawing.definition == definition else None
    return {lookup(child.ref): tuple(obj for obj in history_targets(definition, child) if obj != edited)
            for child in row.children}


def history_targets(definition, row):
    obj = lookup(row.ref)
    if row.kind == 'feature_group':
        return tuple(dict.fromkeys(obj for targets in history_group_members(definition, row).values()
                                  for obj in targets))
    if row.kind == 'measurement_group':
        return tuple(dict.fromkeys(obj for child in row.children for obj in history_targets(definition, child)))
    if row.kind == 'history':
        from .history_groups import member_targets
        return member_targets(obj)
    if (row.kind != 'history_group' or obj != definition.Origin
            or row.key != ('history-group', identity(obj), row.label)):
        raise ValueError('Choose an item in the edited component History')
    if row.label == 'Coordinate System':
        return (obj, *obj.OriginFeatures)
    types = {'Axes': 'App::Line', 'Planes': 'App::Plane'}
    if row.label not in types:
        raise ValueError('Unknown coordinate system group')
    return tuple(feature for feature in obj.OriginFeatures if feature.TypeId == types[row.label])


def history_row_visible(definition, row):
    targets = history_targets(definition, row)
    if row.kind == 'history_group' and row.label == 'Coordinate System':
        targets = targets[1:]
    return aggregate_visibility(history_visible(definition, obj) for obj in targets)


def history_will_show(row, state):
    return state is False if row.kind == 'feature_group' else state is not True


def history_eye_action(row, shown):
    if row.kind == 'feature_group':
        return (('Show ' if history_will_show(row, shown) else 'Hide ') + row.label
                + (' (partially visible)' if shown == 'mixed' else ''))
    if row.kind in ('history_group', 'measurement_group'):
        return (('Hide all ' if shown is True else 'Show all ') + row.label
                + (' (partially visible)' if shown == 'mixed' else ''))
    return ('Hide ' if shown else 'Show ') + row.label


def _eye_icon(shown, color):
    pixmap = QtGui.QPixmap(24, 24)
    pixmap.fill(QtCore.Qt.transparent)
    painter = QtGui.QPainter(pixmap)
    painter.setRenderHint(QtGui.QPainter.Antialiasing)
    color = QtGui.QColor(color)
    if not shown:
        color.setAlpha(145)
    painter.setPen(QtGui.QPen(color, 1.6))
    path = QtGui.QPainterPath()
    path.moveTo(3, 12)
    path.cubicTo(7, 5, 17, 5, 21, 12)
    path.cubicTo(17, 19, 7, 19, 3, 12)
    painter.drawPath(path)
    painter.setBrush(color)
    if shown == 'mixed':
        painter.drawLine(9, 12, 15, 12)
    else:
        painter.drawEllipse(QtCore.QPointF(12, 12), 2.5, 2.5)
    if not shown:
        painter.setCompositionMode(QtGui.QPainter.CompositionMode_Clear)
        painter.setPen(QtGui.QPen(QtCore.Qt.transparent, 4))
        painter.drawLine(4, 20, 20, 4)
        painter.setCompositionMode(QtGui.QPainter.CompositionMode_SourceOver)
        painter.setPen(QtGui.QPen(color, 1.6))
        painter.drawLine(4, 20, 20, 4)
    painter.end()
    return QtGui.QIcon(pixmap)


class ComponentTabBar(QtWidgets.QTabBar):
    def minimumTabSizeHint(self, index):
        size = self.tabSizeHint(index)
        selected_font = QtGui.QFont(self.font())
        selected_font.setBold(True)
        metrics = (self.fontMetrics(), QtGui.QFontMetrics(selected_font))
        width = max((metric.horizontalAdvance(self.tabText(i))
                     for metric in metrics for i in range(self.count())), default=0)
        option = QtWidgets.QStyleOptionTab()
        option.initFrom(self)
        option.shape = self.shape()
        option.rect = QtCore.QRect(QtCore.QPoint(), size)
        text_rect = self.style().subElementRect(QtWidgets.QStyle.SE_TabBarTabText, option, self)
        padding = max(0, size.width() - text_rect.width())
        size.setWidth(width + padding)
        return size

    def tabSizeHint(self, index):
        size = super().tabSizeHint(index)
        width = max((self.fontMetrics().horizontalAdvance(self.tabText(i))
                     for i in range(self.count())), default=0)
        size.setWidth(width + 40)
        return size


class _Delegate(QtWidgets.QStyledItemDelegate):
    def paint(self, painter, option, index):
        selected = bool(option.state & QtWidgets.QStyle.State_Selected)
        if index.data(_ACTIVE):
            option = QtWidgets.QStyleOptionViewItem(option)
            option.state &= ~QtWidgets.QStyle.State_Selected
        super().paint(painter, option, index)
        if index.column() == 1 and index.model().columnCount() == 2 and not self.parent().isHeaderHidden():
            painter.save()
            painter.setPen(option.palette.mid().color())
            painter.drawLine(option.rect.topRight(), option.rect.bottomRight())
            painter.restore()
        if selected or index.data(_EDITED):
            painter.save()
            pen = QtGui.QPen(option.palette.highlight().color(), 2)
            if not index.data(_EDITED):
                pen.setStyle(QtCore.Qt.DotLine)
            painter.setPen(pen)
            painter.drawRect(option.rect.adjusted(1, 1, -2, -2))
            painter.restore()


class _HistoryDelegate(_Delegate):
    """Qt handles the second click, double-click cancellation and editor lifetime."""
    def createEditor(self, parent, option, index):
        tree = self.parent()
        if index.column() != tree.NICKNAME or not index.data(_ROLE).technical:
            return None
        try:
            commit = tree.panel.nickname_commit(index.data(_ROLE))
        except (ValueError, RuntimeError, ReferenceError, OSError) as error:
            tree.panel._message(str(error))
            return None
        editor = QtWidgets.QLineEdit(parent)
        editor.setObjectName('HistoryNicknameEditor')
        editor.setPlaceholderText(index.siblingAtColumn(tree.FEATURE_NAME).data())
        editor.save_nickname = commit
        return editor

    def setEditorData(self, editor, index):
        # Background icon and visibility refreshes must not replace typed text.
        if not editor.property('initialized'):
            editor.setText(index.data())
            editor.selectAll()
            editor.setProperty('initialized', True)

    def setModelData(self, editor, model, index):
        try:
            editor.save_nickname(editor.text())
        except (ValueError, RuntimeError, ReferenceError, OSError) as error:
            self.parent().panel._message(str(error))


class HistoryTree(QtWidgets.QTreeWidget):
    """Insert selected features together in the same History tree."""
    # The leading tree column owns the icon, indentation and disclosure arrow.
    NICKNAME, FEATURE_NAME = 0, 3

    def __init__(self, panel):
        super().__init__()
        self.panel = panel
        self.payload = None
        self._group_press = None
        self._drop_model = None
        self._drop_checks = {}
        self.drag_point = QtCore.QPoint()
        self.setDragDropMode(QtWidgets.QAbstractItemView.DragOnly)
        self._drag_scroll = QtCore.QTimer(self)
        self._drag_scroll.setInterval(60)
        self._drag_scroll.timeout.connect(self._scroll_drag)
        self.setHeaderLabels(['Nickname', '', 'Layer', 'Feature name'])
        header = self.header()
        header.setStretchLastSection(False)
        header.setMinimumSectionSize(28)
        header.setSectionResizeMode(1, QtWidgets.QHeaderView.Fixed)
        header.setSectionResizeMode(self.FEATURE_NAME, QtWidgets.QHeaderView.Stretch)
        self.setColumnWidth(1, 28)
        self._nickname_width = self.fontMetrics().horizontalAdvance('Extrude 01 (new body)') + 48
        self._auto_width = self._nickname_width
        self.setColumnWidth(self.NICKNAME, self._auto_width)
        header.moveSection(1, 0)
        header.moveSection(self.FEATURE_NAME, 2)
        header.setSectionsMovable(False)
        self.setColumnHidden(2, True)
        self.setTreePosition(self.NICKNAME)
        self.headerItem().setToolTip(self.FEATURE_NAME, 'Automatic name in component history order')
        self.headerItem().setToolTip(self.NICKNAME, 'Double-click to open. Click a selected nickname or press F2 to rename.')

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Leave room for the automatic name in a narrow dock. Respect manual header drags.
        if (self.columnWidth(self.NICKNAME) == getattr(self, '_auto_width', None)
                and not self.isColumnHidden(self.FEATURE_NAME)):
            self._auto_width = min(self._nickname_width, max(85, self.viewport().width() // 2 - 10))
            self.setColumnWidth(self.NICKNAME, self._auto_width)

    def feature_columns(self, active):
        self.setHeaderHidden(not active)
        self.setColumnHidden(1, not active)
        self.setColumnHidden(self.FEATURE_NAME, not active)

    def drawRow(self, painter, option, index):
        row = index.siblingAtColumn(0).data(_ROLE)
        if row is not None and row.kind == 'history_component':
            # The active component uses the eye gutter for its badged icon.
            option = QtWidgets.QStyleOptionViewItem(option)
            option.rect.setLeft(self.columnViewportPosition(1))
            split = self.columnViewportPosition(self.FEATURE_NAME)
            option.rect.setRight(split - 1)
            self.itemDelegate().paint(painter, option, index.siblingAtColumn(self.NICKNAME))
            option.rect.setLeft(split)
            option.rect.setWidth(self.columnWidth(self.FEATURE_NAME))
            self.itemDelegate().paint(painter, option, index.siblingAtColumn(self.FEATURE_NAME))
            return
        super().drawRow(painter, option, index)

    def startDrag(self, actions):
        items = [item for item in self.selectedItems() if item.data(0, _ROLE).kind != 'feature_group']
        if not items:
            return
        if any(not item.flags() & QtCore.Qt.ItemIsDragEnabled for item in items):
            self.panel._message('Select modeling features to reorder together.')
            return
        self._begin_drag(tuple(item.data(0, _ROLE) for item in items))

    def _begin_drag(self, rows):
        try:
            self.payload = self.panel.prepare_history_move(rows)
            self.panel._clear_history_drop_error()
            self._drag_scroll.start()
        except (ValueError, RuntimeError, ReferenceError) as error:
            self.panel._message(str(error))

    def mousePressEvent(self, event):
        self._group_press = None
        point = event.position().toPoint()
        item = self.itemAt(point)
        row = item.data(0, _ROLE) if item is not None else None
        if (event.button() == QtCore.Qt.LeftButton and row is not None and row.kind == 'feature_group'
                and self.columnAt(point.x()) in (self.NICKNAME, self.FEATURE_NAME)
                and point.x() >= self.visualRect(self.indexFromItem(item, 0)).left()):
            # Capture the selected headers before Qt handles the press.
            headers = (row,)
            if item.isSelected():
                headers = tuple(entry.data(0, _ROLE) for entry in self.selectedItems()
                                if entry.data(0, _ROLE).kind == 'feature_group')
            self._group_press = point, headers
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if (self.payload is not None or self._group_press is not None) and not event.buttons() & QtCore.Qt.LeftButton:
            self._finish_drag()
        self.drag_point = event.position().toPoint()
        if self._group_press is not None:
            origin, headers = self._group_press
            if (self.drag_point - origin).manhattanLength() < QtWidgets.QApplication.startDragDistance():
                return
            self._group_press = None
            self._begin_drag(headers)
        elif self.payload is None:
            super().mouseMoveEvent(event)  # Qt owns the drag threshold and multiselection gesture.
        if self.payload is not None:
            self.viewport().update()
            event.accept()

    def _drop_target(self, point, sequence, *, whole_group=False):
        width = self.viewport().width()
        def line(y, x=0):
            return QtCore.QRect(x, y, width - x, 2)

        target = self.itemAt(point)
        if target is None:
            return len(sequence), None, line(point.y())
        row = target.data(0, _ROLE)
        rect = self.visualItemRect(target)
        header = target if row.kind == 'feature_group' else target.parent()
        if header is not None and header.data(0, _ROLE).kind == 'feature_group':
            group = _history_group_ref(header.data(0, _ROLE))
            after = point.y() > rect.center().y()
            if whole_group:
                if not after:
                    return sequence.index(group[1][0]), None, line(self.visualItemRect(header).top())
                last = header.child(header.childCount() - 1) if header.isExpanded() else header
                return sequence.index(group[1][-1]) + 1, None, line(self.visualItemRect(last).bottom())
            if target == header:
                if point.y() < rect.top() + max(4, rect.height() // 5):
                    return sequence.index(group[1][0]), None, line(rect.top())
                guide = QtCore.QRect(1, rect.top(), width - 2, rect.height())
                return sequence.index(group[1][-1]) + 1, group, guide
            indent = self.visualRect(self.indexFromItem(target, 0)).left()
            return sequence.index(row.ref) + int(after), group, line(rect.bottom() if after else rect.top(), indent)

        while target.parent() is not None:
            target = target.parent()
        rect = self.visualItemRect(target)
        index = self.indexOfTopLevelItem(target)
        if point.y() > rect.center().y():
            last = target
            while last.isExpanded() and last.childCount():
                last = last.child(last.childCount() - 1)
            index += 1
            y = self.visualItemRect(last).bottom()
        else:
            y = rect.top()
        following = (self.topLevelItem(i).data(0, _ROLE).ref for i in range(index, self.topLevelItemCount()))
        position = next((sequence.index(ref) for ref in following if ref in sequence), len(sequence))
        return position, None, line(y)

    def _drop_blocked(self, position, group):
        payload = self.payload
        key = position, group
        if key not in self._drop_checks:
            try:
                if self._drop_model is None:
                    order = tuple(lookup(ref) for ref in payload.sequence)
                    selected = {lookup(ref) for ref in payload.selected}
                    groups = tuple(_resolve_history_group(record) for record in payload.groups)
                    sources = tuple(_resolve_history_group(record) for record in payload.source_groups)
                    deps = document._history_dependencies(lookup(payload.owner), order)
                    self._drop_model = order, selected, deps, groups, sources
                order, selected, deps, groups, sources = self._drop_model
                destination = _resolve_history_group(group) if group is not None else None
                _, _, warning = document.history_reorder_plan(
                    order, selected, position, deps, groups, destination, whole_groups=sources)
            except (ValueError, RuntimeError, ReferenceError):
                self._drop_checks[key] = True
            else:
                # The single-feature planner can adjust the insertion point without
                # raising an exception. Mark that requested slot as invalid too.
                self._drop_checks[key] = bool(warning)
        return self._drop_checks[key]

    def _scroll_drag(self):
        height = self.viewport().height()
        y = self.drag_point.y()
        direction = -1 if y < 20 else 1 if y >= height - 20 else 0
        if direction:
            bar = self.verticalScrollBar()
            bar.setValue(bar.value() + direction * bar.singleStep())
            self.viewport().update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.payload is not None and self.viewport().rect().contains(self.drag_point):
            try:
                position, group, guide = self._drop_target(
                    self.drag_point, self.payload.sequence, whole_group=bool(self.payload.source_groups))
            except (ValueError, RuntimeError, ReferenceError):
                return  # A document change can invalidate the target during a drag.
            color = (QtGui.QColor('#db6974') if self._drop_blocked(position, group)
                     else self.palette().highlight().color())
            painter = QtGui.QPainter(self.viewport())
            if guide.height() > 2:
                painter.setPen(QtGui.QPen(color, 2))
                painter.drawRect(guide.adjusted(1, 1, -1, -1))
            else:
                painter.fillRect(guide, color)
            painter.end()

    def _finish_drag(self):
        self.payload = None
        self._group_press = None
        self._drop_model = None
        self._drop_checks.clear()
        self._drag_scroll.stop()
        self.setState(QtWidgets.QAbstractItemView.NoState)
        self.viewport().update()

    def mouseReleaseEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            self._group_press = None
        payload = self.payload
        if payload is None or event.button() != QtCore.Qt.LeftButton:
            return super().mouseReleaseEvent(event)
        self._finish_drag()
        event.accept()
        point = event.position().toPoint()
        if not self.viewport().rect().contains(point):
            return
        try:
            position, group, _ = self._drop_target(point, payload.sequence, whole_group=bool(payload.source_groups))
            message = self.panel.move_history(payload, position, group)
            if message:
                self.panel._history_drop_error = (payload.binding, message)
                self.panel._message(message)
                QtCore.QTimer.singleShot(0, lambda: QtWidgets.QMessageBox.warning(self.panel, 'History order', message)
                                         if not self.panel._closed and self.panel._binding == payload.binding else None)
        except (ValueError,RuntimeError,ReferenceError) as error:
            self.panel._history_drop_error = (payload.binding, str(error))
            self.panel._message(str(error))

    def keyPressEvent(self, event):
        if (self.payload is not None or self._group_press is not None) and event.key() == QtCore.Qt.Key_Escape:
            self._finish_drag()
            event.accept()
            return
        super().keyPressEvent(event)

    def hideEvent(self, event):
        self._finish_drag()
        super().hideEvent(event)


class ComponentPanel(QtWidgets.QDockWidget):
    def __init__(self, parent):
        super().__init__('Components', parent)
        self.setObjectName('FreeCADPlusComponentPanel')
        self._closed = False
        self._binding = None
        self._states = []
        self._maps = [{}, {}, {}]
        self._history_expansion = None
        self._updating = False
        self._selecting = False
        self._press = None
        self._clipboard = ()
        self._history_eyes = False
        self._history_group_task = None
        self._history_drop_error = None
        from .history_selection import HiddenPreview, ImageOutline
        self._image_outline = ImageOutline()
        self._history_preview = HiddenPreview()
        self._image_hover = None
        self._feature_scope = None
        self._sketch_drawing = None
        self._sketch_exit_fit = None
        self.refresh_count = 0
        self.tabs = QtWidgets.QTabWidget()
        self.tabs.setTabBar(ComponentTabBar())
        self.tabs.tabBar().installEventFilter(self)
        self.tabs.tabBar().setExpanding(False)
        self.tabs.setStyleSheet('QTabWidget::tab-bar { alignment: left; }')
        self.trees = []
        from .assembly_visibility import AssemblyTree
        for label in ('Models', 'Part Tree', 'History'):
            tree = HistoryTree(self) if label == 'History' else AssemblyTree() if label=='Part Tree' else QtWidgets.QTreeWidget()
            tree.setObjectName('Plus' + label.replace(' ', ''))
            tree.setHeaderHidden(True)
            tree.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
            tree.setUniformRowHeights(True)
            if isinstance(tree, HistoryTree):
                tree.setEditTriggers(QtWidgets.QAbstractItemView.SelectedClicked)
                tree.setItemDelegate(_HistoryDelegate(tree))
            else:
                tree.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
                tree.setItemDelegate(_Delegate(tree))
            tree.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
            tree.viewport().installEventFilter(self)
            tree.installEventFilter(self)
            tree.itemSelectionChanged.connect(lambda t=tree: self._selection_changed(t))
            tree.itemDoubleClicked.connect(self._edit_clicked)
            tree.customContextMenuRequested.connect(lambda point, t=tree: self._menu(t, point))
            tree.itemChanged.connect(self._visibility_changed)
            if label == 'History':
                tree.itemExpanded.connect(self._remember_history_expansion)
                tree.itemCollapsed.connect(self._remember_history_expansion)
            if label == 'Part Tree':
                # Double-click edits a component; only the disclosure arrow
                # changes its expansion. Condensed groups are handled below.
                tree.setExpandsOnDoubleClick(False)
                page = QtWidgets.QWidget()
                layout = QtWidgets.QVBoxLayout(page)
                layout.setContentsMargins(0, 0, 0, 0)
                layout.setSpacing(4)
                from . import assembly_ui
                assembly_ui.configure(self, page, tree)
                layout.addWidget(tree)
                assembly_ui.add_tools(self, page, tree)
                self.tabs.addTab(page, 'Assembly')
            elif label == 'History':
                tree.itemClicked.connect(self._pick_history_row)
                page = QtWidgets.QWidget()
                layout = QtWidgets.QVBoxLayout(page)
                layout.setContentsMargins(0, 0, 0, 0)
                layout.setSpacing(4)
                self.group_history = QtWidgets.QPushButton('Group History Items…')
                self.group_history.setObjectName('PlusGroupHistoryItems')
                self.group_history.clicked.connect(self._group_history_items)
                layout.addWidget(self.group_history, alignment=QtCore.Qt.AlignRight)
                layout.addWidget(tree)
                self.tabs.addTab(page, 'History')
            else:
                self.tabs.addTab(tree, 'Parts')
            if label != 'History':
                component_columns.configure(self, tree, label == 'Part Tree')
            self.trees.append(tree)
        self.message = QtWidgets.QLabel()
        self.message.setWordWrap(True)
        self.message.hide()
        content = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.tabs)
        self.plm_legend = component_columns.status_legend(content)
        layout.addWidget(self.plm_legend)
        self.plm_legend.hide()
        self.tabs.currentChanged.connect(self._update_plm_legend)
        self.tabs.currentChanged.connect(self._preview_history)
        self.visibilityChanged.connect(self._preview_history)
        from .collection_panel import Files
        self.files = Files(self, layout)
        layout.addWidget(self.message)
        self._recovery = False
        self._recovery_details = ''
        from .layer_ui import LayerController
        self.layers = LayerController(self)
        self.recovery_actions = QtWidgets.QWidget()
        recovery_buttons = QtWidgets.QHBoxLayout(self.recovery_actions)
        inspect = QtWidgets.QPushButton('Inspect import…')
        inspect.clicked.connect(lambda: QtWidgets.QMessageBox.information(self, 'Import needs attention',
                                    self.message.text() + '\n\n' + self._recovery_details))
        retry = QtWidgets.QPushButton('Retry'); retry.clicked.connect(self.refresh)
        recovery_buttons.addWidget(inspect); recovery_buttons.addWidget(retry)
        self.recovery_actions.hide(); layout.addWidget(self.recovery_actions)
        self.setWidget(content)
        self._timer = QtCore.QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.refresh)
        self._mdi = None
        self._document_area()
        App.addDocumentObserver(self)
        Gui.addDocumentObserver(self)
        Gui.Selection.addObserver(self)
        editing.add_context_observer(self.schedule)
        # Some Part creation dialogs have no native getInEdit object. Listen to
        # the existing task-view signal as well, without polling every GUI tick.
        self._task_views = [widget for widget in parent.findChildren(QtWidgets.QWidget)
                            if widget.inherits('Gui::TaskView::TaskView')]
        for widget in self._task_views:
            QtCore.QObject.connect(widget, QtCore.SIGNAL('taskUpdate()'), self._part_dialog_updated)
        self.refresh()

    def toggle_history_visibility(self, row):
        self.toggle_history_rows(row, (row,))

    def toggle_history_rows(self, row, rows):
        doc, obj = self._checked(row)
        definition, path = self._context(doc, self._binding[1])
        from . import sketch_task, plane_task, extrude_task, feature_visibility, history_groups
        placement = sketch_task._active or plane_task._active
        extrude = extrude_task._active
        if placement is not None:
            placement.check()
            if placement.doc != doc or placement.definition != definition:
                raise ValueError('Use History for the component being edited')
        if extrude is not None:
            extrude.check()
            if extrude.doc != doc or extrude.owner != definition:
                raise ValueError('Use History for the component being edited')
        native = Gui.getDocument(doc.Name).getInEdit()
        if native is not None and document.owned_path(definition, native.Object) is None:
            raise ValueError('Use History for the component being edited')
        if placement is None and extrude is None and native is None and not Gui.Control.activeDialog():
            self._clipboard_guard()
        shown = history_will_show(row, history_row_visible(definition, row))
        session = feature_visibility.session_for(definition)
        snapshot = {}
        if any(selected.kind == 'feature_group' for selected in rows):
            snapshot = session.history_group_visibility if session is not None else None
            if snapshot is None:
                snapshot = history_groups.visibility_snapshot(definition)
        updated_snapshot = dict(snapshot)
        targets = {}
        for selected in rows:
            _, selected_obj = self._checked(selected)
            route = document.owned_path(definition, selected_obj)
            if selected.kind not in ('history', 'history_group', 'measurement_group', 'feature_group') or not route:
                raise ValueError('Choose items in the edited component History')
            sub = hierarchy.subname(path) + ''.join(member.Name + '.' for member in route)
            expected = ((doc.Name, document.validate(doc).Name, sub) if path
                        else (definition.Document.Name, definition.Name, sub))
            if selected.kind != 'measurement_group' and selected.selection != expected:
                raise ValueError('The edited component changed; select the items again')
            if selected.kind == 'feature_group':
                members_targets = history_groups.visibility_targets(
                    updated_snapshot, history_group_members(definition, selected), shown,
                    lambda target: history_visible(definition, target))
            else:
                members_targets = history_targets(definition, selected)
            targets.update(dict.fromkeys(members_targets))
        routes = tuple(document.owned_path(definition, target) for target in targets)
        if any(not target_route for target_route in routes):
            raise ValueError('The edited component changed; select the item again')
        label = row.label if len(rows) == 1 else 'selected History items'
        action = ('Show ' if shown else 'Hide ') + label

        def change():
            if placement is not None:
                placement.origin_visibility.toggle_many(routes, shown, label)
                return
            if extrude is not None:
                extrude.presentation.toggle_many(routes, shown, label)
                extrude.refresh_visibility()
                return
            if self._sketch_drawing is not None:
                self._sketch_drawing.toggle_many(routes, shown, label)
                return
            for target_route in routes:
                if shown:
                    # Reveal native containers, never the definition/catalog or another occurrence.
                    for member in target_route[:-1]:
                        member.Visibility = True
                target_route[-1].Visibility = shown
        if session is not None:
            session.toggle(routes, shown)
            if updated_snapshot != snapshot:
                session.history_group_visibility = updated_snapshot
            if extrude is not None:
                extrude.refresh_visibility()
            if self._sketch_drawing is not None:
                drawing = self._sketch_drawing
                drawing.restore()
                for target_route in routes:
                    for member in (target_route if shown else target_route[-1:]):
                        drawing.masked.pop(member, None)
                drawing.apply()
        elif updated_snapshot != snapshot or (routes and not (placement or extrude or self._sketch_drawing)):
            with document.visibility_transaction(obj.Document, action):
                change()
                if updated_snapshot != snapshot:
                    history_groups.save_visibility(definition, updated_snapshot)
        else:
            change()
        self._refresh_history_eyes(definition)
        self.refresh()

    def _refresh_history_eyes(self, definition):
        # Native drawing keeps a transaction open: update only existing eye
        # decorations, not the ownership tree while its graph is being edited.
        blocker = QtCore.QSignalBlocker(self.trees[2])
        for item in self._maps[2].values():
            row = item.data(0, _ROLE)
            if row.kind == 'history_component':
                continue
            try:
                shown = history_row_visible(definition, row)
            except (ValueError, RuntimeError, ReferenceError):
                continue
            item.setIcon(1, _eye_icon(shown, self.trees[2].palette().text().color()))
            action = history_eye_action(row, shown)
            item.setToolTip(1, action)
            item.setData(1, QtCore.Qt.AccessibleTextRole, action)

    def _toggle_history_eye(self, item):
        if item.data(0, _ROLE).kind == 'history_component':
            return
        try:
            items = self.trees[2].selectedItems() if item.isSelected() else (item,)
            if any(self.layers.explain_hidden(member) for member in items):
                return
            self.toggle_history_rows(item.data(0, _ROLE), tuple(member.data(0, _ROLE) for member in items))
        except (ValueError, RuntimeError, ReferenceError) as error:
            self._message(str(error))

    def _keep_document_on_tab_switch(self, index):
        from . import plm_ui
        area = self._document_area()
        model = area.activeSubWindow() if area else None
        workspace = getattr(plm_ui._controller, "workspace", None)
        if model is None or workspace is None or model is workspace:
            return

        def keep_document():
            # Changing a dock page can restore the MDI area's previous focus.
            # Preserve the document only for the Components tab just clicked.
            if (not self._closed and isValid(area) and isValid(model)
                    and area.activeSubWindow() is workspace and self.tabs.currentIndex() == index):
                area.setActiveSubWindow(model)

        QtCore.QTimer.singleShot(0, self, keep_document)

    def eventFilter(self, watched, event):
        if (watched is self.tabs.tabBar() and event.type() == QtCore.QEvent.MouseButtonPress
                and event.button() == QtCore.Qt.LeftButton):
            index = watched.tabAt(event.position().toPoint())
            if index >= 0:
                self._keep_document_on_tab_switch(index)
        if (self.trees and watched in (self.trees[0], self.trees[0].viewport())
                and event.type() in (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress)
                and event.key() == QtCore.Qt.Key_Delete):
            event.accept()  # Native Delete strands links to catalog definitions.
            if event.type() == QtCore.QEvent.KeyPress and not event.isAutoRepeat():
                try:
                    rows = tuple(item.data(0, _ROLE) for item in self.trees[0].selectedItems())
                    if len(rows) != 1:
                        raise ValueError('Select one part in Parts to delete')
                    if not rows[0].ref or rows[0].kind == 'member' or self.files.host():
                        raise ValueError('Use the folder menu for membership or Assembly for placements.')
                    from .part_delete_ui import open_dialog
                    open_dialog(self, rows[0])
                except (ValueError, RuntimeError, ReferenceError) as error:
                    self._message(str(error))
            return True
        if len(self.trees) > 1 and watched in (self.trees[1], self.trees[1].viewport()):
            from .assembly_visibility import event as assembly_eye_event
            if assembly_eye_event(self, watched, event):return True
        if (self.trees and watched in [tree.viewport() for tree in self.trees[::2]]
                and event.type() == QtCore.QEvent.MouseButtonPress
                and event.button() == QtCore.Qt.RightButton):
            # Capture viewport faces before Qt selects the clicked catalog row.
            from .appearance_task import selection_snapshot
            self._appearance_selection = selection_snapshot()
        if (len(self.trees) > 1 and watched in (self.trees[1], self.trees[1].viewport())
                and event.type() in (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress)
                and event.key() == QtCore.Qt.Key_Delete):
            event.accept()  # Never fall through to native definition deletion in Assembly.
            if event.type() == QtCore.QEvent.KeyPress and not event.isAutoRepeat():
                try:
                    rows = tuple(item.data(0, _ROLE) for item in self.trees[1].selectedItems())
                    if len(rows) == 1:
                        self.remove_instance(rows[0])
                    elif rows:
                        from .component_batch import remove_assembly
                        remove_assembly(self, rows)
                except (ValueError, RuntimeError, ReferenceError) as error:
                    self._message(str(error))
            return True
        if self._history_eyes and watched == self.trees[2].viewport():
            if event.type() in (QtCore.QEvent.MouseButtonPress, QtCore.QEvent.MouseButtonRelease,
                                QtCore.QEvent.MouseButtonDblClick):
                tree = self.trees[2]
                item = tree.itemAt(event.pos())
                component_row = item is not None and item.data(0, _ROLE).kind == 'history_component'
                if item and event.button() == QtCore.Qt.LeftButton and tree.columnAt(event.pos().x()) == 2:
                    if event.type() == QtCore.QEvent.MouseButtonRelease:
                        self.layers.history_action(item)
                    return True
                if (item and not component_row and event.button() == QtCore.Qt.LeftButton
                        and tree.columnAt(event.pos().x()) == 1):
                    if event.type() in (QtCore.QEvent.MouseButtonPress, QtCore.QEvent.MouseButtonDblClick):
                        self._toggle_history_eye(item)
                    return True
                if (item and not component_row and event.button() == QtCore.Qt.LeftButton
                        and tree.columnAt(event.pos().x()) in (HistoryTree.NICKNAME, HistoryTree.FEATURE_NAME)
                        and event.pos().x() >= tree.visualItemRect(item).left()):
                    from .selection_list import feature_picker_active, pick_intent
                    if feature_picker_active():
                        if event.type() == QtCore.QEvent.MouseButtonPress:
                            row = item.data(0, _ROLE)
                            if row.kind not in ('history_group', 'measurement_group', 'feature_group'):
                                try:
                                    _, obj = self._checked(row)
                                    with pick_intent(bool(event.modifiers() & QtCore.Qt.ShiftModifier)):
                                        from .measurement_task import route_selection
                                        selection=row.selection or (obj.Document.Name, obj.Name, '')
                                        if not route_selection(*selection):
                                            Gui.Selection.clearSelection()
                                            Gui.Selection.addSelection(*selection)
                                except (ValueError, RuntimeError, ReferenceError) as error:
                                    self._message(str(error))
                        return True
        if (len(self.trees) > 2 and watched == self.trees[2]
                and event.type() in (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress)
                and (event.key() == QtCore.Qt.Key_Menu or
                     (event.key() == QtCore.Qt.Key_F10 and event.modifiers() == QtCore.Qt.ShiftModifier))):
            event.accept()
            item = watched.currentItem()
            if item is not None and event.type() == QtCore.QEvent.KeyPress and not event.isAutoRepeat():
                watched.scrollToItem(item)
                self._menu(watched, watched.visualItemRect(item).center())
            return True
        if self._history_eyes and watched == self.trees[2] and event.type() in (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress):
            if (event.key() == QtCore.Qt.Key_F2 and event.modifiers() == QtCore.Qt.NoModifier
                    and len(watched.selectedItems()) == 1 and not Gui.Control.activeDialog()):
                item = watched.selectedItems()[0]
                if item.data(0, _ROLE).technical:
                    event.accept()
                    if event.type() == QtCore.QEvent.KeyPress and not event.isAutoRepeat():
                        self.edit_nickname(item.data(0, _ROLE))
                    return True
            if (event.key() == QtCore.Qt.Key_Delete and event.modifiers() == QtCore.Qt.NoModifier
                    and not Gui.Control.activeDialog()):
                from .component_batch import remove_history
                rows = [item.data(0, _ROLE) for item in watched.selectedItems()]
                event.accept()
                if event.type() != QtCore.QEvent.KeyPress or event.isAutoRepeat() or not rows:
                    return True
                try:
                    remove_history(self, rows)
                except (ValueError, RuntimeError, ReferenceError, AttributeError, TypeError) as error:
                    self._message(str(error))
                return True
            if self.layers.history_key(event):
                return True
            if event.key() == QtCore.Qt.Key_Space and self.trees[2].currentItem():
                event.accept()
                if event.type() == QtCore.QEvent.KeyPress and not event.isAutoRepeat():
                    self._toggle_history_eye(self.trees[2].currentItem())
                return True
        if (not self._closed and event.type()==QtCore.QEvent.MouseButtonDblClick
                and event.button()==QtCore.Qt.LeftButton and not event.modifiers()
                and any(watched is state.get('viewport') for _,state in self._states)):
            from . import viewport_edit
            if viewport_edit.double_click(watched,event):return True
        if not self._closed and event.type() == QtCore.QEvent.Paint:
            for _, state in self._states:
                if (watched == state.get('viewport') and state.get('fade_pending')
                        and not state.get('fade_retried')):
                    # One retry after native linked snapshots have had a draw.
                    # Further paints do not poll/rebuild the panel if still unavailable.
                    state['fade_retried'] = True
                    if not self._timer.isActive():
                        self._timer.start(0)
                    break
        if (len(self.trees) > 1 and watched in (self.trees[1], self.trees[1].viewport())
                and event.type() in (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress)
                and (event.matches(QtGui.QKeySequence.Copy) or event.matches(QtGui.QKeySequence.Paste))):
            event.accept()  # Keep the native global document clipboard out of this tree action.
            if event.type() == QtCore.QEvent.KeyPress:
                try:
                    rows = tuple(item.data(0, _ROLE) for item in self.trees[1].selectedItems())
                    if event.matches(QtGui.QKeySequence.Copy):
                        self.copy_rows(rows)
                    elif len(rows) == 1:
                        self.paste_row(rows[0])
                    else:
                        raise ValueError('Select one file or component as the Paste destination')
                except (ValueError, RuntimeError, ReferenceError) as error:
                    self._message(str(error))
            return True
        if event.type() in (QtCore.QEvent.MouseButtonPress, QtCore.QEvent.MouseButtonDblClick):
            tree = next((t for t in self.trees if t.viewport() == watched), None)
            if tree and event.button() == QtCore.Qt.LeftButton:
                item = tree.itemAt(event.pos())
                row = item.data(0, _ROLE) if item else None
                token = (self._current(), row.key, row.ref) if row else None
                if event.type() == QtCore.QEvent.MouseButtonDblClick:
                    if token is None or token != self._press:
                        return True
                else:
                    self._press = token
        return super().eventFilter(watched, event)

    def schedule(self, *args):
        for _, state in self._states:
            state['fade_retried'] = False
        if not self._closed and not self._timer.isActive():
            self._timer.start(0)

    # Coalesce native bursts. No polling or rebuilding trees on paint/selection.
    slotCreatedObject = schedule
    slotDeletedObject = schedule
    slotChangedObject = schedule
    slotRecomputedDocument = schedule
    slotCommitTransaction = schedule
    slotAbortTransaction = schedule
    slotUndoDocument = schedule
    slotRedoDocument = schedule
    slotActivateDocument = schedule
    slotRelabelDocument = schedule
    slotChangedDocument = schedule

    def begin_feature_task(self, token):
        self._sketch_exit_fit = None
        # Overlapping placement/native stages share one saved tab. Refreshes
        # never force it again, so users can browse other tabs during a task.
        current = self._current()
        if current is None or self._closed:
            return
        self._sync_feature_scope(current)
        if self._feature_scope is None:
            self._feature_scope = (current, self.tabs.currentIndex(), set())
            self.tabs.setCurrentIndex(2)
        self._feature_scope[2].add(token)

    def end_feature_task(self, token):
        if self._feature_scope is None or token not in self._feature_scope[2]:
            return
        self._feature_scope[2].discard(token)
        if not self._feature_scope[2]:
            self._restore_feature_tab()

    def _restore_feature_tab(self):
        if self._feature_scope is not None:
            previous = self._feature_scope[1]
            self._feature_scope = None
            self.tabs.setCurrentIndex(previous)

    def _sync_feature_scope(self, current):
        if self._sketch_drawing is not None:
            drawing = self._sketch_drawing
            try:
                matches = (current == drawing.binding and
                           self._context(*current)[0] == drawing.definition)
            except (ValueError, RuntimeError, ReferenceError):
                matches = False
            if not matches:
                self._restore_sketch_coordinates()
            else:
                drawing.apply()
        if self._feature_scope is not None and self._feature_scope[0] != current:
            self._restore_feature_tab()

    def _restore_sketch_coordinates(self):
        drawing = self._sketch_drawing
        self._sketch_drawing = None
        if drawing is not None:
            drawing.restore()

    def slotInEdit(self, view):
        if view.Object.isDerivedFrom('Part::Feature'):
            self.begin_feature_task(view.Object)
        current = self._current()
        if current is not None and view.Object.isDerivedFrom('Sketcher::SketchObject'):
            try:
                definition, _ = self._context(*current)
                if definition is not None and document.owned_path(definition, view.Object) is not None:
                    from .sketch_visibility import Drawing
                    self._restore_sketch_coordinates()
                    self._sketch_drawing = Drawing(definition, view.Object, current)
            except (ValueError, RuntimeError, ReferenceError):
                self._restore_sketch_coordinates()
        self.schedule()

    def slotResetEdit(self, view):
        drawing = self._sketch_drawing
        if self._sketch_drawing is not None and self._sketch_drawing.sketch == view.Object:
            self._restore_sketch_coordinates()
        else:
            drawing = None
        self.end_feature_task(view.Object)
        self.schedule()
        if drawing is not None:
            try:
                context = self._context(*drawing.binding)
                if context[0] != drawing.definition:
                    return
                token = (drawing.binding, context, identity(drawing.sketch))
                self._sketch_exit_fit = token
                # Native resetEdit still owns its viewer and transaction here.
                # Fit after camera restoration, coordinate restoration and layout.
                QtCore.QTimer.singleShot(0, lambda: self._fit_exited_sketch(token))
            except (ValueError, RuntimeError, ReferenceError):
                pass

    def _fit_exited_sketch(self, token):
        if self._closed or self._sketch_exit_fit is not token:
            return
        self._sketch_exit_fit = None
        binding, context, ref = token
        try:
            if (self._current() != binding or self._context(*binding) != context
                    or Gui.getDocument(binding[0].Name).getInEdit() is not None
                    or Gui.Control.activeDialog()):
                return
            sketch = lookup(ref)
            if (document.owned_path(context[0], sketch) is not None
                    and sketch.GeometryCount and not sketch.Shape.isNull()):
                binding[1].fitAll()
        except (ValueError, RuntimeError, ReferenceError):
            pass  # The sketch or its view may have closed before the queued fit.

    def _part_dialog_updated(self):
        # Control updates its active-dialog pointer after TaskView emits this
        # signal. Inspect only after that native show/remove call has unwound.
        QtCore.QTimer.singleShot(0, self._sync_part_dialog)

    def _sync_part_dialog(self):
        if self._closed:
            return
        dialog = Gui.Control.activeTaskDialog()
        widgets = dialog.getDialogContent() if dialog is not None else ()
        feature = any(child.metaObject().className().startswith(('PartGui::', 'PartDesignGui::'))
                      for widget in widgets for child in [widget, *widget.findChildren(QtWidgets.QWidget)])
        if feature:
            self.begin_feature_task('native-part-dialog')
        else:
            self.end_feature_task('native-part-dialog')

    def slotDeletedDocument(self, doc):
        owner = getattr(doc, 'Document', doc)
        if self._sketch_exit_fit is not None:
            binding, _, ref = self._sketch_exit_fit
            if owner == binding[0] or owner.Name == ref[0]:
                self._sketch_exit_fit = None
        if self._sketch_drawing is not None and owner in (
                self._sketch_drawing.binding[0], self._sketch_drawing.definition.Document):
            self._restore_sketch_coordinates()
        if self._feature_scope is not None and self._feature_scope[0][0] == owner:
            self._restore_feature_tab()
        self._states = [(bound, state) for bound, state in self._states if bound[0] != owner]
        if self._binding and self._binding[0] == owner:
            self._binding = None
            self._image_outline.clear()
            self._history_preview.clear()
        self._press = None
        self.schedule()

    def addSelection(self, *args):
        self._sync_selection(reveal=True, show_history=True)
        self.layers.selection_changed()

    def removeSelection(self, *args):
        self._sync_selection()
        self.layers.selection_changed()

    setSelection = removeSelection
    clearSelection = removeSelection

    def setPreselection(self, doc, name, sub):
        current = self._current()
        self._image_hover = (current, (doc, name, sub)) if current is not None else None
        self._update_image_outline(current)

    def removePreselection(self, *args):
        if self._image_hover is not None:
            self._image_hover = None
            self._update_image_outline(self._current())

    def _preview_history(self, *_):
        current = self._binding
        if (self._closed or self._recovery or current is None or self._current() != current
                or self.tabs.currentIndex() != 2 or not self.isVisible()
                or Gui.getMainWindow().property('ModelPanelUIMode') == 'Classic'):
            self._history_preview.clear()
            return
        routes = []
        for item in self.trees[2].selectedItems():
            row = item.data(0, _ROLE)
            if row.kind == 'history' and row.visible is False and row.selection:
                routes.append(row.selection)
        self._history_preview.update(current[1], routes)

    def _update_image_outline(self, current, picks=None):
        if (self._closed or self._recovery or current is None or current != self._binding
                or Gui.getMainWindow().property('ModelPanelUIMode') == 'Classic'):
            self._image_outline.clear()
            self._history_preview.clear()
            return
        if picks is None:
            from .history_selection import resolved_picks
            picks = resolved_picks(self._selection_refs())
        hover = self._image_hover[1] if self._image_hover and self._image_hover[0] == current else None
        self._image_outline.update(current[1], picks, preselection=hover)

    def _current(self):
        doc = App.ActiveDocument
        if (doc is None or App.isRestoring() or doc.Restoring
                or not any('PlusFormat' in obj.PropertiesList for obj in doc.Objects)):
            return None
        gui = Gui.getDocument(doc.Name)
        view = gui.activeView() if gui is not None else None
        # Imported documents can be active briefly without owning a 3D view.
        return (doc, view) if view is not None and hasattr(view, 'getActiveObject') else None

    def _forget_view(self, binding):
        if self._sketch_exit_fit is not None and self._sketch_exit_fit[0] == binding:
            self._sketch_exit_fit = None
        self._states = [(bound, state) for bound, state in self._states if bound != binding]
        if self._binding == binding:
            self._history_preview.clear()
            self._binding = None
        self._press = None
        self.schedule()

    def _document_area(self):
        area = Gui.getMainWindow().centralWidget()
        if not isinstance(area, QtWidgets.QMdiArea):
            area = None
        if area is not self._mdi:
            if self._mdi is not None and isValid(self._mdi):
                self._mdi.subWindowActivated.disconnect(self.schedule)
            self._mdi = area
            if area is not None:
                area.subWindowActivated.connect(self.schedule)
        return area

    def _state(self, binding):
        state = next((state for bound, state in self._states if bound == binding), None)
        if state is None:
            state = {'last': {}}
            self._states.append((binding, state))
        area = self._document_area()
        if area is not None and 'window' not in state and binding == self._current():
            # Dock removal/layout changes can temporarily clear activeSubWindow
            # while the native document still owns a valid active view.
            from . import plm_ui
            window = area.activeSubWindow()
            if window is not None and window is not getattr(plm_ui._controller, "workspace", None):
                state['window'] = window
                # Obtain the viewport through Qt's live child tree. The native
                # graphicsView wrapper may outlive its C++ widget during closure.
                viewport = None
                for child in window.widget().findChildren(QtWidgets.QWidget):
                    try:
                        if child.inherits('QOpenGLWidget'):
                            viewport = child
                            break
                    except RuntimeError:
                        continue  # A Qt wrapper queued for invalidation during teardown.
                if viewport is not None:
                    state['viewport'] = viewport
                    viewport.installEventFilter(self)
                state['component_window'] = bool(window.property('FreeCADPlusComponentWindow'))
                window.destroyed.connect(lambda *args: self._forget_view(binding))
        return state

    def _context(self, doc, view):
        root = document.validate(doc)
        unused = isolation.current(view)
        if unused is not None:
            return unused.definition(), ()
        resolved, parent, sub = view.getActiveObject('PlusEdit', False)
        if resolved == root and not sub:
            return None, ()
        if parent == root and sub:
            definition, path = hierarchy.resolve(doc, sub.rstrip('.').split('.'))
            editing.require_loaded(path)
            if resolved == definition:
                return definition, path
        raise ValueError('Select Edit on the file or a component to establish an editing context')

    def refresh(self):
        if self._closed:
            return
        if App.isRestoring() or any(doc.Restoring for doc in App.listDocuments().values()):
            # Native restore pumps GUI events before external links are resolved.
            # Keep the current panel intact and validate only after the graph is ready.
            self._timer.start(50)
            return
        current = self._current()
        if self._image_hover and self._image_hover[0] != current:
            self._image_hover = None
        self._sync_feature_scope(current)
        drawing = None
        if current:
            drawing = Gui.getDocument(current[0].Name).getInEdit()
            drawing = drawing is not None and drawing.Object.isDerivedFrom('Sketcher::SketchObject')
        if current and any(d.HasPendingTransaction for d in App.listDocuments().values()):
            if not drawing:
                return  # Other native operations may have an incomplete ownership graph.
        self._binding = current
        self._recovery = False
        self.recovery_actions.hide()
        from . import plm_ui
        controller = plm_ui._controller
        checkouts = controller.c.checkouts() if controller else {}

        @cache
        def plm_status(part):
            if controller is None:
                return "", None, ""
            row = controller.document_revision(getattr(part, "PlusPartId", None), part.Document.FileName)
            if not row:
                return "", None, ""
            work = checkouts.get(row["part_id"])
            if work and work["revision_id"] == row["id"]:
                owner = "by you" if work["actor_id"] == controller.c.actor else "by another member"
                return row["label"], "checkout", "Checked out " + owner
            status = controller.c.status(row["id"])
            if status == "in_work":
                return row["label"], "draft", "Draft"
            if status == "released":
                return row["label"], "released", "Released"
            return row["label"], "other", status.replace("_", " ").capitalize()

        try:
            if current is None:
                rows = ((), (), ())
                active, path = None, ()
                self._clear_history_drop_error()
                self._message('Open a component document to use Components.')
            else:
                doc, view = current
                self._state(current)  # Own context cleanup for every visited view.
                if hasattr(view, 'setDocumentContext') and view.getActiveObject('SelectionContext') is None:
                    view.setDocumentContext(document.validate(doc))
                try:
                    active, path = self._context(doc, view)
                    pending = self._history_drop_error
                    if pending is not None and (pending[0] != current or self.tabs.currentIndex() != 2):
                        self._clear_history_drop_error()
                        pending = None
                    self._message(pending[1] if pending is not None else '')
                    # Old documents remain navigable so conflicting definitions
                    # can be renamed; saving cannot preserve the conflict.
                    from . import naming
                    try:
                        naming.validate_for_save(doc, writing=False)
                    except ValueError as error:
                        self._message(str(error))
                except ValueError as error:
                    active, path = None, ()
                    self._message(str(error))
                state = self._state(current)
                owner, owner_path = self._assembly_context(current, active, path)
                from .assembly_ui import state as instance_state
                rows = projection(doc, active, path, owner, owner_path, instance_state(self))
                window = state.get('window')
                if window is not None and window.widget() is not None:
                    tab_part = active
                    if not tab_part and not state.get('component_window'):
                        definitions = document.validate(doc).Definitions
                        if len(definitions) == 1:
                            tab_part = definitions[0]
                    label = (component_columns.caption(part_identity.number(tab_part), plm_status(tab_part)[0])
                             if tab_part else doc.Label)
                    if window.property('FreeCADPlusSavedRevision'):
                        owned = tab_part and checkouts.get(getattr(tab_part, "PlusPartId", None))
                        if (not owned or plm_status(tab_part)[1] != "checkout"
                                or owned["actor_id"] != controller.c.actor):
                            label += " | Read-only"
                        window.widget().setWindowTitle(label + ' [*]')
                        window.setWindowTitle(label + ' [*]')
                    else:
                        window.widget().setWindowTitle(label + ' [*]')
                if active and path:
                    self._state(current)['last'][identity(active)] = tuple(identity(o) for o in path)
            rows = (self.files.rows(rows[0]), rows[1], rows[2])
            self._assembly_eye_context = active, path
            self._history_eyes = active is not None
            self.trees[2].feature_columns(self._history_eyes)
            self._updating = True
            self.setUpdatesEnabled(False)
            color = App.ParamGet('User parameter:BaseApp/Preferences/TreeView').GetUnsigned('TreeActiveColor', 1538528255)
            fill = QtGui.QColor((color >> 24) & 255, (color >> 16) & 255, (color >> 8) & 255, color & 255)
            target = tuple(identity(o) for o in path)
            for index, entries in enumerate(rows):
                self._reconcile(index, entries, plm_status)
                for item in self._maps[index].values():
                    row = item.data(0, _ROLE)
                    is_active = bool(active and row.ref == identity(active) and row.kind in ('model', 'member', 'occurrence', 'unused', 'history_component', 'assembly'))
                    is_file = current and not active and row.kind == 'file'
                    font = item.font(0); font.setBold(bool(is_active or is_file or row.kind == 'assembly')); item.setFont(0, font)
                    item.setData(0, _ACTIVE, bool(is_active or is_file))
                    item.setData(0, _EDITED, bool(target and row.kind in ('occurrence', 'assembly') and row.path == target))
                    item.setBackground(0, QtGui.QBrush(fill) if is_active or is_file else QtGui.QBrush())
                    dimmed = (active is not None and not path and
                              (row.kind == 'file' or (row.kind == 'occurrence' and not row.anchor)))
                    item.setForeground(0, QtGui.QBrush(QtGui.QColor(128, 128, 128))
                                       if dimmed else QtGui.QBrush())
                    if row.kind == 'history_component':
                        item.setFont(HistoryTree.FEATURE_NAME, font)
                        item.setBackground(HistoryTree.FEATURE_NAME, item.background(0))
                        item.setData(HistoryTree.FEATURE_NAME, _ACTIVE, is_active)
                    if index < 2:
                        for role in (_ACTIVE, _EDITED):
                            item.setData(1, role, item.data(0, role))
                        if row.kind == 'collection':
                            font.setBold(True)
                        if row.catalog and row.catalog[-1].error:
                            item.setForeground(0, self.palette().brush(QtGui.QPalette.Disabled, QtGui.QPalette.Text))
                        item.setFont(1, font)
                        item.setBackground(1, item.background(0))
                        item.setForeground(1, item.foreground(0))
                    if index == 1 and row.kind in ('occurrence', 'unused'):
                        obj = lookup(row.path[-1]) if row.path else lookup(row.ref)
                        # The saved Part Type always belongs to the incoming occurrence.
                        direct = row.kind == 'unused' or row.path[:-1] == target
                        part_type, shown = display.state(obj)
                        effective, visible = display.resolved(obj, direct=direct)
                        info = item.data(0, _PLM_STATUS)
                        item.setToolTip(0, (info + '\n' if info else '') + 'Part Type: ' + effective + (' (visible only while editing the direct parent)' if part_type == 'Reference' and not direct else '')
                                        + '\nVisibility: ' + ('Shown' if shown else 'Hidden')
                                        + ('\nEmpty cannot be shown or used as geometry.' if effective == 'Empty' else '')
                                        + ('\nClone the whole object before using this geometry.' if part_type == 'Reference' else ''))
            self.layers.sync(current, active)
            if not drawing:
                self._update_display_views()  # Sketcher owns its editing view overrides.
            self.refresh_count += 1
        except (ValueError, RuntimeError, ReferenceError) as error:
            self._message(str(error))
            self._recovery = True
            self.layers.sync(None, None)
            self._history_eyes = False
            self.trees[2].feature_columns(False)
            self.recovery_actions.show()
            self._updating = True
            from .history_recovery import rows as recovery_rows
            try:
                recovered, self._recovery_details = recovery_rows(*current) if current else (((), (), ()), '')
                for index, entries in enumerate(recovered):
                    self._reconcile(index, entries)
                self._message(str(error) + '\nInspection only. Resolve the document error before editing or saving.')
            except (AttributeError, ValueError, RuntimeError, ReferenceError) as recovery_error:
                self._recovery_details = str(recovery_error)
                # Never leave another binding's cached rows presented as this file.
                for index in range(3): self._reconcile(index, ())
                self._message(str(error) + '\nThe object inventory is unavailable. Inspect import for details.')
        finally:
            self._updating = False
            self.setUpdatesEnabled(True)
        self.group_history.setEnabled(self._history_eyes and not self._recovery)
        self._update_plm_legend()
        if self._history_group_task is not None:
            self._history_group_task.update()
        self._sync_selection()

    def _assembly_context(self, binding, active=None, active_path=()):
        doc, view = binding
        state = self._state(binding)
        if 'assembly' not in state:
            definitions = document.validate(doc).Definitions
            chosen = assembly.recalled(doc)
            if chosen is None:
                chosen = definitions[0] if len(definitions) == 1 else active
            state['assembly'] = identity(chosen) if chosen is not None else None
            state['assembly_path'] = tuple(identity(o) for o in assembly.recalled_path(doc, chosen))
        try:
            owner = lookup(state['assembly']) if state['assembly'] else None
            if owner is not None and owner not in document.validate(owner.Document).Definitions:
                owner = None
        except (ValueError, RuntimeError, ReferenceError):
            owner = None
        if owner is None:
            definitions = document.validate(doc).Definitions
            owner = assembly.recalled(doc)
            if owner is None and len(definitions) == 1:
                owner = definitions[0]
            state['assembly'] = identity(owner) if owner is not None else None
            state['assembly_path'] = tuple(identity(o) for o in assembly.recalled_path(doc, owner))
        try:
            if owner is None:
                return None, ()
            paths = isolation.occurrences(doc, owner)
            preferred = state.get('assembly_path', ())
            path = next((p for p in paths if tuple(identity(o) for o in p) == preferred), None)
            if path is None:
                path = next((p for p in paths if tuple(active_path[:len(p)]) == p), paths[0] if paths else ())
            state['assembly_path'] = tuple(identity(o) for o in path)
            return owner, path
        except (ValueError, RuntimeError, ReferenceError):
            state['assembly'] = None
            state['assembly_path'] = ()
            return None, ()

    def _assembly_guard(self):
        self._clipboard_guard()
        if Gui.Control.activeDialog():
            raise ValueError('Finish the current task before changing the active assembly')
        current = self._current()
        if current is None or current != self._binding:
            raise ValueError('The active file tab changed; reopen the assembly selector')
        return current

    def activate_assembly(self, definition, path=None):
        binding = self._assembly_guard()
        if definition not in document.validate(definition.Document).Definitions:
            raise ValueError('Choose an available part as the active assembly')
        if path is not None and hierarchy.resolve(binding[0], path)[0] != definition:
            raise ValueError('The assembly occurrence changed; select it again')
        state = self._state(binding)
        state['assembly'] = identity(definition)
        state['assembly_path'] = tuple(identity(o) for o in path) if path else ()
        self.refresh()
        owner, route = self._assembly_context(binding)
        assembly.remember(binding[0], owner, route)

    def slotStartSaveDocument(self, doc, *args):
        editing.remember_active_part(doc)
        # Save the current view's choice, including when the last explicit choice
        # was made in a different view of this file. Other files keep their bookmark.
        current = self._current()
        if current and current[0] == doc:
            owner, route = self._assembly_context(current)
            if owner is not None:
                assembly.remember(doc, owner, route)

    def make_active_assembly(self, row):
        self._assembly_guard()
        _, obj = self._checked(row)
        if row.kind != 'model':
            raise ValueError('Choose a part in Parts')
        self.activate_assembly(obj)

    def choose_assembly(self):
        try:
            binding = self._assembly_guard()
            catalog = assembly.files(binding[0])
            counts = assembly.counts([part for _, parts in catalog for part in parts])
        except (ValueError, RuntimeError, ReferenceError) as error:
            self._message(str(error))
            return
        dialog = QtWidgets.QDialog(self)
        dialog.setWindowTitle('Choose active assembly')
        dialog.resize(420, 360)
        layout = QtWidgets.QVBoxLayout(dialog)
        layout.addWidget(QtWidgets.QLabel('Choose a part to show at the top of Assembly.'))
        choices = QtWidgets.QTreeWidget()
        choices.setColumnCount(2)
        choices.setHeaderLabels(['Part', 'Components'])
        choices.header().setStretchLastSection(False)
        choices.header().setSectionResizeMode(0, QtWidgets.QHeaderView.Stretch)
        choices.header().setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeToContents)
        choices.headerItem().setToolTip(1, 'Component instances at all assembly levels; omits Reference and Empty components.')
        choices.setRootIsDecorated(True)
        layout.addWidget(choices)
        buttons = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Cancel)
        apply = buttons.addButton('Make active assembly', QtWidgets.QDialogButtonBox.AcceptRole)
        apply.setEnabled(False)
        layout.addWidget(buttons)
        current = self._state(binding).get('assembly')
        for doc, parts in catalog:
            group = None
            if doc != binding[0]:
                name = Path(doc.FileName).name if doc.FileName else doc.Label
                group = QtWidgets.QTreeWidgetItem(choices, [name, ''])
                group.setFlags(QtCore.Qt.ItemIsEnabled)
                group.setIcon(0, QtGui.QIcon(':/icons/freecad-plus.svg'))
            for definition in parts:
                ref = identity(definition)
                item = QtWidgets.QTreeWidgetItem(group if group is not None else choices,
                                                [definition.Label, str(counts[definition])])
                item.setIcon(0, definition.ViewObject.Icon)
                item.setData(0, _ROLE, ref)
                item.setTextAlignment(1, QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                if ref == current and group is None:
                    choices.setCurrentItem(item); apply.setEnabled(True)
            if group is not None:
                group.setExpanded(False)
        choices.currentItemChanged.connect(lambda item, previous: apply.setEnabled(bool(item and item.data(0, _ROLE))))
        def accept():
            item = choices.currentItem()
            if item is None or not item.data(0, _ROLE):
                return
            try:
                if self._current() != binding:
                    raise ValueError('The active file tab changed; reopen the assembly selector')
                self.activate_assembly(lookup(item.data(0, _ROLE)))
                dialog.accept()
            except (ValueError, RuntimeError, ReferenceError) as error:
                self._message(str(error))
                dialog.reject()
        buttons.accepted.connect(accept)
        buttons.rejected.connect(dialog.reject)
        dialog.exec_()
        dialog.deleteLater()

    def _update_display_views(self):
        for (doc, view), state in self._states:
            try:
                supports_display = hasattr(view, 'setComponentHiddenPaths')
            except (RuntimeError, ReferenceError):
                # Native view destruction may precede the Qt window notification.
                self._forget_view((doc, view))
                continue
            if not supports_display:
                continue  # Earlier bounded native builds retain their original display.
            try:
                active, path = self._context(doc, view)
            except ValueError:
                # Match the panel's file projection after an uninitialized or deleted
                # Edit occurrence; never erase another view's rows for that context.
                active, path = None, ()
            from .assembly_visibility import protection
            _, protected_path = protection(doc, view)
            hidden = display.hidden_paths(doc, active, path, protected_path=protected_path)
            # Native scene paths can change after recompute even with identical names.
            # Refresh is event-coalesced; there is no idle polling or property mutation.
            if isolation.current(view) is not None:
                view.setComponentHiddenPaths()
            else:
                display.apply_hidden(view, document.validate(doc), hidden)
            if hasattr(view, 'setComponentFade'):
                session = isolation.current(view)
                if session is not None:
                    state['fade_pending'] = not session.apply_fade()
                elif path:
                    state['fade_pending'] = not view.setComponentFade(
                        document.validate(doc), hierarchy.subname(path))
                else:
                    state['fade_pending'] = False
                    view.setComponentFade()

    @staticmethod
    def _history_key(row):
        # Runtime document names change when PLM opens a new revision.
        # Use the same first-member identity as the group header, not its nickname.
        if row.kind == 'history_group':
            return 'Origin_' + row.label.replace(' ', '_')
        if row.kind == 'measurement_group':
            return 'Measurements'
        return row.kind + '_' + row.ref[2]

    def _remember_history_expansion(self, item):
        # Reconciliation and viewport reveals block tree signals. Only explicit
        # disclosure changes should replace the saved preference.
        if self._history_expansion is not None and item.childCount():
            row = item.data(0, _ROLE)
            self._history_expansion.SetBool(self._history_key(row), item.isExpanded())

    def _reconcile(self, index, rows, plm=lambda part: ("", None, "")):
        tree, previous, current = self.trees[index], self._maps[index], {}
        current_item = tree.currentItem()
        selected_headers = {}
        if index == 2:
            self._history_expansion = None
            if rows and rows[0].kind == 'history_component':
                owner = lookup(rows[0].ref)
                part = getattr(owner, 'PlusPartId', '') or f'{owner.Document.Uid}_{owner.Name}'
                self._history_expansion = App.ParamGet(
                    'User parameter:BaseApp/Preferences/Mod/FreeCADPlus/HistoryExpansion/' + part)
            selected_headers = {key: item.data(0, _ROLE).selection for key, item in previous.items()
                                if key[0] == 'feature_group' and item.isSelected()}
        def sync(parent, entries, coordinate_branch=False):
            if index < 2:
                entries = component_columns.ordered(tree.header(), entries, lookup)
            for position, row in enumerate(entries):
                item = previous.get(row.key)
                fresh = item is None
                expanded = item.isExpanded() if item is not None else False
                if fresh:
                    item = QtWidgets.QTreeWidgetItem()
                if (item.parent() or tree.invisibleRootItem()) != parent or parent.indexOfChild(item) != position:
                    old_parent = item.parent() or tree.invisibleRootItem()
                    old_index = old_parent.indexOfChild(item)
                    if old_index >= 0:
                        old_parent.takeChild(old_index)
                    parent.insertChild(position, item)
                item.setData(0, _ROLE, row)
                item.setText(0, row.label)
                if row.kind in ('collection', 'member', 'offline'):
                    from .collection_panel import configure_item
                    configure_item(tree, item, row)
                    if row.kind == 'member' and row.ref:
                        label, status, info = plm(lookup(row.ref))
                        item.setText(1, component_columns.caption(row.number, label))
                        item.setIcon(0, component_columns.status_icon(item.icon(0), status))
                        if info:
                            item.setToolTip(0, info + '\n' + item.toolTip(0))
                        item.setData(0, _PLM_STATUS, info)
                        item.setData(0, QtCore.Qt.AccessibleDescriptionRole, info)
                    current[row.key] = item
                    sync(item, row.children)
                    item.setExpanded(expanded if not fresh else True)
                    continue
                obj = lookup(row.ref)
                status = None
                if index < 2 or row.kind == 'history_component':
                    value = ''
                    info = ''
                    if row.kind == 'history_component' or row.kind in component_columns.PART_ROWS:
                        label, status, info = plm(obj)
                        if row.kind == 'instance_group':
                            states = {plm(lookup(child.ref)) for child in row.children}
                            label, status, info = next(iter(states)) if len(states) == 1 else ('', None, '')
                        number = row.number if row.kind == 'history_component' else part_identity.number(obj)
                        value = component_columns.caption(number, label)
                    number_column = HistoryTree.FEATURE_NAME if index == 2 else 1
                    item.setText(number_column, value)
                    item.setToolTip(number_column, value)
                    item.setToolTip(0, info)
                    item.setData(0, _PLM_STATUS, info)
                    item.setData(0, QtCore.Qt.AccessibleDescriptionRole, info)
                if row.kind == 'recovery':
                    item.setIcon(0, QtGui.QIcon())
                    item.setIcon(1, QtGui.QIcon())
                    item.setData(0, QtCore.Qt.CheckStateRole, None)
                    item.setToolTip(0, obj.Name + ' · ' + obj.TypeId + ' · inspection only')
                    item.setFlags(QtCore.Qt.ItemIsEnabled | QtCore.Qt.ItemIsSelectable)
                    current[row.key] = item
                    sync(item, row.children)
                    item.setExpanded(expanded if not fresh else True)
                    continue
                icon = QtGui.QIcon(':/icons/freecad-plus.svg') if row.kind in ('file', 'import') else obj.ViewObject.Icon
                item.setIcon(0, component_columns.status_icon(icon, status))
                if row.kind == 'feature_group':
                    item.setIcon(0, tree.style().standardIcon(QtWidgets.QStyle.SP_DirIcon))
                    item.setText(HistoryTree.FEATURE_NAME, '')
                    item.setToolTip(0, row.label + '\nDrag to move the group. Right-click to edit or ungroup.')
                if index == 2 and row.technical:
                    from .history_operations import presentation, nickname
                    text, icon = presentation(obj, row.technical, item.icon(0))
                    alias = nickname(obj, text)
                    item.setText(HistoryTree.FEATURE_NAME, text)
                    item.setToolTip(HistoryTree.FEATURE_NAME, text)
                    item.setIcon(0, icon)
                    item.setText(HistoryTree.NICKNAME, alias)
                    item.setToolTip(HistoryTree.NICKNAME, alias + '\nDouble-click to open. Click a selected nickname or press F2 to rename.')
                if row.kind == 'history_group' and row.label in ('Axes', 'Planes') and row.children:
                    item.setIcon(0, lookup(row.children[0].ref).ViewObject.Icon)
                if index == 2 and obj.TypeId == 'App::Point':
                    item.setToolTip(0, 'Point (0, 0, 0) in component coordinates')
                flags = QtCore.Qt.ItemIsEnabled | QtCore.Qt.ItemIsSelectable
                if index == 2 and row.kind == 'history_component':
                    item.setIcon(1, QtGui.QIcon())
                    hint = row.label + '\nActive component - right-click to rename'
                    item.setToolTip(0, (info + '\n' if info else '') + hint)
                elif index == 2 and self._history_eyes:
                    shown = row.visible
                    item.setIcon(1, _eye_icon(shown, tree.palette().text().color()))
                    action = history_eye_action(row, shown)
                    item.setToolTip(1, action)
                    item.setData(1, QtCore.Qt.AccessibleTextRole, action)
                    item.setData(0, QtCore.Qt.CheckStateRole, None)
                elif row.visible is not None:
                    item.setIcon(1, QtGui.QIcon())
                    flags |= QtCore.Qt.ItemIsUserCheckable
                    item.setCheckState(0, QtCore.Qt.Checked if row.visible else QtCore.Qt.Unchecked)
                if (index == 2 and self._history_eyes and not coordinate_branch and
                        (row.kind == 'feature_group' or row.kind == 'history'
                         and not obj.isDerivedFrom('Measure::MeasureBase'))):
                    flags |= QtCore.Qt.ItemIsDragEnabled
                if index == 2 and row.technical and self._history_eyes:
                    flags |= QtCore.Qt.ItemIsEditable
                item.setFlags(flags)
                if row.kind == 'feature_group':
                    item.setSelected(row.key in selected_headers and selected_headers[row.key] == row.selection)
                if index == 1:
                    from .assembly_visibility import refresh_item
                    refresh_item(self, item, row)
                if row.kind == 'instance_group':
                    item.setChildIndicatorPolicy(QtWidgets.QTreeWidgetItem.DontShowIndicator)
                    item.setToolTip(0, (info + '\n' if info else '') + 'Right-click for Expand instances or component actions')
                else:
                    item.setChildIndicatorPolicy(QtWidgets.QTreeWidgetItem.DontShowIndicatorWhenChildless)
                current[row.key] = item
                coordinate_row = coordinate_branch or (index == 2 and row.kind == 'history_group'
                                                        and row.label == 'Coordinate System')
                sync(item, row.children, coordinate_row)
                if row.kind == 'instance_group':
                    item.setExpanded(False)
                elif fresh:
                    default = row.kind != 'constraints'
                    if index == 2 and row.children:
                        default = (self._history_expansion is not None and
                                   self._history_expansion.GetBool(self._history_key(row), False))
                    item.setExpanded(default)
                else:
                    # Qt clears expansion when a reused occurrence changes parent.
                    item.setExpanded(expanded)
        blocker = QtCore.QSignalBlocker(tree)
        sync(tree.invisibleRootItem(), rows)
        for key, item in previous.items():
            if key not in current:
                parent = item.parent() or tree.invisibleRootItem()
                parent.takeChild(parent.indexOfChild(item))
        self._maps[index] = current
        if index < 2 and current_item is not None and current_item.treeWidget() is tree:
            tree.setCurrentItem(current_item, 0, QtCore.QItemSelectionModel.NoUpdate)
        if index == 1:
            from .assembly_ui import attach
            attach(self, tree)
        del blocker

    def _remove_history_result(self, row):
        """Native recursive Delete skips hidden outputs and can strand Body features."""
        from . import diagnostics, extrude_outputs

        def review():
            self._clipboard_guard()
            host, feature = self._checked(row)
            owner, _ = self._context(host, self._binding[1])
            if owner is None or owner.Document != feature.Document or not document.owned_path(owner, feature):
                raise ValueError('Choose a result in the active component.')
            doc = owner.Document
            document.validate(doc)
            if feature.TypeId == 'Part::Compound':
                if feature not in owner.Group or any(parent != owner for parent in feature.InList):
                    raise ValueError('Remove dependent features before removing the compound.')
                inputs = tuple(dict.fromkeys(feature.Links))
                if any(item not in owner.Group for item in inputs):
                    raise ValueError('The compound has members outside the active component.')
                return doc, feature, (feature.Name,), inputs
            if _union_output(feature):
                from . import boolean, planes
                if len(boolean.outputs(feature)) != 1:
                    raise ValueError('Remove dependent Boolean outputs first.')
                body = boolean.removable(feature)
                if body not in owner.Group or body.Tip != feature:
                    raise ValueError('Select the final Union in the active component.')
                sources = [boolean.references(feature)['target'], *planes.flatten(feature.ProfileReferences)]
                inputs = tuple(ref[0] for ref in sources if not boolean.consumed_elsewhere(owner, ref, feature)
                               and ref[0].getParentGeoFeatureGroup() in owner.Group
                               and ref[0].getParentGeoFeatureGroup().Tip == ref[0])
                return doc, feature, (body.Name, feature.Name), inputs
            # A solid transform owns its own Body. Other occurrences remain
            # separate History rows. Never sweep unrelated empty containers.
            transform = _solid_transform(feature)
            outputs = [feature] if transform else [feature, *extrude_outputs.others(feature)]
            if not transform and len(outputs) == 1:
                raise ValueError('Select a shared extrusion with separate outputs.')
            names = []
            for output in reversed(outputs):
                body = output.getParentGeoFeatureGroup()
                if body not in owner.Group or body.TypeId != 'PartDesign::Body' or body.Tip != output:
                    raise ValueError('Remove downstream features before removing this result.')
                extrude_outputs._unused(output, feature)
                names.extend((body.Name, output.Name))
            return doc, feature, tuple(names), ()

        doc, feature, names, inputs = review()
        compound = feature.TypeId == 'Part::Compound'
        if compound:
            operation = 'Remove compound'
            message = f'Remove “{feature.Label}” and keep all {len(inputs)} source objects?'
        elif _union_output(feature):
            operation = 'Remove Union'
            message = f'Remove “{feature.Label}” and its output body? The source bodies will be kept.'
        elif _solid_transform(feature):
            operation = 'Remove transformation'
            message = f'Remove “{feature.Label}” and its output body? The sources will be kept.'
        else:
            operation = 'Remove shared extrusion'
            message = (f'Remove “{feature.Label}” and all {len(names)//2} output bodies? '
                       'The source profiles will be kept.')
        if QtWidgets.QMessageBox.question(self, 'Remove History result', message,
                QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
                QtWidgets.QMessageBox.No) != QtWidgets.QMessageBox.Yes:
            return
        if review() != (doc, feature, names, inputs):
            raise ValueError('The selected result changed. Review it again.')
        union = _union_output(feature)
        diagnostics.breadcrumb(operation, doc=doc)
        with document.transaction(doc, 'Remove History result'):
            Gui.Selection.clearSelection()
            for name in names:
                if doc.getObject(name) is not None:
                    doc.removeObject(name)
            if any(doc.getObject(name) is not None for name in names):
                raise ValueError('The result could not be removed completely. No changes were kept.')
            for member in inputs:
                if union:
                    from . import boolean
                    boolean.set_visibility((member, ''), True)
                elif not any(p.TypeId == 'Part::Compound' for p in member.InList):
                    member.Visibility = True
        self.refresh()

    def prepare_history_move(self, rows):
        current=self._current()
        if current is None or current!=self._binding:raise ValueError('The view changed; drag the feature again.')
        if Gui.Control.activeDialog():raise ValueError('Finish the current feature task before reordering History.')
        doc,view=current;owner,path=self._context(doc,view)
        if owner is None:raise ValueError('Edit a component before reordering History.')
        ordered = document.history_rows(owner.Document, owner)
        rows = (rows,) if isinstance(rows, Row) else rows
        source_groups = tuple(_history_group_ref(row) for row in rows if row.kind == 'feature_group')
        if source_groups and len(source_groups) != len(rows):
            raise ValueError('Drag group headers or individual History features.')
        features = ({ref for _, members in source_groups for ref in members} if source_groups else
                    {row.ref for row in rows if row.kind == 'history'})
        sequence = tuple(identity(obj) for obj in ordered)
        if not features or (not source_groups and len(features) != len(rows)) or features.difference(sequence):
            raise ValueError('Select modeling features to reorder.')
        selected = tuple(ref for ref in sequence if ref in features)
        from .history_groups import groups
        records = tuple((name, tuple(identity(obj) for obj in members)) for name, members in groups(owner, ordered))
        if set(source_groups).difference(records):
            raise ValueError('The History groups changed. Select and drag them again.')
        source_groups = tuple(sorted(source_groups, key=lambda record: sequence.index(record[1][0])))
        return HistoryDrag(current, identity(owner), tuple(identity(obj) for obj in path),
                           selected, sequence, records, source_groups)

    def _group_history_items(self):
        from .history_group_task import show
        try:
            show(self)
        except (ValueError, RuntimeError, ReferenceError) as error:
            self._message(str(error))

    def _update_plm_legend(self, *args):
        index = self.tabs.currentIndex()
        if index != 2:
            self._clear_history_drop_error()
        self.plm_legend.setVisible(index in (0, 1) and any(
            item.data(0, _PLM_STATUS) for item in self._maps[index].values()))

    def _clear_history_drop_error(self):
        previous, self._history_drop_error = self._history_drop_error, None
        if previous is not None and self.message.text() == previous[1]:
            self._message('')

    def move_history(self, payload, position, group=None):
        features = tuple(lookup(ref) for ref in payload.selected)
        if payload.source_groups:
            keys = tuple(('feature_group', members[0]) for _, members in payload.source_groups)
            headers = [self._maps[2].get(key) for key in keys]
            if any(header is None for header in headers):
                raise ValueError('The History groups changed. Select and drag them again.')
            rows = tuple(header.data(0, _ROLE) for header in headers)
            sources = tuple(_resolve_history_group(record) for record in payload.source_groups)
            key = keys[0]
        else:
            rows = tuple(Row(('history', ref), 'history', obj.Label, ref) for ref, obj in zip(payload.selected, features))
            sources = ()
            key = rows[0].key
        if self.prepare_history_move(rows) != payload:
            raise ValueError('History changed during the drag; try again.')
        destination = _resolve_history_group(group) if group is not None else None
        message = document.reorder_history_features(
            payload.binding[0], lookup(payload.owner), features, position, destination=destination, whole_groups=sources)
        self.refresh()
        tree = self.trees[2]
        item = self._maps[2].get(key)
        if item is not None:
            tree.setCurrentItem(item, 0, QtCore.QItemSelectionModel.NoUpdate)
            tree.scrollToItem(item)
        return message

    def _message(self, text):
        import sys
        if sys.exc_info()[0] is not None:
            from . import diagnostics
            diagnostics.report(text, event='plus_panel_error')
        self.message.setText(text)
        self.message.setVisible(bool(text))

    def _checked(self, row):
        if row.kind == 'instance_group':
            raise ValueError('Expand the group and choose an individual instance')
        if self._binding is None or self._current() != self._binding:
            raise ValueError('The active file tab changed; select the item again')
        obj = lookup(row.ref)
        doc = self._binding[0]
        document.validate(doc)
        if row.path:
            path = tuple(lookup(ref) for ref in row.path)
            definition = assembly.resolve(lookup(row.anchor), path) if row.anchor else hierarchy.resolve(doc, path)[0]
            if definition != obj:
                raise ValueError('The selected occurrence changed; select it again')
        return doc, obj

    def _clipboard_guard(self):
        if any(Gui.getDocument(doc.Name).getInEdit() for doc in App.listDocuments().values()):
            raise ValueError('Finish the native feature editor first')
        if App.getActiveTransaction() or any(doc.HasPendingTransaction for doc in App.listDocuments().values()):
            raise ValueError('Finish the current operation first')

    def copy_rows(self, rows):
        self._clipboard_guard()
        rows = tuple(rows)
        if not rows or any(row.kind not in ('occurrence', 'assembly') or not row.path for row in rows):
            raise ValueError('Select placed component instances in Assembly to Copy')
        for row in rows:
            self._checked(row)
        # A selected parent already includes its descendants through its definition.
        selected = {row.path for row in rows}
        snapshot = []
        seen = set()
        for row in rows:
            if row.path in seen or any(row.path[:n] in selected for n in range(1, len(row.path))):
                continue
            seen.add(row.path)
            instance = lookup(row.path[-1])
            snapshot.append((row.ref, tuple(instance.LinkPlacement.toMatrix().A),
                             bool(instance.LinkTransform), bool(instance.Visibility), display.state(instance)))
        self._clipboard = tuple(snapshot)
        self._message('Copied component instances. Select a destination and Paste.')

    def paste_row(self, row):
        self._clipboard_guard()
        doc, owner = self._checked(row)
        if row.kind not in ('file', 'occurrence', 'assembly'):
            raise ValueError('Select a file or placed component as the Paste destination')
        if not self._clipboard:
            raise ValueError('Copy component instances in Assembly first')
        entries = [(lookup(ref), App.Placement(App.Matrix(*matrix)), transform, visible)
                   for ref, matrix, transform, visible, choice in self._clipboard]
        instances = hierarchy.add_instances(owner, entries, display_states=[entry[4] for entry in self._clipboard])
        # Keep Edit and History unchanged; select only the newly placed occurrences.
        self.refresh()
        root = document.validate(doc)
        parent_path = tuple(lookup(ref) for ref in row.path)
        self._selecting = True
        try:
            Gui.Selection.clearSelection()
            for instance in instances:
                anchor = lookup(row.anchor) if row.anchor else (owner if row.kind == 'assembly' and not row.path else root)
                Gui.Selection.addSelection(anchor.Document.Name, anchor.Name, hierarchy.subname((*parent_path, instance)))
        finally:
            self._selecting = False
        self._sync_selection()
        return instances

    def _model_route(self, row):
        options = [tuple(identity(link) for link in path) for path in isolation.occurrences(self._binding[0], lookup(row.ref))]
        preferred = self._state(self._binding)['last'].get(row.ref)
        return preferred if preferred in options else (options[0] if options else ())

    def renumber_row(self, row):
        return self.rename_row(row, renumber=True)

    def rename_row(self, row, *, renumber=False):
        self._clipboard_guard()
        if Gui.Control.activeDialog():
            raise ValueError('Finish the current task first')
        def target():
            doc, obj = self._checked(row)
            available = (document.validate(obj.Document).Definitions if row.kind in ('assembly', 'history_component') or row.anchor
                         else external.available_definitions(document.validate(doc)))
            if (row.kind not in ('model', 'occurrence', 'unused', 'history_component', 'assembly') or obj not in available):
                raise ValueError('Choose an available component to rename')
            if row.kind == 'history_component':
                active, path = self._context(doc, self._binding[1])
                if active != obj or tuple(identity(item) for item in path) != row.path:
                    raise ValueError('The active component changed; reopen Rename')
            return obj
        definition = target()
        field = part_identity.number if renumber else part_identity.name
        binding, previous = self._binding, field(definition)
        entry=previous
        if renumber and definition.Meta.get('PlusPurchasedSource'):
            entry=previous.split('(',1)[0]
        label, accepted = QtWidgets.QInputDialog.getText(
            self, 'Edit Part Number' if renumber else 'Rename Component',
            'Part number (all instances):' if renumber else 'Part name (all instances):',
            QtWidgets.QLineEdit.Normal, entry)
        if not accepted:
            return False
        self._clipboard_guard()
        if Gui.Control.activeDialog():
            raise ValueError('Finish the current task first')
        if self._current() != binding:
            raise ValueError('The active file tab changed; reopen Rename')
        target()
        if field(definition) != previous:
            raise ValueError('The part number changed; reopen Edit Part Number' if renumber else
                             'The component name changed; reopen Rename')
        change = part_identity.renumber if renumber else hierarchy.rename_definition
        changed = change(definition, label)
        self.refresh()
        return changed

    def _activation_row(self, row):
        """Resolve Empty on the exact owning link, even below the active part."""
        from . import excluded
        doc, obj = self._checked(row)
        member = self._assembly_edit_row(row) if row.kind == 'model' else row
        path = member.path if member is not None else ()
        if not path and row.kind == 'model':
            path = self._model_route(row)
        if not path:
            if excluded.placeholder(obj):
                raise ValueError('Choose the Empty occurrence in Assembly.')
            return row
        links = tuple(lookup(ref) for ref in path)
        link = links[-1]
        if any(display.state(parent)[0] == 'Empty' for parent in links[:-1]):
            raise ValueError('Load the Empty parent first.')
        if display.state(link)[0] != 'Empty':
            return row
        if link.LinkedObject != obj:
            raise ValueError('The component changed. Select its occurrence in Assembly.')
        self._clipboard_guard()
        if Gui.Control.activeDialog():
            raise ValueError('Finish the current task first')
        if len(links) > 1:
            owner = links[-2].LinkedObject
        elif member and member.anchor:
            owner = lookup(member.anchor)
        else:
            owner = document.validate(doc)
        binding = self._binding
        before = display.state(link)
        if not self._confirm_empty(obj.Label, owner.Label):
            return None
        # A modal dialog can process a change of file or a replacement link.
        self._checked(row)
        if (self._current() != binding or binding != self._binding or display.state(link) != before
                or link.LinkedObject != obj or link not in owner.Group):
            raise ValueError('The component changed. Select it again.')
        display.set_state(owner, link, part_type='Reference')
        # Restoring a split file replaces the placeholder, including its object ID.
        target = identity(link.LinkedObject)
        self.refresh()
        return replace(row, ref=target)

    def _confirm_empty(self, name, parent):
        box = QtWidgets.QMessageBox(self)
        box.setWindowTitle('Empty component')
        box.setIcon(QtWidgets.QMessageBox.Question)
        box.setTextFormat(QtCore.Qt.PlainText)
        box.setText(f'Load {name} as a Reference and make it active?')
        box.setInformativeText(f'{name} is Empty. This changes its Part Type in {parent} to Reference.')
        box.setStandardButtons(QtWidgets.QMessageBox.Cancel)
        load = box.addButton('Load as Reference', QtWidgets.QMessageBox.AcceptRole)
        box.setDefaultButton(QtWidgets.QMessageBox.Cancel)
        box.setEscapeButton(QtWidgets.QMessageBox.Cancel)
        try:
            box.exec()
            return box.clickedButton() == load
        finally:
            box.deleteLater()

    def open_row(self, row):
        if row.kind in ('model', 'occurrence', 'unused', 'assembly'):
            row = self._activation_row(row)
            if row is None:
                return
        doc, obj = self._checked(row)
        if row.kind not in ('model', 'occurrence', 'unused', 'assembly'):
            raise ValueError('Choose a component to open in a new window')
        if obj not in external.available_definitions(document.validate(doc)):
            self._clipboard_guard()
            App.setActiveDocument(obj.Document.Name)
            doc = obj.Document
            self._binding = self._current()
        route = () if row.anchor else (row.path if row.kind in ('occurrence', 'assembly') else self._model_route(row))
        view = editing.open_component_view(doc, obj, tuple(lookup(ref) for ref in route), detached=bool(row.anchor))
        binding = (doc, view)
        area = self._document_area()
        window = area.activeSubWindow() if area is not None else None
        if window is not None:
            window.setProperty('FreeCADPlusComponentWindow', True)
        state = self._state(binding)
        state['component_window'] = True
        self.refresh()
        self._select_context(doc)
        return view

    def _assembly_edit_row(self, row):
        """Find an exact occurrence in the fixed assembly, or a catalog member's first use."""
        doc, obj = self._checked(row)
        active, path = self._context(*self._binding)
        anchor, route = self._assembly_context(self._binding, active, path)
        if anchor is None:return None
        rows = projection(doc, assembly_root=anchor, assembly_path=route)[1]
        def visit(entries):
            for entry in entries:
                if entry.kind in ('assembly', 'occurrence') and entry.ref == row.ref:
                    if row.kind not in ('assembly','occurrence') or (entry.path == row.path and entry.anchor == row.anchor):
                        return entry
                found = visit(entry.children)
                if found is not None:return found
        return visit(rows)

    def add_edit_actions(self, menu, actions, row):
        action = menu.addAction('Edit within assembly')
        try:action.setEnabled(row.kind in ('model', 'unused') or self._assembly_edit_row(row) is not None)
        except (ValueError, RuntimeError, ReferenceError):action.setEnabled(False)
        actions[action] = lambda r: self.edit_row(r, mode='assembly')
        actions[menu.addAction('Edit in isolation')] = lambda r: self.edit_row(r, mode='isolation')
        from . import plm_ui
        plm_ui.context(menu, actions)

    def _confirm_assembly_activation(self, row):
        """Preflight the Parts activation notice without changing either context."""
        from . import assembly_activation_ui
        binding = self._assembly_guard()
        doc, obj = self._checked(row)
        owner, route = self._assembly_context(binding)
        prefs = App.ParamGet('User parameter:BaseApp/Preferences/Mod/FreeCADPlus')
        if owner is None or prefs.GetBool('SuppressAssemblyActivationNotice', False):
            return True, False
        context = self._context(*binding)
        signature = (identity(owner), tuple(identity(link) for link in route))
        dialog = assembly_activation_ui.notice(self, obj.Label, owner.Label)
        try:
            accepted = dialog.exec() == QtWidgets.QMessageBox.Ok
            suppress = dialog.checkBox().isChecked()
        finally:
            dialog.deleteLater()
        if not accepted:
            return False, False
        if self._assembly_guard() != binding:
            raise ValueError('The active file tab changed; select the part again')
        self._checked(row)
        current, route = self._assembly_context(binding)
        if (current is None or (identity(current), tuple(identity(link) for link in route)) != signature
                or self._context(*binding) != context or self._assembly_edit_row(row) is not None):
            raise ValueError('The assembly or editing context changed; select the part again')
        return True, suppress

    def edit_row(self, row, mode=None):
        if row.kind in ('collection', 'member', 'offline'):
            return self.files.edit(row)
        if row.kind in ('model', 'occurrence', 'unused', 'assembly'):
            row = self._activation_row(row)
            if row is None:
                return
        doc, obj = self._checked(row)
        if row.kind == 'constraint':
            constraints.open_task(joint=obj)
            return
        member = self._assembly_edit_row(row) if row.kind in ('model','unused','assembly','occurrence') else None
        switch_assembly = row.kind in ('model', 'unused') and member is None
        suppress_notice = False
        if switch_assembly:
            accepted, suppress_notice = self._confirm_assembly_activation(row)
            if not accepted:
                return
        if mode == 'assembly' and member is None and not switch_assembly:
            raise ValueError('This component is outside the active assembly')
        if member is not None and mode != 'isolation':
            anchor = lookup(member.anchor) if member.anchor else (obj if not member.path else None)
            if anchor is not None:
                if anchor not in external.available_definitions(document.validate(doc)):
                    App.setActiveDocument(anchor.Document.Name);doc = anchor.Document;self._binding = self._current()
                editing.edit_in_assembly(doc, anchor, tuple(lookup(ref) for ref in member.path))
            else:
                editing.edit(tuple(lookup(ref) for ref in member.path))
        elif mode == 'isolation':
            if obj not in external.available_definitions(document.validate(doc)):
                App.setActiveDocument(obj.Document.Name);doc = obj.Document;self._binding = self._current()
            editing.edit_unused(doc, obj, detached=True)
        elif row.kind == 'file':
            editing.edit_file(doc)
        elif row.kind in ('occurrence', 'assembly') and row.path and not row.anchor:
            editing.edit(tuple(lookup(ref) for ref in row.path))
        elif row.kind == 'history':
            from . import feature_switch
            feature_switch.open_feature(doc, obj)
            return
        elif row.kind == 'unused':
            editing.edit_unused(doc, obj)
        elif row.kind in ('model', 'assembly', 'occurrence'):
            if obj not in external.available_definitions(document.validate(doc)):
                # A loaded, unimported file remains independent. Edit in its own tab.
                App.setActiveDocument(obj.Document.Name)
                doc = obj.Document
                self._binding = self._current()
            route = () if row.anchor else self._model_route(row)
            if not route:
                editing.edit_unused(doc, obj, detached=bool(row.anchor))
            else:
                editing.edit(tuple(lookup(ref) for ref in route))
        else:
            return
        if switch_assembly:
            # Editing may have moved to a loaded, unimported part's own file.
            # Promote only after successful entry; failures must not silence the notice.
            self.activate_assembly(obj)
            if suppress_notice:
                App.ParamGet('User parameter:BaseApp/Preferences/Mod/FreeCADPlus').SetBool(
                    'SuppressAssemblyActivationNotice', True)
        self.refresh()
        # Entering Edit marks the exact occurrence separately from all active rows.
        if row.kind != 'file':
            self._select_context(doc)

    def _select_context(self, doc):
        definition, route = editing.context_path(doc)
        root = document.validate(doc)
        self._selecting = True
        try:
            Gui.Selection.clearSelection()
            if route:
                Gui.Selection.addSelection(doc.Name, root.Name, hierarchy.subname(route))
            else:
                session = isolation.current(self._binding[1])
                if session and session.edit_path:
                    anchor = session.anchor_definition()
                    Gui.Selection.addSelection(anchor.Document.Name, anchor.Name,
                                               hierarchy.subname(tuple(isolation._resolve(ref) for ref in session.edit_path)))
                else:
                    Gui.Selection.addSelection(definition.Document.Name, definition.Name)
        finally:
            self._selecting = False
        self._sync_selection()

    def edit_nickname(self, row):
        tree = self.trees[2]
        item = self._maps[2].get(row.key)
        if item and row.technical:
            tree.setCurrentItem(item, HistoryTree.NICKNAME)
            tree.setFocus(QtCore.Qt.OtherFocusReason)
            tree.editItem(item, HistoryTree.NICKNAME)

    def nickname_commit(self, row):
        from .history_operations import nickname, set_nickname
        binding = self._binding
        def target():
            self._clipboard_guard()
            if Gui.Control.activeDialog():
                raise ValueError('Finish the current task first')
            doc, obj = self._checked(row)
            owner, _ = self._context(doc, self._binding[1])
            item = self._maps[2].get(row.key)
            if (self._binding != binding or not row.technical or not item or not owner
                    or obj.Document != owner.Document or not document.owned_path(owner, obj)):
                raise ValueError('Choose a feature in the active component.')
            technical = item.text(HistoryTree.FEATURE_NAME)
            return obj, technical, nickname(obj, technical)

        obj, technical, before = target()
        def commit(value):
            if target() != (obj, technical, before):
                raise ValueError('The feature changed. Choose Rename again.')
            if set_nickname(obj, value, technical):
                QtCore.QTimer.singleShot(0, self, self.refresh)

        return commit

    def _edit_clicked(self, item, column=0):
        if item.data(0, _ROLE) is None:
            return
        row = item.data(0, _ROLE)
        if row.kind == 'instance_group':
            row = row.children[0]
        try:
            self.edit_row(row)
        except (ValueError, RuntimeError, ReferenceError, OSError) as error:
            self._message(str(error))

    def _display_target(self, row):
        doc, obj = self._checked(row)
        active, route = self._context(doc, self._binding[1])
        owner = active or document.validate(doc)
        refs = tuple(identity(o) for o in route)
        if row.kind in ('model', 'unused', 'assembly') and obj == active:
            return owner, None
        if row.kind == 'occurrence':
            if row.path == refs and not row.anchor:
                return owner, None
            if row.anchor:
                anchor = lookup(row.anchor)
                parent = assembly.resolve(anchor, tuple(lookup(ref) for ref in row.path[:-1]))
                if parent == active:
                    return owner, lookup(row.path[-1])
                raise ValueError('Edit the component or its immediate parent to change this setting')
            if row.path[:-1] == refs: return owner, lookup(row.path[-1])
        raise ValueError('Edit the component or its immediate parent to change this setting')

    def set_display(self, row, *, part_type=None, shown=None, expected=None):
        if part_type is not None:
            self._clipboard_guard()
            if Gui.Control.activeDialog(): raise ValueError('Finish the current task first')
        from .assembly_visibility import guard, target
        guard(self, row, shown=shown, part_type=part_type)
        owner, child = target(self, row) if shown is not None else self._display_target(row)
        current = (identity(owner), identity(child) if child is not None else None)
        if expected is not None and current != expected:
            raise ValueError('The editing context changed; reopen the menu')
        display.set_state(owner, child, part_type=part_type, shown=shown)
        self.refresh()

    def _import_target(self):
        self._clipboard_guard()
        if Gui.Control.activeDialog():
            raise ValueError('Finish the current task first')
        if self._binding is None or self._current() != self._binding:
            raise ValueError('Activate a component file before importing models')
        doc, view = self._binding
        active, route = self._context(doc, view)
        target = active.Document if active is not None else doc
        root = document.validate(target)
        return target, (self._binding, identity(root), identity(active) if active is not None else None)

    def import_models(self, row=None):
        target, expected = self._import_target()
        title = Path(target.FileName).stem if target.FileName else target.Label
        from .file_workflows import choose_source
        filename = choose_source(self, 'Import Models into ' + title, 'import')
        if not filename:
            return None
        target, current = self._import_target()
        if current != expected:
            raise ValueError('The editing context changed; reopen Import Models')
        result = external.import_path(target, filename)
        self.refresh()
        return result

    def _menu(self, tree, point):
        if self._recovery:
            return
        item = tree.itemAt(point)
        row = item.data(0, _ROLE) if item else None
        if tree == self.trees[2]:
            if row is not None:
                from .history_appearance_ui import history_menu
                try:
                    history_menu(self, tree, point, item)
                except (ValueError, RuntimeError, ReferenceError, OSError) as error:
                    self._message(str(error))
            return
        if tree == self.trees[0]:
            if row and row.kind in ('collection', 'member', 'offline'):
                return self.files.folder_menu(tree, point, row)
            if row is None and self.files.host():
                return self.files.menu.popup(tree.viewport().mapToGlobal(point))
        if row is not None and row.kind == 'constraint':
            from .fixed_parent import is_ground
            menu = QtWidgets.QMenu(self)
            edit = None if is_ground(lookup(row.ref)) else menu.addAction('Edit')
            delete = menu.addAction('Delete')
            chosen = menu.exec_(tree.viewport().mapToGlobal(point))
            try:
                _, obj = self._checked(row)
                if edit is not None and chosen == edit:
                    constraints.open_task(joint=obj)
                elif chosen == delete:
                    self._clipboard_guard()
                    constraints.remove(obj)
                    self.refresh()
            except (ValueError, RuntimeError, ReferenceError) as error:
                self._message(str(error))
            menu.deleteLater()
            return
        group = row if row is not None and row.kind == 'instance_group' else None
        if group is not None:
            from .assembly_ui import choose_member
            row = group.children[0]
        component_row = row is not None and row.kind in ('file', 'model', 'occurrence', 'unused', 'assembly')
        if tree == self.trees[0] and row is not None and row.kind == 'import':
            from .file_actions_ui import subfile_menu
            return subfile_menu(self, tree, point, row)
        if tree == self.trees[0] and row is not None and row.kind == 'model':
            from .appearance_ui import parts_menu
            return parts_menu(self, tree, point, item, row)
        if not component_row and tree != self.trees[0]:
            return
        menu = QtWidgets.QMenu(self)
        actions = {}
        if tree == self.trees[0]:
            from .file_actions_ui import run_action
            actions[menu.addAction('Create new part file\u2026')] = lambda row: run_action(self, 'create', row)
            actions[menu.addAction('Import Models from File')] = self.import_models
            if row is not None and row.kind == 'model':
                actions[menu.addAction('Make active assembly')] = self.make_active_assembly
                selected = tuple(entry.data(0, _ROLE) for entry in tree.selectedItems()) if item.isSelected() else (row,)
                actions[menu.addAction('Add to active component…')] = lambda unused: self.add_component_rows(selected)
                actions[menu.addAction('Export parts to file…')] = lambda unused: self.export_rows(selected)
        if component_row:
            if row.kind == 'occurrence':
                from .instance_patterns import controller
                if controller(lookup(row.path[-1])) is not None:
                    from .instance_task import edit_row
                    actions[menu.addAction('Edit instance pattern')] = (lambda unused: choose_member(self, group, edit_row)) if group else edit_row
            if row.kind == 'file':
                actions[menu.addAction('Edit')] = self.edit_row
            else:
                self.add_edit_actions(menu, actions, row)
            if row.kind != 'file':
                actions[menu.addAction('Open in new window')] = self.open_row
                actions[menu.addAction('Rename')] = self.rename_row
                actions[menu.addAction('Edit Part Number…')] = self.renumber_row
        if tree == self.trees[1]:
            from .assembly_ui import members
            selected = members(tuple(entry.data(0, _ROLE) for entry in tree.selectedItems()) if item.isSelected() else (group or row,))
            menu.addSeparator()
            if row.kind == 'occurrence':
                actions[menu.addAction('Copy')] = lambda unused: self.copy_rows(selected)
                actions[menu.addAction('Move Components')] = lambda unused: self.move_rows(selected)
                actions[menu.addAction('Remove instance…')] = (lambda unused: choose_member(self, group, self.remove_instance)) if group else self.remove_instance
            elif row.kind == 'assembly' and row.path:
                actions[menu.addAction('Copy')] = lambda unused: self.copy_rows(selected)
            if row.kind in ('file', 'occurrence', 'assembly'):
                paste = menu.addAction('Paste')
                paste.setEnabled(bool(self._clipboard))
                actions[paste] = self.paste_row
        has_visibility = False
        try:
            if not component_row:
                raise ValueError('No component setting for this row')
            owner, child = self._display_target(row)
        except ValueError:
            pass
        else:
            expected = (identity(owner), identity(child) if child is not None else None)
            part_type, shown = display.state(child if child is not None else owner)
            from .assembly_visibility import protected
            is_root = protected(self, row)
            if group is not None:
                from .assembly_ui import group_display
                try:
                    group_states = [display.state(c if c is not None else o)
                                    for o, c in (self._display_target(member) for member in group.children)]
                except ValueError:
                    group_states = []
            menu.addSeparator()
            types = menu.addMenu('Part Type') if child is not None else None
            if group is not None and types is not None:
                types.setEnabled(bool(group_states))
            from .appearance_ui import part_type_action
            for title in display.TYPES if types is not None else ():
                action = part_type_action(types, title, part_type, is_root)
                actions[action] = lambda r, value=title: self.set_display(r, part_type=value, expected=expected)
                if group is not None:
                    action.setChecked(all(kind == title for kind, visible in group_states))
                    actions[action] = lambda unused, value=title: group_display(self, group, part_type=value)
            visibility = menu.addMenu('Visibility')
            has_visibility = True
            from .assembly_visibility import blocking_parent
            hidden_parent = blocking_parent(self,group or row) if tree==self.trees[1] else None
            if group is not None:
                visibility.setEnabled(bool(group_states))
            for title, value in (('Shown', True), ('Hidden', False)):
                action = visibility.addAction(title); action.setCheckable(True); action.setChecked(value == shown)
                action.setEnabled(not hidden_parent and not (value and part_type == 'Empty'))
                if hidden_parent:action.setToolTip('Hidden by '+hidden_parent+'. Show the parent to change this item.')
                actions[action] = lambda r, value=value: self.set_display(r, shown=value, expected=expected)
                if group is not None:
                    action.setChecked(all(visible == value for kind, visible in group_states))
                    action.setEnabled(not hidden_parent and (not value or all(kind != 'Empty' for kind, visible in group_states)))
                    actions[action] = lambda unused, value=value: group_display(self, group, shown=value)
        if tree == self.trees[1] and not has_visibility and row is not None and row.kind in ('occurrence', 'assembly'):
            from .assembly_visibility import add_menu
            add_menu(self, menu, actions, group or row)
        if tree == self.trees[1] and row is not None and row.kind == 'occurrence':
            from .assembly_ui import add_group_action
            add_group_action(self, item, menu, actions)
        binding = self._binding
        # Capture a Python callback while the native action is alive. Qt may
        # replace nested QAction wrappers as the popup closes.
        chosen_callbacks = []
        for action, callback in actions.items():
            action.triggered.connect(lambda checked=False, callback=callback: chosen_callbacks.append(callback))
        menu.exec_(tree.viewport().mapToGlobal(point))
        if chosen_callbacks:
            try:
                if self._current() != binding:
                    raise ValueError('The active file tab changed; select the item again')
                if group is not None:
                    current_group = self._maps[1].get(group.key)
                    if current_group is None or current_group.data(0, _ROLE).children != group.children:
                        raise ValueError('The group changed; reopen its menu')
                chosen_callbacks[-1](row)
            except (ValueError, RuntimeError, ReferenceError) as error:
                self._message(str(error))
        menu.deleteLater()

    def remove_instance(self, row):
        from .instance_remove_ui import open_dialog
        return open_dialog(self, row)

    def add_component_rows(self, rows):
        from .component_add import add_selected
        parts = [self._checked(row)[1] for row in rows if row.kind == 'model']
        return add_selected(self, parts)

    def export_rows(self, rows):
        from .part_transfer import ExportDialog
        _, expected = self._import_target()
        parts = [self._checked(row)[1] for row in rows if row.kind == 'model']
        def guard():
            if self._import_target()[1] != expected:
                raise ValueError('The editing context changed; reopen Export parts')
            for row in rows:
                if row.kind == 'model':
                    self._checked(row)
        dialog = ExportDialog(self, parts, guard)
        dialog.exec_()
        dialog.deleteLater()

    def move_rows(self, rows):
        from .movement import open_task
        return open_task(self, rows)

    def move_selected(self):
        try:
            rows = [item.data(0, _ROLE) for item in self.trees[1].selectedItems()]
            from .assembly_ui import members
            self.move_rows([row for row in members(rows) if row.kind == 'occurrence'])
        except (ValueError, RuntimeError, ReferenceError) as error:
            self._message(str(error))

    def _selection_changed(self, tree):
        if self._updating or self._selecting or self._closed or self._recovery:
            return
        rows = [item.data(0, _ROLE) for item in tree.selectedItems()]
        group_task = self._history_group_task
        if group_task is not None and tree is self.trees[2]:
            group_task.pick(row.ref for row in rows if row.kind == 'history')
        self._selecting = True
        try:
            selections = []
            for row in rows:
                if not row.ref or row.kind in ('history_group', 'measurement_group', 'feature_group',
                                               'history_component', 'constraints', 'instance_group'):
                    continue
                _, obj = self._checked(row)
                selections.append(row.selection or (obj.Document.Name, obj.Name, ''))
            Gui.Selection.clearSelection()
            for doc, name, sub in selections:
                Gui.Selection.addSelection(doc, name, sub)
        except (ValueError, RuntimeError, ReferenceError) as error:
            self._message(str(error))
        finally:
            self._selecting = False
        if tree == self.trees[2]:
            self._sync_selection()
        else:
            self._image_outline.clear()
            self._history_preview.clear()

    def _pick_history_row(self, item, column):
        tree = getattr(self, 'relationships', None)
        if tree is not None and isValid(tree) and tree.isVisible():
            tree.history_clicked()
        task = self._history_group_task
        row = item.data(0, _ROLE)
        if task is not None and row.kind == 'history' and item.isSelected():
            task.pick((row.ref,))

    @staticmethod
    def _selection_refs():
        return {(entry.DocumentName, entry.ObjectName, sub)
                for entry in Gui.Selection.getSelectionEx('', 0)
                for sub in entry.SubElementNames or ('',)}

    def _sync_selection(self, reveal=False, show_history=False):
        from . import relationships
        if not self._binding or self._recovery:
            self._image_outline.clear()
            self._history_preview.clear()
            relationships.refresh(self)
            return
        if self._closed or self._selecting or self._updating:
            return
        selected = self._selection_refs()
        from .history_selection import matches, resolved_picks
        picks = tuple(resolved_picks(selected))
        current = self._current()
        self._update_image_outline(current, picks)
        parts, occurrences = component_selection(selected,
            [item.data(0, _ROLE) for item in self._maps[0].values()],
            [item.data(0, _ROLE) for item in self._maps[1].values()])
        for index, (tree, items) in enumerate(zip(self.trees, self._maps)):
            blocker = QtCore.QSignalBlocker(tree)
            reveal_item = None
            history_refs = []
            for item in items.values():
                row = item.data(0, _ROLE)
                if not row.ref:
                    continue
                if index == 2 and row.kind == 'feature_group':
                    # History headers are local selection, without native geometry picks.
                    if show_history:
                        item.setSelected(False)
                    continue
                selection = row.selection or (row.ref[0], row.ref[2], '')
                chosen = (row.kind not in ('history_group', 'measurement_group', 'feature_group',
                                           'history_component', 'constraints', 'instance_group')
                          and selection in selected)
                if index == 2 and row.kind == 'history' and not chosen:
                    chosen = matches(selection, row.ref, picks)
                if index == 0 and row.kind == 'model':chosen = row.ref in parts
                if index == 1 and row.kind in ('assembly', 'occurrence'):chosen = row.key in occurrences
                if index == 1 and row.kind == 'instance_group':
                    def contains(entries):
                        return any(r.key in occurrences or contains(r.children) for r in entries)
                    chosen = contains(row.children)
                newly_selected = chosen and not item.isSelected()
                item.setSelected(chosen)
                if index == 2 and chosen and row.kind == 'history':
                    history_refs.append(row.ref)
                # Rebuilding History reselects existing viewport picks. Only a
                # fresh selection event should reopen a manually folded section.
                if chosen and (reveal or (index != 2 and newly_selected)):
                    visible_item = item
                    parent = item.parent()
                    while parent is not None:
                        # Preserve exact native selection without turning a condensed
                        # presentation group into an expandable assembly branch.
                        if parent.data(0, _ROLE).kind != 'instance_group':
                            parent.setExpanded(True)
                        else:visible_item = parent
                        parent = parent.parent()
                    if reveal_item is None:reveal_item = visible_item
            if reveal_item is not None:
                if index == 2 and show_history and current == self._binding and self._history_eyes:
                    self.tabs.setCurrentIndex(2)
                tree.scrollToItem(reveal_item)
            del blocker
            if (index == 2 and show_history and current == self._binding
                    and self._history_group_task is not None):
                self._history_group_task.pick(history_refs)
        self._preview_history()
        relationships.refresh(self)

    def _visibility_changed(self, item, column):
        if self._updating or self._closed or self._history_eyes or column != 0:
            return
        row = item.data(0, _ROLE)
        if row.visible is None:
            return
        try:
            self.set_file_origin_visibility((row,), item.checkState(0) == QtCore.Qt.Checked)
        except (ValueError, RuntimeError, ReferenceError) as error:
            self._message(str(error))

    def set_file_origin_visibility(self, rows, shown):
        doc, _ = self._checked(rows[0])
        root = document.validate(doc)
        origin = root.Origin
        targets = tuple(self._checked(row)[1] for row in rows)
        if self._context(*self._binding)[0] is not None or any(
                obj != origin and obj not in origin.OriginFeatures for obj in targets):
            raise ValueError('Select the file coordinate geometry again.')
        with document.visibility_transaction(doc, 'Change origin visibility'):
            for obj in targets:
                obj.Visibility = shown
            if shown:
                origin.Visibility = True
        self.schedule()

    def closeEvent(self, event):
        if getattr(self, '_ui_mode_managed', False):
            # A managed dock is reused, so dispose() will not release drag handles.
            from . import movement
            if movement._active is not None and movement._active.panel is self:
                movement._active.finish()
            self.hide()
            event.ignore()
            return
        self.dispose()
        super().closeEvent(event)

    def dispose(self):
        from . import file_search_task
        if file_search_task._active is not None:
            file_search_task._active.reject()
        from . import appearance_task
        if appearance_task._active is not None:
            appearance_task._active.reject()
        if self._closed:
            return
        if self._history_group_task is not None:
            self._history_group_task.reject()
        self._image_outline.clear()
        self._history_preview.clear()
        self._sketch_exit_fit = None
        self._restore_sketch_coordinates()
        self._restore_feature_tab()
        from . import movement
        if movement._active is not None and movement._active.panel is self:
            movement._active.finish()
        from . import instance_task
        if instance_task._active is not None:
            instance_task._active.finish()
        from . import clone_task
        if clone_task._active is not None:
            clone_task._active.reject()
        self._closed = True
        self.layers.dispose()
        isolation.close_all()
        self._timer.stop()
        App.removeDocumentObserver(self)
        Gui.removeDocumentObserver(self)
        Gui.Selection.removeObserver(self)
        editing.remove_context_observer(self.schedule)
        for widget in self._task_views:
            try:
                QtCore.QObject.disconnect(widget, QtCore.SIGNAL('taskUpdate()'), self._part_dialog_updated)
            except RuntimeError:
                pass
        self._task_views.clear()
        if self._mdi is not None and isValid(self._mdi):
            self._mdi.subWindowActivated.disconnect(self.schedule)
        for (doc, view), state in self._states:
            try:
                if hasattr(view, 'setComponentFade'):
                    view.setComponentFade()
                if hasattr(view, 'setComponentHiddenPaths'):
                    view.setComponentHiddenPaths()
                if hasattr(view, 'setDocumentContext'):
                    view.setDocumentContext()
            except (RuntimeError, ReferenceError):
                pass
        self._states.clear()
        self._clipboard = ()
        self._binding = None


def show_created_component(doc, definition, path=()):
    """Creation-only navigation; factories/imports do not change the active part."""
    if path:
        editing.edit(path)
    else:
        editing.edit_unused(doc, definition)
    from . import ui_modes
    ui_modes.apply_modes()
    widget = _panel
    if widget is not None and not widget._closed:
        widget.refresh()
        widget._select_context(doc)
        widget.tabs.setCurrentIndex(2)
        Gui.Selection.clearSelection()
        widget._sync_selection()
        if ui_modes.modes()[0] == 'Plus':
            widget.show()
            widget.raise_()


def begin_feature_task(task):
    from . import task_selection
    task_selection.begin(task)
    from . import diagnostics
    diagnostics.breadcrumb('Open ' + type(task).__name__, task)
    from . import feature_visibility
    saved = None
    origins = getattr(task, 'origin_visibility', None)
    if origins is not None:
        saved = feature_visibility.snapshot(task.definition)
        saved.update(origins.saved)
    feature_visibility.begin(task, saved=saved)
    if _panel is not None and not _panel._closed:
        task._history_panel = _panel
        _panel.begin_feature_task(task)


def end_feature_task(task):
    if getattr(task, 'plane_session', None):
        task.plane_session.cancel()
    from . import task_selection
    task_selection.end(task)
    from . import feature_visibility
    feature_visibility.end(task)
    owner = getattr(task, '_history_panel', None)
    if owner is not None:
        owner.end_feature_task(task)
        task._history_panel = None


def show_panel():
    """Create or show the shared panel; ui_modes controls normal presentation."""
    global _panel
    if _panel is None or _panel._closed:
        if _panel is not None:
            previous, _panel = _panel, None
            Gui.getMainWindow().removeDockWidget(previous)
            previous.deleteLater()
        _panel = ComponentPanel(Gui.getMainWindow())
        Gui.getMainWindow().addDockWidget(QtCore.Qt.LeftDockWidgetArea, _panel)
    _panel.show()
    _panel.raise_()
    _panel.schedule()
    return _panel
