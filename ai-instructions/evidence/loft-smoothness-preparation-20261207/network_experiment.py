# SPDX-License-Identifier: LGPL-2.1-or-later
"""Offline feasibility prototype only. Not imported/installed by FreeCAD Plus.

Prepared, consistently parameterized networks only. A homogeneous Gordon sum
interpolates all curves when their homogeneous intersection values agree.
Positive surface weights and regularity are independent acceptance conditions.
"""
import ast
import math
from pathlib import Path
import FreeCAD as App
import Part
import numpy as np

POSITION_TOL=1e-7


class IncompatibleNetwork(ValueError):
    pass


def normalized(curve):
    result=curve.copy()
    if result.isPeriodic():raise IncompatibleNetwork('Periodic input requires explicit seam preparation.')
    a,b=result.FirstParameter,result.LastParameter
    result.setKnots([(k-a)/(b-a) for k in result.getKnots()])
    return result


def scalar_curve(curve, values):
    result=Part.BSplineCurve()
    result.buildFromPolesMultsKnots([App.Vector(v,0,0) for v in values],curve.getMultiplicities(),curve.getKnots(),False,curve.Degree)
    return result


def homogeneous_value(curve,t):
    weight=scalar_curve(curve,curve.getWeights()).value(t).x
    return np.array([*tuple(curve.value(t)*weight),weight])


def homogeneous_poles(curve):
    return np.array([[p.x*w,p.y*w,p.z*w,w] for p,w in zip(curve.getPoles(),curve.getWeights())])


def cardinal_basis(nodes):
    result=[]
    for i in range(len(nodes)):
        c=Part.BSplineCurve()
        # Distinct X coordinates avoid degenerate repeated interpolation points.
        c.interpolate(Points=[App.Vector(t,float(j==i),0) for j,t in enumerate(nodes)],Parameters=nodes)
        result.append(scalar_curve(c,[p.y for p in c.getPoles()]))
    return result


def harmonized(curves):
    curves=[normalized(c) for c in curves];degree=max(c.Degree for c in curves)
    for c in curves:c.increaseDegree(degree)
    knots=[]
    for k in sorted(k for c in curves for k in c.getKnots()):
        if not knots or k-knots[-1]>1e-12:knots.append(k)
    mults=[max(m for c in curves for q,m in zip(c.getKnots(),c.getMultiplicities()) if abs(q-k)<1e-12) for k in knots]
    for c in curves:c.insertKnots(knots,mults,1e-12,False)
    if len({c.NbPoles for c in curves})!=1:raise IncompatibleNetwork('Knot alignment failed.')
    return curves


def minimum_continuity(curve):
    return min([curve.Degree-m for m in curve.getMultiplicities()[1:-1]] or [curve.Degree])


def build(profiles,guides,u_nodes,v_nodes):
    if len(profiles)!=len(v_nodes) or len(guides)!=len(u_nodes) or min(len(profiles),len(guides))<2:
        raise IncompatibleNetwork('Two complete curve families are required.')
    for nodes in (u_nodes,v_nodes):
        if abs(nodes[0])>1e-12 or abs(nodes[-1]-1)>1e-12 or any(b-a<1e-8 for a,b in zip(nodes,nodes[1:])):
            raise IncompatibleNetwork('Use strictly ordered normalized intersection parameters.')
    profiles=[normalized(c) for c in profiles];guides=[normalized(c) for c in guides]
    if any(minimum_continuity(c)<1 for c in profiles+guides):
        raise IncompatibleNetwork('C0 input needs a declared crease or a separately verified smoothing step.')
    h=np.empty((len(profiles),len(guides),4))
    for i,p in enumerate(profiles):
        for j,g in enumerate(guides):
            if (p.value(u_nodes[j])-g.value(v_nodes[i])).Length>POSITION_TOL:
                raise IncompatibleNetwork('Intersection parameters are not compatible; reparameterization is required.')
            a=homogeneous_value(p,u_nodes[j]);b=homogeneous_value(g,v_nodes[i])
            if np.linalg.norm(a-b)>POSITION_TOL:
                raise IncompatibleNetwork('Rational homogeneous weights are incompatible at a crossing.')
            h[i,j]=a
    uc=harmonized(profiles+cardinal_basis(u_nodes));vc=harmonized(guides+cardinal_basis(v_nodes))
    p=np.array([homogeneous_poles(c) for c in uc[:len(profiles)]])
    g=np.array([homogeneous_poles(c) for c in vc[:len(guides)]])
    ub=np.array([[v.x for v in c.getPoles()] for c in uc[len(profiles):]])
    vb=np.array([[v.x for v in c.getPoles()] for c in vc[len(guides):]])
    poles=np.einsum('iuk,iv->uvk',p,vb)+np.einsum('jvk,ju->uvk',g,ub)-np.einsum('ijk,ju,iv->uvk',h,ub,vb)
    weights=poles[:,:,3]
    if np.min(weights)<=1e-10:raise IncompatibleNetwork('Nonpositive rational surface weights.')
    xyz=poles[:,:,:3]/weights[:,:,None]
    surface=Part.BSplineSurface()
    surface.buildFromPolesMultsKnots([[App.Vector(*p) for p in row] for row in xyz],
        uc[0].getMultiplicities(),vc[0].getMultiplicities(),uc[0].getKnots(),vc[0].getKnots(),False,False,
        uc[0].Degree,vc[0].Degree,weights.tolist())
    if min(minimum_continuity(c) for c in uc+vc)<1:raise IncompatibleNetwork('The aligned surface basis is not C1.')
    return surface


def interpolate(points,parameters):
    result=Part.BSplineCurve();result.interpolate(Points=[App.Vector(*p) for p in points],Parameters=parameters)
    return result


def polynomial_network(u_nodes=(0.,.5,1.),v_nodes=(0.,.5,1.)):
    def point(u,v):
        return (20*u,20*v,35*u*(1-u)*(v-.2)*(v-.8)+24*v*(1-v)*(u-.15)*(u-.65))
    samples=sorted(set([0.,.25,.5,.75,1.]+list(u_nodes)+list(v_nodes)))
    profiles=[interpolate([point(t,v) for t in samples],samples) for v in v_nodes]
    guides=[interpolate([point(u,t) for t in samples],samples) for u in u_nodes]
    return profiles,guides,list(u_nodes),list(v_nodes)


def boundary_error(surface,profiles,guides,u_nodes,v_nodes):
    errors=[]
    for p,v in zip(profiles,v_nodes):
        errors.extend((surface.value(float(t),v)-p.value(float(t))).Length for t in np.linspace(0,1,101))
    for g,u in zip(guides,u_nodes):
        errors.extend((surface.value(u,float(t))-g.value(float(t))).Length for t in np.linspace(0,1,101))
    return max(errors)


def angle(a,b):
    # Unoriented tangent-plane comparison; atan2 is stable near zero.
    a=a.normalize();b=b.normalize()
    return math.degrees(math.atan2(a.cross(b).Length,abs(a.dot(b))))


def split_seam_angles(surface,u_nodes,v_nodes):
    result=[]
    for axis,nodes in enumerate((u_nodes,v_nodes)):
        for k in nodes[1:-1]:
            a=surface.copy();b=surface.copy()
            if axis==0:a.segment(0,k,0,1);b.segment(k,1,0,1)
            else:a.segment(0,1,0,k);b.segment(0,1,k,1)
            for t in np.linspace(.01,.99,51):
                uv=(k,float(t)) if axis==0 else (float(t),k)
                result.append(angle(a.normal(*uv),b.normal(*uv)))
    return max(result or [0.])


def sampled_min_jacobian(surface):
    # A regularity screen, not a proof for every point of the parameter domain.
    minimum=float('inf')
    for u in np.linspace(0,1,25):
        for v in np.linspace(0,1,25):
            du=surface.getDN(float(u),float(v),1,0);dv=surface.getDN(float(u),float(v),0,1)
            minimum=min(minimum,du.cross(dv).Length)
    return minimum


def baseline_functions(source):
    """Load only pinned pure geometry definitions; no app/task/module startup."""
    names={'normalized','compatible','greville','corners','coons'}
    tree=ast.parse(Path(source).read_text(encoding='utf-8'))
    nodes=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in names]
    if len(nodes)!=len(names):raise RuntimeError('Pinned baseline functions changed.')
    namespace={'App':App,'Part':Part,'math':math,'TOL':POSITION_TOL,'GuideError':IncompatibleNetwork}
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(source),'exec'),namespace)
    return namespace


def baseline_grid(profiles,guides,u_nodes,v_nodes,source):
    baseline=baseline_functions(source);cells={}
    def segment(c,a,b):
        c=c.copy();c.segment(a,b);return baseline['normalized'](c)
    for i in range(len(v_nodes)-1):
        for j in range(len(u_nodes)-1):
            faces=baseline['coons'](segment(profiles[i],u_nodes[j],u_nodes[j+1]),segment(profiles[i+1],u_nodes[j],u_nodes[j+1]),
                segment(guides[j],v_nodes[i],v_nodes[i+1]),segment(guides[j+1],v_nodes[i],v_nodes[i+1]))
            if len(faces)!=1:raise RuntimeError('This baseline comparison fixture needs one face per cell.')
            cells[i,j]=faces[0].Surface
    angles=[]
    for (i,j),s in cells.items():
        if (i+1,j) in cells:angles.extend(angle(s.normal(float(t),1),cells[i+1,j].normal(float(t),0)) for t in np.linspace(.01,.99,51))
        if (i,j+1) in cells:angles.extend(angle(s.normal(1,float(t)),cells[i,j+1].normal(0,float(t))) for t in np.linspace(.01,.99,51))
    return cells,max(angles or [0.])
