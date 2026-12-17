# SPDX-License-Identifier: LGPL-2.1-or-later
"""Single-document FreeCAD PLM workspace. No modeling task panel dependencies."""
from pathlib import Path

from PySide6 import QtCore as C, QtGui as G, QtWidgets as W
from shiboken6 import isValid

from croft_plm.widget import form
from croft_plm.workspace import Workspace

from . import diagnostics, plm_viewer, procurement, procurement_ui
from .plm_catalog import Collections, retired_project_ids
from .plm_dialogs import Compare, button, heading, hint, horizontal, state, title
from .plm_purchase_columns import Columns, HEADERS


class DockHeading(W.QWidget):
    def __init__(self, title, parent):
        super().__init__(parent)
        self.title = title
        self.setFixedHeight(self.fontMetrics().height() + 8)

    def paintEvent(self, event):
        option = W.QStyleOptionDockWidget()
        option.initFrom(self)
        option.title = self.title
        painter = G.QPainter(self)
        self.style().drawControl(W.QStyle.CE_DockWidgetTitle, option, painter, self)


class DockPane(W.QFrame):
    def paintEvent(self, event):
        # Paint the FreeCAD window's styled background over the native dock.
        # The system palette can differ from FreeCAD's selected light/dark theme.
        window = self.window()
        option = W.QStyleOption()
        option.initFrom(window)
        option.rect = self.rect()
        painter = G.QPainter(self)
        painter.fillRect(event.rect(), self.palette().window())
        window.style().drawPrimitive(W.QStyle.PE_Widget, option, painter, window)
        painter.end()
        super().paintEvent(event)


class WorkspaceDocks(C.QObject):
    """Present PLM content over the saved dock slots without changing the Qt layout."""

    NAMES = ("FreeCADPlusComponentPanel", "Model", "Property view", "Tree view", "Tasks")

    def __init__(self, window, tab):
        super().__init__(window)
        self.window = window
        self.active = False
        self.original = {}
        self.navigation = self.pane("PLM Navigation", tab.nav)
        self.actions = self.pane("PLM Actions", tab.details)
        self.timer = C.QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.sync)
        window.installEventFilter(self)

    def pane(self, title, content):
        frame = DockPane(self.window)
        frame.setObjectName(title.replace(" ", ""))
        frame.setFrameShape(W.QFrame.StyledPanel)
        frame.setAttribute(C.Qt.WA_OpaquePaintEvent)
        layout = W.QVBoxLayout(frame)
        layout.setSizeConstraint(W.QLayout.SetNoConstraint)
        layout.setContentsMargins(1, 1, 1, 1)
        layout.setSpacing(0)
        layout.addWidget(DockHeading(title, frame))
        layout.addWidget(content, 1)
        frame.hide()
        return frame

    def eventFilter(self, watched, event):
        if self.active and event.type() in (C.QEvent.Move, C.QEvent.Resize, C.QEvent.Show,
                                            C.QEvent.Hide, C.QEvent.LayoutRequest):
            self.timer.start(0)
        return False

    def set_active(self, active):
        self.active = active
        self.timer.stop()
        self.sync()

    def sync(self):
        docks = {}
        if self.active:
            for name in self.NAMES:
                dock = self.window.findChild(W.QDockWidget, name)
                if dock is not None:
                    dock.installEventFilter(self)
                    if dock.isVisible() and not dock.isFloating():
                        docks[name] = dock

        left = docks.get(self.NAMES[0]) or docks.get("Model") or docks.get("Tree view")
        right = docks.get("Tasks")
        covered = []
        for pane, dock in ((self.navigation, left), (self.actions, right)):
            if dock is None:
                pane.hide()
                continue
            rect = self.bounds(dock)
            covered.append(dock)
            if pane is self.navigation and dock is not right:
                for name in ("Model", "Property view", "Tree view"):
                    other = docks.get(name)
                    if other is None or other is dock:
                        continue
                    slot = self.bounds(other)
                    if slot.left() == rect.left() and slot.width() == rect.width():
                        gap = slot.top() - rect.bottom() - 1
                        splitter = self.window.style().pixelMetric(W.QStyle.PM_DockWidgetSeparatorExtent)
                        if 0 <= gap <= splitter:
                            rect = rect.united(slot)
                            covered.append(other)
            pane.setGeometry(rect)
            pane.show()
            pane.raise_()

        contents = {dock.widget() for dock in covered if dock.widget() is not None}
        for widget in tuple(self.original):
            if widget not in contents or not isValid(widget):
                enabled = self.original.pop(widget)
                if isValid(widget):
                    widget.setEnabled(enabled)
        for widget in contents - self.original.keys():
            self.original[widget] = widget.isEnabled()
            widget.setEnabled(False)

    def bounds(self, dock):
        return C.QRect(dock.mapTo(self.window, C.QPoint()), dock.size())

    def dispose(self):
        self.set_active(False)
        self.navigation.deleteLater()
        self.actions.deleteLater()
        self.deleteLater()


class CatalogTab(W.QWidget):
    purchase_changed = C.Signal()
    SECTIONS = ("Projects", "Collections", "All Components")
    STATES = ("All states", "Checked out", "Draft", "Released", "Scheduled", "Obsolete", "Abandoned")

    def __init__(self, controller):
        super().__init__()
        self.ctrl = controller
        self.c = controller.c
        self.w = Workspace(self.c)
        self.collections = Collections(self.c)
        self.setObjectName("CroftWorkspace")
        self.route = ("Projects", None)
        self.history = []
        self.focus = self.selection = None
        self.detail_page = "Overview"
        self.mode = "Part Tree"
        self.busy = False
        self.last_change = None
        self.mesh = None
        self.loaded_preview = None
        self.graph = {}
        self.visible_branches = set()
        self._building_tree = False

        self.nav = W.QListWidget(self)
        self.nav.setAccessibleName("PLM Navigation")
        self.nav.setSpacing(3)
        self.nav.setStyleSheet("QListWidget::item { padding: 6px 8px; }")
        for section, icon in zip(self.SECTIONS, (W.QStyle.SP_DirOpenIcon,
                                                W.QStyle.SP_DirIcon, W.QStyle.SP_FileIcon)):
            self.nav.addItem(W.QListWidgetItem(self.style().standardIcon(icon), section))
        self.nav.itemClicked.connect(self.navigate)
        self.nav.itemActivated.connect(self.navigate)

        body = W.QVBoxLayout(self)
        self.back_button = button("‹ Back", lambda: self.safe(self.back))
        self.back_button.setToolTip("Return to the previous PLM page")
        self.title = heading("Projects", 21)
        body.addLayout(horizontal(self.back_button, self.title, None))
        self.note = hint("")
        body.addWidget(self.note)
        self.middle = W.QStackedWidget()
        body.addWidget(self.middle, 1)

        page = W.QWidget()
        fields = W.QVBoxLayout(page)
        fields.setContentsMargins(0, 0, 0, 0)
        self.tools = W.QHBoxLayout()
        fields.addLayout(self.tools)
        self.search = W.QLineEdit()
        self.search.setClearButtonEnabled(True)
        self.search.setPlaceholderText("Filter by part number, name or file")
        self.kind = W.QComboBox()
        self.lifecycle = W.QComboBox()
        self.lifecycle.addItems(self.STATES)
        self.procurement = W.QComboBox()
        self.procurement.addItems(("All procurement", *procurement.TYPES))
        fields.addLayout(horizontal(self.search, self.kind, self.lifecycle, self.procurement))
        self.nested = W.QCheckBox("Include subcollections")
        self.nested.setChecked(True)
        fields.addWidget(self.nested)
        self.tree = W.QTreeWidget()
        self.tree.setSelectionBehavior(W.QAbstractItemView.SelectRows)
        self.tree.setEditTriggers(W.QAbstractItemView.NoEditTriggers)
        self.tree.setUniformRowHeights(True)
        fields.addWidget(self.tree)
        self.status = hint("")
        fields.addWidget(self.status)
        self.middle.addWidget(page)

        part = W.QWidget()
        box = W.QVBoxLayout(part)
        box.setContentsMargins(0, 0, 0, 0)
        self.orientation = W.QComboBox()
        self.orientation.addItems(("Isometric", "Front", "Top"))
        self.preview = plm_viewer.View()
        box.addLayout(horizontal(heading("Saved revision", 14), self.orientation,
                                 button("Fit", self.preview.fit), None))
        box.addWidget(self.preview, 1)
        self.middle.addWidget(part)
        self.details = W.QScrollArea(self)
        self.details.setWidgetResizable(True)
        self.details.viewport().setAutoFillBackground(False)
        self.details.setStyleSheet("QScrollArea { background: transparent; }")

        self.pricing = Columns(self.tree, self.c)
        self.pricing.changed.connect(self.purchase_changed)
        self.tree.currentItemChanged.connect(lambda *_: self.safe(self.select))
        self.tree.itemActivated.connect(lambda *args: self.safe(lambda: self.activate(*args)))
        self.tree.itemExpanded.connect(lambda node: self.safe(lambda: self.load_branch(node)))
        for signal in (self.search.textChanged, self.kind.currentIndexChanged,
                       self.lifecycle.currentIndexChanged, self.procurement.currentIndexChanged, self.nested.toggled):
            signal.connect(lambda *_: self.safe(self.refresh))
        self.orientation.currentTextChanged.connect(lambda *_: self.safe(self.render_geometry))
        shortcut = G.QShortcut(G.QKeySequence("Alt+Left"), self)
        shortcut.setContext(C.Qt.WidgetWithChildrenShortcut)
        shortcut.activated.connect(lambda: self.safe(self.back))
        self.timer = C.QTimer(self)
        self.timer.setInterval(1500)
        self.timer.timeout.connect(lambda: self.safe(self.poll))
        self.timer.start()
        self.refresh()

    @property
    def view(self):
        return self.route[0]

    def navigate(self, item):
        self.safe(lambda: self.go(item.text()))

    def safe(self, action):
        try:
            return action()
        except Exception as exc:
            self.message(str(exc), error=True)

    def message(self, text, *, error=False):
        self.note.setText(text)
        self.note.setVisible(bool(text))
        self.note.setStyleSheet("color:#af3838;" if error else "")
        if error:
            diagnostics.report("Croft PLM workspace operation failed",
                               event="plm_workspace_error", operation="Croft PLM",
                               context={"page": self.view})

    def version(self):
        return self.c._db.total_changes, self.c._db.execute("PRAGMA data_version").fetchone()[0]

    def refresh_purchases(self):
        self.pricing.load(self.pricing.start)
        if self.pricing.start is not None:
            iterator = W.QTreeWidgetItemIterator(self.tree)
            while iterator.value():
                node = iterator.value()
                self.pricing.fill(self.tree.indexFromItem(node), node.data(0, C.Qt.UserRole))
                iterator += 1
        self.last_change = self.version()
        if self.focus:
            self.inspector()

    def poll(self):
        if (self.isVisible() and not self.busy
                and self.tree.state() != W.QAbstractItemView.EditingState
                and not W.QApplication.activeModalWidget() and self.version() != self.last_change):
            self.refresh()

    def saved_state(self):
        return (self.route, self.search.text(), self.kind.currentText(), self.lifecycle.currentText(),
                self.procurement.currentText(), self.nested.isChecked(), self.mode,
                self.focus, self.detail_page, self.expanded_nodes())

    @staticmethod
    def node_path(node):
        path = []
        while node:
            path.append(node.data(0, C.Qt.UserRole)["id"])
            node = node.parent()
        return tuple(reversed(path))

    def expanded_nodes(self):
        result = set()
        iterator = W.QTreeWidgetItemIterator(self.tree)
        while iterator.value():
            node = iterator.value()
            if node.isExpanded():
                result.add(self.node_path(node))
            iterator += 1
        return result

    def go(self, view, target=None):
        route = (view, target)
        if route == self.route:
            return
        self.history.append(self.saved_state())
        self.route = route
        self.mode = "Part Tree"
        self.detail_page = "Overview"
        self.message("")
        self.busy = True
        try:
            self.search.clear()
            self.lifecycle.setCurrentIndex(0)
            self.procurement.setCurrentIndex(0)
            self.nested.setChecked(True)
        finally:
            self.busy = False
        self.refresh(reset=True)

    def back(self):
        if not self.history:
            return
        (self.route, search, kind, lifecycle, buying, nested,
         self.mode, key, self.detail_page, nodes) = self.history.pop()
        self.message("")
        self.busy = True
        try:
            self.search.setText(search)
            self.lifecycle.setCurrentText(lifecycle)
            self.procurement.setCurrentText(buying)
            self.nested.setChecked(nested)
        finally:
            self.busy = False
        self.refresh(reset=True, key=key, kind=kind, expanded=nodes)

    def update_route(self):
        view, key = self.route
        origin = next((route[0] for route, *_ in reversed(self.history) if route[0] != "Open"),
                      "All Components") if view == "Open" else view
        section = {"Project": "Projects", "Collection": "Collections", "Assembly": "All Components",
                   "Related files": "Projects"}.get(origin, origin)
        with C.QSignalBlocker(self.nav):
            self.nav.setCurrentRow(self.SECTIONS.index(section) if section in self.SECTIONS else -1)
        self.back_button.setEnabled(bool(self.history))
        self.middle.setCurrentIndex(int(view == "Open"))
        if view in ("Project", "Related files"):
            project = self.project(key)
            caption = project["name"] + (" / Related files" if view == "Related files" else "")
        elif view == "Collection":
            caption = self.collections.path(key)
        elif view == "Open":
            caption = title(self.c.revision(key))
        elif view == "Assembly":
            caption = title(self.c.revision(key))
        else:
            caption = view
        if self.c.read_only:
            caption += " · Read-only"
        self.title.setText(caption)

    def project(self, key):
        project = next((p for p in self.w.projects() if p["id"] == key), None)
        if project is None:
            raise ValueError("This project is no longer available. Use Back to return to the list.")
        return project

    def refresh(self, reset=False, *, key=None, kind=None, expanded=None):
        if self.busy:
            return
        self.busy = True
        try:
            view, target = self.route
            self.update_route()
            if view == "Open":
                self.focus = target if reset else self.focus or target
                self.selection = self.w.item(self.focus)
                self.inspector()
                self.last_change = self.version()
                if reset or self.mesh is None:
                    self.preview.scene().clear()
                    self.mesh = None
                    self.loaded_preview = None
                    self.mesh, count = plm_viewer.load_mesh(self.ctrl.library, target, with_count=True)
                    self.render_geometry()
                    self.loaded_preview = (target, count)
                return
            self.mesh = None
            self.loaded_preview = None
            key = key or (None if reset else self.focus)
            if expanded is None:
                expanded = set() if reset else self.expanded_nodes()
            previous = self.tree.currentItem()
            if previous and not reset and not key:
                key = previous.data(0, C.Qt.UserRole)["id"]
            self.detach_rows()
            self.graph.clear()
            self.visible_branches.clear()
            self.configure_tools(kind if kind is not None else ("" if reset else self.kind.currentText()))
            self.populate()
            if expanded:
                # Parents are restored before children, including groups loaded on demand.
                def restore(parent):
                    for i in range(parent.childCount()):
                        node = parent.child(i)
                        if self.node_path(node) in expanded:
                            self.load_branch(node)
                            node.setExpanded(True)
                            restore(node)
                restore(self.tree.invisibleRootItem())
            if key:
                iterator = W.QTreeWidgetItemIterator(self.tree)
                while iterator.value():
                    if iterator.value().data(0, C.Qt.UserRole)["id"] == key:
                        self.tree.setCurrentItem(iterator.value())
                        break
                    iterator += 1
            if not self.tree.currentItem() and view == "Project":
                self.tree.setCurrentItem(self.tree.topLevelItem(0))
            self.last_change = self.version()
            self.status.setText(f"{self.tree.topLevelItemCount()} "
                                + ("root rows" if self.tree.rootIsDecorated() else "rows"))
        finally:
            self.busy = False
        self.select()

    def configure_tools(self, previous):
        view = self.view
        while self.tools.count():
            widget = self.tools.takeAt(0).widget()
            if widget:
                widget.hide()
                widget.deleteLater()

        def add(label, operation, writable=True):
            if not writable or not self.c.read_only:
                self.tools.addWidget(button(label, lambda: self.safe(operation)))

        if view == "Projects":
            add("New Project", self.edit_project)
        elif view in ("Project", "Assembly"):
            for label in ("Part Tree", "Bill of Materials"):
                add(label, lambda mode=label: self.set_mode(mode), False)
                action = self.tools.itemAt(self.tools.count() - 1).widget()
                action.setCheckable(True)
                action.setChecked(self.mode == label)
        elif view in ("Collections", "Collection"):
            add("New Subcollection" if view == "Collection" else "New Collection", self.new_collection)
            add("Import Collection", self.import_collection)
            if view == "Collection":
                add("Save Collection…", self.save_snapshot)
            if view == "Collections" and not self.collections.available():
                add("Add Starter Folders", self.add_starters)
        elif view == "All Components":
            add("New Component", lambda: self.ctrl.dispatch("New Part"))
            add("Import", lambda: self.ctrl.dispatch("Import"))
            add("Import STL / 3MF", self.import_managed)
            add("Resume New", lambda: self.ctrl.dispatch("Resume New"))
            add("Save Collection…", self.save_snapshot)
            add("Change Sets", self.change_sets, False)
        self.tools.addStretch()
        self.kind.clear()
        self.kind.addItems(("Active assemblies", "Archived assemblies", "Legacy groups")
                           if view == "Projects" else ("All types", "Assembly", "Part", "STL", "3MF"))
        if previous:
            self.kind.setCurrentText(previous)
        self.kind.setVisible(view != "Collections")
        self.lifecycle.setVisible(view in ("All Components", "Project", "Assembly", "Collection", "Related files"))
        self.procurement.setVisible(view in ("All Components", "Project", "Assembly", "Collection", "Related files"))
        self.nested.setVisible(view == "Collection")
        self.search.setPlaceholderText("Search projects or top-level assemblies" if view == "Projects" else
                                       "Search collections" if view == "Collections" else "Search number, name or file")

    def detach_rows(self):
        # Back restores the listing while PySide may still hold wrappers
        # for its old items. Transfer ownership to Python before releasing
        # the rows, with no selection notifications during the reset.
        with C.QSignalBlocker(self.tree), C.QSignalBlocker(self.tree.selectionModel()):
            self.tree.setCurrentItem(None)
            while self.tree.topLevelItemCount():
                self.tree.takeTopLevelItem(self.tree.topLevelItemCount() - 1)

    def columns(self, labels, *, tree=False, purchases=False):
        self.tree.setRootIsDecorated(tree)
        self.tree.setColumnCount(len(labels) + (len(HEADERS) if purchases else 0))
        self.tree.setHeaderLabels(list(labels) + (list(HEADERS) if purchases else []))
        self.tree.header().setStretchLastSection(False)
        self.tree.header().setSectionResizeMode(W.QHeaderView.ResizeToContents)
        self.tree.header().setSectionResizeMode(1 if len(labels) > 1 else 0, W.QHeaderView.Stretch)
        self.pricing.load(len(labels) if purchases else None)

    def node(self, entry, values, parent=None):
        item = W.QTreeWidgetItem([str(v) for v in values])
        item.setData(0, C.Qt.UserRole, entry)
        if parent is None:
            self.tree.addTopLevelItem(item)
        else:
            parent.addChild(item)
        return item

    def matches(self, row):
        query = self.search.text().strip().casefold()
        return query in " ".join(row.get(field, "") or "" for field in (
            "name", "part_number", "part_name", "filename", "label")).casefold()

    def matches_component(self, row):
        kind, lifecycle = self.kind.currentText(), self.lifecycle.currentText()
        buying = self.procurement.currentText()
        record = self.buying.get(row.get("part_id"), procurement.Record())
        return (self.matches(row) and (kind == "All types" or kind == row["kind"])
                and (lifecycle == "All states" or lifecycle == self.lifecycle_text(row))
                and (buying == "All procurement" or buying == record.kind))

    def lifecycle_text(self, row):
        if not row.get("part_id"):
            return "Original"
        checked = self.checkouts.get(row["part_id"])
        if checked and checked["revision_id"] == row["id"]:
            return "Checked out"
        value = state(self.c, row)
        return "Draft" if value == "In work" else value

    def populate(self):
        view, target = self.route
        self.checkouts = self.c.checkouts()
        self.buying = procurement.read(self.c)
        if view == "Projects":
            self.columns(("Project", "Top-level assembly", "Saved revision"))
            scope = self.kind.currentText()
            retired = retired_project_ids(self.c)
            for project in self.w.projects():
                if project["id"] in retired:
                    continue
                root = self.w.item(project["root_id"]) if project["root_id"] else {}
                is_assembly = root.get("kind") == "Assembly"
                include = ((scope == "Legacy groups" and not is_assembly) or
                           (is_assembly and project["archived"] == (scope == "Archived assemblies")
                            and scope != "Legacy groups"))
                if include and self.matches(dict(root, name=project["name"])):
                    self.node(dict(project, entry="project"),
                              (project["name"], root.get("part_name", "—"), root.get("label", "—")))
            return
        folders = self.collections.folders()
        if view in ("Collections", "Collection"):
            self.columns(("Name", "Type", "Revision", "Status"))
            parent = target if view == "Collection" else None
            for row in folders.values():
                if row["parent"] == parent and self.matches(row):
                    self.node(dict(row, entry="folder"), (row["name"], "Collection", "—", "—"))
            if view == "Collection":
                for key in self.collections.members(target, recursive=self.nested.isChecked()):
                    row = self.w.item(key)
                    if self.matches_component(row):
                        self.node(row, (row["part_name"], row["kind"], row["label"], self.lifecycle_text(row)))
            return
        if view in ("Project", "Assembly"):
            root = self.project(target)["root_id"] if view == "Project" else target
            nested = self.mode == "Part Tree"
            self.columns(("Number", "Component", "Used rev.", "Qty per parent" if nested else "Total qty",
                          "Status"), tree=nested)
            if not root:
                return
            if nested:
                self.graph = self.w.structure(root)
                for key, row in self.graph.items():
                    if self.matches_component(row) or self.visible_branches.intersection(row["children"]):
                        self.visible_branches.add(key)
                if root in self.visible_branches:
                    top = self.assembly_node(self.graph[root], 1)
                    self.load_branch(top)
                    top.setExpanded(True)
            else:
                totals = procurement.physical(self.c, root, self.buying)
                rows = [(self.w.item(rid), entry["quantity"]) for rid, entry in totals.items()]
                for row, qty in sorted(rows, key=lambda pair: (pair[0]["part_number"].casefold(), pair[0]["ordinal"])):
                    if self.matches_component(row):
                        self.assembly_node(row, qty, tree=False)
            return
        self.columns(("Number", "Component", "Revision", "Type", "Status"), purchases=True)
        if view == "Related files":
            rows = self.w.related(self.project(target))
        elif self.lifecycle.currentText() == "Checked out":
            rows = (self.w.item(r["revision_id"]) for r in self.checkouts.values())
        elif self.lifecycle.currentText() == "Abandoned":
            keys = self.c._db.execute("SELECT id FROM history WHERE disposition='abandoned'")
            rows = (self.w.item(r[0]) for r in keys)
        else:
            rows = self.w.library(history=self.lifecycle.currentText() != "All states")
        for row in rows:
            if self.matches_component(row):
                node = self.node(row, (row["part_number"], row["part_name"], row["label"],
                                       row["kind"], self.lifecycle_text(row)))
                node.setFlags(node.flags() | C.Qt.ItemIsEditable)
                self.pricing.fill(self.tree.indexFromItem(node), row)

    def assembly_node(self, row, qty, parent=None, *, tree=True):
        node = self.node(row, (row["part_number"], row["part_name"], row["label"], qty,
                               self.lifecycle_text(row)), parent)
        if tree and self.visible_branches.intersection(row["children"]):
            node.setChildIndicatorPolicy(W.QTreeWidgetItem.ShowIndicator)
        return node

    def load_branch(self, node):
        if self._building_tree or node.childCount() or not self.graph:
            return
        self._building_tree = True
        try:
            for key, qty in node.data(0, C.Qt.UserRole)["children"].items():
                if key in self.visible_branches:
                    self.assembly_node(self.graph[key], qty, node)
        finally:
            self._building_tree = False

    def set_mode(self, mode):
        self.mode = mode
        self.refresh()

    def select(self):
        if self.busy:
            return
        item = self.tree.currentItem()
        self.selection = item.data(0, C.Qt.UserRole) if item else None
        self.focus = self.selection["id"] if self.selection and self.selection.get("part_id") else None
        self.inspector()

    def activate(self, item, column=0):
        if self.pricing.start is not None and column >= self.pricing.start:
            return
        row = item.data(0, C.Qt.UserRole)
        if row.get("entry") == "project":
            if row.get("root_id") and self.w.item(row["root_id"])["kind"] == "Assembly":
                self.go("Project", row["id"])
            elif not self.c.read_only:
                self.edit_project(row)
        elif row.get("entry") == "folder":
            self.go("Collection", row["id"])
        elif row.get("part_id"):
            self.open_revision(row["id"])

    def open_revision(self, key):
        self.go("Open", key)
        if self.mesh is not None:
            self.ctrl.library.remember(key)

    def show_bom(self, key=None):
        view, target = self.route
        selected_leaf = (key is not None and key == self.focus
                         and self.selection["kind"] != "Assembly")
        if view == "Assembly" and (key is None or selected_leaf):
            self.set_mode("Bill of Materials")
            return
        if view in ("Project", "Related files"):
            root = self.project(target)["root_id"]
            if key in (None, root) or selected_leaf:
                self.go("Project", target)
                self.set_mode("Bill of Materials")
                return
        if key is None and self.selection and self.selection.get("entry") == "project":
            project = self.selection
            if project["root_id"] and self.w.item(project["root_id"])["kind"] == "Assembly":
                self.go("Project", project["id"])
                self.set_mode("Bill of Materials")
                return
        if key is None or self.w.item(key)["kind"] != "Assembly":
            self.go("Projects")
            self.message("Select a project or assembly to view its bill of materials.")
            return
        self.go("Assembly", key)
        self.set_mode("Bill of Materials")

    def render_geometry(self):
        if self.mesh is not None and self.view == "Open":
            image, = plm_viewer.images([self.mesh], plm_viewer.orientation(self.orientation.currentText()))
            self.preview.picture(image)

    def inspector(self):
        previous = self.details.takeWidget()
        if previous:
            previous.hide()
            previous.deleteLater()
        panel = W.QWidget()
        controls = W.QVBoxLayout(panel)

        def action(label, fn, primary=False, writable=False):
            if not writable or not self.c.read_only:
                controls.addWidget(button(label, lambda: self.safe(fn), primary))

        row = self.selection
        view, key = self.route
        if row and row.get("entry") == "project":
            controls.addWidget(heading(row["name"]))
            if row["root_id"] and self.w.item(row["root_id"])["kind"] == "Assembly":
                action("View Project", lambda: self.go("Project", row["id"]), True)
                action("Restore Project" if row["archived"] else "Archive Project",
                       lambda: self.archive_project(row), writable=True)
            else:
                controls.addWidget(hint("This grouping has no top-level CAD assembly. Its files remain in the catalog."))
                action("Copy Membership to Collection", lambda: self.copy_group(row), True, writable=True)
                action("Set Top-level Assembly", lambda: self.edit_project(row), writable=True)
        elif row and row.get("entry") == "folder":
            controls.addWidget(heading(row["name"]))
            action("View Collection", lambda: self.go("Collection", row["id"]), True)
        elif self.focus:
            self.component_actions(controls, action, row)
        elif row:
            controls.addWidget(heading(row["part_name"]))
            controls.addWidget(hint(row["filename"]))
            if row.get("source"):
                controls.addWidget(hint(row["source"]))
        else:
            controls.addWidget(hint("Select an entry to see its details and actions."))

        if view in ("Project", "Related files"):
            project = self.project(key)
            controls.addWidget(heading("Project", 14))
            action("Open Top-level Assembly", lambda: self.open_revision(project["root_id"]))
            if view != "Project" or self.mode != "Bill of Materials":
                action("View Project BOM", lambda: self.show_bom(project["root_id"]))
            if view == "Project":
                action("Related Files", lambda: self.go("Related files", key))
            if not project["archived"]:
                action("Set Top-level Assembly", lambda: self.edit_project(project), writable=True)
                action("Archive Project", lambda: self.archive_project(project), writable=True)
        if view == "Collection":
            folder = self.collections.folders()[key]
            controls.addWidget(heading("Collection", 14))
            action("New Subcollection", self.new_collection, writable=True)
            action("Add Existing Collection", lambda: self.move_collection(folder, add=True), writable=True)
            action("Move Collection", lambda: self.move_collection(folder), writable=True)
            action("Rename Collection", lambda: self.rename_collection(folder), writable=True)
            if self.focus and self.focus in self.collections.members(key):
                action("Remove from Collection", lambda: self.remove_member(key, self.focus), writable=True)
        controls.addStretch()
        self.details.setWidget(panel)
        panel.setAutoFillBackground(False)

    def component_actions(self, controls, action, row):
        key = row["id"]
        revisions = self.c.history(row["part_id"])
        controls.addWidget(heading(row["part_name"], 19))
        checkout = self.c.checkouts().get(row["part_id"])
        status = self.c.status(key)
        controls.addWidget(hint(f"{row['part_number']} · {row['label']} · {state(self.c, row)}"))
        if self.view != "Open":
            action("Open Assembly" if row["kind"] == "Assembly" else "Open Part",
                   lambda: self.open_revision(key), True)
        project_root = self.project(self.route[1])["root_id"] if self.view == "Project" else None
        if row["kind"] == "Assembly" and key != project_root and self.route != ("Assembly", key):
            action("View Assembly BOM", lambda: self.show_bom(key))
        if checkout:
            if checkout["actor_id"] != self.c.actor:
                controls.addWidget(hint("A different catalog member has this component checked out."))
            elif checkout["revision_id"] != key:
                controls.addWidget(hint("Another revision is checked out. Select it to resume or check in."))
            else:
                action("Check In", lambda: self.execute("Check In", key), True, writable=True)
                action("Open Working Copy", lambda: self.execute("Check Out", key), writable=True)
                action("End Checkout", lambda: self.execute("Abandon", key), writable=True)
        elif status == "in_work" and key == self.c.head(row["part_id"])["id"]:
            action("Release", lambda: self.execute("Release", key), True, writable=True)
            action("Check Out Draft", lambda: self.execute("Check Out", key), writable=True)
            action("Abandon Draft", lambda: self.execute("Abandon", key), writable=True)
        elif status == "released":
            action("Revise", lambda: self.execute("Revise", key), True, writable=True)
        if len(revisions) > 1:
            action("Compare Revisions", lambda: self.compare(key))

        labels = ("Overview", "Revisions", "Where Used", "Change History")
        chooser = W.QComboBox()
        chooser.addItems(labels)
        chooser.setCurrentText(self.detail_page)
        chooser.currentTextChanged.connect(lambda page: self.safe(lambda: self.show_detail(page)))
        controls.addWidget(chooser)
        if self.detail_page == "Revisions":
            for record in reversed(revisions):
                date = record["effective_from"] or record["recorded_at"][:10]
                label = f"{record['label']} · {state(self.c, record)} · {date}"
                if record["id"] == key:
                    controls.addWidget(hint(label + " · Selected"))
                else:
                    action(label, lambda rid=record["id"]: self.choose_revision(rid))
        elif self.detail_page == "Where Used":
            parents = self.c.where_used(key, recursive=True)
            if not parents:
                controls.addWidget(hint("No saved assembly uses this exact revision."))
            for rid, qty in parents.items():
                parent = self.c.revision(rid)
                action(f"{parent['part_name']} · {parent['label']} · Qty {qty}",
                       lambda rid=rid: self.open_revision(rid))
        elif self.detail_page == "Change History":
            events = self.c.changes(row["part_id"])
            if not events:
                controls.addWidget(hint("No change history recorded."))
            for event in reversed(events):
                label = event["title"] or event["action"].replace("_", " ").capitalize()
                controls.addWidget(heading(event["number"] + " · " + label, 13))
                notes = event["reason"], event["part_note"]
                controls.addWidget(hint("\n".join(s for s in notes if s) or event["recorded_at"][:10]))
        else:
            controls.addWidget(hint(row["filename"]))
            controls.addWidget(hint(procurement.physical_description(self.c, row)))
            controls.addWidget(hint(f"Recorded {row['recorded_at'][:10]} · {self.c.change_number(row['change_id'])}"))
            today = C.QDate.currentDate().toString("yyyy-MM-dd")
            effective = self.c.effective(row["part_id"], today)
            controls.addWidget(hint("Effective today " + (effective["label"] if effective else "—")))
            upcoming = next((record for record in revisions if not record["draft"]
                             and record["effective_from"] > today
                             and record["effective_from"] != record["ended_on"]), None)
            if upcoming:
                controls.addWidget(hint(f"Next {upcoming['label']} from {upcoming['effective_from']}"))
            if row["effective_from"]:
                controls.addWidget(hint("Effective from " + row["effective_from"] +
                                        (" until " + row["ended_on"] if row["ended_on"] else "")))
            price = self.pricing.displayed((row["part_id"], None))
            supplier, pack, count, each = price.cells()
            controls.addWidget(hint(f"Cost per part {each}\nPack price {pack} · Items per pack {count}"))
            if price.url:
                action("Purchase from " + supplier, lambda: G.QDesktopServices.openUrl(C.QUrl(price.url)))
            if row["change_note"] or row["note"]:
                controls.addWidget(hint("\n".join(v for v in (row["change_note"], row["note"]) if v)))
        more = W.QToolButton()
        more.setText("More Actions")
        more.setPopupMode(W.QToolButton.InstantPopup)
        menu = W.QMenu(more)

        def entry(label, operation, writable=False):
            if not writable or not self.c.read_only:
                menu.addAction(label, lambda: self.safe(operation))

        if not checkout and status == "released":
            entry("Obsolete", lambda: self.execute("Obsolete", key), True)
        if row["disposition"] != "abandoned":
            entry("Duplicate", lambda: self.execute("Duplicate", key), True)
            entry("Add to Collection", lambda: self.add_member(key), True)
            if not row["children"]:
                entry("Publish Print Mesh", lambda: self.ctrl.publish_mesh(key), True)
                entry("Attach Saved 3MF", lambda: self.import_managed(key), True)
        entry("Procurement", lambda: procurement_ui.show_component(
            self, self.c, key, lambda: self.refresh(key=key)))
        if row["children"]:
            entry("Available Updates", lambda: self.execute("Available Updates", key), True)
            entry("Replace Revision", lambda: self.execute("Replace Revision", key), True)
        entry("Export Package", lambda: self.execute("Export Package", key))
        more.setMenu(menu)
        controls.addWidget(more)

    def execute(self, action, key):
        self.ctrl.execute(action, key, None, True)

    def show_detail(self, page):
        self.detail_page = page
        self.inspector()

    def choose_revision(self, key):
        self.selection = self.w.item(key)
        self.focus = key
        self.inspector()

    def compare(self, key):
        dialog = Compare(self.ctrl, self.c.revision(key), snapshots=self.compare_images)
        if dialog.exec():
            self.open_revision(dialog.result_data)

    def compare_images(self, left, right):
        meshes, slots = [], []
        result = [None, None]
        for i, key in enumerate((left, right)):
            try:
                meshes.append(plm_viewer.load_mesh(self.ctrl.library, key))
                slots.append(i)
            except (OSError, ValueError, RuntimeError) as exc:
                result[i] = str(exc)
        try:
            for i, image in zip(slots, plm_viewer.images(meshes, size=(560, 360))):
                result[i] = image
        except (OSError, ValueError, RuntimeError) as exc:
            for i in slots:
                result[i] = str(exc)
        return result

    def change_sets(self):
        from .plm_dialogs import Changes

        dialog = Changes(self.ctrl)
        if dialog.exec():
            self.open_revision(dialog.result_data)

    def edit_project(self, project=None):
        rows = [r for r in self.w.library(history=True) if r["kind"] == "Assembly"]
        if not rows:
            raise ValueError("Check in a top-level CAD assembly before creating a project.")
        name = W.QLineEdit(project["name"] if project else "")
        name.setReadOnly(bool(project))
        search = W.QLineEdit()
        choice = W.QComboBox()
        choice.setMaximumWidth(510)
        choice.setMinimumContentsLength(30)
        choice.setSizeAdjustPolicy(W.QComboBox.AdjustToMinimumContentsLengthWithIcon)

        def populate():
            selected_id = choice.currentData() or (project["root_id"] if project else None)
            choice.clear()
            for row in rows:
                caption = title(row)
                if search.text().strip().casefold() in caption.casefold():
                    choice.addItem(caption, row["id"])
            if selected_id:
                choice.setCurrentIndex(choice.findData(selected_id))

        populate()
        search.textChanged.connect(populate)
        if not form(self, "Set Top-level Assembly" if project else "New Project",
                    [("Project name", name), ("Find assembly", search), ("Saved revision", choice)],
                    "Save Project"):
            return
        if not choice.currentData():
            raise ValueError("Select a saved assembly revision.")
        key = self.w.pin(name.text(), choice.currentData(), project)
        if self.route == ("Project", key):
            self.refresh(reset=True)
        else:
            self.go("Project", key)

    def archive_project(self, project):
        label = "Restore" if project["archived"] else "Archive"
        if W.QMessageBox.question(self, label + " Project",
                                  f"{label} {project['name']}? Its saved files and history will be retained.",
                                  W.QMessageBox.Yes | W.QMessageBox.No,
                                  W.QMessageBox.No) != W.QMessageBox.Yes:
            return
        self.w.pin(project["name"], project["root_id"], project, archived=not project["archived"])
        self.go("Projects")
        self.refresh()

    def name_collection(self, caption, value=""):
        name, ok = W.QInputDialog.getText(self, caption, "Collection name", text=value)
        return name if ok else None

    def new_collection(self):
        name = self.name_collection("New Collection")
        if name is not None:
            parent = self.route[1] if self.view == "Collection" else None
            self.go("Collection", self.collections.create(name, parent))

    def add_starters(self):
        self.collections.add_starters()
        self.refresh()

    def import_managed(self, origin=None):
        path, _ = W.QFileDialog.getOpenFileName(self, "Import Managed File", "",
            "3MF (*.3mf)" if origin else "Model or print setup (*.stl *.3mf)")
        if not path:
            return
        source, ok = W.QInputDialog.getText(self, "Import " + Path(path).name, "Source URL, author or notes (optional)")
        if ok:
            key = self.w.add_file(path, source, origin=origin)
            self.go("All Components")
            self.refresh(key=key)

    def rename_collection(self, folder):
        name = self.name_collection("Rename Collection", folder["name"])
        if name is not None:
            self.collections.update(folder, name=name, parent=folder["parent"])
            self.refresh()

    def use_choice(self, caption, label, items):
        if not items:
            raise ValueError("No eligible choices are available.")
        choices = W.QComboBox()
        choices.setSizeAdjustPolicy(W.QComboBox.AdjustToMinimumContentsLengthWithIcon)
        choices.setMinimumContentsLength(35)
        choices.setMaximumWidth(440)
        for name, data in items:
            choices.addItem(name, data)
        return choices.currentData() if form(self, caption, [(label, choices)], "Apply") else None

    def move_collection(self, folder, *, add=False):
        key = folder["id"]
        folders = self.collections.folders()
        choices = []
        if not add:
            choices.append(("Top level", ""))
        for candidate, row in folders.items():
            if candidate == key or (add and row["parent"] == key):
                continue
            path = self.collections.path(candidate, folders)
            folder_path = self.collections.path(key, folders)
            if (folder_path.startswith(path + " / ") if add else path.startswith(folder_path + " / ")):
                continue
            choices.append((path, candidate))
        selected = self.use_choice("Add Existing Collection" if add else "Move Collection",
                                   "Collection" if add else "Destination", choices)
        if selected is None:
            return
        moved, parent = (folders[selected], key) if add else (folder, selected or None)
        self.collections.update(moved, name=moved["name"], parent=parent)
        self.refresh()

    def add_member(self, revision):
        folders = self.collections.folders()
        if not folders:
            name = self.name_collection("New Collection")
            if name is not None:
                self.go("Collection", self.collections.create(name, members=[(revision, False)]))
            return
        choice = W.QComboBox()
        for key in folders:
            choice.addItem(self.collections.path(key, folders), key)
        if self.view == "Collection":
            choice.setCurrentIndex(choice.findData(self.route[1]))
        pinned = W.QCheckBox("Keep this exact revision")
        pinned.setChecked(self.c.head(self.c.revision(revision)["part_id"])["id"] != revision)
        if form(self, "Add to Collection", [("Collection", choice), ("", pinned)], "Add"):
            self.collections.add(choice.currentData(), revision, pinned=pinned.isChecked())
            self.refresh(key=revision)

    def remove_member(self, key, revision):
        if W.QMessageBox.question(self, "Remove Membership",
                                  "Remove this component from the collection? Its files and revisions will be retained.",
                                  W.QMessageBox.Yes | W.QMessageBox.No,
                                  W.QMessageBox.No) == W.QMessageBox.Yes:
            self.collections.remove(key, revision)
            self.refresh()

    def copy_group(self, project):
        name = self.name_collection("Copy Membership to Collection", project["name"])
        if name is None:
            return
        parts = self.c.projects().get(project["name"], set())
        rows = ((r["id"], False) for r in self.c.components() if r["part_id"] in parts)
        self.go("Collection", self.collections.create(name, members=rows))

    def import_collection(self):
        snapshots = self.ctrl.library.saved_collections()
        key = self.use_choice("Import Collection", "Saved PLM collection", [(n, n) for n in snapshots])
        if key is not None:
            name = self.name_collection("Import Collection", key)
            if name is not None:
                parent = self.route[1] if self.view == "Collection" else None
                self.go("Collection", self.collections.create(
                    name, parent, ((rid, True) for rid in snapshots[key])))

    def save_snapshot(self):
        revisions = []
        for i in range(self.tree.topLevelItemCount()):
            row = self.tree.topLevelItem(i).data(0, C.Qt.UserRole)
            if row.get("part_id") and row["disposition"] != "abandoned":
                revisions.append(row["id"])
        revisions = list(dict.fromkeys(revisions))
        if not revisions:
            raise ValueError("Show at least one saved CAD component before saving a collection.")
        name, ok = W.QInputDialog.getText(
            self, "Save Collection", f"Save the listed CAD revisions as a .cadcol snapshot ({len(revisions)}).\n"
            "Enter a collection name.")
        if ok:
            path = self.ctrl.library.save_collection(name, revisions)
            self.message(f"Saved collection   /   {path}")
