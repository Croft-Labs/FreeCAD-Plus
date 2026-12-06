# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native dimension-handle binding; geometry-specific placement stays local."""
import math
from .preview import HANDLE_COLOR


class DimensionHandle:
    """Adapter callbacks use native internal units (mm/degrees), never UI text.

    editable must reject linked/formula-driven dimensions unless that operation
    explicitly supports editing their driver. Dragging must not silently erase
    an expression. write_draft updates the same field used by numeric/formula UI.
    """
    def __init__(self, *, read, write_draft, editable, position, draw, release):
        self.read = read
        self.write_draft = write_draft
        self.editable = editable
        self.position = position
        self.draw = draw
        self.release = release
        self.closed = False

    def refresh(self):
        if not self.closed:
            self.draw(self.position(), self.read(), HANDLE_COLOR, bool(self.editable()))

    def drag(self, value):
        if self.closed or not self.editable():
            return False
        value = float(value)
        if not math.isfinite(value):
            raise ValueError('The dimension must be finite.')
        self.write_draft(value)
        self.refresh()
        return True

    def close(self):
        if not self.closed:
            self.release()
            self.closed = True
