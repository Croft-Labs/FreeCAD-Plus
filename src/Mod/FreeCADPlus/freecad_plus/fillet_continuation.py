# SPDX-License-Identifier: LGPL-2.1-or-later
"""Continue a convex planar-edge fillet profile through a collinear step.

The shallower selected ridge owns the cross-section. Its collinear neighbour
with a different support face is a continuation, not a second local fillet.
Everything outside this supported configuration stays with the native evaluator.
"""
import Part


def _faces(shape, edge):
    return [i for i, face in enumerate(shape.Faces)
            if any(edge.isSame(item) for item in face.Edges)]


def _ridge(shape, edge):
    if len(edge.Vertexes) != 2 or not isinstance(edge.Curve, Part.Line):
        return None
    faces = _faces(shape, edge)
    if len(faces) != 2 or any(not isinstance(shape.Faces[i].Surface, Part.Plane) for i in faces):
        return None
    normals = [shape.Faces[i].normalAt(*shape.Faces[i].Surface.parameter(edge.CenterOfMass))
               for i in faces]
    cosine = normals[0].dot(normals[1])
    if not -1 + 1e-8 < cosine < 1 - 1e-8:
        return None
    axis = edge.Vertexes[1].Point - edge.Vertexes[0].Point
    axis.normalize()
    return faces, normals, cosine, axis


def _chain(shape, anchor, ridges):
    """Only cross a unique straight continuation sharing an anchor face."""
    ridge = ridges[anchor]
    if ridge is None:
        return {anchor}
    faces, _, cosine, axis = ridge
    chain = {anchor}
    pending = [anchor]
    while pending:
        current = pending.pop()
        for vertex in shape.Edges[current].Vertexes:
            following = []
            for i, edge in enumerate(shape.Edges):
                if i in chain or ridges[i] is None:
                    continue
                other_faces, _, other_cosine, other_axis = ridges[i]
                if (abs(axis.dot(other_axis)) < 1 - 1e-10
                        or len(set(faces).intersection(other_faces)) != 1
                        or other_cosine >= cosine - 1e-8):
                    continue
                if any(vertex.isSame(v) for v in edge.Vertexes):
                    following.append(i)
            if len(following) > 1:
                raise ValueError('The collinear fillet continuation branches. Select an unambiguous ridge.')
            chain.update(following)
            pending.extend(following)
    return chain


def _cutter(shape, anchor, chain, ridge, radius):
    faces, normals, cosine, axis = ridge
    edge = shape.Edges[anchor]
    # Convex fillets remove the small region between the original ridge and an
    # exact circular arc tangent to both original support planes.
    center = -(normals[0] + normals[1]) * (radius / (1 + cosine))
    first, last = (center + normal * radius for normal in normals)
    bisector = normals[0] + normals[1]
    bisector.normalize()
    middle = center + bisector * radius
    tolerance = max(1e-7, shape.getTolerance(1))
    probe = edge.CenterOfMass + center * min(1., edge.Length * .01 / center.Length)
    if not shape.isInside(probe, tolerance, False):
        return None  # Concave ridges retain native fillet semantics.
    for offset, face in zip((first, last), faces):
        tiny = offset * (max(tolerance * 100, edge.Length * 1e-5) / offset.Length)
        if shape.Faces[face].distToShape(Part.Vertex(edge.CenterOfMass + tiny))[0] > tolerance * 10:
            return None  # The convex arc lies off a concave support face.
    # Do not let an oversized continued cutter pass through unrelated walls.
    for offset, face in zip((first, last), faces):
        for fraction in (.25, .5, .75):
            point = edge.Vertexes[0].Point * (1 - fraction) + edge.Vertexes[1].Point * fraction + offset
            if shape.Faces[face].distToShape(Part.Vertex(point))[0] > tolerance * 10:
                raise ValueError('Fillet radius exceeds the supporting faces of the collinear ridge.')
    origin = edge.Vertexes[0].Point
    positions = [(v.Point - origin).dot(axis) for i in chain for v in shape.Edges[i].Vertexes]
    padding = max(radius, tolerance * 100)
    start = origin + axis * (min(positions) - padding)
    wire = Part.Wire([Part.makeLine(start, start + first),
                      Part.Arc(start + first, start + middle, start + last).toShape(),
                      Part.makeLine(start + last, start)])
    return Part.Face(wire).extrude(axis * (max(positions) - min(positions) + 2 * padding))


def apply(shape, names, radius, refine):
    """Return (continued shape, remaining native edge names, did_continue).

Only explicit edges participate. Face selection and Use all edges keep their
native meaning. Input indices are resolved anew from topology at every compute.
"""
    if not names or any(not name.startswith('Edge') for name in names):
        return shape, names, False
    selected = {int(name[4:]) - 1 for name in names}
    ridges = [_ridge(shape, edge) for edge in shape.Edges]
    plans = []
    for index in sorted(selected):
        chain = _chain(shape, index, ridges)
        if len(chain) > 1:
            cutter = _cutter(shape, index, chain, ridges[index], radius)
            if cutter is not None:
                plans.append((chain, cutter))
    if not plans:
        return shape, names, False
    consumed = set()
    for chain, _ in plans:
        if consumed.intersection(chain):
            raise ValueError('Selected ridges request conflicting collinear fillet profiles.')
        consumed.update(chain)
    result = shape.cut(Part.makeCompound([tool for _, tool in plans]))
    if refine:
        result = result.removeSplitter()
    if result.isNull() or not result.isValid() or len(result.Solids) != 1:
        raise ValueError('The continued fillet must produce one valid solid. Reduce the radius.')
    if result.Volume >= shape.Volume:
        raise ValueError('The continued fillet did not remove a usable radius profile.')
    remaining = []
    for index in sorted(selected - consumed):
        matches = [i for i, edge in enumerate(result.Edges) if edge.isSame(shape.Edges[index])]
        if len(matches) != 1:
            raise ValueError('An adjoining selected edge changes with the continued profile. Fillet it in a separate operation.')
        remaining.append('Edge' + str(matches[0] + 1))
    return result, remaining, True
