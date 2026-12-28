# SPDX-License-Identifier: LGPL-2.1-or-later
"""Properties projection of the active component's History dependency graph."""
from PySide6 import QtCore, QtWidgets
from shiboken6 import isValid

from . import document, planes, panel


def _supports(obj):
    """Plus placement and native attachment properties use LinkSub or LinkSubList."""
    result = {}
    for prop, description in (('PlaneReferences', 'Sketch plane'), ('AttachmentSupport', 'Support'),
                       ('Support', 'Support'), ('OriginPoint', 'Origin'), ('AxisReferences', 'Axis')):
        if prop not in obj.PropertiesList:
            continue
        value = getattr(obj, prop)
        for ref in value if isinstance(value, list) else [value]:
            source = ref[0] if isinstance(ref, tuple) else ref
            role = description
            if source is None or not hasattr(source, 'TypeId'):
                continue
            if obj.isDerivedFrom('Sketcher::SketchObject') and (
                    planes.is_plane(source) or source.TypeId in ('App::Plane', 'PartDesign::Plane')):
                role = 'Sketch plane'
            result.setdefault(source, role)
    return result


def relationships(owner, ordered, selected):
    """Walk both directions once, keeping the visible producers in History order."""
    inputs = document._history_dependencies(owner, ordered)
    outputs = {obj: set() for obj in ordered}
    for consumer, sources in inputs.items():
        for source in sources:
            outputs[source].add(consumer)

    def related(graph):
        reached = document._history_ancestors(graph, selected)
        return [(obj, 'Direct' if obj in graph[selected] else 'Indirect')
                for obj in ordered if obj != selected and obj in reached]

    supports = _supports(selected)
    attachments = [(obj, supports[obj]) for obj in ordered if obj in supports]
    return attachments, related(inputs), related(outputs)


class Relationships(QtWidgets.QTreeWidget):
    def __init__(self, dock):
        super().__init__()
        self.dock = dock
        self.setObjectName('propertyRelationships')
        self.setColumnCount(2)
        self.setHeaderHidden(True)
        self.setSelectionMode(QtWidgets.QAbstractItemView.NoSelection)
        self.setIndentation(16)
        self.setIconSize(QtCore.QSize(17, 17))
        self.header().setStretchLastSection(False)
        self.header().setSectionResizeMode(0, QtWidgets.QHeaderView.Stretch)
        self.header().setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeToContents)
        self.setStyleSheet('QTreeView::item { padding: 4px 4px; }')

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def refresh(self):
        self.clear()
        dock = self.dock
        if dock._closed or dock._recovery or not dock._binding:
            return
        history = dock.trees[2]
        selected = history.selectedItems()
        if len(selected) != 1 or selected[0].data(0, QtCore.Qt.UserRole).kind != 'history':
            QtWidgets.QTreeWidgetItem(self, ['Select one History item.'])
            return
        try:
            owner, _ = dock._assembly_eye_context
            items = {}
            # The panel keeps its History map in display order, including folded groups.
            for item in dock._maps[2].values():
                row = item.data(0, QtCore.Qt.UserRole)
                if row and row.kind == 'history':
                    items[panel.lookup(row.ref)] = item
            target = panel.lookup(selected[0].data(0, QtCore.Qt.UserRole).ref)
            groups = relationships(owner, list(items), target)
            for title, entries in zip(('Attachments', 'Precedents', 'Dependents'), groups):
                section = QtWidgets.QTreeWidgetItem(self, [title])
                section.setFirstColumnSpanned(True)
                font = self.font()
                font.setBold(True)
                section.setFont(0, font)
                section.setBackground(0, self.palette().alternateBase())
                for obj, role in entries:
                    item = items[obj]
                    name = item.text(history.FEATURE_NAME) or item.text(0)
                    row = QtWidgets.QTreeWidgetItem(section, [name, role])
                    row.setIcon(0, item.icon(0))
                    alias = item.text(0)
                    row.setToolTip(0, name if not alias or alias == name else name + '\n' + alias)
                    row.setForeground(1, self.palette().placeholderText())
                section.setExpanded(True)
        except (RuntimeError, ValueError, ReferenceError) as error:
            self.clear()
            QtWidgets.QTreeWidgetItem(self, [str(error)])


class PropertyTabBar(panel.ComponentTabBar):
    def tabSizeHint(self, index):
        size = super().tabSizeHint(index)
        # Leave equal space for all three pages even in the narrow dock.
        width = (self.parentWidget().width() - 2) // max(1, self.count())
        size.setWidth(min(size.width(), max(60, width)))
        return size

    def minimumTabSizeHint(self, index):
        return self.tabSizeHint(index)


def install(properties, dock):
    tabs = properties.findChild(QtWidgets.QTabWidget, 'propertyTab')
    if tabs is None:
        return
    tree = tabs.findChild(QtWidgets.QTreeWidget, 'propertyRelationships')
    if tree is None:
        # Qt requires installing the custom tab bar before inserting any pages.
        current = tabs.currentWidget()
        pages = [(tabs.widget(i), tabs.tabText(i)) for i in range(tabs.count())]
        with QtCore.QSignalBlocker(tabs):
            tabs.clear()
            tabs.setTabPosition(QtWidgets.QTabWidget.North)
            tabs.setTabBar(PropertyTabBar())
            tabs.tabBar().setExpanding(False)
            tabs.setStyleSheet(dock.tabs.styleSheet())
            for widget, title in pages:
                tabs.addTab(widget, title)
            tree = Relationships(dock)
            tabs.addTab(tree, 'Relationships')
            tabs.setCurrentWidget(current)
    tree.dock = dock
    dock.relationships = tree


def refresh(dock):
    tree = getattr(dock, 'relationships', None)
    if tree is not None and isValid(tree) and tree.isVisible():
        tree.refresh()
