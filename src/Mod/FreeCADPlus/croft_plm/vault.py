# SPDX-License-Identifier: LGPL-2.1-or-later
"""Immutable blobs, online SQLite backups and non-destructive checkout."""
from contextlib import closing
from functools import lru_cache
from hashlib import sha256
import json
import os
import posixpath
from pathlib import Path, PureWindowsPath
import shutil
import sqlite3
import tempfile
import unicodedata
from uuid import uuid4

from . import schema


def digest(path):
    hasher = sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


def locator(value, *, filename=False):
    """Allow leading parent segments, but never rooted, aliased or device paths."""
    parts = value.split("/")
    if filename and len(parts) != 1:
        raise ValueError("Expected a filename")
    for i, part in enumerate(parts):
        if part == ".." and not filename and (not i or parts[i - 1] == ".."):
            continue
        reserved = (os.path.isreserved(part) if hasattr(os.path, "isreserved")
                    else PureWindowsPath(part).is_reserved())
        if (not part or part.endswith((" ", ".")) or reserved
                or any(ord(c) < 32 or c in '<>:"|?*\\' for c in part)):
            raise ValueError(f"Invalid relative locator: {value}")
    if not parts[-1].lower().endswith(".cadprt"):
        raise ValueError("Expected an independent .cadprt file")
    return parts


def resolve_paths(revision_id, revision, placements):
    """Resolve every native relative path in memory before writing a checkout."""
    def _key(path):
        return unicodedata.normalize("NFC", path).casefold()

    entries, names = {}, {}
    root = revision(revision_id)["filename"]

    def visit(rid, path, ancestry):
        rev = revision(rid)
        if rev["part_id"] in ancestry:
            raise ValueError("Circular assembly ancestry")
        key = _key(path)
        if key in entries:
            if entries[key] != (path, rid):
                raise ValueError("Conflicting pinned revisions at one path")
            return
        filename = posixpath.basename(path)
        # Two independently staged headers can pin the same excluded pin.
        # Keep both locators. A different revision remains ambiguous even if
        # the underlying bytes match, as does any repeated assembly filename.
        previous = names.setdefault(_key(filename), (path, rid))
        if previous[0] != path and (previous[1] != rid or placements(rid)):
            raise ValueError("Ambiguous FreeCAD filename in checkout")
        entries[key] = path, rid
        for relative, child in placements(rid).values():
            locator(relative)
            target = posixpath.normpath(posixpath.join(posixpath.dirname(path), relative))
            visit(child, target, ancestry | {rev["part_id"]})

    locator(root, filename=True)
    visit(revision_id, root, set())
    # Start far enough below the new directory for sibling ../ paths.
    depth = max(path.split("/").count("..") for path, _ in entries.values())
    prefix = "parent/" * depth
    def rebase(path):
        return posixpath.normpath(prefix + path)
    return {rebase(p): r for p, r in entries.values()}, rebase(root)

def _verify_links(db):
    """Rehearse every historical layout, including drafts and obsolete assemblies."""
    rows = {rid: dict(part_id=part, filename=name, draft=draft, base=base, sha256=code)
            for rid, part, name, draft, base, code in db.execute(
                "SELECT id,part_id,filename,draft,base_id,sha256 FROM revision")}
    links = {rid: {} for rid in rows}
    for parent, placement, path, child in db.execute(
            "SELECT parent_id,placement_id,locator,child_id FROM occurrence"):
        links[parent][placement] = path, child
    for rid, row in rows.items():
        resolve_paths(rid, rows.__getitem__, links.__getitem__)
        if row["draft"]:
            continue
        base = row["base"]
        if (base not in rows or not rows[base]["draft"] or rows[base]["part_id"] != row["part_id"]
                or rows[base]["sha256"] != row["sha256"]
                or links[base].keys() != links[rid].keys()):
            raise ValueError("Release differs from its checked-in snapshot")
        for placement, (path, child) in links[rid].items():
            original, pin = links[base][placement]
            if (original != path or rows[child]["draft"]
                    or (pin != child and rows[child]["base"] != pin)):
                raise ValueError("Release contains a mismatched child revision")


def _publish(stage, target):
    if os.name == "nt":
        os.rename(stage, target)  # Windows refuses an occupied destination.
    else:
        os.link(stage, target)


def _structure(db):
    return {(kind, name): " ".join(sql.split()) for kind, name, sql in db.execute(
        "SELECT type,name,sql FROM sqlite_schema WHERE sql IS NOT NULL AND name NOT GLOB 'sqlite_*'")}


@lru_cache(maxsize=4)
def _required(version):
    # A version stamp and intact pages alone do not guarantee the foreign keys,
    # sealing triggers, unique indexes and history views still exist.
    with closing(sqlite3.connect(":memory:")) as model:
        model.executescript(schema.SCHEMA)
        for level, script in ((2, schema.PROJECTS), (3, schema.WORKFLOW), (4, schema.EFFECTIVITY),
                              (5, schema.WORKSPACE), (6, schema.SLICER)):
            if version >= level:
                model.executescript(script)
        return _structure(model)


def check_db(db):
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if (db.execute("PRAGMA application_id").fetchone()[0] != schema.APPLICATION_ID or
            version not in (1, 2, 3, 4, 5, schema.VERSION)):
        raise ValueError("Unknown Croft PLM database or schema version")
    actual = _structure(db)
    for key, sql in _required(version).items():
        if actual.get(key) != sql:
            raise ValueError(f"Missing or incompatible catalog {key[0]}: {key[1]}")
    if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or db.execute(
            "PRAGMA foreign_key_check").fetchone() is not None:
        raise ValueError("Catalog integrity check failed")
    owners = db.execute("SELECT workspace_id FROM membership WHERE role='owner'").fetchall()
    if len(owners) != 1:
        raise ValueError("Expected one local catalog owner")
    if db.execute("SELECT 1 FROM revision r LEFT JOIN publication p ON r.id=p.revision_id "
                  "WHERE p.revision_id IS NULL").fetchone():
        raise ValueError("Incomplete revision")
    if version >= 5:
        if db.execute("SELECT revision_id FROM publication EXCEPT SELECT revision_id FROM workspace_item").fetchone() \
                or db.execute("SELECT id FROM managed_file EXCEPT SELECT file_id FROM workspace_item").fetchone():
            raise ValueError("Missing workspace item")
    if version >= 3:
        if db.execute("SELECT 1 FROM change_set c LEFT JOIN change_detail d ON c.id=d.change_id "
                      "WHERE d.change_id IS NULL").fetchone():
            raise ValueError("Incomplete change history")
        for field in ("part_id", "working_path"):
            if db.execute(f"SELECT 1 FROM active_checkout GROUP BY {field} HAVING count(*)>1").fetchone():
                raise ValueError("Conflicting active checkouts")
    return owners[0][0]


def _standalone(path):
    for suffix in ("-wal", "-shm", "-journal"):
        if os.path.lexists(str(path) + suffix):
            raise ValueError(f"SQLite sidecar present. Use a closed backup and a fresh destination: {path}")


def _backup(db, target, *, verify=None):
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / "catalog.sqlite"
        with closing(sqlite3.connect(stage)) as snapshot:
            db.backup(snapshot)
            snapshot.execute("PRAGMA journal_mode=DELETE")
            if verify is None:
                check_db(snapshot)
            else:
                verify(snapshot)
        _standalone(target)
        _publish(stage, target)
    return target


def catalog_lease(workspace, database):
    """Hold a shared local lease on one active path per workspace.

    Different restored copies may be inspected concurrently, but only clients
    holding the same path can write. OS handles are released even after a crash.
    """
    root = Path(os.getenv("LOCALAPPDATA") or tempfile.gettempdir()) / "Croft PLM" / "leases"
    root.mkdir(parents=True, exist_ok=True)
    token = sha256(workspace.encode()).hexdigest()
    path = root / token
    key = sha256(os.fsencode(os.path.normcase(str(database)))).digest()
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes as w
        import msvcrt
        create = ctypes.WinDLL('kernel32', use_last_error=True).CreateFileW
        create.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE]
        create.restype = w.HANDLE
        def acquire(write):
            handle = create(str(path), 0xc0000000 if write else 0x80000000,
                            0 if write else 1, None, 4, 0x80, None)
            if handle == w.HANDLE(-1).value:
                if ctypes.get_last_error() == 32:
                    return None
                raise ctypes.WinError(ctypes.get_last_error())
            flags = os.O_BINARY | (os.O_RDWR if write else os.O_RDONLY)
            return os.fdopen(msvcrt.open_osfhandle(handle, flags), 'r+b' if write else 'rb')
    else:
        import fcntl
        def acquire(write):
            h = path.open("a+b")
            try:
                fcntl.flock(h, fcntl.LOCK_NB | (fcntl.LOCK_EX if write else fcntl.LOCK_SH))
            except BlockingIOError:
                h.close()
                return None
            return h
    stream = acquire(True)
    if stream:
        with stream:
            stream.truncate(0)
            stream.write(key)
    stream = acquire(False)
    if stream and stream.read() == key:
        return stream
    if stream:
        stream.close()
    return None


class Vault:
    def __init__(self, directory, database):
        self.root = Path(directory).expanduser().resolve()
        self.database = Path(database).expanduser().resolve()
        if self.database.is_relative_to(self.root):
            raise ValueError("Keep the live SQLite catalog outside the synced vault")
        self.marker = self.root / ".croft-plm"

    def bind(self, workspace, *, create=False):
        if create:
            self.root.mkdir(parents=True, exist_ok=True)
            if any(self.root.iterdir()):
                raise ValueError("Choose an empty vault for a new catalog or restore its backup")
            with self.marker.open("x", encoding="ascii") as stream:
                stream.write(workspace)
        if not self.marker.is_file() or self.marker.read_text("ascii") != workspace:
            raise ValueError("Vault does not match this Croft PLM catalog")

    def blob(self, code):
        if len(code) != 64 or any(c not in "0123456789abcdef" for c in code):
            raise ValueError("Invalid content hash")
        path = self.root / "objects" / code[:2] / code
        if path.resolve() != path:
            raise ValueError("Unexpected redirect inside vault")
        return path

    def verify(self, code):
        path = self.blob(code)
        if not path.is_file() or digest(path) != code:
            raise ValueError(f"Missing or damaged PLM content {code}")
        return path

    def verify_catalog(self, db):
        workspace = check_db(db)
        self.bind(workspace)
        _verify_links(db)
        if db.execute("PRAGMA user_version").fetchone()[0] >= 6:
            from .slicing import verify_history
            verify_history(db, self)
        for code, size in db.execute("SELECT sha256,byte_count FROM artifact"):
            if self.verify(code).stat().st_size != size:
                raise ValueError("Artifact length mismatch")
        self.bind(workspace)

    def put(self, source, code):
        source = Path(source).resolve()
        if source.is_relative_to(self.root):
            raise ValueError("Check in a working copy outside the immutable vault")
        target = self.blob(code)
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
                stage = Path(tmp) / "payload"
                with source.open("rb") as src, stage.open("xb") as dst:
                    shutil.copyfileobj(src, dst)
                    dst.flush()
                    os.fsync(dst.fileno())
                if digest(stage) != code:
                    raise ValueError("Working file changed since inspection")
                try:
                    _publish(stage, target)
                except FileExistsError:
                    pass
        return self.verify(code).stat().st_size

    def backup(self, db):
        folder = self.root / "backups"
        if folder.resolve() != folder:
            raise ValueError("Unexpected backup directory redirect")
        folder.mkdir(exist_ok=True)
        return _backup(db, folder / f"{uuid4()}.sqlite")

    def checkout(self, layout, root_file, destination, *, manifest=None, validate=None):
        """Publish only a complete graph in a new directory. Never edit the vault."""
        dest = Path(destination).expanduser()
        if dest.is_symlink() or dest.exists():
            raise FileExistsError(dest)
        dest = dest.resolve()
        if dest.is_relative_to(self.root):
            raise ValueError("Choose a checkout directory outside the vault")
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            directory = Path(tmp) / "work"
            directory.mkdir()
            for relative, code in layout.items():
                target = directory / relative
                if not target.resolve().is_relative_to(directory):
                    raise ValueError("Invalid checkout path")
                target.parent.mkdir(parents=True, exist_ok=True)
                with self.blob(code).open("rb") as src, target.open("xb") as dst:
                    shutil.copyfileobj(src, dst)
                if digest(target) != code:
                    raise ValueError("Damaged content during checkout")
            if validate is not None:
                validate(directory / root_file)
            if manifest is not None:
                with (directory / "croft-plm.json").open("x", encoding="utf-8") as stream:
                    json.dump(manifest, stream, indent=2, ensure_ascii=False)
                    stream.write("\n")
            if os.path.lexists(dest):
                raise FileExistsError(dest)
            directory.rename(dest)
        return dest / root_file


def _open_snapshot(path):
    _standalone(path)
    if not path.is_file() or path.is_symlink():
        raise ValueError("Choose a standalone Croft PLM backup")
    return sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)


def list_backups(vault):
    """Inventory standalone backups newest first. Report unreadable files individually.

    The timestamp is a sorting aid. Only restore_database verifies all CAD content.
    """
    root = Path(vault).expanduser().resolve()
    marker = (root / ".croft-plm").read_text("ascii")
    folder = root / "backups"
    if folder.resolve() != folder:
        raise ValueError("Unexpected backup directory redirect")
    result = []
    for path in folder.glob("*.sqlite"):
        info = dict(path=path, modified=0, error=None)
        try:
            info["modified"] = path.stat().st_mtime_ns
            with closing(_open_snapshot(path)) as db:
                if check_db(db) != marker:
                    raise ValueError("Backup belongs to another vault")
                info["schema"] = db.execute("PRAGMA user_version").fetchone()[0]
                info["revisions"] = db.execute("SELECT count(*) FROM revision").fetchone()[0]
                info["changes"], info["last_change"] = db.execute(
                    "SELECT count(*),max(recorded_at) FROM change_set").fetchone()
                info["checkouts"] = (db.execute("SELECT count(*) FROM active_checkout").fetchone()[0]
                                     if info["schema"] >= 3 else 0)
        except (OSError, ValueError, sqlite3.Error) as exc:
            info["error"] = str(exc)
        result.append(info)
    return sorted(result, key=lambda item: item["modified"], reverse=True)


def restore_database(snapshot, database, vault):
    """Validate the staged copy and every referenced blob before publishing it."""
    requested = Path(database).expanduser()
    if os.path.lexists(requested):
        raise FileExistsError(requested)
    storage = Vault(vault, requested)
    _standalone(storage.database)
    with closing(_open_snapshot(Path(snapshot).expanduser())) as db:
        storage.bind(check_db(db))
        storage.database.parent.mkdir(parents=True, exist_ok=True)
        return _backup(db, storage.database, verify=storage.verify_catalog)
