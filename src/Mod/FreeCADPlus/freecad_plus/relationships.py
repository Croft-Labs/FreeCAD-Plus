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
        self.setHeaderLabels(['Nickname', 'Feature name', 'Relationship type'])
        self.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.itemClicked.connect(self._follow)
        self._source = self._linked = None
        self._overlay = None
        self._sizing = False
        self._manual = False
        self.setIndentation(16)
        self.setHorizontalScrollMode(QtWidgets.QAbstractItemView.ScrollPerPixel)
        self.setIconSize(QtCore.QSize(17, 17))
        self.header().setStretchLastSection(False)
        self.header().setSectionResizeMode(QtWidgets.QHeaderView.Interactive)
        self.header().setMinimumSectionSize(52)
        self.header().sectionResized.connect(self._resized)
        self.setStyleSheet('QTreeView::item { padding: 4px 4px; }')

    def _resized(self, index, old, new):
        if not self._sizing and self.isVisible() and old > 0:
            self._manual = True

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not self._manual and self.viewport().width() > 0:
            self._sizing = True
            try:
                # Keep captions readable on first use. Manual widths survive every refresh.
                width = max(self.viewport().width(), self.header().sectionSizeHint(2) / .27)
                for i, ratio in enumerate((.35, .38, .27)):
                    self.header().resizeSection(i, int(width * ratio))
            finally:
                self._sizing = False

    def hideEvent(self, event):
        self.release()
        super().hideEvent(event)

    def history_clicked(self):
        # A click on the same highlighted row produces no native selection change.
        if self._linked:
            self.release()
            self.refresh()

    def release(self):
        self._linked = None
        if self._overlay is not None:
            scene, node = self._overlay
            self._overlay = None
            try:
                if scene.findChild(node) >= 0:
                    scene.removeChild(node)
            except (RuntimeError, ReferenceError):
                pass  # The document may have closed its scene first.

    def _follow(self, item, column):
        record = item.data(0, QtCore.Qt.UserRole)
        if not record:
            return
        dock = self.dock
        history = dock.trees[2]
        entry = dock._maps[2].get(record.key)
        if entry is None or entry.data(0, QtCore.Qt.UserRole).selection != record.selection:
            self.refresh()
            return
        self.release()
        self._linked = record.selection
        # Let History resolve the active occurrence and publish its native viewport pick.
        dock.tabs.setCurrentIndex(2)
        history.setCurrentItem(entry, 0, QtCore.QItemSelectionModel.ClearAndSelect
                               | QtCore.QItemSelectionModel.Rows)
        history.scrollToItem(entry)
        if self._linked and history.selectedItems() == [entry] and record.visible is False:
            self._preview_hidden(record)

    def _preview_hidden(self, record):
        """Temporarily outline consumed inputs without changing their visibility or undo state."""
        import FreeCAD as App
        import FreeCADGui as Gui
        import Part
        from .appearance_highlight import preferences
        from .task_panel.native_preview import branch
        enabled, color, _, _ = preferences()
        if not enabled:
            return
        try:
            doc, name, path = record.selection
            root = App.getDocument(doc).getObject(name)
            obj = panel.lookup(record.ref)
            if obj.TypeId == 'App::Plane':
                # Origin planes are view-only. Size their highlight to the inspected geometry.
                source = panel.lookup(self._source)
                span = max(1., source.Shape.BoundBox.DiagonalLength) if hasattr(source, 'Shape') else 1.
                shape = Part.makePlane(span, span, App.Vector(-span / 2, -span / 2, 0))
                shape.Placement = root.getSubObject(path, 3)
            else:
                shape = Part.getShape(root, path, needSubElement=True)
            if shape.isNull():
                return
            rgb = tuple((color >> shift & 255) / 255. for shift in (24, 16, 8))
            node = branch(shape, App.Placement(), rgb, rgb, overlay=True, edges_only=True)
            node.setName('PlusRelationshipOutline')
            scene = Gui.getDocument(doc).activeView().getSceneGraph()
            scene.addChild(node)
            self._overlay = scene, node
        except (RuntimeError, ReferenceError, ValueError, TypeError) as error:
            self.dock._message(str(error))

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def refresh(self):
        dock = self.dock
        if dock._closed or dock._recovery or not dock._binding:
            self.release()
            self.clear()
            return
        history = dock.trees[2]
        selected = history.selectedItems()
        current = selected[0].data(0, QtCore.Qt.UserRole) if len(selected) == 1 else None
        # Native selection notifications also arrive for our own History pick.
        # Keep the source list and the user's scroll position while inspecting its rows.
        if (current and self._linked and self._linked == current.selection
                and ('history', self._source) in dock._maps[2]):
            return
        self.release()
        self.clear()
        self._source = None
        if not current or current.kind != 'history':
            QtWidgets.QTreeWidgetItem(self, ['Select one History item.'])
            return
        self._source = current.ref
        try:
            owner, _ = dock._assembly_eye_context
            items = {}
            # The panel keeps its History map in display order, including folded groups.
            for item in dock._maps[2].values():
                row = item.data(0, QtCore.Qt.UserRole)
                if row and row.kind == 'history':
                    items[panel.lookup(row.ref)] = item
            target = panel.lookup(current.ref)
            groups = relationships(owner, list(items), target)
            for title, entries in zip(('Attachments', 'Precedents', 'Dependents'), groups):
                section = QtWidgets.QTreeWidgetItem(self, [title])
                section.setFlags(section.flags() & ~QtCore.Qt.ItemIsSelectable)
                section.setFirstColumnSpanned(True)
                font = self.font()
                font.setBold(True)
                section.setFont(0, font)
                section.setBackground(0, self.palette().alternateBase())
                for obj, role in entries:
                    item = items[obj]
                    name = item.text(history.FEATURE_NAME) or item.text(0)
                    alias = item.text(history.NICKNAME) or name
                    row = QtWidgets.QTreeWidgetItem(section, [alias, name, role])
                    row.setData(0, QtCore.Qt.UserRole, item.data(0, QtCore.Qt.UserRole))
                    row.setIcon(0, item.icon(0))
                    for column in range(3):
                        row.setToolTip(column, row.text(column))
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
