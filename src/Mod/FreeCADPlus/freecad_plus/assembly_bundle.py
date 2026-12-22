# SPDX-License-Identifier: LGPL-2.1-or-later
"""Self-contained assembly archives with isolated native document workspaces."""
from contextlib import contextmanager
from dataclasses import dataclass, field
import json
import os
from pathlib import Path, PurePosixPath
from shutil import copyfileobj
from tempfile import NamedTemporaryFile, TemporaryDirectory
from xml.etree import ElementTree
from zipfile import ZIP_STORED, ZipFile

import FreeCAD as App
from croft_plm import digest
from PySide6.QtCore import QLockFile

from . import document, external

EXTENSION = ".cadassy"
FORMAT = "FreeCAD Plus Assembly 1"
MANIFEST = "Assembly.json"
_sessions = {}


def _member(name):
    if not isinstance(name, str) or not name or "\\" in name or ":" in name:
        raise ValueError("Invalid assembly archive path")
    path = PurePosixPath(name)
    if (path.is_absolute() or ".." in path.parts or path.as_posix() != name
            or path.parts[0] != "Parts" or path.suffix.lower() != ".cadprt"
            or any(part.rstrip(" .") != part or part.split(".")[0].upper() in
                   {"CON", "PRN", "AUX", "NUL", *(f"{prefix}{i}" for prefix in ("COM", "LPT") for i in range(10))}
                   for part in path.parts)):
        raise ValueError("Invalid assembly archive path")
    return path


def _bundle_path(filename):
    path = Path(filename).resolve()
    if path.suffix.lower() != EXTENSION:
        raise ValueError("Choose a .cadassy assembly filename")
    return path


def _unpack(archive, folder):
    with ZipFile(archive) as zipped:
        names = zipped.namelist()
        if len(names) != len({name.casefold() for name in names}) or MANIFEST not in names:
            raise ValueError("Duplicate assembly archive entries or missing manifest")
        manifest = json.loads(zipped.read(MANIFEST))
        if not isinstance(manifest, dict) or manifest.get("format") != FORMAT:
            raise ValueError("Unsupported assembly bundle format")
        root = _member(manifest.get("root"))
        paths = {_member(name) for name in names if name != MANIFEST}
        if root not in paths:
            raise ValueError("The assembly root is missing")
        for member in paths:
            destination = folder.joinpath(*member.parts)
            destination.parent.mkdir(parents=True, exist_ok=True)
            with zipped.open(member.as_posix()) as stream, destination.open("xb") as out:
                copyfileobj(stream, out)
    path = folder.joinpath(*root.parts)
    graph = external.archive_graph(path, include_excluded=True, within=folder)
    if set(graph) != {folder.joinpath(*member.parts) for member in paths}:
        raise ValueError("The bundle contains files outside the assembly graph")
    return path, graph


@contextmanager
def relocated_part(source, destination, links, *, source_directory=None):
    """Yield an archive whose XLinks resolve within the destination graph."""
    with ZipFile(source) as saved:
        xml = ElementTree.fromstring(saved.read("Document.xml"))
        changed = False
        for link in xml.findall(".//XLink[@file]"):
            raw = link.get("file")
            if not raw:
                continue
            referenced = ((source_directory or source.parent) / raw).resolve()
            if referenced not in links:
                raise ValueError("An assembly link points to a file outside the saved graph")
            relative = os.path.relpath(links[referenced], destination.parent).replace("\\", "/")
            if relative != raw:
                link.set("file", relative)
                changed = True
        if not changed:
            yield source
            return
        with TemporaryDirectory(prefix="PlusAssemblyPart-") as temporary:
            staged = Path(temporary) / "Document.cadprt"
            with ZipFile(staged, "w") as output:
                for item in saved.infolist():
                    data = (ElementTree.tostring(xml, encoding="utf-8", xml_declaration=True)
                            if item.filename == "Document.xml" else saved.read(item))
                    output.writestr(item, data)
            yield staged


def _archive_part(source, graph, archive):
    """Keep native streams and write bundle-relative links."""
    member = graph[source]
    with relocated_part(source, member, graph) as relocated:
        archive.write(relocated, member.as_posix())


def pack(filename, destination, *, within=None, expected=None):
    """Write and validate a complete snapshot before replacing the destination."""
    path = Path(filename).resolve()
    target = _bundle_path(destination)
    graph = external.archive_graph(path, include_excluded=True, within=within)
    try:
        base = Path(os.path.commonpath([entry.parent for entry in graph]))
    except ValueError as error:
        raise ValueError("The assembly files must be on the same drive to create a bundle") from error
    members = {entry: _member("Parts/" + entry.relative_to(base).as_posix()) for entry in graph}
    if len(members) != len({entry.name.casefold() for entry in members.values()}):
        raise ValueError("Rename same-named component files before bundling this assembly")
    stage = None
    try:
        with NamedTemporaryFile(dir=target.parent, prefix=".cadassy-", suffix=".tmp", delete=False) as file:
            stage = Path(file.name)
        with ZipFile(stage, "w", ZIP_STORED) as bundle:
            bundle.writestr(MANIFEST, json.dumps({"format": FORMAT, "root": members[path].as_posix()}))
            for entry in graph:
                _archive_part(entry, members, bundle)
        with TemporaryDirectory(prefix="PlusAssemblyCheck-") as temporary:
            _unpack(stage, Path(temporary).resolve())
        lock = QLockFile(str(target.with_name(f".{target.name}.lock")))
        if not lock.tryLock(0):
            raise OSError("Another process is saving this assembly bundle")
        try:
            if expected is not None and (not target.is_file() or digest(target) != expected):
                raise ValueError("The assembly bundle changed on disk. Save to a new .cadassy file")
            os.replace(stage, target)
        finally:
            lock.unlock()
        return target
    finally:
        if stage is not None:
            stage.unlink(missing_ok=True)


@dataclass(eq=False)
class Session:
    filename: Path
    fingerprint: str
    temporary: TemporaryDirectory
    root: Path
    root_name: str
    directory: Path = field(init=False)

    def __post_init__(self):
        self.directory = Path(self.temporary.name).resolve()

    def members(self):
        return {Path(doc.FileName).resolve(): doc for doc in App.listDocuments().values()
                if doc.FileName and Path(doc.FileName).resolve().is_relative_to(self.directory)}


def session_for(doc):
    if not _sessions or not doc.FileName:
        return None
    path = Path(doc.FileName).resolve()
    return next((session for session in _sessions.values()
                 if path.is_relative_to(session.directory)), None)


def _reap():
    for filename, session in list(_sessions.items()):
        if not session.members():
            session.temporary.cleanup()
            _sessions.pop(filename, None)


def _close_hidden_members(session):
    import FreeCADGui as Gui

    members = session.members()
    if session.root in members:
        return
    documents = list(members.values())
    keep = set()
    for doc in App.listDocuments().values():
        view = Gui.getDocument(doc.Name)
        if doc not in documents or (view is not None and view.mdiViewsOfType("Gui::MDIView")):
            try:
                keep.update(doc.getDependentDocuments())
            except RuntimeError:
                return
    for doc in reversed(documents):
        if doc not in keep and doc.Name in App.listDocuments():
            App.closeDocument(doc.Name)
    _reap()


class _Observer:
    def slotDeletedDocument(self, doc):
        if App.GuiUp:
            from PySide6.QtCore import QTimer
            session = session_for(doc)
            if session is not None and doc.Name == session.root_name:
                QTimer.singleShot(0, lambda: _close_hidden_members(session))
            elif session is not None:
                QTimer.singleShot(0, _reap)

    def slotChangedObject(self, obj, _property):
        if not _sessions or not App.GuiUp or App.isRestoring():
            return
        session = session_for(obj.Document)
        if session is not None and obj.Document.Name != session.root_name:
            import FreeCADGui as Gui
            if session.root_name in App.listDocuments():
                gui = Gui.getDocument(session.root_name)
                if gui is not None and not gui.Modified:
                    gui.Modified = True


_observer = _Observer()
App.addDocumentObserver(_observer)


def open_bundle(filename, *, hidden=False):
    _reap()
    path = _bundle_path(filename)
    existing = _sessions.get(path)
    if existing is not None:
        root = existing.members().get(existing.root)
        if root is not None:
            if not hidden and App.GuiUp:
                from .collection_panel import _visible
                _visible(root)
            return root
        doc = document.open_document(existing.root, hidden=hidden)
        existing.root_name = doc.Name
        return doc
    temporary = TemporaryDirectory(prefix="PlusAssembly-")
    try:
        fingerprint = digest(path)
        root, _ = _unpack(path, Path(temporary.name).resolve())
        if digest(path) != fingerprint:
            raise ValueError("The assembly bundle changed while opening")
        doc = document.open_document(root, hidden=hidden)
        _sessions[path] = Session(path, fingerprint, temporary, root, doc.Name)
        return doc
    except BaseException:
        temporary.cleanup()
        raise


def _doc(name):
    return App.getDocument(name) if isinstance(name, str) else name


def gui_bundle_path(name):
    session = session_for(_doc(name))
    return str(session.filename) if session is not None else ""


def export_document(doc, destination, *, copy=False):
    """Pack saved native files, or save the already isolated bundle as a new archive."""
    from . import file_recovery

    doc = _doc(doc)
    session = session_for(doc)
    if session is not None:
        return save_bundle(doc, destination, copy=copy)
    if not doc.FileName:
        if doc.HasPendingTransaction:
            raise ValueError("Finish editing before saving the assembly bundle")
        if len(doc.getDependentDocuments()) != 1:
            raise ValueError("Save the defining files before creating an assembly bundle")
        with TemporaryDirectory(prefix="PlusNewAssembly-") as temporary:
            root = Path(temporary) / (_bundle_path(destination).stem + ".cadprt")
            document.validate(doc)
            doc.recompute()
            # Native Save Copy resolves the source filename even for an
            # unsaved document. Supply a temporary base for serialization.
            old_filename = doc.FileName
            doc.FileName = str(root.with_name("UnsavedSource.cadprt"))
            try:
                doc.saveCopy(str(root))
            finally:
                doc.FileName = old_filename
            return pack(root, destination, within=root.parent)
    graph = external._saved(doc)
    if file_recovery.pending(doc):
        raise ValueError("Save the relocated links before creating the assembly bundle")
    for loaded in doc.getDependentDocuments():
        if loaded.FileName and Path(loaded.FileName).resolve() in graph:
            if loaded.HasPendingTransaction or loaded.mustExecute():
                raise ValueError("Save the assembly and its changed components before bundling")
            if App.GuiUp:
                import FreeCADGui as Gui
                gui = Gui.getDocument(loaded.Name)
                if gui is not None and gui.Modified:
                    raise ValueError("Save the assembly and its changed components before bundling")
    return pack(doc.FileName, destination)


def export_revision(library, revision, destination):
    """Use the PLM package validator to pin the exact saved component revisions."""
    with TemporaryDirectory(prefix="PlusAssemblyPLM-") as temporary:
        folder = Path(temporary)
        root = library.package(revision, folder / "Configuration")
        return pack(root, destination, within=folder)


def save_bundle(doc, destination=None, *, copy=False):
    doc = _doc(doc)
    session = session_for(doc)
    if session is None:
        raise ValueError("This document is not open from a .cadassy assembly")
    target = _bundle_path(destination) if destination is not None else session.filename
    if target in _sessions and _sessions[target] is not session:
        raise ValueError("This assembly bundle is already open")
    members = session.members()
    root = members.get(session.root)
    if root is None:
        raise ValueError("Reopen the assembly root before saving")
    documents = root.getDependentDocuments()
    if doc not in documents:
        raise ValueError("This component is no longer part of the assembly")
    if any(not loaded.FileName or Path(loaded.FileName).resolve() not in members
           for loaded in documents):
        raise ValueError("Save a self-contained assembly without links to files outside the bundle")
    if any(loaded.HasPendingTransaction for loaded in documents):
        raise ValueError("Finish editing before saving the assembly bundle")
    views = []
    if App.GuiUp:
        import FreeCADGui as Gui
        views = [view for loaded in documents if (view := Gui.getDocument(loaded.Name)) is not None]
    modified = [view.Modified for view in views]
    try:
        for loaded in documents:
            loaded.recompute()
            external.check_saved_targets(document.validate(loaded))
            loaded.save()
        pack(session.root, target, within=session.directory,
             expected=session.fingerprint if target == session.filename else None)
    except Exception as error:
        for view in views:
            view.Modified = True
        if App.GuiUp:
            from . import diagnostics
            diagnostics.report(error, event="plus_file_error", doc=doc, operation="Save Assembly Bundle",
                               context={"destination": str(target)})
        raise
    if not copy or target == session.filename:
        _sessions.pop(session.filename, None)
        session.filename, session.fingerprint = target, digest(target)
        _sessions[target] = session
        for view in views:
            view.Modified = False
    else:
        for view, was_modified in zip(views, modified):
            view.Modified = was_modified
    return target
