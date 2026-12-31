# SPDX-License-Identifier: LGPL-2.1-or-later
"""Single FreeCAD session for an explicitly selected Croft PLM workspace."""
from pathlib import Path
from stat import S_IREAD
from tempfile import TemporaryDirectory

import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore as C, QtWidgets as W

from . import document, editing, isolation, panel, plm_ui, plm_work
from .plm_browser import Browser
from .plm_dialogs import Changes, CheckIn, Compare, NewPart, Release, Revise, SaveDraftConflict, SaveSnapshotEdit, title
from .plm_thumbnail_queue import ThumbnailQueue


class Controller:
    def __init__(self, library):
        self.library = library
        self.c = library.catalog
        self.prefs = library.prefs
        self.window = Gui.getMainWindow()
        self.workspace = None
        self.workspace_area = None
        self.workspace_docks = None
        self.workspace_state = None
        self.tabs_movable = None
        self.tab_style = None
        self.browser = None
        self.previews = {}
        self.saved_documents = {}
        self.saved_graphs = {}
        self.saved_configurations = {}
        self.saved_edits = {}
        self.working_document = None
        self.thumbnail_queue = ThumbnailQueue(library, self.window)
        self.thumbnail_queue.updated.connect(self.thumbnails_updated)
        self.indicator = W.QLabel()
        self.indicator.setText("Croft PLM   •   Connected")
        self.indicator.setToolTip(str(self.c.vault.root))
        self.window.statusBar().addPermanentWidget(self.indicator)

    def show_workspace(self, projects=False, section=None):
        from PySide6 import QtCore as C
        from .plm_workspace import CatalogTab, WorkspaceDocks, WorkspaceWindow
        import os
        if not os.getenv("PLUS_TEST_DIR"):
            settings = C.QSettings("Croft Labs", "Croft PLM")
            settings.setValue("SuggestedDatabase", str(self.c.vault.database))
            settings.setValue("SuggestedVault", str(self.c.vault.root))
        area = self.window.findChild(W.QMdiArea)
        if not area:
            raise ValueError("FreeCAD document area is unavailable.")
        created = self.workspace is None
        if created:
            tab = CatalogTab(self)
            tab.purchase_changed.connect(self.purchase_changed, C.Qt.QueuedConnection)
            sub = WorkspaceWindow()
            sub.setWidget(tab)
            area.addSubWindow(sub)
            sub.setAttribute(C.Qt.WA_DeleteOnClose)
            sub.setWindowTitle("Croft PLM")
            self.workspace = sub
            self.workspace_area = area
            self.workspace_docks = WorkspaceDocks(self.window, tab)
            self.tabs_movable = area.tabsMovable()
            area.setTabsMovable(False)
            tabs = area.findChild(W.QTabBar)
            if tabs is not None:
                self.tab_style = tabs.styleSheet()
                # The theme bolds the selected label, which changes the tab width.
                tabs.setStyleSheet(self.tab_style + "\nQTabBar::tab:top:selected { font-weight: normal; }")
            area.subWindowActivated.connect(self.workspace_activated)
            sub.destroyed.connect(self.workspace_destroyed)
            sub.closing.connect(self.remember_workspace)
            if self.workspace_state:
                saved, tab.history, tab.presentation, tab.column_widths, tab.column_orders = self.workspace_state
                tab.safe(lambda: tab.restore_state(saved))
        tab = self.workspace.widget()
        if self.browser:
            self.browser.hide()
        if section or projects:
            tab.safe(lambda: tab.go(section or "Projects"))
        else:
            tab.safe(tab.refresh)
        self.workspace.showMaximized()
        area.setActiveSubWindow(self.workspace)
        if created and tabs is not None:
            index = tabs.currentIndex()
            if index >= 0 and area.activeSubWindow() is self.workspace:
                close = W.QToolButton(tabs)
                close.setText("×")
                close.setAccessibleName("Close Croft PLM")
                close.setToolTip("Close Croft PLM")
                close.setAutoRaise(True)
                close.setFixedSize(18, 18)
                close.clicked.connect(lambda: sub.close())
                tabs.setTabButton(index, W.QTabBar.RightSide, close)
        self.workspace_activated(self.workspace)
        return tab

    def remember_workspace(self):
        tab = self.workspace.widget()
        self.workspace_state = (tab.saved_state(), tab.history.copy(),
                                tab.presentation, tab.column_widths.copy(), tab.column_orders.copy())

    def workspace_activated(self, sub):
        if self.workspace_docks:
            self.workspace_docks.set_active(sub is self.workspace)
        if self.workspace is not None and sub is self.workspace:
            self.workspace.widget().show_cached_thumbnails()
        self.sync_workspace_tools()

    def workspace_destroyed(self, *_):
        from shiboken6 import isValid

        self.workspace = None
        if self.workspace_area and isValid(self.workspace_area):
            self.workspace_area.subWindowActivated.disconnect(self.workspace_activated)
            self.workspace_area.setTabsMovable(self.tabs_movable)
            tabs = self.workspace_area.findChild(W.QTabBar)
            if tabs is not None and self.tab_style is not None:
                tabs.setStyleSheet(self.tab_style)
        self.workspace_area = None
        self.tab_style = None
        if self.workspace_docks and isValid(self.workspace_docks):
            self.workspace_docks.dispose()
        self.workspace_docks = None
        self.workspace_activated(None)

    def sync_workspace_tools(self):
        from shiboken6 import isValid

        if not isValid(self.window):
            return
        for item in self.window.findChildren(W.QToolButton):
            if item.property("CroftWriteAction"):
                item.setEnabled(not self.c.read_only)

    def publish_mesh(self, rid):
        from tempfile import TemporaryDirectory
        from croft_plm.workspace import Workspace
        row = self.c.revision(rid)
        # Never export unsaved edits from a same-named working document.
        if any(doc.FileName and Path(doc.FileName).name.casefold() == row["filename"].casefold()
               for doc in App.listDocuments().values()):
            raise ValueError("Close the matching working document before publishing its saved mesh.")
        shape = plm_work.inspect_shape(self.library, rid)
        if shape is None or shape.isNull() or not shape.Faces:
            raise ValueError("This revision has no printable faces.")
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / (Path(row['filename']).stem + "-" + row["label"] + ".stl")
            shape.exportStl(str(path))
            return Workspace(self.c).add_file(
                path, "FreeCAD Plus · whole definition · Shape.exportStl defaults · mm",
                origin=rid, mesh=True)

    def close(self):
        self.thumbnail_queue.close()
        self.thumbnail_queue.deleteLater()
        if self.workspace:
            self.workspace.widget().timer.stop()
            self.workspace.close()
        if self.browser:
            self.browser.hide()
            self.browser.deleteLater()
            self.browser = None
        try:
            self.window.statusBar().removeWidget(self.indicator)
            self.indicator.deleteLater()
        finally:
            self.c.close()

    def show(self, rid=None, page=0):
        if self.browser is None:
            self.browser = Browser(self)
        elif not self.browser.isVisible():
            self.browser.refresh()
        b = self.browser
        b.show()
        b.raise_()
        b.activateWindow()
        if rid:
            b.show_revision(rid)
        b.tabs.setCurrentIndex(page)
        return b

    def inventory_reference(self, revision):
        """Background access only. Never expose this reference to the shared views."""
        from . import plm_inventory
        return plm_inventory.reference(self.c, revision)

    def set_inventory_reference(self, revision, item, *, copy_fields=False, database=None):
        """An explicit one-time import is separate from storing a private reference."""
        from . import plm_inventory
        if not copy_fields:
            return plm_inventory.remember(self.c, revision, item)
        result = plm_inventory.import_item(self.c, revision, item, database=database)
        self.purchase_changed()
        return result

    def purchase_changed(self):
        # Keep the model indexes alive while Qt closes the inline price editor.
        if self.workspace:
            tab = self.workspace.widget()
            tab.safe(tab.refresh_purchases)
        if self.browser:
            self.browser.refresh_purchases()

    def thumbnails_updated(self):
        if self.workspace:
            tab = self.workspace.widget()
            tab.safe(tab.refresh_thumbnail_views)

    def changed(self, message, warning="", rid=None):
        if self.browser:
            self.browser.refresh()
            if rid and self.browser.isVisible():
                self.browser.show_revision(rid)
        if self.workspace:
            tab = self.workspace.widget()
            tab.safe(lambda: tab.refresh(key=rid))
            tab.message(message)
        self.window.statusBar().showMessage(message, 7000)
        if self.browser:
            self.browser.footer.setText(message)
        if panel._panel:
            panel._panel.schedule()
        if warning:
            W.QMessageBox.warning(self.window, "Croft PLM", warning)

    def document_revision(self, part_id, filename):
        """Return the exact attached revision for an open CAD file."""
        if not part_id or not filename:
            return None
        path = Path(filename).resolve()
        binding = self.library.binding(path)
        if binding and binding["part"] == part_id:
            key = binding["revision"]
        else:
            key = next((graph[path] for graph, _ in self.saved_graphs.values() if path in graph), None)
            if path in self.saved_edits:
                key = self.saved_edits[path][0]
        if key:
            row = self.c.revision(key)
            if row["part_id"] == part_id:
                return row
        return None

    def current(self, component=None):
        doc = App.ActiveDocument
        if component:
            obj = panel.lookup(component.ref)
        elif doc and hasattr(doc, "File"):
            try:
                obj = editing.context_path(doc, allow_native=True)[0]
            except (ValueError, RuntimeError, AttributeError):
                obj = document.validate(doc).Definitions[0]
        else:
            return None
        if not getattr(obj, "PlusPartId", None):
            return None
        return self.library.resolve(obj.PlusPartId, obj.Document.FileName)

    def dispatch(self, action, rid=None, *, component=None, browser=False):
        try:
            self.execute(action, rid, component, browser)
        except Exception as exc:
            W.QMessageBox.warning(self.window, "Croft PLM", str(exc))

    def execute(self, action, rid, component, browser, *, configuration=None):
        if action in plm_ui.WRITE_ACTIONS:
            self.c.require_writer()
        if action == "Save Collection…":
            b = self.browser
            ids = b.listed_revisions()
            name, ok = W.QInputDialog.getText(
                b, "Save Collection", f"Save all {len(ids)} listed revisions as a new .cadcol snapshot.\n"
                "Working edits are excluded. Enter a collection name.")
            if ok:
                path = self.library.save_collection(name, ids)
                b.reset_filters()
                b.refresh()
                b.select_scope("snapshot:" + path.stem)
                b.footer.setText("Saved collection   /   " + str(path))
            return
        if action in ("Projects", "Browser"):
            if action == "Browser":
                doc = App.ActiveDocument
                area = self.window.findChild(W.QMdiArea)
                sub = area.activeSubWindow() if area else None
                if doc and doc.FileName and sub is not self.workspace and hasattr(doc, "File"):
                    readonly = sub in self.saved_documents.values()
                    self.working_document = None if readonly else doc.Name
                    binding = self.library.binding(doc.FileName) or {}
                    row = (self.c.revision(binding["revision"]) if binding.get("revision")
                           else self.current(component))
                    tab = self.show_workspace(section="All Components")
                    if row:
                        tab.refresh(key=row["id"])
                        tab.choose_revision(row["id"])
                    else:
                        tab.safe(tab.inspector)
                    return tab
            return self.show_workspace(action == "Projects")
        if action in ("Search", "Collections"):
            b = self.show_workspace(section="All Components" if action == "Search" else "Collections")
            if action == "Search":
                b.search.setFocus()
                b.search.selectAll()
            return
        if action == "New Part":
            return self.new_part()
        if action == "Resume New":
            return self.resume_new()
        if action == "Change Sets":
            return self.changes()
        if action == "Import":
            return self.import_files()
        # A maximized Projects tab remains visible behind a resumed model.
        if (rid is None and not browser and component is None and self.workspace and self.workspace.isVisible()
                and self.workspace.mdiArea().activeSubWindow() == self.workspace
                and not (self.browser and self.browser.isVisible())):
            rid = self.workspace.widget().focus
            browser = True
        if not browser and component is None and self.browser and self.browser.isVisible():
            rid = self.browser.focus_id
            browser = True
        row = self.c.revision(rid) if rid else None if browser else self.current(component)
        if row:
            rid = row["id"]
        if action == "Check In":
            return self.check_in(row, component, browser)
        if action == "Release":
            drafts = [r for r in self.c.components() if r["draft"]]
            if not drafts:
                raise ValueError("Check in a draft before releasing.")
            form = Release(self, drafts, rid)
            if form.exec():
                result, warning = form.result_data
                self.thumbnail_queue.enqueue(result.values())
                key = result.get(rid) or next(iter(result.values()))
                released = self.c.revision(key)
                number = self.c.change_number(released["change_id"])
                verb = "Scheduled" if self.c.status(key) == "scheduled" else "Released"
                self.changed(f"{number}    /    {verb} {len(result)}    /    "
                             f"{released['part_number']} {released['label']} from {released['effective_from']}",
                             warning, key)
            return
        if not row:
            if component:
                raise ValueError("Save and check in this component first.")
            tab = self.show_workspace()
            if action == "BOM":
                tab.show_bom()
            return
        if action in ("Properties", "BOM", "Where Used", "Effectivity"):
            tab = self.show_workspace()
            if action == "BOM":
                tab.show_bom(rid)
            else:
                tab.go("All Components")
                tab.refresh(key=rid)
                tab.choose_revision(rid)
                tab.show_detail("Where Used" if action == "Where Used" else "Overview")
        elif action == "Change History":
            self.changes(row)
        elif action == "Compare":
            if self.browser and self.browser.isVisible():
                form = Compare(self, row)
                if form.exec():
                    self.inspect(form.result_data)
            else:
                self.show_workspace().compare(rid)
        elif action == "Open":
            if self.browser and self.browser.isVisible():
                return self.inspect(rid)
            return self.open_saved_document(rid)
        elif action == "Revise":
            parent = None
            doc = App.ActiveDocument
            if doc and getattr(doc, "FileName", "") and hasattr(doc, "File"):
                part = document.validate(doc).Definitions[0]
                candidate = self.library.resolve(part.PlusPartId, doc.FileName)
                if candidate and rid in self.c.bom(candidate["id"], recursive=True):
                    parent = candidate
            form = Revise(self, row, parent)
            if form.exec():
                mode, key, child = form.result_data
                self.working_copy(key, child, duplicate=mode == "duplicate",
                                  configuration=configuration if key == rid else None)
        elif action in ("Check Out", "Duplicate"):
            self.working_copy(rid, duplicate=action == "Duplicate", configuration=configuration)
        elif action in ("Abandon", "Obsolete"):
            self.retire(row, action)
        elif action in ("Available Updates", "Replace Revision"):
            self.update(row, action)
        elif action == "Export Package":
            folder = W.QFileDialog.getExistingDirectory(self.window, "Export revision and pinned dependencies")
            if folder:
                path = self.library.package(rid, Path(folder) / (Path(row["filename"]).stem + "-" + row["label"]))
                self.changed(f"Exported {path}")
        elif action == "Export Assembly Bundle":
            from .assembly_bundle import export_revision
            suggested = Path(row["filename"]).stem + "-" + row["label"] + ".cadassy"
            path, _ = W.QFileDialog.getSaveFileName(self.window, "Export assembly bundle", suggested,
                                                  "FreeCAD Plus assembly bundle (*.cadassy)")
            if path:
                self.changed(f"Exported {export_revision(self.library, rid, path)}")

    def changes(self, row=None):
        form = Changes(self, row)
        if form.exec():
            self.show_workspace().open_revision(form.result_data)

    def collections(self, browser):
        from . import collection_store
        path, _ = W.QFileDialog.getOpenFileName(self.window, "Filter by collection", "", "Collection (*.cadcol)")
        if not path:
            return
        snapshot = collection_store.read(path)
        members = list(collection_store.resolve(snapshot))
        browser.collection = set()
        while members:
            item = members.pop()
            if not item.error:
                members.extend(item.children)
                if hasattr(item.reference.target, "part_id"):
                    browser.collection.add(item.reference.target.part_id)
        browser.collection_name = snapshot.path.stem
        browser.reset_filters()
        browser.refresh()
        browser.select_scope("members")

    def resume_new(self):
        from .collection_panel import _visible
        choices = {}
        for key, saved_label in self.library.pending_labels():
            label = saved_label
            index = 1
            while label in choices:
                index += 1
                label = f'{saved_label} ({index})'
            choices[label] = key
        if not choices:
            W.QMessageBox.information(self.window, "Resume New", "No new parts are awaiting their first check-in.")
            return
        label, ok = W.QInputDialog.getItem(self.window, "Resume New",
            "New parts awaiting first check-in", sorted(choices, key=str.casefold), 0, False)
        if ok:
            doc = self.library.resume_new(choices[label])
            _visible(doc)
            if self.browser:
                self.browser.hide()
            self.changed("Working file resumed. Use Check In to record the first draft.")
            return doc

    def new_part(self):
        form = NewPart(self)
        try:
            if not form.exec():
                return
            doc = form.result_data
        finally:
            form.deleteLater()
        if self.browser:
            self.browser.hide()
        self.changed(f"Working file saved. Use Check In to record the first draft.    /    {doc.FileName}")
        return doc

    def import_files(self):
        paths, _ = W.QFileDialog.getOpenFileNames(self.window, "Choose saved components",
                                                  str(self.library.working) if self.library.working.is_dir() else "",
                                                  "Independent parts and assemblies (*.cadprt);;Legacy conversion (conversion.json)")
        if paths:
            self.submit(paths)

    def check_in(self, row, component, browser):
        if browser and row:
            active = self.c.checkouts().get(row["part_id"])
            if active and active["actor_id"] != self.c.actor:
                raise ValueError("Another catalog member owns this checkout.")
            if active and active["revision_id"] == row["id"]:
                return self.submit([active["working_path"]], related=True)
            paths = [p for p, item in self.library.files.items()
                     if item["revision"] == row["id"] and Path(p).is_file()]
            if len(paths) > 1:
                path, ok = W.QInputDialog.getItem(self.window, "Check In", "Working file", paths, 0, False)
                if not ok:
                    return
                paths = [path]
            if paths:
                return self.submit(paths, related=True)
            raise ValueError("There is no working file for this revision. Check it out before checking it in.")
        if not browser and App.ActiveDocument:
            doc = panel.lookup(component.ref).Document if component else App.ActiveDocument
            if not doc.FileName:
                raise ValueError("Save the working part before checking in.")
            source = Path(doc.FileName).resolve()
            if not component and hasattr(doc, "File"):
                try:
                    target = editing.context_path(doc, allow_native=True)[0].Document
                except (AttributeError, RuntimeError, ValueError):
                    target = None
                if target and target.FileName and Path(target.FileName).resolve() in self.saved_edits:
                    source = Path(target.FileName).resolve()
            if source in self.saved_edits:
                revision, saved = self.saved_edits[source]
                if not saved:
                    raise ValueError("Save this component to a checkout before checking it in.")
                work = self.c.checkouts().get(self.c.revision(revision)["part_id"])
                if not work or work["id"] != saved[2] or work["actor_id"] != self.c.actor:
                    raise ValueError("The checkout changed. Reopen the project before checking in.")
                return self.submit([saved[0]], related=True)
            return self.submit([doc.FileName], related=True)
        active = self.c.checkouts()
        if active:
            return self.submit([next(iter(active.values()))["working_path"]], related=True)
        self.import_files()

    def submit(self, paths, *, related=False):
        plan = self.library.review(paths) if related else self.library.import_plan(paths)
        form = CheckIn(self, plan)
        if form.exec():
            result, warning = form.result_data
            for source, (base, saved) in list(self.saved_edits.items()):
                if saved is None:
                    continue
                part = self.c.revision(base)["part_id"]
                if part in result and plan.tokens.get(part) == saved[2]:
                    self.saved_edits[source] = (result[part], None)
            changed = [rid for part, rid in result.items() if plan[part].expected_head != rid]
            if changed:
                self.thumbnail_queue.enqueue(changed)
                number = self.c.change_number(self.c.revision(changed[0])["change_id"])
                message = f"{number}   /   {len(changed)} checked in"
            else:
                message = "Existing revisions reused"
            self.changed(message, warning, next(iter(changed or result.values())))

    def retire(self, row, action):
        key = row["id"]
        if action == "Abandon":
            active = self.c.checkouts().get(row["part_id"])
            if active and active["revision_id"] == key:
                path = active["working_path"]
                prompt = (title(row) + "\n\nEnd this component's checkout? The working file stays on disk."
                          "\nOther checkouts and checked-in revisions will stay unchanged.\n\n" + path)
                if W.QMessageBox.question(self.window, "End checkout", prompt,
                                          W.QMessageBox.Yes | W.QMessageBox.No, W.QMessageBox.No) == W.QMessageBox.Yes:
                    warning = self.library.end_work(path)
                    self.changed("Checkout ended. Working file retained.", warning)
                return
            if self.c.status(key) != "in_work":
                raise ValueError("Only an active draft can be abandoned.")
            info = "Abandon this draft? Its history and local files will remain."
        else:
            if self.c.status(key) != "released":
                raise ValueError("Select a currently effective release.")
            info = "End effectivity today? Existing assembly references will remain intact."
            if row["ended_on"]:
                info += f"\nThe current end date is {row['ended_on']}."
        prompt = W.QInputDialog(self.window)
        prompt.setWindowTitle(action)
        prompt.setLabelText(title(row) + "\n\n" + info + "\n\nReason")
        prompt.setOkButtonText(action)
        if prompt.exec():
            note = prompt.textValue().strip()
            if action == "Abandon":
                warning = self.library.abandon(key, note)
            else:
                self.c.obsolete(key, note=note)
                warning = self.library.saved()
            self.changed(action + "   /   " + title(row), warning, key if action == "Obsolete" else None)

    def update(self, row, action):
        key = row["id"]
        current = action == "Available Updates"
        heads = self.library.review_heads(key)
        options = self.c.replacement_options(key, current_only=current)
        if not options:
            W.QMessageBox.information(self.window, action, "No alternate releases available for this revision.")
            return

        graph = self.c.dependency_graph(key)
        quantities = self.c.bom(key, recursive=True)
        choices = []
        for old, targets in options.items():
            source = self.c.revision(old)
            for new in targets:
                target = self.c.revision(new)
                state = self.c.status(new).capitalize()
                name = f"{title(source)} → {target['label']}   /   {state}   /   Qty {quantities[old]}"
                choices.append((name, {old: new}))

        # A released subassembly carries its own exact children. Never silently
        # override those pins with a second replacement further down the route.
        if current and len(options) > 1:
            nested = set()
            for old in reversed(graph):
                if old in nested or old in options:
                    nested.update(graph[old])
            group = {old: targets[0] for old, targets in options.items() if old not in nested}
            if len(group) > 1:
                changes = []
                for old, new in group.items():
                    source = self.c.revision(old)
                    changes.append(f"{source['part_number']} {source['label']} → {self.c.revision(new)['label']}")
                summary = ", ".join(changes) if len(changes) <= 3 else f"{len(group)} top-level updates"
                choices.append(("Together   /   " + summary, group))

        labels = []
        for name, replacements in choices:
            count = len(self.c.affected_assemblies(graph, replacements))
            labels.append(f"{name}   /   {count} assembly draft" + ("s" if count != 1 else ""))
        prompt = (title(row) + "\n\nUse the selected release for all matching occurrences.\n"
                  "Each affected assembly gets a new draft. Existing revisions stay unchanged.")
        item, ok = W.QInputDialog.getItem(self.window, action, prompt, labels, 0, False)
        if ok:
            replacements = choices[labels.index(item)][1]
            details = [f"{title(self.c.revision(old))} → {self.c.revision(new)['label']}"
                       for old, new in replacements.items()]
            draft, warning = self.library.replace_children(
                key, replacements, "  /  ".join(details), expected_heads=heads, current_only=current)
            result = self.c.revision(draft)
            number = self.c.change_number(result["change_id"])
            self.changed(f"{number}    /    {title(result)}    /    Existing files unchanged.", warning, draft)

    def save_snapshot_document(self, doc, *, include_children=True):
        """Handle Save for a protected snapshot, including an edited child."""
        source = Path(doc.FileName).resolve() if doc.FileName else None
        matches = [(key, graph) for key, (graph, _) in self.saved_graphs.items() if source in graph]
        if not matches:
            return None
        key, graph = matches[0]

        def changed(candidate):
            gui = Gui.getDocument(candidate.Name)
            return candidate.HasPendingTransaction or (gui is not None and gui.Modified)

        selected = doc
        if include_children:
            candidates = [child for child in doc.getDependentDocuments()
                          if child != doc and child.FileName and Path(child.FileName).resolve() in graph
                          and changed(child)]
            try:
                active = editing.context_path(doc, allow_native=True)[0].Document
            except (ValueError, RuntimeError, AttributeError):
                active = None
            if active in candidates:
                selected = active
            elif len(candidates) == 1:
                selected = candidates[0]
            elif len(candidates) > 1:
                W.QMessageBox.warning(self.window, "Save changes to a read-only component",
                                      "More than one child is changed. Make the child you want to save "
                                      "the active Edit component, then choose Save again.")
                return False
        if not changed(selected):
            return True
        source = Path(selected.FileName).resolve()
        revision, previous = self.saved_edits.get(source, (graph[source], None))
        row = self.c.revision(revision)
        head = self.c.head(row["part_id"])["id"]

        def submit(check_in, note):
            nonlocal previous, revision
            configuration = self.saved_configurations.get(key)
            previous = self.library.save_snapshot_edit(
                selected, revision, head, previous=previous,
                configuration=configuration if revision == graph[source] else None)
            self.saved_edits[source] = (revision, previous)
            gui = Gui.getDocument(selected.Name)
            if gui is not None:
                gui.Modified = False
            path = previous[0]
            if check_in:
                try:
                    result, warning = self.library.check_in(self.library.plan([path]),
                                                            {row["part_id"]: note}, None, note)
                except Exception as error:
                    raise ValueError(f"Saved to the working checkout. Check-in failed: {error}") from error
                revision = result[row["part_id"]]
                self.saved_edits[source] = (revision, None)
                self.changed(f"Checked in {row['part_number']} · {path.name}", warning, revision)
            else:
                self.changed(f"Saved {row['part_number']} to its checkout · {path}")

        assembly = self.c.revision(key) if graph[source] != key else None
        conflict = self.library.snapshot_conflict(row, previous)
        if conflict:
            reason, ticket = conflict
            draft = plm_work.next_label(row) if ticket else None

            def recover(publish, note):
                if (selected.Name not in App.listDocuments() or App.getDocument(selected.Name) != selected
                        or Path(selected.FileName).resolve() != source
                        or self.saved_edits.get(source, (graph[source], None)) != (revision, previous)):
                    raise ValueError("The open component changed. Select it and retry Save.")
                config = self.saved_configurations.get(key) if revision == graph[source] else None
                rid, archive, warning = self.library.recover_snapshot(
                    selected, row, previous, ticket if publish else None, note, config)
                if rid is None:
                    return None, archive, warning
                self.saved_edits[source] = (rid, None)
                gui = Gui.getDocument(selected.Name)
                if gui is not None:
                    gui.Modified = False
                label = self.c.revision(rid)["label"]
                self.changed(f"Checked in {row['part_number']} · {label}", warning, rid)
                return label, archive, warning

            return SaveDraftConflict(self.window, row, assembly, reason, draft, recover).exec() == W.QDialog.Accepted
        if previous is not None or row["part_id"] in self.c.checkouts():
            submit(False, "")
            return True
        return SaveSnapshotEdit(self.window, row, assembly, submit).exec() == W.QDialog.Accepted

    def prepare_snapshot_open(self, graph, action):
        """Offer to close protected tabs whose files block this exact open."""
        requested = {path.name.casefold() for path in graph}
        open_documents = {Path(doc.FileName).resolve(): doc for doc in App.listDocuments().values()
                          if doc.FileName}
        blocking = []
        closing = set()
        for key, (paths, cleanup) in self.saved_graphs.items():
            conflicts = any(path in open_documents and path not in graph and
                            path.name.casefold() in requested for path in paths)
            if not conflicts:
                continue
            for path in paths.keys() & open_documents.keys():
                doc = open_documents[path]
                gui_doc = Gui.getDocument(doc.Name)
                if doc.HasPendingTransaction or (gui_doc is not None and gui_doc.Modified):
                    raise ValueError("Finish editing or close the changed read-only tab before continuing.")
            blocking.append((self.saved_documents[key], cleanup))
            closing.update(paths)
        plm_work.check_snapshot_paths(graph, closing=closing)
        if blocking:
            titles = "\n".join(sub.windowTitle() for sub, _ in blocking)
            result = W.QMessageBox.question(self.window, action,
                f"Close these read-only tabs to continue?\n\n{titles}",
                W.QMessageBox.Yes | W.QMessageBox.No, W.QMessageBox.No)
            if result != W.QMessageBox.Yes:
                return False
            for sub, cleanup in blocking:
                if not sub.close():
                    return False
                cleanup()
            plm_work.check_snapshot_paths(graph)
        return True

    def working_copy(self, key, child=None, duplicate=False, *, configuration=None):
        row = self.c.revision(key)
        if duplicate:
            name, ok = W.QInputDialog.getText(self.window, "Duplicate", "New independent part name")
            if not ok:
                return
            path = self.library.duplicate(key, name)
            return self.open_working(path, key)

        if row["disposition"] == "abandoned":
            raise ValueError("Choose a revision that was not abandoned.")
        self.library.sync_work()
        current = self.c.checkouts().get(row["part_id"])
        if current and current["actor_id"] != self.c.actor:
            raise ValueError("Another catalog member has this file checked out.")
        if current and current["revision_id"] != key:
            raise ValueError("Another revision is checked out. Resume or end that checkout first.")
        active = [current["working_path"]] if current else []
        if active and not Path(active[0]).is_file():
            raise ValueError("Working file missing. Restore the file or end this checkout with Abandon.")
        existing = next((d for d in App.listDocuments().values() if d.FileName and
                         Path(d.FileName).name.casefold() == row["filename"].casefold()), None)
        if active and not child and existing and Path(existing.FileName).resolve() == Path(active[0]).resolve():
            from .collection_panel import _visible
            _visible(existing)
            return existing
        if active and not child:
            path, ok = W.QInputDialog.getItem(self.window, "Check Out",
                                               "Resume a working copy", active, 0, False)
            if not ok:
                return
            plan = self.library.plan([path])
            if row["part_id"] not in plan:
                raise ValueError("The working file has been replaced.")
            # Resume the existing working files without replacing any local edits.
            if not self.prepare_snapshot_open({snap.path: part for part, snap in plan.items()}, "Check Out"):
                return
        elif existing and self.library.binding(existing.FileName):
            path = Path(existing.FileName).resolve()
            self.library.verify_working(key, path, configuration=configuration)
            if W.QMessageBox.question(self.window, "Check Out", "Continue in the verified working file?\n"
                                      + str(path)) != W.QMessageBox.Yes:
                return
            self.library.bind(key, path, child, configuration=configuration)
        else:
            folder = self.library.folder()
            graph = self.library.graph(key, folder / row["filename"], configuration=configuration)
            if not self.prepare_snapshot_open(graph, "Check Out"):
                return
            path = self.library.checkout(key, folder, edit_part=child, configuration=configuration)
        return self.open_working(path, key, child, configuration=configuration)

    def open_working(self, path, key, child=None, *, configuration=None):
        if not child:
            resumed = self.resume_assembly(path)
            if resumed is not NotImplemented:
                return resumed
        doc = document.open_document(path)
        from .collection_panel import _visible
        _visible(doc)
        if self.browser:
            self.browser.hide()
        if child:
            graph = self.library.graph(key, path, configuration=configuration)
            target = next(p for p in App.listDocuments().values() if p.FileName and
                          (self.library.binding(p.FileName) or {}).get("part") == child
                          and Path(p.FileName).resolve() in graph)
            routes = isolation.occurrences(doc, document.validate(target).Definitions[0])
            editing.edit(routes[0])
        self.library.remember(key)
        binding = self.library.binding(path)
        if binding and binding.get("edit"):
            row = self.c.revision(key)
            self.changed(f"Checked out    /    {title(row)}    /    {path}")
        else:
            self.changed(f"Working copy    /    {path}")
        return doc

    def edit_part_number(self, key, *, configuration=None):
        from . import part_identity

        row = self.c.revision(key)
        checkout = self.c.checkouts().get(row["part_id"])
        if checkout and (checkout["actor_id"] != self.c.actor or checkout["revision_id"] != key):
            raise ValueError("This revision is not available for editing.")
        if not checkout and (self.c.status(key) != "in_work" or self.c.head(row["part_id"])["id"] != key):
            raise ValueError("Revise the top-level file before changing a frozen part number.")
        value, ok = W.QInputDialog.getText(self.window, "Edit Part Number",
            "Part number for " + row["part_name"] + " (Save, then Check In to record)",
            text=row["part_number"])
        if not ok or value.strip() == row["part_number"]:
            return
        reserved = self.c.by_number(value.strip()) if value.strip() else None
        if not value.strip() or (reserved and reserved["part_id"] != row["part_id"]):
            raise ValueError("Enter an available part number.")
        doc = self.working_copy(key, configuration=configuration)
        if doc is not None:
            part = document.validate(doc).Definitions[0]
            if part.PlusPartId != row["part_id"]:
                raise ValueError("The working document has changed.")
            part_identity.renumber(part, value.strip())
            self.changed("Part number edited. Save the working copy, then Check In to record it.")

    def resume_assembly(self, path):
        """Open a split checkout through the same protected view as Open Project."""
        from .plm_catalog import ProjectWorkspace

        path = Path(path).resolve()
        if not path.is_relative_to(self.library.working):
            return NotImplemented
        active = self.c.checkouts()
        owner = next((row for row in active.values() if row["actor_id"] == self.c.actor
                      and Path(row["working_path"]).resolve() == path), None)
        if not owner or not self.c.placements(owner["revision_id"]):
            return NotImplemented
        key = owner["revision_id"]
        config = ProjectWorkspace(self.c).configuration(key)
        graph = self.library.graph(key, path, configuration=config)
        # The adjacent files are reference copies. Never silently shadow local edits.
        changed = False
        for filename, revision in graph.items():
            if filename == path:
                continue
            row = self.c.revision(revision)
            work = active.get(row["part_id"])
            if (work and work["actor_id"] == self.c.actor and work["revision_id"] == revision
                    and Path(work["working_path"]).resolve() != filename
                    and self.library.checkout_digest(Path(work["working_path"]), row) != row["sha256"]):
                changed = True
                break
        if not changed:
            # A separate edit may have been reverted or its checkout ended.
            if key in self.saved_configurations:
                self.library.verify_resumed_snapshot(self.saved_graphs[key][0], self.saved_edits)
            return NotImplemented
        for filename, revision in graph.items():
            if filename == path:
                continue
            row = self.c.revision(revision)
            if self.library.checkout_digest(filename, row) != row["sha256"]:
                raise ValueError("Review the changed local dependencies before resuming this assembly.")
        return self.open_saved_document(key, resume=True, configuration=config)

    def open_project(self, key, *, latest=True):
        from .plm_catalog import ProjectWorkspace

        configuration = ProjectWorkspace(self.c).configuration(key) if latest else None
        self.open_saved_document(key, resume=latest, configuration=configuration)

    def open_saved_document(self, key, *, resume=False, configuration=None):
        """Reuse a protected tab only when its entire configuration still matches."""
        area = self.window.findChild(W.QMdiArea)
        if area is None:
            raise ValueError("FreeCAD document area is unavailable.")
        previous = self.saved_configurations.get(key)
        if (key in self.saved_documents and
                getattr(previous, "paths", None) == getattr(configuration, "paths", None)):
            sub = self.saved_documents[key]
            graph, _ = self.saved_graphs[key]
            if resume:
                self.library.verify_resumed_snapshot(graph, self.saved_edits)
            area.setActiveSubWindow(sub)
            return next(d for d in App.listDocuments().values()
                        if d.FileName and graph.get(Path(d.FileName).resolve()) == key)
        revision = self.c.revision(key)
        temp = TemporaryDirectory(prefix="CroftReadOnly-")
        try:
            path = (configuration or self.c).checkout(key, Path(temp.name) / "Snapshot")
            self.library.validate_snapshot(key, path, configuration=configuration)
            graph = self.library.graph(key, path, configuration=configuration)
            if not self.prepare_snapshot_open(graph, "Open in FreeCAD"):
                temp.cleanup()
                return
            edits = self.library.resume_snapshot(graph, configuration=configuration) if resume else {}
            for filename in graph:
                filename.chmod(S_IREAD)
        except BaseException:
            temp.cleanup()
            raise

        private = plm_work.private_document(path, graph, hidden=False)
        previous = set(area.subWindowList())
        try:
            doc = private.__enter__()
        except BaseException:
            temp.cleanup()
            raise

        def cleanup(*_):
            if self.saved_documents.get(key) is not sub:
                return
            self.saved_documents.pop(key, None)
            self.saved_graphs.pop(key, None)
            self.saved_configurations.pop(key, None)
            for member in graph:
                self.saved_edits.pop(member, None)
            try:
                private.__exit__(None, None, None)
            finally:
                temp.cleanup()

        try:
            sub = area.activeSubWindow()
            if sub is None or sub in previous:
                raise ValueError("FreeCAD did not create a native document tab for this revision.")
            self.saved_documents[key] = sub
            self.saved_graphs[key] = (graph, cleanup)
            if configuration:
                self.saved_configurations[key] = configuration
            self.saved_edits.update(edits)
            sub.setProperty("FreeCADPlusSavedRevision", True)
            # Match private_document's cleanup set, including components that
            # acquire an editing view while the assembly tab is open.
            members = []
            for member in doc.getDependentDocuments():
                if not member.FileName:
                    continue
                filename = Path(member.FileName).resolve()
                if filename not in graph:
                    continue
                members.append(member.Name)
                # Native restore marks an assembly modified when a link's time
                # stamp changes. A deliberate Latest substitution is the initial
                # state of this new private view. Never reset on reuse or close.
                if (configuration and graph[filename] in configuration.changed_owners
                        and filename not in edits and not member.HasPendingTransaction
                        and not member.UndoCount):
                    view = Gui.getDocument(member.Name)
                    if view and view.Modified:
                        view.Modified = False
            sub.setProperty("FreeCADPlusSavedMembers", members)
            sub.setWindowTitle(f"{revision['part_number']} · {revision['label']} · Read-only")
            sub.setToolTip("Latest at all levels · Read-only" if configuration else "Saved .cadprt revision · Read-only")
            tabs = area.findChild(W.QTabBar, "mdiAreaTabBar") or area.findChild(W.QTabBar)
            if tabs is not None and tabs.currentIndex() >= 0:
                close = W.QToolButton(tabs)
                close.setText("×")
                close.setAccessibleName("Close read-only part tab")
                close.setToolTip("Close read-only part tab")
                close.setAutoRaise(True)
                close.setFixedSize(18, 18)
                close.clicked.connect(sub.close)
                tabs.setTabButton(tabs.currentIndex(), W.QTabBar.RightSide, close)
            sub.destroyed.connect(lambda *_: C.QTimer.singleShot(0, cleanup))
        except BaseException:
            if key in self.saved_documents:
                cleanup()
            else:
                try:
                    private.__exit__(None, None, None)
                finally:
                    temp.cleanup()
            raise
        self.library.remember(key)
        Gui.getDocument(doc.Name).activeView().fitAll()
        if panel._panel:
            panel._panel.schedule()

        return doc

    def inspect(self, key):
        from pivy import coin
        shape, components = plm_work.inspect_shape(self.library, key, with_count=True)
        if shape is None:
            self.show(key).footer.setText("This revision contains no displayable solid.")
            return
        points, faces = shape.tessellate(0.1)
        if not faces:
            self.show(key).footer.setText("No faces to preview. Check out the revision to view its features.")
            return
        scene = coin.SoSeparator()
        mat = coin.SoMaterial()
        mat.diffuseColor.setValue(0.48, 0.70, 0.89)
        scene.addChild(mat)
        coords = coin.SoCoordinate3()
        coords.point.setValues([list(p) for p in points])
        scene.addChild(coords)
        mesh = coin.SoIndexedFaceSet()
        mesh.coordIndex.setValues([v for face in faces for v in (*face, -1)])
        scene.addChild(mesh)
        area = self.window.findChild(W.QMdiArea)
        before = set(area.subWindowList())
        viewer = Gui.createViewer()
        for window in set(area.subWindowList()) - before:
            # Only live read-only viewers in this specific library count as
            # loaded sources. Recent files and closed previews are unrelated.
            self.previews[window] = (key, components)
            window.destroyed.connect(lambda *_, w=window: self.previews.pop(w, None))
        count = len(self.c.bom(key, recursive=True))
        loaded = f"    /    {count} saved component revisions loaded" if count else ""
        viewer.setName(title(self.c.revision(key)) + "    /    Read only" + loaded)
        viewer.setAnimationEnabled(False)
        viewer.getSceneGraph().addChild(scene)
        viewer.setCameraOrientation(App.Rotation(App.Vector(1, 1, 0), App.Vector(0, 0, 1),
                                                 App.Vector(1, -1, 1), "ZYX").Q)
        viewer.fitAll()
        self.library.remember(key)
        if self.browser:
            self.browser.hide()
        return viewer

    def loaded_previews(self):
        windows = self.window.findChild(W.QMdiArea).subWindowList()
        loaded = dict(self.previews[w] for w in windows if w in self.previews)
        if self.workspace in windows:
            preview = self.workspace.widget().loaded_preview
            if preview:
                loaded.update([preview])
        return loaded
