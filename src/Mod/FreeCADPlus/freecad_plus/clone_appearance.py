# SPDX-License-Identifier: LGPL-2.1-or-later
"""Transfer whole-object and occurrence finishes to promoted geometry."""
import Part
from . import appearance


def source_materials(source, ref):
    if source.TypeId == 'PartDesign::Body':
        source = source.Tip
    values = appearance.materials(source)
    if not ref:
        return values
    link, _ = ref
    occurrence = link.ViewObject
    if getattr(occurrence, 'OverrideMaterial', False):
        values = [appearance.clone(occurrence.ShapeMaterial) for _ in values]
    for path, color in occurrence.getElementColors().items():
        if path == 'Face':
            continue  # Whole override already copied as a full material.
        target = link.getSubObject(path, 1)
        if target is not None and target.TypeId == 'PartDesign::Body':
            target = target.Tip
        if target != source:
            continue
        element = Part.splitSubname(path)[2]
        if not element:
            indices = range(len(values))
        elif element.startswith('Face') and element[4:].isdigit():
            indices = [int(element[4:]) - 1]
        else:
            continue
        for i in indices:
            if 0 <= i < len(values):
                values[i].DiffuseColor = color[:3]
                values[i].Transparency = 1 - color[3]
    return values


def _different(left, right):
    return len(left) != len(right) or any(
        getattr(a, field) != getattr(b, field)
        for a, b in zip(left, right) for field in appearance.FIELDS)


def united_finish(obj, definition, shape, refs, values):
    from . import boolean
    finishes = [source_materials(value[0], ref) for ref, value in zip(refs, values)]
    inherited = boolean._union_materials(shape, [value[2] for value in values], finishes)
    return preserve_overrides(obj, definition, shape, inherited, obj.UniteFinish)


def preserve_overrides(obj, definition, shape, inherited, previous):
    from . import pattern_appearance, planes
    update = inherited if _different(previous, inherited) else None
    if not previous or obj.Shape.isNull():
        return inherited, update
    current = appearance.materials(obj)
    if len(previous) != len(current) or not _different(previous, current):
        return inherited, update

    # Preserve only the channels explicitly changed in the parent. A uniform
    # body override also applies to new faces, even with different shininess.
    result = [appearance.clone(value) for value in inherited]
    old = planes.shape(definition, (obj, ''))
    mapped = None
    for field in appearance.FIELDS:
        if all(getattr(a, field) == getattr(b, field) for a, b in zip(current, previous)):
            continue
        first = getattr(current[0], field)
        if all(getattr(value, field) == first for value in current):
            for value in result:
                setattr(value, field, first)
            continue
        if mapped is None:
            mapped = [pattern_appearance.retain_faces(shape, old, values, inherited)
                      for values in (current, previous)]
        for dest, local, original in zip(result, *mapped):
            if getattr(local, field) != getattr(original, field):
                setattr(dest, field, getattr(local, field))
    return result, update


def copy(source, result, ref=None):
    if source.TypeId=='PartDesign::Body':source=source.Tip
    if source is None:return
    view=source.ViewObject;destination=result.ViewObject
    if hasattr(source,'Shape') and source.Shape.Faces and 'ShapeAppearance' in destination.PropertiesList:
        values=source_materials(source, ref)
        if len(values)!=len(result.Shape.Faces):
            raise ValueError('Clone face correspondence changed while copying appearance')
        # Rigid occurrence transforms and the clone's frame conversion retain
        # native face enumeration. Copy material values, never shared wrappers.
        destination.ShapeAppearance=[appearance.clone(value) for value in values]
    copy_line_style(source, result)


def copy_line_style(source, result):
    # Native line and point styles apply to the entire result.
    if source.TypeId == 'PartDesign::Body':
        source = source.Tip
    if source is None:
        return
    view, destination = source.ViewObject, result.ViewObject
    for name in ('LineColor','PointColor','LineWidth','PointSize','DrawStyle'):
        if name in view.PropertiesList and name in destination.PropertiesList:
            setattr(destination,name,getattr(view,name))
