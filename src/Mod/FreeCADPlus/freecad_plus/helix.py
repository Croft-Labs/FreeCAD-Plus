# SPDX-License-Identifier: LGPL-2.1-or-later
"""Associative solid/sheet Helix using the native Helix path and pipe evaluator."""
import math
import sys
import FreeCAD as App
import Part
from . import document, extrusion, modeling, planes, revolution

NAME = 'Helix'
VERSION = 'PlusHelixVersion'
PREFIX = 'Helix_'
ERROR = 'HelixError'
AXES = ('Sketch vertical axis', 'Sketch horizontal axis', 'Sketch normal axis',
        'Component X axis', 'Component Y axis', 'Component Z axis', 'Selected axis / line')
DEFINITIONS = ('Pitch + height', 'Pitch + turns', 'Height + turns', 'Height + turns + growth')
LINKS = {'target': 'Target', 'axis': 'AxisReference'}
DEFAULTS = dict(output='Solid', operation='New Solid', axis=AXES[0], definition=DEFINITIONS[0],
                pitch=6., height=18., turns=3., angle=0., growth=0., left=False,
                reverse=False, outside=False, tolerance=.1, refine=True)
InvalidResult = extrusion.InvalidResult
owner = extrusion.owner
profile_reference = extrusion.profile_reference
validate_profiles = extrusion.validate_profiles
region_references = extrusion.region_references


def is_helix(obj):return getattr(obj, VERSION, 0) == 1
def settings(feature):return {key:getattr(feature, PREFIX + key, value) for key,value in DEFAULTS.items()}
def references(feature):
    return {key:planes.flatten(getattr(feature, prop))[0] for key,prop in LINKS.items() if getattr(feature, prop)}


def dimensions(values):
    v = dict(DEFAULTS, **values)
    for key in ('pitch', 'height', 'turns', 'angle', 'growth', 'tolerance'):
        v[key] = float(v[key])
        if not math.isfinite(v[key]):raise ValueError('Helix dimensions must be finite.')
    mode = DEFINITIONS.index(v['definition'])
    if mode in (0,1) and v['pitch'] <= 1e-7:raise ValueError('Pitch must be greater than zero.')
    if mode in (0,2) and v['height'] <= 1e-7:raise ValueError('Height must be greater than zero.')
    if mode != 0 and v['turns'] <= 1e-7:raise ValueError('Turns must be greater than zero.')
    if mode != 3 and abs(v['angle']) >= 90:raise ValueError('Cone angle must be between -90 and 90 degrees.')
    if mode == 0:v['turns'] = v['height']/v['pitch']
    elif mode == 1:v['height'] = v['pitch']*v['turns']
    else:v['pitch'] = v['height']/v['turns']
    if mode != 3:v['growth'] = v['pitch']*math.tan(math.radians(v['angle']))
    elif v['height'] < 0 or (v['height'] < 1e-7 and abs(v['growth']) < 1e-7 and v['turns'] > 1):
        raise ValueError('A flat spiral needs radial growth; height cannot be negative.')
    if v['tolerance'] < .1:raise ValueError('Fusion tolerance factor must be at least 0.1.')
    return v


def rotation_axis(definition, refs, links, v):
    if v['axis'] == 'Sketch normal axis':
        obj = refs[0][0]
        if not obj.isDerivedFrom('Sketcher::SketchObject'):raise ValueError('Select a sketch for a sketch axis.')
        frame = definition.getGlobalPlacement().inverse().multiply(obj.getGlobalPlacement())
        return frame.Base, frame.Rotation.multVec(App.Vector(0,0,1))
    return revolution.rotation_axis(definition, refs, links, v)


def validate(definition, refs, links, values, feature=None, *, stored=False):
    v = dict(DEFAULTS, **values)
    for key,choices in (('output',('Solid','Sheet')),('operation',extrusion.MODES),('axis',AXES),('definition',DEFINITIONS)):
        if v[key] not in choices:raise ValueError('Unsupported Helix option: '+key)
    dimensions(v)  # Keep inactive field drafts; calculate dependent values only for evaluation.
    def canonical(items):
        if not stored:return planes.canonical(definition, items)
        if any(obj == definition or document.owned_path(definition, obj) is None for obj, _ in items):
            raise ValueError('Helix references must belong to their component.')
        return items
    refs = [profile_reference(ref) for ref in canonical(refs)]
    validate_profiles(definition, refs, v['output'])
    if feature is not None and (not is_helix(feature) or owner(feature) != definition):
        raise ValueError('Edit a Helix owned by this component.')
    links = {key:canonical([ref])[0] for key,ref in links.items() if key in LINKS}
    if v['axis'] != 'Selected axis / line':links.pop('axis',None)
    elif 'axis' not in links:raise ValueError('Select a straight edge or datum axis.')
    else:links['axis'] = profile_reference(links['axis'])
    rotation_axis(definition, refs, links, v)
    if v['output'] == 'Sheet':v['operation'] = 'New Solid'
    if v['operation'] == 'New Solid':links.pop('target',None)
    else:
        target = links.get('target',(None,''))[0]
        if target is None:raise ValueError('Select the target solid to modify.')
        if target.TypeId == 'PartDesign::Body':target = target.Tip
        if feature and target == references(feature).get('target',(None,''))[0]:
            if target.Shape.isNull() or not target.Shape.isValid() or len(target.Shape.Solids)!=1:
                raise ValueError('The saved target is no longer one valid solid.')
        else:modeling._target_body(definition,target)
        links['target'] = (target,'')
    document.require_predecessors(definition,feature,refs+list(links.values()))
    return refs,links,v


def profiles(definition, refs, output):
    if output == 'Solid':
        face,frame,edges = extrusion.profile_shape(definition,refs)
        return [face],frame,edges
    edges=[]
    for ref in refs:
        for edge in planes.shape(definition,ref).Edges:
            if not any(edge.isSame(old) for old in edges):edges.append(edge)
    wires=[Part.Wire(group) for group in Part.sortEdges(edges)]
    if not wires:raise ValueError('Select profile curves.')
    obj=refs[0][0]
    if obj.isDerivedFrom('Sketcher::SketchObject'):
        frame=definition.getGlobalPlacement().inverse().multiply(obj.getGlobalPlacement())
    else:
        plane=Part.makeCompound(wires).findPlane()
        if plane is None:raise ValueError('Use a planar curve profile or a sketch for Sheet Helix.')
        frame=App.Placement(plane.Position,App.Rotation(App.Vector(0,0,1),plane.Axis))
    return wires,frame,edges


def evaluate(definition, refs, links, values, feature=None, *, stored=False):
    refs,links,v=validate(definition,refs,links,values,feature,stored=stored)
    shapes,frame,edges=profiles(definition,refs,v['output'])
    base,direction=rotation_axis(definition,refs,links,v)
    pieces=[]
    with extrusion.kernel_document() as scratch:
        for shape in shapes:
            body=scratch.addObject('PartDesign::Body','EvaluationBody')
            axis=body.newObject('PartDesign::Feature','AxisSnapshot');axis.Shape=Part.makeLine(base,base+direction)
            profile=body.newObject('Part::Part2DObject','ProfileSnapshot')
            local=extrusion.kernel_snapshot(shape);local.transformShape(frame.inverse().toMatrix(),True)
            profile.Shape=local;profile.Placement=frame
            native=body.newObject('PartDesign::AdditiveHelix','Evaluation');native.BaseFeature=None
            native.Profile=(profile,[]);native.ReferenceAxis=(axis,['Edge1']);native.HasBeenEdited=True
            native.MakeSolid=v['output']=='Solid';native.Mode=DEFINITIONS.index(v['definition'])
            native.Pitch=v['pitch'];native.Height=v['height'];native.Turns=v['turns'];native.Angle=v['angle'];native.Growth=v['growth']
            native.LeftHanded=v['left'];native.Reversed=v['reverse'];native.Tolerance=v['tolerance'];native.Refine=False
            scratch.recompute()
            if native.Shape.isNull() or 'Invalid' in native.State:
                raise ValueError('Cannot build Helix: '+native.getStatusString())
            pieces.append(native.Shape.copy())
    tool=pieces[0] if len(pieces)==1 else Part.makeCompound(pieces)
    if not tool.isValid() or not tool.Faces or (v['output']=='Solid' and (len(tool.Solids)!=1 or tool.Volume<1e-9)) or (v['output']=='Sheet' and tool.Solids):
        raise ValueError('Helix must produce valid '+v['output'].lower()+' geometry. Check profile, pitch and self-intersections.')
    target=planes.shape(definition,links['target']) if 'target' in links else None
    tool=extrusion.name_tool(tool,refs+([links['axis']] if 'axis' in links else []),feature,target,'PlusHelix1')
    try:
        result=tool if target is None else target.fuse(tool) if v['operation']=='Add' else target.common(tool) if v['outside'] else target.cut(tool)
        if v['refine']:result=result.removeSplitter()
        if result.isNull() or not result.isValid() or (v['output']=='Solid' and len(result.Solids)!=1):
            raise ValueError('The operation must produce one valid solid. Check Helix and target contact.')
        if target is not None and abs(result.Volume-target.Volume)<max(1e-7,target.Volume*1e-10):
            raise ValueError('The Helix must add or remove material from the target.')
    except Exception as exc:raise InvalidResult(str(exc),tool) from exc
    return result,tool,edges


class Helix(extrusion.Extrude):
    @staticmethod
    def engine():return sys.modules[__name__]

    def evaluated(self, obj, definition):
        return evaluate(definition, planes.flatten(obj.ProfileReferences), references(obj), settings(obj), obj, stored=True)

class ViewHelix(extrusion.ViewExtrude):
    def getIcon(self):return ':/icons/PartDesign_AdditiveHelix.svg'
    def doubleClicked(self,view):
        from . import helix_task
        helix_task.show(view.Object);return True

Feature=Helix
ViewFeature=ViewHelix
def save(doc,refs,links,values,feature=None):return extrusion.save_feature(doc,refs,links,values,feature,sys.modules[__name__])
