# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shared task-panel contracts. Importing this package installs no hooks or UI.

Existing operations migrate individually. New Plus conversions use the complete
applicable contract; see ai-instructions/SHARED_TASK_PANEL.md.
"""
from .lifecycle import Issue, TaskController, ValidationFailure
from .references import ReferenceCollector
from .preview import GeometryPreview, Operation, PreviewController, PreviewMode
from .resources import ContextGuard, ResourceScope, TemporaryState

__all__ = [
    'Issue', 'TaskController', 'ValidationFailure', 'ReferenceCollector',
    'GeometryPreview', 'Operation', 'PreviewController', 'PreviewMode',
    'ContextGuard', 'ResourceScope', 'TemporaryState',
]
