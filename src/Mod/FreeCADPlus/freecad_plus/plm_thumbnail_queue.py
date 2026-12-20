# SPDX-License-Identifier: LGPL-2.1-or-later
"""Render immutable PLM revisions in a separate FreeCAD process."""
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from uuid import UUID

import FreeCAD as App
from PySide6 import QtCore as C, QtGui as G

from croft_plm import schema
from croft_plm.engine import Catalog
from croft_plm.vault import Vault

from . import diagnostics, plm_viewer, plm_work


class ThumbnailQueue(C.QObject):
    updated = C.Signal()

    def __init__(self, library, parent):
        super().__init__(parent)
        self.library = library
        catalog = library.catalog
        self.database = catalog.vault.database
        self.vault = catalog.vault.root
        self.workspace = catalog.workspace
        self.images = plm_viewer.thumbnail_directory()
        identity = sha256(f"{self.database}:{self.workspace}".encode()).hexdigest()
        self.jobs = self.images.parent / "jobs" / identity
        self.profile = None
        self.closing = False
        self.backfill = True
        self.process = C.QProcess(self)
        self.process.setStandardOutputFile(C.QProcess.nullDevice())
        self.process.setStandardErrorFile(C.QProcess.nullDevice())
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.process_error)
        self.start_timer = C.QTimer(self, singleShot=True)
        self.start_timer.timeout.connect(self.start)
        self.start_timer.start(0)
        C.QCoreApplication.instance().aboutToQuit.connect(self.close)

    def enqueue(self, revision_ids, *, force=False):
        try:
            for key in revision_ids:
                key = str(UUID(key))
                row = self.library.catalog.revision(key)
                if (force or not plm_viewer.thumbnail_path(self.library, row).is_file()
                        or not plm_viewer.mesh_path(self.library, row).is_file()):
                    self.jobs.mkdir(parents=True, exist_ok=True)
                    (self.jobs / (key + ".job")).touch(exist_ok=True)
            self.start_timer.start(0)
        except (OSError, ValueError, sqlite3.Error) as error:
            self.warn(str(error))
            return False
        return True

    def pending(self, key):
        running = self.process.state() != C.QProcess.NotRunning or self.start_timer.isActive()
        return running and (self.jobs / (key + ".job")).is_file()

    def start(self):
        if self.closing or self.process.state() != C.QProcess.NotRunning:
            return
        try:
            if not self.backfill and not any(self.jobs.glob("*.job")):
                return
            self.jobs.mkdir(parents=True, exist_ok=True)
            self.profile = C.QTemporaryDir()
            if not self.profile.isValid():
                raise OSError("Could not create a temporary thumbnail worker profile")
            directory = Path(self.profile.path())
            macro = directory / "render.FCMacro"
            arguments = tuple(map(str, (self.jobs, self.images, self.database, self.vault, directory)))
            macro.write_text("from freecad_plus.plm_thumbnail_queue import run_worker\n"
                             f"run_worker({arguments!r}, {self.workspace!r}, "
                             f"backfill={self.backfill!r})\n", encoding="utf8")
            environment = C.QProcessEnvironment.systemEnvironment()
            for name in ("FREECAD_USER_HOME", "FREECAD_USER_DATA", "FREECAD_USER_TEMP"):
                environment.insert(name, str(directory))
            self.process.setProcessEnvironment(environment)
            self.process.setWorkingDirectory(str(directory))
            self.process.start(C.QCoreApplication.applicationFilePath(), ["--hidden", str(macro)])
        except OSError as error:
            self.profile = None
            self.warn(str(error))
            self.updated.emit()

    def process_error(self, error):
        if error == C.QProcess.FailedToStart and not self.closing:
            self.profile = None
            self.warn(self.process.errorString())
            self.updated.emit()

    def finished(self, exit_code, exit_status):
        if self.closing:
            return
        try:
            if exit_code or exit_status != C.QProcess.NormalExit or self.profile is None:
                raise OSError("The thumbnail worker exited unexpectedly. Jobs are saved for retry.")
            result = Path(self.profile.path()) / "result.json"
            report = json.loads(result.read_text(encoding="utf8"))
            if report.get("backfilled"):
                self.backfill = False
            if report.get("failed"):
                self.warn(report["failed"])
            if report.get("error"):
                self.warn(report["error"])
            else:
                self.start_timer.start(5000 if report.get("busy") else 0)
        except (OSError, ValueError) as error:
            self.warn(str(error))
        finally:
            self.profile = None
            self.updated.emit()

    def close(self):
        self.closing = True
        self.start_timer.stop()
        if self.process.state() != C.QProcess.NotRunning:
            self.process.kill()
            self.process.waitForFinished(1000)
        self.profile = None

    @staticmethod
    def warn(message):
        diagnostics.report("Croft PLM thumbnail worker: " + str(message),
                           event="plm_thumbnail_worker", level="warning")


def run_worker(arguments, workspace, *, backfill=False):
    """The hidden application owns its CAD documents and cannot write the catalog."""
    jobs, images, database, vault, profile = map(Path, arguments)
    result = {}
    lock = C.QLockFile(str(jobs / "worker.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        result["busy"] = True
    else:
        catalog = Catalog.__new__(Catalog)
        catalog._db = None
        catalog._lease = None
        catalog._dirty = False
        try:
            catalog.vault = Vault(vault, database)
            catalog._db = db = sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA query_only=ON")
            if (db.execute("PRAGMA application_id").fetchone()[0] != schema.APPLICATION_ID
                    or db.execute("PRAGMA user_version").fetchone()[0] != schema.VERSION):
                raise ValueError("The catalog schema changed before thumbnails could be rendered")
            catalog.workspace = db.execute("SELECT id FROM workspace").fetchone()[0]
            if catalog.workspace != workspace:
                raise ValueError("The catalog identity changed before thumbnails could be rendered")
            catalog.vault.bind(workspace)
            catalog.actor = db.execute("SELECT actor_id FROM membership WHERE role='owner'").fetchone()[0]
            library = plm_work.Library(catalog, App.ParamGet("User parameter:BaseApp/Preferences/PLMThumbnailWorker"))
            failures = []
            def drain_jobs():
                for job in sorted(jobs.glob("*.job"), key=lambda path: path.stat().st_mtime):
                    try:
                        render_job(library, str(UUID(job.stem)), images)
                        job.unlink()
                        job.with_suffix(".mesh-failed").unlink(missing_ok=True)
                    except Exception as error:
                        job.replace(job.with_suffix(".failed"))
                        failures.append(f"{job.stem}: {error}")

            drain_jobs()
            if backfill:
                # Finish the SQL read before rendering. The owner can keep writing
                # new revisions while we visit the immutable snapshots.
                rows = db.execute("SELECT id, sha256 FROM history ORDER BY recorded_at DESC").fetchall()
                for row in rows:
                    drain_jobs()
                    path = plm_viewer.mesh_path(library, row, thumbnail_dir=images)
                    failed = jobs / (row["id"] + ".mesh-failed")
                    if path.is_file() or failed.is_file():
                        continue
                    try:
                        revision = catalog.revision(row["id"])
                        prepare_mesh(library, revision, images, matching_draft(catalog, revision))
                    except Exception as error:
                        failed.touch()
                        failures.append(f"{row['id']}: {error}")
                result["backfilled"] = True
                drain_jobs()
            if failures:
                result["failed"] = "\n".join(failures)[:2000]
        except Exception as error:
            result["error"] = str(error)
        finally:
            catalog.close()
            lock.unlock()
    (profile / "result.json").write_text(json.dumps(result), encoding="utf8")


def matching_draft(catalog, row):
    draft = catalog.revision(row["base_id"]) if not row["draft"] and row["base_id"] else None
    if draft is not None and (draft["sha256"] != row["sha256"]
                              or catalog.placements(draft["id"]) != catalog.placements(row["id"])):
        return None
    return draft


def prepare_mesh(library, row, directory, draft):
    target = plm_viewer.mesh_path(library, row, thumbnail_dir=directory)
    saved = plm_viewer.cached_mesh(target)
    if saved is not None:
        return saved[0]
    if draft is not None:
        saved = plm_viewer.load_mesh(library, draft["id"], with_count=True, thumbnail_dir=directory)
        if not plm_viewer.save_mesh(target, *saved):
            raise OSError("Could not save the Quick Preview mesh")
        return saved[0]
    mesh = plm_viewer.load_mesh(library, row["id"], thumbnail_dir=directory)
    if not target.is_file():
        raise OSError("Could not save the Quick Preview mesh")
    return mesh


def render_job(library, key, directory):
    row = library.catalog.revision(key)
    draft = matching_draft(library.catalog, row)
    target = plm_viewer.thumbnail_path(library, row, directory=directory)
    mesh = prepare_mesh(library, row, directory, draft)
    if target.is_file() and not G.QPixmap(str(target), "JPEG").isNull():
        return
    image = plm_viewer.cached_thumbnail(library, row, directory=directory)
    if image is None and draft is not None:
        draft_path = plm_viewer.thumbnail_path(library, draft, directory=directory)
        if draft_path.is_file() and not G.QPixmap(str(draft_path), "JPEG").isNull():
            data = draft_path.read_bytes()
            cache = C.QSaveFile(str(target))
            if not cache.open(C.QIODevice.WriteOnly) or cache.write(data) != len(data) or not cache.commit():
                raise OSError(cache.errorString())
            return
        image = plm_viewer.cached_thumbnail(library, draft, directory=directory)
    if image is None:
        plm_viewer.render_thumbnail(library, row, directory=directory, mesh=mesh)
    else:
        plm_viewer.save_thumbnail(target, image)
