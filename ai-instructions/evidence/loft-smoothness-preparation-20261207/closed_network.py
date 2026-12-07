# SPDX-License-Identifier: LGPL-2.1-or-later
"""Exact rational Gordon construction with periodic cardinal functions.

This is an isolated experiment, not an installed Loft evaluator. Closed profiles
use one complete network with periodic blending, not independent angular strips.
"""
import numpy as np
from scipy.interpolate import CubicSpline
import FreeCAD as App
import Part

from exact_splines import (Polynomial, CompatibilityError, value, regular_c1,
                           merged_knots, MAX_SURFACE_POLES)


def cardinals(nodes, closed=False):
    nodes = np.asarray(nodes)
    n = len(nodes) - int(closed)
    values = np.eye(n)
    if closed:
        values = np.vstack([values, values[0]])
    interpolation = CubicSpline(nodes, values, bc_type='periodic' if closed else 'not-a-knot')
    result = []
    for j in range(n):
        spans = []
        for a, b in zip(nodes, nodes[1:]):
            x, y = interpolation(a)[j], interpolation(b)[j]
            spans.append(np.array([[x], [x + (b - a) * interpolation(a, 1)[j] / 3],
                                   [y - (b - a) * interpolation(b, 1)[j] / 3], [y]]))
        result.append(Polynomial(nodes.copy(), spans))
    return result


def same_polynomial(a, b):
    knots = merged_knots(a.knots, b.knots); degree = max(a.degree, b.degree)
    aa, bb = a.flat(knots, degree), b.flat(knots, degree)
    return np.max(np.abs(aa - bb)) < 1e-13


def common_denominator(curves):
    weights, owners = [], []
    for curve in curves:
        w = curve.columns([3])
        if all(np.max(np.abs(p - 1)) < 1e-14 for p in w.spans):
            w = Polynomial.constant(1.)
        index = next((i for i, old in enumerate(weights) if same_polynomial(w, old)), None)
        if index is None:
            index = len(weights); weights.append(w)
        owners.append(index)
    common = Polynomial.constant(1.)
    for w in weights:
        common = common.multiply(w)
    numerators = []
    for curve, owner in zip(curves, owners):
        numerator = curve.columns([0, 1, 2])
        for i, w in enumerate(weights):
            if i != owner:
                numerator = numerator.multiply(w)
        numerators.append(numerator)
    return common, numerators


def build(profiles, guides, u_nodes, v_nodes, closed=False):
    if len(profiles) != len(v_nodes) or len(guides) != len(u_nodes):
        raise CompatibilityError('Network dimensions disagree with crossing parameters.')
    for label, nodes in [('profile', v_nodes), ('guide', u_nodes)]:
        if len(nodes) < 2 or abs(nodes[0]) > 1e-10 or abs(nodes[-1] - 1) > 1e-10 or min(np.diff(nodes)) < 1e-8:
            raise CompatibilityError('Invalid ' + label + ' parameter grid.')
    for i, curve in enumerate(profiles):
        regular_c1(curve, closed, 'Profile %d' % (i + 1))
    for j, curve in enumerate(guides):
        regular_c1(curve, False, 'Guide %d' % (j + 1))
    if closed:
        if max(np.linalg.norm(value(guides[0], t) - value(guides[-1], t)) for t in np.linspace(0, 1, 101)) > 1e-7:
            raise CompatibilityError('Closed guide endpoint does not repeat the seam guide.')
        guides = guides[:-1]
    intersections = np.array([[value(p, u) for u in u_nodes[:len(guides)]] for p in profiles])
    for i, v in enumerate(v_nodes):
        for j, guide in enumerate(guides):
            if np.linalg.norm(intersections[i, j] - value(guide, v)) > 1e-7:
                raise CompatibilityError('Prepared crossing mismatch: profile %d, guide %d.' % (i + 1, j + 1))
    wu, pu = common_denominator(profiles); wv, gv = common_denominator(guides)
    ub = [c.multiply(wu) for c in cardinals(u_nodes, closed)]
    vb = [c.multiply(wv) for c in cardinals(v_nodes)]
    uparts, vparts = pu + ub + [wu], gv + vb + [wv]
    uk = merged_knots(*(c.knots for c in uparts)); vk = merged_knots(*(c.knots for c in vparts))
    ud, vd = max(c.degree for c in uparts), max(c.degree for c in vparts)
    nu, nv = (len(uk) - 1) * ud + 1, (len(vk) - 1) * vd + 1
    if nu * nv > MAX_SURFACE_POLES:
        raise CompatibilityError('Exact surface exceeds the 50,000 control-point budget.')
    p = np.array([c.flat(uk, ud) for c in pu]); g = np.array([c.flat(vk, vd) for c in gv])
    u = np.array([c.flat(uk, ud)[:, 0] for c in ub]); v = np.array([c.flat(vk, vd)[:, 0] for c in vb])
    numerator = np.einsum('iuk,iv->uvk', p, v) + np.einsum('jvk,ju->uvk', g, u) - np.einsum('ijk,ju,iv->uvk', intersections, u, v)
    weights = np.outer(wu.flat(uk, ud)[:, 0], wv.flat(vk, vd)[:, 0])
    if np.min(weights) <= 1e-12 or not np.all(np.isfinite(numerator)):
        raise CompatibilityError('Nonpositive weights or nonfinite surface coefficients.')
    surface = Part.BSplineSurface()
    surface.buildFromPolesMultsKnots([[App.Vector(*p) for p in row] for row in numerator / weights[:, :, None]],
        [ud + 1] + [ud] * (len(uk) - 2) + [ud + 1], [vd + 1] + [vd] * (len(vk) - 2) + [vd + 1],
        uk.tolist(), vk.tolist(), False, False, ud, vd, weights.tolist())
    return surface


def native_faces(surface):
    """Expose the coupled solution as Bezier faces, avoiding false C0 BOP flags.

    Splitting changes topology only. All faces still come from the same solved
    surface; no per-face refitting or independent boundary blending occurs.
    """
    faces = []
    uk, vk = surface.getUKnots(), surface.getVKnots()
    if (len(uk) - 1) * (len(vk) - 1) > 256:
        raise CompatibilityError('Native topology exceeds the 256-face budget.')
    for a, b in zip(uk, uk[1:]):
        for c, d in zip(vk, vk[1:]):
            patch = surface.copy(); patch.segment(a, b, c, d)
            faces.append(patch.toShape())
    return faces


def native_shape(surface, solid=False):
    faces = native_faces(surface)
    if not solid:
        return Part.makeShell(faces)
    # Caps must use the solved boundary parameterization. Equivalent original
    # profiles can otherwise yield invalid sewn pcurves after nonlinear remapping.
    for v in (0., 1.):
        boundary = surface.vIso(v); edges = []
        for a, b in zip(surface.getUKnots(), surface.getUKnots()[1:]):
            segment = boundary.copy(); segment.segment(a, b); edges.append(segment.toShape())
        faces.append(Part.Face(Part.Wire(edges)))
    shape = Part.makeSolid(Part.makeShell(faces))
    if shape.Volume < 0:
        shape.reverse()
    if not shape.isClosed() or not shape.isValid() or len(shape.Solids) != 1:
        raise CompatibilityError('Solved surface does not form one valid closed solid with planar caps.')
    return shape
