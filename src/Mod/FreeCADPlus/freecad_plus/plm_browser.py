# SPDX-License-Identifier: LGPL-2.1-or-later
"""Modeless FreeCAD library browser. A selection always addresses a revision."""
from zipfile import ZipFile

from PySide6 import QtCore as C, QtGui as G, QtWidgets as W

from .plm_dialogs import add_row, button, heading, hint, horizontal, selected, state, table
from .plm_catalog import retired_project_ids
from .plm_purchase_columns import Columns, HEADERS
from . import procurement, procurement_ui


class Browser(W.QDialog):
    def __init__(self, ctrl):
        super().__init__(ctrl.window)
        self.setWindowTitle("Croft PLM  /  Component browser")
        self.setObjectName("CroftBrowser")
        self.resize(min(1650, self.screen().availableGeometry().width() - 32), 730)
        self.ctrl = ctrl
        self.c = ctrl.library.catalog
        self.collection = None
        self.focus_id = None
        body = W.QVBoxLayout(self)
        body.setContentsMargins(16, 14, 16, 14)
        body.setSpacing(12)
        self.search = W.QLineEdit()
        self.search.setClearButtonEnabled(True)
        self.search.setPlaceholderText("Search by part number or name")
        self.search.setMinimumHeight(34)
        self.search.setMinimumWidth(225)
        self.kind = W.QComboBox()
        self.kind.addItems(["All types", "Part", "Assembly"])
        self.procurementBox=W.QComboBox()
        self.procurementBox.addItems(['All procurement',*procurement.TYPES])
        self.state = W.QComboBox()
        self.state.addItems(["All states", "In work", "Released", "Scheduled", "Obsolete", "Abandoned"])
        for field in (self.kind, self.state):
            field.setMinimumHeight(34)
        body.addLayout(horizontal(heading("Croft PLM", 21), self.search, self.kind, self.state,
                                  None, self.action("Import"), self.action("Resume New"), self.action("New Part", True)))
        panes = W.QSplitter()
        body.addWidget(panes, 1)
        self.nav = W.QListWidget()
        self.nav.setMinimumWidth(135)
        self.nav.setSpacing(3)
        panes.addWidget(self.nav)
        middle = W.QWidget()
        mid = W.QVBoxLayout(middle)
        mid.setContentsMargins(8, 0, 8, 0)
        self.caption = heading("Components")
        self.save_list = self.action("Save Collection…")
        self.save_list.setToolTip("Save the listed revisions as a new native .cadcol snapshot in this vault")
        mid.addLayout(horizontal(self.caption, None, self.procurementBox, button("Procurement…", lambda: procurement_ui.show(self)), self.save_list, self.action("Check In"), self.action("Release")))
        self.parts = table(["Part Number", "Part Name", "Revision", "Type", "Lifecycle", "Modified", *HEADERS,"Procurement","Source","Finished cost"])
        self.pricing = Columns(self.parts, self.c)
        self.pricing.changed.connect(ctrl.purchase_changed, C.Qt.QueuedConnection)
        self.procurementBox.currentTextChanged.connect(self.filter)
        self.parts.horizontalHeader().setSortIndicator(0, C.Qt.AscendingOrder)
        header = self.parts.horizontalHeader()
        header.setMinimumSectionSize(68)
        self.parts.setWordWrap(False)
        for col, width in enumerate((124, 215, 76, 84, 88, 96, 101, 87, 95, 87)):
            header.setSectionResizeMode(col, W.QHeaderView.Interactive)
            self.parts.setColumnWidth(col, width)
            if col >= 6:
                self.parts.horizontalHeaderItem(col).setTextAlignment(C.Qt.AlignCenter)
        mid.addWidget(self.parts)
        self.count = hint("")
        mid.addWidget(self.count)
        panes.addWidget(middle)

        right = W.QWidget()
        side = W.QVBoxLayout(right)
        side.setContentsMargins(8, 0, 0, 0)
        self.name = heading("", 18)
        self.meta = hint("")
        side.addWidget(self.name)
        side.addWidget(self.meta)
        self.tabs = W.QTabWidget()
        side.addWidget(self.tabs, 1)
        info = W.QWidget()
        layout = W.QVBoxLayout(info)
        self.photo = W.QLabel()
        self.photo.setAlignment(C.Qt.AlignCenter)
        self.photo.setMinimumHeight(96)
        layout.addWidget(self.photo, 1)
        self.details = heading("", 13)
        self.details.setTextInteractionFlags(C.Qt.TextSelectableByMouse)
        area = W.QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(W.QFrame.NoFrame)
        area.setWidget(self.details)
        layout.addWidget(area, 2)
        self.tabs.addTab(info, "Overview")
        self.history = table(["Rev", "Lifecycle", "From / saved"])
        self.bom = table(["Qty", "Component", "Rev","Procurement","Source"])
        self.parents = table(["Qty", "Assembly", "Rev"])
        for widget in (self.bom, self.parents):
            widget.horizontalHeaderItem(0).setToolTip("Total including nested occurrences")
            widget.horizontalHeaderItem(1).setToolTip("↳ Indirect only. Hover over a row to see its breakdown.")
        for name, widget in (("Revisions", self.history), ("BOM", self.bom), ("Where used", self.parents)):
            self.tabs.addTab(widget, name)
            widget.cellDoubleClicked.connect(lambda i, j, t=widget: self.show_revision(selected(t)))
        self.history.itemSelectionChanged.connect(self.choose_revision)
        side.addLayout(horizontal(self.action("Open", True), self.action("Revise"), self.action("Check Out")))
        side.addLayout(horizontal(self.action("Compare"), self.action("Change History"), self.action("More")))
        panes.addWidget(right)
        panes.setChildrenCollapsible(False)
        panes.setSizes([170, 1116, 320])
        self.footer = hint("")
        footer = horizontal(self.footer, button("Close", self.hide))
        footer.setStretch(0, 1)
        body.addLayout(footer)
        self.parts.cellDoubleClicked.connect(lambda *args: self.run("Open"))
        self.parts.itemSelectionChanged.connect(self.choose_part)
        self.parts.horizontalHeader().sectionClicked.connect(self.sort_recent)
        self.parts.setContextMenuPolicy(C.Qt.CustomContextMenu)
        self.parts.customContextMenuRequested.connect(self.menu)
        self.search.textChanged.connect(self.filter)
        self.state.currentTextChanged.connect(self.filter)
        self.kind.currentTextChanged.connect(self.filter)
        self.nav.currentRowChanged.connect(self.navigate)
        self.refresh()
        self.calendar = C.QTimer(self)
        self.calendar.timeout.connect(self.check_day)
        self.calendar.start(60000)

    def check_day(self):
        if self.isVisible() and self.today != C.QDate.currentDate():
            self.refresh()

    def action(self, text, primary=False):
        return button(text, lambda: self.menu() if text == "More" else self.run(text), primary)

    def run(self, action):
        self.ctrl.dispatch(action, self.focus_id, browser=True)

    def listed_revisions(self):
        return tuple(self.parts.item(i, 0).data(C.Qt.UserRole) for i in range(self.parts.rowCount()))

    def menu(self, pos=None):
        if pos is not None:
            index = self.parts.indexAt(pos)
            if not index.isValid():
                return
            self.parts.selectRow(index.row())
        menu = W.QMenu(self)
        for name in ("Open", "Revise", "Duplicate", "Check Out", "Check In", "Release",
                     "Abandon", "Obsolete", "Available Updates", "Replace Revision",
                     "Compare", "Change History", "Export Package"):
            menu.addAction(name)
        picked = menu.exec(G.QCursor.pos())
        if picked:
            self.run(picked.text())
        menu.deleteLater()

    def reset_filters(self):
        self.search.clear()
        self.kind.setCurrentIndex(0)
        self.procurementBox.setCurrentIndex(0)
        self.state.setCurrentIndex(0)
        self.select_scope("all")

    def refresh_purchases(self):
        self.pricing.load(self.pricing.start)
        self.purchased = procurement.plm_purchasing.purchases(self.c)
        if self.pricing.start is None:
            return
        # Changing a price does not replace the revision or invalidate the editor.
        sorting = self.parts.isSortingEnabled()
        self.parts.setSortingEnabled(False)
        try:
            for i in range(self.parts.rowCount()):
                key = self.parts.item(i, 0).data(C.Qt.UserRole)
                row = self.all_rows[key]
                self.pricing.fill(self.parts.model().index(i, 0), row)
                record = self.buying.get(row["part_id"], procurement.Record())
                amount = record.costs(self.c, self.purchased, row["part_id"])[-1]
                self.parts.item(i, 12).setText(procurement.plm_purchasing.money(amount) if amount is not None else "")
        finally:
            self.parts.setSortingEnabled(sorting)

    def sort_recent(self, column):
        if self.scope() == "recent" and not self.parts.isSortingEnabled():
            self.parts.setSortingEnabled(True)
            self.parts.sortItems(column, C.Qt.AscendingOrder)

    def refresh(self):
        self.today = C.QDate.currentDate()
        retired = retired_project_ids(self.c)
        retired_names = {row[1] for row in self.c._db.execute("SELECT id,name FROM project") if row[0] in retired}
        self.projects = {name: members for name, members in self.c.projects().items() if name not in retired_names}
        self.rows = self.c.components()
        self.buying=procurement.read(self.c)
        self.purchased=procurement.plm_purchasing.purchases(self.c)
        self.sources={r.source:self.c.revision(r.source)['part_number'] for r in self.buying.values() if r.source}
        library = self.ctrl.library
        library.sync_work()
        self.active = {r["revision_id"] for r in self.c.checkouts().values()}
        self.all_rows = {row["id"]: row for row in self.rows}
        try:
            self.saved_lists = library.saved_collections()
            collection_warning = ""
        except (ValueError, OSError) as exc:
            self.saved_lists = {}
            collection_warning = "   /   Collections unavailable: " + str(exc)
        pinned = {key for keys in self.saved_lists.values() for key in keys}
        # A restored catalog can predate local recent entries or checkouts.
        for key in self.active.union(library.recent, pinned):
            if key not in self.all_rows:
                try:
                    self.all_rows[key] = self.c.revision(key)
                except ValueError:
                    continue
        self.active.intersection_update(self.all_rows)
        for event in self.c.changes():
            if event["action"] in ("released", "abandoned"):
                key = event["revision_id"]
                if key not in self.all_rows:
                    self.all_rows[key] = self.c.revision(key)
        self.states = {k: state(self.c, r) for k, r in self.all_rows.items()}
        self.types = {k: procurement.component_type(self.c,k,self.buying) for k in self.all_rows}
        old = self.scope()
        self.nav.blockSignals(True)
        self.nav.clear()
        for key, text in (("all", "All components"), ("recent", "Recent"), ("work", "Checked out"),
                          ("changes", "Change sets…"), ("collection", "Collection…"),
                          ("released", "Released"), ("obsolete", "Obsolete"), ("abandoned", "Abandoned"),
                          ("projects", "Projects")):
            self.nav_item(key, text)
        for name in self.projects:
            self.nav_item("project:" + name, "    " + name)
        if self.saved_lists:
            self.nav_item("snapshots", "Saved collections")
            self.nav.item(self.nav.count()-1).setFlags(C.Qt.NoItemFlags)
            for name in self.saved_lists:
                self.nav_item("snapshot:" + name, "    " + name)
        if self.collection is not None:
            self.nav_item("members", self.collection_name)
        self.nav.blockSignals(False)
        self.select_scope(old or "all")
        self.footer.setText("Connected   /   " + self.c.vault.root.name + collection_warning)
        self.footer.setToolTip(str(self.c.vault.root))

    def scope(self):
        item = self.nav.currentItem()
        return item.data(C.Qt.UserRole) if item else None

    def nav_item(self, key, text):
        item = W.QListWidgetItem(text, self.nav)
        item.setData(C.Qt.UserRole, key)
        item.setToolTip(text)
        item.setSizeHint(C.QSize(120, 32))
        if key == "projects":
            font = item.font()
            font.setBold(True)
            item.setFont(font)

    def select_scope(self, key):
        self.nav.setCurrentRow(next((i for i in range(self.nav.count())
                                    if self.nav.item(i).data(C.Qt.UserRole) == key), 0))

    def navigate(self, *args):
        scope = self.scope()
        if scope in ("changes", "collection"):
            self.select_scope("all")
            if scope == "changes":
                self.run("Change Sets")
            else:
                self.run("Collections")
            return
        if scope and scope.startswith("project:"):
            self.ctrl.project = scope[8:]
        self.filter()

    def filter(self, *args):
        scope, query = self.scope() or "all", self.search.text().strip().casefold()
        self.caption.setText(self.nav.currentItem().text().strip() if self.nav.currentItem() else "Components")
        current = self.focus_id
        rows = self.rows
        status = self.state.currentText()
        if scope in ("released", "obsolete", "abandoned") or status in ("Released", "Obsolete", "Abandoned", "Scheduled"):
            rows = list(self.all_rows.values())
        if scope in ("released", "obsolete", "abandoned"):
            rows = [r for r in rows if self.states[r["id"]].lower() == scope]
        elif scope == "recent":
            rows = [self.all_rows[k] for k in self.ctrl.library.recent if k in self.all_rows]
        elif scope == "work":
            rows = [self.all_rows[k] for k in self.active]
        elif scope.startswith("project:"):
            rows = [r for r in rows if r["part_id"] in self.projects.get(scope[8:], set())]
        elif scope.startswith("snapshot:"):
            pinned = self.saved_lists[scope[9:]]
            rows = [self.all_rows[k] for k in pinned if k in self.all_rows]
        elif scope == "members":
            rows = [r for r in rows if r["part_id"] in self.collection]
        self.pricing.load(6)
        self.parts.blockSignals(True)
        self.parts.setSortingEnabled(False)
        self.parts.setRowCount(0)
        for row in rows:
            key = row["id"]
            rec=self.buying.get(row['part_id'],procurement.Record())
            if self.procurementBox.currentIndex() and rec.kind!=self.procurementBox.currentText():
                continue
            source=self.sources.get(rec.source,'')
            total=rec.costs(self.c,self.purchased,row['part_id'])[-1]
            if query not in ' '.join((row['part_number'],row['part_name'],source,rec.kind,rec.manufacturer,rec.dimensions)).casefold():
                continue
            if self.kind.currentIndex() and self.types[key] != self.kind.currentText():
                continue
            if self.state.currentIndex() and self.states[key] != status:
                continue
            i = add_row(self.parts, (row["part_number"], row["part_name"], row["label"],
                                     self.types[key], self.states[key], row["recorded_at"][:10]), key)
            self.pricing.fill(self.parts.model().index(i, 0), row)
            for col,text in enumerate((rec.kind,source,procurement.plm_purchasing.money(total) if total is not None else ''),10):
                self.parts.setItem(i,col,W.QTableWidgetItem(text))
            if self.states[key] in ("Released", "In work"):
                self.parts.item(i, 4).setForeground(G.QColor("#198665" if self.states[key] == "Released" else "#247fc0"))
        self.parts.setSortingEnabled(scope != "recent")
        self.parts.blockSignals(False)
        count = self.parts.rowCount()
        self.save_list.setEnabled(bool(count))
        self.count.setText(f"{count} components" if count else "No matches. Import saved parts or change the filters.")
        if scope.startswith("snapshot:"):
            missing = len(pinned) - len(rows)
            self.count.setText(f"{count} of {len(pinned)} saved revisions shown"
                               + (f" · {missing} unavailable in this catalog" if missing else ""))
        index = next((i for i in range(count) if self.parts.item(i, 0).data(C.Qt.UserRole) == current), 0)
        if count:
            self.parts.selectRow(index)
        else:
            self.choose_part()

    def choose_part(self):
        key = selected(self.parts)
        self.history.blockSignals(True)
        self.history.setRowCount(0)
        if key:
            for r in reversed(self.c.history(self.c.revision(key)["part_id"])):
                when = r["effective_from"] or r["recorded_at"][:10]
                i = add_row(self.history, (r["label"], state(self.c, r), when), r["id"])
                if r["effective_from"]:
                    end = r["ended_on"]
                    self.history.item(i, 2).setToolTip(
                        "From " + when + (f" until {end} (exclusive)" if end else " with no end date"))
                if r["id"] == key:
                    self.history.selectRow(i)
        self.history.blockSignals(False)
        self.details_for(key)

    def choose_revision(self):
        key = selected(self.history)
        if key:
            self.details_for(key)

    def effectivity(self, row):
        today = C.QDate.currentDate().toString("yyyy-MM-dd")
        part = row["part_id"]
        active = self.c.effective(part, today)
        text = "Effective today    " + (active["label"] if active else "None")
        future = [r for r in self.c.history(part) if not r["draft"] and r["effective_from"] > today
                  and r["effective_from"] != r["ended_on"]]
        if future:
            upcoming = future[0]
            text += f"    /    Next    {upcoming['label']} from {upcoming['effective_from']}"
        return text

    def related(self, widget, key, *, reverse=False):
        rows = self.c.relationships(key, reverse=True) if reverse else procurement.physical(self.c,key,self.buying)
        ordered = sorted(rows.items(), key=lambda pair: (
            not pair[1]["direct"], pair[1]["revision"]["part_number"].casefold(),
            -pair[1]["revision"]["ordinal"]))
        for rid, item in ordered:
            row = item["revision"]
            name = row["part_number"] + "   " + row["part_name"]
            if not item["direct"]:
                name = "↳  " + name
            rec=self.buying.get(row['part_id'],procurement.Record())
            info=() if reverse else (rec.kind,self.sources.get(rec.source,''))
            i = add_row(widget, (item["quantity"], name, row["label"], *info), rid)
            notes = [name + "    /    " + row["label"] + "    /    " + state(self.c, row),
                     f"Total {item['quantity']}    /    Direct {item['direct']}"]
            for via, count in item["via"].items():
                other = rows[via]["revision"]
                notes.append(f"{count} via {other['part_number']} {other['part_name']} {other['label']}")
            for j in range(widget.columnCount()):
                widget.item(i, j).setToolTip("\n".join(notes))
        return len(rows)

    def details_for(self, key):
        self.focus_id = key
        self.name.setText("Select a component")
        self.photo.clear()
        self.meta.clear()
        self.details.clear()
        for t in (self.bom, self.parents):
            t.setRowCount(0)
        if not key:
            return
        r = self.c.revision(key)
        self.name.setText(r["part_name"])
        self.meta.setText(f"{r['part_number']}    /    {r['label']}    /    {state(self.c, r)}")
        components = self.related(self.bom, key)
        assemblies = self.related(self.parents, key, reverse=True)
        dates = ("From " + r["effective_from"] + ("   until " + r["ended_on"] if r["ended_on"] else "")
                 if r["effective_from"] else "Draft snapshot")
        if r["original_end"] and r["original_end"] != r["ended_on"]:
            dates += "\nOriginally until " + r["original_end"]
        if r["base_id"]:
            dates += "\nBased on " + self.c.revision(r["base_id"])["label"]
        notes = "\n\n".join(s for s in (r["change_note"], r["note"]) if s)
        projects = ", ".join(name for name, ids in self.projects.items() if r["part_id"] in ids)
        checkout = ("Checked out" if key in self.active else
                    "Checked in" if self.c.status(key) == "in_work" else "Read-only")
        lines = [r["filename"], checkout + "    /    " + self.c.change_number(r["change_id"]),
                 "Projects    " + projects if projects else "",
                 procurement.physical_description(self.c,r),
                 self.effectivity(r), dates, "Recorded    " + r["recorded_at"][:10],
                 f"Saved component revisions    {components}" if components else "",
                 f"Used in    {assemblies} assembly revisions", notes]
        self.details.setText("\n\n".join(line for line in lines if line))
        pix = G.QPixmap()
        try:
            with ZipFile(self.c.vault.blob(r["sha256"])) as archive:
                name = "thumbnails/Thumbnail.png"
                if archive.getinfo(name).file_size < 2000000:
                    pix.loadFromData(archive.read(name), "PNG")
        except Exception:
            pass  # Thumbnails are optional. Open always validates the complete graph.
        if pix.isNull() or self.blank_thumbnail(pix):
            self.photo.setText("Open to inspect the saved geometry")
        else:
            self.photo.setPixmap(pix.scaled(196, 135, C.Qt.KeepAspectRatio, C.Qt.SmoothTransformation))

    @staticmethod
    def blank_thumbnail(pix):
        image = pix.toImage().scaled(32, 32)
        color = image.pixel(0, 0)
        return all(image.pixel(x, y) == color for x in range(32) for y in range(32))

    def show_revision(self, key):
        if not key:
            return
        part = self.c.revision(key)["part_id"]
        self.reset_filters()
        for i in range(self.parts.rowCount()):
            if self.all_rows[self.parts.item(i, 0).data(C.Qt.UserRole)]["part_id"] == part:
                self.parts.selectRow(i)
                break
        else:
            self.select_scope("abandoned")
            for i in range(self.parts.rowCount()):
                if self.all_rows[self.parts.item(i, 0).data(C.Qt.UserRole)]["part_id"] == part:
                    self.parts.selectRow(i)
                    break
        for i in range(self.history.rowCount()):
            if self.history.item(i, 0).data(C.Qt.UserRole) == key:
                self.history.selectRow(i)
                break
        self.tabs.setCurrentIndex(0)
