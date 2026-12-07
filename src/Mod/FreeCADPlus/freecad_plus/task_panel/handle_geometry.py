# SPDX-License-Identifier: LGPL-2.1-or-later
"""Local geometry for dimension controls only; never modifies operation inputs."""
import math
import Part


def edge_frame(edge, face):
    """Point on a curve and its perpendicular into the trimmed adjacent face.

    Project small probes to the supporting surface before testing the face. This
    also handles curved faces, holes and concave solids without a solid COM guess.
    """
    parameter = (edge.FirstParameter + edge.LastParameter) / 2
    point = edge.valueAt(parameter)
    tangent = edge.tangentAt(parameter).normalize()
    u, v = face.Surface.parameter(point)
    direction = face.normalAt(u, v).cross(tangent).normalize()
    step = max(1e-5, min(edge.Length, face.BoundBox.DiagonalLength) * 1e-4)
    for multiplier in (1., .1, .01):
        distance = step * multiplier
        inside = []
        for sign in (1, -1):
            a, b = face.Surface.parameter(point + direction * (distance * sign))
            probe = Part.Vertex(face.valueAt(a, b))
            inside.append(face.distToShape(probe)[0] < distance * .05
                          and edge.distToShape(probe)[0] > distance * .2)
        if inside[0] != inside[1]:
            return point, direction if inside[0] else -direction
    raise ValueError('Cannot orient a handle into this trimmed face.')


def dressup_frame(source, names=(), all_edges=False):
    """Representative sharp edge and ordered face directions, in native face order."""
    candidates = source.Edges if all_edges else [edge for name in names
                                                for edge in source.getElement(name).Edges]
    for edge in candidates:
        if edge.Length < 1e-7:continue
        faces = [face for face in source.Faces if any(part.isSame(edge) for part in face.Edges)]
        if len(faces) != 2:continue
        try:
            point, first = edge_frame(edge, faces[0])
            _, second = edge_frame(edge, faces[1])
            angle = first.getAngle(second)
            if 1e-6 < angle < math.pi - 1e-6:
                return point, first, second
        except (ValueError, RuntimeError):continue
    raise ValueError('No eligible sharp edge for the dimension control.')
