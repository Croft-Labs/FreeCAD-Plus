# SPDX-License-Identifier: LGPL-2.1-or-later
"""Appearance of owned results, using native view-provider materials."""
import FreeCAD as App
import Part
from . import document

FIELDS = ('DiffuseColor', 'AmbientColor', 'SpecularColor', 'EmissiveColor', 'Shininess', 'Transparency')


def clone(material):
    return App.Material(**{key: getattr(material, key) for key in FIELDS})


def inherited_materials(obj):
    """Use FreeCAD's whole-shape binding for a uniform finish across topology changes."""
    values = obj.ViewObject.ShapeAppearance
    # A multi-entry binding only renders when the list matches the face count.
    # A fillet can change that count. Preserve distinct finishes in full.
    if len(values) > 1 and all(getattr(value, key) == getattr(values[0], key)
                               for value in values[1:] for key in FIELDS):
        return values[:1]
    return values


def results(owner, include_history=False):
    """Catalog owned geometry; historical features require explicit selection."""
    found = []
    for obj in owner.Group:
        if obj.TypeId == 'App::Link' or obj.TypeId == 'App::Part':
            continue
        if obj.TypeId == 'PartDesign::Body':
            obj = obj.Tip
        if obj is None or obj.isDerivedFrom('Sketcher::SketchObject'):
            continue
        if obj.isDerivedFrom('Mesh::Feature') or (obj.isDerivedFrom('Part::Feature') and not obj.Shape.isNull()):
            found.append(obj)
    if include_history:
        def visit(parent):
            for child in document.owned_children(parent):
                if child.TypeId in ('App::Link', 'App::Part'):
                    continue
                if child.TypeId != 'PartDesign::Body' and not child.isDerivedFrom('Sketcher::SketchObject'):
                    if (child.isDerivedFrom('Mesh::Feature') or
                            (child.isDerivedFrom('Part::Feature') and bool(child.Shape.Faces))):
                        found.append(child)
                visit(child)
        visit(owner)
    return tuple(dict.fromkeys(found))


def face_count(obj):
    return len(obj.Shape.Faces) if hasattr(obj, 'Shape') else 0


def material_property(obj):
    view = obj.ViewObject
    if 'ShapeAppearance' in view.PropertiesList:
        return 'ShapeAppearance'
    if 'ShapeMaterial' in view.PropertiesList:
        return 'ShapeMaterial'
    raise ValueError('This geometry does not support appearance editing')


def materials(obj):
    prop = material_property(obj)
    value = getattr(obj.ViewObject, prop)
    values = list(value) if prop == 'ShapeAppearance' else [value]
    if not values:
        raise ValueError('This geometry has no appearance material')
    return [clone(values[i] if i < len(values) else values[0]) for i in range(max(1, face_count(obj)))]


def resolve_pick(owner, obj, sub):
    target = obj.getSubObject(sub, 1) if sub else obj
    if target is None:
        raise ValueError('The selected geometry is no longer available')
    if target.TypeId == 'App::Link':
        target = target.LinkedObject
    if target.TypeId == 'PartDesign::Body':
        target = target.Tip
    if target not in results(owner, include_history=True):
        raise ValueError('Choose geometry owned by ' + owner.Label + ', not a child component')
    element = Part.splitSubname(sub)[2] if sub else ''
    face = int(element[4:]) if element.startswith('Face') and element[4:].isdigit() else None
    if face is not None and not 1 <= face <= face_count(target):
        raise ValueError('The selected face is no longer available')
    return target, face


def member_materials(result):
    """Match native Compound link order, including the duplicate-link filter."""
    if result.TypeId != 'Part::Compound' or material_property(result) != 'ShapeAppearance':
        return None
    values = []
    for source in dict.fromkeys(result.Links):
        if source.TypeId == 'PartDesign::Body':
            source = source.Tip
        if source is None or not source.isDerivedFrom('Part::Feature'):
            return None
        if face_count(source):
            values.extend(materials(source))
    return values if values and len(values) == face_count(result) else None


def can_shade(obj):
    view = obj.ViewObject
    return ('DisplayMode' in view.PropertiesList
            and {'Flat Lines', 'Shaded'}.issubset(view.getEnumerationsOfProperty('DisplayMode'))
            and not {'ReadOnly', 'Immutable'}.intersection(view.getPropertyStatus('DisplayMode')))


def track_paint(obj, faces=()):
    # Explicit edits belong to the result. Other faces follow the source on recompute.
    if 'PlusPaintedFaces' not in obj.PropertiesList:
        obj.addProperty('App::PropertyIntegerList', 'PlusPaintedFaces', 'Appearance')
        obj.setEditorMode('PlusPaintedFaces', 2)
    if faces:
        obj.PlusPaintedFaces = sorted(set(obj.PlusPaintedFaces) | {i or 0 for i in faces})


def with_overrides(obj, definition, shape, fallback):
    from . import planes, pattern_appearance
    mask = set(getattr(obj, 'PlusPaintedFaces', ()))
    if not mask or obj.Shape.isNull():
        return fallback
    old = materials(obj)
    if 0 in mask and pattern_appearance.uniform([old]):
        return [clone(old[0]) for _ in shape.Faces]
    previous = planes.shape(definition, (obj, ''))
    candidates = [(f, f.BoundBox, m) for i,(f,m) in enumerate(zip(previous.Faces, old),1)
                  if i in mask or 0 in mask]
    return pattern_appearance._mapped(shape, candidates, fallback)


def cut_finish(obj, definition, shape, target):
    from . import planes, pattern_appearance
    palette = materials(target)
    if pattern_appearance.uniform([palette]) and not getattr(obj, 'PlusPaintedFaces', []):
        return None
    original = planes.shape(definition, (target, ''))
    # Cut walls have no common area with the original. Use the adjacent
    # contributor with the longest shared boundary, breaking ties in face order.
    def wall(face):
        best = max(range(len(original.Faces)), key=lambda i: face.section(original.Faces[i]).Length)
        return palette[best]
    inherited = pattern_appearance.retain_faces(shape, original, palette, wall)
    return with_overrides(obj, definition, shape, inherited)


def apply(owner, targets, color=None, transparency=None, *, members=False, mode=None):
    """Preflight all targets; change only edited fields in one owning-file Undo."""
    if owner not in document.validate(owner.Document).Definitions:
        raise ValueError('The component is no longer available')
    if not targets:
        raise ValueError('Select bodies or faces to change')
    if mode not in (None, 'Flat Lines', 'Shaded'):
        raise ValueError('Unsupported display mode')
    if members and color is not None:
        raise ValueError('Choose either member colors or one replacement color')
    if color is None and transparency is None and not members and mode is None:
        return False
    if transparency is not None and not 0 <= transparency <= 100:
        raise ValueError('Transparency must be between 0 and 100 percent')
    eligible = results(owner, include_history=True); grouped = {}
    for obj, face in targets:
        if obj not in eligible:
            raise ValueError('The selected body is no longer owned by this component')
        if face is not None and not 1 <= face <= face_count(obj):
            raise ValueError('The selected face is no longer available')
        grouped.setdefault(obj, set()).add(face)
    updates = []
    for obj, faces in grouped.items():
        if (members or mode) and faces != {None}:
            raise ValueError('Select whole bodies for this change')
        if mode and not can_shade(obj):
            raise ValueError('Display mode is unavailable for ' + obj.Label)
        if not members and color is None and transparency is None:
            continue
        prop = material_property(obj)
        if any(flag in obj.ViewObject.getPropertyStatus(prop) for flag in ('ReadOnly', 'Immutable')):
            raise ValueError('Appearance is read-only for ' + obj.Label)
        values = member_materials(obj) if members else materials(obj)
        if values is None:
            raise ValueError('Cannot match member faces for ' + obj.Label)
        for index in (range(len(values)) if None in faces else [face - 1 for face in faces]):
            if color is not None: values[index].DiffuseColor = tuple(float(c) for c in color)
            if transparency is not None: values[index].Transparency = transparency / 100.0
        updates.append((obj, prop, values if prop == 'ShapeAppearance' else values[0]))
    with document.transaction(owner.Document, 'Change appearance'):
        from .derived_geometry import copied
        for obj, prop, value in updates:
            from . import boolean, extrusion
            if boolean.is_boolean(obj) or (extrusion.is_extrusion(obj) and extrusion.references(obj).get('target')):
                track_paint(obj, grouped[obj])
            if color is not None or members:
                from .physical_material import paint
                paint(obj,grouped[obj])
            setattr(obj.ViewObject, prop, value)
            # A view-only paint edit does not dirty the model dependency graph.
            for child in set(obj.InList):
                if (boolean.is_boolean(child) and boolean.settings(child)['kind'] == 'Union'
                        and any(ref[0] == obj for ref in [boolean.references(child)['target'],
                                *boolean.planes.flatten(child.ProfileReferences)])):
                    track_paint(child)
                    child.touch()
                if (copied(child) and child.Associative and child.RetainAppearances
                        and obj in child.ExtractSourceObjects):
                    child.touch()
        if mode:
            for obj in grouped:
                obj.ViewObject.DisplayMode = mode
    return True
