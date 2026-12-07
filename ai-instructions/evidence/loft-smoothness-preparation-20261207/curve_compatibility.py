# SPDX-License-Identifier: LGPL-2.1-or-later
"""Exact, bounded network preparation. Caller supplies profile/guide order.

Finds crossings, reverses curves, trims open spans, rotates closed seams, and
composes rational curves with monotone piecewise cubic parameter maps. No fitting.
"""
import numpy as np
from scipy.interpolate import CubicHermiteSpline
from scipy.optimize import brentq

from exact_splines import (Polynomial, CompatibilityError, from_native, value,
                           regular_c1, compose, merged_knots)


def reversed_curve(curve):
    return Polynomial(1 - curve.knots[::-1], [p[::-1].copy() for p in curve.spans[::-1]])


def trim(curve, a, b):
    knots = merged_knots([a, b], [k for k in curve.knots if a < k < b])
    spans = curve.aligned(knots).spans
    return Polynomial((knots - a) / (b - a), spans)


def rotate_seam(curve, seam):
    seam = float(seam % 1)
    if seam < 1e-12:
        return curve
    knots = merged_knots([0., 1.], [(k - seam) % 1 for k in curve.knots])
    spans = []
    for a, b in zip(knots, knots[1:]):
        midpoint = ((a + b) / 2 + seam) % 1
        lo, hi = midpoint - (b - a) / 2, midpoint + (b - a) / 2
        spans.append(curve.aligned([lo, hi]).spans[0])
    return Polynomial(knots, spans)


def reparameterize(curve, target, source, closed=False):
    target, source = np.asarray(target), np.asarray(source)
    if len(target) != len(source) or len(target) < 2:
        raise CompatibilityError('Crossing parameter arrays have different sizes.')
    if not np.all(np.isfinite(target)) or not np.all(np.isfinite(source)):
        raise CompatibilityError('Nonfinite crossing parameters.')
    if any(abs(a - b) > 1e-10 for a, b in [(target[0], 0), (target[-1], 1), (source[0], 0), (source[-1], 1)]):
        raise CompatibilityError('Prepared parameters must span [0, 1].')
    if min(np.min(np.diff(target)), np.min(np.diff(source))) <= 1e-8:
        raise CompatibilityError('Repeated, misordered or nearly coincident crossings.')
    # Locate source knots in a monotone seed map. Positive slopes no greater than
    # each neighboring secant give a strictly monotone cubic Hermite map.
    secants = np.diff(source) / np.diff(target)
    slopes = np.r_[secants[0], np.minimum(secants[:-1], secants[1:]), secants[-1]]
    if closed:
        slopes[0] = slopes[-1] = min(slopes[0], slopes[-1])
    seed = CubicHermiteSpline(target, source, slopes)
    additional = []
    for k in curve.knots[1:-1]:
        if min(abs(source - k)) > 1e-11:
            j = np.searchsorted(source, k) - 1
            additional.append(brentq(lambda t: float(seed(t)) - k, target[j], target[j + 1], xtol=1e-14))
    knots = merged_knots(target, additional)
    mapped = np.array(seed(knots))
    # Snap only numerically coincident knot/crossing parameters, never geometry.
    for i, y in enumerate(mapped):
        for k in np.r_[curve.knots, source]:
            if abs(y - k) < 1e-11:
                mapped[i] = k
                break
    secants = np.diff(mapped) / np.diff(knots)
    speeds = []
    for i, t in enumerate(mapped):
        left = value(curve, float(t), 1, 'left')
        right = value(curve, float(t), 1)
        if closed and i in (0, len(mapped) - 1):
            left, right = value(curve, 1., 1, 'left'), value(curve, 0., 1)
        nl, nr = np.linalg.norm(left), np.linalg.norm(right)
        if min(nl, nr) < 1e-10 or np.linalg.norm(left / nl - right / nr) > 1e-8:
            raise CompatibilityError('Curve has a kink, reversed tangent or singularity near parameter %.12g.' % t)
        limits = []
        if i > 0: limits.append(secants[i - 1] * nl)
        if i < len(secants): limits.append(secants[i] * nr)
        speeds.append(min(limits))
    if closed:
        speeds[0] = speeds[-1] = min(speeds[0], speeds[-1])
    spans, maps = [], []
    for i, (a, b) in enumerate(zip(knots, knots[1:])):
        lo, hi = mapped[i:i + 2]
        ds = speeds[i] / np.linalg.norm(value(curve, float(lo), 1))
        de = speeds[i + 1] / np.linalg.norm(value(curve, float(hi), 1, 'left'))
        map_poles = np.array([[lo], [lo + (b - a) * ds / 3], [hi - (b - a) * de / 3], [hi]])
        # Monotone control polygon is a sufficient positive-derivative condition.
        if np.min(np.diff(map_poles[:, 0])) <= 0:
            raise CompatibilityError('Parameter map is not strictly monotone.')
        j = np.searchsorted(curve.knots, (lo + hi) / 2) - 1
        q = (map_poles - curve.knots[j]) / (curve.knots[j + 1] - curve.knots[j])
        spans.append(compose(curve.spans[j], q)); maps.append(map_poles)
    result = Polynomial(knots, spans)
    regular_c1(result, closed)
    return result, Polynomial(knots, maps)


def crossing_table(profiles, guides, tolerance=1e-7):
    if not 2 <= len(profiles) <= 12 or not 2 <= len(guides) <= 12:
        raise CompatibilityError('Use 2–12 ordered profiles and 2–12 ordered guides.')
    u = np.empty((len(profiles), len(guides))); v = np.empty_like(u)
    worst = 0.
    for i, p in enumerate(profiles):
        for j, g in enumerate(guides):
            distance, pairs, _ = p.toShape().distToShape(g.toShape())
            if distance > tolerance or not pairs:
                raise CompatibilityError('Profile %d and guide %d do not intersect.' % (i + 1, j + 1))
            points = []
            for a, b in pairs:
                if not any((a - old).Length <= tolerance for old in points):
                    points.append(a)
            if len(points) != 1:
                raise CompatibilityError('Profile %d and guide %d have multiple/overlapping crossings.' % (i + 1, j + 1))
            a, b = pairs[0]
            u[i, j] = (p.parameter(a) - p.FirstParameter) / (p.LastParameter - p.FirstParameter)
            v[i, j] = (g.parameter(b) - g.FirstParameter) / (g.LastParameter - g.FirstParameter)
            worst = max(worst, distance)
    return u, v, worst


def orient_open(curve, params, label):
    params = np.asarray(params).copy()
    if np.all(np.diff(params) < -1e-8):
        curve, params = reversed_curve(curve), 1 - params
    if not np.all(np.diff(params) > 1e-8):
        raise CompatibilityError(label + ': crossings are misordered or repeated.')
    a, b = params[0], params[-1]
    return trim(curve, a, b), (params - a) / (b - a)


def prepare(profiles, guides, closed=False):
    u, v, distance = crossing_table(profiles, guides)
    pc, gc, pu, gv = [], [], [], []
    for i, native in enumerate(profiles):
        curve, params = from_native(native), u[i].copy()
        if closed:
            if np.linalg.norm(value(curve, 0.) - value(curve, 1.)) > 1e-7:
                raise CompatibilityError('Profile %d is not closed.' % (i + 1))
            curve = rotate_seam(curve, params[0])
            params = (params - params[0]) % 1
            if not np.all(np.diff(params) > 1e-8):
                curve = reversed_curve(curve); params = (1 - params) % 1
            if not np.all(np.diff(params) > 1e-8):
                raise CompatibilityError('Closed profile %d has inconsistent cyclic guide order.' % (i + 1))
            params = np.r_[params, 1.]
        else:
            curve, params = orient_open(curve, params, 'Profile %d' % (i + 1))
        pc.append(curve); pu.append(params)
    for j, native in enumerate(guides):
        curve, params = orient_open(from_native(native), v[:, j], 'Guide %d' % (j + 1))
        gc.append(curve); gv.append(params)
    unodes, vnodes = np.mean(pu, axis=0), np.mean(gv, axis=0)
    pprepared, gprepared, maps = [], [], []
    max_error = 0.
    for label, curves, parameters, target, cycle, output in [
            ('Profile', pc, pu, unodes, closed, pprepared), ('Guide', gc, gv, vnodes, False, gprepared)]:
        for i, (curve, source) in enumerate(zip(curves, parameters)):
            try:
                fitted, mapping = reparameterize(curve, target, source, cycle)
            except CompatibilityError as error:
                raise CompatibilityError('%s %d: %s' % (label, i + 1, error)) from error
            samples = merged_knots(fitted.knots, np.linspace(0, 1, 101)) if len(fitted.knots) < 20 else np.linspace(0, 1, 201)
            error = max(np.linalg.norm(value(fitted, float(t)) - value(curve, float(mapping.at(t)[0]))) for t in samples)
            if error > 1e-7:
                raise CompatibilityError('%s %d: exact composition lost numerical accuracy.' % (label, i + 1))
            max_error = max(max_error, error); output.append(fitted); maps.append(mapping)
    if closed:
        gprepared.append(gprepared[0])
    return pprepared, gprepared, unodes.tolist(), vnodes.tolist(), dict(
        closed=closed, max_native_crossing_gap_mm=distance, max_sampled_reparameterization_error_mm=max_error,
        automatic_orientation=True, exact_composition=True, source_curves_modified=False)
