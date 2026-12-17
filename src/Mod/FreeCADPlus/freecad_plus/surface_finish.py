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


def tip_constraints(wire,point,fullness,yaw,pitch):
    if not (50<=fullness<=150 and abs(yaw)<=30 and abs(pitch)<=30):
        raise ValueError('Use 50–150% fullness and tilt within 30°.')
    if point is None:
        if (fullness,yaw,pitch)!=(100,0,0):raise ValueError('Select a tip vertex before changing the nose.')
        return [],None
    axis=point-wire.CenterOfMass
    if (fullness,yaw,pitch)==(100,0,0):return [point],axis
    if axis.Length<1e-5:raise ValueError('Move the tip away from the rim center.')
    depth=axis.Length
    axis.normalize()
    # Horizontal is perpendicular to local Z and the rim-to-tip axis.
    up=App.Vector(0,0,1) if abs(axis.z)<.99 else App.Vector(0,1,0)
    right=up.cross(axis).normalize()
    up=axis.cross(right)
    direction=(axis+right*math.tan(math.radians(yaw))+up*math.tan(math.radians(pitch))).normalize()
    right=up.cross(direction).normalize()
    up=direction.cross(right)
    radius=min(wire.distToShape(Part.Vertex(point))[0],wire.Length/(2*math.pi))
    if radius<1e-5:raise ValueError('Choose a tip clear of the rim.')
    points=[point]
    # Two interior rings control tangent and crown independently of the rim.
    for r,count in ((.045,4),(.27,8)):
        center=point-direction*(depth*r*r*.48*100/fullness)
        for i in range(count):
            angle=2*math.pi*i/count
            points.append(center+(right*math.cos(angle)+up*math.sin(angle))*(r*radius))
    return points,direction


def setback(shape,index,extent):
    if extent==0:return shape,index
    if not math.isfinite(extent) or extent<0 or len(shape.Faces)!=1 or shape.Solids:
        raise ValueError('Setbacks require a positive distance and a single support face per side.')
    face=shape.Faces[0]
    edge=shape.Edges[index-1]
    surface=face.Surface
    bounds=list(face.ParameterRange)
    uv=[surface.parameter(p) for p in edge.discretize(Number=9)]
    for i,start in enumerate(bounds):
        axis=i//2
        end=bounds[i^1]
        if all(abs(p[axis]-start)<=1e-7*abs(end-start) for p in uv):break
    else:raise ValueError('Select a support boundary along a constant U or V parameter for trimming.')
    # Solve the setback as length on the mid-section, not UV units.
    section=(surface.uIso if axis else surface.vIso)(uv[4][1-axis])
    def length(t):
        return section.toShape(min(start,t),max(start,t)).Length
    if length(end)<=extent+1e-6:raise ValueError('Setback consumes the support. Reduce the transition extent.')
    lo,hi=start,end
    for _ in range(36):
        mid=(lo+hi)*.5
        if length(mid)<extent:lo=mid
        else:hi=mid
    bounds[i]=mid
    cut=face.common(surface.toShape(*bounds))
    if len(cut.Faces)!=1:raise ValueError('Trimming would disconnect the support.')
    kept=cut.Faces[0]
    found=[n for n,e in enumerate(kept.Edges,1) if all(
        abs(surface.parameter(p)[axis]-mid)<1e-6*abs(end-start) for p in e.discretize(Number=7))]
    if len(found)!=1:raise ValueError('Setback crosses a hole or a split edge. Reduce the extent.')
    return kept,found[0]


def joined_sheet(shapes):
    if any(s.Solids or not s.Faces for s in shapes):
        raise ValueError('Joining requires two sheets with free boundaries.')
    sewn=Part.makeCompound([s.copy() for s in shapes])
    sewn.sewShape()
    if (len(sewn.Shells)!=1 or not sewn.isValid() or
            len(sewn.Shells[0].Faces)!=sum(len(s.Faces) for s in shapes)):
        raise ValueError('The supports and blend did not form one valid shell. Adjust the extents.')
    return sewn.Shells[0]


def quality(face,rim):
    # Sample trimmed face and seams, avoiding unsupported UV corners.
    worst=gap=peak=0.
    for _,_,_,order,edge,support in rim:
        if support is None:continue
        for p in edge.discretize(Number=33)[1:-1]:
            uv=face.Surface.parameter(p)
            other=support.Surface.parameter(p)
            dot=face.normalAt(*uv).dot(support.normalAt(*other))
            worst=max(worst,math.degrees(math.acos(min(1.,abs(dot)))))
            if order==ORDERS['G2']:
                a=sorted(abs(k) for k in face.curvatureAt(*uv))
                b=sorted(abs(k) for k in support.curvatureAt(*other))
                gap=max(gap,*(abs(x-y) for x,y in zip(a,b)))
    if worst>1.:
        raise ValueError(f'Tangency mismatch of {worst:.2f}°. Adjust the boundaries or guides.')
    # Sample the trimmed UV domain, refining sharp turns. UV sampling avoids
    # thousands of expensive inverse projections on high degree surfaces.
    u0,u1,v0,v1=face.ParameterRange
    def inspect_uv(uv):
        nonlocal peak
        k=max(abs(x) for x in face.curvatureAt(*uv))
        if not math.isfinite(k):raise ValueError('Undefined curvature. Check for a pinched surface.')
        peak=max(peak,k)
        return face.normalAt(*uv)
    def interval(a,b,na,nb,depth):
        if na.dot(nb)>.7:return
        if not depth:
            if na.dot(nb)<0:raise ValueError('Possible fold. Surface normals reverse over a short distance.')
            return
        mid=((a[0]+b[0])/2,(a[1]+b[1])/2)
        if not face.isPartOfDomain(*mid):return
        nm=inspect_uv(mid)
        interval(a,mid,na,nm,depth-1)
        interval(mid,b,nm,nb,depth-1)
    grid={}
    for i in range(33):
        for j in range(33):
            uv=(u0+(u1-u0)*i/32,v0+(v1-v0)*j/32)
            if not face.isPartOfDomain(*uv):continue
            n=inspect_uv(uv)
            for key in ((i-1,j),(i,j-1)):
                if key in grid:
                    p,pn=grid[key]
                    interval(p,uv,pn,n,4)
            grid[i,j]=(uv,n)
    if not grid:raise ValueError('Cannot evaluate the patch curvature.')
    return dict(tangency=worst,curvature=peak,gap=gap)


def planar_transition(a,b,x,y,orders):
    # A quintic between parallel straight edges can match both planes
    # exactly, including zero normal curvature at both ends.
    if orders!=['G2','G2'] or not all(isinstance(r[5].Surface,Part.Plane)
            and isinstance(r[4].Curve,Part.Line) for r in (x,y)):return None
    if ((b[1]-b[0])-(a[1]-a[0])).Length>1e-7:return None
    n=normal(x[5],a[0])
    if abs(n.dot(normal(y[5],b[0])))<1-1e-10:return None
    height=n*n.dot(b[0]-a[0])
    span=b[0]-a[0]-height
    if span.cross(a[1]-a[0]).Length<1e-8:return None
    surface=Part.BezierSurface()
    surface.increase(5,1)
    for i in range(6):
        for j in range(2):
            surface.setPole(i+1,j+1,a[j]+span*(i/5)+(height if i>=3 else App.Vector()))
    return surface.toShape()


def solve(boundaries, mode, orders, point=None, guides=(), *, fullness=100, yaw=0, pitch=0,
          extents=(0,0), join=False, report=None):
    """Each boundary stores a component-space carrier and its exact edge number."""
    if not boundaries or mode not in (CAP,BLEND):
        raise ValueError('Select edges on the adjacent skin.')
    if mode==BLEND:
        if len(boundaries)!=2 or len(extents)!=2:raise ValueError('Choose two boundary edges.')
        boundaries=[setback(s,i,d) for (s,i),d in zip(boundaries,extents)]
    rim=[]
    for i,(shape,index) in enumerate(boundaries):
        edge=shape.Edges[index-1]
        adj=[(k,f) for k,f in enumerate(shape.Faces,1) if any(e.isSame(edge) for e in f.Edges)]
        order=ORDERS[orders[0 if mode==CAP else i]]
        if order and len(adj)!=1:
            raise ValueError('Choose a free edge with one adjacent face for G1 or G2.')
        k,f=adj[0] if order else (0,None)
        rim.append((shape,index,k,order,edge,f))
    result=None
    if mode==BLEND:
        if len(rim)!=2:raise ValueError('Select exactly two open boundary edges.')
        x,y=rim
        a,b=[e[4].discretize(Number=2) for e in rim]
        if (a[0]-b[0]).Length+(a[1]-b[1]).Length>(a[0]-b[1]).Length+(a[1]-b[0]).Length:b.reverse()
        if (a[0]-a[1]).Length<1e-7 or (b[0]-b[1]).Length<1e-7:
            raise ValueError('Split closed edges before blending.')
        if not guides:result=planar_transition(a,b,x,y,orders)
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
    points,axis=tip_constraints(Part.Wire(chains[0]),point,fullness,yaw,pitch)
    if result is None:
        with extrusion.kernel_document() as tmp:
            def snapshot(s):
                obj=tmp.addObject('Part::Feature','Constraint')
                obj.Shape=s
                return obj
            fill=tmp.addObject('Surface::Filling','Patch')
            if len(points)>1:
                fill.MaximumSegments=20
                fill.MaximumDegree=10
                fill.PointsOnCurve=25
                fill.TolCurvature=.01
            fill.BoundaryEdges=[(snapshot(s),f'Edge{i}') for s,i,*_ in rim]
            fill.BoundaryFaces=[f'Face{k}' if k else '' for _,_,k,*_ in rim]
            fill.BoundaryOrder=[r[3] for r in rim]
            if points:fill.Points=[(snapshot(Part.Vertex(p)),'Vertex1') for p in points]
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
    if point is not None:
        if Part.Vertex(point).distToShape(face)[0]>.01:
            raise ValueError('The surface missed the selected point. Adjust the supporting curves.')
        if axis.Length>1e-5:
            axis.normalize()
            excess=max((p-point).dot(axis) for p in face.tessellate(.05)[0])
            if excess>max(.05,edges[0].Length*.001):
                raise ValueError(f'Possible dimple. The cap extends {excess:.2f} mm beyond the tip along the rim axis.')
    metrics=quality(face,rim)
    if report is not None:report.update(metrics)
    if mode==BLEND and join:return joined_sheet([boundaries[0][0],result,boundaries[1][0]])
    return result


def evaluate(owner,refs,settings,feature=None,report=None):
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
    options={k:settings[k] for k in ('fullness','yaw','pitch','extents','join') if k in settings}
    return solve(bounds,mode,settings['orders'],tip,guides,report=report,**options)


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


def joined_sources(feature):
    if not getattr(feature,'PatchSettings','') or not json.loads(feature.PatchSettings).get('join'):return set()
    return {obj for obj,sub in planes.flatten(feature.PatchSources) if obj.Shape.Faces}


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
        previous=joined_sources(feature)
        feature.PatchSources=planes.links(refs)
        feature.PatchSettings=json.dumps(settings)
        result_names.assign(feature,name)
        feature.touch()
        owner.Document.recompute()
        if feature.PatchError or feature.Shape.isNull():
            raise ValueError(feature.PatchError or 'Surface update failed.')
        consumed=joined_sources(feature)
        for support in previous-consumed:support.Visibility=True
        for support in consumed:support.Visibility=False
    return feature
