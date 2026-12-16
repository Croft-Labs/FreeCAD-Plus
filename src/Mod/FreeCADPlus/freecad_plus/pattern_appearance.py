# SPDX-License-Identifier: LGPL-2.1-or-later
"""Match materials on fused geometry and preserve authored result styles."""
from . import appearance


def _overlap(a, b):
    tolerance = 1e-7
    return all(getattr(a, axis+'Min') <= getattr(b, axis+'Max') + tolerance and
               getattr(b, axis+'Min') <= getattr(a, axis+'Max') + tolerance for axis in 'XYZ')


def uniform(materials):
    first = materials[0][0]
    return all(all(getattr(value, key) == getattr(first, key) for key in appearance.FIELDS)
               for values in materials for value in values)


def merged_materials(shape, copies, materials):
    if uniform(materials):
        first = materials[0][0]
        return [appearance.clone(first) for _ in shape.Faces]
    candidates = [(face, face.BoundBox, value)
                  for index, copy in enumerate(copies)
                  for face, value in zip(copy.Faces, materials[index % len(materials)])]
    return _mapped(shape, candidates)


def _mapped(shape, candidates, fallback=None):
    values = []
    for index, face in enumerate(shape.Faces):
        bounds = face.BoundBox; best = None; area = 0.0
        tolerance = max(1e-9, face.Area * 1e-9)
        for source, source_bounds, material in candidates:
            if not _overlap(bounds, source_bounds):continue
            common = face.Area if face.isSame(source) else face.common(source).Area
            # Refinement can join differently styled coplanar faces. A native
            # face has one material: largest contribution wins, then input order.
            if common > area + tolerance:
                best, area = material, common
            if area >= face.Area - tolerance:break
        if best is None:
            if fallback is None:
                raise ValueError('Cannot match a merged face to its source appearance')
            best = fallback(face) if callable(fallback) else fallback[index]
        values.append(appearance.clone(best))
    return values


def retain_faces(shape, old_shape, old_values, fallback):
    candidates = [(face, face.BoundBox, value) for face, value in zip(old_shape.Faces, old_values)]
    return _mapped(shape, candidates, fallback)


def changed_faces(obj, owner, shape, copies):
    """Retain authored faces when recompute adds/removes faces; color new faces."""
    from . import planes
    old_shape = planes.shape(owner, (obj, ''))
    old_values = appearance.materials(obj)
    if uniform([old_values]):
        return [appearance.clone(old_values[0]) for _ in shape.Faces]
    refs = planes.flatten(obj.TransformSources)
    materials = [appearance.materials(source.Tip if source.TypeId == 'PartDesign::Body' else source)
                 for source, _ in refs]
    fallback = (merged_materials(shape, copies, materials) if obj.MergeResults else
                materials[obj.TransformIndex % len(materials)])
    return retain_faces(shape, old_shape, old_values, fallback)


def initialize(refs, shapes, copies, results, created, merge):
    sources = [obj.Tip if obj.TypeId == 'PartDesign::Body' else obj for obj, _ in refs]
    materials = [appearance.materials(obj) for obj in sources]
    for index, copy in enumerate(copies):
        if len(copy.Faces) != len(materials[index % len(materials)]):
            raise ValueError('Pattern face correspondence changed while copying appearance')
    merged = merged_materials(shapes[0], copies, materials) if merge else None
    for index in created:
        source_index = 0 if merge else index % len(sources)
        values = merged if merge else materials[source_index]
        destination = results[index].ViewObject
        destination.ShapeAppearance = [appearance.clone(value) for value in values]
        source = sources[source_index].ViewObject
        for name in ('LineColor', 'PointColor', 'LineWidth', 'PointSize', 'DrawStyle'):
            if name in source.PropertiesList and name in destination.PropertiesList:
                setattr(destination, name, getattr(source, name))
