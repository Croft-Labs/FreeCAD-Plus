# SPDX-License-Identifier: LGPL-2.1-or-later
"""Non-destructive surface memberships and native, associative sewing results."""
import json
import math
from dataclasses import dataclass, field
import FreeCAD as App
import Part
from . import document, planes, result_names, quantity_links


def is_group(obj):
    return getattr(obj, 'SurfaceGroupVersion', 0) == 1


def is_result(obj):
    return getattr(obj, 'SurfaceSewVersion', 0) == 1


def key(ref):
    return (str(ref[0].Document.Uid), ref[0].Name, ref[1])


def fingerprint(face):
    """Conservative face identity guard; independent of object placement/serialization."""
    face = face.copy(); face.Placement = App.Placement()
    box = face.BoundBox
    values = [face.Area, *face.CenterOfMass, box.XMin, box.YMin, box.ZMin,
              box.XMax, box.YMax, box.ZMax, *sorted(e.Length for e in face.Edges)]
    return json.dumps([type(face.Surface).__name__, len(face.Vertexes), [round(v, 9) for v in values]])


def source_face(owner, ref, expected=None):
    obj, sub = ref
    if obj is None or not obj.Document or document.owned_path(owner, obj) is None:
        raise ValueError('A source surface is missing or outside this part. Reassign it explicitly.')
    if is_group(obj) or is_result(obj):raise ValueError('Use original source surfaces, not group or sewing outputs.')
    if not sub.startswith('Face') or not sub[4:].isdigit():
        raise ValueError('Choose a face from the imported surfaces.')
    index = int(sub[4:]) - 1
    source_faces=obj.Shape.Faces
    if not 0 <= index < len(source_faces):
        raise ValueError(f'{obj.Label} · {sub} is missing. Reassign the source.')
    if expected is not None and fingerprint(source_faces[index]) != expected:
        raise ValueError(f'{obj.Label} · {sub} changed. Review its membership before continuing.')
    if obj.getParentGeoFeatureGroup()==owner:return source_faces[index].copy()
    return planes.shape(owner, ref)


def inventory(owner):
    """Source geometry only; valid solid objects and derived results are not unsewn."""
    refs = []
    for obj in document.history(owner.Document, owner):
        if is_group(obj) or is_result(obj) or not hasattr(obj, 'Shape') or obj.Shape.isNull():
            continue
        if obj.Shape.Solids:
            continue
        for index in range(len(obj.Shape.Faces)):
            refs.append((obj, f'Face{index + 1}'))
    return refs


def references(group):
    refs = []
    for i in range(group.SurfaceSourceCount):
        value = getattr(group, f'SurfaceSource{i}', None)
        refs.append((value[0], value[1][0] if value[1] else '') if value else (None, ''))
    return refs


@dataclass
class Group:
    name: str
    refs: list = field(default_factory=list)
    visible: bool = True
    confirmed: bool = False
    obj: object = None
    guards: list = field(default_factory=list)


def load(owner):
    groups = []
    for obj in owner.Group:
        if is_group(obj):
            groups.append(Group(obj.Label, references(obj), obj.Visibility, obj.MembershipConfirmed,
                                obj, list(obj.SurfaceGuards)))
    if not groups:
        refs = inventory(owner)
        if refs:
            groups.append(Group('Unassigned surfaces', refs, True, False, None,
                                [fingerprint(o.Shape.Faces[int(s[4:])-1]) for o, s in refs]))
    else:
        assigned = {key(r) for g in groups for r in g.refs if r[0] is not None}
        missing = [r for r in inventory(owner) if key(r) not in assigned]
        if missing:
            groups.append(Group('New unassigned surfaces', missing, True, False, None,
                                [fingerprint(o.Shape.Faces[int(s[4:])-1]) for o,s in missing]))
    return groups


def faces(owner, group):
    if len(group.refs) != len(group.guards):
        raise ValueError('Surface membership metadata is incomplete.')
    if len({key(r) for r in group.refs if r[0] is not None}) != len(group.refs):
        raise ValueError('A group contains duplicate or missing surfaces.')
    return [source_face(owner, ref, guard) for ref, guard in zip(group.refs, group.guards)]


def transfer(groups, origin, destination, indexes, *, copy=False):
    if origin is destination:
        raise ValueError('Choose a different destination group.')
    indexes = sorted(set(indexes))
    if not indexes or any(i < 0 or i >= len(origin.refs) for i in indexes):
        raise ValueError('Select surfaces to move or copy.')
    existing = {key(r) for r in destination.refs}
    for i in indexes:
        ref = origin.refs[i]
        if key(ref) not in existing:
            destination.refs.append(ref); destination.guards.append(origin.guards[i]); existing.add(key(ref))
    if not copy:
        origin.refs = [r for i,r in enumerate(origin.refs) if i not in indexes]
        origin.guards = [g for i,g in enumerate(origin.guards) if i not in indexes]
        origin.confirmed = False
    destination.confirmed = False


def adjacent(owner, selected, candidates, distance, progress=lambda n,total:None):
    if not math.isfinite(distance) or distance < 0:
        raise ValueError('Edge distance must be a finite, nonnegative length.')
    chosen = {key(r) for r in selected}
    shapes = [source_face(owner,r) for r in selected]
    if not shapes:
        raise ValueError('Select a group or surface first.')
    edges = [Part.makeCompound(s.Edges) for s in shapes if s.Edges]
    found = []
    # Reject distant boxes before expensive exact edge/edge distance queries.
    for i,ref in enumerate(candidates):
        progress(i, len(candidates))
        if key(ref) in chosen: continue
        face = source_face(owner,ref)
        if not face.Edges: continue
        box = face.BoundBox
        near = [e for e in edges if not (box.XMin-e.BoundBox.XMax > distance or
                e.BoundBox.XMin-box.XMax > distance or box.YMin-e.BoundBox.YMax > distance or
                e.BoundBox.YMin-box.YMax > distance or box.ZMin-e.BoundBox.ZMax > distance or
                e.BoundBox.ZMin-box.ZMax > distance)]
        if near:
            boundary = Part.makeCompound(face.Edges)
            minimum = min(boundary.distToShape(edge)[0] for edge in near)
            if minimum <= distance + 1e-9: found.append((ref, minimum))
    return found


def suggest(owner, group, distance, progress=lambda n,total:None):
    """Connected candidate sets, never declared part/body identities or auto-confirmed."""
    if not math.isfinite(distance) or distance<0:raise ValueError('Use a finite nonnegative edge distance.')
    shapes=faces(owner,group);boxes=[s.BoundBox for s in shapes]
    edges=[Part.makeCompound(s.Edges) for s in shapes];parents=list(range(len(shapes)))
    def root(i):
        while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
        return i
    order=sorted(range(len(shapes)),key=lambda i:boxes[i].XMin)
    for k,i in enumerate(order):
        progress(k,len(shapes));a=boxes[i]
        for j in order[k+1:]:
            b=boxes[j]
            if b.XMin-a.XMax>distance:break
            if a.YMin-b.YMax>distance or b.YMin-a.YMax>distance or a.ZMin-b.ZMax>distance or b.ZMin-a.ZMax>distance:continue
            if root(i)!=root(j) and edges[i].distToShape(edges[j])[0]<=distance+1e-9:parents[root(j)]=root(i)
    clusters={}
    for i in range(len(shapes)):clusters.setdefault(root(i),[]).append(i)
    result=[]
    for cluster in clusters.values():
        result.append(Group(f'Group {len(result)+1:02}',[group.refs[i] for i in cluster],
                            True,False,None,[group.guards[i] for i in cluster]))
    return result


class SurfaceGroup:
    def __init__(self,obj):
        obj.addProperty('App::PropertyInteger','SurfaceGroupVersion','Surface groups').SurfaceGroupVersion=1
        obj.addProperty('App::PropertyInteger','SurfaceSourceCount','Surface groups')
        obj.addProperty('App::PropertyStringList','SurfaceGuards','Surface groups')
        obj.addProperty('App::PropertyBool','MembershipConfirmed','Surface groups')
        obj.addProperty('App::PropertyString','SurfaceError','Surface groups');obj.setEditorMode('SurfaceError',1)
        for prop in ('SurfaceGroupVersion','SurfaceSourceCount','SurfaceGuards'):obj.setEditorMode(prop,2)
        obj.Proxy=self
    def execute(self,obj):
        try:
            group=Group(obj.Label,references(obj),guards=list(obj.SurfaceGuards))
            shapes=faces(obj.getParentGeoFeatureGroup(),group)
            obj.Shape=Part.makeCompound(shapes) if shapes else Part.Shape();obj.SurfaceError=''
        except Exception as exc:obj.Shape=Part.Shape();obj.SurfaceError=str(exc);raise
    def dumps(self):return None
    def loads(self,state):pass


class ViewGroup:
    def __init__(self,view):view.Proxy=self
    def getIcon(self):return ':/icons/Part_Compound.svg'
    def doubleClicked(self,view):
        from .surface_group_task import show
        show(view.Object);return True
    def dumps(self):return None
    def loads(self,state):pass


def save(owner, groups):
    document.validate(owner.Document)
    names=set()
    for group in groups:
        if not group.name.strip() or group.name.casefold() in names:
            raise ValueError('Give each group a distinct name.')
        names.add(group.name.casefold());faces(owner,group)
        if group.obj and (group.obj not in owner.Group or not is_group(group.obj)):
            raise ValueError('The group owner changed; reopen the task.')
    accepted=[]
    with document.transaction(owner.Document,'Organize surface groups'):
        for group in groups:
            obj=group.obj
            if obj is None:
                obj=owner.newObject('Part::FeaturePython','SurfaceGroup');SurfaceGroup(obj);ViewGroup(obj.ViewObject)
            for i,ref in enumerate(group.refs):
                prop=f'SurfaceSource{i}'
                if prop not in obj.PropertiesList:obj.addProperty('App::PropertyLinkSubGlobal',prop,'Surface groups');obj.setEditorMode(prop,2)
                setattr(obj,prop,(ref[0],[ref[1]]))
            for i in range(len(group.refs),obj.SurfaceSourceCount):obj.removeProperty(f'SurfaceSource{i}')
            obj.SurfaceSourceCount=len(group.refs);obj.SurfaceGuards=group.guards
            obj.MembershipConfirmed=group.confirmed;obj.Label=group.name;obj.Visibility=group.visible
            accepted.append((group,obj))
            materials=[]
            for source,sub in group.refs:
                values=list(source.ViewObject.ShapeAppearance)
                if values:materials.append(values[min(int(sub[4:])-1,len(values)-1)])
            if materials:obj.ViewObject.ShapeAppearance=materials
        owner.Document.recompute()
        for group,obj in accepted:
            if obj.SurfaceError:raise ValueError(obj.SurfaceError)
        # Sources remain independently inspectable in History; grouped copies own
        # visible presentation after acceptance, so hidden groups actually disappear.
        for obj in {r[0] for g in groups for r in g.refs}:
            obj.Visibility=False
    for group,obj in accepted:group.obj=obj
    return groups


def sew(shapes, tolerance, solid=False):
    if not math.isfinite(tolerance) or tolerance <= 0:
        raise ValueError('Joining tolerance must be a positive finite length.')
    if not shapes:raise ValueError('The group has no surfaces.')
    shape=Part.makeCompound(shapes);shape.sewShape(tolerance)
    if len(shapes)==1 and not shape.Shells and shape.ShapeType=='Face':shape=Part.makeShell([shape])
    shells=shape.Shells
    if len(shells)!=1 or len(shells[0].Faces)!=len(shapes):
        raise ValueError('The group must form one connected shell without duplicate or omitted faces.')
    shell=shells[0]
    if not shell.isValid():raise ValueError('The sewn shell is invalid or nonmanifold.')
    if solid:
        if not shell.isClosed():raise ValueError('Open edges remain. Repair the group or choose Sewn surface.')
        result=Part.makeSolid(shell)
        if result.Volume<0:result.reverse()
        if not result.isValid() or len(result.Solids)!=1 or result.Volume<=1e-12:
            raise ValueError('The shell does not enclose one valid solid.')
        return result
    return shell


class SewResult:
    def __init__(self,obj):
        obj.addProperty('App::PropertyInteger','SurfaceSewVersion','Sew surfaces').SurfaceSewVersion=1
        obj.addProperty('App::PropertyLinkGlobal','SurfaceGroup','Sew surfaces')
        obj.addProperty('App::PropertyLength','JoiningTolerance','Sew surfaces')
        obj.addProperty('App::PropertyBool','MakeSolid','Sew surfaces')
        obj.addProperty('App::PropertyString','SewError','Sew surfaces');obj.setEditorMode('SewError',1)
        obj.Proxy=self
    def execute(self,obj):
        try:
            group=obj.SurfaceGroup
            if group is None or not is_group(group):raise ValueError('The source group is missing.')
            if group.SurfaceError:raise ValueError(group.SurfaceError)
            if not group.MembershipConfirmed:raise ValueError('Review and confirm the changed group membership.')
            shape=sew(list(group.Shape.Faces),obj.JoiningTolerance.Value,obj.MakeSolid)
            if obj.MakeSolid:
                body=obj.getParentGeoFeatureGroup();owner=group.getParentGeoFeatureGroup()
                shape.Placement=body.getGlobalPlacement().inverse().multiply(owner.getGlobalPlacement()).multiply(shape.Placement)
            obj.Shape=shape;obj.SewError=''
        except Exception as exc:obj.Shape=Part.Shape();obj.SewError=str(exc);raise
    def dumps(self):return None
    def loads(self,state):pass


def create_results(owner, groups, tolerance, solid, metadata=None, feature=None, names=None):
    if not groups:raise ValueError('Select at least one group.')
    for group in groups:
        if not group.obj or not group.confirmed:raise ValueError('Apply and confirm each selected group first.')
        sew(faces(owner,group),tolerance,solid)
    if feature and (len(groups)!=1 or not is_result(feature) or feature.MakeSolid!=solid):
        raise ValueError('Edit one result without changing its surface/solid type. Create a new result for another type.')
    made=[]
    with document.transaction(owner.Document,'Edit sewn result' if feature else 'Sew surface groups'):
        for index,group in enumerate(groups):
            obj=feature
            if obj is None:
                parent=owner.newObject('PartDesign::Body','Body') if solid else owner
                obj=parent.newObject('PartDesign::FeaturePython' if solid else 'Part::FeaturePython','Sew001')
                SewResult(obj);ViewGroup(obj.ViewObject)
                obj.Label=result_names.defaults(owner,['Sew'])[0]
            if names is not None:result_names.assign(obj,names[index])
            obj.SurfaceGroup=group.obj;obj.JoiningTolerance=tolerance;obj.MakeSolid=solid
            quantity_links.apply(obj,metadata or {})
            if 'QuantityPresentationUnits' not in obj.PropertiesList:obj.addProperty('App::PropertyMap','QuantityPresentationUnits','Units')
            obj.QuantityPresentationUnits=metadata or {};made.append(obj)
        owner.Document.recompute()
        for obj in made:
            if obj.SewError or obj.Shape.isNull():raise ValueError(obj.SewError or 'Sewing failed.')
    return made
