# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shared preview policy/cache; native drawing remains an explicit adapter.

No tessellation or saved appearance mutation belongs in this module. Rendering
adapters reuse native scene facilities, honor world placements and draw actual
BRep boundary edges. Selected inputs are a separate persistent layer.
"""
from dataclasses import dataclass
from enum import Enum
from typing import Protocol


class PreviewMode(Enum):
    OFF = 'off'
    OVERLAY = 'overlay'
    RESULT = 'result'


class Operation(Enum):
    NEW = 'new'
    ADD = 'add'
    SUBTRACT = 'subtract'
    TRANSFORM = 'transform'  # Mirror and pattern copies.
    MODIFY = 'modify'  # Dress-ups and retained split geometry.


@dataclass(frozen=True)
class OverlayStyle:
    face: tuple
    edge: tuple
    show_edges: bool = True


def overlay_style(operation):
    face = {
        Operation.NEW: (.2, .45, .95),
        Operation.ADD: (.15, .75, .3),
        Operation.SUBTRACT: (.95, .22, .22),
        Operation.TRANSFORM: (.65, .4, .85),
        Operation.MODIFY: (1., 0., 1.),
    }[operation]
    return OverlayStyle(face, tuple(value * .4 for value in face))


ADD_TARGET_STYLE = OverlayStyle((1., .82, .08), (.4, .328, .032))
HANDLE_COLOR = (1., 0., 0.)


@dataclass(frozen=True)
class GeometryPreview:
    result: object = None
    overlay: object = None
    error: object = None  # A valid tool can accompany an invalid final operation.


class PreviewBackend(Protocol):
    """clear_geometry never clears input highlights or alters document settings.

    show_result uses the actual resulting geometry in its native appearance.
    show_overlay/show_target must draw faces AND contrasting true boundary edges.
    show_target(None, None) restores the target's previous temporary presentation.
    show_inputs owns a separate layer, including when geometry evaluation fails.
    """
    def clear_geometry(self): ...
    def show_inputs(self, references): ...
    def show_overlay(self, shape, style): ...
    def show_result(self, shape): ...
    def show_target(self, target, style): ...
    def close(self): ...


class PreviewController:
    def __init__(self, backend: PreviewBackend):
        self.backend = backend
        self.geometry = None
        self.error = None
        self.pending = False
        self.closed = False
        self._key = None
        self._evaluated = False

    def update(self, *, key, evaluate, inputs, mode, operation, target=None,
               automatic=True, refresh=False):
        """key includes geometry inputs/revisions, never focus or display mode.

        Callers debounce geometry changes with PreviewScheduler. Explicit Refresh
        retries a failed key; otherwise an unchanged failure is cached as well.
        No valid final result means no result geometry, never a tool-volume fallback.
        """
        if self.closed:
            return
        mode = PreviewMode(mode)
        operation = Operation(operation)
        inputs = tuple(inputs)
        if key != self._key:
            self._key = key
            self._evaluated = False
            self.geometry = None
            self.error = None
        if mode != PreviewMode.OFF and (refresh or (automatic and not self._evaluated)):
            self.geometry = None
            self.error = None
            try:
                geometry = evaluate()
                if not isinstance(geometry, GeometryPreview):
                    raise TypeError('Preview evaluator must return GeometryPreview.')
                self.geometry = geometry
                self.error = geometry.error
            except Exception as error:
                self.error = error
            self._evaluated = True
        self.pending = not self._evaluated
        try:
            self.backend.clear_geometry()
            tint_target = mode == PreviewMode.OVERLAY and operation == Operation.ADD and target is not None
            self.backend.show_target(target if tint_target else None,
                                     ADD_TARGET_STYLE if tint_target else None)
            if self.geometry is not None:
                if mode == PreviewMode.RESULT and self.geometry.result is not None:
                    self.backend.show_result(self.geometry.result)
                elif mode == PreviewMode.OVERLAY and self.geometry.overlay is not None:
                    self.backend.show_overlay(self.geometry.overlay, overlay_style(operation))
        finally:
            self.backend.show_inputs(inputs)

    def invalidate(self):
        self._evaluated = False
        self.geometry = None
        self.error = None

    def close(self):
        if not self.closed:
            self.backend.close()
            self.closed = True
            self.geometry = None
