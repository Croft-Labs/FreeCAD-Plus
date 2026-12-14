# SPDX-License-Identifier: LGPL-2.1-or-later
"""Simplify closed contours in physical coordinates, including across the seam."""
import math

import cv2 as cv
import numpy as np


def _distances(points, p, q, bulge):
    """Distances to the finite segment, including the two end caps."""
    delta = q - p
    length = np.linalg.norm(delta)
    if length < 1e-9:
        return np.full(len(points), np.inf)
    along = (points - p) @ (delta / length)
    across = (points - p) @ (np.array([-delta[1], delta[0]]) / length)
    if abs(bulge) < 1e-10:
        return np.hypot(across, along - np.clip(along, 0, length))
    offset = length * (1 / bulge - bulge) / 4
    x = along - length/2
    y = across - offset
    angle = np.arctan2(np.abs(x), -math.copysign(1, bulge) * y)
    radial = np.abs(np.hypot(x, y) - math.hypot(length/2, offset))
    return np.where(angle <= 2*math.atan(abs(bulge)), radial,
                    np.hypot(np.minimum(abs(along), abs(along-length)), across))


def _combine(points, tol):
    """Test one line, then an endpoint-constrained arc including major arcs."""
    p, q = points[0], points[-1]
    length = np.linalg.norm(q-p)
    if length < 1e-8:
        return None
    v = (q-p)/length
    x = (points-p) @ v
    y = (points-p) @ np.array([-v[1], v[0]])
    if x.min() >= -tol and x.max() <= length+tol and np.max(abs(y)) <= tol:
        if np.all(np.diff(x) >= -tol) and _distances(points,p,q,0.).max() <= tol:
            return 0.
    if len(points) < 6 or np.dot(y,y) < 1e-18:
        return None
    offset = np.dot(y, x*(x-length)+y*y) / (2*np.dot(y,y))
    angles = np.unwrap(np.arctan2(y-offset, x-length/2))
    sweep = angles[-1] - angles[0]
    if abs(sweep) > 1.5*math.pi or abs(sweep) < 1e-6:
        return None
    # Reject folded runs even when all samples lie near the same circle.
    steps = math.copysign(1,sweep)*np.diff(angles)
    if steps.min()*math.hypot(length/2,offset) < -tol:
        return None
    bulge = math.tan(sweep/4)
    if _distances(points,p,q,bulge).max() <= tol:
        return bulge
    return None


def _runs(points, indices):
    for i, j in zip(indices, indices[1:]+indices[:1]):
        yield points[i:j+1] if i < j else np.vstack((points[i:], points[:j+1]))


def _merge(points, indices, bulges, protected, tol):
    """Refit contiguous spans against their original samples, never a prior fit."""
    count = len(indices)
    if count < 3 or count > 256:
        return indices, bulges
    # Check the arbitrary first vertex as well as interior joins. Revisit
    # neighboring spans after a successful merge.
    span = 0
    unchanged = 0
    while len(indices) > 2 and unchanged < len(indices):
        span %= len(indices)
        mid = (span+1) % len(indices)
        i, j = indices[span], indices[(span+2) % len(indices)]
        if indices[mid] not in protected and (len(indices)>3 or any(bulges)):
            samples = points[i:j+1] if i < j else np.vstack((points[i:], points[:j+1]))
            b = _combine(samples, tol)
            if b is not None:
                bulges[span] = b
                indices.pop(mid)
                bulges.pop(mid)
                span = max(0, span-1)
                unchanged = 0
                continue
        span += 1
        unchanged += 1
    return indices, bulges


def _wrap(angles):
    return (angles + math.pi) % (2*math.pi) - math.pi


def _normal_system(samples, vertices, half, free):
    """Linearize signed offsets from the line or circle at each sample.

    For chord d=q-p, the implicit equation is
    sin(h) (x-p).(x-q) - cos(h) cross(d,x-p) = 0.
    Dividing by chord length gives unit gradient on the curve, including
    the straight limit h=0. Accumulate five local derivatives per span.
    """
    n = len(vertices)
    hessian = np.zeros((3*n,3*n))
    gradient = np.zeros(3*n)
    for i, run in enumerate(samples):
        j = (i+1)%n
        p, q = vertices[i], vertices[j]
        length = np.linalg.norm(q-p)
        tangent = (q-p)/length
        r = run - p
        s = run - q
        dot = np.einsum('ij,ij->i',r,s)/length
        cross = r[:,1]*tangent[0] - r[:,0]*tangent[1]
        a, b = math.sin(half[i]), math.cos(half[i])
        residual = a*dot - b*cross
        direction = residual[:,None]*tangent
        dp = (-a*s - b*s[:,::-1]*[-1,1] + direction)/length
        dq = (-a*r + b*r[:,::-1]*[-1,1] - direction)/length
        local = np.column_stack((dp,dq,b*dot+a*cross))
        keys = [2*i,2*i+1,2*j,2*j+1,2*n+i]
        hessian[np.ix_(keys,keys)] += local.T @ local
        gradient[keys] += local.T @ residual
    return hessian[np.ix_(free,free)], gradient[free]


def _repartition(runs, vertices, locked):
    """Slide split points along the original boundary without changing order."""
    spans = []
    for i, run in enumerate(runs):
        prev = runs[i-1]
        ring = np.vstack((prev[len(prev)//2:-1],run[:max(1,len(run)//2)]))
        start = len(prev)-1-len(prev)//2
        shift = 0 if locked[i] else np.linalg.norm(ring-vertices[i],axis=1).argmin()-start
        spans.append(shift)
    moved = []
    for i, run in enumerate(runs):
        start, end = spans[i], spans[(i+1)%len(runs)]
        tail = runs[(i+1)%len(runs)]
        section = np.vstack((runs[i-1][start-1:-1] if start < 0 else run[:0],
                             run[max(start,0):len(run)+min(end,0)], tail[1:1+max(end,0)]))
        if len(section) < 2:
            return None
        moved.append(section)
    return moved


def _tangent(points, indices, bulges, protected, tol):
    """Enforce equal incoming and outgoing directions at near-smooth joins.

    Lines stay straight. A chord with azimuth a and half-sweep h starts
    at a-h and ends at a+h. Each iteration fits the samples by constrained
    least squares, allowing joins to slide along the contour. Discard a
    candidate that misses tolerance or cannot satisfy the angle equations.
    """
    n = len(indices)
    if n < 2 or n > 48 or not any(bulges):
        return None
    runs = list(_runs(points,indices))
    vertices = points[indices].copy()
    half = 2*np.arctan(bulges)
    locked = np.array([i in protected for i in indices])
    free = np.flatnonzero(np.r_[np.repeat(~locked,2), half != 0])
    for step in range(12):
        delta = np.roll(vertices,-1,axis=0)-vertices
        lengths2 = (delta*delta).sum(axis=1)
        if min(lengths2) < 1e-12 or max(abs(half)) > .75*math.pi:
            return None
        angle = np.arctan2(delta[:,1],delta[:,0])
        mismatch = _wrap(np.roll(angle+half,1) - (angle-half))
        if not step:
            smooth = (~locked & (abs(mismatch) < math.radians(30))
                      & ((half != 0) | (np.roll(half,1) != 0)))
            if not smooth.any() or max(abs(mismatch[smooth])) < 1e-10:
                return None
        if max(abs(mismatch[smooth])) < 1e-8:
            break
        slopes = np.column_stack((-delta[:,1],delta[:,0])) / lengths2[:,None]
        row = np.arange(n)
        jac = np.zeros((n,3*n))
        for axis in (0,1):
            jac[row,2*row+axis] = -slopes[:,axis]
            jac[row,2*((row+1)%n)+axis] = slopes[:,axis]
        jac = np.roll(jac,1,axis=0) - jac
        jac[row,2*n+row] += 1
        jac[row,2*n+(row-1)%n] += 1
        jac = jac[smooth][:,free]
        hess, grad = _normal_system(runs, vertices, half, free)
        # Damp underdetermined tangential motion between co-circular arcs.
        hess.flat[::len(free)+1] += .002
        system = np.block([[hess, jac.T], [jac, np.zeros((len(jac),len(jac)))]])
        correction = np.linalg.solve(system, -np.r_[grad,mismatch[smooth]])
        move = np.zeros(3*n)
        move[free] = correction[:len(free)]
        vertices += move[:2*n].reshape(n,2)
        half += move[2*n:]
        runs = _repartition(runs,vertices,locked)
        if runs is None:
            return None
    else:
        return None
    new = np.tan(half/2)
    for i, samples in enumerate(runs):
        p, q = vertices[i], vertices[(i+1)%n]
        if _distances(samples,p,q,new[i]).max() > tol:
            return None
        # Do not accept a long excursion between two closely spaced samples.
        chord = np.linalg.norm(q-p)
        length = chord*half[i]/math.sin(half[i]) if new[i] else chord
        if length > np.linalg.norm(np.diff(samples,axis=0),axis=1).sum() + 2*tol:
            return None
    return [(*p,b) for p,b in zip(vertices,new)]


def simplify(points, segments, protected, tol):
    indices = [i for i,_ in segments]
    bulges = [b for _,b in segments]
    best = _merge(points, indices.copy(), bulges.copy(), protected, tol)
    # A split placed a few pixels early can prevent merging two genuine arcs.
    # Try a coarser starting partition, but never relax the final error limit.
    candidates = {tuple(best[0]): best}
    if 4 <= len(best[0]) <= 24 and len(indices) <= 96:
        for factor in (2., 3.):
            seed = _merge(points, indices.copy(), bulges.copy(), protected, factor*tol)
            if len(seed[0]) < len(best[0]):
                candidates.setdefault(tuple(seed[0]), seed)
    for ids, arcs in sorted(candidates.values(), key=lambda pair: len(pair[0])):
        try:
            # At an approximate split a straight run may initially need a
            # shallow arc. Try the line again with movable tangent points.
            chords = np.linalg.norm(np.roll(points[ids],-1,axis=0)-points[ids],axis=1)
            flatter = [b if abs(b)*length > 4*tol else 0. for b,length in zip(arcs,chords)]
            adjusted = None
            if flatter != arcs:
                adjusted = _tangent(points, ids, flatter, protected, tol)
            if not adjusted:
                adjusted = _tangent(points, ids, arcs, protected, tol)
        except np.linalg.LinAlgError:
            continue
        if adjusted:
            return _coalesce(adjusted)
    return [(*points[i],b) for i,b in zip(*best)]


def ellipse(points, tol):
    """Fit a whole ellipse and bound the error in physical units."""
    if len(points) < 20 or tol <= 0:
        return None
    center, axes, angle = cv.fitEllipse(points.astype('f'))
    a, b = np.array(axes)/2
    if b > a:
        a, b, angle = b, a, angle + 90
    if b <= 1e-7 or not np.isfinite(a+b) or a/b < 1.005:
        return None
    theta = math.radians(angle)
    u = np.array([math.cos(theta), math.sin(theta)])
    v = np.array([-u[1], u[0]])
    x, y = (points-center) @ u, (points-center) @ v
    phase = np.unwrap(np.arctan2(y/b, x/a))
    if abs(phase[-1]-phase[0]) < 5.5 or np.abs(np.diff(phase)).sum() > 6.5:
        return None
    # Refine each radial projection to its nearest point on the conic.
    for _ in range(4):
        c, s = np.cos(phase), np.sin(phase)
        phase += ((b*b-a*a)*c*s + a*x*s - b*y*c) / -(a*a*s*s+b*b*c*c)
    error = np.hypot(a*np.cos(phase)-x, b*np.sin(phase)-y)
    if error.max() <= min(.8*tol, .05*b):
        return ('ellipse', *center, a, b, theta)
    return None


def periodic_spline(points, path, tol):
    """Use a compact, smooth periodic cubic only for fragmented organic loops."""
    if not 12 <= len(path) <= 256 or tol <= 0 or not 40 <= len(points) <= 10000:
        return None
    distances = np.linalg.norm(np.roll(points,-1,axis=0)-points,axis=1)
    perimeter = distances.sum()
    vertices = np.array(path)
    chords = np.linalg.norm(np.roll(vertices[:,:2],-1,axis=0)-vertices[:,:2],axis=1)
    if perimeter < 1e-7 or np.any((vertices[:,2] == 0) & (chords > .09*perimeter)):
        return None
    # The uniform periodic basis matches OCCT's ordering for unit knot
    # multiplicities. Chord-length parameterization fixes the loop seam.
    fractions = np.r_[0., np.cumsum(distances[:-1])]/perimeter
    # Compare scalar degrees of freedom. An arc adds its bulge to the
    # two vertex coordinates; each spline pole has only two coordinates.
    budget = len(path) + np.count_nonzero(vertices[:,2]) / 2
    for n in (8, 12, 16, 20, 24, 28, 32):
        if n >= budget or n*4 > len(points):
            break
        x = n*fractions
        for iteration in range(5):
            k = np.floor(x).astype(int)
            t = x-k
            basis = np.zeros((len(points),n))
            cols = (k[:,None] + np.arange(4)) % n
            basis[np.arange(len(points))[:,None], cols] = np.column_stack((
                (1-t)**3, 4-6*t*t+3*t**3, 1+3*t+3*t*t-3*t**3, t**3)) / 6
            poles = np.linalg.lstsq(basis,points,rcond=None)[0]
            residual = points - basis @ poles
            error = np.linalg.norm(residual,axis=1).max()
            if error <= .8*tol:
                return ('spline', poles.tolist())
            if error > 5*tol or iteration == 4:
                break
            # Project along the tangent to refine parameters without changing
            # the order of the samples or jumping across a narrow neck.
            derivative = np.column_stack((-(1-t)**2, 3*t*t-4*t,
                                          1+2*t-3*t*t, t*t))/2
            tangent = np.einsum('ij,ijk->ik',derivative,poles[cols])
            step = (tangent*residual).sum(axis=1) / np.maximum((tangent*tangent).sum(axis=1),1e-16)
            gap = np.diff(np.r_[x,x[0]+n])
            x += np.clip(step,-.45*np.roll(gap,1),.45*gap)
    return None


def _biarc(p, q, start, end):
    """Two circular arcs with common tangent and prescribed end directions."""
    chord = q - p
    b = chord @ (start + end)
    disc = b*b + 2*max(0., 1-start @ end)*(chord @ chord)
    if b + math.sqrt(disc) < 1e-10:
        return None
    distance = (chord @ chord) / (b + math.sqrt(disc))
    joint = (p + q + distance*(start-end))/2

    def turn(u, v):
        return math.atan2(u[0]*v[1]-u[1]*v[0], u @ v)

    left = math.tan(turn(start,joint-p)/2)
    right = math.tan(turn(q-joint,end)/2)
    if max(abs(left),abs(right)) > 1:
        return None
    return joint, left, right


def _coalesce(path):
    """Remove redundant seams between tangent arcs on the same circle."""
    if len(path) > 256:
        return path
    i = 0
    while len(path) > 2 and i < len(path):
        j = (i+1)%len(path)
        x,y,b = path[i]
        u,v,c = path[j]
        w,z,_ = path[(i+2)%len(path)]
        a1, a2 = 2*math.atan(b), 2*math.atan(c)
        turn = math.atan2(z-v,w-u)-math.atan2(v-y,u-x)
        if (abs(_wrap(turn-a1-a2)) < 1e-10 and abs(a1+a2) < .75*math.pi
                and abs(math.sin(a1)*math.hypot(w-u,z-v)
                        - math.sin(a2)*math.hypot(u-x,v-y)) < 1e-10):
            path[i] = (x,y,math.tan((a1+a2)/2))
            path.pop(j)
            if j == 0:
                i = 0
        else:
            i += 1
    return path


def dxf_arcs(edge, tol):
    """Use tangent arc pairs for curves which LWPOLYLINE cannot store."""
    def point(t):
        return np.array(tuple(edge.valueAt(float(t)))[:2])

    def tangent(t):
        return np.array(tuple(edge.tangentAt(float(t)))[:2])

    path = []
    stops = np.linspace(edge.FirstParameter,edge.LastParameter,5)
    stack = list(zip(stops,stops[1:]))[::-1]
    while stack:
        a, b = stack.pop()
        p, q = point(a), point(b)
        pair = _biarc(p,q,tangent(a),tangent(b))
        if pair:
            joint, left, right = pair
            samples = np.array([point(t) for t in np.linspace(a,b,33)])
            error = np.minimum(_distances(samples,p,joint,left),
                               _distances(samples,joint,q,right))
            if error.max() <= tol:
                path.extend(((*p,left), (*joint,right)))
                continue
        if b-a < 1e-10 or len(path) >= 6000:
            raise ValueError('Cannot approximate the closed curve for DXF.')
        mid = (a+b)/2
        stack.extend(((mid,b),(a,mid)))
    return _coalesce(path)
