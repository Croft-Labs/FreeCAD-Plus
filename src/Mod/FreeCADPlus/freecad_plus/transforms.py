# SPDX-License-Identifier: LGPL-2.1-or-later
"""Associative transformations of complete, component-owned solids and sheets."""
from . import result_names
import json
from . import axis_picker
import math
import uuid

import FreeCAD as App
import Part
from . import document, planes, modeling, derived_geometry

KINDS = ('Mirror', 'Linear pattern', 'Polar pattern', 'Multi-transform')
ICONS = ('PartDesign_Mirrored', 'PartDesign_LinearPattern', 'PartDesign_PolarPattern', 'PartDesign_MultiTransform')


def source(owner, ref, consumer=None):
    obj, _ = planes.canonical(owner, [ref])[0]
    # A Body is a convenience pick. Store its finished feature rather than a
    # changing Tip link which could later become a dependency on this result.
    if obj.TypeId == 'PartDesign::Body':
        obj = obj.Tip
    elif obj.getParentGeoFeatureGroup() and obj.getParentGeoFeatureGroup().TypeId == 'PartDesign::Body':
        body = obj.getParentGeoFeatureGroup()
        if consumer is None:
            obj = body.Tip
    if obj is None:
        raise ValueError('Choose a finished body or sheet')
    if derived_geometry.object_kind(obj) not in ('body','surface'):
        raise ValueError('Choose a finished body or sheet, not a datum or sketch')
    route = document.owned_path(owner, obj)
    if not route or any(o.TypeId == 'App::Link' for o in route):
        raise ValueError('Choose a body or sheet owned by the active component')
    document.require_predecessors(owner, consumer, [(obj, '')])
    shape = planes.shape(owner, (obj, ''))
    if not shape.Faces or not shape.isValid():
        raise ValueError('Choose a valid body or sheet')
    return obj, ''


def evaluate(owner, refs, steps, merge, consumer=None, *, with_copies=False, stored=False):
    if not refs:
        raise ValueError('Select a body or sheet to transform')
    if not steps:
        raise ValueError('Add at least one transformation')
    def checked(ref):
        if stored:
            route=document.owned_path(owner,ref[0])
            if not route or any(o.TypeId=='App::Link' for o in route):
                raise ValueError('A saved transformation reference is no longer owned by its component')
        else:planes.canonical(owner,[ref])
        document.require_predecessors(owner,consumer,[ref])
    shapes = []
    for ref in refs:
        # Saved references remain on the exact finished source, even if another
        # operation is subsequently appended to its native Body.
        checked(ref)
        shape = planes.shape(owner, ref)
        if not shape.Faces or not shape.isValid():
            raise ValueError('A source is missing or no longer a valid body or sheet')
        shapes.append(shape)
    if merge and len({bool(s.Solids) for s in shapes}) > 1:
        raise ValueError('Merge bodies and sheets separately')
    for step in steps:
        kind = step['kind']; axis = int(step.get('axis', 0))
        if kind not in KINDS[:3] or axis not in range(4 if kind == 'Mirror' else 5):
            raise ValueError('Invalid transformation settings')
        ref = step.get('ref')
        origin = App.Vector(*step.get('center', (0, 0, 0)))
        if axis == axis_picker.POINT_MODE:
            end = step.get('end_ref')
            if ref and end:
                checked(ref)
                checked(end)
            origin, direction = axis_picker.through(owner, ref, end)
        elif axis == 3:
            if not ref:
                raise ValueError('Select a plane or axis reference')
            checked(ref)
            description = planes.describe(owner, ref)
            if description[0] != ('plane' if kind == 'Mirror' else 'line'):
                raise ValueError('Choose a planar face/plane' if kind == 'Mirror' else 'Choose a straight edge/axis')
            _, origin, direction = description
        else:
            axes = ((0,0,1), (0,1,0), (1,0,0)) if kind == 'Mirror' else ((1,0,0), (0,1,0), (0,0,1))
            direction = App.Vector(*axes[axis])
        if kind == 'Mirror':
            if len(shapes)*2>10000:raise ValueError('This transformation exceeds 10,000 copies; reduce the steps')
            offset = float(step.get('offset', 0))
            if not math.isfinite(offset):raise ValueError('Offset must be finite')
            point = origin + direction * offset
            # Native mirror preserves analytic circles/cylinders. A general
            # geometry transform converts them to approximated B-splines.
            mirrored = [s.mirror(point, direction) for s in shapes]
            shapes = shapes + mirrored
        else:
            count = int(step.get('count', 2)); value = float(step.get('value', 10))
            if not 2 <= count <= 10000 or not math.isfinite(value) or value <= 0:
                raise ValueError('Use at least two occurrences and a positive finite spacing or angle')
            if len(shapes) * count > 10000:
                raise ValueError('This transformation exceeds 10,000 copies; reduce the counts')
            if kind == 'Linear pattern':
                spacing = value / (count-1) if step.get('measure', 0) else value
            else:
                spacing = value if step.get('measure', 0) else value / (count if abs(value-360)<1e-7 else count-1)
            if step.get('reverse'):spacing = -spacing
            copies = []
            for i in range(count):
                for shape in shapes:
                    copy = shape.copy()
                    if kind == 'Linear pattern':copy.translate(direction * (spacing*i))
                    else:copy.rotate(origin, direction, spacing*i)
                    copies.append(copy)
            shapes = copies
    copies = shapes
    if merge:
        result = shapes[0].multiFuse(shapes[1:]).removeSplitter() if len(shapes)>1 else shapes[0]
        shapes = [result]
    if any(s.isNull() or not s.isValid() for s in shapes):
        raise ValueError('These settings do not produce valid geometry')
    return (shapes, copies) if with_copies else shapes


def settings(feature):
    from .quantity_links import recipe
    steps = recipe(feature, json.loads(feature.TransformSteps))
    refs = planes.flatten(feature.TransformReferences)
    for step in steps:
        index = step.pop('reference_index', None)
        if index is not None:step['ref'] = refs[index]
        if 'end_reference_index' in step:
            step['end_ref'] = refs[step.pop('end_reference_index')]
    return steps


class Transform:
    def __init__(self, obj):
        for typename, name in (('String','TransformKind'), ('String','TransformSteps'),
                               ('String','TransformGroup'), ('Integer','TransformIndex'),
                               ('Bool','MergeResults'), ('LinkSubListGlobal','TransformSources'),
                               ('LinkSubListGlobal','TransformReferences'), ('String','GeometryError')):
            obj.addProperty('App::Property'+typename, name, 'Transformation')
            obj.setEditorMode(name, 1 if name == 'GeometryError' else 2)
        obj.Proxy = self

    def execute(self, obj):
        try:
            owner = derived_geometry.owner(obj)
            shapes, copies = evaluate(owner, planes.flatten(obj.TransformSources), settings(obj), obj.MergeResults,
                                      obj, with_copies=True, stored=True)
            shape = shapes[obj.TransformIndex]
            materials = None
            if App.GuiUp and obj.Shape.Faces and len(obj.Shape.Faces) != len(shape.Faces):
                from .pattern_appearance import changed_faces
                materials = changed_faces(obj, owner, shape, copies)
            parent = obj.getParentGeoFeatureGroup()
            if parent.TypeId == 'PartDesign::Body':
                frame = parent.getGlobalPlacement().inverse().multiply(owner.getGlobalPlacement())
                placement = obj.BaseFeature.Placement if obj.BaseFeature else App.Placement()
                source_frame = App.Placement(shape.Placement)
                shape.Placement = App.Placement()
                # A native Body feature adopts its base feature's Placement.
                # Bake the occurrence's rigid transform into the shape instead
                # of losing it when the native feature synchronizes placement.
                shape.transformShape(placement.inverse().multiply(frame).multiply(source_frame).toMatrix(), True)
                shape.Placement = placement
                parent.AllowCompound = len(shape.Solids) > 1
            placement = App.Placement(shape.Placement)
            obj.Shape = shape; obj.Placement = placement; obj.GeometryError = ''
            if materials is not None:obj.ViewObject.ShapeAppearance = materials
        except Exception as exc:
            obj.Shape = Part.Shape(); obj.GeometryError = str(exc)
            raise

    def dumps(self):return None
    def loads(self, state):pass


class ViewTransform:
    def __init__(self, view):view.Proxy = self
    def attach(self, view):self.obj = view.Object
    def getIcon(self):return ':/icons/'+ICONS[KINDS.index(self.obj.TransformKind)]+'.svg'
    def doubleClicked(self, view):
        from .transform_task import show
        show(feature=view.Object);return True
    def dumps(self):return None
    def loads(self, state):pass


def save(doc, refs, steps, merge=True, kind='Linear pattern', label=None, feature=None, result_labels=None):
    owner, _ = modeling._context(doc)
    if feature and derived_geometry.owner(feature) != owner:
        raise ValueError('Edit a transformation in the active component')
    shapes, copies = evaluate(owner, refs, steps, merge, feature, with_copies=True)
    if result_labels is not None and len(result_labels)!=len(shapes):raise ValueError('Review the name of each result.')
    old = sorted((o for o in owner.Document.Objects if feature and
                  getattr(o, 'TransformGroup', None) == feature.TransformGroup and
                  derived_geometry.owner(o) == owner), key=lambda o:o.TransformIndex)
    for obj in old[len(shapes):]:
        if any(o not in old and o != obj.getParentGeoFeatureGroup() for o in obj.InList):
            raise ValueError('A removed copy has dependent features; keep that occurrence')
    encoded = []; references = []
    for step in steps:
        value = dict(step); ref = value.pop('ref', None)
        if ref:
            value['reference_index'] = len(references);references.append(ref)
        end = value.pop('end_ref', None)
        if end:
            value['end_reference_index'] = len(references)
            references.append(end)
        encoded.append(value)
    results = []; created = []; group = feature.TransformGroup if feature else str(uuid.uuid4())
    with document.transaction(owner.Document, 'Edit transformation' if feature else kind):
        for i, shape in enumerate(shapes):
            obj = old[i] if i < len(old) else None
            if obj is None:
                if shape.Solids:
                    body = owner.newObject('PartDesign::Body', 'Body');body.AllowCompound = len(shape.Solids)>1
                    obj = body.newObject('PartDesign::FeaturePython', 'Transform')
                else:obj = owner.newObject('Part::FeaturePython', 'Transform')
                Transform(obj);ViewTransform(obj.ViewObject)
                created.append(i)
            elif bool(obj.Shape.Solids) != bool(shape.Solids):
                raise ValueError('Keep the original result type when editing')
            obj.TransformKind=kind;obj.TransformGroup=group;obj.TransformIndex=i
            obj.TransformSources=planes.links(refs);obj.TransformReferences=planes.links(references)
            obj.TransformSteps=json.dumps(encoded);obj.MergeResults=merge
            from .quantity_links import apply as bind_quantities
            metadata={};paths={}
            for index,step in enumerate(encoded):
                for key,value in step.get('units',{}).items():
                    if not key.startswith(('@reference:','@measurement:','@variables:')):continue
                    prefix,name=key.split(':',1);binding=str(index)+'_'+name
                    metadata[prefix+':'+binding]=value
                    paths[binding]=[index,'center','xyz'.index(name[-1])] if name.startswith('center_') else [index,name]
            bind_quantities(obj,metadata,paths)
            for index,step in enumerate(encoded):
                units=step.get('units',{})
                for key in list(units):
                    if key.startswith(('@reference:','@measurement:','@variables:')):del units[key]
                for key,value in metadata.items():
                    prefix,binding=key.split(':',1)
                    if binding.startswith(str(index)+'_'):units[prefix+':'+binding.split('_',1)[1]]=value
            obj.TransformSteps=json.dumps(encoded)
            if result_labels is not None:result_names.assign(obj,result_labels[i])
            else:obj.Label=label or kind
            obj.touch();results.append(obj)
        for obj in old[len(shapes):]:
            parent=obj.getParentGeoFeatureGroup();owner.Document.removeObject(obj.Name)
            if parent.TypeId=='PartDesign::Body':owner.Document.removeObject(parent.Name)
        owner.Document.recompute()
        for obj in results:
            if obj.GeometryError or obj.Shape.isNull():raise ValueError(obj.GeometryError or 'Transformation failed')
        if created:
            from .pattern_appearance import initialize
            initialize(refs, shapes, copies, results, created, merge)
        for obj, _ in refs:
            obj.Visibility=False
            parent=obj.getParentGeoFeatureGroup()
            if parent and parent.TypeId=='PartDesign::Body':parent.Visibility=False
    return results
