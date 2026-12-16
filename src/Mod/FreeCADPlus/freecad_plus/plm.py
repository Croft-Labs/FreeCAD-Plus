# SPDX-License-Identifier: LGPL-2.1-or-later
"""Explicit Croft PLM adapter for saved schema 11 archives. No automatic Save hook."""

import json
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


def conversion_sources(manifest):
    """Read a legacy split map without following any original source paths."""
    path = Path(manifest).resolve()
    if path.name.casefold() != "conversion.json":
        raise ValueError("Choose the conversion.json from Convert legacy files.")
    with path.open(encoding="utf-8") as stream:
        data = json.load(stream)
    if (not isinstance(data, dict) or data.get("format") != "FreeCADPlus.LegacySplit"
            or data.get("schema") != 1):
        raise ValueError("Unsupported legacy conversion map.")
    records = {}
    try:
        outputs = data["outputs"]
        for source in data["sources"]:
            for record in source["parts"]:
                name = record["file"]
                locator(name, filename=True)
                file = path.parent / name
                if file in records or file.resolve() != file:
                    raise ValueError("Duplicate or redirected part in conversion map.")
                if digest(file) != outputs[name]:
                    raise ValueError(f"{name} changed after conversion. Review the original conversion.")
                records[file] = record
        listed = {name for name in outputs if name.lower().endswith(".cadprt")}
        if not records or listed != {p.name for p in records}:
            raise ValueError("Incomplete list of converted parts.")
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError("Invalid legacy conversion map.") from exc
    return records


def verify_conversion(records, snapshots):
    """Require a complete one-to-one match with the converter's identity map."""
    if {s.path for s in snapshots} != set(records):
        raise ValueError("Converted dependencies do not match the conversion map.")
    for snap in snapshots:
        record = records[snap.path]
        actual = {(item.placement_id, item.locator) for item in snap.placements}
        try:
            expected = [(p["occurrence_id"], p["target"]) for p in record["placements"]]
            matches = len(expected) == len(actual) and set(expected) == actual
        except (KeyError, TypeError) as exc:
            raise ValueError("Invalid conversion map placements.") from exc
        if (record.get("part_id") != snap.part_id or record.get("document_uid") != snap.document_uid
                or not matches):
            raise ValueError(f"Converted identity or links changed for {snap.path.name}.")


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


def _inspect(path, header, graph, live):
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
            live.add((path.parent / link.get("file")).resolve())
    types = {o.get("name"): o.get("type") for o in tree.findall("./Objects/Object")}
    for node in definition.findall("./Properties/Property[@name='Group']/LinkList/Link"):
        key = node.get("value")
        if types[key] != "App::Link":
            continue
        link = objects[key]
        target = link.find("./Properties/Property[@name='LinkedObject']/XLink")
        relative = target.get("file")
        if not relative:
            from . import excluded
            relative = excluded.decode(field(objects[target.get("name")], excluded.MARKER)).path
            locator(relative)
        child = (path.parent / relative).resolve()
        if child not in graph or graph[child]["part_id"] != field(link, "PlusTargetPartId"):
            raise ValueError("A physical child changed during inspection")
        placements.append((field(link, "PlusOccurrenceId"), relative, child))
    return auto, number or part_identity._default(auto), name, placements


def _check_copies(catalog, graph, hashes, selected, live):
    """A shared excluded leaf can occur in several independent reference folders."""
    copies = {}
    for path, header in graph.items():
        copies.setdefault(header["part_id"], set()).add(path)
    for part, paths in copies.items():
        if len(paths) == 1:
            continue
        # Only dormant dependencies are safe. Never merge two edits or silently
        # choose a tree by digest (identical parent bytes can pin different children).
        sample = next(iter(paths))
        if (paths.isdisjoint(selected) and paths.isdisjoint(live)
                and all(not graph[p]["dependencies"] and hashes[p] == hashes[sample]
                        and p.name == sample.name for p in paths)
                and any(row["sha256"] == hashes[sample] and row["disposition"] != "abandoned"
                        for row in catalog.history(part))):
            continue
        raise ValueError("Multiple working copies of one part in a change set")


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
        graph.update(external.archive_graph(path, include_excluded=True))
    if any("part_id" not in h for h in graph.values()):
        raise ValueError("Use independent schema 11 files. Convert legacy copies first.")
    _saved(graph)
    hashes = {p: digest(p) for p in graph}
    # Bind parsed fields to the exact bytes the engine will seal, including all
    # child XLinks. Recheck the native preflight after taking initial hashes.
    for path in selected:
        current = external.archive_graph(path, include_excluded=True)
        if any(graph.get(p) != h for p, h in current.items()):
            raise ValueError("The assembly changed during inspection")
    live = set()
    data = {p: _inspect(p, h, graph, live) for p, h in graph.items()}
    _check_copies(catalog, graph, hashes, selected, live)
    if include_dependencies:
        selected.update(graph)
    pins = pins or {}
    selected_ids = {graph[p]["part_id"] for p in selected}
    if ((set(pins) & selected_ids) or set(notes or {}) - selected_ids
            or set(bases or {}) - selected_ids):
        raise ValueError("Check the selected parts, pins, bases and notes")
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
