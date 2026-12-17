# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shared native project tab. Host actions are supplied by the owning application."""
from pathlib import Path
import struct
import zipfile
from PySide6 import QtCore as C, QtGui as G, QtWidgets as W

from .workspace import Workspace

ROLE = C.Qt.UserRole


def text(value):
    label = W.QLabel(str(value))
    label.setTextFormat(C.Qt.PlainText)
    label.setWordWrap(True)
    return label


def button(label, fn, primary=False):
    b = W.QPushButton(label)
    if primary:
        b.setObjectName("primary")
    b.clicked.connect(lambda: fn())
    return b


def combo(options):
    field = W.QComboBox()
    for label, key in options:
        field.addItem(label, key)
    return field


def form(owner, title, fields, confirm):
    box = W.QDialog(owner)
    box.setWindowTitle(title)
    box.setMinimumWidth(450)
    layout = W.QFormLayout(box)
    for label, widget in fields:
        layout.addRow(label, widget)
    actions = W.QDialogButtonBox(W.QDialogButtonBox.Ok | W.QDialogButtonBox.Cancel)
    actions.button(W.QDialogButtonBox.Ok).setText(confirm)
    actions.accepted.connect(box.accept)
    actions.rejected.connect(box.reject)
    layout.addRow(actions)
    accepted = box.exec()
    if accepted:
        # Callers read the supplied fields after the temporary dialog returns.
        for _, widget in fields:
            layout.removeWidget(widget)
            widget.setParent(None)
    return accepted


def mesh_preview(path):
    """Bound CPU and memory for inline previews. Full import stays with the slicer."""
    from math import isfinite
    from struct import Struct, unpack
    face = Struct("<12fH")
    with path.open("rb") as stream:
        header = stream.read(84)
        size = path.stat().st_size
        n = unpack("<I", header[80:84])[0] if len(header) == 84 else 0
        vertices = []
        if size == 84 + n * face.size:
            stride = max(1, (n + 4999) // 5000)
            for i in range(0, n, stride):
                stream.seek(84 + i * face.size)
                data = face.unpack(stream.read(face.size))
                vertices.extend((data[3:6], data[6:9], data[9:12]))
        elif size <= 4000000:
            stream.seek(0)
            for line in stream:
                if line.lstrip().startswith(b"vertex "):
                    vertices.append(tuple(map(float, line.split()[1:4])))
                    if len(vertices) >= 15000:
                        break
    if not vertices or len(vertices) % 3 or not all(len(v) == 3 and
            all(isfinite(x) and abs(x) < 1e12 for x in v) for v in vertices):
        return G.QPixmap()
    points = [(.866 * (x+y), .5 * (x-y) - z, x-y+z) for x, y, z in vertices]
    xs, ys, _ = zip(*points)
    cx, cy = (min(xs)+max(xs))/2, (min(ys)+max(ys))/2
    scale = min(400/max(max(xs)-min(xs), 1e-9), 185/max(max(ys)-min(ys), 1e-9))
    pix = G.QPixmap(450, 210)
    pix.fill(C.Qt.transparent)
    painter = G.QPainter(pix)
    painter.setRenderHint(G.QPainter.Antialiasing)
    try:
        faces = [points[i:i+3] for i in range(0, len(points), 3)]
        for triangle in sorted(faces, key=lambda t: sum(p[2] for p in t)):
            a, b, c = (G.QVector3D(*v) for v in triangle)
            normal = G.QVector3D.normal(a, b, c)
            shade = min(1., abs(normal.z() - .4 * normal.y() + .3 * normal.x()))
            color = G.QColor.fromHsvF(.568, .68, .48 + .48 * shade)
            painter.setBrush(color)
            painter.setPen(color)
            painter.drawPolygon(G.QPolygonF([C.QPointF(225+(x-cx)*scale, 105+(y-cy)*scale)
                                             for x, y, _ in triangle]))
    finally:
        painter.end()
    return pix


class WorkspaceTab(W.QWidget):
    def __init__(self, catalog, *, cad=None, publish=None, plate=None, advanced=None):
        super().__init__()
        self.setWindowTitle("Croft PLM")
        self.setObjectName("CroftWorkspace")
        self.setAttribute(C.Qt.WA_StyledBackground)
        palette = self.palette()
        for role in (G.QPalette.WindowText, G.QPalette.Text, G.QPalette.ButtonText):
            palette.setColor(role, G.QColor("#273c52"))
        for role in (G.QPalette.Window, G.QPalette.Base, G.QPalette.Button):
            palette.setColor(role, G.QColor("white"))
        self.setPalette(palette)
        self.context = C.QSettings(str(catalog.vault.database) + ".view.ini", C.QSettings.IniFormat)
        self.scope = catalog.workspace + "/" + catalog.actor + "/"
        self.w = Workspace(catalog)
        self.cad, self.publish, self.plate, self.advanced = cad, publish, plate, advanced
        self.slicer = None
        self.project = self.focus = None
        self.view = "Projects"
        self.selection = None
        self.graph = {}
        self.totals = {}
        self.busy = False
        self.last_change = None
        accent, selected = ("#ad400c", "#fff0df") if plate else ("#13649d", "#e5f2ff")
        self.setStyleSheet("""
            QWidget#CroftWorkspace { background:white; }
            #CroftWorkspace QDialog, #CroftWorkspace QSpinBox, #CroftWorkspace QAbstractItemView {
                background:white; color:#273c52; selection-background-color:SEL; selection-color:#18334c; }
            #CroftWorkspace QLabel { color:#273c52; background:transparent; }
            #CroftWorkspace QLabel#heading { font-size:20px; font-weight:600; }
            #CroftWorkspace QLabel#hint { padding:10px; background:#eff4f8; color:#415873; }
            #CroftWorkspace QFrame#side { background:#f4f7fa; border-right:1px solid #d8dfe6; }
            #CroftWorkspace QPushButton { padding:7px; border:1px solid #c1cdd8;
                background:white; color:#26384b; border-radius:4px; }
            #CroftWorkspace QPushButton:hover { background:SEL; border-color:ACC; }
            #CroftWorkspace QPushButton#primary { background:ACC; color:white; font-weight:600; }
            #CroftWorkspace QPushButton#nav { text-align:left; border:0; background:transparent; padding:9px; }
            #CroftWorkspace QPushButton#nav:hover, #CroftWorkspace QPushButton#nav:checked {
                background:SEL; color:ACC; border-left:3px solid ACC; font-weight:600; }
            #CroftWorkspace QTreeWidget { background:white; color:#213449; border:1px solid #d8dfe6;
                selection-background-color:SEL; selection-color:#18334c; }
            #CroftWorkspace QTreeWidget::item { padding:8px 2px; border-bottom:1px solid #e6ebf0; }
            #CroftWorkspace QTreeWidget::item:selected { color:#193856; background:SEL; }
            #CroftWorkspace QHeaderView::section { padding:7px; background:#f3f6f9; color:#43576b;
                border:0; border-bottom:1px solid #d8dfe6; text-align:left; }
            #CroftWorkspace QLineEdit, #CroftWorkspace QComboBox { background:white; color:#26384b;
                padding:6px; border:1px solid #bdcad4; border-radius:3px; }
            #CroftWorkspace QScrollArea { border:0; border-left:1px solid #d8dfe6; background:white; }
            #CroftWorkspace QWidget#info { background:white; }
            #CroftWorkspace QTabBar::tab { padding:7px 4px; background:white; color:#495c70; }
            #CroftWorkspace QTabBar::tab:selected { color:ACC; border-bottom:2px solid ACC; }
        """.replace("ACC", accent).replace("SEL", selected))
        outer = W.QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.side = W.QFrame()
        self.side.setObjectName("side")
        self.side.setFixedWidth(178)
        outer.addWidget(self.side)
        self.nav = W.QVBoxLayout(self.side)
        main = W.QVBoxLayout()
        main.setContentsMargins(8, 15, 8, 8)
        outer.addLayout(main, 1)
        self.title = text("Projects")
        self.title.setObjectName("heading")
        top = W.QHBoxLayout()
        top.addWidget(self.title, 1)
        self.new_project = button("＋ New project", lambda: self.safe(self.choose_root), True)
        top.addWidget(self.new_project)
        main.addLayout(top)
        self.search = W.QLineEdit()
        self.search.setClearButtonEnabled(True)
        self.filter = W.QComboBox()
        self.fold = button("Collapse all", self.toggle)
        tools = W.QHBoxLayout()
        for field, stretch in [(self.search, 1), (self.filter, 0), (self.fold, 0)]:
            tools.addWidget(field, stretch)
        main.addLayout(tools)
        self.tree = W.QTreeWidget()
        self.tree.setIndentation(16)
        self.tree.setUniformRowHeights(True)
        self.tree.setSelectionBehavior(W.QAbstractItemView.SelectRows)
        self.tree.setEditTriggers(W.QAbstractItemView.NoEditTriggers)
        self.tree.header().setStretchLastSection(False)
        self.tree.header().setContextMenuPolicy(C.Qt.CustomContextMenu)
        self.tree.header().customContextMenuRequested.connect(self.sort_menu)
        main.addWidget(self.tree)
        self.status = text("")
        main.addWidget(self.status)
        self.details = W.QScrollArea()
        self.details.setWidgetResizable(True)
        self.details.setMinimumWidth(310)
        self.details.setMaximumWidth(370)
        self.details.setSizePolicy(W.QSizePolicy.Preferred, W.QSizePolicy.Expanding)
        outer.addWidget(self.details)
        self.search.textChanged.connect(self.filter_rows)
        self.filter.currentTextChanged.connect(self.filter_rows)
        self.tree.currentItemChanged.connect(lambda: self.safe(self.select))
        self.tree.itemClicked.connect(self.remember)
        self.tree.itemActivated.connect(lambda: self.safe(self.activate))
        self.timer = C.QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(1800)
        self.refresh()

    def safe(self, fn):
        try:
            return fn()
        except Exception as exc:
            W.QMessageBox.warning(self, "Croft PLM", str(exc))

    def remember(self, node, column):
        if self.view == "Components":
            self.context.setValue(self.scope + self.project['root_id'], node.data(0, ROLE)['id'])
            self.context.sync()

    def version(self):
        return self.w.db.total_changes, self.w.db.execute("PRAGMA data_version").fetchone()[0]

    def poll(self):
        if self.isVisible() and not self.busy and not W.QApplication.activeModalWidget():
            if self.version() != self.last_change:
                self.safe(self.refresh)

    def sort_menu(self, point):
        header = self.tree.header()
        column = header.logicalIndexAt(point)
        if column < 0:
            return
        menu = W.QMenu(self)
        for name, order in (("A to Z", C.Qt.AscendingOrder), ("Z to A", C.Qt.DescendingOrder)):
            menu.addAction(name, lambda checked=False, o=order: self.tree.sortItems(column, o))
        menu.exec(header.mapToGlobal(point))

    def toggle(self):
        collapse = self.fold.text() == "Collapse all"
        self.tree.collapseAll() if collapse else self.tree.expandAll()
        self.fold.setText("Expand all" if collapse else "Collapse all")

    def go(self, view, project=None):
        self.project, self.view = project, view
        self.busy = True
        self.search.clear()
        self.filter.setCurrentIndex(0)
        self.busy = False
        self.refresh(reset=True)

    def navigation(self):
        while self.nav.count():
            widget = self.nav.takeAt(0).widget()
            if widget:
                widget.deleteLater()
        heading = text("Croft PLM")
        heading.setObjectName("heading")
        self.nav.addWidget(heading)
        def action(name, fn):
            b = button(name, lambda: self.safe(fn))
            b.setObjectName("nav")
            if self.view == name:
                b.setCheckable(True)
                b.setChecked(True)
            self.nav.addWidget(b)
        p = self.project
        if p:
            action("‹  All projects", lambda: self.go("Projects"))
            pages = ["Components", "Related files", "Print setups", "Print history"]
        else:
            pages = ["Projects", "Archived projects", "All files", "Downloaded models",
                     "Print setups", "Print history"]
        for v in pages:
            action(v, lambda name=v: self.go(name, self.project))
        self.nav.addStretch()
        if p and not p['archived']:
            action("Set top-level file", lambda: self.choose_root(p))
            action("Link related file", lambda: self.choose_root(p, link=True))
        if not p:
            action("Import STL or 3MF", self.import_file)
        if self.advanced:
            action("CAD file manager", lambda: self.advanced(self.focus))
        if self.slicer:
            action("Import STL or ZIP", self.slicer.download)
            action("Plate sources", self.slicer.sources)
            action("Backups and recovery", self.slicer.recovery)
        action("Refresh", self.refresh)

    def refresh(self, reset=False):
        previous = self.tree.currentItem()
        selected = previous.data(0, ROLE)['id'] if previous and not reset else None
        self.busy = True
        try:
            self.last_change = self.version()
            self.tree.clear()
            self.tree.setSortingEnabled(False)
            self.focus = self.selection = None
            self.projects = self.w.projects()
            if self.project:
                self.project = next(p for p in self.projects if p['id'] == self.project['id'])
            p, view = self.project, self.view
            self.navigation()
            self.title.setText(p['name'] + "  /  " + view if p else view)
            if self.w.c.read_only:
                self.title.setText(self.title.text() + "  ·  Read-only recovery copy")
            self.new_project.setVisible(not p)
            self.listing = view in ("Projects", "Archived projects")
            tree = view == "Components"
            if tree and reset:
                self.context.sync()
                selected = self.context.value(self.scope + p['root_id'])
            self.search.setPlaceholderText("Search projects or top-level files" if self.listing else "Search by number, name or file")
            self.fold.setVisible(tree)
            self.fold.setText("Collapse all")
            old = self.filter.currentText()
            self.filter.clear()
            self.filter.addItems(["All types", "Assembly", "Part", "STL", "3MF"] +
                                 (["Newer available", "Printable"] if tree else []))
            if not reset:
                self.filter.setCurrentText(old)
            columns = (["Project", "Top-level file", "Revision", "Type"] if self.listing else
                       ["Part Number", "Part Name", "Used", "Latest", "Qty", "Printed"] if tree else
                       ["Part Number", "Part Name", "Revision", "Type", "Printed"])
            self.tree.setColumnCount(len(columns))
            self.tree.setHeaderLabels(columns)
            self.tree.setRootIsDecorated(tree)
            self.tree.header().setSectionResizeMode(W.QHeaderView.Interactive)
            self.graph = self.w.structure(p['root_id']) if p else {}
            self.totals = (self.w.c.bom(p['root_id'], recursive=True)
                           if self.graph and self.graph[p['root_id']].get('part_id') else {})
            def add(parent, row, values):
                node = W.QTreeWidgetItem(parent, values)
                node.setData(0, ROLE, row)
                if selected == row['id']:
                    self.tree.setCurrentItem(node)
                return node
            def component(parent, r, qty=1):
                jobs = self.w.prints(r['id'])
                done = sum(j['completed'] for j in jobs)
                printed = "—" if r['children'] else f"{done} done" if done else "Failed" if jobs else "No record"
                values = [r['part_number'], r['part_name'], r['label']]
                if tree:
                    values.extend([r['latest'] + (" ↑" if r['label'] != r['latest'] else ""), str(qty)])
                else:
                    values.append(r['kind'])
                node = add(parent, r, values + [printed])
                if tree:
                    for child, n in r['children'].items():
                        component(node, self.graph[child], n)
            if self.listing:
                for project in self.projects:
                    if project['archived'] != (view == "Archived projects"):
                        continue
                    row = self.w.item(project['root_id']) if project['root_id'] else {}
                    add(self.tree, dict(project, kind=row.get('kind', '')),
                        [project['name'], row.get('filename', 'Choose top-level file'),
                         row.get('label', '—'), row.get('kind', '—')])
            elif tree and self.graph:
                component(self.tree, self.graph[p['root_id']])
            else:
                if view == "Related files":
                    rows = self.w.related(p)
                elif view == "Print history":
                    rows = (self.w.item(k[0]) for k in self.w.db.execute(
                        "SELECT item_id FROM print_record GROUP BY item_id ORDER BY max(recorded_at) DESC")
                            if not p or k[0] in self.graph)
                elif view == "Print setups":
                    for uid, seq, name, created, project_id in self.w.db.execute(
                        "SELECT s.id,s.seq,p.name,s.created,s.project_id FROM plate_setup s "
                        "JOIN project p ON s.project_id=p.id ORDER BY s.created DESC"):
                        if not p or project_id == p['id']:
                            label = f"S{seq:02}"
                            count = self.w.db.execute("SELECT count(*) FROM plate_output WHERE setup=?", (uid,)).fetchone()[0]
                            add(self.tree, dict(id=uid,kind='3MF',managed=True,label=label,latest=label,
                                                project_id=project_id,children={}),
                                [label,name,created[:10],"3MF",f"{count} outputs"])
                    rows = (self.w.item(k[0]) for k in self.w.db.execute(
                        "SELECT id,origin_id FROM managed_file WHERE kind='3MF' ORDER BY rowid DESC")
                            if not p or k[0] in self.graph or k[1] in self.graph)
                else:
                    rows = self.w.library()
                for r in rows:
                    if view != "Downloaded models" or r['kind'] == "STL":
                        component(self.tree, r)
            self.tree.expandAll()
            for i in range(len(columns)):
                self.tree.resizeColumnToContents(i)
                self.tree.setColumnWidth(i, min(260, self.tree.columnWidth(i) + (0 if tree else 6)))
            self.tree.header().setSectionResizeMode(1, W.QHeaderView.Stretch)
        finally:
            self.busy = False
        self.filter_rows()

    def filter_rows(self):
        if self.busy:
            return
        query, kind = self.search.text().casefold().strip(), self.filter.currentText()
        matches = []
        def visit(parent):
            visible = False
            for i in range(parent.childCount()):
                n = parent.child(i)
                r = n.data(0, ROLE)
                match = query in ' '.join([n.text(0), n.text(1), r.get('filename', '')]).casefold()
                match &= (kind in ("All types", r['kind']) or
                          kind == "Newer available" and r['latest'] != r['label'] or
                          kind == "Printable" and not r['children'])
                if match:
                    matches.append(n)
                show = visit(n) or match
                n.setHidden(not show)
                visible |= show
                if query or kind != "All types":
                    n.setExpanded(True)
            return visible
        visit(self.tree.invisibleRootItem())
        self.status.setText(f"{len(matches)} matches   ·   " + (
            "Double-click a project to open" if self.listing else "Print counts follow the exact revision"))
        if self.tree.currentItem() not in matches:
            self.tree.setCurrentItem(matches[0] if matches else None)
        self.safe(self.select)

    def select(self):
        if self.busy:
            return
        node = self.tree.currentItem()
        self.selection = node.data(0, ROLE) if node else None
        self.focus = None
        if self.selection and not self.listing and self.selection.get('part_id'):
            self.focus = self.selection['id']
        self.detail("Prints" if self.view == "Print history" else "Overview")

    def activate(self):
        r = self.selection
        if not r:
            return
        if r.get('managed'):
            if self.slicer:
                self.slicer.outputs(r['id'])
            return
        if self.listing:
            if not r['root_id']:
                return self.choose_root(r)
            return self.go("Components", r)
        if self.focus and self.cad:
            return self.cad(self.focus)
        if self.plate and not r['children']:
            self.prepare(r)

    def detail(self, tab):
        # Tab changes and actions can originate on the old inspector itself.
        old = self.details.takeWidget()
        if old:
            old.hide()
            old.deleteLater()
        content = W.QWidget()
        content.setObjectName("info")
        layout = W.QVBoxLayout(content)
        layout.setContentsMargins(14, 16, 14, 16)
        layout.setSpacing(10)
        def line(value, style=""):
            label = text(value)
            label.setObjectName(style)
            label.setTextInteractionFlags(C.Qt.TextSelectableByMouse)
            layout.addWidget(label)
            return label
        def action(label, fn, primary=False):
            layout.addWidget(button(label, lambda: self.safe(fn), primary))
        chosen = self.selection
        if chosen and chosen.get('managed'):
            from .slicing import Library
            library = Library(self.w.c)
            uid = chosen['id']
            row = library.one('plate_setup', uid)
            line(chosen['label'] + "   /   Print setup", "heading")
            line(row['note'] or "No change note", "hint")
            line(row['created'])
            for source, qty in library.db.execute(
                "SELECT s.file_id,count(*) FROM plate_volume v JOIN plate_source s ON s.id=v.source "
                "WHERE v.setup=? GROUP BY s.file_id", (uid,)):
                f = library.item(source)
                if f['kind'] == 'Mesh':
                    f = library.item(f['origin_id'])
                line(f['part_number']+"   "+f['part_name']+"   "+f['label'])
            line("Archived outputs", "heading")
            for out in library.outputs(uid):
                line(f"G{out['seq']:02}   {out['estimate']}   ·   {len([e for e in library.exports(out['id']) if e['success']])} exports")
            if self.slicer:
                action("Archived outputs",lambda: self.slicer.outputs(uid),True)
                action("Compare setups",lambda: self.slicer.compare(uid))
                action("Open working copy",lambda: self.slicer.open_copy(uid))
            layout.addStretch()
            self.details.setWidget(content)
            return
        if not chosen:
            line("No results" if self.search.text() else "No files in this view", "heading")
            if self.listing:
                line("Import a managed file or check in a CAD part, then choose New project.", "hint")
            layout.addStretch()
            self.details.setWidget(content)
            return
        if self.listing:
            line("Archived" if chosen['archived'] else "Project")
            line(chosen['name'], "heading")
            if chosen['root_id']:
                r = self.w.item(chosen['root_id'])
                self.thumbnail(r, layout)
                line("Top-level file")
                line(r['filename'] + "   ·   " + r['label'], "hint")
                line(r['kind'] + "   ·   " + str(len(r['children'])) + " direct child files")
                line("This project opens its saved revisions. New releases never replace them automatically.")
                layout.addStretch()
                action("Restore project" if chosen['archived'] else "Archive project",
                       lambda: self.archive(chosen))
                action("Open project", self.activate, True)
            else:
                line("Existing project membership was preserved. Select the file that opens this project.", "hint")
                layout.addStretch()
                action("Set top-level file", self.activate, True)
            self.details.setWidget(content)
            return
        r = chosen
        key = r['id']
        is_cad = bool(r.get('part_id'))
        line(r['part_number'] + "   ·   " + r['label'])
        line(r['part_name'], "heading")
        if tab == "Overview":
            self.thumbnail(r, layout)
        tabs = W.QTabBar()
        tabs.setExpanding(False)
        tabs.setUsesScrollButtons(False)
        names = ["Overview", "Revisions", "Where used", "Prints"]
        for name in names:
            tabs.addTab(name)
        tabs.setCurrentIndex(names.index(tab))
        tabs.currentChanged.connect(lambda i: self.safe(lambda: self.detail(names[i])))
        layout.addWidget(tabs)
        p = self.project
        if tab == "Overview":
            line(r['filename'])
            line(r['kind'] + "   ·   " + (self.w.c.status(key).replace('_', ' ') if is_cad else "Original preserved"))
            if r['label'] != r['latest']:
                line(f"Using {r['label']}. Latest is {r['latest']}. Opening keeps the selected revision.", "hint")
            if r.get('source'):
                line(r['source'])
            if r.get('origin_id'):
                origin = self.w.item(r['origin_id'])
                line("Source   " + origin['part_number'] + "   " + origin['label'])
            if p and key in self.graph:
                line("Required in project   " + str(self.totals.get(key, 1)))
            if not r['children']:
                jobs = self.w.prints(key)
                line("Printed   " + (str(sum(j['completed'] for j in jobs)) if jobs else "No record"))
                if self.publish and is_cad and (not p or not p['archived']):
                    action("Publish print mesh", lambda: self.publish_mesh(r))
                if r['kind'] != '3MF' and (not p or not p['archived']):
                    action("Attach saved 3MF", lambda: self.import_file(key))
            if not p:
                action("Start project from file", lambda: self.choose_root(default=key))
        elif tab == "Revisions":
            if is_cad:
                for rev in reversed(self.w.c.history(r['part_id'])):
                    line(rev['label'] + "   ·   " + self.w.c.status(rev['id']) +
                         ("   ·   Selected" if rev['id'] == key else ""))
                    line(rev['recorded_at'][:10] + "   " + (rev['note'] or rev['change_note']))
            else:
                line(r['label'] + "   ·   " + r['created_at'][:10])
                line("SHA-256   " + r['sha256'])
            if self.advanced and is_cad:
                action("CAD revision details", lambda: self.advanced(key))
        elif tab == "Where used":
            projects = self.w.incoming(key)
            if not projects:
                line("No project uses this exact revision in its structure.")
            for project in projects:
                action(project['name'][:29], lambda target=project: self.go("Components", target))
            if is_cad:
                for parent, n in self.w.c.where_used(key).items():
                    host = self.w.item(parent)
                    line(f"{host['part_number']}   {host['label']}   × {n}")
        else:
            jobs = self.w.prints(key)
            allocated = sum(j['allocated'] for j in jobs if p and j['project_id'] == p['id'])
            if jobs:
                line("Completed   " + str(sum(j['completed'] for j in jobs)) +
                     "     Accepted   " + str(sum(j['accepted'] for j in jobs)))
                if p and key in self.graph:
                    line(f"Allocated here   {allocated}    Required   {self.totals.get(key, 1)}", "hint")
                for job in jobs:
                    setup = self.w.item(job['setup_id'])['label'] if job['setup_id'] else "Manual"
                    line(f"{job['recorded_at'][:10]}    {setup}    {job['outcome']}   × {job['completed']}")
                    if job['note']:
                        line(job['note'])
            else:
                line("No recorded prints for this revision.")
            if not r['children'] and (not p or not p['archived']):
                action("Record print result", lambda: self.record(r))
        layout.addStretch()
        if self.cad and is_cad:
            action("Open " + r['label'] + " in CAD", self.activate, True)
        if self.plate and not r['children']:
            action("Prepare plate", self.activate, True)
        if self.plate and r['children'] and self.view == "Components":
            action("Show printable parts", lambda: self.filter.setCurrentText("Printable"), True)
        self.details.setWidget(content)

    def thumbnail(self, r, layout):
        preview = W.QLabel()
        preview.setAlignment(C.Qt.AlignCenter)
        preview.setFixedHeight(128)
        preview.setObjectName("hint")
        # Only read bounded preview data; do not open a CAD document while browsing.
        pix = G.QPixmap()
        try:
            path = self.w.c.vault.blob(r['sha256'])
            mesh = self.w.db.execute(
                "SELECT sha256 FROM managed_file WHERE kind='Mesh' AND origin_id=? ORDER BY rowid DESC LIMIT 1",
                (r['id'],)).fetchone()
            if mesh or r['kind'] == 'STL':
                pix = mesh_preview(self.w.c.vault.blob(mesh[0]) if mesh else path)
            else:
                with zipfile.ZipFile(path) as z:
                    for name in ('thumbnails/Thumbnail.png', 'Metadata/thumbnail.png', 'Metadata/thumbnail_small.png'):
                        if name in z.namelist() and z.getinfo(name).file_size <= 2000000:
                            data = z.read(name)
                            if (data[:8] == b'\x89PNG\r\n\x1a\n' and
                                    max(int.from_bytes(data[i:i+4], 'big') for i in (16, 20)) <= 2048):
                                pix.loadFromData(data, "PNG")
                            break
        except (OSError, RuntimeError, ValueError, struct.error, zipfile.BadZipFile):
            pass
        if pix.isNull():
            preview.setText(r['kind'] + "   /   " + r['label'])
            preview.setToolTip("No embedded thumbnail")
        else:
            preview.setPixmap(pix.scaled(225, 105, C.Qt.KeepAspectRatio, C.Qt.SmoothTransformation))
        layout.addWidget(preview)

    def choose_root(self, project=None, default=None, link=False):
        rows = list(self.w.library(history=True))
        if not rows:
            raise ValueError("Import an STL or 3MF, or check in a CAD part first.")
        name = W.QLineEdit(project['name'] if project else "")
        name.setReadOnly(bool(project))
        search = W.QLineEdit()
        search.setPlaceholderText("Find part number, name or filename")
        choice = W.QComboBox()
        choice.setMaximumWidth(480)
        choice.setMinimumContentsLength(32)
        choice.setSizeAdjustPolicy(W.QComboBox.AdjustToMinimumContentsLengthWithIcon)
        def narrow():
            choice.clear()
            for r in rows:
                caption = f"{r['part_number']}  ·  {r['part_name']}  ·  {r['label']}  ·  {r['filename']}"
                if search.text().casefold() in caption.casefold():
                    choice.addItem(caption, r['id'])
        narrow()
        preferred = project['root_id'] if project else default
        if preferred and choice.findData(preferred) >= 0:
            choice.setCurrentIndex(choice.findData(preferred))
        elif not preferred:
            choice.setCurrentIndex(-1)
        search.textChanged.connect(narrow)
        title = "Link related file" if link else "Set top-level file" if project else "New project"
        if not form(self, title, [("Project", name), ("Search", search),
                                  ("Related file" if link else "Top-level file", choice),
                                  ("", text("Excluded from the BOM." if link else
                                            "Pins the selected revision. No files are moved."))],
                    "Link" if link else "Save reference" if project else "Create and open"):
            return
        key = choice.currentData()
        if not key:
            raise ValueError("Choose a file.")
        if link:
            self.w.link(project, key)
            self.go("Related files", project)
        else:
            pid = self.w.pin(name.text(), key, project)
            self.go("Components", next(p for p in self.w.projects() if p['id'] == pid))

    def archive(self, project):
        self.w.pin(project['name'], project['root_id'], project, archived=not project['archived'])
        self.go("Projects")

    def import_file(self, origin=None):
        path, _ = W.QFileDialog.getOpenFileName(self, "Import managed file", "",
            "3MF (*.3mf)" if origin else "Model or print setup (*.stl *.3mf)")
        if not path:
            return
        source, ok = W.QInputDialog.getText(self, "Import " + Path(path).name, "Source URL, author or notes (optional)")
        if ok:
            key = self.w.add_file(path, source, origin=origin)
            self.go("Print setups" if path.lower().endswith(".3mf") else "Downloaded models",
                    self.project if origin else None)
            for i in range(self.tree.topLevelItemCount()):
                node = self.tree.topLevelItem(i)
                if node.data(0, ROLE)['id'] == key:
                    self.tree.setCurrentItem(node)
                    break

    def publish_mesh(self, row):
        self.publish(row['id'])
        self.refresh()
        self.status.setText("Print mesh saved for " + row['part_number'] + "   " + row['label'])

    def prepare(self, r):
        if form(self, "Prepare plate", [("Source", text(r['filename'])), ("Pinned revision", text(r['label'])),
                                        ("Project", text(self.project['name'] if self.project else "Library")),
                                        ("", text("Opens a verified working copy. No print is recorded."))],
                "Open on Plater"):
            if self.slicer:
                self.slicer.prepare(r)
            else:
                self.plate(self.w.plate(r['id']))

    def record(self, r):
        setup = combo([("No saved setup", None)] + [(s['label'] + "   " + s['filename'], s['id'])
                                                    for s in self.w.setups(r['id'])])
        quantities = [W.QSpinBox() for _ in range(3)]
        for field in quantities:
            field.setMaximum(100000)
        p = self.project if r['id'] in self.graph else None
        quantities[-1].setEnabled(bool(p))
        note = W.QLineEdit()
        if form(self, "Record print result", [("Source", text(r['part_number'] + "   " + r['label'])),
                ("Setup", setup), ("Completed (0 if failed)", quantities[0]), ("Accepted", quantities[1]),
                ("Allocated here", quantities[2]), ("Notes", note)], "Record"):
            self.w.record(r['id'], *(f.value() for f in quantities), note.text(),
                          project=p, setup=setup.currentData())
            self.refresh()
            self.detail("Prints")
