# SPDX-License-Identifier: LGPL-2.1-or-later
"""Ordered axis references in component coordinates."""
from . import planes

TWO_POINTS = 'Two points'
POINT_MODE = 4
POINT_TITLES = ('Start point', 'End point')


def through(owner, first, second):
    if not first or not second:
        raise ValueError('Pick a start point and an end point for the axis.')
    a, b = (planes.describe(owner, ref) for ref in (first, second))
    if a[0] != 'point' or b[0] != 'point':
        raise ValueError('Choose two vertices or datum points for the axis.')
    direction = b[1] - a[1]
    if direction.Length <= planes.EPS:
        raise ValueError('Choose two distinct axis points.')
    return a[1], direction / direction.Length


def validate_pick(owner, ref, other=None):
    if planes.describe(owner, ref)[0] != 'point':
        raise ValueError('Select a vertex or datum point.')
    if other:
        through(owner, other, ref)


def show_fields(line, points, two, existing):
    # Prevent the form from squeezing the pick and Clear controls to half a row.
    for picker in (line, *points):
        picker.setMinimumHeight(picker.sizeHint().height())
    line.setVisible(existing)
    for field in points:
        field.setVisible(two)
