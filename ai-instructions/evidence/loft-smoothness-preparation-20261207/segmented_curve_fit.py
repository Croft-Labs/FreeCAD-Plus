# SPDX-License-Identifier: LGPL-2.1-or-later
"""Explicit opt-in approximation of a degree-one, nonrational source curve.

Required crossings are interpolated. A Bernstein control-hull bound compares the
candidate to every source segment, not just samples. No original object is edited.
This floating-point bound includes a numerical allowance; it is not interval arithmetic.
"""
import numpy as np
from scipy.interpolate import CubicSpline

from exact_splines import Polynomial, CompatibilityError, restrict, elevate, regular_c1


def approximate(native, required_parameters, tolerance_mm, max_spans=64):
    if not np.isfinite(tolerance_mm) or tolerance_mm <= 0:
        raise CompatibilityError('Approximation requires an explicit positive positional tolerance.')
    if not 2 <= max_spans <= 128:
        raise CompatibilityError('Approximation span budget must be between 2 and 128.')
    c = native.copy()
    if c.Degree != 1 or c.isPeriodic() or c.isRational() or c.NbPoles > 10000:
        raise CompatibilityError('Bounded fitting currently accepts only nonperiodic polynomial degree-one curves, at most 10,000 poles.')
    a, b = c.FirstParameter, c.LastParameter
    source_t = (np.array(c.getKnots()) - a) / (b - a)
    points = np.array([tuple(p) for p in c.getPoles()])
    if len(source_t) != len(points) or np.min(np.diff(source_t)) < 1e-12:
        raise CompatibilityError('Unsupported segmented source knot layout.')
    required = np.asarray(required_parameters, dtype=float)
    if not np.all(np.isfinite(required)) or np.any(required < 0) or np.any(required > 1):
        raise CompatibilityError('Required crossing parameters must be finite and normalized.')
    if len(required) > 1 and np.min(np.diff(required)) <= 1e-8:
        raise CompatibilityError('Required crossing parameters must be strictly ordered.')
    if len(required) > max_spans + 1:
        raise CompatibilityError('Required crossings exceed the approximation budget.')
    def source(t):
        return np.column_stack([np.interp(t, source_t, points[:, axis]) for axis in range(3)])
    selected = sorted(set([0., 1.] + required.tolist()))
    allowance = 1e-12 * max(1., float(np.max(np.abs(points))))
    if tolerance_mm <= allowance:
        raise CompatibilityError('Requested fit tolerance is below the numerical allowance.')
    iterations = 0
    while True:
        interpolation = CubicSpline(selected, source(selected))
        spans = []
        for lo, hi in zip(selected, selected[1:]):
            p, q = interpolation(lo), interpolation(hi)
            spans.append(np.array([p, p + (hi - lo) * interpolation(lo, 1) / 3,
                                   q - (hi - lo) * interpolation(hi, 1) / 3, q]))
        # Partition at every source and candidate knot. On each interval the
        # difference is a cubic Bezier polynomial whose convex hull bounds error.
        grid = np.unique(np.r_[source_t, selected])
        worst, worst_t = 0., None
        for lo, hi in zip(grid, grid[1:]):
            j = min(len(spans) - 1, np.searchsorted(selected, (lo + hi) / 2) - 1)
            width = selected[j + 1] - selected[j]
            candidate = restrict(spans[j], (lo - selected[j]) / width, (hi - selected[j]) / width)
            difference = candidate - elevate(source([lo, hi]), 3)
            bound = float(np.max(np.linalg.norm(difference, axis=1)))
            if bound > worst:
                worst, worst_t = bound, (lo + hi) / 2
        iterations += 1
        if worst + allowance <= tolerance_mm:
            break
        if len(selected) - 1 >= max_spans:
            raise CompatibilityError('Cannot meet the requested error bound within the approximation span budget.')
        j = min(len(selected) - 2, np.searchsorted(selected, worst_t) - 1)
        # Split the worst candidate span. Keep mandatory crossings fixed.
        selected.append((selected[j] + selected[j + 1]) / 2); selected.sort()
    result = Polynomial(np.array(selected), [np.column_stack((p, np.ones(4))) for p in spans])
    regular_c1(result)
    # Check all stationary points of squared speed within each cubic span.
    min_speed = float('inf')
    for i, (lo, hi) in enumerate(zip(selected, selected[1:])):
        # scipy stores descending powers of (t-lo): derivative is quadratic.
        power = np.array([interpolation.c[2, i], 2 * interpolation.c[1, i], 3 * interpolation.c[0, i]])
        speed_squared = np.zeros(5)
        for axis in range(3):
            terms = np.polynomial.polynomial.polymul(power[:, axis], power[:, axis])
            speed_squared[:len(terms)] += terms
        stationary = np.polynomial.polynomial.polyroots(np.polynomial.polynomial.polyder(speed_squared))
        samples = [0., hi - lo] + [float(z.real) for z in stationary if abs(z.imag) < 1e-10 and 0 < z.real < hi - lo]
        min_speed = min(min_speed, min(np.linalg.norm(interpolation(lo + t, 1)) for t in samples))
    if min_speed < 1e-8:
        raise CompatibilityError('Approximate curve has a singular or nearly singular derivative.')
    return result, dict(approximation=True, explicitly_requested_tolerance_mm=tolerance_mm,
        control_hull_error_bound_mm=worst + allowance, numerical_allowance_mm=allowance,
        source_segments=len(source_t) - 1, output_spans=len(spans), required_crossings=len(required),
        iterations=iterations, min_derivative_magnitude=min_speed, source_modified=False)
