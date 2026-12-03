# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native measurements, explicit units and component ownership.

Preview evaluation uses detached native measurement objects. No pending feature,
selection, transaction or object is inserted into the user's document.
"""
import math
from contextlib import contextmanager
import FreeCAD as App
import Part
import Measure

MODES = ('Auto', 'Distance', 'Distance Free', 'Length', 'Angle', 'Radius', 'Area', 'Volume', 'Position', 'Center of mass')
TYPES = {name: 'Measure::Measure'+name for name in ('Distance','Length','Angle','Radius','Area','Position')}
TYPES['Distance Free'] = 'Measure::MeasureDistanceDetached'
UNITS = {'length': ('mm','cm','m','in','ft'), 'angle': ('deg','rad'),
         'area': ('mm^2','cm^2','m^2','in^2','ft^2'), 'volume': ('mm^3','cm^3','m^3','in^3','ft^3')}


def is_measurement(obj):
    return obj is not None and obj.isDerivedFrom('Measure::MeasureBase')


def dimension(mode):
    return {'Angle':'angle','Area':'area','Volume':'volume'}.get(mode,'length')


def format_value(quantity, unit):
    scale=App.Units.Quantity('1 '+unit)
    if quantity.Unit != scale.Unit:raise ValueError('Choose units compatible with the measurement.')
    if not math.isfinite(quantity.Value):raise ValueError('Measurement is not finite.')
    return format(quantity.Value/scale.Value,'.12g')+' '+unit


def shape(ref):
    obj,sub=ref
    if obj is None or obj.Document.getObject(obj.Name)!=obj:raise ValueError('The measured object is missing.')
    result=obj.getSubObject(sub) if sub else Part.getShape(obj, '', needSubElement=True, transform=True)
    if result is None or not hasattr(result,'ShapeType') or result.isNull():
        raise ValueError('Select measurable geometry in the document viewer.')
    return result


def center(ref):
    geometry=shape(ref)
    # Origin planes are unbounded; their area centroid is not a usable pick point.
    if ref[0].isDerivedFrom('App::Plane') and geometry.ShapeType=='Face':return geometry.valueAt(0,0)
    return geometry.Point if geometry.ShapeType=='Vertex' else geometry.CenterOfMass


def choose_mode(refs, mode):
    shapes=[shape(ref) for ref in refs]
    if not shapes:raise ValueError('Select geometry to measure.')
    if mode=='Auto':
        if len(shapes)==2:return 'Distance'
        if all(s.ShapeType in ('Edge','Wire') for s in shapes):return 'Length'
        if len(shapes)==1 and shapes[0].ShapeType=='Vertex':return 'Position'
        if all(s.Faces for s in shapes):return 'Area'
        raise ValueError('Choose a measurement mode for this selection.')
    if mode not in MODES:raise ValueError('Unknown measurement mode.')
    count=2 if mode in ('Distance','Distance Free','Angle') else 1 if mode in ('Radius','Position','Center of mass') else None
    if count and len(refs)!=count:raise ValueError('Select '+str(count)+' object(s) for '+mode+'.')
    return mode


def configure(obj, refs, mode, points=None):
    if mode=='Distance Free':
        points=points or [center(ref) for ref in refs]
        obj.Position1=points[0];obj.Position2=points[1]
        if 'PickedGeometry' not in obj.PropertiesList:obj.addProperty('App::PropertyLinkSubListGlobal','PickedGeometry','Measurement')
        obj.PickedGeometry=[(o,[s]) for o,s in refs]
    elif mode in ('Distance','Angle'):
        obj.Element1=(refs[0][0],[refs[0][1]]);obj.Element2=(refs[1][0],[refs[1][1]])
    elif mode in ('Radius','Position','Center of mass'):
        obj.Element=(refs[0][0],[refs[0][1]])
    else:obj.Elements=[(o,[s]) for o,s in refs]


def references(obj):
    if 'PickedGeometry' in obj.PropertiesList:return [(o,s) for o,subs in obj.PickedGeometry for s in subs or ('',)]
    if 'Elements' in obj.PropertiesList:return [(o,s) for o,subs in obj.Elements for s in subs or ('',)]
    names=('Element1','Element2') if 'Element1' in obj.PropertiesList else ('Element',)
    refs=[]
    for name in names:
        value=getattr(obj,name,None)
        if not value or value[0] is None:raise ValueError('A measured source is missing. Edit the measurement to choose a replacement.')
        refs.extend((value[0],s) for s in value[1] or ('',))
    return refs


def mode_of(obj):
    if getattr(obj,'PlusMeasurementMode',''):return obj.PlusMeasurementMode
    if 'Result' in obj.PropertiesList:return 'Center of mass'
    return next((name for name,typ in TYPES.items() if obj.TypeId==typ),'Volume')


def results(obj):
    if not is_measurement(obj) or 'Invalid' in obj.State or getattr(obj,'MeasurementError',''):
        raise ValueError('This measurement has missing or invalid sources. Edit it before using it.')
    if mode_of(obj)!='Distance Free':
        refs=references(obj)
        if not refs:raise ValueError('This measurement has no source geometry. Edit it before using it.')
        for ref in refs:shape(ref)
    names=('Distance','DistanceX','DistanceY','DistanceZ','Length','Angle','Radius','Area','Volume')
    values={p:getattr(obj,p) for p in names if p in obj.PropertiesList}
    if 'Position' in obj.PropertiesList:
        values={p:App.Units.Quantity(v,App.Units.Length) for p,v in zip(('X','Y','Z'),obj.Position)}
    elif 'Result' in obj.PropertiesList and isinstance(obj.Result,App.Vector):
        values={p:App.Units.Quantity(v,App.Units.Length) for p,v in zip(('X','Y','Z'),obj.Result)}
    if not values:raise ValueError('This measurement has no compatible scalar result.')
    return values


class Volume:
    """The native generic measurement view, using OCCT's exact solid volume."""
    def __init__(self,obj):
        obj.addProperty('App::PropertyLinkSubListGlobal','Elements','Measurement')
        obj.addProperty('App::PropertyVolume','Volume','Measurement')
        obj.addProperty('App::PropertyString','MeasurementError','Measurement')
        obj.setEditorMode('Volume',1);obj.Proxy=self
    def execute(self,obj):
        try:
            shapes=[shape(r) for r in references(obj)]
            if not shapes or any(not s.Solids for s in shapes):raise ValueError('Select solids to measure volume.')
            obj.Volume=sum(s.Volume for s in shapes);obj.Placement.Base=shapes[0].CenterOfMass;obj.MeasurementError=''
        except Exception as error:obj.MeasurementError=str(error);raise
    def getResultString(self,obj):return format_value(obj.Volume,getattr(obj,'DisplayUnit','') or 'mm^3')
    def getInputProps(self):return ('Elements','Volume','DisplayUnit')
    def getSubject(self,obj):return [o for o,s in references(obj)]
    def dumps(self):return None
    def loads(self,state):pass


from MeasureCOM import MeasureCOM


class CenterOfMass(MeasureCOM):
    def execute(self,obj):
        refs=references(obj)
        if len(refs)!=1:raise ValueError('Select one source for center of mass.')
        value=shape(refs[0]).CenterOfMass
        obj.Result=value;obj.Placement.Base=value
    def getResultString(self,obj):
        return 'COM\n'+'\n'.join(axis+': '+format_value(App.Units.Quantity(v,App.Units.Length),obj.DisplayUnit or 'mm') for axis,v in zip('XYZ',obj.Result))


def new(doc,mode):
    obj=doc.addObject(TYPES.get(mode,'Measure::MeasurePython'),'Measurement')
    if mode=='Volume':Volume(obj)
    elif mode=='Center of mass':CenterOfMass(obj)
    return obj


def evaluate(refs,mode='Auto',with_positions=False,points=None):
    mode=choose_mode(refs,mode)
    if mode=='Center of mass':
        position=shape(refs[0]).CenterOfMass
        values={p:App.Units.Quantity(v,App.Units.Length) for p,v in zip(('X','Y','Z'),position)}
        positions=[position]
    elif mode=='Volume':
        shapes=[shape(ref) for ref in refs]
        if any(not s.Solids for s in shapes):raise ValueError('Select solids to measure volume.')
        values={'Volume':App.Units.Quantity(sum(s.Volume for s in shapes),App.Units.Quantity('1 mm^3').Unit)}
        positions=[s.CenterOfMass for s in shapes]
    else:
        points=points or [center(ref) for ref in refs]
        values,positions=Measure.evaluate([(o,s,p) for (o,s),p in zip(refs,points)],mode)
        if 'Position' in values:
            values={p:App.Units.Quantity(v,App.Units.Length) for p,v in zip(('X','Y','Z'),values['Position'])}
    if not values or any(not math.isfinite(q.Value) for q in values.values()):raise ValueError('No valid measurement result.')
    return (mode,values,positions) if with_positions else (mode,values)


@contextmanager
def transaction(doc,label,owner=None):
    if owner is not None:
        from .document import transaction as component_transaction
        with component_transaction(doc,label):yield
    else:
        if doc.HasPendingTransaction:raise ValueError('Finish the current operation first.')
        doc.openTransaction(label)
        try:yield;doc.recompute()
        except Exception:doc.abortTransaction();raise
        else:doc.commitTransaction()


def save(doc,owner,refs,mode,unit,name='',delta=True,feature=None,points=None):
    mode,values=evaluate(refs,mode,points=points)
    format_value(next(iter(values.values())),unit)
    if feature and mode_of(feature)!=mode:raise ValueError('Keep the measurement type when editing an existing measurement.')
    if owner:
        from . import document,planes
        # Store local feature references, never a link to the owning component
        # itself (which would create a native dependency cycle).
        refs=planes.canonical(owner,refs)
        document.require_predecessors(owner,feature,refs)
    with transaction(doc,'Edit measurement' if feature else 'Measure',owner):
        obj=feature or new(doc,mode)
        if owner and feature is None:owner.addObject(obj)
        if owner:
            from .document import validate
            root=next(o for o in doc.Objects if 'PlusFormat' in o.PropertiesList);root.PlusSchema=max(root.PlusSchema,10)
        if 'DisplayUnit' not in obj.PropertiesList:obj.addProperty('App::PropertyString','DisplayUnit','Measurement')
        if 'PlusMeasurementMode' not in obj.PropertiesList:obj.addProperty('App::PropertyString','PlusMeasurementMode','Measurement')
        obj.PlusMeasurementMode=mode;obj.DisplayUnit=unit;configure(obj,refs,mode,points)
        if 'ShowDelta' in obj.ViewObject.PropertiesList:obj.ViewObject.ShowDelta=delta
        if not name.strip():
            used={o.Label.split(':')[0] for o in doc.Objects if o!=obj and is_measurement(o)}
            name=mode;index=1
            while name in used:name=mode+str(index).zfill(3);index+=1
        obj.Label=name.strip();doc.recompute();results(obj)
        obj.Visibility=True
    return obj
