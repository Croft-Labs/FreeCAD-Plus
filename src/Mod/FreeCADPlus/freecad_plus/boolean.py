# SPDX-License-Identifier: LGPL-2.1-or-later
"""Associative solid Booleans with one recipe and separately owned output bodies."""
import json
import math
import sys
import FreeCAD as App
import Part
from . import document, extrusion, modeling, planes, transforms, derived_geometry, result_names

NAME = 'Boolean'
VERSION = 'PlusBooleanVersion'
PREFIX = 'Boolean_'
ERROR = 'BooleanError'
LINKS = {'target': 'Target'}
KINDS = ('Union', 'Intersection', 'Subtract')
DEFAULTS = dict(kind='Union', keep=False, refine=True, tolerance=0.)
owner = derived_geometry.owner


def primary(obj):
    return obj.BooleanSource if obj is not None and 'BooleanSource' in obj.PropertiesList else obj


def is_boolean(obj):
    obj = primary(obj)
    return obj is not None and getattr(obj, VERSION, 0) == 1


def outputs(feature):
    feature = primary(feature)
    if feature is None: return []
    return [feature] + sorted((o for o in feature.InList if getattr(o, 'BooleanSource', None) == feature),
                              key=lambda o: o.BooleanIndex)


def settings(obj): return {key: getattr(primary(obj), PREFIX+key, value) for key,value in DEFAULTS.items()}
def references(obj): return {'target': planes.flatten(primary(obj).Target)[0]} if primary(obj).Target else {}


def source(definition, ref, feature=None):
    # Validate the picked occurrence and topology before promoting a face/edge.
    obj, sub = planes.canonical(definition, [ref])[0]
    if sub: planes.shape(definition, (obj, sub))
    ref = transforms.source(definition, (obj, ''), primary(feature))
    shape = planes.shape(definition, ref)
    if len(shape.Solids) != 1 or abs(shape.Area-shape.Solids[0].Area) > max(1e-7, shape.Area*1e-9):
        raise ValueError('Choose one complete solid result. Use native Part tools for non-solid Booleans.')
    return ref


def validate(definition, refs, links, values, feature=None, *, stored=False, incomplete=False):
    feature = primary(feature)
    v = dict(DEFAULTS, **{k: values[k] for k in DEFAULTS if k in values})
    if v['kind'] not in KINDS: raise ValueError('Choose Union, Intersection or Subtract.')
    v['tolerance'] = float(v['tolerance'])
    if not math.isfinite(v['tolerance']) or v['tolerance'] < 0: raise ValueError('Fuzzy tolerance must be finite and nonnegative.')
    if feature and (not is_boolean(feature) or owner(feature) != definition): raise ValueError('Edit a Boolean owned by this component.')
    if 'target' not in links: raise ValueError('Pick the target solid.')
    def checked(ref):
        if not stored: return source(definition, ref, feature)
        obj, sub = ref
        route = document.owned_path(definition, obj)
        if sub or not route or any(o.TypeId == 'App::Link' for o in route): raise ValueError('A Boolean source is no longer owned by its component.')
        return ref
    target = checked(links['target'])
    refs = [checked(ref) for ref in refs]
    if target in refs or len(set(refs)) != len(refs): raise ValueError('The target and each tool must be different solids.')
    if not refs and not incomplete: raise ValueError('Pick at least one different tool solid.')
    document.require_predecessors(definition, feature, [target, *refs])
    for ref in [target, *refs]:
        shape = planes.shape(definition, ref)
        if 'Invalid' in ref[0].State or not shape.isValid() or len(shape.Solids) != 1:
            raise ValueError('Repair the invalid source solid before using Boolean.')
    return refs, {'target': target}, v


def evaluate(definition, refs, links, values, feature=None, *, stored=False):
    refs, links, v = validate(definition, refs, links, values, feature, stored=stored)
    shapes = [planes.shape(definition, ref) for ref in [links['target'], *refs]]
    base, tools = shapes[0], shapes[1:]
    tolerance = v['tolerance']
    if v['kind'] == 'Union': result = base.multiFuse(tools, tolerance)
    elif v['kind'] == 'Intersection':
        result = base
        for tool in tools: result = result.common(tool, tolerance)
    else: result = base.cut(tools, tolerance)
    if v['refine']: result = result.removeSplitter()
    if result.isNull() or not result.Solids or result.Volume <= 1e-12:
        raise ValueError('No solid remains. Choose overlapping solids for Intersection, or reduce the Subtract tools.')
    if not result.isValid(): raise ValueError('Boolean produced invalid geometry. Review the inputs or fuzzy tolerance.')
    if v['kind'] == 'Union':
        largest = max(shape.Volume for shape in shapes)
        if result.Volume < largest - max(1e-7, largest * 1e-6):
            raise ValueError('Union removed material from an input solid. Check input intersections and fuzzy tolerance.')
    if v['kind'] == 'Subtract' and abs(result.Volume-base.Volume) <= max(1e-9, base.Volume*1e-10):
        raise ValueError('No material was removed. Move a tool into the target.')
    result = extrusion.name_tool(result, [links['target'], *refs], primary(feature), namespace='PlusBoolean1')
    return result, result.copy(), []


def ordered_solids(definition, shape, old=()):
    """Keep output identities by overlap, then proximity, before assigning new pieces."""
    remaining = sorted(shape.Solids, key=lambda s: (*tuple(s.CenterOfMass), s.Volume))
    result = []
    for obj in old:
        if not remaining: break
        try:
            before = planes.shape(definition, (obj, ''))
            def score(s):
                return (-before.common(s).Volume, (before.CenterOfMass-s.CenterOfMass).Length)
            chosen = min(range(len(remaining)), key=lambda i: score(remaining[i]))
        except Exception: chosen = 0
        result.append(remaining.pop(chosen))
    return result + remaining


def _resized_uniform_appearance(values, face_count):
    """Preserve a uniform per-face finish when an upstream edit changes topology."""
    if len(values) < 2 or len(values) == face_count or not face_count:
        return None
    from .appearance import FIELDS, clone
    first = values[0]
    # Never replace a face-specific finish with one material for the whole solid.
    if any(getattr(value, key) != getattr(first, key)
           for value in values[1:] for key in FIELDS):
        return None
    return [clone(first) for _ in range(face_count)]


def _union_materials(piece, sources, finishes, previous=None):
    """Match the final solid in component space, before baking its Body placement."""
    from .pattern_appearance import merged_materials, retain_faces
    if len(sources) != len(finishes) or any(len(s.Faces) != len(m) for s, m in zip(sources, finishes)):
        raise ValueError('Union source faces and materials do not correspond.')
    inherited = merged_materials(piece, sources, finishes)
    if previous is None:
        return inherited
    old_shape, old_values = previous
    return retain_faces(piece, old_shape, old_values, inherited)


def _result_finish(obj, piece, definition, editing):
    from . import appearance, pattern_appearance
    feature = primary(obj)
    saved = obj.ViewObject.ShapeAppearance
    if settings(feature)['kind'] != 'Union':
        return _resized_uniform_appearance(saved, len(piece.Faces)) if not obj.Shape.isNull() else None

    target = references(feature)['target']
    previous = None
    tracked = 'PlusPaintedFaces' in obj.PropertiesList
    if not tracked and not obj.Shape.isNull() and saved:
        if pattern_appearance.uniform([saved]):
            # Older unions were painted with the first target material. Explicit
            # acceptance repairs that default. Reopen alone must not repaint it.
            if not editing or not pattern_appearance.uniform([saved, appearance.materials(target[0])[:1]]):
                return _resized_uniform_appearance(saved, len(piece.Faces))
        elif not editing:
            previous = planes.shape(definition, (obj, '')), appearance.materials(obj)
    inputs = [target, *planes.flatten(feature.ProfileReferences)]
    sources = [planes.shape(definition, ref) for ref in inputs]
    finishes = [appearance.materials(source) for source, _ in inputs]
    base = _union_materials(piece, sources, finishes, previous)
    return appearance.with_overrides(obj, definition, piece, base) if tracked else base


def assign_shape(obj, shape, definition, *, editing=False):
    finish = None
    if App.GuiUp and obj.ViewObject is not None:
        try:
            finish = _result_finish(obj, shape, definition, editing)
        except Exception as exc:
            # A failed material match must never invalidate valid downstream solids.
            if editing:
                raise ValueError(f'Cannot transfer Boolean appearance. Check source finishes. {exc}') from exc
            App.Console.PrintWarning(f'Boolean appearance on {obj.Label} could not be updated. '
                                     f'Check source finishes and edit Boolean again. {exc}\n')
    body = obj.getParentGeoFeatureGroup()
    placement = obj.BaseFeature.Placement if obj.BaseFeature else App.Placement()
    frame = placement.inverse().multiply(body.getGlobalPlacement().inverse()).multiply(definition.getGlobalPlacement())
    frame = frame.multiply(shape.Placement)
    shape = shape.copy(); shape.Placement = App.Placement()
    shape.transformShape(frame.toMatrix(), True); shape.Placement = placement
    obj.Shape = shape; obj.Placement = placement
    if finish is not None:
        obj.ViewObject.ShapeAppearance = finish


class Boolean(extrusion.Extrude):
    @staticmethod
    def engine(): return sys.modules[__name__]
    def __init__(self, obj):
        super().__init__(obj)
        for kind,name in (('Integer','BooleanCount'),('String','BooleanVisibility'),('PartShape','BooleanPieces')):
            obj.addProperty(('Part::Property' if kind == 'PartShape' else 'App::Property')+kind, name, NAME)
            obj.setEditorMode(name, 2)
    def execute(self, obj):
        try:
            definition = owner(obj)
            shape, _, _ = evaluate(definition, planes.flatten(obj.ProfileReferences), references(obj), settings(obj), obj, stored=True)
            members = outputs(obj)
            pieces = ordered_solids(definition, shape, members)
            if len(pieces) != obj.BooleanCount:
                raise ValueError('The number of result bodies changed. Edit Boolean to update the outputs.')
            obj.BooleanPieces = Part.makeCompound(pieces)
            assign_shape(obj, pieces[0], definition); obj.BooleanError = ''
        except Exception as exc:
            obj.Shape = Part.Shape(); obj.BooleanPieces = Part.Shape(); obj.BooleanError = str(exc)
            for child in outputs(obj)[1:]: child.Shape = Part.Shape(); child.BooleanError = str(exc)
            raise


class BooleanPiece:
    def __init__(self, obj):
        for kind,name in (('LinkGlobal','BooleanSource'),('Integer','BooleanIndex'),('String','BooleanError')):
            obj.addProperty('App::Property'+kind, name, NAME); obj.setEditorMode(name, 1 if name == ERROR else 2)
        obj.Proxy = self
    def execute(self, obj):
        try:
            source = primary(obj)
            if source is None or source.BooleanError: raise ValueError(source.BooleanError if source else 'The Boolean operation is missing.')
            assign_shape(obj, source.BooleanPieces.Solids[obj.BooleanIndex], owner(source)); obj.BooleanError = ''
        except Exception as exc: obj.Shape = Part.Shape(); obj.BooleanError = str(exc); raise
    def dumps(self): return None
    def loads(self, state): pass


class ViewBoolean(extrusion.ViewExtrude):
    def getIcon(self): return ':/icons/Part_Booleans.svg'
    def doubleClicked(self, view):
        from .boolean_task import show
        show(primary(view.Object)); return True


def removable(obj):
    body = obj.getParentGeoFeatureGroup()
    if list(body.Group) != [obj] or any(o != body for o in obj.InList):
        raise ValueError('A result body being removed has downstream references. Repair those references before changing the output count.')
    if any(o != owner(obj) for o in body.InList):
        raise ValueError('Another object references a result body being removed. Repair that reference first.')
    return body


def set_visibility(ref, shown):
    obj = ref[0]; body = obj.getParentGeoFeatureGroup()
    if body and body.TypeId == 'PartDesign::Body' and body.Tip != obj: return
    obj.Visibility = shown
    if body and body.TypeId == 'PartDesign::Body': body.Visibility = shown


def consumed_elsewhere(definition, ref, feature):
    for obj in definition.Document.Objects:
        if obj == feature or getattr(obj, VERSION, 0) != 1: continue
        if owner(obj) != definition: continue
        if references(obj).get('target') == ref: return True
        if not obj.Boolean_keep and ref in planes.flatten(obj.ProfileReferences): return True
    return False


def save(doc, refs, links, values, feature=None):
    feature = primary(feature); definition, path = modeling._context(doc)
    refs, links, v = validate(definition, refs, links, values, feature)
    shape, _, _ = evaluate(definition, refs, links, v, feature)
    old = outputs(feature); pieces = ordered_solids(definition, shape, old)
    discard = [removable(obj) for obj in old[len(pieces):]]
    previous = json.loads(feature.BooleanVisibility or '{}') if feature else {}
    old_refs = (planes.flatten(feature.ProfileReferences)+list(references(feature).values())) if feature else []
    used = [links['target'], *refs]
    for obj, _ in used:
        if obj.Name not in previous:
            body = obj.getParentGeoFeatureGroup()
            previous[obj.Name] = [obj.ID, bool(obj.Visibility), bool(body.Visibility) if body and body.TypeId == 'PartDesign::Body' else None]
    with document.transaction(definition.Document, 'Edit Boolean' if feature else 'Boolean'):
        members = old[:len(pieces)]; created = []
        for i in range(len(members), len(pieces)):
            body = definition.newObject('PartDesign::Body', 'Body'); body.AllowCompound = False
            obj = body.newObject('PartDesign::FeaturePython', 'Boolean' if i == 0 else 'BooleanPiece')
            if i == 0: Boolean(obj); feature = obj
            else: BooleanPiece(obj); obj.BooleanSource = feature; obj.BooleanIndex = i
            ViewBoolean(obj.ViewObject); members.append(obj); created.append(obj)
            if v['kind'] == 'Union':
                from .appearance import track_paint
                track_paint(obj)
        for body in discard:
            definition.Document.removeObject(body.Group[0].Name)
            definition.Document.removeObject(body.Name)
        feature.ProfileReferences = planes.links(refs); feature.Target = planes.links([links['target']])
        feature.BooleanCount = len(pieces); feature.BooleanVisibility = json.dumps(previous)
        for key,value in v.items(): setattr(feature, PREFIX+key, value)
        from .quantity_fields import save as save_units
        save_units(feature, values.get('_units', {}))
        name = values.get('_result_name') or (feature.Label if old else result_names.defaults(definition, ['Boolean'])[0])
        result_names.assign(feature, name)
        for i,obj in enumerate(members[1:],1):
            if obj in created: obj.Label = result_names.defaults(definition, [name+' '+str(i+1)])[0]
        # Seed correspondence for the next native recompute without exposing stale pieces.
        for obj,piece in zip(members,pieces): assign_shape(obj, piece, definition, editing=True)
        feature.touch(); definition.Document.recompute()
        if any(obj.BooleanError or obj.Shape.isNull() or 'Invalid' in obj.State for obj in members):
            raise ValueError(feature.BooleanError or 'A Boolean output could not be recomputed.')
        for ref in old_refs:
            if ref not in used and not consumed_elsewhere(definition, ref, feature):
                obj = ref[0]; state = previous.get(obj.Name)
                if state and obj.ID == state[0]:
                    set_visibility(ref, state[1])
                    body = obj.getParentGeoFeatureGroup()
                    if state[2] is not None and body.Tip == obj: body.Visibility = state[2]
        set_visibility(links['target'], False)
        for ref in refs: set_visibility(ref, v['keep'])
        for obj in created:
            if v['kind'] != 'Union':
                from .appearance import materials, clone
                authored = materials(links['target'][0])
                obj.ViewObject.ShapeAppearance = [clone(authored[0]) for _ in obj.Shape.Faces]
            obj.Visibility = True; obj.getParentGeoFeatureGroup().Visibility = True
    editing_restore(doc, definition, path)
    return feature


def editing_restore(doc, definition, path):
    from . import editing
    editing._restore(doc, definition, path)
