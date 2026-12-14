# SPDX-License-Identifier: LGPL-2.1-or-later
"""Immutable blobs, online SQLite backups and non-destructive checkout."""
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path, PureWindowsPath
import shutil
import sqlite3
import tempfile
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


def _publish(stage, target):
    if os.name == "nt":
        os.rename(stage, target)  # Windows refuses an occupied destination.
    else:
        os.link(stage, target)


def check_db(db):
    if (db.execute("PRAGMA application_id").fetchone()[0] != schema.APPLICATION_ID or
            db.execute("PRAGMA user_version").fetchone()[0] not in (1, 2, 3, schema.VERSION)):
        raise ValueError("Unknown Croft PLM database or schema version")
    if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or db.execute(
            "PRAGMA foreign_key_check").fetchone() is not None:
        raise ValueError("Catalog integrity check failed")
    if db.execute("SELECT 1 FROM revision r LEFT JOIN publication p ON r.id=p.revision_id "
                  "WHERE p.revision_id IS NULL").fetchone():
        raise ValueError("Incomplete revision")
    return db.execute("SELECT id FROM workspace").fetchone()[0]


def _backup(db, target):
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / "catalog.sqlite"
        with closing(sqlite3.connect(stage)) as snapshot:
            db.backup(snapshot)
            snapshot.execute("PRAGMA journal_mode=DELETE")
            check_db(snapshot)
        _publish(stage, target)
    return target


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


def restore_database(snapshot, database, vault):
    """Validate a closed snapshot and every referenced blob before publishing."""
    storage = Vault(vault, database)
    if os.path.lexists(storage.database):
        raise FileExistsError(storage.database)
    path = Path(snapshot).resolve()
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        storage.bind(check_db(db))
        for code, in db.execute("SELECT sha256 FROM artifact"):
            storage.verify(code)
        storage.database.parent.mkdir(parents=True, exist_ok=True)
        return _backup(db, storage.database)
