# Pattern projection links and measured pattern inputs — November 29, 2026

The owner requested fixes for projections losing their links after a sketch
pattern edit, and for an already-published `tine_span` variable being rejected by
the pattern task in the same sketch. These are corrections to existing workflows.

## Projection identity

Rebuilding a pattern can change the wire-healing suffix of an exposed sketch
element name while leaving the original curve's persistent identity unchanged.
The old native lookup treated the changed public name as a missing curve. A
disposable copy of the reported model reproduced 72 missing projections after a
pitch edit; the eight original input projections still worked.

Native sketch lookup now recovers a missing public name only when exactly one
currently exposed edge or vertex matches the original persistent geometry
identity. It retains the saved reference key and dependent ExternalGeo IDs.
Deleted or ambiguous curves remain missing; there is no nearest-curve or stale
edge-index substitution.

## Same-sketch measured pattern inputs

`tine_span` already evaluated in the formula editor. Acceptance failed because
native validation allowed measured references only for constraint targets, while
pattern dimensions use owned quantity properties. Exact linked-pattern recipe
inputs now participate in the same phased native dependency solve as dimensional
constraints. Measurements are evaluated before consuming patterns, including
measurements of earlier patterns. Circular feedback remains rejected and rolled
back. Native typed properties, expression links, units and stable variable
identities are retained.

## Verification and installation

- Baseline native regressions reproduced both reported failures.
- Staged: 89 full-suite tests, the added angular-input regression, and the final
  15-test reference-variable suite passed.
- Installed combined suite: 89/90 passed twice. The existing measurement-viewer
  test could not pick its annotation in the combined run, but passed alone.
  Both combined logs and the isolated check are retained; this is an unresolved
  GUI test-order/visibility limitation, not a clean combined-suite pass.
- Final installed reference-variable and ordinary-variable suites: all 44 tests
  passed together, including that measurement-viewer test and the added indirect
  formula-edit feedback regression.
- Native task creation, Apply, edit/reopen and unchanged Cancel passed. Coverage
  includes pitch/count/direction edits, source changes, chains, angle conversion,
  cycle rejection, variable rename, save/reopen and Undo/Redo.
- Disposable model checks verify pitch/count/reverse changes preserve projection
  identities, with no missing references or geometric mismatches. Reopening and
  recomputing a previously broken saved copy restores all 72 original links.
  Actual deleted geometry remains missing in the synthetic native regression.
- Six payloads match build/staged/installed hashes. Owner settings and desktop
  shortcut hashes are unchanged. The existing shortcut still targets the existing
  launcher and runtime directory. Native build completed successfully.
- Owner model files were not modified. Model copies and full geometry dumps are
  excluded from this evidence and source control; only sanitized result counts
  are retained in `model-checks.json`.

Save work and restart FreeCAD Plus to load the changed native module. Reopen and
recompute affected documents to recover surviving source-curve links. Genuinely
deleted source geometry cannot be recovered by this fix.

Publication is recorded by the Git commit containing this evidence and verified
against the configured origin branch after pushing; no release is created.
