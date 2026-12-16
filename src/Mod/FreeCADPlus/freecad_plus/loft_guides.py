# SPDX-License-Identifier: LGPL-2.1-or-later
"""Exact rational Coons cells for bounded, positional-continuity Loft networks.

No curve fitting: degree elevation, knot insertion and concatenation preserve the
input curves. Every selected profile and guide is a patch boundary. This is a
C0 network; tangent/curvature continuity between cells is not prescribed.
"""
import math
import FreeCAD as App
import Part
from . import planes

KEY = 'guide:'
TOL = 1e-7


class GuideError(ValueError):
    pass


def references(links):
    return [links[key] for key in sorted((k for k in links if k.startswith(KEY)),
                                        key=lambda k: int(k[len(KEY):]))]


def replace(links, refs):
    for key in list(links):
        if key.startswith(KEY):del links[key]
    links.update({KEY+str(i):ref for i,ref in enumerate(refs)})


def stored_links(feature):
    result = {}
    for i in range(getattr(feature, 'LoftGuideCount', 0)):
        value = getattr(feature, 'LoftGuide'+str(i), None)
        result[KEY+str(i)] = (value[0], value[1][0] if value[1] else '') if value else (None, '')
    return result


def store_links(feature, links):
    if 'LoftGuideCount' not in feature.PropertiesList:
        feature.addProperty('App::PropertyInteger', 'LoftGuideCount', 'Loft')
        feature.setEditorMode('LoftGuideCount', 2)
    refs = references(links)
    for i,ref in enumerate(refs):
        key = 'LoftGuide'+str(i)
        if key not in feature.PropertiesList:
            feature.addProperty('App::PropertyLinkSubGlobal', key, 'Loft');feature.setEditorMode(key, 2)
        setattr(feature, key, (ref[0], [ref[1]]))
    for i in range(len(refs), feature.LoftGuideCount):feature.removeProperty('LoftGuide'+str(i))
    feature.LoftGuideCount = len(refs)


def normalized(curve):
    curve = curve.copy()
    a,b = curve.FirstParameter,curve.LastParameter
    curve.setKnots([(k-a)/(b-a) for k in curve.getKnots()])
    return curve


def unit_ends(curve):
    """Normalize endpoint homogeneous weights without fitting the rational curve.

    Multiply its homogeneous polynomial by a positive linear scalar. Bernstein
    products give exact coefficients; geometry and parameterization are retained.
    """
    c=normalized(curve)
    if not c.isRational():return c
    start,end=c.getWeights()[0],c.getWeights()[-1]
    knots=c.getKnots();degree=c.Degree+1;poles=[];weights=[]
    for index,bezier in enumerate(c.toBezier()):
        p=bezier.getPoles();w=bezier.getWeights()
        a,b=knots[index:index+2]
        l0=(1-a)/start+a/end;l1=(1-b)/start+b/end
        row=[];rw=[]
        for i in range(degree+1):
            h=App.Vector();weight=0.
            if i<degree:
                factor=(1-i/degree)*l0*w[i];h+=p[i]*factor;weight+=factor
            if i>0:
                factor=i/degree*l1*w[i-1];h+=p[i-1]*factor;weight+=factor
            row.append(h/weight);rw.append(weight)
        poles.extend(row if not index else row[1:]);weights.extend(rw if not index else rw[1:])
    result=Part.BSplineCurve()
    result.buildFromPolesMultsKnots(poles,[degree+1]+[degree]*(len(knots)-2)+[degree+1],knots,False,degree,weights)
    return result


def concatenate(curves):
    """Exact C0 concatenation, without native approximate wire conversion."""
    curves=[unit_ends(c) for c in curves]
    degree = max(c.Degree for c in curves)
    poles=[];knots=[];mults=[];weights=[]
    for i,c in enumerate(curves):
        c.increaseDegree(degree)
        cp=c.getPoles();ck=[i+k for k in c.getKnots()];cm=c.getMultiplicities()
        if i:
            if (poles[-1]-cp[0]).Length>TOL:raise GuideError('The selected curve chain is disconnected.')
            poles.extend(cp[1:]);weights.extend(c.getWeights()[1:]);mults[-1]=degree;knots.extend(ck[1:]);mults.extend(cm[1:])
        else:poles.extend(cp);weights.extend(c.getWeights());knots.extend(ck);mults.extend(cm)
    c=Part.BSplineCurve();c.buildFromPolesMultsKnots(poles,mults,knots,False,degree,weights)
    return normalized(c)


class Chain:
    def __init__(self, shape, label):
        if shape.isNull() or shape.Faces or not shape.Edges:
            raise GuideError(label+': select a curve, not a face or solid.')
        groups=Part.sortEdges(shape.Edges)
        if len(groups)!=1:raise GuideError(label+': select one connected, non-branching curve chain.')
        wire=Part.Wire(groups[0])
        if not wire.isValid():raise GuideError(label+': the curve chain is invalid.')
        nodes=[];degrees=[]
        for edge in wire.Edges:
            for vertex in (edge.firstVertex(),edge.lastVertex()):
                index=next((i for i,p in enumerate(nodes) if (p-vertex.Point).Length<TOL),None)
                if index is None:nodes.append(vertex.Point);degrees.append(1)
                else:degrees[index]+=1
        if any(n>2 for n in degrees):raise GuideError(label+': branching curves are not supported.')
        self.closed=wire.isClosed();self.shape=wire;self.curves=[];self.label=label
        for edge in wire.OrderedEdges:
            c=edge.toNurbs().Edges[0].Curve.copy()
            c.segment(edge.FirstParameter,edge.LastParameter)
            # OrderedEdges retains traversal orientation; Curve is unoriented.
            if (c.value(c.FirstParameter)-edge.firstVertex().Point).Length>TOL:c.reverse()
            self.curves.append(normalized(c))

    def location(self, point):
        hits=[]
        for i,c in enumerate(self.curves):
            if Part.Vertex(point).distToShape(c.toShape())[0]<=TOL:
                u=max(0.,min(1.,c.parameter(point)));s=i+u
                if self.closed and abs(s-len(self.curves))<TOL:s=0.
                if not any(abs(s-old)<TOL for old in hits):hits.append(s)
        if len(hits)!=1:raise GuideError(self.label+': ambiguous intersection on a self-intersecting curve.')
        return hits[0]

    def segment(self, a, b, forward=True):
        if not forward:
            result=self.segment(b,a);result.reverse();return result
        n=len(self.curves)
        if b<a-TOL:
            if not self.closed:raise GuideError(self.label+': inconsistent curve traversal.')
            b+=n
        if b-a<TOL:raise GuideError(self.label+': guides meet at the same point.')
        pieces=[]
        for i in range(int(math.floor(a)),int(math.ceil(b))):
            lo=max(0.,a-i);hi=min(1.,b-i)
            if hi-lo<TOL:continue
            c=self.curves[i%n].copy();c.segment(lo,hi);pieces.append(c)
        return concatenate(pieces)


def crossing(profile, guide):
    common=profile.shape.common(guide.shape)
    if common.Edges and common.Length>TOL:raise GuideError('A guide overlaps a profile; each crossing must be a single point.')
    points=[]
    # Pairwise section finds all intersections, unlike a minimum-distance query.
    for a in profile.shape.Edges:
        for b in guide.shape.Edges:
            candidates=[v.Point for v in a.section(b).Vertexes]
            distance,pairs,_=a.distToShape(b)
            if distance<=TOL:candidates.extend(p for p,q in pairs)
            for p in candidates:
                if not any((p-old).Length<=TOL for old in points):points.append(p)
    if len(points)!=1:
        if not points:raise GuideError('does not intersect the selected contour. Edit it with Sketch or the separate 3D Curve tool.')
        raise GuideError('intersects the profile more than once. Use an unambiguous curve network.')
    return profile.location(points[0]),guide.location(points[0])


def compatible(a,b):
    a=normalized(a);b=normalized(b)
    degree=max(a.Degree,b.Degree)
    a.increaseDegree(degree);b.increaseDegree(degree)
    knots=sorted(set(a.getKnots()+b.getKnots()))
    # Merge only floating-point roundoff, never input geometry tolerances.
    merged=[]
    for k in knots:
        if not merged or k-merged[-1]>1e-13:merged.append(k)
    mults=[max([m for c in (a,b) for q,m in zip(c.getKnots(),c.getMultiplicities()) if abs(q-k)<1e-13] or [1]) for k in merged]
    for c in (a,b):c.insertKnots(merged,mults,1e-13,False)
    return a,b


def greville(curve):
    knots=[k for k,m in zip(curve.getKnots(),curve.getMultiplicities()) for _ in range(m)]
    return [sum(knots[i+1:i+1+curve.Degree])/curve.Degree for i in range(curve.NbPoles)]


def corners(curve):
    """Expose significant bends; tiny section-polyline knots stay on the face.

    This threshold only selects face boundaries. It does not fit, discard, or
    otherwise alter any knot/pole of the exact surface geometry.
    """
    result=[]
    if curve.Degree==1:
        poles=curve.getPoles();directions=[(b-a).normalize() for a,b in zip(poles,poles[1:])]
        return [k for k,a,b in zip(curve.getKnots()[1:-1],directions,directions[1:]) if (a-b).Length>1e-2]
    for k,m in zip(curve.getKnots()[1:-1],curve.getMultiplicities()[1:-1]):
        if m<curve.Degree:continue
        a=curve.copy();a.segment(0.,k);b=curve.copy();b.segment(k,1.)
        ta=a.tangent(k)[0];tb=b.tangent(k)[0]
        if (ta-tb).Length>1e-2:result.append(k)
    return result


def coons(bottom,top,left,right):
    def splits(a,b):
        knots=sorted({k for c in (a,b) for k,m in zip(c.getKnots()[1:-1],c.getMultiplicities()[1:-1]) if m==c.Degree})
        return knots if len(knots)<128 else sorted(set(corners(a)+corners(b)))
    us=[0.]+splits(bottom,top)+[1.]
    vs=[0.]+splits(left,right)+[1.]
    if (len(us)-1)*(len(vs)-1)>256:raise GuideError('This curve network has too many sharp bends. Simplify the curves or use separate Lofts.')
    bottom,top=compatible(bottom,top);left,right=compatible(left,right)
    p,q=bottom.getPoles(),top.getPoles();r,s=left.getPoles(),right.getPoles()
    wp,wq=bottom.getWeights(),top.getWeights();wr,ws=left.getWeights(),right.getWeights()
    if max((p[0]-r[0]).Length,(p[-1]-s[0]).Length,(q[0]-r[-1]).Length,(q[-1]-s[-1]).Length)>TOL:
        raise GuideError('The curve network corners do not coincide.')
    poles=[];weights=[]
    for i,u in enumerate(greville(bottom)):
        row=[];weight_row=[]
        for j,v in enumerate(greville(left)):
            corner=p[0]*(1-u)*(1-v)+p[-1]*u*(1-v)+q[0]*(1-u)*v+q[-1]*u*v
            w=wp[i]*(1-v)+wq[i]*v+wr[j]*(1-u)+ws[j]*u-1.
            if w<=1e-12:raise GuideError('This rational network has singular patch weights. Add intermediate profiles or guides.')
            row.append((p[i]*wp[i]*(1-v)+q[i]*wq[i]*v+r[j]*wr[j]*(1-u)+s[j]*ws[j]*u-corner)/w)
            weight_row.append(w)
        poles.append(row);weights.append(weight_row)
    surface=Part.BSplineSurface()
    surface.buildFromPolesMultsKnots(poles,bottom.getMultiplicities(),left.getMultiplicities(),
                                   bottom.getKnots(),left.getKnots(),False,False,bottom.Degree,left.Degree,weights)
    # Expose C0 knots as real face boundaries. OCCT extrema/sewing on an unsplit
    # face spanning a polyline corner can miss the corner's nearest solution.
    faces=[]
    for u0,u1 in zip(us,us[1:]):
        for v0,v1 in zip(vs,vs[1:]):
            patch=surface.copy();patch.segment(u0,u1,v0,v1);face=patch.toShape()
            if not face.isValid() or face.Area<TOL:raise GuideError('The guide network produces a degenerate patch.')
            faces.append(face)
    return faces


def build(sections, guide_shapes, values):
    if len(guide_shapes)<2:raise GuideError('Select at least two guide curves, or clear guides for an ordinary Loft.')
    if values['ruled'] or values['closed']:raise GuideError('Turn off Ruled surface and Closed when using guide curves.')
    if any(len(section)!=1 for section in sections):
        raise GuideError('Guided Loft requires one contour per profile, without holes.')
    tips = {i: s[0].Point for i,s in enumerate(sections) if s[0].ShapeType == 'Vertex'}
    if any(i not in (0,len(sections)-1) for i in tips) or len(tips)==len(sections):
        raise GuideError('A guided point needs an adjacent contour and must be an end profile.')
    profiles=[None if i in tips else Chain(section[0],f'Profile {i+1}') for i,section in enumerate(sections)]
    guides=[Chain(shape,f'Guide {i+1}') for i,shape in enumerate(guide_shapes)]
    first = next(i for i,p in enumerate(profiles) if p)
    closed=profiles[first].closed
    if any(p.closed!=closed for p in profiles if p):raise GuideError('Use all open or all closed profiles.')
    if any(g.closed for g in guides):raise GuideError('Guide curves must be open.')
    rows=[];columns=[[] for _ in guides]
    for i,p in enumerate(profiles):
        row=[]
        for j,g in enumerate(guides):
            if p is None:
                ends = [k for k,q in ((0.,g.curves[0].value(0.)),(float(len(g.curves)),g.curves[-1].value(1.)))
                        if (q-tips[i]).Length<=TOL]
                if len(ends)!=1: raise GuideError(f'Guide {j+1} must end at the point of profile {i+1}.')
                columns[j].append(ends[0])
                continue
            try:a,b=crossing(p,g)
            except GuideError as error:raise GuideError(f'Guide {j+1}, profile {i+1}: {error}') from error
            row.append(a);columns[j].append(b)
        if p and len({round(v,7) for v in row})!=len(row):raise GuideError(f'Profile {i+1}: guides must cross at distinct points.')
        rows.append(row)
    directions=[]
    for j,column in enumerate(columns):
        diffs=[b-a for a,b in zip(column,column[1:])]
        if all(d>TOL for d in diffs):directions.append(True)
        elif all(d<-TOL for d in diffs):directions.append(False)
        else:raise GuideError(f'Guide {j+1}: profile order does not follow the guide.')
    order=sorted(range(len(guides)),key=lambda j:rows[first][j]);profile_directions=[]
    for i,(p,row) in enumerate(zip(profiles,rows)):
        if p is None:
            profile_directions.append(True)
            continue
        sequence=sorted(range(len(guides)),key=lambda j:row[j])
        if closed:
            k=sequence.index(order[0]);sequence=sequence[k:]+sequence[:k]
            reverse=[order[0]]+list(reversed(order[1:]))
        else:
            reverse=list(reversed(order))
            if min(row)>TOL or abs(max(row)-len(p.curves))>TOL:
                raise GuideError(f'Profile {i+1}: open profiles need guides at both endpoints.')
        if sequence==order:profile_directions.append(True)
        elif sequence==reverse:profile_directions.append(False)
        else:raise GuideError(f'Profile {i+1}: guides cross or change order around the contour.')
    # Rails must remain disjoint, including between selected profiles.
    trimmed=[]
    for j,g in enumerate(guides):trimmed.append(g.segment(columns[j][0],columns[j][-1],directions[j]).toShape())
    for j,a in enumerate(trimmed):
        for b in trimmed[j+1:]:
            if a.distToShape(b)[0]<=TOL:
                if not tips or a.common(b).Length>TOL or any(
                        all((v.Point-q).Length>TOL for q in tips.values()) for v in a.section(b).Vertexes):
                    raise GuideError('Guide curves cross or touch between profiles.')
    def section(i,a,b):
        if i not in tips:
            return profiles[i].segment(rows[i][a],rows[i][b],profile_directions[i])
        # Collapse the entire parametric edge, not a small substitute ring.
        c=Part.BSplineCurve()
        c.buildFromPolesMultsKnots([tips[i],tips[i]], [2,2], [0.,1.], False, 1)
        return c
    faces=[]
    pairs=list(zip(order,order[1:]+([order[0]] if closed else [])))
    for a,b in pairs:
        for i in range(len(profiles)-1):
            faces.extend(coons(section(i,a,b),section(i+1,a,b),
                               guides[a].segment(columns[a][i],columns[a][i+1],directions[a]),
                               guides[b].segment(columns[b][i],columns[b][i+1],directions[b])))
    if values['output']=='Solid':
        faces.extend(Part.Face(p.shape) for p in (profiles[0],profiles[-1]) if p)
    if len(faces)>512:raise GuideError('This network needs too many patches. Use separate Lofts or simplify the curves.')
    shell=Part.makeShell(faces)
    if values['output']=='Solid':
        tool=Part.makeSolid(shell)
        if tool.Volume<0:tool.reverse()
        if not tool.isClosed() or len(tool.Solids)!=1 or tool.Volume<TOL:raise GuideError('Guides do not enclose a solid.')
    else:tool=shell
    if tool.isNull() or not tool.isValid():raise GuideError('Guides produce an invalid or self-intersecting Loft.')
    try:tool.check(True)
    except ValueError as error:
        # C0 is the expressly supported continuity of this network. BOP's
        # suitability check reports it even for valid positional-continuity
        # surfaces. Never suppress interference or curve-on-surface failures.
        issues=[line for line in str(error).splitlines() if line.startswith('Error')]
        if not issues or any(not line.endswith('BOPAlgo GeomAbs_C0') for line in issues):
            raise GuideError('The guided Loft failed the native geometry/interference check: '+str(error)) from error
    return tool
