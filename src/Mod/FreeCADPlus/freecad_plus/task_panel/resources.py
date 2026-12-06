# SPDX-License-Identifier: LGPL-2.1-or-later
"""Explicit context and temporary-state ownership. No global registrations."""
from copy import deepcopy


class CleanupFailure(RuntimeError):
    def __init__(self, errors):
        self.errors = tuple(errors)
        super().__init__('; '.join(str(error) for error in errors))


class ResourceScope:
    """Own callback removals/timer stops/preview releases in reverse order."""
    def __init__(self):
        self._releases = []
        self.closed = False

    def add(self, release):
        if self.closed:
            raise RuntimeError('The task resource scope is closed.')
        self._releases.append(release)
        return release

    def close(self):
        if self.closed:
            return
        self.closed = True
        errors = []
        while self._releases:
            try:
                self._releases.pop()()
            except Exception as error:
                errors.append(error)
        if errors:
            raise CleanupFailure(errors)


class TemporaryState:
    """Only explicitly registered properties; adapters own occurrence semantics.

    retain(key) records an intentional user change as the restoration value.
    Rebase after Apply before creating the next draft. Never capture a whole
    document or restore a saved snapshot across a committed model operation.
    """
    def __init__(self):
        self._entries = {}

    def capture(self, key, read, write, *, copy=deepcopy):
        if key not in self._entries:
            self._entries[key] = [read, write, copy, copy(read())]

    def retain(self, key):
        read, _, copy, _ = self._entries[key]
        self._entries[key][3] = copy(read())

    def rebase(self):
        for key in self._entries:
            self.retain(key)

    def restore(self):
        errors = []
        for _, write, copy, value in reversed(tuple(self._entries.values())):
            try:
                write(copy(value))
            except Exception as error:
                errors.append(error)
        if errors:
            raise CleanupFailure(errors)


class ContextGuard:
    """The adapter supplies stable document/component/occurrence/view identity."""
    def __init__(self, current, alive=lambda: True):
        self.current = current
        self.alive = alive
        self.expected = current()

    def check(self):
        if not self.alive() or self.current() != self.expected:
            raise ValueError('The document, component or view changed; reopen this task.')
