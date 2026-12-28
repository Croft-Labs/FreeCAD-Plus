# SPDX-License-Identifier: LGPL-2.1-or-later
"""One Plus Extrude recipe, one native Body per disjoint solid.

Explicit saves and completed sketch edits resize the ownership graph before
recompute. Feature execution never allocates or deletes document objects.
"""
import Part

from . import document


def others(feature):
    if feature is None or 'ExtrudeSolids' not in feature.PropertiesList:
        return []
    return sorted((obj for obj in feature.InList if getattr(obj, 'ExtrudeSource', None) == feature),
                  key=lambda obj: obj.ExtrudeIndex)


def whole_outputs(owner, feature):
    """Expand a shared History row, never a face, stale tip or foreign body."""
    siblings = others(feature)
    if not siblings:
        return (feature,)
    results = [feature]
    for obj in [feature, *siblings]:
        body = obj.getParentGeoFeatureGroup()
        if (body is None or body.TypeId != 'PartDesign::Body' or body.Tip != obj
                or body not in owner.Group):
            if obj == feature:
                return (feature,)
            continue
        if obj != feature:
            results.append(obj)
    return tuple(results)


def _same_solid(output, candidate):
    """Prove a retained ordinal still occupies the same volume in component space."""
    body = output.getParentGeoFeatureGroup()
    owner = body.getParentGeoFeatureGroup()
    if 'Invalid' in output.State or output.Shape.isNull():
        return False
    current = output.Shape.Solids
    if len(current) != 1:
        return False
    previous = current[0].copy()
    transform = owner.getGlobalPlacement().inverse().multiply(body.getGlobalPlacement())
    previous.Placement = transform.multiply(previous.Placement)
    if not previous.isValid() or not candidate.isValid():
        return False
    if any(abs(getattr(previous.BoundBox, key) - getattr(candidate.BoundBox, key)) > 1e-7
           for key in ('XMin', 'XMax', 'YMin', 'YMax', 'ZMin', 'ZMax')):
        return False
    volume = previous.Volume
    if volume <= 0 or abs(candidate.Volume - volume) > volume * 1e-9:
        return False
    try:
        return abs(previous.common(candidate).Volume - volume) <= volume * 1e-9
    except (Part.OCCError, RuntimeError):
        return False


def _tracks_solid(parent, obj):
    # Whole-body consumers and recoverable planar Text supports can keep
    # their exact object. Arbitrary subelement links remain protected.
    if parent.TypeId == 'Part::Mirroring':
        return parent.Source == obj
    if parent.TypeId == 'Part::Compound':
        return obj in parent.Links
    if getattr(parent, 'PlusTextVersion', 0) == 1:
        return bool(parent.TextSupport and parent.TextSupport[0] == obj)
    return False


def _unused(output, source):
    """Deletion always requires an unreferenced body, including retained consumers."""
    _check_output(output, source)


def _check_output(output, source, retained=None):
    body = output.getParentGeoFeatureGroup()
    allowed = {body, body.getParentGeoFeatureGroup(), output, *others(source)}
    allowed.update((body.Origin, *body.Origin.OriginFeatures))
    unchanged = None
    for obj in (body, output, body.Origin, *body.Origin.OriginFeatures):
        for parent in obj.InList:
            if parent in allowed:
                continue
            if retained is not None and obj in (body, output) and _tracks_solid(parent, obj):
                if unchanged is None:
                    unchanged = _same_solid(output, retained)
                if unchanged:
                    continue
            raise ValueError(f'{output.Label} has a dependent feature, {parent.Label}. '
                             'Resolve the dependency before changing the separate bodies.')
    if list(body.Group) != [output]:
        raise ValueError(f'{output.Label} has dependent features in {body.Label}. Resolve them first.')


def _shared_finish(outputs):
    """Only propagate a uniform finish. Never guess how to remap face overrides."""
    from . import appearance
    reference = None
    for output in outputs:
        if output.ViewObject is None or output.Shape.isNull():
            return None
        prop = appearance.material_property(output)
        value = getattr(output.ViewObject, prop)
        materials = list(value) if prop == 'ShapeAppearance' else [value]
        if not materials:
            return None
        if reference is None:
            reference = appearance.clone(materials[0])
        for material in materials:
            if any(getattr(material, key) != getattr(reference, key) for key in appearance.FIELDS):
                return None
    return reference


def prepare_sketch(sketch):
    """Preflight completed profiles before the editor's recompute transaction.

    A new disjoint region requires a Body, a new hole does not. Evaluate
    the actual extrusion before changing ownership. Invalid or open sketches
    still get the normal feature error, with their previous outputs intact.
    """
    from . import extrusion, planes
    candidates = [obj for obj in sketch.InList if extrusion.is_extrusion(obj)
                  and obj.Extrude_operation == 'New Solid'
                  and getattr(obj, 'Extrude_output', 'Solid') == 'Solid'
                  and any(s == sketch for s, _ in obj.ProfileReferences)]
    if not candidates or sketch.Document.RecomputesFrozen:
        return
    if 'Touched' in sketch.State and not sketch.recompute():
        return
    changes = []
    for source in candidates:
        existing = others(source)
        try:
            owner = extrusion.owner(source)
            refs = planes.flatten(source.ProfileReferences)
            faces, _, _ = extrusion.profile_shape(owner, refs, extrusion.settings(source)['regions'])
            if len(faces.Faces) == 1 + len(existing):
                continue
            result, _, _ = source.Proxy.evaluated(source, owner)
        except (ValueError, RuntimeError, Part.OCCError):
            continue
        solids = result.Solids
        if solids and len(solids) != 1 + len(existing):
            # Check the entire batch before making the first ownership change.
            for index, output in enumerate([source, *existing]):
                retained = solids[index] if index < len(solids) else None
                _check_output(output, source, retained)
            changes.append((source, existing, len(solids)))
    for source, existing, count in changes:
        _resize(source, existing, count)


def plan(source, count, *, remapping=False):
    """Resize as part of the caller's transaction. Refuse ambiguous remapping."""
    existing = others(source)
    if count <= 1 and not existing and 'ExtrudeSolids' not in source.PropertiesList:
        return
    if count != 1 + len(existing) or (existing and remapping):
        for obj in [source, *existing]:
            _check_output(obj, source)
    _resize(source, existing, count)


def _resize(source, existing, count):
    definition = source.getParentGeoFeatureGroup().getParentGeoFeatureGroup()
    if 'ExtrudeSolids' not in source.PropertiesList:
        source.addProperty('Part::PropertyPartShape', 'ExtrudeSolids', 'Extrude')
        source.setEditorMode('ExtrudeSolids', 2)
    for obj in reversed(existing[count-1:]):
        body = obj.getParentGeoFeatureGroup()
        # Same ownership order as Trim/Slice. Never remove a referenced coordinate frame.
        names = [body.Name, obj.Name]
        for name in names:
            if definition.Document.getObject(name):
                definition.Document.removeObject(name)
    finish = _shared_finish([source, *existing]) if count > len(existing) + 1 else None
    for index in range(len(existing) + 1, count):
        body = definition.newObject('PartDesign::Body', 'Body')
        obj = body.newObject('PartDesign::FeaturePython', 'ExtrudeResult')
        Result(obj, source, index)
        ViewResult(obj.ViewObject)
        if finish is not None:
            from . import appearance
            prop = appearance.material_property(obj)
            setattr(obj.ViewObject, prop, [finish] if prop == 'ShapeAppearance' else finish)
        obj.Label = f'{source.Label} ({index + 1})'
        body.Tip = obj
        body.Visibility = obj.Visibility = True
    source.touch()


def check(source):
    if any(out.Shape.isNull() or 'Invalid' in out.State for out in others(source)):
        raise ValueError('Could not update all separate bodies.')


def distribute(source, result, tool):
    count = len(result.Solids)
    siblings = others(source)
    if (max(1, count) != len(siblings) + 1 or
            any(obj.ExtrudeIndex != i for i, obj in enumerate(siblings, 1))):
        raise ValueError('The number of separate bodies changed. Edit Extrude to review the new outputs.')
    if 'ExtrudeSolids' in source.PropertiesList:
        source.ExtrudeSolids = result if count > 1 else Part.Shape()
    if count > 1:
        first = result.Solids[0].copy()
        return first, first.copy()
    return result, tool


class Result:
    def __init__(self, obj, source, index):
        obj.addProperty('App::PropertyLinkGlobal', 'ExtrudeSource', 'Extrude')
        obj.addProperty('App::PropertyInteger', 'ExtrudeIndex', 'Extrude')
        obj.ExtrudeSource = source
        obj.ExtrudeIndex = index
        obj.setEditorMode('ExtrudeSource', 2)
        obj.setEditorMode('ExtrudeIndex', 2)
        obj.Proxy = self

    def execute(self, obj):
        source = obj.ExtrudeSource
        try:
            body = obj.getParentGeoFeatureGroup()
            owner = body.getParentGeoFeatureGroup()
            if (source is None or source.ExtrudeError or source.ExtrudeSolids.isNull()
                    or document.owned_path(owner, source) is None):
                raise ValueError('Repair the source Extrude.')
            shape = source.ExtrudeSolids.Solids[obj.ExtrudeIndex].copy()
            transform = body.getGlobalPlacement().inverse().multiply(owner.getGlobalPlacement())
            shape.Placement = transform.multiply(shape.Placement)
            obj.Shape = shape
        except Exception:
            obj.Shape = Part.Shape()
            raise

    def dumps(self): return None
    def loads(self, state): pass


class ViewResult:
    def __init__(self, view): view.Proxy = self
    def getIcon(self): return ':/icons/PartDesign_Pad.svg'
    def doubleClicked(self, view):
        from . import extrude_task
        extrude_task.show(view.Object.ExtrudeSource)
        return True
    def dumps(self): return None
    def loads(self, state): pass
