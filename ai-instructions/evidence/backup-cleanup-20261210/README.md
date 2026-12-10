# Backup cleanup after successful save and close — December 10, 2026

## Authorized scope

The owner requested: “Make FreeCAD Plus automatically delete the FCBak files
when the model is saved and closed successfully.” This is background file
maintenance with the existing Save/Close controls and prompts unchanged; no
visual prototype or new task panel is applicable. Native save policy, geometry,
archive contents, settings, recovery prompts and unrelated files are preserved.

## Implementation

`freecad_plus.backup_cleanup` installs an application save observer and a GUI
close observer from `InitGui.py`. A completed native save records the canonical
`.cadprt` or `.FCStd` destination and its filesystem identity, size and timestamp.
A new save attempt invalidates the preceding receipt. Save Copy does not grant
cleanup permission for the original or copied model.

The committed GUI document-deletion event retains access to the modified flag.
Application shutdown takes another route: `mainWindowClosed` is emitted only
after native close/save prompts have accepted the exit. Both paths require a
successful save in this session, no unsaved changes or pending transaction, and
an unchanged saved destination. Opening and closing without saving preserves
backups. Failed saves, cancelled closes, discarded edits and changed/missing
saved files retain them. No timer or startup sweep deletes recovery history.

Cleanup matches native BackupPolicy's exact basename, a nonempty dot-free stamp
and case-insensitive `.FCBak` suffix, in the saved model's directory only. It
skips directories/symlinks and ambiguous same-stem `.cadprt`/`.FCStd` models.
Legacy numbered backups and other model basenames are untouched. A deletion
failure warns in the existing console and leaves that backup without blocking
close or preventing cleanup of other matching backups.

## Verification and delivery

- 17 native GUI regressions pass with source-loaded modules and again using
  installed modules in a fresh application process. Coverage includes native
  Save/Close prompts, Cancel/Discard/Save, failed native save, Plus archives,
  Save As/Copy, reopened models, changed/missing destinations, view edits,
  pending transactions, ambiguous names and individual deletion failures.
- Exact saved-model hashes survive cleanup, geometry reopens unchanged, and
  similarly named files, numbered backups and directories are preserved.
- Real application exit removes the clean saved fixture's backups while
  retaining the discarded fixture's backups. Cancelling application exit
  preserves backups for all open models. Source and installed receipts record
  these post-exit filesystem checks separately from the unit-test result.
- Four Python files installed with rollback for replaced files. 298 protected
  scripts, native runtime/settings/launcher/shortcut files have unchanged
  hashes. No native build or owner-model edits were needed. Restart the existing
  FreeCAD Plus app to load the update in an already-running session.
- `git diff --check` passes. Hosted CI is not run under December Actions
  rationing; the relevant push workflows target main/releases, not this branch.

[Source results](source-result.json), [installed results](installed-result.json),
[native test details](installed-tests.txt), [installation receipt](installation.json).
The reusable native macro and scoped installer are retained beside this file.
Temporary profiles and models use the existing installed build's validation
directory; the older GAMING-PC paths in AGENTS.md are unavailable on this host.
