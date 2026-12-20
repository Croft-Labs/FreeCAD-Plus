# SPDX-License-Identifier: LGPL-2.1-or-later
"""Parts-tab indexes. Collections never create imports, occurrences or assembly rows."""

from pathlib import Path

import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore, QtGui, QtWidgets

from . import (collection_links, collection_store as store, document, editing, external,
               file_actions, file_contract as contract, hierarchy, independent_files,
               legacy_split, part_identity, single_tab, split_storage)


def _owner_key(doc):
    return Path(doc.FileName).resolve(), split_storage._identity(doc.getObject("File"))


def _session_member(path, expected):
    ref = contract.Reference(path.name, expected)
    try:
        group = store.read(path)
        if group.identity != expected:
            raise ValueError("Collection identity changed")
        return store.Member(ref, path, children=store.resolve(group))
    except (ValueError, OSError, RuntimeError) as error:
        return store.Member(ref, path, str(error))


def _index(doc, state):
    """Cache only the optional index, never native objects. Edits recheck the route."""
    root = doc.getObject("File") if doc else None
    key = (doc.FileName, getattr(root, "PlusCollections", "[]")) if single_tab._split(root) else None
    if state.get("index_key") != key or "index" not in state:
        result = collection_links.attached(doc) if key else collection_links.Attachments(())
        members = list(result.members)
        paths = {member.path for member in members}
        for path, expected in state.get("browsing", {}).items():
            if path not in paths:
                members.append(_session_member(path, expected))
        state.update(index_key=key, index=collection_links.Attachments(tuple(members), result.error))
    return state["index"]


def project(root, groups):
    from .panel import Row, identity

    parts = external.available_definitions(root) if single_tab._split(root) else []
    physical = {_owner_key(part.Document): part for part in parts}
    loaded = {Path(doc.FileName).resolve(): doc for doc in App.listDocuments().values()
              if doc.FileName and not doc.Restoring and single_tab._split(doc.getObject("File"))}
    grouped = set()
    errors = []

    def visit(member, route):
        chain = (*route, member)
        key = ("catalog", tuple((step.path, step.reference) for step in chain))
        if member.error:
            errors.append(member.error)
        if isinstance(member.reference.target, contract.CollectionIdentity):
            return Row(key, "collection", "Unavailable" if member.error else "", (),
                       children=tuple(visit(child, chain) for child in member.children),
                       number=member.path.stem, catalog=chain)
        if member.error:
            return Row(key, "offline", "Unavailable", (), number=member.path.stem, catalog=chain)
        part = physical.get(member.binding)
        if part is not None:
            grouped.add(part)
            return Row(key, "model", part_identity.name(part), identity(part), catalog=chain)
        number, name = member.display or ("", member.path.stem)
        ref = ()
        owner = loaded.get(member.path)
        if owner and _owner_key(owner) == member.binding:
            part = owner.getObject("File").Definitions[0]
            ref = identity(part)
            number, name = part_identity.number(part), part_identity.name(part)
        return Row(key, "member", name, ref, number=number, catalog=chain)

    folders = tuple(visit(member, ()) for member in groups)
    plain = tuple(Row(("model", (), identity(part)), "model", part_identity.name(part),
                      identity(part)) for part in parts if part not in grouped)
    return plain + folders, errors


def configure_item(tree, item, row):
    """Virtual folders and lazy members have no Qt document-object proxy."""
    member = row.catalog[-1]
    folder = row.kind == "collection"
    item.setText(1, row.number)
    item.setIcon(1, QtGui.QIcon(":/icons/folder.svg") if folder else QtGui.QIcon())
    if not folder and not member.error:
        item.setIcon(0, QtGui.QIcon(":/icons/Geofeaturegroup.svg"))
    for column in (0, 1):
        item.setToolTip(column, member.error or str(member.path))
    item.setFlags(QtCore.Qt.ItemIsEnabled | QtCore.Qt.ItemIsSelectable)


def _visible(doc):
    gui = Gui.getDocument(doc.Name)
    App.setActiveDocument(doc.Name)
    if not gui.mdiViewsOfType("Gui::View3DInventor"):
        gui.createView("Gui::View3DInventor")
        editing.initialize_document(doc)
        gui.activeView().fitAll()


class Files:
    def __init__(self, panel, layout):
        self.panel = panel
        self.empty = {}
        bar = QtWidgets.QWidget(panel)
        row = QtWidgets.QHBoxLayout(bar)
        row.setContentsMargins(4, 2, 4, 2)
        self.button = button = QtWidgets.QToolButton()
        button.setText("Files && collections")
        button.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        button.setIcon(QtGui.QIcon(":/icons/folder.svg"))
        button.setPopupMode(QtWidgets.QToolButton.InstantPopup)
        self.menu = QtWidgets.QMenu(button)
        self.menu.aboutToShow.connect(self.populate)
        button.setMenu(self.menu)
        row.addWidget(button)
        row.addStretch()
        self.notice = QtWidgets.QLabel()
        self.notice.setStyleSheet("color:#905100;")
        row.addWidget(self.notice)
        layout.addWidget(bar)
        panel.tabs.currentChanged.connect(lambda index: bar.setVisible(index == 0))

    def state(self):
        return self.panel._state(self.panel._binding) if self.panel._binding else self.empty

    def host(self):
        doc = self.panel._binding[0] if self.panel._binding else None
        return doc if doc and single_tab._split(doc.getObject("File")) else None

    def rows(self, existing):
        doc = self.host()
        index = _index(doc, self.state())
        if not index.members:
            self.notice.setText("1 unavailable" if index.error else "")
            self.notice.setToolTip(index.error)
            return existing
        projected, errors = project(doc.getObject("File") if doc else None, index.members)
        if index.error:
            errors.insert(0, index.error)
        self.notice.setText(f"{len(errors)} unavailable" if errors else "")
        self.notice.setToolTip("\n".join(errors))
        return projected if doc else existing + projected

    def refresh(self):
        for state in [self.empty, *(state for _, state in self.panel._states)]:
            state.pop("index", None)
        self.panel.refresh()

    def guard(self, binding):
        if self.panel._closed or self.panel._current() != binding or self.panel._binding != binding:
            raise ValueError("The active file changed. Reopen the menu.")
        if Gui.Control.activeDialog() or App.getActiveTransaction():
            raise ValueError("Finish the current operation first.")

    def invoke(self, binding, operation):
        try:
            self.guard(binding)
            operation()
        except Exception as error:
            QtWidgets.QMessageBox.warning(self.panel, "Files & collections", str(error))

    def populate(self):
        menu = self.menu
        menu.clear()
        binding = self.panel._binding
        doc = self.host()
        saved = bool(doc and doc.FileName)
        def add(text, callback, enabled=True):
            action = menu.addAction(text)
            action.setEnabled(enabled)
            action.triggered.connect(lambda: self.invoke(binding, callback))

        add("New independent part…", lambda: self.new(False))
        add("Open part or collection…", self.open_dialog)
        add("Add existing part…", self.place, saved)
        add("Create child part…", lambda: self.new(True), saved)
        menu.addSeparator()
        add("New collection…", self.new_group)
        add("Attach collection…", self.attach, saved)
        add("Refresh collections", self.refresh)
        menu.addSeparator()
        add("Convert legacy files…", self.convert)

    def choose(self, title, extension="", *, new=False, multiple=False):
        binding = self.panel._binding
        host = self.host()
        directory = str(Path(host.FileName).parent) if host and host.FileName else ""
        pattern = "FreeCAD Plus (" + ("*" + extension if extension else "*.cadprt *.cadassy *.cadcol") + ")"
        dialog = QtWidgets.QFileDialog
        if multiple:
            paths, _ = dialog.getOpenFileNames(self.panel, title, directory, pattern)
            self.guard(binding)
            return [Path(filename) for filename in paths]
        if new:
            # These services publish exclusively. Avoid offering to overwrite.
            filename, _ = dialog.getSaveFileName(self.panel, title, directory, pattern,
                                                 options=dialog.DontConfirmOverwrite)
        else:
            filename, _ = dialog.getOpenFileName(self.panel, title, directory, pattern)
        self.guard(binding)
        if not filename:
            return None
        path = Path(filename)
        return path.with_suffix(extension) if new and not path.suffix else path

    def new(self, child):
        path = self.choose("Create child part" if child else "New independent part", ".cadprt", new=True)
        if not path:
            return
        if child:
            doc = self.host()
            file_actions.create_linked_file(doc, path, owner=document.validate(doc).Definitions[0])
        else:
            _visible(file_actions.create_part(path))
        self.refresh()

    def copy(self, row):
        _, part = self.panel._checked(row)
        path = self.choose("Copy independent part", ".cadprt", new=True)
        if path:
            self.panel._checked(row)
            self.open(independent_files.copy_part(part.Document, path))

    def place(self):
        paths = self.choose("Add existing part", ".cadprt", multiple=True)
        if not paths:
            return
        owner = document.validate(self.host()).Definitions[0]
        parts = []
        before = set(App.listDocuments())
        try:
            for path in paths:
                doc = document.open_document(path, hidden=True)
                split_storage._identity(document.validate(doc))
                parts.append(doc.File.Definitions[0])
            hierarchy.add_children(owner, parts)
        except Exception:
            for name in reversed(list(App.listDocuments())):
                if name not in before:
                    single_tab.release_hidden(App.listDocuments().get(name))
            raise
        self.refresh()

    def open_dialog(self):
        path = self.choose("Open part or collection")
        if path:
            self.open(path)

    def open(self, path):
        result = independent_files.open_file(path)
        if isinstance(result, store.Collection):
            # A session folder can be browsed with no document and never
            # implicitly modifies the currently active file.
            self.state().setdefault("browsing", {})[result.path] = result.identity
        else:
            _visible(result)
        self.refresh()

    def new_group(self):
        path = self.choose("New collection", ".cadcol", new=True)
        if path:
            self.open(store.create(path).path)

    def attach(self):
        path = self.choose("Attach collection", ".cadcol")
        if not path:
            return
        doc = self.host()
        attached = collection_links.attached(doc)
        if attached.error:
            raise ValueError(attached.error)
        collection_links.set_attachments(doc, [*(m.reference for m in attached.members), path])
        self.state().get("browsing", {}).pop(path.resolve(), None)
        self.refresh()

    def convert(self):
        paths = self.choose("Convert closed legacy files", ".cadprt", multiple=True)
        if not paths:
            return
        binding = self.panel._binding
        parent = QtWidgets.QFileDialog.getExistingDirectory(self.panel, "Parent folder for converted copies")
        if not parent:
            return
        name, ok = QtWidgets.QInputDialog.getText(self.panel, "Convert legacy files",
                                                   "New folder for copies", text="Converted")
        if not ok:
            return
        if not name.strip() or name in (".", "..") or Path(name).name != name or ":" in name:
            raise ValueError("Choose a new folder name.")
        self.guard(binding)
        report = legacy_split.convert(paths, Path(parent) / name)
        QtWidgets.QMessageBox.information(self.panel, "Converted copies", f"Conversion map saved in {report}")
        self.refresh()

    def current_group(self, chain):
        """Recheck identity, attachment and each intermediate path after a dialog."""
        first = chain[0]
        doc = self.host()
        if self.state().get("browsing", {}).get(first.path) != first.reference.target:
            if not doc or not any(m.binding == first.binding and m.reference == first.reference
                                  for m in collection_links.attached(doc).members if m.binding):
                raise ValueError("Collection changed. Refresh collections.")
        group = store.read(first.path)
        if group.identity != first.reference.target:
            raise ValueError("Collection identity changed. Refresh collections.")
        if len(chain) > 1:
            group = independent_files.open_member(group, [m.reference for m in chain[1:]])
            if group.path != chain[-1].path:
                raise ValueError("Collection path changed. Refresh collections.")
        return group

    def edit(self, row):
        if row.catalog[-1].error:
            raise ValueError(row.catalog[-1].error)
        if row.kind == "collection":
            return
        binding = self.panel._binding
        self.guard(binding)
        member = row.catalog[-1]
        group = self.current_group(row.catalog[:-1])
        doc = self.host()
        before = set(App.listDocuments())
        owner = independent_files.open_member(group, [member.reference])
        if _owner_key(owner) != member.binding:
            raise ValueError("Part changed. Refresh collections.")
        if doc is None:
            # Bind a standalone collection to the first explicitly edited owner.
            browsing = self.state().get("browsing", {})
            _visible(owner)
            self.panel.refresh()
            self.state().setdefault("browsing", {}).update(browsing)
            self.state().pop("index", None)
            if binding is None:
                self.empty = {}
        else:
            self.guard(binding)
            single_tab.track_member(doc, owner, owner.Name not in before)
            part = document.validate(owner).Definitions[0]
            if part in external.available_definitions(document.validate(doc)):
                raise ValueError("Part placement changed. Refresh collections.")
            editing.edit_unused(doc, part, detached=True, catalog=member.binding)
            binding[1].fitAll()
        self.panel.refresh()
        if self.panel._binding:
            self.panel._select_context(self.panel._binding[0])

    def folder_menu(self, tree, point, row):
        binding = self.panel._binding
        menu = QtWidgets.QMenu(tree)
        member = row.catalog[-1]
        enabled = not member.error
        choices = {}
        def add(text, op, allowed=True):
            action = menu.addAction(text)
            action.setEnabled(allowed)
            choices[action] = op
        if row.kind == "member":
            add("Edit", "edit")
            add("Edit Part Number…", "number")
            add("Rename", "rename")
        if row.kind == "collection":
            add("Add members…", "add", enabled)
            add("Remove member…", "remove", bool(member.children))
            add("Relink member…", "relink", bool(member.children))
            menu.addSeparator()
            add("Relink collection…", "locate")
            add("Detach collection", "detach")
        else:
            add("Remove member…", "remove")
            add("Relink member…", "relink")
        try:
            chosen = menu.exec(tree.viewport().mapToGlobal(point))
            if chosen in choices:
                self.invoke(binding, lambda: self.action(row, choices[chosen]))
        finally:
            menu.deleteLater()

    def action(self, row, op):
        if op in ("edit", "number", "rename"):
            self.edit(row)
            if op != "edit":
                part, _ = editing.context_path(self.host())
                from .panel import Row, identity
                self.panel.rename_row(Row((), "history_component", "", identity(part)),
                                      renumber=op == "number")
            return
        chain = row.catalog
        selected = chain[-1]
        binding = self.panel._binding
        if op in ("locate", "detach") and len(chain) == 1:
            path = self.choose("Relink collection", ".cadcol") if op == "locate" else None
            if op == "locate" and not path:
                return
            browsing = self.state().get("browsing", {})
            doc = self.host()
            if selected.path in browsing:
                if path:
                    group = store.read(path)
                    if group.identity != selected.reference.target:
                        raise ValueError("Collection identity mismatch")
                del browsing[selected.path]
                if path:
                    browsing[group.path] = group.identity
            else:
                refs = [m.reference for m in collection_links.attached(doc).members]
                if selected.reference not in refs:
                    raise ValueError("Attachment changed. Refresh collections.")
                if path:
                    collection_links.relink_attachment(doc, selected.reference, path)
                else:
                    collection_links.set_attachments(doc, [r for r in refs if r != selected.reference])
        elif op == "add":
            group = self.current_group(chain)
            paths = self.choose("Add members", multiple=True)
            if not paths:
                return
            self.current_group(chain)
            store.save_members(group, [*group.members, *paths])
        else:
            if row.kind == "collection" and op in ("remove", "relink"):
                paths = [m.reference.path for m in selected.children]
                name, ok = QtWidgets.QInputDialog.getItem(self.panel, "Choose member",
                                                           "Member", paths, 0, False)
                if not ok:
                    return
                self.guard(binding)
                selected = selected.children[paths.index(name)]
            else:
                chain = chain[:-1]
            group = self.current_group(chain)
            if selected.reference not in group.members:
                raise ValueError("Membership changed. Refresh collections.")
            if op in ("relink", "locate"):
                path = self.choose("Relink member", selected.path.suffix.lower())
                if not path:
                    return
                self.current_group(chain)
                store.relink_member(group, selected.reference, path)
            else:
                if QtWidgets.QMessageBox.question(self.panel, "Remove member",
                        f"Remove {selected.reference.path} from {group.path.name}? "
                        "The file and any assembly placements will be kept.") != QtWidgets.QMessageBox.Yes:
                    return
                self.guard(binding)
                self.current_group(chain)
                store.save_members(group, [r for r in group.members if r != selected.reference])
        self.refresh()
