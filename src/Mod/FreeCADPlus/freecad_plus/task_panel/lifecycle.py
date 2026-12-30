# SPDX-License-Identifier: LGPL-2.1-or-later
"""Operation-independent completion, validation and failure retention."""
from dataclasses import dataclass, replace
from typing import Protocol


@dataclass(frozen=True)
class Issue:
    message: str
    section: str = ''
    field: str = ''
    blocking: bool = True
    pending: bool = False  # Missing preview input still blocks completion.
    action: str = ''       # Set only when reporting a submission to its panel.


class InputRequired(ValueError):
    """An incomplete preview, distinct from a failed calculation."""


class ValidationFailure(ValueError):
    def __init__(self, *issues):
        self.issues = tuple(issues)
        super().__init__('\n'.join(issue.message for issue in issues))


class OperationAdapter(Protocol):
    """Commit must be atomic; discard_pending must never undo successful Applies.

    flush commits field drafts, not document changes. validate returns Issues.
    reset_after_apply is idempotent and clears accepted inputs/highlights, queued
    picks, and name drafts while preserving the operation's approved defaults.
    """
    def has_pending(self) -> bool: ...
    def flush(self) -> None: ...
    def validate(self) -> tuple: ...
    def commit(self) -> bool: ...
    def reset_after_apply(self) -> None: ...
    def discard_pending(self) -> None: ...
    def close(self) -> None: ...


class TaskController:
    def __init__(self, operation: OperationAdapter, *, report, check_context=lambda: None,
                 changed=lambda: None):
        self.operation = operation
        self.report = report
        self.check_context = check_context
        self.changed = changed
        self.busy = False
        self.closed = False
        self.needs_reset = False
        self.issues = ()

    def _report(self, issues, action=''):
        self.issues = tuple(issues)
        if action and any(issue.blocking for issue in self.issues):
            self.report(tuple(replace(issue, action=action) if issue.blocking else issue
                              for issue in self.issues))
        else:
            self.report(self.issues)

    def _error(self, error, action=''):
        self._report(error.issues if isinstance(error, ValidationFailure)
                     else (Issue(str(error)),), action)

    def validate(self):
        """Non-mutating validation for action availability. Do not flush here."""
        if self.closed or self.busy:
            return False
        try:
            self.check_context()
            self._report(self.operation.validate())
        except Exception as error:
            self._error(error)
        return not any(issue.blocking for issue in self.issues)

    def apply(self):
        return self._apply('Apply')

    def _apply(self, action):
        if self.closed or self.busy:
            return False
        self.busy = True
        try:
            self.changed()
            self.check_context()
            # If reset failed after a successful commit, never commit twice.
            if not self.needs_reset:
                self.operation.flush()
                self._report(self.operation.validate(), action)
                if any(issue.blocking for issue in self.issues):
                    return False
                if self.operation.commit() is not True:
                    raise ValidationFailure(Issue('The operation was not applied. Inputs are retained.'))
                self.needs_reset = True
            self.operation.reset_after_apply()
            self.needs_reset = False
            self._report(())
            return True
        except Exception as error:
            if self.needs_reset:
                self._report((Issue('The operation was applied, but resetting the task failed: '
                                    + str(error) + '. Retrying will only reset the task.'),), action)
            else:
                self._error(error, action)
            return False
        finally:
            self.busy = False
            self.changed()

    def done(self):
        task = getattr(self.operation, 'task', self.operation)
        planes = getattr(task, 'plane_session', None)
        if planes and planes.child:
            return planes.child.shared.controller.done()
        if self.closed or self.busy:
            return False
        try:
            pending = self.needs_reset or self.operation.has_pending()
        except Exception as error:
            self._error(error, 'Done')
            return False
        if pending and not self._apply('Done'):
            return False
        return self._close(discard=False)

    def cancel(self):
        if self.closed:
            return True
        if self.busy:
            return False
        return self._close(discard=True)

    def _close(self, *, discard):
        task = getattr(self.operation, 'task', self.operation)
        planes = getattr(task, 'plane_session', None)
        if planes and planes.child:
            return planes.child.reject()
        if planes:
            planes.cancel()
        self.busy = True
        try:
            self.changed()
            if discard:
                self.operation.discard_pending()
            self.operation.close()
            self.closed = True
            return True
        except Exception as error:
            self._error(error, 'Cancel' if discard else 'Done')
            return False
        finally:
            self.busy = False
            self.changed()
