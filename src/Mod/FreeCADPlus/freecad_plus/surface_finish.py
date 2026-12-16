# SPDX-License-Identifier: LGPL-2.1-or-later
"""Associative surface caps and edge blends in component-local coordinates."""
import json
import math
import FreeCAD as App
import Part
from . import document, extrusion, planes, result_names, derived_geometry

CAP='Tangent Cap'
BLEND='Surface Blend'
ORDERS={'G0':0,'G1':1,'G2':3}


def normal(face,p):
    return face.normalAt(*face.Surface.parameter(p))


def connector(a,b,f,g):
    if (b-a).Length<1e-7:
        return None
    def control(x,y,face):
        delta=y-x
        if face is None:return x+delta/3.
        n=normal(face,x)
        return x+(delta-n*n.dot(delta))/3.
    c=Part.BezierCurve()
    c.setPoles([a,control(a,b,f),control(b,a,g),b])
    return c.toShape()


def solve(boundaries, mode, orders, point=None, guides=()):
    """Each boundary stores a component-space carrier and its exact edge number."""
    if not boundaries or mode not in (CAP,BLEND):
        raise ValueError('Select edges on the adjacent skin.')
    rim=[]
    for i,(shape,index) in enumerate(boundaries):
        edge=shape.Edges[index-1]
        adj=[(k,f) for k,f in enumerate(shape.Faces,1) if any(e.isSame(edge) for e in f.Edges)]
        order=ORDERS[orders[0 if mode==CAP else i]]
        if order and len(adj)!=1:
            raise ValueError('Choose a free edge with one adjacent face for G1 or G2.')
        k,f=adj[0] if order else (0,None)
        rim.append((shape,index,k,order,edge,f))
    if mode==BLEND:
        if len(rim)!=2:raise ValueError('Select exactly two open boundary edges.')
        x,y=rim
        a,b=[e[4].discretize(Number=2) for e in rim]
        if (a[0]-b[0]).Length+(a[1]-b[1]).Length>(a[0]-b[1]).Length+(a[1]-b[0]).Length:b.reverse()
        if (a[0]-a[1]).Length<1e-7 or (b[0]-b[1]).Length<1e-7:
            raise ValueError('Split closed edges before blending.')
        rim=[x]
        for i in (1,0):
            line=connector(a[i],b[i],x[5],y[5])
            if line:rim.append((line,1,0,0,line,None))
            if i:rim.append(y)
    edges=[r[4] for r in rim]
    chains=Part.sortEdges(edges)
    if len(chains)!=1 or not Part.Wire(chains[0]).isClosed():
        raise ValueError('Select one continuous, closed boundary. Check for missing edges.')
    # OCC needs a consecutive rim regardless of viewport selection order.
    if mode==CAP and len(rim)>2:
        ordered=[rim.pop(0)]
        junction=ordered[0][4].Vertexes[-1].Point
        while rim:
            pairs=[(item,v.Point) for item in rim for v in item[4].Vertexes]
            matches=[item for item,p in pairs if (p-junction).Length<1e-6]
            if len(matches)!=1:raise ValueError('Check the rim for branches, gaps or duplicate edges.')
            item=matches[0]
            rim.remove(item)
            ordered.append(item)
            junction=max((v.Point for v in item[4].Vertexes),key=lambda p:(p-junction).Length)
        rim=ordered
    with extrusion.kernel_document() as tmp:
        def snapshot(s):
            obj=tmp.addObject('Part::Feature','Constraint')
            obj.Shape=s
            return obj
        fill=tmp.addObject('Surface::Filling','Patch')
        fill.BoundaryEdges=[(snapshot(s),f'Edge{i}') for s,i,*_ in rim]
        fill.BoundaryFaces=[f'Face{k}' if k else '' for _,_,k,*_ in rim]
        fill.BoundaryOrder=[r[3] for r in rim]
        if point is not None:fill.Points=[(snapshot(Part.Vertex(point)),'Vertex1')]
        if guides:
            fill.UnboundEdges=[(snapshot(e),'Edge1') for g in guides for e in g.Edges]
            fill.UnboundFaces=['']*len(fill.UnboundEdges)
            fill.UnboundOrder=[0]*len(fill.UnboundEdges)
        tmp.recompute()
        if fill.Shape.isNull() or 'Invalid' in fill.State or not fill.Shape.isValid():
            raise ValueError('Surface solver failed. Check the guides or reduce the continuity.')
        result=fill.Shape.copy()
    if len(result.Faces)!=1 or result.Area<1e-8:
        raise ValueError('The surface collapsed. Increase the gap between edges.')
    face=result.Faces[0]
    worst=0.
    for *_,edge,support in rim:
        if support is None:continue
        for p in edge.discretize(Number=17)[1:-1]:
            worst=max(worst,math.degrees(math.acos(min(1.,abs(normal(face,p).dot(normal(support,p)))))))
    if worst>1.:
        raise ValueError(f'Tangency mismatch of {worst:.2f}Â°. Adjust the boundaries or guides.')
    if point is not None:
        if Part.Vertex(point).distToShape(face)[0]>.01:
            raise ValueError('The surface missed the selected point. Adjust the supporting curves.')
        axis=point-Part.Wire(chains[0]).CenterOfMass
        if axis.Length>1e-5:
            axis.normalize()
            excess=max((p-point).dot(axis) for p in face.tessellate(.05)[0])
            if excess>max(.05,edges[0].Length*.001):
                raise ValueError(f'Possible dimple. The cap extends {excess:.2f} mm beyond the tip along the rim axis.')
    return result


def evaluate(owner,refs,settings,feature=None):
    bounds=[]
    tip=None
    guides=[]
    mode=settings['mode']
    document.require_predecessors(owner,feature,refs)
    for obj,sub in refs:
        item=planes.shape(owner,(obj,sub))
        if item.ShapeType=='Vertex':
            if tip is not None or mode!=CAP:raise ValueError('Only a cap accepts one tip vertex.')
            tip=item.Point
        elif item.ShapeType=='Edge' and obj.Shape.Faces and (mode==CAP or len(bounds)<2):
            name=Part.splitSubname(sub)[2]
            if not name.startswith('Edge'):raise ValueError('Select a boundary edge on the surface.')
            bounds.append((planes.shape(owner,(obj,'')),int(name[4:])))
        elif item.Edges and not item.Faces:guides.append(item)
        else:raise ValueError('Select free edges, a cap point or separate guide curves.')
    if mode==BLEND and len(bounds)!=2:raise ValueError('Choose one edge on each surface.')
    return solve(bounds,mode,settings['orders'],tip,guides)


class Patch:
    def execute(self,obj):
        try:
            obj.Shape=evaluate(derived_geometry.owner(obj),planes.flatten(obj.PatchSources),
                               json.loads(obj.PatchSettings),obj)
            obj.PatchError=''
        except Exception as e:
            obj.Shape=Part.Shape()
            obj.PatchError=str(e)
            raise
    def dumps(self):return None
    def loads(self,_):pass


class View:
    def getIcon(self):return ':/icons/Surface_Filling.svg'
    def doubleClicked(self,view):
        from . import engineering_task
        engineering_task.show(json.loads(view.Object.PatchSettings)['mode'],view.Object)
        return True
    def dumps(self):return None
    def loads(self,_):pass


def save(owner,refs,settings,name,feature=None):
    evaluate(owner,refs,settings,feature)
    with document.transaction(owner.Document,settings['mode']):
        if feature is None:
            feature=owner.newObject('Part::FeaturePython','SurfacePatch')
            feature.addProperty('App::PropertyLinkSubListGlobal','PatchSources','Surface')
            feature.addProperty('App::PropertyString','PatchSettings','Surface')
            feature.addProperty('App::PropertyString','PatchError','Surface')
            for k in ('PatchSources','PatchSettings','PatchError'):feature.setEditorMode(k,1)
            feature.Proxy=Patch()
            feature.ViewObject.Proxy=View()
        feature.PatchSources=planes.links(refs)
        feature.PatchSettings=json.dumps(settings)
        result_names.assign(feature,name)
        feature.touch()
        owner.Document.recompute()
        if feature.PatchError or feature.Shape.isNull():
            raise ValueError(feature.PatchError or 'Surface update failed.')
    return feature
