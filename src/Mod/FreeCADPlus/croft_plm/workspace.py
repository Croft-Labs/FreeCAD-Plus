# SPDX-License-Identifier: LGPL-2.1-or-later
"""Project navigation and downstream artifacts. Never infer a new root from a CAD save."""
from contextlib import contextmanager
from pathlib import Path
import shutil
import tempfile
import zipfile

from .engine import _id, _now, _key
from .vault import digest


class Workspace:
    def __init__(self, catalog):
        self.c = catalog
        self.db = catalog._db

    @contextmanager
    def write(self):
        self.c.require_writer()
        self.c.vault.bind(self.c.workspace)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
            self.c._dirty = True
        except BaseException:
            self.db.rollback()
            raise

    def projects(self):
        return [dict(r) for r in self.db.execute("""
            SELECT p.id,p.name,s.root_id,s.seq,coalesce(s.archived,0) archived,s.created_at
            FROM project p LEFT JOIN project_state s ON s.seq=(
                SELECT max(seq) FROM project_state WHERE project_id=p.id)
            ORDER BY s.seq DESC,p.name_key""")]

    def require(self, project, *, allow_archive=False):
        row = self.db.execute("SELECT max(seq) FROM project_state WHERE project_id=?",
                              (project['id'],)).fetchone()
        if row[0] != project['seq']:
            raise ValueError("The project changed in another window. Refresh before continuing.")
        if project['archived'] and not allow_archive:
            raise ValueError("Restore this archived project before changing it.")

    def pin(self, name, key, previous=None, *, archived=False):
        name = name.strip()
        if not name or not name.isprintable():
            raise ValueError("Enter a project name.")
        with self.write():
            item = self.item(key)
            if item['kind'] == 'Mesh':
                raise ValueError("Select the source revision, not a derived mesh.")
            if previous:
                self.require(previous, allow_archive=True)
                pid = previous['id']
                if previous['archived'] and key != previous['root_id']:
                    raise ValueError("Restore the project before changing its top-level file.")
            else:
                pid = _id()
                if self.db.execute("SELECT 1 FROM project WHERE name_key=?", (_key(name),)).fetchone():
                    raise ValueError("A project already uses this name.")
                self.db.execute("INSERT INTO project VALUES (?,?,?,?)",
                                (pid, self.c.workspace, name, _key(name)))
            self.db.execute("INSERT INTO project_state(project_id,root_id,archived,actor_id,created_at) "
                            "VALUES (?,?,?,?,?)", (pid, key, int(archived), self.c.actor, _now()))
        return pid

    def link(self, project, key):
        with self.write():
            self.require(project)
            self.db.execute("INSERT OR IGNORE INTO project_link VALUES (?,?,?,?)",
                            (project['id'], key, self.c.actor, _now()))

    def related(self, project):
        # Keep pre-workspace check-in memberships visible without adding BOM edges.
        physical = {r['part_id'] for r in self.structure(project['root_id']).values() if r.get('part_id')}
        members = self.c.projects().get(project['name'], set()) - physical
        keys = {r[0] for r in self.db.execute("SELECT item_id FROM project_link WHERE project_id=?",
                                              (project['id'],))}
        keys.update(r['id'] for r in self.c.components() if r['part_id'] in members)
        return [self.item(k) for k in sorted(keys) if k != project['root_id']]

    def item(self, key):
        file = self.db.execute("SELECT rowid AS sequence,* FROM managed_file WHERE id=?", (key,)).fetchone()
        if file:
            n = file['sequence']
            return dict(file, part_name=Path(file['filename']).stem,
                        part_number=f"EXT-{n:05}" if file['kind'] == 'STL' else f"PS-{n:05}",
                        label=self.file_label(file), latest=self.file_label(file), children={})
        row = self.c.revision(key)
        children = self.c.bom(key)
        head = self.c.head(row['part_id'])
        if head['disposition'] == 'abandoned':
            head = self.c._find(row['part_id'], "draft=0") or row
        return dict(row, kind="Assembly" if children else "Part", latest=head['label'], children=children)

    def file_label(self, row):
        prefix = {'STL': 'Download ', 'Mesh': 'Mesh ', '3MF': 'S'}[row['kind']]
        if not row['origin_id']:
            return prefix + '01'
        i = self.db.execute("SELECT count(*) FROM managed_file WHERE origin_id=? AND kind=? AND rowid<=?",
                            (row['origin_id'], row['kind'], row['sequence'])).fetchone()[0]
        return prefix + f"{i:02}"

    def library(self, *, history=False):
        if history:
            for r in self.db.execute("SELECT id FROM history WHERE disposition IS NOT 'abandoned' "
                                     "ORDER BY number_key,ordinal DESC"):
                yield self.item(r[0])
        else:
            for r in self.c.components():
                yield self.item(r['id'])
        for r in self.db.execute("SELECT id FROM managed_file WHERE kind!='Mesh' ORDER BY rowid DESC"):
            yield self.item(r[0])

    def structure(self, key):
        if not key:
            return {}
        root = self.item(key)
        if not root['children']:
            return {key: root}
        return {k: self.item(k) for k in self.c.dependency_graph(key)}

    def incoming(self, key):
        rows = self.db.execute("""
            WITH RECURSIVE parents(id) AS (
                SELECT ? UNION SELECT o.parent_id FROM occurrence o JOIN parents ON o.child_id=parents.id)
            SELECT id FROM parents""", (key,))
        ancestors = {r[0] for r in rows}
        return [p for p in self.projects() if p['root_id'] in ancestors]

    def add_file(self, path, source='', *, origin=None, mesh=False):
        self.c.require_writer()
        path = Path(path)
        kind = path.suffix[1:].upper()
        if kind not in ('STL', '3MF') or not path.is_file() or not path.stat().st_size:
            raise ValueError("Choose a nonempty STL or 3MF file.")
        if kind == '3MF' and not zipfile.is_zipfile(path):
            raise ValueError("Invalid 3MF container.")
        if mesh:
            if kind != 'STL' or not origin or self.item(origin)['kind'] != 'Part':
                raise ValueError("A mesh needs a specific CAD part revision.")
            kind = 'Mesh'
        elif origin and kind != '3MF':
            raise ValueError("Expected a 3MF print setup.")
        sha = digest(path)
        size = self.c.vault.put(path, sha)
        with self.write():
            existing = self.db.execute("SELECT id FROM managed_file WHERE kind=? AND origin_id IS ? "
                                       "AND sha256=?", (kind, origin, sha)).fetchone()
            if existing:
                return existing[0]
            key = _id()
            self.db.execute("INSERT OR IGNORE INTO artifact VALUES (?,?)", (sha, size))
            self.db.execute("INSERT INTO managed_file VALUES (?,?,?,?,?,?,?,?)",
                            (key, kind, path.name, sha, source.strip(), origin, self.c.actor, _now()))
            return key

    def setups(self, key):
        return [self.item(r[0]) for r in self.db.execute(
            "SELECT id FROM managed_file WHERE kind='3MF' AND origin_id=? ORDER BY rowid DESC", (key,))]

    def plate(self, key):
        row = self.item(key)
        if row['kind'] == 'Part':
            mesh = self.db.execute("SELECT id FROM managed_file WHERE kind='Mesh' AND origin_id=? "
                                   "ORDER BY rowid DESC LIMIT 1", (key,)).fetchone()
            if not mesh:
                raise ValueError("Open this revision in the FreeCAD Plus workspace and choose Publish print mesh.")
            row = self.item(mesh[0])
        if row['kind'] not in ('Mesh', 'STL', '3MF'):
            raise ValueError("Select a printable child.")
        blob = self.c.vault.verify(row['sha256'])
        # Hand the native loader an isolated working copy, never a writable vault object.
        folder = Path(tempfile.mkdtemp(prefix='plate-', dir=self.c.vault.database.parent))
        suffix = '.3mf' if row['kind'] == '3MF' else '.stl'
        name = Path(row['filename']).stem
        if any(c in name for c in '<>:"/\\|?*') or not name or not name.isprintable():
            name = 'Model'
        path = folder / (name[:90] + '-' + row['sha256'][:10] + suffix)
        shutil.copyfile(blob, path)
        if digest(path) != row['sha256']:
            raise ValueError("Plate file verification failed.")
        return path

    def record(self, key, completed, accepted, allocated, note, *, project=None, setup=None):
        with self.write():
            if self.item(key)['kind'] not in ('Part', 'STL', '3MF'):
                raise ValueError("Choose a printable item.")
            if setup and setup not in [s['id'] for s in self.setups(key)]:
                raise ValueError("The print setup belongs to another source.")
            if project:
                self.require(project)
                if key not in self.structure(project['root_id']):
                    raise ValueError("This revision is not used in the project.")
            if not 0 <= allocated <= accepted <= completed or (allocated and not project):
                raise ValueError("Allocated copies must be accepted, and accepted copies must be completed.")
            self.db.execute("INSERT INTO print_record VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                            (_id(), key, setup, project['seq'] if project else None,
                             'Completed' if completed else 'Failed', completed, accepted,
                             allocated, note, self.c.actor, _now()))

    def prints(self, key):
        return [dict(r) for r in self.db.execute(
            "SELECT r.*,s.project_id FROM print_record r LEFT JOIN project_state s ON s.seq=r.project_seq "
            "WHERE r.item_id=? ORDER BY r.recorded_at DESC", (key,))]
