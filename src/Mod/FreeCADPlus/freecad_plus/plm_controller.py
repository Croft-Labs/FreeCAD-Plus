# SPDX-License-Identifier: LGPL-2.1-or-later
"""Single FreeCAD session for an explicitly selected Croft PLM workspace."""
from pathlib import Path
from uuid import uuid4

import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtWidgets as W

from . import document, editing, independent_files, isolation, panel, plm_work
from .plm_browser import Browser
from .plm_dialogs import Changes, CheckIn, Compare, Release, Revise, title


class Controller:
    def __init__(self, library):
        self.library = library
        self.c = library.catalog
        self.prefs = library.prefs
        self.window = Gui.getMainWindow()
        self.project = self.prefs.GetString("Project", "General")
        self.browser = None
        self.indicator = W.QToolButton()
        self.indicator.setText("Croft PLM   •   Connected")
        self.indicator.setToolTip(str(self.c.vault.root))
        self.indicator.setAutoRaise(True)
        self.indicator.clicked.connect(lambda: self.dispatch("Browser"))
        self.window.statusBar().addPermanentWidget(self.indicator)

    def close(self):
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
        b = self.browser
        b.show()
        b.raise_()
        b.activateWindow()
        if rid:
            b.show_revision(rid)
        b.tabs.setCurrentIndex(page)
        return b

    def changed(self, message, warning="", rid=None):
        if self.browser:
            self.browser.refresh()
        if rid:
            self.show(rid)
        self.window.statusBar().showMessage(message, 7000)
        if self.browser:
            self.browser.footer.setText(message)
        if warning:
            W.QMessageBox.warning(self.window, "Croft PLM", warning)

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

    def execute(self, action, rid, component, browser):
        if action in ("Browser", "Search", "Projects", "Collections"):
            b = self.show()
            if action == "Search":
                b.search.setFocus()
                b.search.selectAll()
            if action == "Projects":
                b.select_scope("projects")
            if action == "Collections":
                self.collections(b)
            return
        if action == "New Part":
            return self.new_part()
        if action == "Change Sets":
            return self.changes()
        if action == "Import":
            return self.import_files()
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
                key = result.get(rid) or next(iter(result.values()))
                self.changed(f"Released {len(result)} revisions", warning, key)
            return
        if not row:
            if component:
                raise ValueError("Save and check in this component first.")
            self.show()
            return
        if action in ("Properties", "BOM", "Where Used", "Effectivity"):
            self.show(rid, {"BOM": 2, "Where Used": 3}.get(action, 0))
        elif action == "Change History":
            self.changes(row)
        elif action == "Compare":
            form = Compare(self, row)
            if form.exec():
                self.inspect(form.result_data)
        elif action == "Open":
            self.inspect(rid)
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
                self.working_copy(key, child, duplicate=mode == "duplicate")
        elif action in ("Check Out", "Duplicate"):
            self.working_copy(rid, duplicate=action == "Duplicate")
        elif action in ("Abandon", "Obsolete"):
            self.retire(row, action)
        elif action in ("Available Updates", "Replace Revision"):
            self.update(row, action)
        elif action == "Export Package":
            folder = W.QFileDialog.getExistingDirectory(self.window, "Export revision and pinned dependencies")
            if folder:
                path = self.library.package(rid, Path(folder) / (Path(row["filename"]).stem + "-" + row["label"]))
                self.changed(f"Exported {path}")

    def changes(self, row=None):
        form = Changes(self, row)
        if form.exec():
            self.show(form.result_data)

    def collections(self, browser):
        from . import collection_store
        path, _ = W.QFileDialog.getOpenFileName(self.window, "Filter by collection", "", "Collection (*.cadcol)")
        if not path:
            return
        members = list(collection_store.resolve(collection_store.read(path)))
        browser.collection = set()
        while members:
            item = members.pop()
            if not item.error:
                members.extend(item.children)
                if hasattr(item.reference.target, "part_id"):
                    browser.collection.add(item.reference.target.part_id)
        browser.refresh()
        browser.nav_item("members", Path(path).stem)
        browser.select_scope("members")

    def new_part(self):
        name, ok = W.QInputDialog.getText(self.window, "New part", "Part name")
        if not ok or not name.strip():
            return
        number = ""
        if not self.prefs.GetBool("Auto", True):
            number, ok = W.QInputDialog.getText(self.window, "New part", "Unique part number")
            if not ok:
                return
            number = number.strip()
            if not number or self.c.by_number(number):
                raise ValueError("Enter an unused part number.")
        doc = document.new_document(name.strip(), split=True)
        if number:
            with document.transaction(doc, "Assign part number"):
                doc.File.Definitions[0].Id = number
        if self.browser:
            self.browser.hide()
        self.changed("Save your part, then use Check In to record its first draft.")

    def import_files(self):
        paths, _ = W.QFileDialog.getOpenFileNames(self.window, "Choose saved components", "",
                                                  "Independent parts and assemblies (*.cadprt)")
        if paths:
            self.submit(paths)

    def check_in(self, row, component, browser):
        if browser and row:
            paths = [p for p, item in self.library.files.items()
                     if item["revision"] == row["id"] and Path(p).is_file()]
            if len(paths) > 1:
                path, ok = W.QInputDialog.getItem(self.window, "Check In", "Working file", paths, 0, False)
                if not ok:
                    return
                paths = [path]
            if paths:
                return self.submit(paths)
        if not browser and App.ActiveDocument:
            doc = panel.lookup(component.ref).Document if component else App.ActiveDocument
            if not doc.FileName:
                raise ValueError("Save the working part before checking in.")
            return self.submit([doc.FileName])
        self.import_files()

    def submit(self, paths):
        form = CheckIn(self, self.library.plan(paths))
        if form.exec():
            result, warning = form.result_data
            self.changed(f"Checked in {len(result)} components", warning, next(iter(result.values())))

    def retire(self, row, action):
        key = row["id"]
        if action == "Abandon":
            active = [path for path, binding in self.library.files.items()
                      if binding["edit"] and binding["revision"] == key]
            if active:
                path, ok = W.QInputDialog.getItem(self.window, "End checkout",
                                                  "Keep files on disk and end this checkout?", active, 0, False)
                if ok:
                    for f, r in self.library.graph(key, path).items():
                        binding = self.library.binding(f)
                        if binding and binding["revision"] == r:
                            binding["edit"] = False
                    self.library.persist()
                    self.changed("Checkout ended. Files and catalog snapshots are unchanged.")
                return
            if self.c.status(key) != "in_work":
                raise ValueError("Only an active draft can be abandoned.")
            info = "Abandon this draft? Its history and local files will remain."
        else:
            if self.c.status(key) != "released" or row["ended_on"]:
                raise ValueError("Select a release without a scheduled end date.")
            info = "End effectivity today? Existing assembly references will remain intact."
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
            self.changed(action + "   /   " + title(row), warning)

    def update(self, row, action):
        key = row["id"]
        pairs = []
        if action == "Available Updates":
            pairs = list(self.library.updates(key).items())
        else:
            for old in self.c.bom(key):
                for new in self.c.history(self.c.revision(old)["part_id"]):
                    if not new["draft"] and new["id"] != old:
                        pairs.append((old, new["id"]))
        if not pairs:
            W.QMessageBox.information(self.window, action, "No alternate releases available for this revision.")
            return
        names = [title(self.c.revision(a)) + "   →   " + self.c.revision(b)["label"] for a, b in pairs]
        item, ok = W.QInputDialog.getItem(self.window, action, "Create a new assembly draft using this release "
                                         "for all matching occurrences?", names, 0, False)
        if ok:
            old, new = pairs[names.index(item)]
            draft, warning = self.library.replace_child(key, old, new, item)
            self.changed("Assembly draft created. Existing files are unchanged.", warning, draft)

    def working_copy(self, key, child=None, duplicate=False):
        row = self.c.revision(key)
        folder = self.c.vault.database.parent / "Working" / str(uuid4())
        active = [p for p, item in self.library.files.items()
                  if item["revision"] == key and item["edit"] and Path(p).is_file()]
        existing = next((d for d in App.listDocuments().values() if d.FileName and
                         Path(d.FileName).name.casefold() == row["filename"].casefold()), None)
        if active and not duplicate and not child:
            path, ok = W.QInputDialog.getItem(self.window, "Check Out",
                                               "Resume a working copy", active, 0, False)
            if not ok:
                return
            if self.library.plan([path]).get(row["part_id"]) is None:
                raise ValueError("The working file has been replaced.")
        elif existing and not duplicate:
            path = Path(existing.FileName).resolve()
            if not self.library.binding(path):
                raise ValueError("Close the other file with this name before checking out a copy.")
            self.library.verify_working(key, path)
            if W.QMessageBox.question(self.window, "Check Out", "Continue in the verified working file?\n"
                                      + str(path)) != W.QMessageBox.Yes:
                return
            self.library.bind(key, path, child)
        else:
            # Detect conflicts before writing any files.
            document.check_open_paths(self.library.graph(key, folder / row["filename"]))
            folder.parent.mkdir(parents=True, exist_ok=True)
            if not duplicate:
                path = self.library.checkout(key, folder, edit_part=child)
        if duplicate:
            name, ok = W.QInputDialog.getText(self.window, "Duplicate", "New independent part name")
            if not ok:
                return
            name = name.strip()
            if not name or Path(name).name != name or name in (".", ".."):
                raise ValueError("Choose a valid new filename.")
            path = self.library.package(key, folder)
            dest = path.with_name(name + ".cadprt")
            document.check_open_paths([dest])
            doc = document.open_document(path, hidden=True)
            try:
                path = independent_files.copy_part(doc, dest)
            finally:
                App.closeDocument(doc.Name)
        doc = document.open_document(path)
        from .collection_panel import _visible
        _visible(doc)
        if self.browser:
            self.browser.hide()
        if child:
            graph = self.library.graph(key, path)
            target = next(p for p in App.listDocuments().values() if p.FileName and
                          (self.library.binding(p.FileName) or {}).get("part") == child
                          and Path(p.FileName).resolve() in graph)
            routes = isolation.occurrences(doc, document.validate(target).Definitions[0])
            editing.edit(routes[0])
        self.changed(f"Working copy    /    {path}")
        return doc

    def inspect(self, key):
        from pivy import coin
        shape = plm_work.inspect_shape(self.library, key)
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
        viewer = Gui.createViewer()
        viewer.setName(title(self.c.revision(key)) + "    /    Read only")
        viewer.setAnimationEnabled(False)
        viewer.getSceneGraph().addChild(scene)
        viewer.setCameraOrientation(App.Rotation(App.Vector(1, 1, 0), App.Vector(0, 0, 1),
                                                 App.Vector(1, -1, 1), "ZYX").Q)
        viewer.fitAll()
        if self.browser:
            self.browser.hide()
        return viewer
