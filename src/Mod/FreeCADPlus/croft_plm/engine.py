# SPDX-License-Identifier: LGPL-2.1-or-later
"""Single-writer revision service shared by optional CAD and downstream clients."""
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime, timezone
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
import posixpath
import sqlite3
import unicodedata
from uuid import UUID, uuid4

from . import schema
from .vault import Vault, _standalone, check_db, digest, locator, resolve_paths, catalog_lease


def _id():
    return str(uuid4())


def _now():
    return datetime.now(timezone.utc).isoformat()


def _day(value):
    if value is None:
        return date.today().isoformat()
    return date.fromisoformat(str(value)).isoformat()


def _key(number):
    return unicodedata.normalize("NFC", number.strip()).casefold()


def _uuid(value):
    parsed = UUID(value)
    if not parsed.int or str(parsed) != value:
        raise ValueError("Expected a permanent UUID")


def label(version, draft=0):
    suffix = ""
    while draft > 0:
        draft, letter = divmod(draft - 1, 26)
        suffix = chr(65 + letter) + suffix
    return f"V{version:02}" + ("-" + suffix if suffix else "")


@dataclass(frozen=True)
class Placement:
    placement_id: str
    locator: str
    child_part: str
    # None resolves only within this same explicitly submitted change set.
    revision_id: str | None = None


@dataclass(frozen=True)
class Snapshot:
    part_id: str
    auto_number: str
    number: str
    name: str
    document_uid: str
    path: Path
    sha256: str
    expected_head: str | None
    placements: tuple[Placement, ...] = ()
    note: str = ""
    based_on: str | None = None
    dependencies: tuple[tuple[Path, str], ...] = ()


class Catalog:
    """Open explicitly. Importing this package never creates a database or vault."""

    def __init__(self, database, vault, *, owner="Local owner"):
        self.vault = Vault(vault, database)
        path = self.vault.database
        path.parent.mkdir(parents=True, exist_ok=True)
        new = not path.exists()
        if new and self.vault.root.exists() and any(self.vault.root.iterdir()):
            raise ValueError("Choose an empty vault or restore an existing backup")
        if new:
            _standalone(path)
            path.touch(exist_ok=False)
        self._db = db = sqlite3.connect(path, isolation_level=None, timeout=5)
        db.row_factory = sqlite3.Row
        self._dirty = False
        self._lease = None
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA recursive_triggers=ON")
            if new:
                self.workspace, self.actor = _id(), _id()
                self._lease = catalog_lease(self.workspace, path)
                if not self._lease:
                    raise ValueError("Could not reserve the new catalog")
                db.executescript("BEGIN IMMEDIATE;\n" + schema.SCHEMA + schema.PROJECTS + schema.WORKFLOW
                                 + schema.EFFECTIVITY + schema.WORKSPACE + schema.SLICER)
                db.execute(f"PRAGMA application_id={schema.APPLICATION_ID}")
                db.execute(f"PRAGMA user_version={schema.VERSION}")
                db.execute("INSERT INTO workspace VALUES (?,?)", (self.workspace, _now()))
                db.execute("INSERT INTO actor VALUES (?,?)", (self.actor, owner.strip()))
                db.execute("INSERT INTO membership VALUES (?,?,'owner')", (self.workspace, self.actor))
                self.vault.bind(self.workspace, create=True)
                db.commit()
                self._dirty = True
            else:
                self.workspace = check_db(db)
                self.vault.bind(self.workspace)
                self._lease = catalog_lease(self.workspace, path)
                version = db.execute("PRAGMA user_version").fetchone()[0]
                if version < schema.VERSION:
                    if not self._lease:
                        raise ValueError("Close clients using a different copy before upgrading")
                    self.vault.verify_catalog(db)
                    self.vault.backup(db)
                    migration = (schema.PROJECTS if version == 1 else "")
                    if version < 3:
                        migration += schema.WORKFLOW
                    if version < 4:
                        migration += schema.EFFECTIVITY
                    if version < 5:
                        migration += schema.WORKSPACE
                    migration += schema.SLICER
                    db.executescript("BEGIN IMMEDIATE;\n" + migration)
                    db.execute(f"PRAGMA user_version={schema.VERSION}")
                    if check_db(db) != self.workspace:
                        raise ValueError("Migration changed workspace identity")
                    db.commit()
                    self._dirty = True
                self.actor = db.execute("SELECT actor_id FROM membership WHERE role='owner'").fetchone()[0]
            if self._lease:
                db.execute("PRAGMA journal_mode=WAL")
            else:
                db.execute("PRAGMA query_only=ON")
            db.execute("PRAGMA synchronous=FULL")
        except BaseException:
            db.close()
            if self._lease:
                self._lease.close()
            if new and not path.stat().st_size:
                path.unlink()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self):
        if self._db is None:
            return
        try:
            if self._dirty:
                self.backup()
        finally:
            self._db.close()
            self._db = None
            if self._lease:
                self._lease.close()

    @property
    def read_only(self):
        return not self._lease or self._lease.closed

    def require_writer(self):
        if self.read_only:
            raise ValueError("Read-only recovery copy. Close both applications and reconnect to the same catalog.")
        if self._db.execute("PRAGMA user_version").fetchone()[0] != schema.VERSION:
            raise ValueError("Catalog schema changed. Reopen both applications.")

    def backup(self):
        self.vault.bind(self.workspace)
        result = self.vault.backup(self._db)
        self._dirty = False
        return result

    def verify(self):
        self.vault.verify_catalog(self._db)

    @contextmanager
    def _change(self, operation, note, title=None, reason=""):
        self.require_writer()
        self.vault.bind(self.workspace)
        change = _id()
        db = self._db
        db.execute("BEGIN IMMEDIATE")
        try:
            db.execute("INSERT INTO change_set VALUES (?,?,?,?,?,?)",
                       (change, self.workspace, self.actor, operation, _now(), note))
            db.execute("INSERT INTO change_detail(change_id,title,reason) VALUES (?,?,?)",
                       (change, note if title is None else title, reason))
            yield change
            if db.in_transaction:
                db.commit()
                self._dirty = True
        except BaseException:
            db.rollback()
            raise

    def revision(self, revision_id):
        row = self._db.execute("SELECT * FROM history WHERE id=?", (revision_id,)).fetchone()
        if not row:
            raise ValueError("Unknown revision")
        return dict(row, label=label(row["version"], row["draft"]))

    def _find(self, part_id, condition="1", args=()):
        row = self._db.execute(f"SELECT id FROM history WHERE part_id=? AND {condition} "
                               "ORDER BY ordinal DESC LIMIT 1", (part_id, *args)).fetchone()
        return self.revision(row[0]) if row else None

    def head(self, part_id):
        """Latest recorded revision, including an abandoned tip for stale-write checks."""
        return self._find(part_id)

    def effective(self, part_id, on=None):
        day = _day(on)
        return self._find(part_id, "draft=0 AND effective_from<=? AND (ended_on IS NULL OR ended_on>?)",
                          (day, day))

    def by_number(self, number):
        """Look up current or historically reserved numbers."""
        row = self._db.execute("SELECT part_id FROM number_reservation WHERE number_key=?",
                               (_key(number),)).fetchone()
        return self.head(row[0]) if row else None

    def status(self, revision_id, on=None):
        row = self.revision(revision_id)
        if row["draft"]:
            if row["disposition"]:
                return row["disposition"]
            if self._find(row["part_id"], "draft=0 AND base_id=?", (revision_id,)):
                return "promoted"
            return "in_work" if self.head(row["part_id"])["id"] == revision_id else "superseded"
        day = _day(on)
        if day < row["effective_from"]:
            return "scheduled"
        if row["ended_on"] and day >= row["ended_on"]:
            return "obsolete"
        return "released"

    def history(self, part_id):
        return [self.revision(row[0]) for row in self._db.execute(
            "SELECT id FROM revision WHERE part_id=? ORDER BY ordinal", (part_id,))]

    def changes(self, part_id=None):
        sql = """
        SELECT c.*, d.title, d.reason, printf('CS-%06d',d.sequence) AS number, event.part_id, event.revision_id, event.action, event.part_note
        FROM change_set c JOIN change_detail d ON d.change_id=c.id JOIN (
            SELECT part_id,id AS revision_id,change_id,CASE WHEN draft=0 THEN 'released'
                ELSE 'checked_in' END AS action,note AS part_note FROM revision
            UNION ALL
            SELECT r.part_id,r.id,d.change_id,d.kind,d.note FROM disposition d
                JOIN revision r ON r.id=d.revision_id WHERE d.change_id<>r.change_id
            UNION ALL
            SELECT r.part_id,r.id,e.change_id,'obsolete',e.note FROM earlier_end e
                JOIN revision r ON r.id=e.revision_id
        ) event ON c.id=event.change_id
        """
        if part_id:
            sql += " WHERE event.part_id=?"
        return [dict(r) for r in self._db.execute(sql + " ORDER BY d.sequence,event.part_id",
                                                   (part_id,) if part_id else ())]

    def placements(self, revision_id):
        self.revision(revision_id)
        return {r[0]: (r[1], r[2]) for r in self._db.execute(
            "SELECT placement_id,locator,child_id FROM occurrence WHERE parent_id=? ORDER BY placement_id",
            (revision_id,))}

    def where_used(self, revision_id, *, recursive=False):
        """Count uses of this exact revision in each assembly revision independently."""
        if recursive:
            return self._totals(self.dependency_graph(revision_id, reverse=True), revision_id)
        self.revision(revision_id)
        return {r[0]: r[1] for r in self._db.execute(
            "SELECT parent_id,count(*) FROM occurrence WHERE child_id=? GROUP BY parent_id",
            (revision_id,))}

    def dependency_graph(self, root, *, reverse=False):
        """Direct quantities by exact revision, leaves first in either direction."""
        edges = {}
        pending = [root]
        while pending:
            key = pending.pop()
            if key not in edges:
                edges[key] = self.where_used(key) if reverse else self.bom(key)
                pending.extend(edges[key])
        try:
            return {k: edges[k] for k in TopologicalSorter(edges).static_order()}
        except CycleError as exc:
            raise ValueError("Circular assembly") from exc

    def bom(self, revision_id, *, recursive=False):
        """Quantities per exact revision. Shared subassemblies multiply their children."""
        if not recursive:
            return dict(Counter(child for _, child in self.placements(revision_id).values()))
        return self._totals(self.dependency_graph(revision_id), revision_id)

    @staticmethod
    def _totals(graph, root):
        totals = Counter({root: 1})
        for parent in reversed(graph):
            for child, count in graph[parent].items():
                totals[child] += count * totals[parent]
        del totals[root]
        return dict(totals)

    def relationships(self, root, *, reverse=False):
        """One row per revision with direct and rolled-up counts and their sources."""
        graph = self.dependency_graph(root, reverse=reverse)
        totals = self._totals(graph, root)
        rows = {key: dict(revision=self.revision(key), quantity=qty, direct=graph[root].get(key, 0),
                          via={}) for key, qty in totals.items()}
        for owner, edges in graph.items():
            if owner != root:
                for key, count in edges.items():
                    rows[key]["via"][owner] = totals[owner] * count
        return rows

    @staticmethod
    def affected_assemblies(graph, targets):
        """Each owner on every route to a selected revision, in check-in order."""
        touched = set(targets)
        if not touched or not touched <= graph.keys() or next(reversed(graph)) in touched:
            raise ValueError("Choose a dependency of this assembly revision.")
        owners = []
        for parent, children in graph.items():
            if touched.intersection(children):
                if parent in touched:
                    raise ValueError("Choose a subassembly release or revise its children separately.")
                owners.append(parent)
                touched.add(parent)
        return owners

    def replacement_options(self, root, *, current_only=True, on=None):
        """Offer exact, document-compatible releases. Never follow the latest draft."""
        options = {}
        for old in self.bom(root, recursive=True):
            source = self.revision(old)
            if current_only:
                candidate = self.effective(source["part_id"], on)
                candidates = [candidate] if candidate and candidate["ordinal"] > source["ordinal"] else []
            else:
                candidates = reversed(self.history(source["part_id"]))
            for target in candidates:
                if (not target["draft"] and target["id"] != old
                        and target["document_uid"] == source["document_uid"]):
                    options.setdefault(old, []).append(target["id"])
        return options

    def replace_dependencies(self, root, replacements, expected_heads, *, note="",
                             current_only=False, validate=None):
        """Create immutable pin-only drafts for the selected configuration in one change.

        expected_heads maps owner part IDs to the heads observed at review. The adapter
        can inspect the assembled files before committing. No working file is edited.
        """
        replacements = dict(replacements)
        drafts = {}
        with self._change("check_in", note) as change:
            owners = self.affected_assemblies(self.dependency_graph(root), replacements)
            active = self.checkouts()
            if current_only:
                available = self.replacement_options(root)
            for old, new in replacements.items():
                source, target = self.revision(old), self.revision(new)
                if (old == new or target["draft"] or source["part_id"] != target["part_id"]
                        or source["document_uid"] != target["document_uid"]):
                    raise ValueError("Choose a compatible release of the same component.")
                if current_only and new not in available.get(old, ()):
                    raise ValueError("Available releases changed. Review the updates again.")
            for key in owners:
                row = self.revision(key)
                part = row["part_id"]
                head = self.head(part)
                if part in active:
                    raise ValueError(f"Check in or end the working copy of {row['part_number']} first.")
                if expected_heads.get(part) != head["id"]:
                    raise ValueError(f"{row['part_number']} changed. Review the assembly again.")
                if row["disposition"] == "abandoned":
                    raise ValueError("Cannot revise an abandoned assembly draft.")
                if head["draft"] and head["id"] != key and not head["disposition"]:
                    raise ValueError(f"Review the active draft of {row['part_number']} first.")
                links, changes = {}, {}
                for occurrence, (path, child) in self.placements(key).items():
                    target = drafts.get(child, replacements.get(child, child))
                    links[occurrence] = path, target
                    if target != child:
                        a, b = self.revision(child), self.revision(target)
                        changes[child] = f"{a['part_number']} {a['label']} → {b['label']}"
                drafts[key] = self._record(
                    change, part, head["ordinal"] + 1, head["version"], head["draft"] + 1,
                    key, "\n".join(changes.values()), row["part_number"], row["part_name"],
                    row["document_uid"], row["filename"], row["sha256"], None, links)
            if validate is not None:
                validate(drafts[root])
        return drafts

    def _component_delta(self, left, right):
        """Match stable part identity even after renumbering, preserving distinct pins."""
        sides = [self.relationships(key) for key in (left, right)]
        grouped = {}
        for index, side in enumerate(sides):
            for key, item in side.items():
                part = item["revision"]["part_id"]
                grouped.setdefault(part, ([], []))[index].append(key)

        # The same counts can conceal a different parent, occurrence or file path.
        routes = [{key: set() for key in side} for side in sides]
        for root, side, route in zip((left, right), sides, routes):
            for owner in (root, *side):
                parent = self.revision(owner)["part_id"]
                for placement, (path, child) in self.placements(owner).items():
                    route[child].add((parent, placement, path))

        result = []
        for part, (old, new) in grouped.items():
            # Pair identical pins first. Never combine multiple revisions of one part.
            common = set(old).intersection(new)
            pairs = [(k, k) for k in old if k in common]
            unmatched = [[k for k in keys if k not in common] for keys in (old, new)]
            if all(len(keys) == 1 for keys in unmatched):
                pairs.append((unmatched[0][0], unmatched[1][0]))
            else:
                pairs.extend((k, None) for k in unmatched[0])
                pairs.extend((None, k) for k in unmatched[1])
            for a, b in pairs:
                before, after = sides[0].get(a), sides[1].get(b)
                changes = []
                if not before or not after:
                    changes.append("added" if after else "removed")
                else:
                    if a != b:
                        changes.append("revised")
                    if before["quantity"] != after["quantity"]:
                        changes.append("quantity")
                    elif routes[0][a] != routes[1][b]:
                        changes.append("links")
                result.append(dict(part_id=part, before=before, after=after, changes=changes))
        return sorted(result, key=lambda item: (
            not item["changes"], (item["after"] or item["before"])["revision"]["part_number"].casefold()))

    def compare(self, left, right):
        a, b = self.revision(left), self.revision(right)
        if a["part_id"] != b["part_id"]:
            raise ValueError("Choose revisions of the same part")
        fields = ("part_number", "part_name", "filename", "sha256")
        x, y = self.placements(left), self.placements(right)
        return {"components": self._component_delta(left, right),
                "fields": {k: (a[k], b[k]) for k in fields if a[k] != b[k]},
                "placements": {k: (x.get(k), y.get(k)) for k in sorted(x.keys() | y.keys())
                               if x.get(k) != y.get(k)}}

    def _paths(self, revision_id):
        return resolve_paths(revision_id, self.revision, self.placements)

    def _layout(self, revision_id):
        pins, root = self._paths(revision_id)
        return {path: self.revision(key)["sha256"] for path, key in pins.items()}, root

    def configuration(self, revision_id):
        """Portable record of the selected snapshot. Use only its immutable pins."""
        pins, root = self._paths(revision_id)
        totals = self.bom(revision_id, recursive=True)
        files = []
        for path, key in sorted(pins.items()):
            row = self.revision(key)
            children = Counter(posixpath.normpath(posixpath.join(posixpath.dirname(path), rel))
                               for rel, _ in self.placements(key).values())
            files.append(dict(path=path, number=row["part_number"], name=row["part_name"],
                              revision=row["label"], sha256=row["sha256"],
                              quantity=totals.get(key, 1), children=dict(sorted(children.items()))))
        return dict(format="Croft PLM 1", root=root, files=files)

    def reconstruct(self, revision_id, destination, *, validate=None):
        """Publish the saved CAD graph and its inventory together in a new folder."""
        self.vault.bind(self.workspace)
        manifest = self.configuration(revision_id)
        files = {row["path"]: row["sha256"] for row in manifest["files"]}
        return self.vault.checkout(files, manifest["root"], destination,
                                   manifest=manifest, validate=validate)

    def reconstruct_at(self, part_id, on, destination, *, validate=None):
        """Only the root uses effectivity. Children always come from its saved links."""
        root = self.effective(part_id, on)
        if root is None:
            raise ValueError("No release is effective on that date.")
        return self.reconstruct(root["id"], destination, validate=validate)

    def checkout(self, revision_id, destination):
        self.vault.bind(self.workspace)
        files, root = self._layout(revision_id)
        return self.vault.checkout(files, root, destination)

    def _record(self, change, part, ordinal, version, draft, base, note, number, name,
                uid, filename, code, effective_from, placements):
        rid = _id()
        self._db.execute(
            "INSERT INTO revision(id,part_id,ordinal,version,draft,base_id,change_id,note,"
            "number_key,part_number,part_name,document_uid,filename,sha256,effective_from) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (rid, part, ordinal, version, draft, base, change, note, _key(number), number, name,
             uid, filename, code, effective_from))
        self._db.executemany("INSERT INTO occurrence(parent_id,placement_id,locator,child_id) "
                             "VALUES (?,?,?,?)", [(rid, k, *v) for k, v in placements.items()])
        self._db.execute("INSERT INTO publication VALUES (?)", (rid,))
        files, _ = self._layout(rid)
        for digest_code in set(files.values()):
            self.vault.verify(digest_code)
        return rid

    def _identity(self, snapshot, change):
        db = self._db
        part = snapshot.part_id
        _uuid(part)
        _uuid(snapshot.document_uid)
        locator(snapshot.path.name, filename=True)
        if (not snapshot.auto_number.isascii() or not snapshot.auto_number.isdecimal()
                or str(int(snapshot.auto_number)) != snapshot.auto_number
                or not 0 < int(snapshot.auto_number) < 2**128):
            raise ValueError("Invalid permanent auto-number")
        if any(not text.strip() or not text.isprintable() for text in (snapshot.name, snapshot.number)):
            raise ValueError("Enter a valid part name and number")
        head = self.head(part)
        if (head["id"] if head else None) != snapshot.expected_head:
            raise ValueError("Stale revision. Review the latest check-in.")
        if head:
            if head["auto_number"] != snapshot.auto_number:
                raise ValueError("Part auto-number changed")
        else:
            db.execute("INSERT INTO part VALUES (?,?,?)", (part, snapshot.auto_number, change))
        key = _key(snapshot.number)
        db.execute("INSERT INTO number_reservation VALUES (?,?,?) ON CONFLICT(number_key) DO NOTHING",
                   (key, part, change))
        if db.execute("SELECT part_id FROM number_reservation WHERE number_key=?", (key,)).fetchone()[0] != part:
            raise ValueError(f"Part number {snapshot.number} already belongs to another part")
        return head

    def components(self):
        """One current row per part, retaining previous releases after abandonment."""
        rows = self._db.execute(
            "SELECT h.* FROM history h JOIN (SELECT part_id,max(ordinal) AS n FROM history "
            "WHERE disposition IS NOT 'abandoned' GROUP BY part_id) latest "
            "ON h.part_id=latest.part_id AND h.ordinal=latest.n ORDER BY h.number_key")
        result = []
        for row in rows:
            if row["draft"] and self.head(row["part_id"])["id"] != row["id"]:
                row = self._find(row["part_id"], "draft=0")
                if row is None:
                    continue
            result.append(dict(row, label=label(row["version"], row["draft"])))
        return result

    def projects(self):
        result = {}
        for name, part in self._db.execute(
                "SELECT p.name,m.part_id FROM project p JOIN project_part m ON p.id=m.project_id "
                "ORDER BY p.name_key"):
            result.setdefault(name, set()).add(part)
        return result

    def _assign(self, project, parts, change):
        name = project.strip()
        if not name or not name.isprintable():
            raise ValueError("Choose a project name")
        db = self._db
        db.execute("INSERT INTO project VALUES (?,?,?,?) ON CONFLICT(workspace_id,name_key) DO NOTHING",
                   (_id(), self.workspace, name, _key(name)))
        key = db.execute("SELECT id FROM project WHERE workspace_id=? AND name_key=?",
                         (self.workspace, _key(name))).fetchone()[0]
        cursor = db.executemany("INSERT INTO project_part VALUES (?,?,?) "
                                "ON CONFLICT(project_id,part_id) DO NOTHING",
                                [(key, part, change) for part in parts])
        return cursor.rowcount > 0

    def change_number(self, change):
        row = self._db.execute("SELECT sequence FROM change_detail WHERE change_id=?", (change,)).fetchone()
        if not row:
            raise ValueError("Unknown change set")
        return f"CS-{row[0]:06d}"

    def checkouts(self):
        return {r["part_id"]: dict(r) for r in self._db.execute(
            "SELECT * FROM active_checkout WHERE workspace_id=? ORDER BY opened_at", (self.workspace,))}

    @contextmanager
    def _work_transaction(self):
        self.require_writer()
        self.vault.bind(self.workspace)
        self._db.execute("BEGIN IMMEDIATE")
        before = self._db.total_changes
        try:
            yield
            self._db.commit()
            if self._db.total_changes != before:
                self._dirty = True
        except BaseException:
            self._db.rollback()
            raise

    @contextmanager
    def guard_checkout(self, part, revision, head, token, path):
        """Keep checkout changes out of the final working-file replacement."""
        with self._work_transaction():
            current = self.checkouts().get(part)
            if (not current or current["id"] != token or current["actor_id"] != self.actor
                    or current["revision_id"] != revision or current["expected_id"] != head
                    or Path(current["working_path"]).resolve() != path or self.head(part)["id"] != head):
                raise ValueError("The checkout changed while saving. Review your edits and resume the latest working copy.")
            yield

    def begin_work(self, entries):
        """Acquire all requested owners together. Materializing files alone never locks them."""
        result = {}
        with self._work_transaction():
            current = self.checkouts()
            for path, revision, expected in entries:
                row = self.revision(revision)
                part = row["part_id"]
                if row["disposition"] == "abandoned":
                    raise ValueError("Choose a revision that was not abandoned.")
                if self.head(part)["id"] != expected:
                    raise ValueError("The component changed. Review its latest revision.")
                path = Path(path).resolve()
                if path.is_relative_to(self.vault.root):
                    raise ValueError("Keep working files outside the vault.")
                prior = current.get(part)
                if prior:
                    if (prior["actor_id"] != self.actor or prior["revision_id"] != revision
                            or Path(prior["working_path"]) != path):
                        raise ValueError(f"{row['part_number']} is already checked out. Resume or end it first.")
                    result[part] = prior["id"]
                    continue
                token = _id()
                self._db.execute("INSERT INTO checkout VALUES (?,?,?,?,?,?,?,?)",
                                 (token, self.workspace, self.actor, part, revision, expected, str(path), _now()))
                result[part] = token
        return result

    def end_work(self, tokens):
        """Abandon local editing only. A published draft has a separate lifecycle."""
        with self._work_transaction():
            owned = {r["id"] for r in self.checkouts().values() if r["actor_id"] == self.actor}
            for token in tokens:
                if token not in owned:
                    raise ValueError("Checkout changed. Refresh the browser.")
                self._db.execute("INSERT INTO checkout_end VALUES (?,?,'abandoned',NULL)", (token, _now()))

    def check_in(self, snapshots, *, note="", project=None, title=None, reason="", checkouts=None):
        """Commit selected parts atomically. Return part -> exact revision, including reused pins."""
        batch = {}
        for snap in snapshots:
            if snap.part_id in batch:
                raise ValueError("Only one snapshot per part in a change set")
            batch[snap.part_id] = snap
        edges = {s.part_id: {p.child_part for p in s.placements if p.revision_id is None}
                 for s in batch.values()}
        if not batch or any(not targets <= batch.keys() for targets in edges.values()):
            raise ValueError("Select parts and pin each child or include it in this check-in")
        try:
            order = tuple(TopologicalSorter(edges).static_order())
        except CycleError as exc:
            raise ValueError("Circular assembly") from exc
        result = {}
        checkouts = checkouts or {}
        if checkouts.keys() - batch.keys():
            raise ValueError("Checkout outside the selected change set")
        with self._change("check_in", note, title, reason) as change:
            active = self.checkouts()
            changed = False
            for part in order:
                snap = batch[part]
                work = active.get(part)
                if work or part in checkouts:
                    if (not work or work["id"] != checkouts.get(part) or work["actor_id"] != self.actor
                            or Path(work["working_path"]) != snap.path.resolve()
                            or work["revision_id"] != snap.based_on or work["expected_id"] != snap.expected_head):
                        raise ValueError(f"Check out or resume the correct working copy of {snap.number}.")
                head = self._identity(snap, change)
                placements = {}
                for item in snap.placements:
                    _uuid(item.placement_id)
                    locator(item.locator)
                    child = result[item.child_part] if item.revision_id is None else item.revision_id
                    target = self.revision(child)
                    if target["part_id"] != item.child_part or target["disposition"] == "abandoned":
                        raise ValueError("Incorrect or abandoned pinned part")
                    if item.placement_id in placements:
                        raise ValueError("Duplicate placement")
                    placements[item.placement_id] = item.locator, child
                base = snap.based_on or snap.expected_head
                if snap.based_on:
                    if self.revision(base)["part_id"] != part:
                        raise ValueError("Wrong base part")
                elif head and head["disposition"] == "abandoned":
                    prior = self._find(part, "draft=0")
                    base = prior["id"] if prior else None
                if (head and not snap.based_on and head["disposition"] != "abandoned"
                        and head["sha256"] == snap.sha256 and head["filename"] == snap.path.name
                        and head["document_uid"] == snap.document_uid
                        and head["part_number"] == snap.number and head["part_name"] == snap.name
                        and self.placements(head["id"]) == placements):
                    self.vault.verify(snap.sha256)
                    result[part] = head["id"]
                    continue
                size = self.vault.put(snap.path, snap.sha256)
                self._db.execute("INSERT INTO artifact VALUES (?,?) ON CONFLICT(sha256) DO NOTHING",
                                 (snap.sha256, size))
                result[part] = self._record(
                    change, part, head["ordinal"] + 1 if head else 1, head["version"] if head else 0,
                    head["draft"] + 1 if head else 1, base, snap.note, snap.number, snap.name,
                    snap.document_uid, snap.path.name, snap.sha256, None, placements)
                changed = True
            inspected = {(snap.path, snap.sha256) for snap in batch.values()}
            for snap in batch.values():
                inspected.update(snap.dependencies)
            for path, code in inspected:
                if digest(path) != code:
                    raise ValueError("Working file changed since inspection")
            for token in checkouts.values():
                self._db.execute("INSERT INTO checkout_end VALUES (?,?,'checked_in',?)", (token, _now(), change))
            if project is not None:
                changed = self._assign(project, batch, change) or changed
            if not changed:
                # Do not leave a phantom change set on repeated Save.
                self._db.rollback()
        return result

    def _draft(self, rid):
        row = self.revision(rid)
        if row["part_id"] in self.checkouts():
            raise ValueError(f"{row['part_number']}: Check in or end the active checkout first.")
        if not row["draft"] or row["disposition"] or self.head(row["part_id"])["id"] != rid:
            raise ValueError("Choose the latest active draft")
        return row

    def _end(self, rid, change, kind, day, note):
        self._db.execute("INSERT INTO disposition VALUES (?,?,?,?,?)", (rid, change, kind, day, note))

    def abandon(self, revision_id, *, note=""):
        with self._change("abandon", note) as change:
            self._draft(revision_id)
            self._end(revision_id, change, "abandoned", _day(None), note)

    def _end_release(self, row, day, change, note):
        if row["draft"] or day < row["effective_from"]:
            raise ValueError("Choose a release and a date on or after its start.")
        if row["ended_on"]:
            if day >= row["ended_on"]:
                raise ValueError("The new end must be earlier than the recorded end date.")
            self._db.execute("INSERT INTO earlier_end VALUES (?,?,?,?)", (row["id"], change, day, note))
        else:
            self._end(row["id"], change, "obsolete", day, note)

    def obsolete(self, revision_id, *, on=None, note=""):
        day = _day(on)
        with self._change("obsolete", note) as change:
            self._end_release(self.revision(revision_id), day, change, note)

    def release_plan(self, revision_ids, *, on=None, until=None):
        """Resolve the exact pins and dates, without modifying the catalog.

        The release dialog previews this plan. Publication always computes it
        again inside the write transaction, including checkout and head checks.
        """
        day = _day(on)
        end = _day(until) if until is not None else None
        if end and end <= day:
            raise ValueError("The end date must follow the start date")
        ids = tuple(revision_ids)
        if not ids or len(set(ids)) != len(ids):
            raise ValueError("Select distinct drafts")
        rows = {rid: self._draft(rid) for rid in ids}
        pins = {rid: self.placements(rid) for rid in rows}
        edges = {rid: {child for _, child in deps.values() if child in rows}
                 for rid, deps in pins.items()}
        plan = {}
        for rid in TopologicalSorter(edges).static_order():
            row = rows[rid]
            part = row["part_id"]
            previous = self._find(part, "draft=0")
            if previous and day < previous["effective_from"]:
                raise ValueError(f"{row['part_number']} cannot precede {previous['label']} "
                                 f"({previous['effective_from']}).")
            children = {}
            for key, (path, child) in pins[rid].items():
                if child not in rows:
                    target = self.revision(child)
                    if target["draft"]:
                        # A newer revision with different content is never a substitute.
                        release = self._find(target["part_id"], "draft=0 AND base_id=?", (child,))
                        if not release:
                            raise ValueError("Release the pinned child draft first or in this change set: "
                                             f"{target['part_number']} {target['label']}.")
                        child, target = release["id"], release
                    if target["effective_from"] > day:
                        raise ValueError("Release date precedes the pinned child "
                                         f"{target['part_number']} ({target['effective_from']}).")
                children[key] = path, child
            plan[rid] = dict(draft=row, previous=previous, children=children,
                             label=label(row["version"] + 1), start=day, end=end)
        return plan

    def release(self, revision_ids, *, on=None, until=None, note="", notes=None):
        """Promote only selected drafts. No implicit release of a pending dependency."""
        promoted = {}
        with self._change("release", note) as change:
            plan = self.release_plan(revision_ids, on=on, until=until)
            if set(notes or {}) - {p["draft"]["part_id"] for p in plan.values()}:
                raise ValueError("Release note refers to an unselected part")
            for rid, item in plan.items():
                row = item["draft"]
                part = row["part_id"]
                previous, day, end = item["previous"], item["start"], item["end"]
                children = {k: (path, promoted.get(child, child))
                            for k, (path, child) in item["children"].items()}
                if previous and (not previous["ended_on"] or previous["ended_on"] > day):
                    self._end_release(previous, day, change, "Superseded by release")
                promoted[rid] = self._record(
                    change, part, row["ordinal"] + 1, row["version"] + 1, 0, rid,
                    (notes or {}).get(part, ""), row["part_number"], row["part_name"],
                    row["document_uid"], row["filename"], row["sha256"], day, children)
                if end:
                    self._end(promoted[rid], change, "obsolete", end, "End of effectivity")
        return promoted
