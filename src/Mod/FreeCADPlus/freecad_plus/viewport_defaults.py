# SPDX-License-Identifier: LGPL-2.1-or-later
"""Starting lengths for new Plus operations. Never bind a model to the camera."""
import math

from pivy import coin
from PySide6 import QtCore


def quarter_view(view):
    """Snapshot a rounded quarter of the shorter visible side in model mm."""
    try:
        viewport = view.graphicsView().viewport()
        width, height = viewport.width(), viewport.height()
        if min(width, height) <= 0:
            return None
        camera = view.getCameraNode()
        if camera.isOfType(coin.SoOrthographicCamera.getClassTypeId()):
            span = camera.height.getValue()
        elif camera.isOfType(coin.SoPerspectiveCamera.getClassTypeId()):
            # Perspective scale varies with depth. Use the plane of focus.
            span = 2 * camera.focalDistance.getValue() * math.tan(camera.heightAngle.getValue() / 2)
        else:
            return None
        # As in native_preview, Coin expands the tall dimension in portrait.
        if camera.viewportMapping.getValue() != coin.SoCamera.ADJUST_CAMERA:
            span *= min(1., width / height)
        target = span / 4
        if not math.isfinite(target) or target <= 0:
            return None
        # Prefer e.g. 10 over 9.8, without big jumps between zoom levels.
        rounded = float(format(target, '.1g'))
        return rounded if abs(target - rounded) <= .05 * target else float(format(target, '.2g'))
    except (AttributeError, ReferenceError, RuntimeError, TypeError, ValueError, OverflowError):
        # A view being created or closed may not have a usable camera yet.
        return None


class PitchDefault(QtCore.QObject):
    """Divide the captured span over the gaps until the user supplies a distance."""

    def __init__(self, span, field, count, measure=None):
        super().__init__(field)
        self.span, self.field, self.count, self.measure = span, field, count, measure
        self.writing = False
        if span is None:
            return
        field.valueChanged.connect(self.edited)
        count.valueChanged.connect(self.update)
        if measure is not None:
            measure.currentIndexChanged.connect(self.update)
        self.reset()

    def reset(self):
        self.automatic = self.span is not None
        self.update()

    def edited(self, *_):
        if not self.writing:
            self.automatic = False

    def update(self, *_):
        if not self.automatic or self.writing:
            return
        field = self.field
        editor = getattr(field, '_formula_controller', None)
        # Formula edits can block valueChanged, including an equal-valued
        # expression or an unfinished draft. Leave those fields alone too.
        if getattr(field, '_quantity_reference', None) or (editor and (editor.dirty or not editor.valid)):
            self.automatic = False
            return
        total = self.measure is not None and self.measure.currentIndex() == 1
        gaps = 1 if total else max(1, self.count.value() - 1)
        value = float(format(self.span / gaps, '.3g'))
        self.writing = True
        try:
            if hasattr(field, '_unit'):
                field.setValue(value)
            else:  # Component instances use Gui::InputField.
                field.setProperty('rawValue', value)
                if editor:
                    editor.reload()
        finally:
            self.writing = False
