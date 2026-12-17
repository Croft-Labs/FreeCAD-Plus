# SPDX-License-Identifier: LGPL-2.1-or-later
"""FreeCAD catalog folder organization, independent of assembly occurrences."""
from uuid import uuid4

from croft_plm.workspace import Workspace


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
        return {r["id"]: dict(r) for r in self.db.execute(
            "SELECT * FROM plus_collection ORDER BY name_key,id")}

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
        if expected is not None and folders.get(key) != expected:
            raise ValueError("The collection changed. Refresh and try again.")
        name = name.strip()
        if not name or not name.isprintable() or len(name) > 80 or "/" in name:
            raise ValueError("Use a collection name of 1 to 80 characters without slashes.")
        self._parent(key, parent, folders)
        if any(r["id"] != key and r["parent"] == parent and r["name_key"] == name.casefold()
               for r in folders.values()):
            raise ValueError("A collection with this name already exists here.")
        self.db.execute("""
            INSERT INTO plus_collection VALUES (?,?,?,?)
            ON CONFLICT(id) DO UPDATE SET name=excluded.name,name_key=excluded.name_key,parent=excluded.parent
            """, (key, name, name.casefold(), parent))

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
                    add(descendants, key)

            add(self.STARTERS)

    def update(self, row, *, name, parent):
        with self.workspace.write():
            self._save(row["id"], name, parent, expected=row)

    def _add(self, key, rid, pinned):
        row = self.catalog.revision(rid)
        if row["disposition"] == "abandoned":
            raise ValueError("Choose a revision that was not abandoned.")
        self.db.execute("INSERT OR IGNORE INTO plus_collection_member VALUES (?,?,?)",
                        (key, row["part_id"], rid if pinned else None))

    def add(self, key, rid, *, pinned=False):
        with self.workspace.write():
            self._add(key, rid, pinned)

    def remove(self, key, rid):
        part = self.catalog.revision(rid)["part_id"]
        with self.workspace.write():
            self.db.execute("DELETE FROM plus_collection_member WHERE folder=? AND part=? AND revision=?",
                            (key, part, rid))
            current = next((r for r in self.catalog.components() if r["part_id"] == part), None)
            if current and current["id"] == rid:
                self.db.execute("DELETE FROM plus_collection_member WHERE folder=? AND part=? AND revision IS NULL",
                                (key, part))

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
