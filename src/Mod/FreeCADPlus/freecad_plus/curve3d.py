# SPDX-License-Identifier: LGPL-2.1-or-later
"""Associative component curves. Native interpolation, section and B-spline algebra."""
import copy
import json
import math
import FreeCAD as App
import Part
from . import document, modeling, planes, result_names, quantity_links

METHODS = ('Through Points', 'From Two Sketches', 'Sketch + Depth')
EPS = 1e-7


def defaults():
    return dict(method=METHODS[0], smooth=True, closed=False, parameterization=1.,
                points=[], sketches=[], depths=[], tolerance=.1, branch=0)


def finite(value):
    value = float(value)
    if not math.isfinite(value):raise ValueError('Enter finite coordinates and dimensions.')
    return value


def edge_point(edge, fraction):
    fraction = finite(fraction)
    if not 0 <= fraction <= 1:raise ValueError('Position must be between 0% and 100%.')
    if edge.Orientation == 'Reversed':fraction = 1-fraction
    return edge.valueAt(edge.getParameterByLength(edge.Length*fraction))


def reference_shape(owner, refs, index):
    if index is None or not 0 <= index < len(refs):raise ValueError('A source reference is missing. Pick a replacement.')
    obj, sub = refs[index]
    if obj is None or 'Invalid' in obj.State:raise ValueError('A source is missing or has an invalid result.')
    return planes.shape(owner, (obj, sub))


def point(owner, refs, record):
    kind = record['kind']
    if kind == 'Coordinates':return App.Vector(*[finite(v) for v in record['xyz']])
    shape = reference_shape(owner, refs, record.get('source'))
    if kind == 'Linked vertex' and shape.ShapeType == 'Vertex':return shape.Point
    if kind == 'Point on curve' and shape.ShapeType == 'Edge':return edge_point(shape, record.get('position', .5))
    raise ValueError('Select a vertex for a linked point, or an edge for a point on curve.')


def interpolate(points, closed=False, parameterization=1.):
    if len(points) < (3 if closed else 2):raise ValueError('Add at least %d distinct points.' % (3 if closed else 2))
    if any((a-b).Length <= EPS for i,a in enumerate(points) for b in points[:i]):
        raise ValueError('Curve points must be distinct; remove coincident points.')
    parameters=[0.]
    pairs=list(zip(points,points[1:]))+([(points[-1],points[0])] if closed else [])
    for a,b in pairs:parameters.append(parameters[-1]+(b-a).Length**parameterization)
    curve=Part.BSplineCurve();curve.interpolate(points,PeriodicFlag=closed,Parameters=parameters)
    return curve


def sketch_edge(owner, refs, index):
    shape=reference_shape(owner,refs,index);obj,_=refs[index]
    if not obj.isDerivedFrom('Sketcher::SketchObject'):raise ValueError('Select a curve from a sketch.')
    if shape.ShapeType!='Edge':
        if len(shape.Edges)!=1:raise ValueError('Select one sketch edge; split multi-edge contours into separate curves.')
        shape=shape.Edges[0]
    frame=owner.getGlobalPlacement().inverse().multiply(obj.getGlobalPlacement())
    return shape,frame.Rotation.multVec(App.Vector(0,0,1))


def intersections(owner, refs, cfg):
    if len(cfg['sketches'])!=2:raise ValueError('Select two sketch curves.')
    (a,na),(b,nb)=[sketch_edge(owner,refs,i) for i in cfg['sketches']]
    cross=na.cross(nb).Length
    if cross < 1e-5:raise ValueError('Use sketches on nonparallel planes.')
    extent=max(a.BoundBox.DiagonalLength,b.BoundBox.DiagonalLength,(a.CenterOfMass-b.CenterOfMass).Length,1)*4/cross
    if extent>1e8:raise ValueError('The projection planes are too nearly parallel.')
    surfaces=[]
    for edge,normal in ((a,na),(b,nb)):
        shifted=edge.copy();shifted.translate(-normal*extent);surfaces.append(shifted.extrude(normal*(2*extent)))
    section=surfaces[0].section(surfaces[1])
    if not section.Edges:raise ValueError('The two projected sketch curves do not intersect.')
    wires=[Part.Wire(group) for group in Part.sortEdges(section.Edges)]
    # Stable geometric ordering, independent of kernel enumeration order.
    return sorted(wires,key=lambda w:(w.CenterOfMass.x,w.CenterOfMass.y,w.CenterOfMass.z,w.Length))


def _bspline(edge):
    # toNurbs retains trimmed bounds and rational weights.
    return edge.toNurbs().Edges[0].Curve.copy()


def lifted_curve(edge, normal, stations, smooth):
    """Exact rational B-spline lift B(u)+n*d(u), by Bernstein products.

    Multiplying homogeneous base coordinates by the polynomial depth spline
    preserves the sketch projection, including rational arcs and conics.
    """
    base=_bspline(edge)
    if base.isPeriodic():base.setNotPeriodic()
    if edge.isClosed():raise ValueError('Sketch + Depth currently requires an open sketch curve.')
    stations=sorted(stations,key=lambda s:s[0])
    if len(stations)<2 or abs(stations[0][0])>EPS or abs(stations[-1][0]-1)>EPS:
        raise ValueError('Define depth at both the start (0%) and end (100%).')
    if any(b[0]-a[0]<EPS for a,b in zip(stations,stations[1:])):raise ValueError('Each depth point needs a distinct position.')
    if edge.Orientation=='Reversed':stations=sorted((1-f,d) for f,d in stations)
    params=[base.parameter(edge.valueAt(edge.getParameterByLength(edge.Length*f))) for f,d in stations]
    params[0]=base.FirstParameter;params[-1]=base.LastParameter
    values=[App.Vector(u,d,0) for u,(_,d) in zip(params,stations)]
    depth=Part.BSplineCurve()
    if smooth:depth.interpolate(values,Parameters=params)
    else:depth.buildFromPolesMultsKnots(values,[2]+[1]*(len(values)-2)+[2],params,False,1)
    knots=[]
    for knot in sorted(base.getKnots()+depth.getKnots()):
        if not knots or knot-knots[-1]>1e-10*max(1,abs(base.LastParameter-base.FirstParameter)):knots.append(knot)
    poles=[];weights=[];degree=base.Degree+depth.Degree
    for lo,hi in zip(knots,knots[1:]):
        a=base.copy();a.segment(lo,hi);b=depth.copy();b.segment(lo,hi)
        ap=a.getPoles();aw=a.getWeights();bp=b.getPoles();p=a.Degree;q=b.Degree
        if len(ap)!=p+1 or len(bp)!=q+1:raise ValueError('Unable to split the sketch into polynomial spans.')
        span=[];sw=[]
        for k in range(degree+1):
            value=App.Vector();weight=0.
            for i in range(max(0,k-q),min(p,k)+1):
                j=k-i;factor=math.comb(p,i)*math.comb(q,j)/math.comb(degree,k)*aw[i]
                weight+=factor;value+=(ap[i]+normal*bp[j].y)*factor
            span.append(value/weight);sw.append(weight)
        if weights:
            scale=weights[-1]/sw[0];sw=[w*scale for w in sw];span=span[1:];sw=sw[1:]
        poles.extend(span);weights.extend(sw)
    curve=Part.BSplineCurve();curve.buildFromPolesMultsKnots(poles,[degree+1]+[degree]*(len(knots)-2)+[degree+1],knots,False,degree,weights)
    return curve


def depth_station(owner,refs,edge,normal,row):
    if row['kind']=='Depth value':
        fraction=finite(row['position']);value=finite(row['depth'])
    else:
        shape=reference_shape(owner,refs,row.get('source'))
        if shape.ShapeType!='Vertex':raise ValueError('A linked depth point must be a vertex.')
        p=shape.Point;origin=edge.Vertexes[0].Point;value=(p-origin).dot(normal);projected=p-normal*value
        distance=Part.Vertex(projected).distToShape(edge)[0]
        if distance>EPS:raise ValueError('The linked 3D point does not project onto the base sketch curve.')
        u=edge.Curve.parameter(projected);fraction=edge.Curve.length(edge.FirstParameter,u)/edge.Length
        if edge.Orientation=='Reversed':fraction=1-fraction
    if not 0<=fraction<=1:raise ValueError('Depth positions must be between 0% and 100%.')
    return fraction,value


def depth_curve(owner,refs,cfg):
    if len(cfg['sketches'])!=1:raise ValueError('Select the base sketch curve.')
    edge,normal=sketch_edge(owner,refs,cfg['sketches'][0])
    stations=[depth_station(owner,refs,edge,normal,row) for row in cfg['depths']]
    return lifted_curve(edge,normal,stations,cfg['smooth']).toShape()


def segmented(shape,tolerance):
    """Certified chord bound: a positive-weight B-spline lies in its pole hull."""
    tolerance=finite(tolerance)
    if tolerance<=0:raise ValueError('Deviation tolerance must be positive.')
    points=[];budget=[0]
    def split(curve,lo,hi,level=0):
        budget[0]+=1
        if budget[0]>20000 or level>32:raise ValueError('Tolerance needs too many segments. Increase the tolerance.')
        span=curve.copy();span.segment(lo,hi)
        a,b=span.value(lo),span.value(hi)
        if (a-b).Length>EPS:
            chord=Part.makeLine(a,b)
            if all(Part.Vertex(p).distToShape(chord)[0]<=tolerance for p in span.getPoles()):return [a,b]
        mid=(lo+hi)/2
        return split(curve,lo,mid,level+1)[:-1]+split(curve,mid,hi,level+1)
    edges=list(shape.OrderedEdges) if shape.ShapeType=='Wire' else list(shape.Edges)
    for edge in edges:
        c=_bspline(edge)
        if c.isPeriodic():c.setNotPeriodic()
        nodes=split(c,c.FirstParameter,c.LastParameter)
        if edge.Orientation=='Reversed':nodes.reverse()
        if points and (points[-1]-nodes[0]).Length>EPS:
            if (points[-1]-nodes[-1]).Length<=EPS:nodes.reverse()
            else:raise ValueError('The result contains disconnected branches.')
        points.extend(nodes[1:] if points else nodes)
    return Part.makePolygon(points)


def solve(owner,refs,cfg):
    method=cfg['method']
    if method==METHODS[0]:
        points=[point(owner,refs,p) for p in cfg['points']]
        curve=interpolate(points,cfg['closed'],cfg['parameterization'])
        shape=curve.toShape() if cfg['smooth'] else Part.makePolygon(points+([points[0]] if cfg['closed'] else []))
    elif method==METHODS[1]:
        wires=intersections(owner,refs,cfg);index=cfg['branch']
        if not 0<=index<len(wires):raise ValueError('The selected result branch is no longer available.')
        shape=wires[index]
        if cfg['smooth']:
            for a,b in zip(shape.OrderedEdges,shape.OrderedEdges[1:]):
                ta=a.tangentAt(a.LastParameter);tb=b.tangentAt(b.FirstParameter)
                if abs(ta.dot(tb))<1-1e-6:raise ValueError('The projected curve has a corner. Smooth the sketches or choose Straight segments.')
        else:shape=segmented(shape,cfg['tolerance'])
    elif method==METHODS[2]:
        shape=depth_curve(owner,refs,cfg)
        if not cfg['smooth']:shape=segmented(shape,cfg['tolerance'])
    else:raise ValueError('Choose a 3D Curve method.')
    if shape.isNull() or not shape.isValid() or not shape.Edges:raise ValueError('The inputs did not produce a valid curve.')
    return shape


def is_curve(obj):return getattr(obj,'PlusCurve3DVersion',0)==1


def settings(obj):return quantity_links.recipe(obj,json.loads(obj.CurveSettings))


def references(obj):
    # Individual native links retain their slot when a source is deleted. A
    # LinkSubList alone can compact and silently change recipe index meanings.
    if 'CurveSourceCount' not in obj.PropertiesList:return planes.flatten(obj.CurveSources)
    result=[]
    for i in range(obj.CurveSourceCount):
        value=getattr(obj,'CurveSource'+str(i),None)
        result.append((value[0],value[1][0] if value[1] else '') if value else (None,''))
    return result


class Curve:
    def __init__(self,obj):
        obj.addProperty('App::PropertyInteger','PlusCurve3DVersion','3D Curve').PlusCurve3DVersion=1
        obj.addProperty('App::PropertyInteger','CurveSourceCount','3D Curve');obj.setEditorMode('CurveSourceCount',2)
        obj.addProperty('App::PropertyString','CurveSettings','3D Curve')
        obj.addProperty('App::PropertyString','CurveError','3D Curve')
        for key in ('PlusCurve3DVersion','CurveSettings'):obj.setEditorMode(key,2)
        obj.setEditorMode('CurveError',1);obj.Proxy=self
    def execute(self,obj):
        try:
            obj.Shape=solve(obj.getParentGeoFeatureGroup(),references(obj),settings(obj));obj.CurveError=''
        except Exception as exc:
            obj.Shape=Part.Shape();obj.CurveError=str(exc);raise
    def dumps(self):return None
    def loads(self,state):pass


class ViewCurve:
    def __init__(self,view):view.Proxy=self
    def getIcon(self):return ':/icons/Draft_BSpline.svg'
    def doubleClicked(self,view):
        from . import curve3d_task
        curve3d_task.show(view.Object);return True
    def dumps(self):return None
    def loads(self,state):pass


def save(doc,refs,cfg,feature=None,name=None,metadata=None,paths=None):
    owner,_=modeling._context(doc)
    refs=[planes.canonical(owner,[ref])[0] for ref in refs]
    if feature:
        if not is_curve(feature) or feature not in owner.Group:raise ValueError('Edit a 3D curve owned by this component.')
        if any(obj==feature or obj in feature.InListRecursive for obj,_ in refs):raise ValueError('A curve cannot depend on itself or its downstream geometry.')
    document.require_predecessors(owner,feature,refs)
    solve(owner,refs,cfg)
    name=name or (feature.Label if feature else result_names.defaults(owner,['3D Curve'])[0])
    with document.transaction(owner.Document,'Edit 3D Curve' if feature else 'Create 3D Curve'):
        if feature is None:
            feature=owner.newObject('Part::FeaturePython','Curve3D001');Curve(feature);ViewCurve(feature.ViewObject)
        if 'CurveSourceCount' not in feature.PropertiesList:feature.addProperty('App::PropertyInteger','CurveSourceCount','3D Curve');feature.setEditorMode('CurveSourceCount',2)
        for i,ref in enumerate(refs):
            key='CurveSource'+str(i)
            if key not in feature.PropertiesList:feature.addProperty('App::PropertyLinkSubGlobal',key,'3D Curve');feature.setEditorMode(key,2)
            setattr(feature,key,(ref[0],[ref[1]]))
        for i in range(len(refs),feature.CurveSourceCount):feature.removeProperty('CurveSource'+str(i))
        feature.CurveSourceCount=len(refs);feature.CurveSettings=json.dumps(cfg)
        if 'CurveSources' in feature.PropertiesList:feature.removeProperty('CurveSources')
        values=copy.deepcopy(metadata or {});quantity_links.apply(feature,values,paths=paths or {})
        if 'QuantityPresentationUnits' not in feature.PropertiesList:feature.addProperty('App::PropertyMap','QuantityPresentationUnits','Units');feature.setEditorMode('QuantityPresentationUnits',2)
        feature.QuantityPresentationUnits=values;result_names.assign(feature,name);owner.Document.recompute()
        if feature.CurveError or feature.Shape.isNull():raise ValueError(feature.CurveError or 'Curve creation failed.')
    return feature
