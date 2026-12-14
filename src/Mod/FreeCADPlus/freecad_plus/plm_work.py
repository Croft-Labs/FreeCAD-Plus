# SPDX-License-Identifier: LGPL-2.1-or-later
"""Per-profile PLM working files. Only explicit check-in publishes revisions."""
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
import json
import re
import tempfile
from uuid import uuid4

import FreeCAD as App

from croft_plm import digest, label
from . import document, external, independent_files, part_identity, plm


def normalized(path):
    return str(Path(path).resolve())


def next_label(head):
    return label(head["version"], head["draft"] + 1) if head else "V00-A"


class Plan(dict):
    """A review binds selection to the checkout state observed when it opened."""
    def __init__(self):
        super().__init__()
        self.tokens = {}
        self.optional = set()
        self.unavailable = []


class Library:
    def __init__(self, catalog, prefs):
        self.catalog = catalog
        self.prefs = prefs
        self.key = "Work_" + catalog.workspace.replace("-", "")
        self.files = json.loads(prefs.GetString(self.key, "{}"))

        self.recent_key = "Recent_" + catalog.workspace.replace("-", "")
        self.recent = json.loads(prefs.GetString(self.recent_key, "[]"))

        # Import editable bindings from older profiles exactly once. Never
        # resurrect a checkout that has since been closed in the database.
        for path, item in self.files.items():
            if item.get("edit") and "token" not in item:
                try:
                    catalog.begin_work([(path, item["revision"], item["expected"])])
                except (ValueError, OSError) as exc:
                    App.Console.PrintWarning(f"Croft PLM kept the local file {path}: {exc}\n")
        self.sync_work()

    def sync_work(self):
        for item in self.files.values():
            item["edit"] = False
            item.pop("token", None)
        for part, row in self.catalog.checkouts().items():
            if row["actor_id"] == self.catalog.actor:
                self.files[row["working_path"]] = dict(part=part, revision=row["revision_id"],
                    expected=row["expected_id"], token=row["id"], edit=True)
        self.persist()

    def end_work(self, path):
        item = self.binding(path)
        if not item or not item.get("token"):
            raise ValueError("No active checkout for that working file.")
        self.catalog.end_work([item["token"]])
        self.sync_work()
        return self.saved()

    def remember(self, revision):
        """Most recently opened exact snapshots, isolated by profile and workspace."""
        self.recent = [revision] + [r for r in self.recent if r != revision][:24]
        self.prefs.SetString(self.recent_key, json.dumps(self.recent))

    @property
    def working(self):
        return self.catalog.vault.database.parent / "Working"

    def folder(self):
        self.catalog.vault.bind(self.catalog.workspace)
        if self.working.resolve() != self.working or self.working.is_relative_to(self.catalog.vault.root):
            raise ValueError("Choose a local working directory outside the vault.")
        self.working.mkdir(exist_ok=True)
        return self.working / uuid4().hex[:16]

    def new_part(self, name, number=""):
        """Save a local owner immediately. Publishing a snapshot remains explicit."""
        name, number = name.strip(), number.strip()
        if not name or not name.isprintable():
            raise ValueError("Enter a part name.")
        if number and self.catalog.by_number(number):
            raise ValueError("Enter an unused part number.")
        folder = self.folder()
        previous = App.ActiveDocument
        doc = document.new_document(name, split=True)
        try:
            owner = document.validate(doc).Definitions[0]
            if number:
                part_identity.renumber(owner, number)
            file = working_filename(part_identity.number(owner))
            target = folder / file
            document.check_open_paths([target])
            folder.mkdir()
            document.save_document(doc, target)
            return doc
        except Exception:
            App.closeDocument(doc.Name)
            if previous and previous.Name in App.listDocuments():
                App.setActiveDocument(previous.Name)
            raise

    def duplicate(self, rid, name):
        """Fork an exact saved owner, preserving the existing child definitions."""
        name = name.strip()
        if not name or not name.isprintable():
            raise ValueError("Enter a part name.")
        folder = self.folder()
        filename = working_filename(name)
        existing = open_owner(self, rid)
        if existing:
            # A verified open file is safe to copy. Never close or move it.
            folder.mkdir()
            return independent_files.copy_part(existing, folder / filename, part_name=name)

        # Work in private staging until the independent copy has been verified.
        # Publish its dependencies beside it without a second copy of the source owner.
        with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
            stage = Path(tmp) / "copy"
            source = self.package(rid, stage)
            graph = self.graph(rid, source)
            document.check_open_paths(graph)
            with private_document(source, graph) as doc:
                output = independent_files.copy_part(doc, source.with_name(filename), part_name=name)
            if digest(source) != self.catalog.revision(rid)["sha256"]:
                raise ValueError("The staged source changed during duplication.")
            source.unlink()
            external.archive_graph(output)
            if folder.exists():
                raise FileExistsError(folder)
            stage.rename(folder)
            path = folder / output.relative_to(stage)
        for child, key in graph.items():
            if child != source:
                part = self.catalog.revision(key)["part_id"]
                self.files[str(folder / child.relative_to(stage))] = dict(
                    part=part, revision=key, expected=self.catalog.head(part)["id"], edit=False)
        self.persist()
        return path

    def persist(self):
        self.prefs.SetString(self.key, json.dumps(self.files, ensure_ascii=False))

    def saved(self):
        self.persist()
        if self.prefs.GetBool("Backup", True):
            try:
                self.catalog.backup()
            except Exception as exc:
                # Check-in is already committed. Never invite a second submission.
                App.Console.PrintError(f"Croft PLM saved locally. Backup failed: {exc}\n")
                return f"Saved locally. Backup failed: {exc}"
        return ""

    def binding(self, path):
        return self.files.get(normalized(path)) if path else None

    def resolve(self, part, path=None):
        binding = self.binding(path)
        if binding and binding["part"] == part:
            return self.catalog.revision(binding["revision"])
        head = self.catalog.head(part)
        if not head:
            return None
        if path and Path(path).is_file():
            code = digest(path)
            for row in reversed(self.catalog.history(part)):
                if row["sha256"] == code and row["disposition"] != "abandoned":
                    return row
        return head

    def graph(self, revision, path):
        result = {}
        def visit(rid, filename):
            filename = filename.resolve()
            if filename in result:
                if result[filename] != rid:
                    raise ValueError("Conflicting checkout paths")
                return
            result[filename] = rid
            for relative, child in self.catalog.placements(rid).values():
                visit(child, filename.parent / relative)
        visit(revision, Path(path))
        return result

    def checkout(self, revision, destination, *, edit_part=None):
        part = self.catalog.revision(revision)["part_id"]
        if part in self.catalog.checkouts():
            raise ValueError("Already checked out. Resume or end the existing checkout first.")
        path = self.catalog.checkout(revision, destination)
        self.bind(revision, path, edit_part)
        return path

    def verify_working(self, revision, path):
        expected = self.graph(revision, Path(path))
        if set(expected) != set(external.archive_graph(path)):
            raise ValueError("Close the open assembly before switching revisions.")
        plm._saved(expected)
        if any(digest(p) != self.catalog.revision(key)["sha256"] for p, key in expected.items()):
            raise ValueError("The open files differ from this snapshot. Save your work and close them first.")
        return expected

    def bind(self, revision, path, edit_part=None):
        c = self.catalog
        graph = self.verify_working(revision, path)
        editing = {revision}
        if edit_part:
            # Include each parent on the route to this child, including a
            # shared subassembly encountered in more than one position.
            for rid in reversed(list(graph.values())):
                if c.revision(rid)["part_id"] == edit_part:
                    editing.add(rid)
            if not any(c.revision(r)["part_id"] == edit_part for r in editing):
                raise ValueError("Component is not in the selected assembly revision")
            changed = True
            while changed:
                changed = False
                for rid in graph.values():
                    if rid not in editing and editing.intersection(c.bom(rid)):
                        editing.add(rid)
                        changed = True
        pending, entries = {}, []
        for filename, rid in graph.items():
            part = c.revision(rid)["part_id"]
            head = c.head(part)["id"]
            if rid in editing:
                entries.append((filename, rid, head))
            pending[str(filename)] = dict(part=part, revision=rid, expected=head, edit=False)
        c.begin_work(entries)
        self.files.update(pending)
        self.sync_work()

    def plan(self, paths):
        """Bind the dialog to the saved bytes and the observed catalog heads."""
        batch = plm.prepare(self.catalog, paths, include_dependencies=True)
        for snap in batch:
            if snap.path.is_relative_to(self.catalog.vault.root):
                raise ValueError("Choose working files outside the managed vault.")
            work = self.binding(snap.path)
            if work and work["part"] != snap.part_id:
                raise ValueError(f"{snap.path.name} was replaced by another part")
        plan = Plan()
        for snap in batch:
            plan[snap.part_id] = snap
            plan.tokens[snap.part_id] = (self.binding(snap.path) or {}).get("token")
        return plan

    def review(self, paths):
        """Offer separate saved checkouts without auto-selecting unrelated work."""
        plan = self.plan(paths)
        for path, item in self.files.items():
            if not item["edit"] or item["part"] in plan:
                continue
            try:
                other = self.plan([path])
                if any(plan[k].path != other[k].path for k in plan.keys() & other.keys()):
                    raise ValueError("Conflicting copies")
            except (OSError, ValueError, RuntimeError):
                plan.unavailable.append(Path(path).name)
                continue
            plan.optional.update(other.keys() - plan.keys())
            plan.update(other)
            plan.tokens.update(other.tokens)
        return plan

    def selected(self, snap):
        work = self.binding(snap.path)
        if work:
            if work["edit"]:
                return True
            return self.catalog.revision(work["revision"])["sha256"] != snap.sha256
        head = self.catalog.head(snap.part_id)
        return not head or head["sha256"] != snap.sha256 or head["disposition"] == "abandoned"

    def _pin(self, parent, child, occurrence):
        c = self.catalog
        work = self.binding(child.path)
        if work:
            return work["revision"]
        base = self.binding(parent.path)
        previous = base["revision"] if base else parent.expected_head
        if previous:
            old = c.placements(previous).get(occurrence)
            if old and c.revision(old[1])["sha256"] == child.sha256:
                return old[1]
        matches = [r for r in c.history(child.part_id)
                   if r["sha256"] == child.sha256 and r["disposition"] != "abandoned"]
        if not matches:
            raise ValueError(f"Include {child.name} in this check-in or restore its checked-in copy")
        return matches[-1]["id"]

    def check_in(self, plan, chosen, project, note, *, title=None, reason=""):
        """chosen maps selected part IDs to individual change notes."""
        if not chosen:
            raise ValueError("Select at least one component")
        paths, pins, bases, tokens = [], {}, {}, {}
        for part in chosen:
            snap = plan[part]
            paths.append(snap.path)
            work = self.binding(snap.path)
            token = (work or {}).get("token")
            if plan.tokens.get(part) != token:
                raise ValueError("Checkout changed. Reopen Check In.")
            if token:
                tokens[part] = token
            if work:
                if work["expected"] != snap.expected_head:
                    raise ValueError(f"{snap.name} has a newer check-in. Review its history first.")
                if work["edit"] or work["revision"] != snap.expected_head:
                    bases[part] = work["revision"]
            for item in snap.placements:
                if item.child_part in chosen:
                    continue
                child = plan[item.child_part]
                pin = self._pin(snap, child, item.placement_id)
                if pins.setdefault(item.child_part, pin) != pin:
                    raise ValueError("The selected assemblies require different child revisions")
        batch = plm.prepare(self.catalog, paths, notes=chosen, pins=pins, bases=bases)
        for snap in batch:
            old = plan[snap.part_id]
            if old.path != snap.path or old.sha256 != snap.sha256 or old.expected_head != snap.expected_head:
                raise ValueError("A selected file or its history changed. Reopen Check In.")
        results = self.catalog.check_in(batch, note=note, project=project, title=title,
                                        reason=reason, checkouts=tokens)
        for snap in batch:
            rid = results[snap.part_id]
            self.files[str(snap.path)] = dict(part=snap.part_id, revision=rid, expected=rid, edit=False)
        self.sync_work()
        return results, self.saved()

    def release(self, ids, **kwargs):
        result = self.catalog.release(ids, **kwargs)
        for item in self.files.values():
            if not item["edit"] and item["revision"] in result:
                item["revision"] = item["expected"] = result[item["revision"]]
        return result, self.saved()

    def abandon(self, rid, note):
        self.catalog.abandon(rid, note=note)
        self.files = {k: v for k, v in self.files.items() if v["revision"] != rid}
        return self.saved()

    def updates(self, rid):
        result = {}
        for child in self.catalog.bom(rid):
            row = self.catalog.revision(child)
            current = self.catalog.effective(row["part_id"])
            if current and current["ordinal"] > row["ordinal"]:
                result[child] = current["id"]
        return result

    def replace_child(self, rid, old, new, note):
        """Change the parent pin in a draft without touching an assembly on disk."""
        c = self.catalog
        root, source, target = map(c.revision, (rid, old, new))
        if (old not in c.bom(rid) or source["part_id"] != target["part_id"]
                or source["document_uid"] != target["document_uid"] or target["draft"]):
            raise ValueError("Choose a compatible release of the same component")
        head = c.head(root["part_id"])
        with tempfile.TemporaryDirectory() as tmp:
            path = c.checkout(rid, Path(tmp) / "source")
            graph = self.graph(rid, path)
            direct = c.bom(rid)
            pins = {c.revision(key)["part_id"]: key for key in direct}
            snap, = plm.prepare(c, path, pins=pins)
            links = tuple(replace(p, revision_id=new) if p.revision_id == old else p for p in snap.placements)
            updated = replace(snap, expected_head=head["id"], based_on=rid, placements=links)
            # Verify the proposed relative graph with FreeCAD's native archive
            # validator before publishing a pin-only change.
            replacements = {p: c.checkout(new, Path(tmp) / str(uuid4()))
                            for p, key in graph.items() if key == old}
            external.archive_graph(path, replacements)
            result = c.check_in([updated], note=note)
        return result[root["part_id"]], self.saved()

    def package(self, rid, destination):
        """Export exactly the physical graph, independent of optional indexes."""
        return self.catalog.checkout(rid, destination)


def working_filename(value):
    # Keep the user-visible part name independent of OS restrictions and
    # FreeCAD's unique-open-filename constraint, including duplicate labels.
    stem = re.sub(r'[<>:"/\\|?*]', "_", value)[:60].strip(" .") or "Part"
    return f"{stem}-{uuid4().hex[:8]}.cadprt"


def open_owner(library, rid):
    filename = library.catalog.revision(rid)["filename"].casefold()
    for doc in App.listDocuments().values():
        if doc.FileName and Path(doc.FileName).name.casefold() == filename:
            library.verify_working(rid, doc.FileName)
            return doc
    return None


@contextmanager
def private_document(path, graph):
    before = set(App.listDocuments())
    try:
        yield document.open_document(path, hidden=True)
    finally:
        # Timestamp changes can dirty a temporary document during native restore.
        # Only close this checkout, and never a pre-existing editor.
        opened = {Path(d.FileName).resolve(): name for name, d in App.listDocuments().items()
                  if name not in before and d.FileName}
        for filename in graph:
            name = opened.get(filename)
            if name and name in App.listDocuments():
                App.closeDocument(name)


def inspect_shape(library, rid):
    """Return detached geometry without opening any vault file in CAD."""
    def detached(root):
        part = document.validate(root).Definitions[0]
        return part.Shape.copy() if not part.Shape.isNull() else None

    with tempfile.TemporaryDirectory() as tmp:
        path = library.catalog.checkout(rid, Path(tmp) / "inspection")
        existing = open_owner(library, rid)
        if existing:
            return detached(existing)
        graph = library.graph(rid, path)
        document.check_open_paths(graph)
        with private_document(path, graph) as doc:
            return detached(doc)
