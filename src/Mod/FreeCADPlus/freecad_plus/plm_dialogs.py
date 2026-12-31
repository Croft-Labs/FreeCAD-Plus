# SPDX-License-Identifier: LGPL-2.1-or-later
"""Croft PLM forms. All displayed numbers are engineering part numbers."""
from PySide6 import QtCore as C, QtGui as G, QtWidgets as W

from croft_plm import label
from .plm_work import next_label


def button(text, fn, primary=False):
    b = W.QPushButton(text)
    b.setAutoDefault(False)
    b.setMinimumHeight(31)
    b.clicked.connect(lambda checked=False: fn())
    if primary:
        b.setStyleSheet("QPushButton {background:#12679e;color:white;border:none;"
                        "border-radius:4px;padding:5px 14px;font-weight:600}"
                        "QPushButton:hover {background:#085680} QPushButton:disabled {background:#899ba6}")
    return b


def heading(text, size=16):
    w = W.QLabel(text)
    w.setTextFormat(C.Qt.PlainText)
    font = w.font()
    font.setPixelSize(size)
    font.setBold(True)
    w.setFont(font)
    w.setWordWrap(True)
    return w


def hint(text):
    w = W.QLabel(text)
    w.setTextFormat(C.Qt.PlainText)
    w.setWordWrap(True)
    w.setForegroundRole(G.QPalette.PlaceholderText)
    return w


def horizontal(*widgets):
    line = W.QHBoxLayout()
    for widget in widgets:
        if widget is None:
            line.addStretch()
        else:
            line.addWidget(widget)
    return line


def table(columns, stretch=1):
    t = W.QTableWidget(0, len(columns))
    t.setHorizontalHeaderLabels(columns)
    t.verticalHeader().hide()
    t.verticalHeader().setDefaultSectionSize(39)
    t.setShowGrid(False)
    t.setAlternatingRowColors(True)
    t.setSelectionBehavior(W.QAbstractItemView.SelectRows)
    t.setSelectionMode(W.QAbstractItemView.SingleSelection)
    t.setEditTriggers(W.QAbstractItemView.NoEditTriggers)
    t.setTextElideMode(C.Qt.ElideRight)
    h = t.horizontalHeader()
    h.setDefaultAlignment(C.Qt.AlignLeft | C.Qt.AlignVCenter)
    h.setMinimumHeight(34)
    h.setMinimumSectionSize(40)
    h.setSectionResizeMode(W.QHeaderView.ResizeToContents)
    h.setSectionResizeMode(stretch, W.QHeaderView.Stretch)
    if t.palette().window().color().lightness() > 150:
        t.setStyleSheet("QTableWidget{border:1px solid #d3dce5;alternate-background-color:#f7fafc;"
                        "selection-background-color:#dbeeff;selection-color:#18334b}"
                        "QHeaderView::section{color:#465d71;background:#edf3f8;font-weight:600;"
                        "padding:6px;border:none} QTableWidget::item{padding:4px}")
    return t


def add_row(t, values, key=None, checked=None):
    i = t.rowCount()
    t.insertRow(i)
    for j, text in enumerate(values):
        cell = W.QTableWidgetItem(str(text))
        cell.setToolTip(str(text))
        if j == 0:
            cell.setData(C.Qt.UserRole, key)
            if checked is not None:
                cell.setCheckState(C.Qt.Checked if checked else C.Qt.Unchecked)
        t.setItem(i, j, cell)
    return i


def selected(t):
    i = t.currentRow()
    return t.item(i, 0).data(C.Qt.UserRole) if i >= 0 and t.item(i, 0) else None


def checked(t):
    return {t.item(i, 0).data(C.Qt.UserRole): i for i in range(t.rowCount())
            if t.item(i, 0).checkState() == C.Qt.Checked}


def title(row):
    return f"{row['part_number']}    {row['part_name']}    /    {row['label']}"


def state(c, row):
    return c.status(row["id"]).replace("_", " ").capitalize()


def date_field(day=None):
    field = W.QDateEdit(day or C.QDate.currentDate())
    field.setCalendarPopup(True)
    field.setDisplayFormat("MMM d, yyyy")
    field.setMinimumHeight(32)
    return field


class Form(W.QDialog):
    def __init__(self, controller, name, subtitle, width=840, height=545):
        super().__init__(controller.window)
        self.ctrl = controller
        self.library = controller.library
        self.c = self.library.catalog
        self.setWindowTitle(name)
        self.setObjectName("Croft" + name.title().replace(" ", ""))
        self.resize(width, height)
        self.body = W.QVBoxLayout(self)
        self.body.setContentsMargins(22, 18, 22, 17)
        self.body.setSpacing(10)
        self.body.addWidget(heading(name, 21))
        self.subtitle = hint(subtitle)
        self.body.addWidget(self.subtitle)
        self.error = W.QLabel()
        self.error.setTextFormat(C.Qt.PlainText)
        self.error.setWordWrap(True)
        self.error.setStyleSheet("color:#bd4a29")
        self.error.hide()
        self.result_data = None

    def finish(self, text, help_text=""):
        self.body.addWidget(self.error)
        self.submit = button(text, self.apply, True)
        self.body.addLayout(horizontal(hint(help_text), None, button("Cancel", self.reject), self.submit))

    def apply(self):
        try:
            self.result_data = self.commit()
        except Exception as exc:
            self.error.setText(str(exc))
            self.error.show()
            return
        self.accept()


class NewPart(Form):
    def __init__(self, controller):
        library = controller.library
        self.pending = library.pending_numbers()
        self.proposal = library.suggest_number(self.pending) if controller.prefs.GetBool("Auto", True) else None
        suggestion = self.proposal.value if self.proposal else ""
        super().__init__(controller, "New part",
                         "Leave a field blank to use the value shown in gray." if suggestion else
                         "Enter a unique part number. A blank name uses that number.", 478, 253)
        self.suggestion = suggestion
        self.subtitle.setForegroundRole(G.QPalette.WindowText)
        self.number = W.QLineEdit()
        self.name = W.QLineEdit()
        self.number.setPlaceholderText(suggestion or "Required")
        self.number.setClearButtonEnabled(True)
        self.name.setClearButtonEnabled(True)
        fields = W.QGridLayout()
        fields.setHorizontalSpacing(16)
        fields.setVerticalSpacing(5)
        fields.setColumnStretch(1, 1)
        for i, (caption, field) in enumerate((("Part number", self.number), ("Part name", self.name))):
            label = W.QLabel(caption)
            label.setBuddy(field)
            field.setMinimumHeight(33)
            fields.addWidget(label, i * 2, 0)
            fields.addWidget(field, i * 2, 1)
        self.conflict = W.QLabel()
        self.conflict.setTextFormat(C.Qt.PlainText)
        self.conflict.setWordWrap(True)
        self.conflict.setMinimumHeight(self.fontMetrics().height())
        self.conflict.setStyleSheet("color:#ff9785" if self.palette().window().color().lightness() < 128
                                    else "color:#ae3021")
        fields.addWidget(self.conflict, 1, 1)
        self.body.addLayout(fields)
        from .procurement_ui import Details
        self.procurement=Details(self,self.c)
        self.composite=hint('')
        self.body.addWidget(self.procurement)
        self.body.addWidget(self.composite)
        self.procurement.changed.connect(self.update_number)
        self.resize(550,385)
        self.body.addStretch()
        self.finish("OK")
        self.submit.setMinimumWidth(80)
        self.submit.setDefault(True)
        self.number.textChanged.connect(self.update_number)
        self.update_number()
        self.number.setFocus()

    def update_number(self):
        number = self.number.text().strip() or self.suggestion
        self.error.hide()
        self.composite.hide()
        try:
            if number:
                number=self.procurement.record().number(self.c,number)
            if self.procurement.kind.currentIndex()==3:
                self.composite.setText('PLM part number   '+number)
                self.composite.show()
            self.name.setPlaceholderText(number or "Same as part number")
            self.set_conflict(self.library.number_problem(number, self.pending) if number else "")
        except Exception as error:
            self.set_conflict(f"Could not verify the part number. {error}")

    def set_conflict(self, message):
        self.conflict.setText(message)
        self.submit.setEnabled(bool(self.number.text().strip() or self.suggestion) and not message)

    def apply(self):
        from .plm_work import PartNumberConflict
        if not self.submit.isEnabled():
            return
        self.error.hide()
        self.submit.setEnabled(False)
        try:
            self.result_data = self.library.new_part(
                self.name.text(), self.number.text().strip(), suggestion=self.proposal,
                procurement=self.procurement.record())
        except PartNumberConflict as error:
            self.set_conflict(str(error))
            self.number.setFocus()
            self.number.selectAll()
        except Exception as error:
            self.error.setText(str(error))
            self.error.show()
            self.submit.setEnabled(True)
        else:
            self.accept()


class CheckIn(Form):
    def __init__(self, controller, plan):
        super().__init__(controller, "Check in changes", "Choose the components to record together.", 910, 610)
        self.plan = plan
        self.change = W.QLineEdit()
        self.reason = W.QLineEdit()
        self.change.setPlaceholderText("Change set title")
        self.reason.setPlaceholderText("Why are you making this change?")
        form = W.QFormLayout()
        for name, widget in (("Change set title", self.change),
                             ("Reason", self.reason)):
            widget.setMinimumHeight(32)
            form.addRow(name, widget)
        self.body.addLayout(form)
        self.body.addWidget(heading("Components to check in"))
        self.table = table(["Include", "Part Number", "Component", "Draft", "Component note"], 4)
        self.table.horizontalHeader().setSectionResizeMode(2, W.QHeaderView.Interactive)
        self.table.setColumnWidth(2, 186)
        for part, snap in plan.items():
            draft = next_label(self.c.head(part))
            i = add_row(self.table, ("", snap.number, snap.name, draft, ""), part,
                        part not in plan.optional and self.library.selected(snap))
            field = W.QLineEdit()
            field.setPlaceholderText("Optional note")
            self.table.setCellWidget(i, 4, field)
        self.body.addWidget(self.table)
        self.finish("Check In", "Excluded checkouts stay open. Working files stay on disk.")
        self.table.itemChanged.connect(self.sync)
        self.sync()

    def sync(self, *args):
        picks = checked(self.table)
        self.submit.setEnabled(bool(picks))
        self.submit.setText(f"Check In ({len(picks)})")
        summary = f"{len(picks)} of {len(self.plan)} selected   /   One change set"
        if self.plan.unavailable:
            summary += "\nSkipped unsaved, conflicting or unavailable files: " + ", ".join(self.plan.unavailable)
        self.subtitle.setText(summary)
        for part, i in ((self.table.item(j, 0).data(C.Qt.UserRole), j)
                        for j in range(self.table.rowCount())):
            self.table.cellWidget(i, 4).setEnabled(part in picks)

    def commit(self):
        selection = {part: self.table.cellWidget(i, 4).text().strip()
                     for part, i in checked(self.table).items()}
        note = "\n".join(s.strip() for s in (self.change.text(), self.reason.text()) if s.strip())
        return self.library.check_in(self.plan, selection, None, note,
                                     title=self.change.text().strip(), reason=self.reason.text().strip())


class SaveDraftConflict(W.QDialog):
    """Keep the editor open on Cancel, recovery-only saves and failed check-ins."""

    def __init__(self, parent, row, assembly, reason, draft, save):
        super().__init__(parent)
        self.setObjectName("CroftSaveDraftConflict")
        self.setWindowTitle("Save current edits as next draft" if draft else "Save current edits")
        self.setMinimumWidth(640)
        layout = W.QVBoxLayout(self)
        layout.addWidget(heading(f"{row['part_number']} · {row['part_name']}", 21))
        layout.addWidget(hint(f"Open revision {row['label']}"))
        if assembly:
            layout.addWidget(hint(f"Open in {assembly['part_name']} ({assembly['part_number']})"))
        self.form = W.QWidget()
        layout.addWidget(self.form)
        fields = W.QVBoxLayout(self.form)
        fields.setContentsMargins(0, 0, 0, 0)
        fields.addWidget(hint(reason))
        self.note = W.QLineEdit()
        self.note.setAccessibleName("Change note for next draft")
        if draft:
            fields.addWidget(heading(f"{draft} will contain the edits in this tab.", 16))
            fields.addWidget(hint("The existing working copy will be backed up separately. "
                                  "Its edits won't be merged. Check-in ends this checkout."))
            self.note.setPlaceholderText("Optional change note")
            fields.addWidget(self.note)
        else:
            fields.addWidget(hint("Save a separate recovery copy and keep this tab open."))
        self.status = hint("")
        self.status.setTextInteractionFlags(C.Qt.TextSelectableByMouse)
        self.status.hide()
        layout.addWidget(self.status)
        self.location = W.QLineEdit()
        self.location.setReadOnly(True)
        self.location.setAccessibleName("Recovery location")
        self.location.hide()
        layout.addWidget(self.location)
        actions = W.QHBoxLayout()
        self.cancel = button("Cancel", self.reject)
        self.cancel.setDefault(True)
        actions.addWidget(self.cancel)
        actions.addStretch()
        self.copy = button("Save Recovery Copy…", lambda: self.run(save, False), not draft)
        actions.addWidget(self.copy)
        self.draft = None
        if draft:
            self.draft = button(f"Save as Next Draft · {draft}", lambda: self.run(save, True), True)
            actions.addWidget(self.draft)
        self.folder = button("Open Recovery Folder", self.open_folder)
        self.folder.hide()
        actions.addWidget(self.folder)
        self.committed = False
        self.finish = button("Continue Editing", self.complete, True)
        self.finish.hide()
        actions.addWidget(self.finish)
        layout.addLayout(actions)

    def complete(self):
        # A separate copy alone must never authorize a pending Close to discard edits.
        if self.committed:
            self.accept()
        else:
            self.reject()

    def open_folder(self):
        G.QDesktopServices.openUrl(C.QUrl.fromLocalFile(str(self.archive_folder)))

    def show_archive(self, path):
        self.archive_folder = path if path.is_dir() else path.parent
        self.location.setText(str(path))
        self.location.setCursorPosition(0)
        self.location.show()
        self.folder.show()

    def run(self, save, publish):
        try:
            revision, path, warning = save(publish, self.note.text().strip())
        except Exception as error:
            from . import diagnostics
            diagnostics.report(error, event="plm_draft_recovery_failed",
                               context={"action": "Save as Next Draft" if publish else "Save Recovery Copy"})
            self.status.setText(str(error))
            self.status.show()
            if getattr(error, "recovery_folder", None):
                self.show_archive(error.recovery_folder)
            if self.draft and publish:
                self.draft.setEnabled(False)
            self.adjustSize()
            return

        self.form.hide()
        self.copy.hide()
        self.cancel.hide()
        if self.draft:
            self.draft.hide()
        self.setWindowTitle("Draft saved" if revision else "Recovery copy saved")
        detail = (f"{revision} checked in. Your previous working copy is backed up here:"
                  if revision else "Recovery copy saved. The PLM checkout is unchanged.")
        self.status.setText(detail + (f"\n{warning}" if warning else ""))
        self.status.show()
        self.show_archive(path)
        self.committed = bool(revision)
        self.finish.show()
        self.finish.setDefault(True)
        self.adjustSize()


class SaveSnapshotEdit(W.QDialog):
    def __init__(self, parent, row, assembly, submit):
        super().__init__(parent)
        self.setObjectName("CroftSaveSnapshotEdit")
        self.setWindowTitle("Save changes to a read-only component")
        self.setMinimumWidth(610)
        layout = W.QVBoxLayout(self)
        layout.addWidget(heading(row["part_name"], 22))
        layout.addWidget(hint(f"{row['part_number']}  ·  {row['label']}  ·  Read-only"))
        if assembly:
            layout.addWidget(hint(f"Open in {assembly['part_name']} ({assembly['part_number']})"))
        layout.addWidget(hint("Check out this component to save the edits already open in FreeCAD."))
        layout.addWidget(hint(f"Check In creates a new draft revision for {row['part_name']}."))
        self.note = W.QLineEdit()
        self.note.setAccessibleName("Change note for check-in")
        self.note.setPlaceholderText("Optional")
        layout.addWidget(W.QLabel("Change note for check-in"))
        layout.addWidget(self.note)
        self.error = hint("")
        self.error.hide()
        layout.addWidget(self.error)
        actions = W.QHBoxLayout()
        actions.addWidget(button("Cancel", self.reject))
        actions.addStretch()
        actions.addWidget(button("Check Out, Save && Check In", lambda: self.save(submit, True)))
        actions.addWidget(button("Check Out && Save", lambda: self.save(submit, False), True))
        layout.addLayout(actions)

    def save(self, submit, check_in):
        self.error.hide()
        try:
            submit(check_in, self.note.text().strip())
        except Exception as error:
            from . import diagnostics
            diagnostics.report(error, event="plm_save_snapshot_failed",
                               context={"action": "Check In" if check_in else "Check Out and Save"})
            self.error.setText(str(error))
            self.error.show()
        else:
            self.accept()


class Release(Form):
    def __init__(self, controller, drafts, focus=None):
        super().__init__(controller, "Release revisions", "Freeze the exact checked-in snapshots.", 1010, 704)
        from .plm_catalog import ProjectWorkspace

        from . import procurement
        self.buying=procurement.read(self.c)
        self.procurementBox=W.QComboBox()
        self.procurementBox.addItems(['All procurement',*procurement.TYPES])
        self.table = table(["Include", "Number", "Component", "Draft", "Release as", "Type","Procurement"], 2)
        by_id = {r["id"]: r for r in drafts}
        initial = {focus} if focus in by_id else set()
        if focus in by_id:
            initial.update(set(self.c.bom(focus, recursive=True)) & by_id.keys())
        elif focus is None and len(drafts) == 1:
            initial = set(by_id)
        workspace = ProjectWorkspace(self.c)
        self.projects = {}
        for project in workspace.projects():
            root = project["root_id"]
            if not root or project["archived"] or workspace.item(root)["kind"] != "Assembly":
                continue
            try:
                members = workspace.latest_structure(root)
            except ValueError as error:
                # A conflicting project must not prevent releases elsewhere.
                from . import diagnostics
                diagnostics.report(error, event="plm_project_filter_failed", operation="Release")
                continue
            self.projects[project["name"]] = {row["part_id"] for row in members.values()}
        self.filters = []
        for r in drafts:
            key = r["id"]
            kind = procurement.component_type(self.c,key,self.buying)
            search = " ".join((r["part_number"], r["part_name"], self.c.change_number(r["change_id"])))
            self.filters.append((r["part_id"], kind, search.casefold()))
            add_row(self.table, ("", r["part_number"], r["part_name"], r["label"],
                                 label(r["version"] + 1), "Component", self.buying.get(r["part_id"],procurement.Record()).kind),
                    key, key in initial)
        self.findDraft = W.QLineEdit()
        self.findDraft.setPlaceholderText("Search by part number, name or change set")
        self.findDraft.setClearButtonEnabled(True)
        self.findDraft.setTextMargins(6,0,6,0)
        self.projectBox = W.QComboBox()
        self.projectBox.addItems(["All drafts", *sorted(self.projects)])
        self.projectBox.setMinimumWidth(222)
        self.typeBox = W.QComboBox()
        self.typeBox.addItem("Any structure")
        self.typeBox.addItem("Without subcomponents", "Part")
        self.typeBox.addItem("With subcomponents", "Assembly")
        self.typeBox.setMinimumWidth(135)
        self.resetFilters = button("Reset Filters", self.reset_filters)
        self.resetFilters.setMinimumWidth(105)
        for field in (self.findDraft, self.projectBox, self.typeBox, self.procurementBox, self.resetFilters):
            field.setMinimumHeight(34)
        filters = horizontal(self.findDraft, self.projectBox, self.typeBox, self.procurementBox, self.resetFilters)
        filters.setStretch(0,1)
        self.body.addLayout(filters)
        self.selectShown = button("Select All", lambda: self.select_rows(True))
        self.selectShown.setMinimumWidth(136)
        self.clearSelection = button("Clear Selection", lambda: self.select_rows(False))
        self.clearSelection.setMinimumWidth(122)
        self.stats = heading("", 14)
        self.stats.setWordWrap(False)
        self.review = button("Show Selected", lambda: self.reset_filters(True))
        self.review.setMinimumWidth(118)
        self.body.addLayout(horizontal(self.selectShown, self.clearSelection, None, self.stats, self.review))
        self.body.addWidget(self.table)
        self.start = date_field()
        self.end = date_field(C.QDate.currentDate().addDays(1))
        self.end.setEnabled(False)
        self.limited = W.QCheckBox("Effective until")
        self.limited.toggled.connect(self.end.setEnabled)
        self.body.addLayout(horizontal(W.QLabel("Effective from"), self.start, None, self.limited, self.end))
        self.note = W.QLineEdit()
        self.note.setMinimumHeight(34)
        self.body.addWidget(heading("Release note", 14))
        self.body.addWidget(self.note)
        self.summary = heading("", 14)
        self.summary.setMinimumHeight(42)
        self.body.addWidget(self.summary)
        self.finish("Release", "The end date is exclusive. Further edits require a new draft.")
        self.start.dateChanged.connect(self.sync)
        self.end.dateChanged.connect(self.sync)
        self.limited.toggled.connect(self.sync)
        self.selected_only = False
        self.findDraft.textChanged.connect(self.filter_changed)
        self.projectBox.currentIndexChanged.connect(self.filter_changed)
        self.typeBox.currentIndexChanged.connect(self.filter_changed)
        self.procurementBox.currentIndexChanged.connect(self.filter_changed)
        self.table.itemChanged.connect(self.sync)
        self.sync()

    def filter_changed(self, *args):
        self.selected_only = False
        self.sync()

    def reset_filters(self, review=False):
        with (C.QSignalBlocker(self.findDraft), C.QSignalBlocker(self.projectBox),
              C.QSignalBlocker(self.typeBox), C.QSignalBlocker(self.procurementBox)):
            self.findDraft.clear()
            self.projectBox.setCurrentIndex(0)
            self.typeBox.setCurrentIndex(0)
            self.procurementBox.setCurrentIndex(0)
        self.selected_only = review
        self.sync()

    def select_rows(self, include):
        with C.QSignalBlocker(self.table):
            for i in range(self.table.rowCount()):
                if not include or not self.table.isRowHidden(i):
                    self.table.item(i, 0).setCheckState(C.Qt.Checked if include else C.Qt.Unchecked)
        self.sync()

    def update_rows(self, picks):
        if not picks:
            self.selected_only = False
        query = self.findDraft.text().casefold().split()
        project = self.projects[self.projectBox.currentText()] if self.projectBox.currentIndex() else None
        kind = self.typeBox.currentData()
        selected = set(picks.values())
        shown = set()
        for i, (part, category, search) in enumerate(self.filters):
            visible = (i in selected if self.selected_only else
                       (project is None or part in project) and (not kind or kind == category)
                       and (not self.procurementBox.currentIndex() or self.table.item(i,6).text()==self.procurementBox.currentText())
                       and all(term in search for term in query))
            self.table.setRowHidden(i, not visible)
            if visible:
                shown.add(i)
        hidden = len(selected - shown)
        filtered = bool(self.selected_only or query or project is not None or kind or self.procurementBox.currentIndex())
        total = len(self.filters)
        count = f"{len(shown)} of {total} shown" if filtered else f"{total} in work"
        self.stats.setText(f"{count}    ·    {len(selected)} selected" +
                           (f"    ·    {hidden} hidden" if hidden else ""))
        warning = "#ffbf69" if self.palette().window().color().lightness() < 128 else "#995312"
        self.stats.setStyleSheet("color:" + warning if hidden else "")
        self.resetFilters.setEnabled(filtered)
        self.selectShown.setText("Select All Shown" if filtered else "Select All")
        self.selectShown.setEnabled(bool(shown - selected))
        self.clearSelection.setEnabled(bool(selected))
        self.review.setEnabled(bool(selected) and not self.selected_only)
        return hidden

    def dates(self):
        return dict(on=self.start.date().toPython(),
                    until=self.end.date().toPython() if self.limited.isChecked() else None)

    def sync(self, *args):
        picks = checked(self.table)
        self.submit.setEnabled(False)
        self.submit.setText(f"Release ({len(picks)})")
        self.error.clear()
        self.error.hide()
        self.subtitle.setText("Freeze the exact checked-in snapshots.")
        self.summary.setToolTip("")
        dark = self.palette().window().color().lightness() < 128
        self.summary.setStyleSheet("color:#ffbf69" if dark else "color:#aa5914")
        if self.update_rows(picks):
            self.summary.setText("Some selected revisions are hidden. Use Show Selected to review them before release.")
            return
        if not picks:
            self.summary.setText("Select checked-in drafts to release.")
            return
        try:
            plan = self.c.release_plan(picks, **self.dates())
        except ValueError as exc:
            self.summary.setText("")
            self.error.setText(str(exc))
            self.error.show()
            return

        changes = {p["draft"]["change_id"] for p in plan.values()}
        if len(changes) == 1:
            draft = next(iter(plan.values()))["draft"]
            self.subtitle.setText(self.c.change_number(draft["change_id"]) + "    /    " +
                                  (draft["change_note"].split("\n")[0] or "Checked-in snapshots"))
        else:
            self.subtitle.setText(f"{len(changes)} change sets selected")
        retiring = []
        for item in plan.values():
            prior = item["previous"]
            if prior and (not prior["ended_on"] or prior["ended_on"] > item["start"]):
                retiring.append(prior["part_number"] + " " + prior["label"])
        self.summary.setToolTip("\n".join(retiring))
        if retiring:
            names = ", ".join(retiring[:2])
            if len(retiring) > 2:
                names += f" and {len(retiring) - 2} more"
            self.summary.setText(f"On {self.start.date().toString('yyyy-MM-dd')}, this replaces {names}.")
        else:
            self.summary.setStyleSheet("color:#68daba" if dark else "color:#168264")
            self.summary.setText("All dependencies resolved")
        self.submit.setEnabled(True)

    def commit(self):
        picks = checked(self.table)
        if any(self.table.isRowHidden(i) for i in picks.values()):
            raise ValueError("Review all selected revisions before release.")
        return self.library.release(list(picks), **self.dates(), note=self.note.text().strip())


class Revise(Form):
    def __init__(self, controller, row, parent=None):
        super().__init__(controller, "Revise component", title(row), 540, 490)
        self.row, self.parent_revision = row, parent
        self.body.addWidget(heading("Choose where to use the new draft."))
        self.assembly = W.QRadioButton("Revise in this assembly")
        self.independent = W.QRadioButton("Revise this component independently")
        self.copy = W.QRadioButton("Create an independent part")
        self.assembly.setEnabled(bool(parent))
        if parent:
            self.assembly.setText("Revise in " + parent["part_name"] + " " + parent["label"])
        for control in (self.assembly, self.independent, self.copy):
            self.body.addWidget(control)
            control.toggled.connect(self.sync)
        self.body.addWidget(heading("Revisions to create"))
        self.table = table(["Number", "Component", "Current", "Next draft"])
        self.body.addWidget(self.table)
        self.finish("Create working copy", "Check In records the new drafts. Other assemblies keep their pins.")
        (self.assembly if parent else self.independent).setChecked(True)

    def sync(self, *args):
        if not hasattr(self, "table"):
            return
        self.table.setRowCount(0)
        rows = [self.row]
        if self.assembly.isChecked():
            parent = self.parent_revision
            rows = [parent]
            for child in self.c.bom(parent["id"], recursive=True):
                if child == self.row["id"] or self.row["id"] in self.c.bom(child, recursive=True):
                    rows.append(self.c.revision(child))
        for r in rows:
            text = "New identity" if self.copy.isChecked() else next_label(self.c.head(r["part_id"]))
            add_row(self.table, (r["part_number"], r["part_name"], r["label"], text))
        self.submit.setText("Duplicate…" if self.copy.isChecked() else "Check Out and Edit")

    def commit(self):
        if self.copy.isChecked():
            return "duplicate", self.row["id"], None
        if self.assembly.isChecked():
            return "checkout", self.parent_revision["id"], self.row["part_id"]
        return "checkout", self.row["id"], None



class Compare(Form):
    def __init__(self, ctrl, row, *, snapshots=None):
        super().__init__(ctrl, "Compare revisions", title(row), 945, 625)
        self.snapshots = snapshots
        self.last_pair = None
        self.left, self.right = W.QComboBox(), W.QComboBox()
        self.only = W.QCheckBox("Show changes only")
        history = self.c.history(row["part_id"])
        if len(history) < 2:
            raise ValueError("Check in another revision to compare.")
        for field in (self.left, self.right):
            for r in history:
                day = r["effective_from"] or r["recorded_at"][:10]
                field.addItem(f"{r['label']}    /    {state(self.c, r)}    /    {day}", r["id"])
            field.setMinimumHeight(34)
        # Comparing a release to its own promoted draft hides the design change.
        index = self.right.findData(row["id"])
        previous = [i for i, r in enumerate(history[:index]) if not r["draft"]]
        following = [i for i, r in enumerate(history) if i > index and not r["draft"]]
        if not row["draft"] and previous:
            a, b = previous[-1], index
        elif not row["draft"] and following:
            a, b = index, following[0]
        else:
            a, b = max(0, index - 1), max(1, index)
        self.left.setCurrentIndex(a)
        self.right.setCurrentIndex(b)
        self.body.addLayout(horizontal(self.left, W.QLabel("  to  "), self.right, None, self.only))
        if snapshots:
            self.resize(1000, 780)
            self.previews = []
            images = W.QHBoxLayout()
            for label in ("From revision", "To revision"):
                panel = W.QVBoxLayout()
                panel.addWidget(heading(label, 13))
                preview = hint("")
                preview.setMinimumHeight(150)
                preview.setAlignment(C.Qt.AlignCenter)
                panel.addWidget(preview)
                self.previews.append(preview)
                images.addLayout(panel, 1)
            self.body.addLayout(images)
        self.assembly = any(self.c.bom(r["id"]) for r in history)
        if self.assembly:
            self.table = table(["Number", "Component", "Qty", "Before", "After", "Difference"])
            self.table.horizontalHeader().setMinimumSectionSize(78)
        else:
            self.table = table(["Property", "Before", "After"])
            self.table.horizontalHeader().setSectionResizeMode(2, W.QHeaderView.Stretch)
        self.body.addWidget(self.table)
        self.change = hint("")
        notes = W.QScrollArea()
        notes.setWidgetResizable(True)
        notes.setMaximumHeight(110)
        notes.setWidget(self.change)
        self.body.addWidget(notes)
        self.first = button("Open left", lambda: self.open_side(self.left))
        self.second = button("Open right", lambda: self.open_side(self.right), True)
        self.body.addLayout(horizontal(hint("Each revision opens with its saved components."),
                                       None, button("Close", self.reject), self.first, self.second))
        self.left.currentIndexChanged.connect(self.sync)
        self.right.currentIndexChanged.connect(self.sync)
        self.only.toggled.connect(self.sync)
        self.sync()

    def open_side(self, field):
        self.result_data = field.currentData()
        self.accept()

    def sync(self, *args):
        a, b = self.left.currentData(), self.right.currentData()
        left, right = self.c.revision(a), self.c.revision(b)
        delta = self.c.compare(a, b)
        if self.snapshots and (a, b) != self.last_pair:
            self.last_pair = (a, b)
            for preview, image in zip(self.previews, self.snapshots(a, b)):
                preview.clear()
                if isinstance(image, G.QPixmap):
                    preview.setToolTip("")
                    preview.setPixmap(image.scaled(374, 215, C.Qt.KeepAspectRatio, C.Qt.SmoothTransformation))
                else:
                    preview.setText("Snapshot unavailable")
                    preview.setToolTip(image or "")
        self.first.setText("Open " + left["label"])
        self.second.setText("Open " + right["label"])
        self.table.setRowCount(0)
        fields = ("part_number", "part_name", "filename", "sha256", "effective_from", "ended_on",
                  "change_note", "note")
        details = []
        for field in fields:
            if self.only.isChecked() and left[field] == right[field]:
                continue
            name = field.replace("_", " ").capitalize()
            values = [r[field] or "—" for r in (left, right)]
            details.append(f"{name}    {values[0]} → {values[1]}")
            if not self.assembly:
                add_row(self.table, [name] + values)
        events = self.c.changes(left["part_id"])
        groups = list(dict.fromkeys(e["id"] for e in events))
        bounds = [groups.index(r["change_id"]) for r in (left, right) if r["change_id"] in groups]
        interval = set(groups[min(bounds) + 1:max(bounds) + 1]) if len(bounds) == 2 else set()
        notes = {}
        for event in events:
            if event["id"] in interval:
                label = event["number"] + " · " + (event["title"] or event["action"].replace("_", " "))
                group = notes.setdefault(event["id"], [label])
                for note in (event["reason"], event["part_note"]):
                    if note and note not in group:
                        group.append(note)
        self.change.setText("\n\n".join("\n".join(group) for group in notes.values()) or
                            "No recorded changes between the selected revisions.")
        summary = ["Root file changed" if "sha256" in delta["fields"] else "Same root file"]
        if self.assembly:
            self.table.horizontalHeaderItem(3).setText(left["label"])
            self.table.horizontalHeaderItem(4).setText(right["label"])
            items = delta["components"]
            changed = sum(bool(item["changes"]) for item in items)
            summary.extend([f"{changed} changed", f"{len(items) - changed} unchanged",
                            f"Direct links changed   {len(delta['placements'])}"])
            for item in items:
                if item["changes"] or not self.only.isChecked():
                    self.component(item)
            def describe(link):
                return title(self.c.revision(link[1])) + "   /   " + link[0] if link else "—"

            for i, (old, new) in enumerate(delta["placements"].values(), 1):
                details.append(f"Link {i}    {describe(old)} → {describe(new)}")
        self.subtitle.setText(f"{right['part_number']}    /    {right['part_name']}    /    " +
                              "    ·    ".join(summary))
        self.subtitle.setToolTip("\n".join(details))
        self.change.setToolTip("\n".join(details))

    def component(self, item):
        before, after = item["before"], item["after"]
        a, b = (entry["revision"] if entry else {} for entry in (before, after))

        def transition(x, y):
            return str(x or y) if not x or not y or x == y else f"{x} → {y}"

        number = transition(a.get("part_number"), b.get("part_number"))
        name = transition(a.get("part_name"), b.get("part_name"))
        qty = transition(before and before["quantity"], after and after["quantity"])
        changes = ", ".join(item["changes"]).capitalize() or "Unchanged"
        i = add_row(self.table, (number, name, qty, a.get("label", "—"), b.get("label", "—"), changes))
        if item["changes"]:
            cell = self.table.item(i, 5)
            font = cell.font()
            font.setBold(True)
            cell.setFont(font)
        for column, row in ((3, a), (4, b)):
            if row:
                notes = (title(row), self.c.change_number(row["change_id"]), row["change_note"], row["note"])
                self.table.item(i, column).setToolTip("\n".join(t for t in notes if t))


class Changes(Form):
    def __init__(self, ctrl, row=None):
        super().__init__(ctrl, "Change history" if row else "Change sets",
                         title(row) if row else "Select a change to review its components and notes.", 940, 630)
        self.events = {}
        self.groups = table(["Recorded (UTC)", "Change set", "Components"])
        self.parts = table(["Number", "Component", "Revision", "Action", "Component note"], 4)
        self.parts.horizontalHeader().setSectionResizeMode(1, W.QHeaderView.Stretch)
        for event in self.c.changes(row["part_id"] if row else None):
            self.events.setdefault(event["id"], []).append(event)
        for key, entries in reversed(self.events.items()):
            first = next((e for e in entries if e["action"] == "released"), entries[0])
            components = {e["part_id"] for e in entries}
            add_row(self.groups, (first["recorded_at"][:19].replace("T", " "),
                                  first["number"] + "    " + (first["note"].replace("\n", "  /  ")
                                                              or first["action"].replace("_", " ").capitalize()),
                                  len(components)), key)
        self.body.addWidget(self.groups)
        self.body.addWidget(self.parts)
        self.groups.itemSelectionChanged.connect(self.sync)
        self.groups.selectRow(0)
        self.finish("View revision")
        self.submit.setEnabled(bool(self.events))
        self.parts.cellDoubleClicked.connect(lambda *args: self.apply())

    def sync(self):
        self.parts.setRowCount(0)
        for e in self.events.get(selected(self.groups), []):
            r = self.c.revision(e["revision_id"])
            add_row(self.parts, (r["part_number"], r["part_name"], r["label"],
                                 e["action"].replace("_", " ").capitalize(), e["part_note"]), r["id"])
        self.parts.selectRow(0)

    def commit(self):
        return selected(self.parts)
