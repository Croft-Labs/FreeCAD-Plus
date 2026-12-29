# SPDX-License-Identifier: LGPL-2.1-or-later
"""Single-document FreeCAD PLM workspace. No modeling task panel dependencies."""
from collections import OrderedDict
from html import escape
from pathlib import Path

import FreeCAD as App
from PySide6 import QtCore as C, QtGui as G, QtWidgets as W
from shiboken6 import isValid

from croft_plm.widget import form

from . import diagnostics, plm_viewer, plm_work, procurement, procurement_ui
from .plm_catalog import (Collections, ProjectWorkspace, SerialEffectivity, file_edit_timestamp,
                          recent_files, retired_project_ids)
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


class WorkspaceWindow(W.QMdiSubWindow):
    closing = C.Signal()

    def closeEvent(self, event):
        self.closing.emit()
        super().closeEvent(event)


class ThumbnailNameDelegate(W.QStyledItemDelegate):
    def __init__(self, tab):
        super().__init__(tab.tree)
        self.tab = tab
        self.folder_icon = tab.tree.style().standardIcon(W.QStyle.SP_DirIcon)
        self.file_icon = tab.tree.style().standardIcon(W.QStyle.SP_FileIcon)

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        if self.tab.presentation != "Thumbnail List" or self.tab.view not in self.tab.THUMBNAIL_VIEWS:
            return
        row = index.siblingAtColumn(0).data(C.Qt.UserRole)
        if row is None:
            return
        pixmap = self.tab.cached_thumbnail(row)
        placeholder = self.folder_icon if row.get("entry") == "folder" else self.file_icon
        option.icon = G.QIcon(pixmap) if pixmap is not None else placeholder
        option.decorationSize = C.QSize(62, 44)
        option.features |= W.QStyleOptionViewItem.HasDecoration


class CatalogTab(W.QWidget):
    purchase_changed = C.Signal()
    SECTIONS = ("Projects", "Collections", "All Components", "Recent Files")
    STATES = ("All states", "Checked out", "Draft", "Released", "Scheduled", "Obsolete", "Abandoned")
    VIEWS = ("List", "Thumbnail List", "Grid")
    THUMBNAIL_VIEWS = ("Collection", "All Components", "Related files")
    COMPONENT_COLUMNS = ("Type", "Component", "Part number", "Revision", "Status")
    PROJECT_VIEWS = ("Component Structure", "Component List", "Bill of Materials")
    DETAILS = ("Overview", "Revisions", "Where Used", "Change History")

    def __init__(self, controller):
        super().__init__()
        self.ctrl = controller
        self.c = controller.c
        self.w = ProjectWorkspace(self.c)
        self.collections = Collections(self.c)
        self.serial_effectivity = SerialEffectivity(self.c)
        self.setObjectName("CroftWorkspace")
        self.route = ("Projects", None)
        self.history = []
        self.focus = self.selection = None
        self.detail_page = "Overview"
        self.mode = self.PROJECT_VIEWS[0]
        self.configuration_choice = "latest"
        self.latest_context = False
        self.preview_paths = None
        self.bom_summary = ""
        self.busy = False
        self.last_change = None
        self.mesh = None
        self.loaded_preview = None
        self.graph = {}
        self.visible_branches = set()
        self._building_tree = False
        self.presentation = "List"
        self.column_widths = {}
        self.column_orders = {}
        self.column_set = ()
        self.thumbnails = OrderedDict()

        self.nav = W.QTreeWidget(self)
        self.nav.setAccessibleName("PLM Navigation")
        self.nav.setHeaderHidden(True)
        self.nav.setIndentation(16)
        self.nav.setExpandsOnDoubleClick(False)
        self.nav.setIconSize(C.QSize(22, 22))
        self.nav.setStyleSheet(
            "QTreeWidget { border: none; padding: 5px; background: transparent; }"
            "QTreeWidget::item { min-height: 30px; border: 1px solid transparent; border-radius: 5px; }"
            "QTreeWidget::item:hover { background: rgba(48, 126, 185, 34); }"
            "QTreeWidget::item:selected { background: rgba(48, 126, 185, 64);"
            " border-color: #4c96ca; border-left: 3px solid #307eb9; font-weight: bold; }")
        self.nav_signature = None
        self.nav_rows = {}
        self.nav.itemClicked.connect(self.navigate)
        self.nav.itemActivated.connect(self.navigate)

        body = W.QVBoxLayout(self)
        self.back_button = button("‹ Back", lambda: self.safe(self.back))
        self.back_button.setToolTip("Return to the previous PLM page")
        self.title = heading("Projects", 21)
        self.view_controls = W.QWidget()
        choices = W.QHBoxLayout(self.view_controls)
        choices.setContentsMargins(0, 0, 0, 0)
        group = W.QButtonGroup(self.view_controls)
        self.view_buttons = {}
        for name in self.VIEWS:
            toggle = button(name, lambda view=name: self.safe(lambda: self.change_view(view)))
            toggle.setCheckable(True)
            group.addButton(toggle)
            choices.addWidget(toggle)
            self.view_buttons[name] = toggle
        body.addLayout(horizontal(self.back_button, self.title, None, self.view_controls))
        self.note = hint("")
        body.addWidget(self.note)
        self.middle = W.QStackedWidget()
        body.addWidget(self.middle, 1)

        page = W.QWidget()
        fields = W.QVBoxLayout(page)
        fields.setContentsMargins(0, 0, 0, 0)
        self.tools = W.QHBoxLayout()
        fields.addLayout(self.tools)
        self.configuration = W.QComboBox()
        self.configuration.setAccessibleName("Configuration")
        self.configuration.setSizeAdjustPolicy(W.QComboBox.AdjustToContents)
        self.configuration.setMinimumContentsLength(13)
        self.effectivity = W.QDateEdit(C.QDate.currentDate())
        self.effectivity.setCalendarPopup(True)
        self.effectivity.setDisplayFormat("yyyy-MM-dd")
        self.effectivity.setAccessibleName("Effectivity date")
        self.project_context = W.QWidget()
        context = horizontal(W.QLabel("Configuration"), self.configuration,
                             W.QLabel("Effectivity date"), self.effectivity, None)
        context.setContentsMargins(0, 0, 0, 0)
        self.project_context.setLayout(context)
        fields.addWidget(self.project_context)
        self.configuration.currentIndexChanged.connect(self.change_configuration)
        self.effectivity.dateChanged.connect(lambda *_: self.safe(self.refresh))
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
        self.tree.setItemDelegateForColumn(1, ThumbnailNameDelegate(self))
        self.grid = W.QListWidget()
        self.grid.setObjectName("CroftThumbnailGrid")
        self.grid.setAccessibleName("Component thumbnail grid")
        self.grid.setViewMode(W.QListView.IconMode)
        self.grid.setMovement(W.QListView.Static)
        self.grid.setResizeMode(W.QListView.Adjust)
        self.grid.setWrapping(True)
        self.grid.setWordWrap(True)
        self.grid.setTextElideMode(C.Qt.ElideRight)
        self.grid.setGridSize(C.QSize(180, 185))
        self.grid.setIconSize(C.QSize(146, 96))
        self.grid.setSpacing(6)
        self.grid.setStyleSheet(
            "QListWidget::item { border: 1px solid rgba(110, 134, 157, 105); border-radius: 6px;"
            " padding: 5px; margin: 3px; }"
            "QListWidget::item:selected { border: 2px solid #307eb9; }")
        self.listings = W.QStackedWidget()
        self.listings.addWidget(self.tree)
        self.listings.addWidget(self.grid)
        fields.addWidget(self.listings)
        self.status = hint("")
        fields.addWidget(self.status)
        self.middle.addWidget(page)

        part = W.QWidget()
        box = W.QVBoxLayout(part)
        box.setContentsMargins(0, 0, 0, 0)
        self.orientation = W.QComboBox()
        self.orientation.addItems(("Isometric", "Front", "Top"))
        self.preview = plm_viewer.View()
        camera_modes = W.QButtonGroup(self.preview)
        rotate = button("Rotate", lambda: self.preview.set_pan_mode(False))
        pan = button("Pan", lambda: self.preview.set_pan_mode(True))
        for tool in (rotate, pan):
            tool.setCheckable(True)
            tool.setStyleSheet(
                "QPushButton:checked { background-color: palette(highlight); "
                "color: palette(highlighted-text); }")
            camera_modes.addButton(tool)
        rotate.setChecked(True)
        read_only = heading("Saved revision · Read-only", 14)
        read_only.setWordWrap(False)
        zoom_out = button("Zoom Out", lambda: self.preview.zoom_by(-1))
        zoom_in = button("Zoom In", lambda: self.preview.zoom_by(1))
        box.addLayout(horizontal(read_only, self.orientation, rotate, pan, zoom_out,
                                 zoom_in, button("Fit", self.preview.fit), None))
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
        self.tree.header().sectionResized.connect(self.remember_width)
        self.tree.header().sectionMoved.connect(self.remember_order)
        self.grid.currentItemChanged.connect(lambda current, _: self.safe(lambda: self.select_tile(current)))
        self.grid.itemActivated.connect(lambda tile: self.safe(lambda: self.activate(
            self.tree.topLevelItem(tile.data(C.Qt.UserRole)))))
        self.grid.viewport().installEventFilter(self)
        self.grid.verticalScrollBar().valueChanged.connect(self.show_cached_thumbnails)
        for signal in (self.search.textChanged, self.kind.currentIndexChanged,
                       self.lifecycle.currentIndexChanged, self.procurement.currentIndexChanged, self.nested.toggled):
            signal.connect(lambda *_: self.safe(self.refresh))
        self.orientation.currentTextChanged.connect(self.preview.set_orientation)
        shortcut = G.QShortcut(G.QKeySequence("Alt+Left"), self)
        shortcut.setContext(C.Qt.WidgetWithChildrenShortcut)
        shortcut.activated.connect(lambda: self.safe(self.back))
        self.timer = C.QTimer(self)
        self.timer.setInterval(1500)
        self.timer.timeout.connect(lambda: self.safe(self.poll))
        self.timer.start()
        self.refresh()

    def eventFilter(self, watched, event):
        if event.type() in (C.QEvent.Resize, C.QEvent.Show):
            self.show_cached_thumbnails()
        return super().eventFilter(watched, event)

    def thumbnail_candidates(self):
        if self.view not in self.THUMBNAIL_VIEWS or self.listings.currentWidget() is not self.grid:
            return ()
        bounds = self.grid.viewport().rect()
        return ((self.tree.topLevelItem(item.data(C.Qt.UserRole)).data(0, C.Qt.UserRole), item)
                for index in range(self.grid.count()) if (item := self.grid.item(index))
                and self.grid.visualItemRect(item).intersects(bounds))

    def remember_thumbnail(self, key, pixmap):
        self.thumbnails[key] = pixmap
        self.thumbnails.move_to_end(key)
        if len(self.thumbnails) > 256:
            self.thumbnails.popitem(last=False)

    def cached_thumbnail(self, row):
        if not row.get("part_id") or not row.get("sha256"):
            return None
        key = row["id"]
        pixmap = self.thumbnails.get(key)
        if pixmap is None:
            pixmap = plm_viewer.cached_thumbnail(self.ctrl.library, row)
        if pixmap is not None:
            self.remember_thumbnail(key, pixmap)
        return pixmap

    def show_cached_thumbnails(self, *_):
        if self.busy:
            return
        for row, widget in self.thumbnail_candidates():
            pixmap = self.cached_thumbnail(row)
            if pixmap is not None:
                self.apply_thumbnail(widget, pixmap)

    def generate_thumbnail(self, row):
        if not self.ctrl.thumbnail_queue.enqueue([row["id"]], force=True):
            raise OSError("Could not queue the saved thumbnail. See Croft PLM diagnostics.")
        self.inspector()

    def refresh_thumbnail_views(self):
        self.inspector()
        self.tree.viewport().update()
        self.show_cached_thumbnails()

    def apply_thumbnail(self, widget, pixmap):
        if isinstance(widget, W.QLabel):
            if pixmap.isNull():
                widget.setText("No saved preview")
            else:
                widget.setPixmap(pixmap.scaled(224, 132, C.Qt.KeepAspectRatio, C.Qt.SmoothTransformation))
        elif not pixmap.isNull():
            widget.setIcon(G.QIcon(pixmap))

    def change_view(self, view):
        if view == self.presentation:
            return
        self.busy = True
        try:
            self.presentation = view
            self.view_buttons[view].setChecked(True)
            if view == "Grid":
                self.build_grid()
                self.listings.setCurrentWidget(self.grid)
            else:
                thumbnails = view == "Thumbnail List"
                self.tree.setIconSize(C.QSize(62, 44) if thumbnails else C.QSize(16, 16))
                self.listings.setCurrentWidget(self.tree)
        finally:
            self.busy = False
        self.show_cached_thumbnails()

    def remember_width(self, column, old, width):
        if not self.busy and self.column_set:
            self.column_widths[self.column_set, column] = width

    def remember_order(self, *_):
        header = self.tree.header()
        if not self.busy and header.sectionsMovable():
            self.column_orders[self.column_set] = tuple(header.logicalIndex(i) for i in range(header.count()))

    def build_grid(self):
        metrics = self.fontMetrics()
        folder_icon = self.style().standardIcon(W.QStyle.SP_DirIcon)
        file_icon = self.style().standardIcon(W.QStyle.SP_FileIcon)
        with C.QSignalBlocker(self.grid):
            self.grid.clear()
            for i in range(self.tree.topLevelItemCount()):
                node = self.tree.topLevelItem(i)
                row = node.data(0, C.Qt.UserRole)
                caption = row.get("part_name") or row["name"]
                if row.get("part_id"):
                    meta = " · ".join((row["part_number"], row["label"], node.text(4)))
                    description = (row.get("note") or row.get("change_note") or row["filename"]).splitlines()[0]
                    caption += "\n" + meta + "\n" + metrics.elidedText(description, C.Qt.ElideRight, 155)
                tile = W.QListWidgetItem(caption, self.grid)
                tile.setData(C.Qt.UserRole, i)
                tile.setToolTip(caption)
                tile.setIcon(folder_icon if row.get("entry") == "folder" else file_icon)
                pixmap = self.thumbnails.get(row["id"])
                if pixmap is not None:
                    self.apply_thumbnail(tile, pixmap)
                if node is self.tree.currentItem():
                    self.grid.setCurrentItem(tile)

    def select_tile(self, tile):
        if not self.busy and tile is not None:
            self.tree.setCurrentItem(self.tree.topLevelItem(tile.data(C.Qt.UserRole)))

    @property
    def view(self):
        return self.route[0]

    def navigate(self, item, _column=0):
        route = item.data(0, C.Qt.UserRole)
        if item.childCount():
            item.setExpanded(not item.isExpanded())
        view, target, mode = route
        self.safe(lambda: self.navigate_to(view, target, mode))

    def navigate_to(self, view, target, mode):
        self.go(view, target)
        if mode is not None:
            self.set_mode(mode)

    def update_navigation(self):
        retired = retired_project_ids(self.c)
        projects = tuple((p["id"], p["name"]) for p in self.w.projects()
                         if p["id"] not in retired and not p["archived"] and p["root_id"]
                         and self.w.item(p["root_id"])["kind"] == "Assembly")
        folders = tuple((f["id"], f["name"], f["parent"])
                        for f in self.collections.folders().values())
        signature = projects, folders
        if signature == self.nav_signature:
            return
        expanded = {route for route, item in self.nav_rows.items() if item.isExpanded()}
        if self.nav_signature is None:
            expanded.add(("Collections", None, None))
        self.nav.clear()
        self.nav_rows.clear()
        self.nav_signature = signature

        def add(parent, label, route, icon):
            node = W.QTreeWidgetItem(parent, [label])
            node.setData(0, C.Qt.UserRole, route)
            node.setIcon(0, self.style().standardIcon(icon))
            self.nav_rows[route] = node
            return node

        projects_root = add(self.nav, "Projects", ("Projects", None, None), W.QStyle.SP_DirOpenIcon)
        for key, name in projects:
            project = add(projects_root, name, ("Project", key, None), W.QStyle.SP_DirIcon)
            for mode in self.PROJECT_VIEWS:
                add(project, mode, ("Project", key, mode), W.QStyle.SP_FileIcon)
        collections_root = add(self.nav, "Collections", ("Collections", None, None), W.QStyle.SP_DirIcon)
        by_parent = {}
        for key, name, parent in folders:
            by_parent.setdefault(parent, []).append((key, name))

        def add_folders(parent, key):
            for child, name in by_parent.get(key, ()):
                node = add(parent, name, ("Collection", child, None), W.QStyle.SP_DirIcon)
                add_folders(node, child)

        add_folders(collections_root, None)
        add(self.nav, "All Components", ("All Components", None, None), W.QStyle.SP_FileIcon)
        add(self.nav, "Recent Files", ("Recent Files", None, None), W.QStyle.SP_FileDialogContentsView)
        for route in expanded:
            if route in self.nav_rows:
                self.nav_rows[route].setExpanded(True)

    def safe(self, action, *, operation="Croft PLM"):
        try:
            return action()
        except Exception as exc:
            self.message(str(exc), error=True, operation=operation)

    def message(self, text, *, error=False, operation="Croft PLM"):
        self.note.setText(text)
        self.note.setVisible(bool(text))
        dark = self.palette().window().color().lightness() < 128
        color = "#ff9696" if dark else "#af3838"
        self.note.setStyleSheet(f"color:{color};" if error else "")
        if error:
            diagnostics.report(text, event="plm_workspace_error", operation=operation,
                               context={"page": self.view})

    def version(self):
        return self.c._db.total_changes, self.c._db.execute("PRAGMA data_version").fetchone()[0]

    def refresh_purchases(self):
        self.pricing.load(self.pricing.start)
        if self.pricing.start is not None:
            iterator = W.QTreeWidgetItemIterator(self.tree)
            while iterator.value():
                node = iterator.value()
                row = node.data(0, C.Qt.UserRole)
                if row.get("entry") != "folder":
                    self.pricing.fill(self.tree.indexFromItem(node), row)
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
                self.focus, self.detail_page, self.expanded_nodes(), self.latest_context, self.configuration_choice)

    @staticmethod
    def node_path(node):
        path = []
        while node:
            row = node.data(0, C.Qt.UserRole)
            path.append(row.get("part_id") or row["id"])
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

    def go(self, view, target=None, *, latest=False):
        route = (view, target)
        if route == self.route:
            return
        self.history.append(self.saved_state())
        self.route = route
        self.latest_context = latest
        self.configuration_choice = "latest"
        self.mode = self.PROJECT_VIEWS[0]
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
        self.restore_state(self.history.pop())

    def restore_state(self, saved):
        (self.route, search, kind, lifecycle, buying, nested,
         self.mode, key, self.detail_page, nodes, self.latest_context, self.configuration_choice) = saved
        self.focus = key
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
        origin, origin_key = (next((route for route, *_ in reversed(self.history) if route[0] != "Open"),
                                   ("All Components", None)) if view == "Open" else self.route)
        nav_route = (origin, origin_key, self.mode if origin == "Project" else None)
        root = {"Project": "Projects", "Collection": "Collections", "Assembly": "All Components",
                "Related files": "Projects"}.get(origin, origin)
        with C.QSignalBlocker(self.nav):
            self.update_navigation()
            node = (self.nav_rows.get(nav_route) or self.nav_rows.get((origin, origin_key, None))
                    or self.nav_rows.get((root, None, None)))
            self.nav.setCurrentItem(node)
        self.back_button.setEnabled(bool(self.history))
        self.middle.setCurrentIndex(int(view == "Open"))
        visual = view in self.THUMBNAIL_VIEWS
        self.view_controls.setVisible(visual)
        self.view_buttons[self.presentation].setChecked(True)
        self.listings.setCurrentWidget(self.grid if visual and self.presentation == "Grid" else self.tree)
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
                config = self.w.configuration(target) if self.latest_context else None
                paths = config.paths if config else None
                if reset or self.mesh is None or paths != self.preview_paths:
                    self.preview.set_mesh(None)
                    self.mesh = None
                    self.loaded_preview = None
                    # A saved mesh is keyed only by root revision. Never reuse or
                    # overwrite it with geometry from a different child layout.
                    if config and config.changed:
                        self.mesh, count = plm_work.inspect_revision(
                            self.ctrl.library, target, plm_viewer.component_mesh, with_count=True,
                            configuration=config)
                    else:
                        self.mesh, count = plm_viewer.load_mesh(self.ctrl.library, target, with_count=True)
                    self.preview_paths = paths
                    self.preview.set_mesh(self.mesh)
                    self.preview.set_orientation(self.orientation.currentText())
                    self.loaded_preview = (target, count)
                return
            if self.mesh is not None:
                self.preview.set_mesh(None)
            self.mesh = None
            self.loaded_preview = None
            key = key or (None if reset else self.focus)
            if expanded is None:
                expanded = set() if reset else self.expanded_nodes()
            previous = self.tree.currentItem()
            selected_part = None
            if previous and not reset and view in ("Project", "Assembly", "Projects"):
                selected = previous.data(0, C.Qt.UserRole)
                key = selected["id"]
                selected_part = selected.get("part_id")
            if previous and not reset and not key:
                key = previous.data(0, C.Qt.UserRole)["id"]
            self.detach_rows()
            self.graph.clear()
            self.visible_branches.clear()
            self.bom_summary = ""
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
                    row = iterator.value().data(0, C.Qt.UserRole)
                    if row["id"] == key or (selected_part and self.follow_components()
                                            and row.get("part_id") == selected_part):
                        self.tree.setCurrentItem(iterator.value())
                        break
                    iterator += 1
            if not self.tree.currentItem() and view == "Project":
                self.tree.setCurrentItem(self.tree.topLevelItem(0))
            if self.listings.currentWidget() is self.grid:
                self.build_grid()
            self.last_change = self.version()
            self.status.setText(self.bom_summary or f"{self.tree.topLevelItemCount()} "
                                + ("root rows" if self.tree.rootIsDecorated() else "rows"))
        except ValueError:
            if view in ("Project", "Assembly"):
                self.selection = self.focus = None
                self.details.setWidget(W.QWidget())
            raise
        finally:
            self.busy = False
        self.select()
        self.show_cached_thumbnails()

    def configure_tools(self, previous):
        view = self.view
        self.project_context.setVisible(view in ("Project", "Assembly"))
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
            for label in self.PROJECT_VIEWS:
                add(label, lambda mode=label: self.set_mode(mode), False)
                action = self.tools.itemAt(self.tools.count() - 1).widget()
                action.setCheckable(True)
                action.setChecked(self.mode == label)
            if self.mode != self.PROJECT_VIEWS[0]:
                add("Print", self.print_project, False)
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
        self.kind.addItems(("Active projects", "Archived projects", "Legacy groups")
                           if view == "Projects" else ("All types", "Component", "STL", "3MF"))
        if previous:
            self.kind.setCurrentText(previous)
        self.kind.setVisible(view != "Collections")
        self.lifecycle.setVisible(view in ("All Components", "Project", "Assembly", "Collection", "Related files"))
        self.procurement.setVisible(view in ("All Components", "Project", "Assembly", "Collection", "Related files"))
        self.nested.setVisible(view == "Collection")
        self.search.setPlaceholderText("Search projects or top-level components" if view == "Projects" else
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
        headings = tuple(labels) + (HEADERS if purchases else ())
        self.tree.setColumnCount(len(headings))
        self.tree.setHeaderLabels(headings)
        header = self.tree.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(W.QHeaderView.Interactive)
        header.setSectionsMovable(purchases)
        header.setFirstSectionMovable(purchases)
        for visual_index, logical_index in enumerate(self.column_orders.get(headings, range(len(headings)))):
            old_index = header.visualIndex(logical_index)
            if old_index != visual_index:
                header.moveSection(old_index, visual_index)
        self.column_set = headings
        visual = self.view in self.THUMBNAIL_VIEWS
        show_icons = visual and self.presentation == "Thumbnail List"
        self.tree.setIconSize(C.QSize(62, 44) if show_icons else C.QSize(16, 16))
        defaults = {"Component": 320, "Name": 305, "Project": 250, "Top-level component": 290,
                    "Top-level part number": 185, "Number": 169, "Part number": 122, "Status": 110, "Product link": 112, "Qty per parent": 105,
                    "Effectivity": 320, "Pinned revision": 110, "Sourcing": 145, "Extended cost": 108,
                    "Last Edited": 112}
        for i, name in enumerate(headings):
            self.tree.setColumnWidth(i, self.column_widths.get((headings, i), defaults.get(name, 90)))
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
        display_kind = "Component" if row.get("part_id") else row["kind"]
        return (self.matches(row) and (kind == "All types" or kind == display_kind)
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
            self.columns(("Project", "Top-level part number", "Top-level component", "Last Edited"))
            scope = self.kind.currentText()
            retired = retired_project_ids(self.c)
            for project in self.w.projects():
                if project["id"] in retired:
                    continue
                root = self.w.item(project["root_id"]) if project["root_id"] else {}
                is_assembly = root.get("kind") == "Assembly"
                include = ((scope == "Legacy groups" and not is_assembly) or
                           (is_assembly and project["archived"] == (scope == "Archived projects")
                            and scope != "Legacy groups"))
                if include and self.matches(dict(root, name=project["name"])):
                    self.node(dict(project, entry="project"),
                              (project["name"], root.get("part_number", "—"), root.get("part_name", "—"),
                               (project["created_at"] or "")[:10] or "—"))
            return
        folders = self.collections.folders()
        if view in ("Collections", "Collection"):
            self.columns(self.COMPONENT_COLUMNS + ("Last Edited",), purchases=True)
            parent = target if view == "Collection" else None
            for row in folders.values():
                if row["parent"] == parent and self.matches(row):
                    self.node(dict(row, entry="folder"),
                              ("Collection", row["name"], "", "—", "—", (row["edited_at"] or "")[:10] or "—"))
            if view == "Collection":
                for key in self.collections.members(target, recursive=self.nested.isChecked()):
                    row = self.w.item(key)
                    if self.matches_component(row):
                        self.component_node(row)
            return
        if view in ("Project", "Assembly"):
            root = self.configured_root(self.project(target)["root_id"] if view == "Project" else target)
            structure = self.mode != "Bill of Materials"
            common = ("Number", "Component", "Revision", "Qty per parent" if structure else "Total qty",
                      "Sourcing")
            self.columns(common + (("Effectivity",) if structure else
                                   ("Unit cost", "Extended cost", "Effectivity")), tree=True)
            if not root:
                return
            if structure:
                self.graph = self.w.latest_structure(root) if self.follow_components() else self.w.structure(root)
                for key, row in self.graph.items():
                    if self.matches_component(row) or self.visible_branches.intersection(row["children"]):
                        self.visible_branches.add(key)
                if root in self.visible_branches:
                    top = self.assembly_node(self.graph[root], 1)
                    self.load_branch(top)
                    top.setExpanded(True)
                    if self.mode == self.PROJECT_VIEWS[1]:
                        self.expand_component_list(top)
            else:
                self.populate_bom(root)
            return
        self.columns(self.COMPONENT_COLUMNS + (("Last Edited",) if view == "Recent Files" else ()), purchases=True)
        if view == "Recent Files":
            rows = recent_files(self.w, self.ctrl.library.recent)
        elif view == "Related files":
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
                self.component_node(row)

    def component_node(self, row):
        kind = "Component" if row.get("part_id") else row["kind"]
        values = (kind, row["part_name"], row["part_number"], row["label"], self.lifecycle_text(row))
        if self.view in ("Recent Files", "Collection"):
            values += (file_edit_timestamp(row)[:10] or "—",)
        node = self.node(row, values)
        node.setFlags(node.flags() | C.Qt.ItemIsEditable)
        self.pricing.fill(self.tree.indexFromItem(node), row)

    def change_configuration(self):
        if not self.busy and self.configuration.currentData():
            self.configuration_choice = self.configuration.currentData()
            self.message("")
            self.safe(self.refresh)

    def follow_components(self):
        if self.view == "Projects":
            return bool(self.selection and not self.selection.get("archived", True))
        if self.view == "Open":
            return self.latest_context and self.focus == self.route[1]
        return self.view in ("Project", "Assembly") and self.configuration.currentData() == "latest"

    def component_configuration(self, key):
        if not self.follow_components():
            return None
        if self.view in ("Project", "Assembly"):
            item = self.tree.currentItem()
            if not item or item.data(0, C.Qt.UserRole)["id"] != key:
                return None
        return self.w.configuration(key)

    def configured_root(self, root):
        with C.QSignalBlocker(self.configuration):
            self.configuration.clear()
            if not root:
                return None

            def choice(label, key, revision):
                self.configuration.addItem(label, key)
                self.configuration.setItemData(self.configuration.count() - 1, revision, C.Qt.UserRole + 1)

            pinned = self.c.revision(root)
            if ((self.view == "Project" and not self.project(self.route[1])["archived"])
                    or (self.view == "Assembly" and self.latest_context)):
                choice("Latest at all levels", "latest", root)
                choice(pinned["label"] + " · As saved", root, root)
            else:
                choice(pinned["label"], root, root)
            if self.view == "Project":
                eligible = self.serial_effectivity.revisions(root)
                for first, last, name, revision in self.serial_effectivity.ranges(self.route[1]):
                    if revision in eligible:
                        span = f"{first:03d}+" if last is None else f"{first:03d}–{last:03d}"
                        choice(f"{name} · Serials {span} · {eligible[revision]['label']}",
                               f"serial:{first}", revision)
            for rev in reversed(self.c.history(pinned["part_id"])):
                if rev["id"] != root and rev["disposition"] != "abandoned":
                    choice(rev["label"], rev["id"], rev["id"])
            self.configuration.setCurrentIndex(max(0, self.configuration.findData(self.configuration_choice)))
            return self.configuration.currentData(C.Qt.UserRole + 1)

    def edit_serial_ranges(self, project):
        previous = self.serial_effectivity.ranges(project["id"])
        eligible = self.serial_effectivity.revisions(project["root_id"])
        if not eligible:
            raise ValueError("Release a revision of the top-level component first.")
        dialog = W.QDialog(self)
        dialog.setWindowTitle("Serial Effectivity · " + project["name"])
        dialog.resize(720, 330)
        layout = W.QVBoxLayout(dialog)
        layout.addWidget(hint("Ranges include both bounds. Leave Last serial empty for an open-ended range."))
        fields = W.QTableWidget(0, 4)
        fields.setHorizontalHeaderLabels(("Configuration name", "First serial", "Last serial", "Pinned revision"))
        fields.horizontalHeader().setSectionResizeMode(0, W.QHeaderView.Stretch)
        fields.horizontalHeader().setSectionResizeMode(3, W.QHeaderView.Stretch)
        fields.setSelectionBehavior(W.QAbstractItemView.SelectRows)
        layout.addWidget(fields)

        def add_row(first="", last=None, name="", revision=None):
            row = fields.rowCount()
            fields.insertRow(row)
            for col, (caption, value) in enumerate((
                    ("Configuration name", name), ("First serial", first), ("Last serial", last))):
                field = W.QLineEdit("" if value is None else str(value))
                field.setAccessibleName(caption)
                if col:
                    field.setMaxLength(19)
                fields.setCellWidget(row, col, field)
            revisions = W.QComboBox()
            revisions.setAccessibleName("Pinned revision")
            for key, info in eligible.items():
                revisions.addItem(info["label"], key)
            if revision is not None:
                revisions.setCurrentIndex(revisions.findData(revision))
            fields.setCellWidget(row, 3, revisions)
            return fields.cellWidget(row, 0)

        for entry in previous:
            add_row(*entry)
        layout.addLayout(horizontal(button("Add Range", lambda: add_row().setFocus()),
                                    button("Remove Range", lambda: fields.removeRow(fields.currentRow())), None))
        issue = hint("")
        layout.addWidget(issue)

        def save():
            ranges = []
            for row in range(fields.rowCount()):
                name, first, last = (fields.cellWidget(row, i).text() for i in range(3))
                ranges.append((name, first, last, fields.cellWidget(row, 3).currentData()))
            try:
                self.serial_effectivity.save(project, previous, ranges)
            except (ValueError, OSError) as error:
                issue.setText(str(error))
                return
            dialog.accept()

        layout.addLayout(horizontal(None, button("Cancel", dialog.reject), button("Save Ranges", save, True)))
        if dialog.exec():
            self.refresh()

    def effectivity_text(self, row):
        start, end = row["effective_from"], row["ended_on"]
        if not start:
            return self.lifecycle_text(row)
        day = self.effectivity.date().toString("yyyy-MM-dd")
        active = self.c.effective(row["part_id"], day)
        window = f"{start} to before {end}" if end else f"{start} onward"
        if start == end:
            window = f"{start} · Superseded before taking effect"
        if active and active["id"] != row["id"]:
            return f"{window} · {active['label']} effective"
        if not active and (day < start or (end and day >= end)):
            return f"{window} · No effective revision on this date"
        return window

    def assembly_node(self, row, qty, parent=None):
        record = self.buying.get(row["part_id"], procurement.Record())
        included = parent.data(0, C.Qt.UserRole).get("included_by") if parent else None
        if parent and not included:
            parent_row = parent.data(0, C.Qt.UserRole)
            if self.buying.get(parent_row["part_id"], procurement.Record()).kind == "Purchased":
                included = parent_row["part_number"]
        node = self.node(dict(row, included_by=included),
                         (row["part_number"], row["part_name"], row["label"], qty,
                          f"Included with {included}" if included else record.kind, self.effectivity_text(row)),
                         parent)
        if self.visible_branches.intersection(row["children"]):
            node.setChildIndicatorPolicy(W.QTreeWidgetItem.ShowIndicator)
        return node

    def expand_component_list(self, node):
        self.load_branch(node)
        node.setExpanded(True)
        for i in range(node.childCount()):
            self.expand_component_list(node.child(i))

    def populate_bom(self, root):
        records = self.buying
        purchases = procurement.plm_purchasing.purchases(self.c)
        source = self.w.configuration(root) if self.follow_components() else self.c
        entries = [(self.w.item(key), qty, parents)
                   for key, (qty, parents) in procurement.project_bom(source, root, records).items()]
        total, unpriced, lines = 0, 0, 0

        def money(value):
            return "—" if value is None else f"${value:,.2f}"

        for row, qty, parents in sorted(entries, key=lambda v: (v[0]["part_number"].casefold(), v[0]["ordinal"])):
            if not self.matches_component(row):
                continue
            rec = records.get(row["part_id"], procurement.Record())
            purchase, _, _, finished = rec.costs(self.c, purchases, row["part_id"])
            unit = purchase.each if rec.kind in ("Unspecified", "Purchased") else finished
            extended = None if unit is None else unit * qty
            lines += 1
            if extended is None:
                unpriced += 1
            else:
                total += extended
            node = self.node(row, (row["part_number"], row["part_name"], row["label"], qty, rec.kind,
                                   money(unit), money(extended), self.effectivity_text(row)))
            for parent, count in parents.items():
                origin = self.c.revision(parent)
                line = self.node(row, (origin["part_number"], "Used in " + origin["part_name"],
                                       origin["label"], count, "", "", "", ""), node)
                line.setFlags(line.flags() & ~C.Qt.ItemIsSelectable)
        label = "line" if lines == 1 else "lines"
        self.bom_summary = f"{lines} BOM {label} · Estimated cost {money(total) if lines > unpriced else '—'}"
        if unpriced:
            self.bom_summary += f" · {unpriced} unpriced"

    def print_project(self):
        from PySide6 import QtPrintSupport as P
        def rows(parent, depth):
            for i in range(parent.childCount()):
                item = parent.child(i)
                values = [escape(item.text(col)) for col in range(item.columnCount())]
                values[1] = ("&nbsp;" * (4 * depth)) + values[1]
                yield "<tr><td>" + "</td><td>".join(values) + "</td></tr>"
                if self.mode == self.PROJECT_VIEWS[1]:
                    yield from rows(item, depth + 1)
        header = "".join(f"<th>{escape(col)}</th>" for col in self.column_set)
        doc = G.QTextDocument(self)
        doc.setHtml(f"<h1>{escape(self.title.text())} · {escape(self.mode)}</h1>"
                    f"<p>{escape(self.configuration.currentText())} · {self.effectivity.date().toString('yyyy-MM-dd')}</p>"
                    f"<table cellpadding='5'><thead><tr>{header}</tr></thead>"
                    + "".join(rows(self.tree.invisibleRootItem(), 0)) + "</table>")
        dlg = P.QPrintPreviewDialog(self)
        dlg.paintRequested.connect(doc.print_)
        dlg.exec()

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
        self.mode = self.PROJECT_VIEWS[0] if mode == "Part Tree" else mode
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
            self.open_revision(row["id"], latest=self.follow_components())

    def open_revision(self, key, *, latest=False):
        self.go("Open", key, latest=latest)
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
            self.message("Select a project or top-level component to view its bill of materials.")
            return
        self.go("Assembly", key, latest=self.follow_components())
        self.set_mode("Bill of Materials")

    def inspector(self):
        previous = self.details.takeWidget()
        if previous:
            previous.hide()
            previous.deleteLater()
        panel = W.QWidget()
        controls = W.QVBoxLayout(panel)

        def action(label, fn, primary=False, writable=False):
            if not writable or not self.c.read_only:
                controls.addWidget(button(label, lambda: self.safe(fn, operation=label), primary))

        def project_tools():
            menu_button = W.QPushButton("Project Actions")
            menu_button.setMinimumHeight(31)
            menu = W.QMenu(menu_button)
            menu_button.setMenu(menu)
            controls.addWidget(menu_button)

            def add(label, fn, writable=False):
                if not writable or not self.c.read_only:
                    menu.addAction(label, lambda: self.safe(fn, operation=label))
            return add

        row = self.selection
        view, key = self.route
        working = App.listDocuments().get(self.ctrl.working_document)
        if working and working.FileName:
            binding = self.ctrl.library.binding(working.FileName)
            selected_part = (row.get("part_id") or row.get("root_part_id")) if row else None
            if binding is None or (binding.get("edit") and binding["part"] != selected_part):
                action("Check In Working Component",
                       lambda: self.ctrl.submit([working.FileName], related=True), writable=True)
        if row and row.get("entry") == "project":
            controls.addWidget(heading(row["name"]))
            if row["root_id"] and self.w.item(row["root_id"])["kind"] == "Assembly":
                root = row["root_id"]
                action("Open Project", lambda: self.ctrl.open_project(root, latest=not row["archived"]), True)
                action("View Project", lambda: self.go("Project", row["id"]))
                add = project_tools()
                add("View Project BOM", lambda: self.show_bom(root))
                add("Related Files", lambda: self.go("Related files", row["id"]))
                if row["archived"]:
                    add("Restore Project", lambda: self.archive_project(row), writable=True)
                else:
                    add("Edit Serial Ranges", lambda: self.edit_serial_ranges(row), writable=True)
                    add("Set Top-level Component", lambda: self.edit_project(row), writable=True)
                    add("Archive Project", lambda: self.archive_project(row), writable=True)
                controls.addSpacing(10)
                controls.addWidget(heading("Top-level part", 14))
                self.component_actions(controls, action, self.w.item(root), project=True)
            else:
                controls.addWidget(hint("This grouping has no top-level CAD component. Its files remain in the catalog."))
                action("Copy Membership to Collection", lambda: self.copy_group(row), True, writable=True)
                action("Set Top-level Component", lambda: self.edit_project(row), writable=True)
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
            add = project_tools()
            root = self.configuration.currentData(C.Qt.UserRole + 1) if view == "Project" else project["root_id"]
            if root:
                latest = self.follow_components() if view == "Project" else not project["archived"]
                add("Open Top-level Component", lambda: self.ctrl.open_project(root, latest=latest))
                add("Edit Top-level Part Number...", lambda: self.ctrl.edit_part_number(
                    root, configuration=self.w.configuration(root) if latest else None), writable=True)
            if view != "Project" or self.mode != "Bill of Materials":
                add("View Project BOM", lambda: self.show_bom(project["root_id"]))
            if view == "Project":
                add("Related Files", lambda: self.go("Related files", key))
            if not project["archived"]:
                if view == "Project":
                    add("Edit Serial Ranges", lambda: self.edit_serial_ranges(project), writable=True)
                add("Set Top-level Component", lambda: self.edit_project(project), writable=True)
                add("Archive Project", lambda: self.archive_project(project), writable=True)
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

    def component_actions(self, controls, action, row, *, project=False):
        key = row["id"]
        revisions = self.c.history(row["part_id"])
        controls.addWidget(heading(row["part_name"], 19))
        part = row["part_id"]
        checkout = self.c.checkouts().get(part)
        status = self.c.status(key)
        controls.addWidget(hint(row["part_number"]))
        current = self.c.revision(checkout["revision_id"]) if checkout else self.w.current_component(part)
        if current is None:
            current = row
        current_id = current["id"]
        current_state = self.c.status(current_id)
        owns = bool(checkout and checkout["actor_id"] == self.c.actor)
        draft = not checkout and current_state == "in_work"
        released = not checkout and current_state == "released"
        work = W.QFrame()
        work.setObjectName("RevisionActions")
        work.setStyleSheet("QFrame#RevisionActions {background:rgba(48,126,185,25);"
                           "border:1px solid rgba(85,155,207,120);border-radius:6px}")
        primary = W.QVBoxLayout(work)
        primary.setContentsMargins(12, 11, 12, 12)
        primary.setSpacing(9)
        description = ("Checked out by you" if owns else "Checked out" if checkout else
                       "Draft" if draft else state(self.c, current))
        scope = "Working copy" if owns else "Latest"
        if current_state in ("superseded", "abandoned"):
            scope = "Saved revision"
        primary.addWidget(heading(f"{scope}   {current['label']}   ·   {description}", 15))

        def run_current(operation):
            active = self.c.checkouts().get(part)
            latest = self.w.current_component(part)
            if active != checkout or (not active and (not latest or latest["id"] != current_id
                                                      or self.c.status(current_id) != current_state)):
                self.refresh()
                raise ValueError("The component changed. Review its updated status and try again.")
            self.execute(operation, current_id)

        def command(label, operation, main=False):
            return button(label, lambda: self.safe(lambda: run_current(operation), operation=label), main)

        if self.c.read_only:
            primary.addWidget(hint("This catalog is read-only."))
        elif owns:
            primary.addWidget(command("Check In", "Check In", True))
            primary.addWidget(command("Open Working Copy", "Check Out"))
        elif checkout:
            primary.addWidget(W.QLabel("Another member has this checked out."))
            primary.addWidget(button("Refresh Status", lambda: self.safe(self.refresh)))
        elif draft:
            primary.addLayout(horizontal(command("Check Out", "Check Out", True),
                                         command("Release…", "Release")))
        elif released:
            primary.addWidget(command("Check Out for New Revision…", "Revise", True))
        else:
            primary.addWidget(hint("This revision cannot be checked out. See Revisions for history."))
        if current_id != key and self.view == "Project" and not checkout and draft and not self.c.read_only:
            primary.addWidget(hint("Checking out leaves the assembly unchanged."))
        controls.addWidget(work)
        controls.addSpacing(6)
        selected = self.tree.currentItem()
        in_assembly = (self.view == "Project" and selected and selected.data(0, C.Qt.UserRole)["id"] == key
                       and key != self.configuration.currentData(C.Qt.UserRole + 1))
        context = "As saved" if in_assembly else "Saved revision"
        if current_id != key:
            controls.addWidget(heading(f"{context}   {row['label']}   ·   {state(self.c, row)}", 14))
        try:
            config = self.component_configuration(key) if row["children"] else None
            projected = config and config.changed
        except ValueError:
            # Keep View Project accessible so a conflicting layout can be opened As saved.
            projected = True
        pending = self.ctrl.thumbnail_queue.pending(key) if row.get("sha256") and not projected else False
        photo = W.QLabel("Generating thumbnail…" if pending else "No saved thumbnail")
        photo.setAccessibleName("Saved revision image")
        photo.setAlignment(C.Qt.AlignCenter)
        photo.setFixedHeight(140)
        photo.setStyleSheet("QLabel { border: 1px solid rgba(110, 134, 157, 105); border-radius: 5px;"
                            " background: rgba(110, 134, 157, 20); }")
        pixmap = None if projected else self.cached_thumbnail(row)
        if pixmap is not None or pending:
            controls.addWidget(photo)
        if pixmap is not None:
            self.apply_thumbnail(photo, pixmap)
        elif row.get("sha256") and not pending and not projected:
            action("Generate Thumbnail", lambda: self.generate_thumbnail(row))
        saved = W.QHBoxLayout()
        if not project:
            saved.addWidget(button("Open in FreeCAD", lambda: self.safe(
                lambda: self.ctrl.open_saved_document(key, configuration=self.component_configuration(key)))))
        if self.view != "Open":
            saved.addWidget(button("Quick Preview", lambda: self.safe(
                lambda: self.open_revision(key, latest=self.component_configuration(key) is not None))))
        controls.addLayout(saved)
        project_root = self.project(self.route[1])["root_id"] if self.view == "Project" else None
        if not project and row["kind"] == "Assembly" and key != project_root and self.route != ("Assembly", key):
            action("View Component BOM", lambda: self.show_bom(key))
        if len(revisions) > 1:
            action("Compare Revisions", lambda: self.compare(key))

        tabs = W.QTabWidget()
        tabs.setDocumentMode(True)
        tabs.setSizePolicy(W.QSizePolicy.Expanding, W.QSizePolicy.Maximum)
        tabs.setUsesScrollButtons(True)
        tabs.setElideMode(C.Qt.ElideNone)
        for label in self.DETAILS:
            tabs.addTab(W.QWidget(), "History" if label == "Change History" else label)

        def show_page(index):
            self.detail_page = self.DETAILS[index]
            page = tabs.widget(index)
            if page.layout() is None:
                body = W.QVBoxLayout(page)
                body.setContentsMargins(3, 7, 3, 2)
                self.component_details(body, row, revisions)
                body.addStretch()

        index = self.DETAILS.index(self.detail_page)
        tabs.setCurrentIndex(index)
        show_page(index)
        tabs.currentChanged.connect(lambda index: self.safe(lambda: show_page(index)))
        controls.addWidget(tabs)
        self.component_menu(controls, row, checkout, status, current, draft, owns, run_current)

    def component_details(self, controls, row, revisions):
        key = row["id"]

        def action(label, fn):
            controls.addWidget(button(label, lambda: self.safe(fn, operation=label)))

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
            physical = procurement.physical_description(self.c, row)
            if physical:
                controls.addWidget(hint(physical))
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

    def component_menu(self, controls, row, checkout, status, current, draft, owns, run_current):
        key = row["id"]
        more = W.QPushButton()
        more.setText("More Actions")
        more.setMinimumHeight(31)
        menu = W.QMenu(more)

        def entry(label, operation, writable=False):
            if not writable or not self.c.read_only:
                menu.addAction(label, lambda: self.safe(operation))

        if draft or owns:
            entry("Edit Part Number…", lambda: self.ctrl.edit_part_number(
                current["id"], configuration=self.component_configuration(current["id"])), True)
            entry(("End Checkout" if owns else "Abandon Draft") + " " + current["label"] + "…",
                  lambda: run_current("Abandon"), True)
            menu.addSeparator()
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
        entry("Export Assembly Bundle", lambda: self.execute("Export Assembly Bundle", key))
        more.setMenu(menu)
        controls.addWidget(more)

    def execute(self, action, key):
        config = self.component_configuration(key) if action in ("Check Out", "Revise", "Release") else None
        if action == "Release" and config and config.changed:
            raise ValueError("This assembly has newer components. Check in the updated assembly first, "
                             "or select As saved to review the exact revision for release.")
        self.ctrl.execute(action, key, None, True, configuration=config)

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
        rows = [r for r in self.w.library() if r["kind"] == "Assembly"]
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
                caption = row["part_number"] + "  ·  " + row["part_name"]
                if search.text().strip().casefold() in caption.casefold():
                    choice.addItem(caption, row["id"])
            if selected_id:
                choice.setCurrentIndex(choice.findData(selected_id))

        populate()
        search.textChanged.connect(populate)
        if not form(self, "Set Top-level Component" if project else "New Project",
                    [("Project name", name), ("Find assembly", search), ("Top-level part", choice)],
                    "Save Project"):
            return
        if not choice.currentData():
            raise ValueError("Select a top-level assembly.")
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
