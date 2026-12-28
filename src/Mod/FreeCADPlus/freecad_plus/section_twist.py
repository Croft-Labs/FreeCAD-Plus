# SPDX-License-Identifier: LGPL-2.1-or-later
"""Section rotations in component coordinates. Distances are true path lengths in mm."""
import json
import math

import FreeCAD as App
import Part


def decode(encoded):
    if not encoded:
        return []
    try:
        rows = json.loads(encoded)
        if not isinstance(rows, list) or not rows:
            raise ValueError
        return rows
    except (TypeError, ValueError) as exc:
        raise ValueError('Twist: check the saved angle table.') from exc


def rotate_sections(sections, encoded):
    angles = decode(encoded)
    if not angles:
        return sections
    if len(angles) != len(sections):
        raise ValueError('Twist: enter one angle for each loft profile.')
    result = []
    for section, angle in zip(sections, angles):
        if not isinstance(angle, (float, int)) or not math.isfinite(angle):
            raise ValueError('Twist: enter a finite angle for each profile.')
        if not angle or section[0].ShapeType == 'Vertex':
            result.append(section)
            continue
        outer = section[0]
        plane = outer.findPlane()
        if plane is None and len(outer.Edges) == 1:
            # A straight open sheet profile has no unique plane. Use the
            # span through the neighboring sections as its rotation axis.
            index = len(result)
            previous = sections[max(0, index-1)][0].BoundBox.Center
            following = sections[min(len(sections)-1, index+1)][0].BoundBox.Center
            if (following-previous).Length > 1e-8:
                plane = Part.Plane(outer.CenterOfMass, following-previous)
        if plane is None:
            raise ValueError('Twist: select a planar loft profile.')
        axis = plane.Axis
        # A sketch can reverse its wire winding on recompute. Give parallel
        # sections the same positive sense, irrespective of edge direction.
        if max(tuple(axis), key=abs) < 0:
            axis = -axis
        center = outer.CenterOfMass
        copies = [item.copy() for item in section]
        for item in copies:
            item.rotate(center, axis, angle)
        result.append(copies)
    return result


def stations(encoded, length):
    rows = decode(encoded)
    if not rows:
        return []
    try:
        values = [(float(d), float(a)) for d, a in rows]
    except (TypeError, ValueError) as exc:
        raise ValueError('Twist: enter a distance and an angle at each station.') from exc
    if any(not math.isfinite(d) or not math.isfinite(a) or d < 0 or d > length + 1e-7 for d, a in values):
        raise ValueError(f'Twist: use finite angles and distances between 0 and {length:g} mm.')
    values.sort()
    if any(right[0] - left[0] < 1e-7 for left, right in zip(values, values[1:])):
        raise ValueError('Twist: each path distance must be unique.')
    if values[0][0] > 1e-7:
        values.insert(0, (0., 0.))
    if values[-1][0] < length - 1e-7:
        values.append((length, values[-1][1]))
    else:
        values[-1] = (length, values[-1][1])
    return values


def position(path, distance):
    for edge in path.OrderedEdges:
        if distance <= edge.Length + 1e-7:
            reverse = edge.Orientation == 'Reversed'
            offset = max(0., min(distance, edge.Length))
            param = edge.getParameterByLength(edge.Length - offset if reverse else offset)
            tangent = edge.tangentAt(param)
            return edge.valueAt(param), tangent
        distance -= edge.Length
    raise ValueError('Twist: a station lies past the end of the path.')


def twisted_sections(api, path, rows):
    # Sample the native pipe's untwisted orientation. Insert exact intermediate
    # stations between samples, using distance along the wire, not chord length.
    from . import extrusion
    schedule = [rows[0]]
    for (start, a), (end, b) in zip(rows, rows[1:]):
        # Keep rotations below OCC's section matching threshold, also for
        # full turns whose end wire would otherwise coincide with the start.
        count = max(1, math.ceil(abs(b-a)/15))
        if count + len(schedule) > 256:
            raise ValueError('Twist: split the sweep into fewer turns or stations.')
        for i in range(1, count+1):
            schedule.append((start+(end-start)*i/count, a+(b-a)*i/count))
    if path.isClosed() and abs(math.remainder(rows[-1][1]-rows[0][1], 360)) > 1e-6:
        raise ValueError('Twist: the angles on a closed path must match modulo 360 degrees.')
    requested = max(3, len(schedule))
    samples = api.simulate(requested)
    # OCC sometimes appends a duplicate final section on curved spines.
    # Including it in the spacing shifts all intermediate angles downstream.
    if len(samples) > requested and all(
        (p.Point - q.Point).Length < 1e-7
        for p, q in zip(samples[-1].Vertexes, samples[-2].Vertexes)
    ):
        samples.pop()
    if len(samples) < 2:
        raise ValueError('Twist: unable to obtain sweep sections along this path.')
    for distance, angle in schedule:
        index = round(distance / path.Length * (len(samples)-1))
        wire = samples[index].Wires[0].copy()
        origin, normal = position(path, path.Length*index/(len(samples)-1))
        point, tangent = position(path, distance)
        if (point-origin).Length > 1e-8:
            wire.translate(point-origin)
            turn = App.Rotation(normal, tangent)
            if turn.Angle > 1e-10:
                wire.rotate(point, turn.Axis, math.degrees(turn.Angle))
        wire.rotate(point, tangent, angle)
        yield extrusion.kernel_snapshot(wire)
