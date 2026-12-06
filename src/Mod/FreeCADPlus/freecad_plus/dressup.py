# SPDX-License-Identifier: LGPL-2.1-or-later
"""Combined constant Fillet/Chamfer using native dress-up evaluation."""
import math
import sys
import FreeCAD as App
from . import document, extrusion, modeling, planes

NAME = 'Fillet & Chamfer'
VERSION = 'PlusDressUpVersion'
PREFIX = 'DressUp_'
ERROR = 'DressUpError'
LINKS = {'target':'Target'}
KINDS = ('Fillet','Chamfer')
CHAMFERS = ('Equal distance','Two distances','Distance and angle')
DEFAULTS = dict(kind='Fillet', chamfer=CHAMFERS[0], radius=2., distance=2., distance2=3.,
                angle=45., flip=False, all_edges=False, refine=True, continuation='CollinearProfile1')
owner = extrusion.owner
profile_reference = extrusion.profile_reference


def is_dressup(obj):return getattr(obj,VERSION,0)==1
def settings(obj):
    values={key:getattr(obj,PREFIX+key,value) for key,value in DEFAULTS.items()}
    values['continuation']=getattr(obj,PREFIX+'continuation','Native')
    return values
def references(obj):return {'target':planes.flatten(obj.Target)[0]} if obj.Target else {}


def store_links(obj,links):
    # Called inside save_feature's transaction, so Cancel/recompute never migrates
    # old features. Editing a legacy feature preserves its native recipe.
    prop=PREFIX+'continuation'
    if prop not in obj.PropertiesList:
        obj.addProperty('App::PropertyString',prop,NAME)
        setattr(obj,prop,'Native');obj.setEditorMode(prop,2)


def validate(definition, refs, links, values, feature=None, *, stored=False, incomplete=False):
    v=dict(DEFAULTS,**values)
    if feature is not None and 'continuation' not in values:
        v['continuation']=settings(feature)['continuation']
    if v['continuation'] not in ('Native','CollinearProfile1'):raise ValueError('Unknown fillet continuation recipe.')
    if v['kind'] not in KINDS or v['chamfer'] not in CHAMFERS:raise ValueError('Unknown dress-up option.')
    active=('radius',) if v['kind']=='Fillet' else ('distance','distance2') if v['chamfer']==CHAMFERS[1] else ('distance','angle') if v['chamfer']==CHAMFERS[2] else ('distance',)
    for key in ('radius','distance','distance2','angle'):
        v[key]=float(v[key])
        if not math.isfinite(v[key]):raise ValueError('Dimensions must be finite.')
        if not incomplete and key in active and (v[key]<=0 or key=='angle' and v[key]>=180):
            raise ValueError('Enter positive dimensions. Angle must be between 0° and 180°.')
    def canonical(items):
        if not stored:return planes.canonical(definition,items)
        if any(obj==definition or document.owned_path(definition,obj) is None for obj,_ in items):
            raise ValueError('Dress-up references must belong to their component.')
        return items
    refs=list(dict.fromkeys(profile_reference(ref) for ref in canonical(refs)))
    links={key:canonical([ref])[0] for key,ref in links.items() if key in LINKS}
    target=links.get('target',(None,''))[0]
    if target is not None and target.TypeId=='PartDesign::Body':target=target.Tip
    if target is None and refs:target=refs[0][0]
    if target is None:raise ValueError('Pick an edge or face of one solid.')
    if feature is not None and (not is_dressup(feature) or owner(feature)!=definition):
        raise ValueError('Edit a Fillet & Chamfer owned by this component.')
    saved=references(feature).get('target',(None,''))[0] if feature else None
    if target==saved:
        if target.Shape.isNull() or not target.Shape.isValid() or len(target.Shape.Solids)!=1:
            raise ValueError('The saved source is no longer one valid solid.')
    else:modeling._target_body(definition,target)
    for obj,sub in refs:
        if obj!=target:raise ValueError('Select edges or faces from one solid. Clear before choosing another solid.')
        if not sub or planes.shape(definition,(obj,sub)).ShapeType not in ('Edge','Face'):
            raise ValueError('Select edges or faces, or explicitly choose Use all edges.')
    if not incomplete and not refs and not v['all_edges']:raise ValueError('Select edges or faces, or choose Use all edges.')
    links={'target':(target,'')}
    document.require_predecessors(definition,feature,refs+list(links.values()))
    return refs,links,v


def evaluate(definition, refs, links, values, feature=None, *, stored=False):
    refs,links,v=validate(definition,refs,links,values,feature,stored=stored)
    shape=planes.shape(definition,links['target'])
    names=[]
    for _,sub in refs:
        picked=shape.getElement(sub);kind=picked.ShapeType
        elements=shape.Edges if kind=='Edge' else shape.Faces
        index=next((i for i,element in enumerate(elements) if element.isSame(picked)),None)
        if index is None:raise ValueError('A selected edge or face is no longer available.')
        names.append(kind+str(index+1))
    source=shape
    continued=False
    if (v['kind']=='Fillet' and not v['all_edges'] and v['continuation']=='CollinearProfile1'
            and names and all(name.startswith('Edge') for name in names)):
        from . import fillet_continuation
        shape,names,continued=fillet_continuation.apply(shape,names,v['radius'],v['refine'])
    result=_native(shape,names,v) if names or not continued else shape
    if not result.isValid() or len(result.Solids)!=1:raise ValueError('Dress-up must produce one valid solid.')
    if continued:
        try:result.check(True)
        except Exception as exc:raise ValueError('The continued fillet intersects itself. Reduce the radius or simplify the selection.') from exc
    # Native dress-ups retain the source Placement. Bake that rigid frame into
    # geometry before the shared Body-local conversion resets feature Placement.
    frame=result.Placement;result.Placement=App.Placement()
    result.transformShape(frame.toMatrix(),True)
    result=extrusion.name_tool(result,refs or [links['target']],feature,source,'PlusDressUp1')
    return result,result,[]


def _native(shape,names,v):
    with extrusion.kernel_document() as scratch:
        body=scratch.addObject('PartDesign::Body','EvaluationBody')
        base=body.newObject('PartDesign::Feature','Source');base.Shape=extrusion.kernel_snapshot(shape)
        native=body.newObject('PartDesign::'+v['kind'],'Evaluation');native.Base=(base,names)
        native.UseAllEdges=v['all_edges'];native.Refine=v['refine']
        if v['kind']=='Fillet':native.Radius=v['radius']
        else:
            native.ChamferType=CHAMFERS.index(v['chamfer']);native.Size=v['distance'];native.Size2=v['distance2']
            native.Angle=v['angle'];native.FlipDirection=v['flip']
        scratch.recompute()
        if native.Shape.isNull() or 'Invalid' in native.State:raise ValueError('Cannot build '+v['kind']+': '+native.getStatusString())
        result=native.Shape.copy()
    return result


class DressUp(extrusion.Extrude):
    @staticmethod
    def engine():return sys.modules[__name__]
    def evaluated(self,obj,definition):
        return evaluate(definition,planes.flatten(obj.ProfileReferences),references(obj),settings(obj),obj,stored=True)

class ViewDressUp(extrusion.ViewExtrude):
    def getIcon(self):return ':/icons/PartDesign_Fillet.svg'
    def doubleClicked(self,view):
        from . import dressup_task
        dressup_task.show(view.Object);return True

Feature=DressUp
ViewFeature=ViewDressUp

def save(doc,refs,links,values,feature=None):return extrusion.save_feature(doc,refs,links,values,feature,sys.modules[__name__])
