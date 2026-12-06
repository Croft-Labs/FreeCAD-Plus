# SPDX-License-Identifier: LGPL-2.1-or-later
"""Explicit ordered collectors, independent of ambient/native selection."""


class ReferenceCollector:
    def __init__(self, *, key, canonical=lambda ref: ref, validate=lambda ref: None,
                 multiple=True, changed=lambda refs: None):
        self.key = key
        self.canonical = canonical
        self.validate = validate
        self.multiple = multiple
        self.changed = changed
        self._refs = []

    @property
    def references(self):
        return tuple(self._refs)

    def replace(self, refs):
        """Validate a complete replacement before mutating accepted inputs."""
        accepted = []
        keys = set()
        for raw in refs:
            ref = self.canonical(raw)
            self.validate(ref)
            key = self.key(ref)
            if key not in keys:
                accepted.append(ref)
                keys.add(key)
        if not self.multiple and len(accepted) > 1:
            raise ValueError('This reference field accepts one item.')
        self._set(accepted)

    def pick(self, raw, *, remove=False):
        """Click adds once/replaces single input; Shift-click only removes a match."""
        ref = self.canonical(raw)
        key = self.key(ref)
        if remove:
            # Removal remains possible after a formerly accepted input is invalid.
            self._set([old for old in self._refs if self.key(old) != key])
            return
        self.validate(ref)
        if any(self.key(old) == key for old in self._refs):
            return
        self._set(self._refs + [ref] if self.multiple else [ref])

    def remove(self, indices):
        indices = set(indices)
        self._set([ref for index, ref in enumerate(self._refs) if index not in indices])

    def clear(self):
        self._set([])

    def _set(self, refs):
        if tuple(map(self.key, refs)) == tuple(map(self.key, self._refs)):
            return
        self._refs = list(refs)
        self.changed(self.references)
