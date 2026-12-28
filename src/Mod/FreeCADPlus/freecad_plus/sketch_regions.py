# SPDX-License-Identifier: LGPL-2.1-or-later
"""Planar cells of an intersecting sketch, in component coordinates."""
import hashlib
import FreeCAD as App
import Part
from . import planes


def partition(owner, sketch):
    # Split a temporary support face. OCC retains analytical arcs, splines and
    # inner wires, and treats overhangs as internal edges rather than boundaries.
    if sketch.Shape.isNull():
        return {}
    shape = planes.shape(owner, (sketch, ''))
    edges = shape.Edges
    if not edges:
        return {}
    plane = shape.findPlane()
    if plane is None:
        return {}  # A single open line, for example, cannot determine a cell.
    normal = plane.Axis
    box = shape.BoundBox
    size = max(box.DiagonalLength, 1.)
    axes = App.Rotation(App.Vector(0, 0, 1), normal)
    start = box.Center - axes.multVec(App.Vector(size, size, 0))
    border = Part.makePlane(2*size, 2*size, start, normal, axes.multVec(App.Vector(1, 0, 0)))
    _, history = border.generalFuse(edges)
    # Identify each segment by its source and order along that source. Including
    # the split count invalidates selections when another crossing is introduced.
    # Source topology names persist across save/open and survive an unrelated
    # geometry deletion that renumbers the sketch's display edges.
    names = {sub:name for name,sub in sketch.Shape.ElementMap.items() if sub.startswith('Edge')}
    segments = {}
    for index, (source, pieces) in enumerate(zip(edges, history[1:])):
        identity = names.get('Edge'+str(index+1), str(index))
        if not pieces:
            pieces = [source]
        ordered = sorted(pieces, key=lambda e: e.FirstParameter)
        for ordinal, piece in enumerate(ordered):
            segments.setdefault(hash(piece), []).append((piece, (identity, ordinal, len(ordered))))

    cells = {}
    for face in history[0]:
        if face.ShapeType != 'Face' or face.Area <= 1e-10:
            continue
        # The exterior face touches the frame. Rebuild from boundary wires
        # only so that dangling lines cannot leave seams on the extrusion.
        signature = []
        for edge in face.Edges:
            matches = [key for item, key in segments.get(hash(edge), ()) if item.isSame(edge)]
            if not matches:
                break
            signature.append(sorted(matches))
        else:
            if not signature:
                continue
            cell = Part.makeFace(face.Wires, 'Part::FaceMakerBullseye')
            if not cell.isValid() or abs(cell.Area-face.Area) > max(1e-7, face.Area*1e-8):
                raise ValueError('Ambiguous sketch boundary. Check for overlapping curves.')
            key = hashlib.sha256(repr(sorted(signature)).encode()).hexdigest()
            if key in cells:
                raise ValueError('Ambiguous sketch regions. Check coincident curves.')
            cells[key] = cell
    return cells


def merged(cells, keys):
    try:
        faces = [cells[key] for key in keys]
    except KeyError:
        raise ValueError('Sketch boundaries changed. Clear and reselect the closed regions.') from None
    if not faces:
        raise ValueError('Select a closed sketch region.')
    if len(set(keys)) != len(faces):
        raise ValueError('The same sketch region is selected more than once.')
    result = faces[0] if len(faces)==1 else faces[0].fuse(faces[1:]).removeSplitter()
    if not result.isValid() or not result.Faces:
        raise ValueError('The selected regions do not form a valid profile.')
    return result


def pick(cells, point):
    return next((key for key, face in cells.items()
                 if face.isInside(point, 1e-7, False)), None)


def selected(refs):
    return bool(refs) and refs[0][1].startswith('Region')


def ray_point(task, sketch, x, y):
    from pivy import coin
    local = task.owner.getGlobalPlacement().inverse().multiply(sketch.getGlobalPlacement())
    frame = task.world.multiply(local)
    point = task.view.getPoint(x, y)
    camera = task.view.getCameraNode()
    if camera.isOfType(coin.SoPerspectiveCamera.getClassTypeId()):
        direction = point - App.Vector(*camera.position.getValue().getValue())
    else:
        direction = task.view.getCameraOrientation().multVec(App.Vector(0, 0, -1))
    normal = frame.Rotation.multVec(App.Vector(0, 0, 1))
    denominator = normal.dot(direction)
    if abs(denominator) < 1e-9:
        return None
    point += direction*((frame.Base-point).dot(normal)/denominator)
    return task.world.inverse().multVec(point)
