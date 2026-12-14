# Step 1 follow-up · Portable independent copies

The existing 149 independent file and collection cases passed in the
installed FreeCAD Plus app on December 14, 2026. An additional test during
PLM integration exposed an absolute path left by native Save Copy. The old
round-trip test ran before moving the directory, so it missed that case.

The independent copy service now uses Save Copy for its private input
only. It saves the edited intermediate beside its final destination to
write native relative links, verifies the copy and exclusively publishes
it. The original owner and children stay unchanged. The native Save Copy
command itself is unchanged.

The new test moves the folder containing a fork and its M5 child before
reopening. It verifies the physical path and the child's permanent ID.
All 18 independent-file and seven collection panel tests passed both
staged and [installed](installed.txt) after this fix. Earlier unrelated
baseline failures remain tracked in [the broader comparison](../parts-collections-phase9/README.md).

The [manifest](installation.json) matches the local recovery directory
`../rollback/pre-portable-copy-786f94e46b` relative to the repository.
With FreeCAD closed, check the installed hashes before restoring the two
backups. Later PLM versions may rely on the new optional display-name
argument, so roll back those dependent updates first. Existing copies
are never rewritten automatically.
