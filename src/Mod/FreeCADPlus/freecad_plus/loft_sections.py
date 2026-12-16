# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shape-preserving interpolation of aligned, thin, single-loop sections."""
import FreeCAD as App
import Part
from . import loft_guides


def slopes(x, y):
    # Monotone cubic Hermite interpolation. The harmonic mean limits
    # overshoot near an abrupt change of taper and flattens local extrema.
    h = [b-a for a,b in zip(x, x[1:])]
    sec = [(b-a)/d for a,b,d in zip(y,y[1:],h)]
    out = [sec[0]]
    for a,b,u,v in zip(sec,sec[1:],h,h[1:]):
        out.append(0. if a*b<=0 else 3*(u+v)/((2*v+u)/a+(v+2*u)/b))
    return out+[sec[-1]]


def build(sections, values):
    if values['ruled'] or values['closed'] or len(sections)<3:
        return
    if any(len(s)!=1 or len(s[0].Edges)!=1 or not s[0].isClosed() for s in sections):
        return
    wires=[s[0] for s in sections]
    if not all(isinstance(w.Edges[0].Curve,Part.BSplineCurve) for w in wires):
        return
    samples = [w.discretize(Number=129) for w in wires]
    def limits(pts,k):
        a=[p[k] for p in pts]
        return min(a),max(a)
    def dims(pts):
        return [hi-lo for lo,hi in (limits(pts,k) for k in range(3))]
    normal,thin,chord = sorted(range(3),key=dims(samples[0]).__getitem__)
    if any(dims(pts)[normal]>1e-6 or dims(pts)[chord]<4*dims(pts)[thin] for pts in samples):
        return
    stations = [pts[0][normal] for pts in samples]
    if stations[-1]<stations[0]:
        stations.reverse()
        samples.reverse()
        wires.reverse()
    if any(b-a<1e-6 for a,b in zip(stations,stations[1:])):
        raise ValueError('Loft stations must progress in span order. Check for swapped or coincident profiles.')
    curves=[loft_guides.Chain(w,'Loft section').curves[0] for w in wires]
    if any(c.isRational() for c in curves):
        return
    # Honor the authored seam. A reversed wire is harmless if the seam is shared.
    def orientation(pts):
        return sum(p[thin]*q[chord]-q[thin]*p[chord] for p,q in zip(pts,pts[1:]))
    start=None
    for pts,c in zip(samples,curves):
        lo,hi=limits(pts,chord)
        seam=(c.value(0.)[chord]-lo)/(hi-lo)
        if start is None: start=seam
        if abs(seam-start)>.1:
            raise ValueError('Loft seams differ. Start every section on the same leading or trailing edge.')
        if orientation(pts)*orientation(samples[0]) < 0:
            c.reverse()
    degree=max(c.Degree for c in curves)
    for c in curves:c.increaseDegree(degree)
    knots = sorted({k for c in curves for k in c.getKnots()})
    merged = []
    for k in knots:
        if not merged or k-merged[-1]>1e-11:merged.append(k)
    if len(merged)>2048:
        raise ValueError('Too many distinct airfoil knots. Simplify the profiles or split the loft.')
    mults=[max(m for c in curves for t,m in zip(c.getKnots(),c.getMultiplicities()) if abs(t-k)<1.1e-11)
           for k in merged]
    for c in curves:c.insertKnots(merged,mults,1e-11,False)
    if any(c.NbPoles!=curves[0].NbPoles for c in curves):
        raise ValueError('Incompatible airfoil knots. Check section parameterization.')
    net=[]
    for column in zip(*(c.getPoles() for c in curves)):
        tangent = list(map(lambda v:App.Vector(*v),zip(*(slopes(stations,a) for a in zip(*column)))))
        row = [column[0]]
        for i,(a,b) in enumerate(zip(column,column[1:])):
            d=(stations[i+1]-stations[i])/3.
            row.extend([a+tangent[i]*d,b-tangent[i+1]*d,b])
        net.append(row)
    # Keep the two one-sided derivatives parallel at a smooth closed seam.
    for j in range(len(net[0])):
        u=net[1][j]-net[0][j]
        v=net[-1][j]-net[-2][j]
        if j%3 and u.Length>1e-9 and v.Length>1e-9 and u.dot(v)>0:
            direction=(u/u.Length+v/v.Length).normalize()
            net[1][j]=net[0][j]+direction*u.Length
            net[-2][j]=net[-1][j]-direction*v.Length
    surface=Part.BSplineSurface()
    surface.buildFromPolesMultsKnots(net,mults,[4]+[3]*(len(stations)-2)+[4],
                                    merged,stations,False,False,degree,3)
    for i,(a,b) in enumerate(zip(stations,stations[1:])):
        for f in (.25,.5,.75):
            line=surface.vIso(a+(b-a)*f).toShape()
            span=dims(line.discretize(Number=81))[chord]
            widths=[dims(p)[chord] for p in samples[i:i+2]]
            if not min(widths)*.92<=span<=max(widths)*1.08:
                raise ValueError(f'Loft distortion between sections {i+1} and {i+2}. Check taper and seam alignment.')
    sheet=surface.toShape()
    if values['output']=='Sheet':
        return sheet
    shell=Part.makeShell([sheet,Part.Face(wires[0]),Part.Face(wires[-1])])
    shape=Part.makeSolid(shell)
    if shape.Volume<0:shape.reverse()
    if not shape.isValid() or not shape.isClosed() or shape.Volume<=1e-8:
        raise ValueError('Invalid airfoil loft. Check profile intersections and matching seam positions.')
    return shape
