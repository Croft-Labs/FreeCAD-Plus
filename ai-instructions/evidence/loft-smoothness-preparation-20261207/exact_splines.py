# SPDX-License-Identifier: LGPL-2.1-or-later
"""Bounded Bernstein arithmetic for the isolated geometry experiment.

No fitting: products and parameter compositions operate on polynomial coefficients.
Native export uses C0 knot multiplicities; geometric derivatives are checked separately.
"""
from dataclasses import dataclass
from math import comb

import numpy as np
import FreeCAD as App
import Part

MAX_DEGREE = 25
MAX_SPANS = 128
MAX_SURFACE_POLES = 50000


class CompatibilityError(ValueError):
    pass


def elevate(poles, degree):
    p = np.asarray(poles, dtype=float)
    while len(p) <= degree:
        n = len(p)
        q = np.empty((n + 1, p.shape[1]))
        q[0], q[-1] = p[0], p[-1]
        for i in range(1, n):
            q[i] = i / n * p[i - 1] + (1 - i / n) * p[i]
        p = q
    return p


def product(a, b):
    """Bernstein product; at least one operand must be scalar."""
    m, n = len(a) - 1, len(b) - 1
    if m + n > MAX_DEGREE:
        raise CompatibilityError('Exact rational construction exceeds degree limit 25.')
    if a.shape[1] != 1 and b.shape[1] != 1:
        raise CompatibilityError('Vector-vector polynomial product is not defined.')
    result = np.zeros((m + n + 1, max(a.shape[1], b.shape[1])))
    for i in range(m + 1):
        for j in range(n + 1):
            result[i + j] += comb(m, i) * comb(n, j) / comb(m + n, i + j) * a[i] * b[j]
    return result


def split(p, t):
    work = p.copy()
    left, right = [work[0]], [work[-1]]
    for _ in range(len(p) - 1):
        work = (1 - t) * work[:-1] + t * work[1:]
        left.append(work[0]); right.append(work[-1])
    return np.array(left), np.array(right[::-1])


def restrict(p, a, b):
    if not -1e-11 <= a < b <= 1 + 1e-11:
        raise CompatibilityError('Invalid polynomial restriction interval.')
    a, b = max(0., a), min(1., b)
    left = split(p, b)[0] if b < 1 else p
    return split(left, a / b)[1] if a > 0 else left.copy()


def compose(p, q):
    """Exact Bezier composition p(q(t)) by polynomial de Casteljau."""
    if (len(p) - 1) * (len(q) - 1) > MAX_DEGREE:
        raise CompatibilityError('Exact parameter composition exceeds degree limit 25.')
    level = [row[None, :] for row in p]
    while len(level) > 1:
        level = [product(a, 1 - q) + product(b, q) for a, b in zip(level, level[1:])]
    return level[0]


def merged_knots(*arrays):
    result = []
    for x in sorted(float(x) for values in arrays for x in values):
        if not result or x - result[-1] > 1e-12:
            result.append(x)
    if len(result) - 1 > MAX_SPANS:
        raise CompatibilityError('Exact construction exceeds 128 polynomial spans.')
    return np.array(result)


@dataclass
class Polynomial:
    knots: np.ndarray
    spans: list

    @classmethod
    def constant(cls, value):
        return cls(np.array([0., 1.]), [np.array([[value]], dtype=float)])

    def at(self, t, order=0, side='right'):
        i = max(0, min(len(self.spans) - 1, np.searchsorted(self.knots, t, side=side) - 1))
        h = self.knots[i + 1] - self.knots[i]
        p = self.spans[i]
        for _ in range(order):
            p = (len(p) - 1) * np.diff(p, axis=0) / h
            if not len(p):
                return np.zeros(self.spans[i].shape[1])
        return split(p, (t - self.knots[i]) / h)[0][-1]

    def aligned(self, knots, degree=None):
        result = []
        for a, b in zip(knots, knots[1:]):
            i = np.searchsorted(self.knots, (a + b) / 2) - 1
            h = self.knots[i + 1] - self.knots[i]
            p = restrict(self.spans[i], (a - self.knots[i]) / h, (b - self.knots[i]) / h)
            result.append(elevate(p, degree) if degree is not None else p)
        return Polynomial(np.array(knots), result)

    def multiply(self, other):
        knots = merged_knots(self.knots, other.knots)
        a, b = self.aligned(knots), other.aligned(knots)
        return Polynomial(knots, [product(x, y) for x, y in zip(a.spans, b.spans)])

    def columns(self, columns):
        return Polynomial(self.knots.copy(), [p[:, columns].copy() for p in self.spans])

    def flat(self, knots, degree):
        spans = self.aligned(knots, degree).spans
        if any(np.max(np.abs(a[-1] - b[0])) > 1e-7 for a, b in zip(spans, spans[1:])):
            raise CompatibilityError('Polynomial pieces do not meet within positional tolerance.')
        return np.concatenate([spans[0]] + [p[1:] for p in spans[1:]])

    @property
    def degree(self):
        return max(len(p) - 1 for p in self.spans)


def from_native(curve):
    c = curve.copy()
    # Expand the native periodic representation into an explicit bounded period.
    if c.isPeriodic():
        c.segment(c.FirstParameter, c.LastParameter)
    a, b = c.FirstParameter, c.LastParameter
    c.setKnots([(k - a) / (b - a) for k in c.getKnots()])
    knots = np.array(c.getKnots())
    if len(knots) - 1 > MAX_SPANS:
        raise CompatibilityError('Source has more than 128 spans; smooth/repair its geometry explicitly.')
    spans = []
    for lo, hi in zip(knots, knots[1:]):
        part = c.copy(); part.segment(float(lo), float(hi))
        if part.NbPoles != part.Degree + 1:
            raise CompatibilityError('Native curve could not be decomposed into Bezier spans.')
        w = np.array(part.getWeights())
        spans.append(np.column_stack((np.array([tuple(p) for p in part.getPoles()]) * w[:, None], w)))
    # One global gauge change preserves the represented curve.
    gauge = spans[0][0, 3]
    return Polynomial(knots, [p / gauge for p in spans])


def value(curve, t, order=0, side='right'):
    h = curve.at(t, side=side)
    if h[3] <= 1e-12:
        raise CompatibilityError('Rational denominator is nonpositive or too small.')
    if order == 0:
        return h[:3] / h[3]
    d = curve.at(t, 1, side)
    return (d[:3] - h[:3] / h[3] * d[3]) / h[3]


def regular_c1(curve, closed=False, label='curve'):
    joins = [(k, k) for k in curve.knots[1:-1]]
    if closed:
        joins.append((1., 0.))
    worst = 0.
    for a, b in joins:
        if np.linalg.norm(value(curve, a, side='left') - value(curve, b)) > 1e-7:
            raise CompatibilityError(label + ': discontinuous position at a knot/seam.')
        da, db = value(curve, a, 1, 'left'), value(curve, b, 1)
        scale = max(np.linalg.norm(da), np.linalg.norm(db))
        if min(np.linalg.norm(da), np.linalg.norm(db)) < 1e-10:
            raise CompatibilityError(label + ': zero derivative at a knot/seam.')
        error = np.linalg.norm(da - db) / scale
        worst = max(worst, error)
        if error > 1e-8:
            raise CompatibilityError(label + ': one-sided derivatives are incompatible with exact C1 construction.')
    for t in merged_knots(curve.knots, (curve.knots[:-1] + curve.knots[1:]) / 2):
        if np.linalg.norm(value(curve, float(t), 1)) < 1e-10:
            raise CompatibilityError(label + ': sampled zero derivative.')
    return worst


def to_native(curve):
    degree = curve.degree
    poles = curve.flat(curve.knots, degree)
    weights = poles[:, 3]
    if np.min(weights) <= 1e-12:
        raise CompatibilityError('Native export requires positive control weights.')
    result = Part.BSplineCurve()
    result.buildFromPolesMultsKnots([App.Vector(*p) for p in poles[:, :3] / weights[:, None]],
        [degree + 1] + [degree] * (len(curve.knots) - 2) + [degree + 1],
        curve.knots.tolist(), False, degree, weights.tolist())
    return result
