# SPDX-License-Identifier: LGPL-2.1-or-later
"""Component-local derived bodies. Each result owns one exact stage or a frozen shape."""
import FreeCAD as App
import Part

from . import derived_geometry as derived, document, planes, result_names

AXES = ('CopyX', 'CopyY', 'CopyZ', 'RotateX', 'RotateY', 'RotateZ')
ZERO = (0.,) * 6


def placement(numbers):
    x, y, z, rx, ry, rz = numbers
    return App.Placement(App.Vector(x, y, z), App.Rotation(rz, ry, rx))


def coordinates(obj):
    return tuple(getattr(obj, key).Value for key in AXES) if derived.copied(obj) else ZERO


def sheet_only(shape):
    return (shape.ShapeType in ('Face', 'Shell') or
            (shape.ShapeType == 'Compound' and bool(shape.Faces)
             and all(sheet_only(child) for child in shape.childShapes())))


def stage(definition, obj):
    """Resolve a Body to its current tip once. Never follow future tip changes."""
    if obj is not None and obj.TypeId == 'PartDesign::Body':
        obj = obj.Tip
    if obj is None:
        raise ValueError('Select a solid or sheet body with a result.')
    route = document.owned_path(definition, obj)
    if not route or any(o.TypeId == 'App::Link' for o in route):
        raise ValueError('Choose a body in the active component. Clone child geometry first.')
    if 'Invalid' in obj.State or getattr(obj, 'GeometryError', ''):
        raise ValueError('Repair the source feature before copying it.')
    kind = derived.object_kind(obj)
    if not ((kind == 'body' and derived.solid_only(obj.Shape)) or
            (kind == 'surface' and sheet_only(obj.Shape))):
        raise ValueError('Choose a solid or sheet body.')
    return obj, kind


def body_value(definition, ref, feature=None):
    source, sub = ref
    obj, kind = stage(definition, source)
    if obj != source or sub:
        raise ValueError('Choose an exact whole body result.')
    if feature is not None:
        if feature == obj or feature in obj.OutListRecursive:
            raise ValueError('A copy cannot use itself or a downstream feature.')
        document.require_predecessors(definition, feature, [ref])
    shape = planes.shape(definition, ref)
    if not shape.isValid():
        raise ValueError('The source shape is invalid.')
    return obj, kind, shape


def batches(definition, refs, faces, combine, feature=None):
    if not refs:
        raise ValueError('Choose at least one source.')
    if faces:
        values, combined = derived.evaluate_extract(definition, refs, combine, feature)
    else:
        values = [body_value(definition, r, feature) for r in refs]
        combined = derived.unite_bodies(values) if combine else None
    if feature is not None and feature.GeometryKind != values[0][1]:
        raise ValueError('Keep the original result type when editing a copy.')
    if combine:
        return [(refs, values, combined)]
    return [([ref], [value], value[2]) for ref, value in zip(refs, values)]


def moved(shape, numbers):
    value = shape.copy()
    value.Placement = placement(numbers).multiply(value.Placement)
    return value


def materials(batch, faces):
    from . import appearance, boolean
    refs, values, shape = batch
    finishes = []
    for (source, sub), (_, _, piece) in zip(refs, values):
        colors = appearance.materials(source)
        if faces:
            face = Part.splitSubname(sub)[2]
            if not face.startswith('Face') or not face[4:].isdigit() or not 1 <= int(face[4:]) <= len(colors):
                raise ValueError('The selected face appearance is unavailable.')
            colors = [colors[int(face[4:]) - 1]]
        if len(colors) != len(piece.Faces):
            raise ValueError('The source appearance no longer matches its faces.')
        finishes.append(colors)
    if len(values) == 1:
        return finishes[0]
    return boolean._union_materials(shape, [v[2] for v in values], finishes)


def properties(obj):
    for name, kind in (('Associative', 'Bool'), ('RetainAppearances', 'Bool'),
                       ('UniteBodies', 'Bool'), ('CopyFinish', 'MaterialList')):
        if name not in obj.PropertiesList:
            obj.addProperty('App::Property' + kind, name, 'Copy / Extract')
            obj.setEditorMode(name, 2)
    if 'SnapshotShape' not in obj.PropertiesList:
        obj.addProperty('Part::PropertyPartShape', 'SnapshotShape', 'Copy / Extract')
        obj.setEditorMode('SnapshotShape', 2)
    for i, key in enumerate(AXES):
        if key not in obj.PropertiesList:
            obj.addProperty('App::PropertyDistance' if i < 3 else 'App::PropertyAngle', key, 'Copy / Extract')
            obj.setEditorMode(key, 2)


def execute(obj):
    definition = derived.owner(obj)
    derived.structural_check(obj)
    finish = None
    if obj.Associative:
        refs = derived.saved_refs(obj)
        if (not refs or any(base is None for base, sub in refs) or refs[0] != derived.saved_ref(obj)
                or obj.SourceObject != refs[0][0]
                or list(dict.fromkeys(r[0] for r in refs)) != list(obj.ExtractSourceObjects)):
            raise ValueError('A copy source is missing. Edit the feature to replace it.')
        faces = obj.DerivedOperation == 'Extract'
        plans = batches(definition, refs, faces, obj.JoinSurfaces or obj.UniteBodies)
        if len(plans) != 1 or plans[0][1][0][1] != obj.GeometryKind:
            raise ValueError('The copy source type changed. Repair the selection.')
        shape = plans[0][2]
        if obj.RetainAppearances and App.GuiUp:
            finish = materials(plans[0], faces)
    else:
        shape = obj.SnapshotShape
        if shape.isNull():
            raise ValueError('The independent body has no saved shape.')
    shape = moved(shape, coordinates(obj))
    if finish is not None:
        from .clone_appearance import preserve_overrides
        finish, update = preserve_overrides(obj, definition, shape, finish, obj.CopyFinish)
    if obj.GeometryKind == 'body':
        body = obj.getParentGeoFeatureGroup()
        frame = body.getGlobalPlacement().inverse().multiply(definition.getGlobalPlacement())
        transform = frame.multiply(shape.Placement)
        shape.Placement = App.Placement()
        shape.transformShape(transform.toMatrix(), True)
    obj.Shape = shape
    obj.Placement = shape.Placement
    if finish is not None:
        obj.ViewObject.ShapeAppearance = finish
        if update is not None:
            obj.CopyFinish = update
    obj.GeometryError = ''


def save(doc, refs, *, faces=False, combine=False, associative=True, retain=True,
         offsets=(ZERO,), metadata=None, names=None, feature=None):
    from . import modeling, quantity_fields
    definition, _ = modeling._context(doc)
    if feature is not None and (not derived.is_derived(feature) or derived.owner(feature) != definition
                                or feature.DerivedOperation != ('Extract' if faces else 'Copy')):
        raise ValueError('Choose a copy or extraction in the active component.')
    if not offsets:
        raise ValueError('Choose at least one copy.')
    for numbers in offsets:
        placement(numbers)
    refs = list(dict.fromkeys(refs))
    if derived.copied(feature) and not feature.Associative and refs == [(feature, '')] and not associative:
        if len(offsets) != 1:
            raise ValueError('Edit the placement of one independent body at a time.')
        with document.transaction(definition.Document, 'Edit independent body'):
            if names:
                result_names.assign(feature, names[0])
            for key, number in zip(AXES, offsets[0]):
                setattr(feature, key, number)
            if metadata:
                quantity_fields.save(feature, metadata[0])
            definition.Document.recompute()
            if feature.GeometryError or feature.Shape.isNull() or 'Invalid' in feature.State:
                raise ValueError(feature.GeometryError or 'The independent body failed to recompute.')
        return [feature]
    plans = batches(definition, refs, faces, combine, feature)
    if names is not None and len(names) != len(offsets) * len(plans):
        raise ValueError('Review the name of each result.')
    results = []
    with document.transaction(definition.Document, 'Copy / Extract Bodies'):
        root = document.validate(definition.Document)
        root.PlusSchema = max(8, root.PlusSchema)
        for index, numbers in enumerate(offsets):
            for batch in plans:
                inputs, values, shape = batch
                source, kind, _ = values[0]
                obj = feature if not results else None
                if obj is None:
                    if kind == 'body':
                        body = definition.newObject('PartDesign::Body', 'Body')
                        body.AllowCompound = len(shape.Solids) > 1
                        obj = body.newObject('PartDesign::FeaturePython', 'Copy')
                    else:
                        obj = definition.newObject('Part::FeaturePython', 'Extract' if faces else 'Copy')
                    derived.Derived(obj, 'Extract' if faces else 'Copy', kind)
                    derived.ViewDerived(obj.ViewObject)
                    obj.Label = derived.allocate_label(definition, derived.label_for(kind, obj.DerivedOperation))
                if names is not None:
                    result_names.assign(obj, names[len(results)])
                properties(obj)
                if not associative and source is not None:
                    from . import physical_material
                    record=physical_material.shared([physical_material.assignment(v[0]) for v in values])
                    if record:
                        physical_material.put(obj,'PlusPhysicalMaterial',record)
                        obj.ShapeMaterial=physical_material.persistent_card(record)
                obj.Associative = associative
                obj.RetainAppearances = retain
                obj.UniteBodies = combine and not faces
                obj.Source = (source, [inputs[0][1]]) if associative else None
                obj.SourceObject = source if associative else None
                derived.set_extract_sources(obj, inputs if associative else [],
                                            [v[0] for v in values] if associative else [], combine and faces)
                obj.DerivedGeometryFormat = derived.COPY_MARKER
                obj.SnapshotShape = Part.Shape() if associative else shape.copy()
                for key, number in zip(AXES, numbers):
                    setattr(obj, key, number)
                if metadata:
                    quantity_fields.save(obj, metadata[index])
                obj.touch()
                results.append(obj)
        definition.Document.recompute()
        for i, obj in enumerate(results):
            if obj.GeometryError or obj.Shape.isNull() or 'Invalid' in obj.State:
                raise ValueError(obj.GeometryError or obj.Label + ' failed to recompute.')
            if retain and App.GuiUp:
                from .clone_appearance import copy_line_style
                batch = plans[i % len(plans)]
                if not associative:
                    obj.ViewObject.ShapeAppearance = materials(batch, faces)
                copy_line_style(batch[1][0][0], obj)
    return results
