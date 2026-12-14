# SPDX-License-Identifier: LGPL-2.1-or-later
"""Check the frozen pre-migration files in an empty FreeCAD Plus GUI process."""

import hashlib
import json
import math
import shutil
import tempfile
from pathlib import Path

import FreeCAD as App
from freecad_plus import constraints, document, editing, external


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def links(part):
    return [child for child in part.Group if child.TypeId == "App::Link"]


def verify():
    if not __debug__ or not App.GuiUp or App.listDocuments():
        raise RuntimeError("Use a fresh FreeCAD Plus GUI session with assertions enabled")
    source = Path(__file__).resolve().parent / "baseline"
    hashes = json.loads((source / "sha256.json").read_text())
    assert set(hashes) == {"Pin.cadprt", "Gear.cadprt", "Frame.cadprt", "Aircraft.cadprt"}
    with tempfile.TemporaryDirectory(prefix="parts-baseline-") as work:
        root = Path(work)
        for name, expected in hashes.items():
            assert digest(source / name) == expected, name
            shutil.copyfile(source / name, root / name)
        try:
            check_assembly(root)
        finally:
            for name in list(App.listDocuments()):
                doc = App.listDocuments().get(name)
                if doc and doc.FileName and Path(doc.FileName).resolve().parent == root.resolve():
                    App.closeDocument(name)
        for name, expected in hashes.items():
            assert digest(root / name) == expected, name

        # Test missing and incorrect sources only in the disposable directory.
        (root / "Pin.cadprt").rename(root / "Original.cadprt")
        try:
            external.archive_graph(root / "Aircraft.cadprt")
        except external.MissingReference as error:
            assert error.path.name == "Pin.cadprt"
        else:
            raise AssertionError("Missing pin was accepted")
        shutil.copyfile(root / "Gear.cadprt", root / "Pin.cadprt")
        try:
            external.archive_graph(root / "Aircraft.cadprt")
        except ValueError as error:
            assert "identity" in str(error).lower(), str(error)
        else:
            raise AssertionError("Wrong file at the pin path was accepted")
    return "Phase 1 baseline passed"


def check_assembly(root):
    host = document.open_document(root / "Aircraft.cadprt")
    aircraft, = document.validate(host).Definitions
    frame_link, gear_link = links(aircraft)
    frame = frame_link.LinkedObject
    gear = gear_link.LinkedObject
    assert Path(frame.Document.FileName).name == "Frame.cadprt"
    assert Path(gear.Document.FileName).name == "Gear.cadprt"
    gear_parts = document.validate(gear.Document).Definitions
    assert [part.Label for part in gear_parts] == [
        "Landing gear", "Carrier", "Mounting plate", "Unused spacer"
    ]
    mount, = links(gear)
    assert mount.LinkedObject == gear_parts[1]
    plates = links(mount.LinkedObject)
    assert [item.LinkedObject for item in plates] == [gear_parts[2], gear_parts[2]]
    assert [item.Placement.Base.x for item in plates] == [0, 40]
    assert math.isclose(gear.Document.Bracket.Shape.Volume, 1080)
    joint, = constraints.joints(gear)
    assert joint.Reference2[0] == mount
    assert constraints.solver_for(gear).solve() == 0

    first, second = links(frame)
    assert first.LinkedObject == second.LinkedObject
    assert [item.Placement.Base.x for item in (first, second)] == [5, 45]
    pin = first.LinkedObject.Document
    assert Path(pin.FileName).name == "Pin.cadprt"
    assert len({str(doc.Uid) for doc in (host, frame.Document, gear.Document, pin)}) == 4
    top, = document.validate(host).Group
    editing.edit((top, frame_link, second))
    assert App.ActiveDocument == host
    assert editing.context_path(host)[0] == first.LinkedObject

    def check_pin(length):
        pin.recompute()
        assert pin.Pad.Shape.isValid() and pin.Pad.Length.Value == length
        assert pin.Mesh.MeshSources[0][0] == pin.Pad
        assert not pin.Mesh.GeometryError and pin.Mesh.Mesh.CountFacets > 0
        assert math.isclose(pin.Mesh.Mesh.BoundBox.ZLength, length, abs_tol=1e-5)

    check_pin(10)
    sketch, = pin.findObjects("Sketcher::SketchObject")
    with document.transaction(pin, "Test source edit"):
        sketch.setDatum(0, App.Units.Quantity("3 mm"))
    check_pin(12)
    pin.undo()
    check_pin(10)
    pin.redo()
    check_pin(12)
