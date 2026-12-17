# SPDX-License-Identifier: LGPL-2.1-or-later
"""Physical properties stay in native units. The short catalog uses kg/m³."""
import json
import math
from dataclasses import dataclass
import FreeCAD as App
from . import appearance, boolean, derived_geometry, display, document, planes

# Starting values for estimation. Native cards take precedence for exact grades.
LIBRARY={
 'Aluminum':{'Generic':2700,'6061-T6':2700,'7075-T6':2810,'2024':2780},
 'Steel':{'Mild':7850,'Stainless':8000,'Alloy':7850},
 'Titanium':{'Generic':4500},
 'Wood':{'Balsa':160,'Basswood':420,'Aircraft plywood':620},
 'Aircraft foam':{'EPP':30,'EPO':35,'EPS':20,'EVA':90},
 'Carbon fiber':{'Woven fabric · Twill':1550,'Woven fabric · Plain':1550,'Unidirectional':1550},
 'Fiberglass':{'Laminate':1800},'Plastic':{'ABS':1050,'PLA':1240},'Custom':{'User defined':1000}}
CARDS={'6061-T6':'68b152b2-fd5e-4f10-8db0-1a2df3fe0fda','7075-T6':'9e53ebad-3e8a-464e-8c6d-1540a08ce5a6'}
ELASTIC='7b561d1d-fb9b-44f6-9da9-56a4f74d7536'
THERMAL='9959d007-a970-4ea7-bae4-3eb1b8b883c7'
COLORS={'Aluminum':(.74,.77,.8),'Steel':(.50,.53,.56),'Wood':(.8,.62,.39),
        'Carbon fiber':(.20,.21,.23),'Aircraft foam':(.91,.91,.86),'Titanium':(.48,.49,.5),
        'Fiberglass':(.85,.86,.72),'Plastic':(.58,.62,.65),'Custom':(.63,.66,.68)}


def checked(value):
    if not math.isfinite(value) or value<=0:raise ValueError('Enter a positive finite density or mass.')
    return value


def sample_density(grams,mm):
    return checked(grams)*1e6/math.prod(checked(v) for v in mm)


UNITS={'YoungsModulus':'MPa','PoissonRatio':'','YieldStrength':'MPa',
       'ThermalConductivity':'W/m/K','SpecificHeat':'J/kg/K','ThermalExpansionCoefficient':'m/m/K',
       'SurfaceSpeedHSS':'m/min','SurfaceSpeedCarbide':'m/min',
       'UnitCuttingForce':'N/mm^2','ChipThicknessExponent':''}
MACHINING='9d81fcb2-bf81-48e3-bb57-d45ecf380096'
CUTTING={'SurfaceSpeedHSS','SurfaceSpeedCarbide','UnitCuttingForce','ChipThicknessExponent'}


def custom_properties(text):
    reserved={k.lower() for k in [*UNITS,'Density','Name','Grade','Family','Natural']}
    props={}
    for line in text.splitlines():
        if not line.strip():continue
        name,_,value=line.partition('=')
        name,value=name.strip(),value.strip()
        key=name.casefold()
        if not name or not value:raise ValueError('Enter one custom property per line as Name = value.')
        if key in reserved:raise ValueError(f'Choose a unique custom property name for {name}.')
        reserved.add(key)
        props[name]=value
    return props


def check_property(key,text):
    unit=UNITS[key]
    try:
        q=App.Units.Quantity(text)
        if (q.Unit!=App.Units.Quantity('1 '+unit).Unit or not math.isfinite(q.Value)
                or (key=='PoissonRatio' and not -1<q.Value<.5)
                or (key=='ChipThicknessExponent' and q.Value<0)
                or (key not in ('ThermalExpansionCoefficient','PoissonRatio','ChipThicknessExponent') and q.Value<=0)):
            raise ValueError()
    except Exception as e:
        message='a ratio between -1 and 0.5' if not unit else 'a positive value in '+unit
        if key=='ThermalExpansionCoefficient':message='a finite value in '+unit
        if key=='ChipThicknessExponent':message='a nonnegative number'
        raise ValueError(f'{key} requires {message}.') from e


def native(data):
    import Materials
    grade=data['grade']
    if grade in CARDS and data['family']=='Aluminum':
        mat=Materials.MaterialManager().getMaterial(CARDS[grade])
    else:
        mat=Materials.Material()
        mat.addPhysicalModel(ELASTIC)
    mat.Name=data['family']+' '+grade
    mat.setPhysicalValue('Density',str(checked(data['density']))+' kg/m^3')
    for prop,value in data.get('properties',{}).items():
        if prop in ('ThermalConductivity','SpecificHeat','ThermalExpansionCoefficient') and THERMAL not in mat.PhysicalModels:
            mat.addPhysicalModel(THERMAL)
        if prop in CUTTING and MACHINING not in mat.PhysicalModels:
            mat.addPhysicalModel(MACHINING)
        check_property(prop,value)
        mat.setPhysicalValue(prop,value)
    return mat


def persistent_card(data):
    """Native ShapeMaterial serializes by UUID, so a transient custom card is insufficient."""
    import hashlib
    import Materials
    manager=Materials.MaterialManager()
    key=json.dumps([data["family"],data["grade"],data["density"],data.get("properties",{})],sort_keys=True)
    digest=hashlib.sha256(key.encode()).hexdigest()
    prefs=App.ParamGet("User parameter:BaseApp/Preferences/Mod/FreeCADPlus/MaterialCards")
    uuid=prefs.GetString(digest,"")
    if uuid:
        try:return manager.getMaterial(uuid)
        except LookupError:pass
    card=native(data)
    standard=CARDS.get(data["grade"]) if data["family"]=="Aluminum" else None
    if standard and not data.get("properties") and data["density"]==LIBRARY['Aluminum'][data['grade']]:
        return card
    # Never overwrite a supplied or user-edited card.
    manager.save("User",card,"Plus-"+digest[:24]+".FCMat",False,False,False)
    stored=manager.getMaterial(card.UUID)
    if abs(stored.getPhysicalValue("Density").Value*1e9-data["density"])>1.e-5:
        raise ValueError("The native material library did not retain this density.")
    prefs.SetString(digest,card.UUID)
    return stored


def obj_tip(obj):
    return obj.Tip if obj is not None and obj.TypeId=='PartDesign::Body' else obj


def frozen(obj):
    from . import excluded
    return (getattr(obj,'DerivedOperation',None)=='Clone' and
            any(link is not None and link.TypeId=='App::Link' and excluded.placeholder(link.LinkedObject)
                for link,sub in derived_geometry.saved_refs(obj)))


def freeze_material(owner,obj):
    # Capture before the first source is detached, while occurrence paths
    # still resolve. Live references take precedence after reconnection.
    if obj.GeometryKind not in ('body','surface') or frozen(obj):return
    data=assignment(obj)
    parts=[]
    cards=[]
    if not data and derived_geometry.united(obj):
        import Part
        for portion,card in regions(owner,obj,planes.shape(owner,(obj,''))):
            for s in portion.Solids:
                parts.append(s)
                cards.append(card)
        if any(cards):
            if 'PlusMaterialRegions' not in obj.PropertiesList:
                obj.addProperty('Part::PropertyPartShape','PlusMaterialRegions','Materials')
                obj.setEditorMode('PlusMaterialRegions',2)
            obj.PlusMaterialRegions=Part.makeCompound(parts)
        else:cards=[]
    if data or cards or hasattr(obj,'PlusFrozenMaterial'):
        put(obj,'PlusFrozenMaterial',dict(material=data,regions=cards))
        obj.setEditorMode('PlusFrozenMaterial',2)


def snapshot(obj):
    return json.loads(getattr(obj,'PlusFrozenMaterial','') or '{}')


def sources(obj):
    if boolean.is_boolean(obj):
        main=boolean.primary(obj)
        rows=[boolean.references(main)['target']]
        if boolean.settings(main)['kind']=='Union':rows+=planes.flatten(main.ProfileReferences)
        return [obj_tip(o) for o,s in rows]
    if frozen(obj):return []
    if derived_geometry.is_derived(obj):
        if derived_geometry.copied(obj) and not obj.Associative:return []
        return [obj_tip(derived_geometry.target(r)) for r in derived_geometry.saved_refs(obj) if r[0]]
    if getattr(obj,'TransformSources',None):
        refs=planes.flatten(obj.TransformSources)
        if not obj.MergeResults:refs=[refs[obj.TransformIndex%len(refs)]]
        return [obj_tip(o) for o,s in refs]
    base=getattr(obj,'BaseFeature',None)
    return [base] if base else []


def shared(items):
    # Per-face color backups describe topology, not material identity.
    def key(item):
        return {k:v for k,v in item.items() if k!='original'} if item else None
    first=key(items[0]) if items else None
    return first if first and all(key(i)==first for i in items[1:]) else None


def assignment(obj):
    obj=obj_tip(obj)
    if obj is None:return None
    raw=getattr(obj,'PlusPhysicalMaterial','')
    if raw:return json.loads(raw)
    if frozen(obj):return snapshot(obj).get("material")
    parents=sources(obj)
    if parents:
        return shared([assignment(o) for o in parents])
    card=getattr(obj,'ShapeMaterial',None)
    if card and card.UUID!='7f9fd73b-50c9-41d8-b7b2-575a030c1eeb' and card.hasPhysicalProperty('Density'):
        q=card.getPhysicalValue('Density')
        if q and math.isfinite(q.Value) and q.Value>0:return dict(family='Custom',grade=card.Name,density=q.Value*1e9,natural=False)
    return None


def put(obj,key,data):
    if key not in obj.PropertiesList:
        obj.addProperty('App::PropertyString',key,'Materials')
        obj.setEditorMode(key,1)
    setattr(obj,key,json.dumps(data,allow_nan=False,sort_keys=True) if data else '')


def assign(owner,targets,data):
    available=set(appearance.results(owner,True))
    if not targets or any(o not in available for o in targets):
        raise ValueError('Select geometry owned by this component.')
    card=persistent_card(data)
    with document.transaction(owner.Document,'Assign physical material'):
        for obj in targets:
            if not hasattr(obj,'ShapeMaterial'):raise ValueError('Select a part solid or sheet.')
            values=appearance.materials(obj)
            previous=json.loads(getattr(obj,'PlusPhysicalMaterial','') or '{}')
            mask=set(getattr(obj,'PlusFinishOverrides',()))
            original=previous.get('original',[list(m.DiffuseColor[:3]) for m in values])
            obj.ShapeMaterial=card
            put(obj,'PlusPhysicalMaterial',dict(data,original=original))
            for i,m in enumerate(values):
                if 0 in mask or i+1 in mask:continue
                if data.get('natural'):m.DiffuseColor=COLORS[data['family']]
                elif previous.get('natural'):m.DiffuseColor=tuple(original[min(i,len(original)-1)])
            obj.ViewObject.ShapeAppearance=values
            from . import material_texture
            material_texture.update(obj)
            for child in obj.InList:
                if boolean.is_boolean(child):child.touch()


def paint(obj,faces):
    if 'PlusFinishOverrides' not in obj.PropertiesList:
        obj.addProperty('App::PropertyIntegerList','PlusFinishOverrides','Materials')
        obj.setEditorMode('PlusFinishOverrides',2)
    obj.PlusFinishOverrides=sorted(set(obj.PlusFinishOverrides)|{f or 0 for f in faces})
    # Paint must take effect in this transaction, even during rapid successive edits.
    if App.GuiUp:
        from . import material_texture
        if material_texture.candidate(obj):material_texture.update(obj)


def reveal(owner,targets):
    with document.transaction(owner.Document,'Restore natural appearance'):
        for obj in targets:
            data=assignment(obj)
            if not data or not data.get('natural'):raise ValueError('Enable natural appearance first.')
            if 'PlusFinishOverrides' in obj.PropertiesList:obj.PlusFinishOverrides=[]
            if 'PlusPaintedFaces' in obj.PropertiesList:obj.PlusPaintedFaces=[]
            values=appearance.materials(obj)
            for m in values:m.DiffuseColor=COLORS[data['family']]
            obj.ViewObject.ShapeAppearance=values
            from . import material_texture
            material_texture.update(obj)


def override(owner,mass=None,cg=None):
    if cg is not None and not all(math.isfinite(v) for v in cg):raise ValueError('Enter finite CG coordinates.')
    with document.transaction(owner.Document,'Measured mass properties'):
        put(owner,'PlusMeasuredMass',dict(grams=checked(mass),cg=cg) if mass is not None else None)


def results(owner):
    """Visibility is presentation. Retire consumed Boolean inputs, including kept tools."""
    all_items=appearance.results(owner)
    consumed=set()
    for item in document.history(owner.Document,owner):
        if getattr(item,'PatchSettings',''):
            from .surface_finish import joined_sources
            consumed.update(obj_tip(o) for o in joined_sources(item))
        if getattr(item,'TransformSources',None):
            # Transform outputs already include their seeds.
            consumed.update(obj_tip(o) for o,s in planes.flatten(item.TransformSources))
        if boolean.is_boolean(item):
            main=boolean.primary(item)
            consumed.update(obj_tip(o) for o,s in [boolean.references(main)['target'], *planes.flatten(main.ProfileReferences)])
    return [o for o in all_items if o not in consumed and hasattr(o,'Shape') and o.Shape.Faces]


@dataclass
class Contribution:
    name:str
    volume:float
    area:float
    grams:float|None
    center:object


def update_summary(owner):
    # Local results only. A revision may be used under different assembly pins.
    key='PlusPhysicalSummary'
    old=getattr(owner,key,'')
    try:
        if not (old or getattr(owner,'PlusMeasuredMass','') or
                any(getattr(o,'PlusPhysicalMaterial','') or derived_geometry.is_derived(o)
                    for o in owner.Document.Objects)):
            return
        items=results(owner)
        names=set()
        def collect(obj):
            data=assignment(obj)
            if data:names.add(data['family']+' '+data['grade'])
            else:
                if frozen(obj):
                    for card in snapshot(obj).get('regions',()):
                        if card:names.add(card['family']+' '+card['grade'])
                for parent in sources(obj):collect(parent)
        for obj in items:collect(obj)
        record=None
        if names or getattr(owner,'PlusMeasuredMass',''):
            rows=contributions(owner,assembly=False)
            cg=center(rows)
            record=dict(materials=sorted(names),volume=sum(r.volume for r in rows),
                        area=sum(r.area for r in rows),grams=sum(r.grams for r in rows) if cg is not None else None,
                        cg=list(cg) if cg is not None else None,measured=bool(getattr(owner,'PlusMeasuredMass','')))
        if record or old:put(owner,key,record)
    except Exception as exc:
        if old:put(owner,key,None)
        App.Console.PrintWarning(f'PLM physical summary unavailable for {owner.Label}: {exc}\n')


def center(rows):
    grams=sum(r.grams or 0 for r in rows)
    if not grams or any(r.grams is None for r in rows):return None
    return sum((r.center*r.grams for r in rows if r.grams),App.Vector())/grams


def regions(owner,obj,shape):
    # Intersect each contributor with the remaining volume, in target-first
    # order. Overlapping material cannot be charged to both inputs.
    data=assignment(obj)
    if data:
        yield shape,data
        return
    while getattr(obj,'BaseFeature',None) and not boolean.is_boolean(obj):
        obj=obj.BaseFeature
    if boolean.is_boolean(obj) and boolean.settings(obj)['kind']=='Union':
        remaining=shape
        for src in sources(obj):
            if remaining.isNull() or not remaining.Solids:break
            source=planes.shape(owner,(src,''))
            portion=remaining.common(source)
            if portion.Solids:yield from regions(owner,src,portion)
            remaining=remaining.cut(source)
        if remaining.Solids and remaining.Volume>1.e-7:yield remaining,None
    elif getattr(obj,'MergeResults',False) and getattr(obj,'TransformSources',None):
        from . import transforms
        refs=planes.flatten(obj.TransformSources)
        _,copies=transforms.evaluate(owner,refs,transforms.settings(obj),True,obj,with_copies=True,stored=True)
        remaining=shape
        for i,piece in enumerate(copies):
            if not remaining.Solids:break
            portion=remaining.common(piece)
            if portion.Solids:yield portion,assignment(refs[i%len(refs)][0])
            remaining=remaining.cut(piece)
        if remaining.Solids and remaining.Volume>1.e-7:yield remaining,None
    elif derived_geometry.copied(obj) and obj.Associative and obj.UniteBodies:
        from . import copy_geometry as copy
        remaining=shape
        for ref in derived_geometry.saved_refs(obj):
            if not remaining.Solids:break
            src,_,piece=copy.body_value(owner,ref,obj)
            placed=copy.moved(piece,copy.coordinates(obj))
            portion=remaining.common(placed)
            if portion.Solids:yield portion,assignment(src)
            remaining=remaining.cut(placed)
        if remaining.Solids and remaining.Volume>1.e-7:yield remaining,None
    elif frozen(obj):
        cards=snapshot(obj).get('regions',())
        if not cards:
            yield shape,None
            return
        portions=obj.PlusMaterialRegions.Solids
        if len(cards)!=len(portions):raise ValueError('Reconnect the source to restore its material regions.')
        for solid,card in zip(portions,cards):
            piece=shape.common(solid)
            if piece.Solids:yield piece,card
    elif derived_geometry.united(obj):
        remaining=shape
        for ref in derived_geometry.saved_refs(obj):
            if not remaining.Solids:break
            src,_,piece=derived_geometry.evaluate(owner,ref,admission=False)
            portion=remaining.common(piece)
            if portion.Solids:yield portion,assignment(src)
            remaining=remaining.cut(piece)
        if remaining.Solids and remaining.Volume>1.e-7:yield remaining,None
    else:
        yield shape,None


def contributions(owner,selected=None,assembly=True,frame=None,trail=()):
    frame=frame or App.Placement()
    if owner in trail:raise ValueError('Recursive component relationship.')
    rows=[]
    for obj in (results(owner) if selected is None else selected):
        shape=planes.shape(owner,(obj,''))
        if not shape.Solids:
            rows.append(Contribution(obj.Label,0.,shape.Area,0.,frame.Base))
            continue
        start=len(rows)
        for piece,data in regions(owner,obj,shape):
            for solid in piece.Solids:
                volume=abs(solid.Volume)
                if volume<1e-9:continue
                mass=volume*data['density']/1e6 if data else None
                rows.append(Contribution(obj.Label,volume,0.,mass,frame.multVec(solid.CenterOfMass)))
        if len(rows)==start:raise ValueError('No measurable volume for '+obj.Label)
        if abs(sum(r.volume for r in rows[start:])-abs(shape.Volume))>max(.0001,abs(shape.Volume)*1.e-6):
            raise ValueError('Material regions do not cover '+obj.Label+'. Review the source geometry.')
        rows[start].area=shape.Area
    if assembly and selected is None:
        for link in owner.Group:
            if link.TypeId!='App::Link' or display.state(link)[0] in ('Reference','Excluded'):continue
            child=link.LinkedObject
            if not child:raise ValueError('Missing component '+link.Label)
            placement=frame.multiply(link.LinkPlacement)
            if link.LinkTransform:placement=placement.multiply(child.Placement)
            sub=contributions(child,None,display.state(link)[0]!='Bodies Only',placement,trail+(owner,))
            for r in sub:r.name=link.Label+' / '+r.name
            rows.extend(sub)
    measured=getattr(owner,'PlusMeasuredMass','') if selected is None else ''
    if measured:
        values=json.loads(measured)
        point=values['cg']
        if point is None:
            volume=sum(r.volume for r in rows)
            if not volume:raise ValueError('Enter measured CG for '+owner.Label)
            c=center(rows) or sum((r.center*r.volume for r in rows),App.Vector())/volume
        else:c=frame.multVec(App.Vector(*point))
        rows=[Contribution(owner.Label+' (measured)',sum(r.volume for r in rows),sum(r.area for r in rows),values['grams'],c)]
    return rows
