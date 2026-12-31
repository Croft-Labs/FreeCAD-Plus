# SPDX-License-Identifier: LGPL-2.1-or-later
"""Per-profile PLM working files. Only explicit check-in publishes revisions."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import errno
import json
import os
import re
import shutil
import tempfile
from time import sleep
from uuid import uuid4
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

import FreeCAD as App

from croft_plm import digest, label
from . import document, external, file_contract, independent_files, naming, part_identity, plm


_PENDING_FOLDER = re.compile(r"[0-9a-f]{16}(?:/parent)*")


class _SnapshotSaveObserver:
    """Recognize the XLink timestamp touch without dismissing other parent edits."""

    def __init__(self, parents):
        self.comments = {parent: parent.Comment for parent in parents}
        self.touched = set()

    def slotChangedDocument(self, doc, prop):
        if prop == "Comment" and doc in self.comments and doc.Comment == self.comments[doc]:
            self.touched.add(doc)
        else:
            self.comments.pop(doc, None)

    def slotChangedObject(self, obj, prop):
        # Saving during sketch edit relays the child's refresh through
        # its instance and groups. These markers carry no assembly edit.
        if prop in ("_LinkTouched", "_GroupTouched"):
            return
        self.comments.pop(obj.Document, None)

    def slotCreatedObject(self, obj):
        self.comments.pop(obj.Document, None)

    slotDeletedObject = slotCreatedObject


def _save_snapshot_copy(doc, copy):
    # The checkout copy does not replace the linked file. PropertyXLink still
    # touches every owner's Comment as if its on-disk dependency had changed.
    if not App.GuiUp or not doc.InList:
        doc.saveCopy(str(copy))
        return

    import FreeCADGui as Gui
    clean = [parent for parent in doc.InList
             if not parent.HasPendingTransaction and not Gui.getDocument(parent.Name).Modified]
    observer = _SnapshotSaveObserver(clean)
    App.addDocumentObserver(observer)
    try:
        doc.saveCopy(str(copy))
    finally:
        App.removeDocumentObserver(observer)
    for parent in observer.touched.intersection(observer.comments):
        if not parent.HasPendingTransaction:
            Gui.getDocument(parent.Name).Modified = False


def _publish_collection(package, target, count):
    """Allow short-lived Windows readers to finish without rebuilding a snapshot."""
    from . import diagnostics

    # Windows can report access denied for a handle on *any* nested file.
    # Keep the existing atomic, no-replace rename. Never copy into the final
    # directory or pump GUI events while the save is in progress.
    delays = (0.05, 0.1, 0.2, 0.4, 0.8, 1.6, None)
    code = None
    try:
        for attempt, delay in enumerate(delays, 1):
            if os.path.lexists(target):
                raise FileExistsError("A collection with this name already exists. Choose a new name.")
            try:
                package.rename(target)
                break
            except OSError as exc:
                code = getattr(exc, "winerror", None)
                if (code not in (5, 32, 33) or delay is None
                        or os.path.lexists(target) or not package.is_dir()):
                    raise
                sleep(delay)
    except OSError as exc:
        diagnostics.report(str(exc), event="collection_publish_failed",
                           operation="Save Collection",
                           context=dict(revisions=count, attempts=attempt, winerror=code))
        raise
    if attempt > 1:
        diagnostics.report(f"Saved {count} revisions on attempt {attempt} after Windows error {code}.",
                           event="collection_publish_recovered", operation="Save Collection",
                           level="info", context=dict(revisions=count, attempts=attempt, winerror=code))


def check_snapshot_paths(graph, *, closing=()):
    """Check one filename per pinned revision before materializing a snapshot.

    Parallel folders may each contain the same excluded leaf. Native open
    separately checks every live path, including any reactivated component.
    """
    document.check_open_paths({(rid, path.name): path for path, rid in graph.items()}.values(),
                              closing=closing)


def normalized(path):
    return str(Path(path).resolve())


def next_label(head):
    return label(head["version"], head["draft"] + 1) if head else "V00-A"


class PartNumberConflict(ValueError):
    """Keep the New Part dialog open if the chosen number becomes unavailable."""


class Plan(dict):
    """A review binds selection to the checkout state observed when it opened."""
    def __init__(self):
        super().__init__()
        self.tokens = {}
        self.optional = set()
        self.unavailable = []
        self.conversion = None


class DraftRecoveryError(ValueError):
    def __init__(self, folder, cause):
        super().__init__(f"Draft could not be confirmed. Your tab is still open. "
                         f"Review the recovery files before retrying.\n{cause}")
        self.recovery_folder = folder


class Library:
    def __init__(self, catalog, prefs):
        self.catalog = catalog
        self.prefs = prefs
        self._pending_save_cleanup = {}
        # A recovered copy can share a workspace with a later catalog. Keep its
        # optional caches separate and rebuild active work from SQLite alone.
        workspace = catalog.workspace.replace("-", "")
        location = sha256(str(catalog.vault.database).encode("utf8")).hexdigest()[:24]
        original = "Original_" + workspace
        if not prefs.GetString(original, ""):
            prefs.SetString(original, location)
        suffix = workspace if prefs.GetString(original) == location else workspace + "_" + location
        self.key = "Work_" + suffix
        self.pending_key = "NewParts_" + suffix
        self.recent_key = "Recent_" + suffix
        self.files = {}
        self.recent = []

        def cache(key, default):
            raw = prefs.GetString(key, json.dumps(default))
            try:
                value = json.loads(raw)
                if isinstance(value, type(default)):
                    return value
            except ValueError:
                pass
            prefs.SetString("Invalid_" + key, raw)
            App.Console.PrintWarning("Croft PLM rebuilt an invalid local file list.\n")
            return default

        self.pending = {}
        for key, item in cache(self.pending_key, {}).items():
            if (not isinstance(item, dict) or (key != "parent" and not _PENDING_FOLDER.fullmatch(key))
                    or not all(isinstance(item.get(k), str) for k in ("file", "part", "uid", "label"))
                    or not re.fullmatch(r'[^<>:"/\\|?*]+-[0-9a-f]{8}\.cadprt', item["file"])):
                continue
            try:
                file_contract.PartIdentity(item["part"], item["uid"])
            except ValueError:
                continue
            if not catalog.head(item["part"]):
                self.pending[key] = item
        for path, item in cache(self.key, {}).items():
            if not isinstance(item, dict) or not Path(path).is_absolute():
                continue
            if not all(isinstance(item.get(k), str) for k in ("part", "revision", "expected")):
                continue
            try:
                if any(catalog.revision(item[k])["part_id"] != item["part"]
                       for k in ("revision", "expected")):
                    continue
            except ValueError:
                continue
            self.files[path] = item
        for rid in cache(self.recent_key, []):
            if isinstance(rid, str) and rid not in self.recent:
                try:
                    catalog.revision(rid)
                except ValueError:
                    continue
                self.recent.append(rid)
        self.recent = self.recent[:25]
        prefs.SetString(self.recent_key, json.dumps(self.recent))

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

    def track_new(self, path):
        """Remember only owners created by this catalog, until first check-in."""
        path = Path(path)
        # A checkout can add one or more parent/ levels for sibling XLinks.
        key = path.parent.relative_to(self.working).as_posix()
        if not _PENDING_FOLDER.fullmatch(key):
            raise ValueError("Unexpected new part working folder.")
        header = external.archive_graph(path)[path.resolve()]
        number, name = header["display"]
        self.pending[key] = dict(file=path.name, part=header["part_id"],
            uid=header["uid"], label=f"{number}    /    {name}")
        self.persist()
        return path

    def _legacy_owner(self, filename):
        """Older duplicates saved only 'parent'. Never guess between copies."""
        matches = []
        for root in self.working.iterdir():
            if not re.fullmatch("[0-9a-f]{16}", root.name):
                continue
            folder = root / "parent"
            while (folder.resolve() == folder and not folder.is_relative_to(self.catalog.vault.root)
                   and folder.is_dir()):
                candidate = folder / filename
                if candidate.is_file():
                    matches.append(candidate)
                folder = folder / "parent"
        if len(matches) != 1:
            raise ValueError("Cannot uniquely locate the original working file. Restore it before resuming.")
        return matches[0]

    def _pending_path(self, key, item):
        path = (self._legacy_owner(item["file"]) if key == "parent"
                else self.working / key / item["file"])
        if (path.resolve() != path or not path.is_relative_to(self.working)
                or path.is_relative_to(self.catalog.vault.root) or not path.is_file()):
            raise ValueError("The original working file is unavailable. Restore it before resuming.")
        return path

    def _pending_parts(self):
        """Read the last saved display values without opening or rebinding a draft."""
        from . import diagnostics
        self.catalog.vault.bind(self.catalog.workspace)
        for key, item in self.pending.items():
            if self.catalog.head(item["part"]):
                continue
            try:
                path = self._pending_path(key, item)
                header = external.archive_graph(path)[path]
                if (header.get("part_id"), header["uid"]) != (item["part"], item["uid"]):
                    raise ValueError("Working file identity mismatch")
                number, name = header["display"]
                label = f"{number}    /    {name}"
            except (OSError, ValueError, BadZipFile, ParseError, KeyError, RuntimeError) as error:
                # Keep the recovery entry selectable. Resume performs full validation
                # again and reports the reason if the owner is still unavailable.
                diagnostics.report("Could not verify saved draft. Showing the original label.",
                                   event="plus_pending_label_unavailable", operation="Resume New",
                                   level="warning", context={"reason": type(error).__name__})
                label = item["label"]
                number, _, name = label.partition("    /    ")
            yield key, label, number, name

    def pending_labels(self):
        for key, label, _, _ in self._pending_parts():
            yield key, label

    def pending_numbers(self):
        return {naming.key(number): name for _, _, number, name in self._pending_parts()}

    def number_problem(self, number, pending):
        """Preflight only. The catalog includes numbers kept by older revisions."""
        if not number or not number.isprintable():
            return "Enter a part number without control characters."
        row = self.catalog.by_number(number)
        if row:
            return f"In use by {row['part_name']}. Enter another number."
        key = naming.key(number)
        if key in pending:
            return f"In use by {pending[key]} awaiting first check-in. Enter another number."
        if part_identity.reserved_locally(number):
            return "Already assigned to another part. Enter another number."
        return ""

    def suggest_number(self, pending):
        for _ in range(16):
            proposal = part_identity.InitialNumber()
            if not self.number_problem(proposal.value, pending):
                return proposal
        raise ValueError("Could not generate an unused part number. Try again.")

    def resume_new(self, key):
        self.catalog.vault.bind(self.catalog.workspace)
        item = self.pending.get(key)
        if not item or self.catalog.head(item["part"]):
            raise ValueError("This part is no longer awaiting its first check-in.")
        path = self._pending_path(key, item)
        expected = file_contract.PartIdentity(item["part"], item["uid"])
        doc = document.open_document(path, expected=expected)
        if key == "parent":
            self.pending[path.parent.relative_to(self.working).as_posix()] = self.pending.pop(key)
            self.persist()
        return doc

    def new_part(self, name="", number="", *, suggestion=None, procurement=None):
        """Save a local owner immediately. Publishing a snapshot remains explicit."""
        from dataclasses import replace
        from . import procurement as buying
        record = procurement or buying.Record()
        pending = self.pending_numbers()
        if number:
            initial = part_identity.InitialNumber(number)
        elif self.prefs.GetBool("Auto", True):
            initial = suggestion or self.suggest_number(pending)
        else:
            raise PartNumberConflict("Enter a part number.")
        try:
            composite = record.number(self.catalog,initial.value)
        except ValueError as error:
            raise PartNumberConflict(str(error)) from error
        if composite!=initial.value:
            initial = part_identity.InitialNumber(composite)
        name = name.strip() or initial.value
        if not name.isprintable():
            raise ValueError("Enter a part name without control characters.")
        problem = self.number_problem(initial.value, pending)
        if problem:
            raise PartNumberConflict(problem)
        folder = self.folder()
        previous = App.ActiveDocument
        doc = document.new_document(name, split=True, initial_number=initial)
        try:
            owner = document.validate(doc).Definitions[0]
            if part_identity.number(owner) != initial.value:
                raise ValueError("The new document could not retain the chosen part number.")
            file = working_filename(initial.value)
            target = folder / file
            document.check_open_paths([target])
            # A second writer may have claimed the number during document creation.
            if self.catalog.by_number(initial.value):
                raise PartNumberConflict("This number was just assigned. Enter another number.")
            try:
                part_identity.check_number(owner, initial.value)
            except ValueError as error:
                raise PartNumberConflict(str(error)) from error
            folder.mkdir()
            document.save_document(doc, target)
            if record.source:
                from . import hierarchy,display
                source = self.placement_source(record.source,owner)
                if source.PlusPartId != self.catalog.revision(record.source)['part_id']:
                    raise ValueError("The source identity changed. Select its revision again.")
                link = hierarchy.add_child(owner,source)
                display.set_state(owner,link,part_type='Reference')
                record = replace(record,occurrence=link.PlusOccurrenceId)
                owner.Meta = {**owner.Meta, 'PlusPurchasedSource':part_identity.number(source)}
                doc.recompute()
                document.save_document(doc)
            buying.save(self.catalog, owner.PlusPartId, record)
            self.track_new(target)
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
            return self.track_new(independent_files.copy_part(existing, folder / filename, part_name=name))

        # Work in private staging until the independent copy has been verified.
        # Publish its dependencies beside it without a second copy of the source owner.
        with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
            stage = Path(tmp) / "copy"
            source = self.catalog.checkout(rid, stage)
            graph = self.graph(rid, source)
            check_snapshot_paths(graph)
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
        return self.track_new(path)

    def persist(self):
        self.prefs.SetString(self.key, json.dumps(self.files, ensure_ascii=False))
        self.prefs.SetString(self.pending_key, json.dumps(self.pending, ensure_ascii=False))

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
            path = Path(path).resolve()
            code = digest(path)
            hashes = {path: code}
            for row in reversed(self.catalog.history(part)):
                if row["sha256"] != code or row["disposition"] == "abandoned":
                    continue
                # The same parent archive can have several different sets of pins.
                for filename, key in self.graph(row["id"], path).items():
                    if not filename.is_file():
                        break
                    if filename not in hashes:
                        hashes[filename] = digest(filename)
                    if hashes[filename] != self.catalog.revision(key)["sha256"]:
                        break
                else:
                    return row
            return None
        return head

    def graph(self, revision, path, *, configuration=None):
        result = {}
        source = configuration or self.catalog

        def visit(rid, filename):
            filename = filename.resolve()
            if filename in result:
                if result[filename] != rid:
                    raise ValueError("Conflicting checkout paths")
                return
            result[filename] = rid
            for relative, child in source.placements(rid).values():
                visit(child, filename.parent / relative)
        visit(revision, Path(path))
        return result

    def checkout(self, revision, destination, *, edit_part=None, configuration=None):
        part = self.catalog.revision(revision)["part_id"]
        if part in self.catalog.checkouts():
            raise ValueError("Already checked out. Resume or end the existing checkout first.")
        path = (configuration or self.catalog).checkout(revision, destination)
        if configuration:
            self.validate_snapshot(revision, path, configuration=configuration)
        self.bind(revision, path, edit_part, configuration=configuration)
        return path

    @staticmethod
    def checkout_digest(path, row):
        try:
            return digest(path)
        except FileNotFoundError as error:
            raise ValueError(f"Working copy missing for {row['part_number']}. "
                             f"Restore the file at {path} and try again.") from error
        except OSError as error:
            raise ValueError(f"Cannot read the working copy of {row['part_number']}. "
                             f"Check access to {path} and try again.") from error

    def verify_resumed_snapshot(self, graph, edits):
        """A matching revision graph can still have different local checkout bytes."""
        active = self.catalog.checkouts()
        for source, revision in graph.items():
            row = self.catalog.revision(revision)
            work = active.get(row["part_id"])
            current = None
            if work and work["actor_id"] == self.catalog.actor and work["revision_id"] == revision:
                path = Path(work["working_path"]).resolve()
                current = (revision, (path, self.checkout_digest(path, row), work["id"]))
            if edits.get(source) != current:
                raise ValueError(f"The checkout changed for {row['part_number']} while this assembly was open. "
                                 "Review your open edits, then close and reopen the project.")

    def resume_snapshot(self, graph, *, configuration=None):
        """Overlay owned edits only on a private project copy, never the vault."""
        active = self.catalog.checkouts()
        edits = {}
        for source, revision in graph.items():
            row = self.catalog.revision(revision)
            work = active.get(row["part_id"])
            if not work or work["actor_id"] != self.catalog.actor or work["revision_id"] != revision:
                continue
            path = Path(work["working_path"]).resolve()
            if any(d.FileName and Path(d.FileName).resolve() == path for d in App.listDocuments().values()):
                raise ValueError(f"Close the separate working copy of {row['part_number']} before resuming here.")
            before = self.checkout_digest(path, row)
            files = external.archive_graph(path, include_excluded=True)
            expected = self.graph(revision, path, configuration=configuration)
            header = files[path]
            if (header.get("part_id") != row["part_id"] or header["uid"] != row["document_uid"]
                    or not files.keys() <= expected.keys()):
                raise ValueError("Review the working copy identity and links before opening this project.")
            if before != row["sha256"]:
                if path.name != source.name:
                    raise ValueError("Resume the renamed checkout separately.")
                shutil.copyfile(path, source)
                if digest(source) != before:
                    raise ValueError("The checkout changed while opening the project.")
            edits[source] = (revision, (path, before, work["id"]))
        return edits

    def _retry_save_cleanup(self):
        """Only retry this session's failed deletions, never scan working folders."""
        for stage, (identity, checksum) in list(self._pending_save_cleanup.items()):
            try:
                if (not stage.is_symlink() and os.path.samestat(stage.stat(), identity)
                        and digest(stage) == checksum):
                    stage.unlink()
            except FileNotFoundError:
                pass
            except OSError:
                continue
            del self._pending_save_cleanup[stage]

    def snapshot_conflict(self, row, previous):
        """Return a reason and an optional reviewed checkout for an explicit draft."""
        part = row["part_id"]
        head = self.catalog.head(part)
        if not head:
            return "The component is unavailable. Review its revision history.", None
        if head["id"] != row["id"]:
            return f"{head['label']} is now current. Review the newer revision before checking in.", None
        active = self.catalog.checkouts().get(part)
        if active is None:
            if previous is None:
                return None
            return "The checkout ended while this tab was open.", None
        if active["actor_id"] != self.catalog.actor:
            return "Another user has this component checked out.", None
        if active["revision_id"] != row["id"] or active["expected_id"] != head["id"]:
            return "The working copy is based on a different revision.", None
        path = Path(active["working_path"])
        if (path.resolve() != path or not path.is_relative_to(self.working)
                or path.is_relative_to(self.catalog.vault.root)):
            return "Review the working copy location before checking in.", None
        if self._checkout_open(path):
            return "The working copy is open separately.", None
        try:
            fingerprint = self.checkout_digest(path, row)
        except ValueError as error:
            return str(error), None
        ticket = (path, fingerprint, active["id"])
        if previous and (previous[0], previous[2]) != (path, active["id"]):
            return "The checkout was replaced while this tab was open.", None
        if fingerprint != (previous[1] if previous else row["sha256"]):
            return "Your open edits differ from your PLM working copy.", ticket
        return None

    @staticmethod
    def _checkout_open(path):
        return any(doc.FileName and Path(doc.FileName).resolve() == path
                   for doc in App.listDocuments().values())

    def recovery_folder(self):
        # Keep these editable archives out of both the vault and the checkout list.
        location = self.working.parent / "Recovery"
        if location.resolve() != location or location.is_relative_to(self.catalog.vault.root):
            raise ValueError("Choose a local recovery location outside the vault.")
        folder = location / uuid4().hex[:16]
        folder.mkdir(parents=True)
        return folder

    @staticmethod
    def _recovery_archive(source, folder, *, doc=None):
        """Preserve the owner and the relative layout of its saved references."""
        from .assembly_bundle import relocated_part

        source = Path(source).resolve(strict=True)
        graph = external.archive_graph(source, include_excluded=True)
        root = Path(os.path.commonpath([p.parent for p in graph]))
        links = {path: folder / path.relative_to(root) for path in graph}
        target = links[source]
        for original, destination in links.items():
            destination.parent.mkdir(parents=True, exist_ok=True)
            if original == source and doc is not None:
                continue
            code = digest(original)
            shutil.copyfile(original, destination)
            if digest(destination) != code or digest(original) != code:
                raise ValueError(f"{original.name} changed during recovery. Retry Save.")
        if doc is not None:
            if doc.Partial or doc.Restoring or doc.HasPendingTransaction or App.getActiveTransaction():
                raise ValueError("Finish the current edit before saving a recovery copy.")
            with tempfile.TemporaryDirectory(dir=folder) as temp:
                copy = Path(temp) / source.name
                doc.recompute()
                _save_snapshot_copy(doc, copy)
                with relocated_part(copy, target, links, source_directory=source.parent) as saved:
                    shutil.copyfile(saved, target)
        restored = external.archive_graph(target, include_excluded=True)
        if (restored[target]["uid"] != graph[source]["uid"]
                or restored[target].get("part_id") != graph[source].get("part_id")
                or not restored.keys() <= set(links.values())):
            raise ValueError("Could not verify the recovery file and its links.")
        return target

    def recover_snapshot(self, doc, row, previous, ticket, note, configuration):
        """Preserve both versions before using the ordinary guarded Save and Check In."""
        folder = self.recovery_folder()
        current = self._recovery_archive(doc.FileName, folder / "Current", doc=doc)
        if ticket is None:
            return None, current, ""
        part, revision = row["part_id"], row["id"]
        path, fingerprint, token = ticket
        try:
            conflict = self.snapshot_conflict(row, previous)
            if not conflict or conflict[1] != ticket:
                raise ValueError("The checkout changed. Review the current working copy and try again.")
            prior = self._recovery_archive(path, folder / "Previous")
            header = external.archive_graph(prior, include_excluded=True)[prior]
            if header.get("part_id") != part or header["uid"] != row["document_uid"]:
                raise ValueError("The working copy belongs to another component. Review its identity.")
            if digest(prior) != fingerprint:
                raise ValueError("The working copy changed during backup. Retry Save.")
            saved = self.save_snapshot_edit(
                doc, revision, revision, previous=ticket, configuration=configuration, prepared=current)
            try:
                plan = self.plan([path])
                if (plan.tokens.get(part) != token or plan[part].sha256 != saved[1]
                        or plan[part].expected_head != revision):
                    raise ValueError("The working copy or revision changed. Review it before retrying.")
                results, warning = self.check_in(plan, {part: note}, None, note)
            except Exception:
                # A committed check-in can still raise during local cache refresh.
                # Never roll back a newer checkout or an external file change.
                if part in self.catalog.checkouts():
                    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
                        restore = Path(temp) / path.name
                        shutil.copyfile(prior, restore)
                        with self.catalog.guard_checkout(part, revision, revision, token, path):
                            if digest(path) == saved[1] and digest(restore) == fingerprint:
                                os.replace(restore, path)
                raise
        except Exception as error:
            raise DraftRecoveryError(folder, error) from error
        return results[part], prior, warning

    def save_snapshot_edit(self, doc, revision, head, *, previous=None, configuration=None, prepared=None):
        """Write the live owner into its checkout while its read-only tab stays open."""
        from .assembly_bundle import relocated_part

        if doc.Partial or doc.Restoring or doc.HasPendingTransaction or App.getActiveTransaction():
            raise ValueError("Finish the current edit before saving this component.")
        source = Path(doc.FileName).resolve(strict=True)
        root = document.validate(doc)
        row = self.catalog.revision(revision)
        part = row["part_id"]
        if root.Definitions[0].PlusPartId != part or str(doc.Uid) != row["document_uid"]:
            raise ValueError("The live document does not match the selected PLM component.")
        if self.catalog.head(part)["id"] != head:
            raise ValueError("The component has a newer revision. Review its change history first.")
        active = self.catalog.checkouts().get(part)
        if previous is None and active:
            if (active["actor_id"] != self.catalog.actor or active["revision_id"] != revision
                    or self.checkout_digest(Path(active["working_path"]), row) != row["sha256"]):
                raise ValueError("Resume the latest working copy before saving these edits.")
            previous = (Path(active["working_path"]).resolve(), row["sha256"], active["id"])
        if previous is None:
            folder = self.folder()
            path = (configuration or self.catalog).checkout(revision, folder)
            fingerprint = digest(path)
        else:
            path, fingerprint, token = previous
            if (not active or active["id"] != token or active["revision_id"] != revision
                    or active["expected_id"] != head or Path(active["working_path"]).resolve() != path):
                raise ValueError("The checkout changed. Resume the working copy before saving.")
            folder = path.parent
        if self._checkout_open(path):
            raise ValueError("The working copy is open separately. Close it before saving here.")
        if self.checkout_digest(path, row) != fingerprint:
            raise ValueError("The working copy changed on disk. Open it to review those changes.")

        originals = self.graph(revision, source, configuration=configuration)
        working = self.graph(revision, path, configuration=configuration)
        links = {original: (path.parent / os.path.relpath(original, source.parent)).resolve()
                 for original in originals}
        if {target: originals[original] for original, target in links.items()} != working:
            raise ValueError("The checkout could not preserve the original dependency paths.")

        def verify_dependencies():
            for target, key in working.items():
                if target == path:
                    continue
                dependency = self.catalog.revision(key)
                if self.checkout_digest(target, dependency) != dependency["sha256"]:
                    raise ValueError("A dependency in the working copy changed. Review it before saving.")

        verify_dependencies()

        # Stage beside the destination so validation sees the same relative links
        # as the final file. Save Copy keeps the live child's filename and links.
        stage = path.with_name(f".checkout-save-{uuid4().hex}.cadprt")
        self._retry_save_cleanup()
        acquired = None
        saved_hash = None
        try:
            with tempfile.TemporaryDirectory(dir=folder) as temporary:
                copy = Path(temporary) / path.name
                if prepared is None:
                    doc.recompute()
                    _save_snapshot_copy(doc, copy)
                else:
                    # Recovery preserves relative paths. Publish the exact reviewed edits.
                    shutil.copyfile(prepared, copy)
                with relocated_part(copy, path, links, source_directory=source.parent) as relocated:
                    identity = None
                    try:
                        shutil.copyfile(relocated, stage)
                        identity = stage.stat()
                        graph = external.archive_graph(stage, include_excluded=True)
                        saved_hash = digest(stage)
                    except PermissionError as error:
                        if error.filename and Path(error.filename) not in (stage, relocated):
                            raise
                        # Only a completed copy can be matched to its source for
                        # deferred cleanup if an exclusive lock prevents validation.
                        if identity is not None:
                            saved_hash = digest(relocated)
                        raise ValueError(
                            f"Cannot prepare the save for {row['part_number']} at {path}. "
                            "Check file and folder permissions, then retry Save."
                        ) from error
                header = graph[stage]
                dependencies = graph.keys() - {stage}
                if (header.get("part_id") != part or header["uid"] != row["document_uid"]
                        or not dependencies <= working.keys() - {path}):
                    raise ValueError("The saved edit could not preserve the component identity and dependencies.")
                if previous is None:
                    self.bind(revision, path, expected_head=head, configuration=configuration)
                    acquired = self.binding(path)["token"]
                else:
                    acquired = token
                # Save Copy and link relocation can take long enough for another
                # process to replace a reference after the initial review.
                verify_dependencies()
                if self.checkout_digest(path, row) != fingerprint:
                    raise ValueError("The working copy changed while saving.")
                with self.catalog.guard_checkout(part, revision, head, acquired, path):
                    if prepared is not None and (self._checkout_open(path) or digest(path) != fingerprint):
                        raise ValueError("The working copy was opened or changed while saving.")
                    try:
                        os.replace(stage, path)
                    except PermissionError as error:
                        raise ValueError(
                            f"Cannot replace the working copy of {row['part_number']} at {path}. "
                            "Close any other app using the file, check write access, and retry Save."
                        ) from error
        except BaseException as error:
            if previous is None and acquired is not None:
                current = self.catalog.checkouts().get(part)
                if current and current["id"] == acquired:
                    self.catalog.end_work([acquired])
                    self.sync_work()
                    self.saved()
            if isinstance(error, OSError) and error.errno == errno.ENOSPC:
                raise ValueError(
                    f"Not enough disk space to save {row['part_number']} at {path}. "
                    "Free up space and retry Save."
                ) from error
            raise
        finally:
            # A sharing violation can block both replacement and cleanup.
            # Keep the original save error visible to the user.
            try:
                stage.unlink(missing_ok=True)
            except OSError as error:
                from . import diagnostics
                if saved_hash is not None:
                    self._pending_save_cleanup[stage] = (identity, saved_hash)
                diagnostics.report("Could not remove the temporary checkout save file.",
                                   event="plm_save_cleanup_failed", level="warning",
                                   context={"source_file": str(stage), "reason": str(error)})
        return path, saved_hash, acquired

    def placement_source(self, revision, owner):
        """Load an exact working graph for a link, without taking an edit checkout."""
        c = self.catalog
        row = c.revision(revision)
        if row["disposition"] == "abandoned":
            raise ValueError("Choose a revision that was not abandoned.")
        existing = open_owner(self, revision)
        if existing:
            # Identical CAD bytes can have different child revision pins.
            if (self.binding(existing.FileName) or {}).get("revision") != revision:
                raise ValueError("Close the other copy before placing this revision.")
            return document.validate(existing).Definitions[0]
        # Reuse only verified reference copies. Never write into the vault or
        # borrow another editor's checkout. The files must outlive the viewer.
        path = next((Path(p) for p, item in self.files.items()
                     if item.get("reference") and not item["edit"] and item["revision"] == revision
                     and Path(p).is_file() and Path(p).resolve().is_relative_to(self.working)), None)
        if path is None:
            folder = self.folder()
            layout = c.configuration(revision)
            check_snapshot_paths(self.graph(revision, folder / layout["root"]))
            path = c.checkout(revision, folder)
        graph = self.graph(revision, path)
        if any(not p.is_relative_to(self.working) or p.is_relative_to(c.vault.root) for p in graph):
            raise ValueError("The reference copy must stay in the local working directory.")
        check_snapshot_paths(graph)
        self.validate_snapshot(revision, path)
        bindings = {}
        for file, key in graph.items():
            part = c.revision(key)["part_id"]
            if (self.binding(file) or {}).get("edit"):
                raise ValueError("A source file is being edited. Finish that checkout first.")
            bindings[str(file)] = dict(part=part, revision=key, expected=c.head(part)["id"],
                                       edit=False, reference=True)
        source = external.open_catalog(owner.Document, path)
        self.files.update(bindings)
        self.persist()
        return document.validate(source).Definitions[0]

    def verify_working(self, revision, path, *, configuration=None):
        expected = self.graph(revision, Path(path), configuration=configuration)
        if set(expected) != set(external.archive_graph(path, include_excluded=True)):
            raise ValueError("Close the open assembly before switching revisions.")
        plm._saved(expected)
        if any(digest(p) != self.catalog.revision(key)["sha256"] for p, key in expected.items()):
            raise ValueError("The open files differ from this snapshot. Save your work and close them first.")
        return expected

    def bind(self, revision, path, edit_part=None, *, expected_head=None, configuration=None):
        c = self.catalog
        graph = self.verify_working(revision, path, configuration=configuration)
        editing = {revision}
        if edit_part:
            children = {key for key in graph.values() if c.revision(key)["part_id"] == edit_part}
            if not children:
                raise ValueError("Component is not in the selected assembly revision")
            if revision not in children:
                editing.update(children)
                dependencies = (configuration or c).dependency_graph(revision)
                editing.update(c.affected_assemblies(dependencies, children))
        pending, entries = {}, []
        for filename, rid in graph.items():
            part = c.revision(rid)["part_id"]
            head = c.head(part)["id"]
            if rid == revision and expected_head is not None:
                head = expected_head
            if rid in editing:
                entries.append((filename, rid, head))
            pending[str(filename)] = dict(part=part, revision=rid, expected=head, edit=False)
            if configuration and rid in configuration.changed_owners and rid not in editing:
                pending[str(filename)]["updated_children"] = True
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
            if snap.part_id in plan:
                previous = self.binding(plan[snap.part_id].path) or {}
                current = self.binding(snap.path) or {}
                if (previous.get("edit") or current.get("edit")
                        or previous.get("revision") != current.get("revision")):
                    raise ValueError("Multiple working copies of one part in a change set")
            plan[snap.part_id] = snap
            plan.tokens[snap.part_id] = (self.binding(snap.path) or {}).get("token")
        return plan

    def import_plan(self, paths):
        maps = [Path(p) for p in paths if Path(p).suffix.lower() == ".json"]
        if not maps:
            return self.plan(paths)
        if len(paths) != 1:
            raise ValueError("Review one conversion map at a time.")
        manifest = maps[0].resolve()
        code = digest(manifest)
        records = plm.conversion_sources(manifest)
        plan = self.plan(list(records))
        plm.verify_conversion(records, plan.values())
        active = self.catalog.checkouts()
        for snap in plan.values():
            if snap.part_id in active:
                raise ValueError(f"{snap.number} is checked out. Finish the checkout first.")
            if snap.expected_head:
                head = self.catalog.revision(snap.expected_head)
                pins = {item.placement_id: (item.locator, plan[item.child_part].expected_head)
                        for item in snap.placements}
                if (head["sha256"] != snap.sha256 or head["document_uid"] != snap.document_uid
                        or self.catalog.placements(snap.expected_head) != pins):
                    raise ValueError(f"{snap.number} has newer work. Review the current revision first.")
        plan.conversion = manifest, code
        self.verify_import(plan)
        return plan

    def verify_import(self, plan):
        if plan.conversion:
            manifest, code = plan.conversion
            if digest(manifest) != code:
                raise ValueError("Conversion map changed. Reopen Import.")
            records = plm.conversion_sources(manifest)
            plm.verify_conversion(records, plan.values())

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
            if work.get("updated_children"):
                raise ValueError(f"Include {child.number} and its updated subassemblies in Check In "
                                 "to record the latest component revisions.")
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
        self.verify_import(plan)
        from . import procurement
        records=procurement.read(self.catalog)
        paths, pins, bases, tokens = [], {}, {}, {}
        for part in chosen:
            snap = plan[part]
            paths.append(snap.path)
            work = self.binding(snap.path)
            token = (work or {}).get("token")
            if work and work.get("reference") and not token:
                raise ValueError(f"Check out {snap.name} before checking in a reference copy.")
            if plan.tokens.get(part) != token:
                raise ValueError("Checkout changed. Reopen Check In.")
            if token:
                tokens[part] = token
            if work:
                if work["expected"] != snap.expected_head:
                    raise ValueError(f"{snap.name} has a newer check-in. Review its history first.")
                if work["edit"] or work["revision"] != snap.expected_head:
                    bases[part] = work["revision"]
            rec=records.get(part)
            if rec and rec.source:
                source=self.catalog.revision(rec.source)
                occurrence=next((p for p in snap.placements if p.placement_id==rec.occurrence),None)
                if (not occurrence or occurrence.child_part!=source['part_id'] or occurrence.child_part in chosen
                        or not procurement.source_pin(self.catalog,rec,self._pin(snap,plan[occurrence.child_part],rec.occurrence))):
                    raise ValueError('Restore the original purchased source and its exact revision before check-in.')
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
        self.pending = {k: v for k, v in self.pending.items() if v["part"] not in results}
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
        """Newer effective releases anywhere in the physical assembly."""
        return {old: targets[0] for old, targets in self.catalog.replacement_options(rid).items()}

    def review_heads(self, rid):
        c = self.catalog
        parts = {c.revision(k)["part_id"] for k, children in c.dependency_graph(rid).items() if children}
        return {part: c.head(part)["id"] for part in parts}

    def _validate_replacements(self, rid):
        """Validate one combined native layout before the SQLite change commits."""
        c = self.catalog
        with tempfile.TemporaryDirectory() as tmp:
            path = c.checkout(rid, Path(tmp) / "candidate")
            self.validate_snapshot(rid, path)

    def validate_snapshot(self, rid, path, *, configuration=None):
        """Cross-check all native owners, placement IDs and links before use."""
        c = self.catalog
        expected = self.graph(rid, path, configuration=configuration)
        batch = plm.prepare(c, path, include_dependencies=True)
        if {snap.path for snap in batch} != set(expected):
            raise ValueError("The native file dependencies differ from the proposed assembly.")
        for snap in batch:
            key = expected[snap.path]
            row = c.revision(key)
            edges = {occ: (relative, c.revision(child)["part_id"])
                     for occ, (relative, child) in (configuration or c).placements(key).items()}
            native = {p.placement_id: (p.locator, p.child_part) for p in snap.placements}
            if (snap.part_id != row["part_id"] or snap.document_uid != row["document_uid"]
                    or snap.sha256 != row["sha256"] or edges != native
                    or len(native) != len(snap.placements)):
                raise ValueError(f"Native links differ from the catalog for {snap.number}.")

    def replace_children(self, rid, replacements, note, *, expected_heads, current_only=False):
        drafts = self.catalog.replace_dependencies(
            rid, replacements, expected_heads, note=note, current_only=current_only,
            validate=self._validate_replacements)
        return drafts[rid], self.saved()

    def replace_child(self, rid, old, new, note):
        return self.replace_children(rid, {old: new}, note, expected_heads=self.review_heads(rid))

    def package(self, rid, destination):
        """Publish an exact validated configuration with a portable inventory."""
        return self.catalog.reconstruct(
            rid, destination, validate=lambda path: self.validate_snapshot(rid, path))

    @property
    def collection_directory(self):
        folder = self.catalog.vault.root / "collections"
        if folder.resolve() != folder:
            raise ValueError("Unexpected collection folder redirect.")
        return folder

    def saved_collections(self):
        """List PLM snapshots without loading linked CAD documents or touching their blobs."""
        directory = self.collection_directory
        if not directory.is_dir():
            return {}
        result = {}
        for folder in sorted(directory.iterdir(), key=lambda p: p.name.casefold()):
            index = folder / "revisions.json"
            native = folder / (folder.name + ".cadcol")
            if folder.name.startswith(".") or not index.is_file() or not native.is_file():
                continue
            if index.resolve() != index or native.resolve() != native:
                continue
            try:
                record = json.loads(index.read_text(encoding="utf-8"))
                if (isinstance(record, dict) and record.get("workspace") == self.catalog.workspace
                        and isinstance(record.get("revisions"), list) and record["revisions"]
                        and all(isinstance(key, str) for key in record["revisions"])
                        and record.get("sha256") == digest(native)):
                    result[folder.name] = tuple(record["revisions"])
            except (OSError, ValueError):
                continue
        return result

    def save_collection(self, name, revisions):
        """Export a portable native collection from immutable revisions, never live documents."""
        from . import collection_store
        from croft_plm.vault import locator
        name = name.strip()
        if not name or name.startswith(".") or name.endswith(".") or len(name) > 80:
            raise ValueError("Use a collection name of 1 to 80 characters without leading or trailing dots.")
        locator(name + ".cadprt", filename=True)
        ids = tuple(revisions)
        rows = [self.catalog.revision(key) for key in ids]
        if not rows or len({row["part_id"] for row in rows}) != len(rows):
            raise ValueError("List exactly one saved revision per component.")
        if any(row["disposition"] == "abandoned" for row in rows):
            raise ValueError("Exclude abandoned drafts before saving a collection.")
        self.catalog.vault.bind(self.catalog.workspace)
        folder = self.collection_directory
        folder.mkdir(exist_ok=True)
        target = folder / name
        if os.path.lexists(target):
            raise FileExistsError("A collection with this name already exists. Choose a new name.")
        # Reconstruct outside the vault. Only publish verified copies, never a
        # checkout, hard link or path back to a mutable working directory.
        with tempfile.TemporaryDirectory() as local, tempfile.TemporaryDirectory(
                dir=folder, prefix=".snapshot-") as staging:
            package = Path(staging) / "snapshot"
            package.mkdir()
            parts = []
            for i, rid in enumerate(ids, 1):
                source = Path(local) / str(i)
                root = self.package(rid, source)
                copy = package / f"{i:03d}"
                shutil.copytree(source, copy)
                member = copy / root.relative_to(source)
                for path, key in self.graph(rid, member).items():
                    if digest(path) != self.catalog.revision(key)["sha256"]:
                        raise ValueError("The collection copy differs from its saved revision.")
                parts.append(member)
            native = collection_store.create(package / (name + ".cadcol"), parts)
            index = dict(workspace=self.catalog.workspace, revisions=ids, sha256=digest(native.path))
            (package / "revisions.json").write_text(json.dumps(index), encoding="utf-8")
            _publish_collection(package, target, len(ids))
        return target / native.path.name


def working_filename(value):
    # Keep the user-visible part name independent of OS restrictions and
    # FreeCAD's unique-open-filename constraint, including duplicate labels.
    stem = re.sub(r'[<>:"/\\|?*]', "_", value)[:60].strip(" .") or "Part"
    return f"{stem}-{uuid4().hex[:8]}.cadprt"


def open_owner(library, rid, *, configuration=None):
    filename = library.catalog.revision(rid)["filename"].casefold()
    for doc in App.listDocuments().values():
        if doc.FileName and Path(doc.FileName).name.casefold() == filename:
            library.verify_working(rid, doc.FileName, configuration=configuration)
            return doc
    return None


@contextmanager
def private_document(path, graph, *, hidden=True):
    before = set(App.listDocuments())
    try:
        yield document.open_document(path, hidden=hidden)
    finally:
        # Timestamp changes can dirty a temporary document during native restore.
        # Only close this checkout, and never a pre-existing editor.
        opened = {Path(d.FileName).resolve(): name for name, d in App.listDocuments().items()
                  if name not in before and d.FileName}
        for filename in graph:
            name = opened.get(filename)
            if name and name in App.listDocuments():
                App.closeDocument(name)


def inspect_revision(library, rid, read, *, with_count=False, on_snapshot=None, configuration=None):
    """Read the pinned geometry and appearance before closing the private files."""
    def detached(root):
        part = document.validate(root).Definitions[0]
        result = read(part)
        if with_count:
            from . import assembly
            return result, assembly.counts([part])[part]
        return result

    existing = open_owner(library, rid, configuration=configuration)
    if existing:
        return detached(existing)
    with tempfile.TemporaryDirectory() as tmp:
        path = (configuration or library.catalog).checkout(rid, Path(tmp) / "inspection")
        library.validate_snapshot(rid, path, configuration=configuration)
        graph = library.graph(rid, path, configuration=configuration)
        check_snapshot_paths(graph)
        with private_document(path, graph) as doc:
            result = detached(doc)
        if on_snapshot is not None:
            on_snapshot(result)
        return result


def inspect_shape(library, rid, *, with_count=False):
    """Return detached geometry without opening any vault file in CAD."""
    def shape_of(part):
        shape = getattr(part, "Shape", None)
        if shape is None:
            import Part
            shape = Part.getShape(part)
        return shape.copy() if shape is not None and not shape.isNull() else None

    return inspect_revision(library, rid, shape_of, with_count=with_count)
