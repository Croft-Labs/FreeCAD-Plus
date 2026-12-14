# SPDX-License-Identifier: LGPL-2.1-or-later
"""Explicit Croft PLM adapter for saved schema 11 archives. No automatic Save hook."""

import os
from pathlib import Path
from uuid import UUID, uuid5
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import FreeCAD as App

from croft_plm import Catalog, Placement, Snapshot, digest
from croft_plm.vault import locator
from . import external, part_identity, split_storage


def open_catalog(vault, *, database=None, owner="Local owner"):
    """Opt in to one local catalog. The caller selects the synced vault directory."""
    if database is None:
        local = os.environ.get("LOCALAPPDATA") or App.getUserAppDataDir()
        database = Path(local) / "Croft PLM" / "catalog.sqlite"
    return Catalog(database, vault, owner=owner)


def _saved(paths):
    for doc in App.listDocuments().values():
        if doc.FileName and Path(doc.FileName).resolve() in paths:
            if doc.Restoring or doc.HasPendingTransaction:
                raise ValueError("Finish the current operation before checking in")
            if App.GuiUp:
                import FreeCADGui as Gui
                gui = Gui.getDocument(doc.Name)
                if gui and gui.Modified:
                    raise ValueError(f"Save {doc.Label} before checking in")


def _inspect(path, header, graph):
    with ZipFile(path) as archive:
        tree = ET.fromstring(archive.read("Document.xml"))
    objects = {o.get("name"): o for o in tree.findall("./ObjectData/Object")}
    definition = objects[header["definitions"][0]]
    field = split_storage._string
    if field(definition, "PlusPartId") != header["part_id"]:
        raise ValueError("Part identity changed during inspection")
    number, name = header["display"]
    if definition.find("./Properties/Property[@name='PlusAutoNumber']") is not None:
        auto = field(definition, "PlusAutoNumber")
    else:
        # Older owner files use the exact same deterministic identity as Parts.
        uid = definition.find("./Properties/Property[@name='Uid']/*").get("value")
        auto = str(uuid5(UUID(header["uid"]), f"{definition.get('name')}/{uid}").int)
    placements = []
    for link in tree.findall(".//XLink[@file]"):
        if link.get("file"):
            locator(link.get("file"))
    types = {o.get("name"): o.get("type") for o in tree.findall("./Objects/Object")}
    for node in definition.findall("./Properties/Property[@name='Group']/LinkList/Link"):
        key = node.get("value")
        if types[key] != "App::Link":
            continue
        link = objects[key]
        relative = link.find("./Properties/Property[@name='LinkedObject']/XLink").get("file")
        child = (path.parent / relative).resolve()
        if child not in graph or graph[child]["part_id"] != field(link, "PlusTargetPartId"):
            raise ValueError("A physical child changed during inspection")
        placements.append((field(link, "PlusOccurrenceId"), relative, child))
    return auto, number or part_identity._default(auto), name, placements


def prepare(catalog, paths, *, include_dependencies=False, pins=None, bases=None, notes=None):
    """Plan a check-in without changing the catalog. Pins, bases and notes use part UUIDs.

    Pass explicit paths for one change set. Each unselected direct dependency must
    be pinned to an exact snapshot. Pinned subtrees are verified transitively.
    """
    if isinstance(paths, (str, Path)):
        paths = [paths]
    selected = {Path(p).expanduser().resolve() for p in paths}
    if not selected:
        raise ValueError("Choose a saved part")
    graph = {}
    for path in selected:
        graph.update(external.archive_graph(path))
    if any("part_id" not in h for h in graph.values()):
        raise ValueError("Use independent schema 11 files. Convert legacy copies first.")
    if len({h["part_id"] for h in graph.values()}) != len(graph):
        raise ValueError("Multiple working copies of one part in a change set")
    _saved(graph)
    hashes = {p: digest(p) for p in graph}
    # Bind parsed fields to the exact bytes the engine will seal, including all
    # child XLinks. Recheck the native preflight after taking initial hashes.
    for path in selected:
        current = external.archive_graph(path)
        if any(graph.get(p) != h for p, h in current.items()):
            raise ValueError("The assembly changed during inspection")
    if include_dependencies:
        selected.update(graph)
    pins = pins or {}
    selected_ids = {graph[p]["part_id"] for p in selected}
    if ((set(pins) & selected_ids) or set(notes or {}) - selected_ids
            or set(bases or {}) - selected_ids):
        raise ValueError("Check the selected parts, pins, bases and notes")
    data = {p: _inspect(p, h, graph) for p, h in graph.items()}
    checked = set()

    def verify(path, rid):
        if (path, rid) in checked:
            return
        rev = catalog.revision(rid)
        if (rev["part_id"] != graph[path]["part_id"] or rev["sha256"] != hashes[path]
                or rev["disposition"] == "abandoned"):
            raise ValueError(f"Working file differs from the pinned revision of {path.name}")
        edges = catalog.placements(rid)
        for occurrence, relative, child in data[path][3]:
            if occurrence not in edges or edges[occurrence][0] != relative:
                raise ValueError("Pinned assembly structure differs")
            verify(child, edges[occurrence][1])
        checked.add((path, rid))

    batch, used = [], set()
    for path in sorted(selected):
        header = graph[path]
        part = header["part_id"]
        head = catalog.head(part)
        auto, number, name, links = data[path]
        placements = []
        for occurrence, relative, child in links:
            cid = graph[child]["part_id"]
            pin = None
            if child not in selected:
                if cid not in pins:
                    raise ValueError(f"Select {child.name} or pin its revision")
                pin = pins[cid]
                verify(child, pin)
                used.add(cid)
            placements.append(Placement(occurrence, relative, cid, pin))
        batch.append(Snapshot(part, auto, number, name, header["uid"], path, hashes[path],
                              head["id"] if head else None, tuple(placements),
                              (notes or {}).get(part, ""), (bases or {}).get(part),
                              tuple((p, hashes[p]) for p in header["dependencies"] if p not in selected)))
    if set(pins) != used:
        raise ValueError("Unused child revision pin")
    if any(digest(p) != code for p, code in hashes.items()):
        raise ValueError("Files changed during inspection")
    _saved(graph)
    return tuple(batch)
