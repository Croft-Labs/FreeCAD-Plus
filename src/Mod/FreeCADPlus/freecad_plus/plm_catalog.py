# SPDX-License-Identifier: LGPL-2.1-or-later
"""FreeCAD catalog folder organization, independent of assembly occurrences."""
from collections import Counter
from graphlib import TopologicalSorter
from uuid import uuid4

from croft_plm.engine import _now
from croft_plm.vault import resolve_paths
from croft_plm.workspace import Workspace


class LatestConfiguration:
    """Resolve each part once per operation. Keep occurrence IDs and native link paths."""

    def __init__(self, workspace, root):
        catalog = workspace.c
        self.catalog = catalog
        self.root = root
        self.revision = catalog.revision
        self.links = {}
        self.changed_owners = set()
        resolved = {catalog.revision(root)["part_id"]: root}
        pending = [root]
        while pending:
            owner = pending.pop()
            if owner in self.links:
                continue
            links = self.links[owner] = {}
            for occurrence, (path, saved) in catalog.placements(owner).items():
                child = catalog.revision(saved)
                part = child["part_id"]
                if part not in resolved:
                    current = workspace.current_component(part)
                    if not current:
                        raise ValueError(f"{child['part_number']} has no current revision. "
                                         "Choose As saved or restore the component.")
                    resolved[part] = current["id"]
                target = resolved[part]
                if target != saved:
                    self.changed_owners.add(owner)
                links[occurrence] = (path, target)
                pending.append(target)
        self.paths, self.filename = resolve_paths(root, self.revision, self.placements)
        # A change below an intermediate assembly also needs each ancestor
        # if the user later chooses to record this exact tree in history.
        if self.changed_owners:
            for owner, children in self.dependency_graph(root).items():
                if self.changed_owners.intersection(children):
                    self.changed_owners.add(owner)

    @property
    def changed(self):
        return bool(self.changed_owners)

    def placements(self, owner):
        return self.links[owner]

    def dependency_graph(self, root):
        edges = {}
        pending = [root]
        while pending:
            key = pending.pop()
            if key not in edges:
                edges[key] = Counter(child for _, child in self.links[key].values())
                pending.extend(edges[key])
        return {key: dict(edges[key]) for key in TopologicalSorter(edges).static_order()}

    def checkout(self, key, destination):
        if key == self.root:
            paths, filename = self.paths, self.filename
        else:
            paths, filename = resolve_paths(key, self.revision, self.placements)
        self.catalog.vault.bind(self.catalog.workspace)
        layout = {path: self.revision(rid)["sha256"] for path, rid in paths.items()}
        return self.catalog.vault.checkout(layout, filename, destination)


class ProjectWorkspace(Workspace):
    """Resolve active FreeCAD projects without writing to assembly history."""

    def configuration(self, root):
        return LatestConfiguration(self, root)

    def latest_structure(self, root):
        config = self.configuration(root)
        return {key: dict(self.item(key), children=children)
                for key, children in config.dependency_graph(root).items()}

    def current_component(self, part_id):
        head = self.c.head(part_id)
        if head and head["disposition"] == "abandoned":
            return self.c._find(part_id, "draft=0")
        return head

    def projects(self):
        # The shared project_state record remains an immutable compatibility
        # anchor. Its part ID survives renumbering and works for legacy pins.
        projects = super().projects()
        for project in projects:
            root = project["root_id"]
            if not root or project["archived"]:
                continue
            anchor = self.db.execute("SELECT part_id FROM revision WHERE id=?", (root,)).fetchone()
            if anchor:
                project["root_part_id"] = anchor[0]
                current = self.current_component(anchor[0])
                if current:
                    project["root_id"] = current["id"]
        return projects


def recent_files(workspace, revisions):
    """Resolve opened snapshots to the latest catalog entry for each file."""
    catalog = workspace.c
    rows = {}
    for key in revisions:
        row = workspace.item(key)
        part = row.get("part_id")
        if part:
            identity = ("component", part)
            if identity in rows:
                continue
            latest = catalog.head(part)
            if latest["disposition"] == "abandoned":
                latest = catalog._find(part, "draft=0")
            rows[identity] = workspace.item(latest["id"]) if latest else None
        elif row.get("origin_id"):
            identity = (row["kind"], row["origin_id"])
            if identity not in rows:
                latest = workspace.db.execute(
                    "SELECT id FROM managed_file WHERE kind=? AND origin_id=? ORDER BY rowid DESC LIMIT 1",
                    identity).fetchone()
                rows[identity] = workspace.item(latest["id"])
        else:
            rows[(row["kind"], key)] = row
    return sorted((row for row in rows.values() if row is not None),
                  key=file_edit_timestamp, reverse=True)


def file_edit_timestamp(row):
    return row.get("recorded_at") or row.get("created_at") or ""


def retired_project_ids(catalog):
    """Keep converted legacy groups out of FreeCAD navigation."""
    db = catalog._db
    if not db.execute("SELECT 1 FROM sqlite_schema WHERE type='table' AND name='plus_retired_project'").fetchone():
        return set()
    return {row[0] for row in db.execute("SELECT project_id FROM plus_retired_project")}


class SerialEffectivity:
    """Optional project serial ranges tied to immutable released root revisions."""

    def __init__(self, catalog):
        self.catalog = catalog
        self.workspace = Workspace(catalog)
        self.db = catalog._db

    def ranges(self, project_id):
        if not self.db.execute("SELECT 1 FROM sqlite_schema WHERE name='plus_project_serial_range' "
                               "AND type='table'").fetchone():
            return []
        return [tuple(row) for row in self.db.execute(
            "SELECT first_serial,last_serial,name,revision_id FROM plus_project_serial_range "
            "WHERE project_id=? ORDER BY first_serial", (project_id,))]

    def revisions(self, root):
        if not root:
            return {}
        revision = self.catalog.revision(root)
        return {r["id"]: r for r in reversed(self.catalog.history(revision["part_id"]))
                if not r["draft"]}

    def save(self, project, previous, ranges):
        def serial(value):
            if not value.isascii() or not value.isdecimal() or not 1 <= int(value) < 2**63:
                raise ValueError("Enter a positive whole number for each serial bound.")
            return int(value)

        parsed = []
        eligible = self.revisions(project["root_id"])
        for name, first, last, revision in ranges:
            name = name.strip()
            if not name or not name.isprintable():
                raise ValueError("Enter a name for each serial range.")
            start = serial(first.strip())
            end = serial(last.strip()) if last.strip() else None
            if end is not None and end < start:
                raise ValueError(f"The last serial for {name} precedes the first serial.")
            if revision not in eligible:
                raise ValueError(f"Choose a released revision of the project component for {name}.")
            parsed.append((start, end, name, revision))
        parsed.sort(key=lambda row: row[0])
        for current, following in zip(parsed, parsed[1:]):
            if current[1] is None or current[1] >= following[0]:
                raise ValueError(f"Serial ranges {current[2]} and {following[2]} overlap.")
        with self.workspace.write():
            self.workspace.require(project)
            if self.ranges(project["id"]) != previous:
                raise ValueError("Serial ranges changed in another window. Reopen the editor.")
            if parsed == previous:
                return
            self.db.execute("""
                CREATE TABLE IF NOT EXISTS plus_project_serial_range (
                    project_id TEXT NOT NULL REFERENCES project(id),
                    first_serial INTEGER NOT NULL CHECK(first_serial > 0),
                    last_serial INTEGER CHECK(last_serial >= first_serial),
                    name TEXT NOT NULL,
                    revision_id TEXT NOT NULL REFERENCES revision(id),
                    PRIMARY KEY(project_id, first_serial)
                ) STRICT""")
            self.db.execute("DELETE FROM plus_project_serial_range WHERE project_id=?", (project["id"],))
            self.db.executemany("INSERT INTO plus_project_serial_range VALUES (?,?,?,?,?)",
                                [(project["id"], *row) for row in parsed])


class Collections:
    STARTERS = (
        ("Batteries and holders", (
            ("Battery holders", (("AAA holders", (("Archived AAA holders", ()),)),)),
        )),
        ("Sensor breakout boards", (
            ("Motion and orientation", (("Accelerometers", ()), ("Gyroscopes", ()), ("Magnetometers", ()))),
            ("Pressure sensors", ()), ("Voltage sensors", ()),
        )),
        ("Microcontrollers", (("ESP32 boards", ()), ("Adafruit boards", ()), ("Arduino boards", ()))),
    )

    def __init__(self, catalog):
        self.catalog = catalog
        self.db = catalog._db
        self.workspace = Workspace(catalog)

    def available(self):
        return bool(self.db.execute(
            "SELECT 1 FROM sqlite_schema WHERE type='table' AND name='plus_collection'").fetchone())

    def folders(self):
        if not self.available():
            return {}
        if self.db.execute("SELECT 1 FROM sqlite_schema WHERE name='plus_collection_edit'").fetchone():
            return {r["id"]: dict(r) for r in self.db.execute("""
                SELECT c.*, e.edited_at FROM plus_collection c
                LEFT JOIN plus_collection_edit e ON e.folder=c.id ORDER BY c.name_key,c.id""")}
        return {r["id"]: dict(r) for r in self.db.execute(
            "SELECT *, NULL AS edited_at FROM plus_collection ORDER BY name_key,id")}

    def _touch(self, *folders):
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS plus_collection_edit (
              folder TEXT PRIMARY KEY REFERENCES plus_collection(id), edited_at TEXT NOT NULL
            ) STRICT""")
        timestamp = _now()
        self.db.executemany("""
            INSERT INTO plus_collection_edit VALUES (?,?)
            ON CONFLICT(folder) DO UPDATE SET edited_at=excluded.edited_at""",
            ((folder, timestamp) for folder in dict.fromkeys(folders) if folder))

    def setup(self):
        # Optional FreeCAD tables follow the same compatibility contract as
        # purchasing. They live in catalog backups and require no slicer upgrade.
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS plus_collection (
              id TEXT PRIMARY KEY, name TEXT NOT NULL, name_key TEXT NOT NULL,
              parent TEXT REFERENCES plus_collection(id)
            ) STRICT""")
        self.db.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS plus_collection_siblings
            ON plus_collection(coalesce(parent,''),name_key)""")
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS plus_collection_member (
              folder TEXT NOT NULL REFERENCES plus_collection(id),
              part TEXT NOT NULL REFERENCES part(id),
              revision TEXT REFERENCES revision(id)
            ) STRICT""")
        self.db.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS plus_collection_members
            ON plus_collection_member(folder,part,coalesce(revision,''))""")
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS plus_retired_project (
              project_id TEXT PRIMARY KEY REFERENCES project(id),
              actor_id TEXT NOT NULL REFERENCES actor(id),
              retired_at TEXT NOT NULL
            ) STRICT""")

    def retire_legacy_groups(self, project_ids):
        """Retire converted groups in the caller's collection transaction."""
        if not self.db.in_transaction:
            raise RuntimeError("Retire legacy groups in the same transaction as their collection memberships.")
        current = {row["part_id"] for row in self.catalog.components()}
        filed = {row[0] for row in self.db.execute(
            "SELECT part FROM plus_collection_member WHERE revision IS NULL")}
        archived = {row[0] for row in self.db.execute("""
            SELECT m.part FROM plus_collection_member m JOIN history h
              ON m.revision=h.id AND m.part=h.part_id WHERE h.disposition IS NOT 'abandoned'
            """)}
        filed.update(archived - current)
        for key in project_ids:
            project = self.db.execute("""
                SELECT name FROM project p WHERE p.id=? AND NOT EXISTS (
                    SELECT 1 FROM project_state s WHERE s.project_id=p.id)
                """, (key,)).fetchone()
            if not project:
                raise ValueError("Only a legacy project grouping with no saved project state can be retired here.")
            members = {row[0] for row in self.db.execute(
                "SELECT part_id FROM project_part WHERE project_id=?", (key,))}
            if members - filed:
                raise ValueError(f"Copy all components from {project['name']} to collections before retiring it.")
            self.db.execute("INSERT OR IGNORE INTO plus_retired_project VALUES (?,?,?)",
                            (key, self.catalog.actor, _now()))

    def path(self, key, folders=None):
        folders = self.folders() if folders is None else folders
        names, visited = [], set()
        while key:
            if key in visited or key not in folders:
                raise ValueError("The collection has an invalid parent chain.")
            visited.add(key)
            row = folders[key]
            names.append(row["name"])
            key = row["parent"]
        return " / ".join(reversed(names))

    def _parent(self, key, parent, folders):
        if parent:
            self.path(parent, folders)
        while parent:
            if parent == key:
                raise ValueError("A collection cannot contain itself or one of its parents.")
            parent = folders[parent]["parent"]

    def _save(self, key, name, parent, *, expected=None):
        folders = self.folders()
        previous = folders.get(key)
        if expected is not None and previous != expected:
            raise ValueError("The collection changed. Refresh and try again.")
        name = name.strip()
        if not name or not name.isprintable() or len(name) > 80 or "/" in name:
            raise ValueError("Use a collection name of 1 to 80 characters without slashes.")
        self._parent(key, parent, folders)
        if any(r["id"] != key and r["parent"] == parent and r["name_key"] == name.casefold()
               for r in folders.values()):
            raise ValueError("A collection with this name already exists here.")
        if previous and (previous["name"], previous["parent"]) == (name, parent):
            return
        self.db.execute("""
            INSERT INTO plus_collection VALUES (?,?,?,?)
            ON CONFLICT(id) DO UPDATE SET name=excluded.name,name_key=excluded.name_key,parent=excluded.parent
            """, (key, name, name.casefold(), parent))
        self._touch(key, parent, previous["parent"] if previous else None)

    def create(self, name, parent=None, members=()):
        key = uuid4().hex
        with self.workspace.write():
            self.setup()
            self._save(key, name, parent)
            for rid, pinned in members:
                self._add(key, rid, pinned)
        return key

    def add_starters(self):
        with self.workspace.write():
            self.setup()
            names = {(row["parent"], row["name_key"]): key for key, row in self.folders().items()}

            def add(entries, parent=None):
                for name, descendants in entries:
                    key = names.get((parent, name.casefold()))
                    if key is None:
                        key = uuid4().hex
                        self.db.execute("INSERT INTO plus_collection VALUES (?,?,?,?)",
                                        (key, name, name.casefold(), parent))
                        self._touch(key, parent)
                    add(descendants, key)

            add(self.STARTERS)

    def update(self, row, *, name, parent):
        with self.workspace.write():
            self._save(row["id"], name, parent, expected=row)

    def _add(self, key, rid, pinned):
        row = self.catalog.revision(rid)
        if row["disposition"] == "abandoned":
            raise ValueError("Choose a revision that was not abandoned.")
        added = self.db.execute("INSERT OR IGNORE INTO plus_collection_member VALUES (?,?,?)",
                                (key, row["part_id"], rid if pinned else None))
        if added.rowcount:
            self._touch(key)

    def add(self, key, rid, *, pinned=False):
        with self.workspace.write():
            self._add(key, rid, pinned)

    def remove(self, key, rid):
        part = self.catalog.revision(rid)["part_id"]
        with self.workspace.write():
            changed = self.db.execute(
                "DELETE FROM plus_collection_member WHERE folder=? AND part=? AND revision=?",
                (key, part, rid)).rowcount
            current = next((r for r in self.catalog.components() if r["part_id"] == part), None)
            if current and current["id"] == rid:
                changed += self.db.execute(
                    "DELETE FROM plus_collection_member WHERE folder=? AND part=? AND revision IS NULL",
                    (key, part)).rowcount
            if changed:
                self._touch(key)

    def members(self, key, recursive=False):
        if key not in self.folders():
            return []
        paths = """
            WITH RECURSIVE folders(id) AS (
                SELECT ? UNION SELECT c.id FROM plus_collection c JOIN folders f ON c.parent=f.id
            ) SELECT DISTINCT part,revision FROM plus_collection_member WHERE folder IN (SELECT id FROM folders)
            """ if recursive else "SELECT part,revision FROM plus_collection_member WHERE folder=?"
        heads = {r["part_id"]: r["id"] for r in self.catalog.components()}
        return sorted({rid or heads[pid] for pid, rid in self.db.execute(paths, (key,))
                       if rid or pid in heads})
