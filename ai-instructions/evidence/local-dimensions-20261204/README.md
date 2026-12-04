# Sketch-local dimensions — December 4, 2026

Implemented, built and installed following the owner's “Approved implement.”
The approved three-column preview was companion session `d6fbe000467c`, fingerprint
`9fd589875f80f6a8fba7c952402b7c5a309f1c559c5cb53337c2d8527a3db2ca`.
Direct screenshot approval in chat is authoritative; companion approval state was
not set on the owner's behalf. This delivery replaces the illustrative prototype
with native constraint identity, expression, copy and Qt/Coin integration.

## Delivered behavior and compatibility

- Stable local dimension IDs use L for linear dimensions, D for diameters, R for
  radii and A for angles. One serial sequence counts only dimensions. IDs persist
  through deletion of unrelated constraints, reordering, Undo/Redo and save/reopen.
  Deleted serials are not reused. Leaders show the complete `L3 = 15 mm` label.
- The native sketch Constraints task contains three columns: read-only local ID,
  optional shared name and value/expression. Local formulas such as `0.10 * L1`
  store native canonical constraint paths. Published sketch outputs can retain
  local formulas while exposing a shared name across sketches in the document.
  The source dimension controls the published value; it is not a circular VarSet
  input. Measured dimensions retain their native read-only value behavior.
- Names matching `[A-Za-z][0-9]+` are reserved for automatic IDs. New variable
  creation, renaming and publication use existing centralized validation. Legacy
  names retain their canonical bindings and stay qualified where ambiguous.
- Independent Carbon Copy remaps internal formulas into the destination sketch,
  including nonempty destinations and flipped supports. Linked copy remains an
  explicit choice. Independent/whole-sketch copies do not duplicate newly created
  shared publication names. Explicit external formulas remain external.
- General > Language and Number Format offers Horizontal / Aligned with
  measurement. Complete labels, text bounds and picking rotate together. Existing
  orientation remains until an explicit choice. Apply persists and Cancel discards
  pending changes. Local leaders/table are enabled in Plus task mode.

Native XML adds `DimensionSerial` on each constraint and `nextDimensionSerial` on
the constraint list. Older files receive deterministic IDs without changing their
geometry or native references. The counter is included in transaction snapshots.
Older executables can ignore these additional XML fields but will not preserve
the new identity contract if they resave files. Native `carbonCopy` accepts an
optional third `independent` argument, default false for existing callers.
New publication metadata identifies its publishing sketch; existing metadata is
accepted. Referenced dimension deletion is rejected before native reindexing can
retarget local consumers. Existing native cycle/unit/dependency checks remain.

## Installed verification

The native build completed with exit code zero: [build transcript](build.txt).
All **62 unique installed acceptance checks passed**: 61 in the
[grouped run](installed-grouped-tests.txt), and one
[fresh-process measurement viewer run](installed-viewer-tests.txt).
The grouped viewer test also fails on the unchanged prior installed app:
[baseline reproduction](baseline-grouped-tests.txt). This is a documented
test-order limitation, not a claim that the unpartitioned suite passes.
The final staged targeted run passed [19/19 checks](staged-targeted-tests.txt).

Acceptance covers local formulas, typed/stable IDs, Undo/Redo, persistence,
deletion protection, unknown/self/cyclic references, shared formula consumers,
legacy reserved references, measured local dependencies, independent/linked/
flipped/nonempty/whole-sketch copies, native table edits, invalid shared names,
dimension dialogs and existing variable/reference workflows.

A fresh installed process reopened the synthetic saved `.cadprt`, changed the
chord to 150 mm and obtained 15 mm / 42 mm. A whole-sketch duplicate then changed
independently to 100 mm / 10 mm. Shared publication stayed unique. Native Carbon
Copy independent, linked and cancel choices passed:
[reopening results](installed-reopen-result.json).
The native Preferences dialog verified Apply and Cancel, and its saved user.cfg
persisted orientation 0. [Validation summary](validation-summary.json).

Initial reopening harness attempts used the wrong `.FCStd` extension (Plus saves
`.cadprt`) and selected a hidden prior dialog on the second chooser iteration.
Both harness defects were corrected; the final fresh process passed. No product
changes were needed for those harness failures.

The screenshots below are actual installed native UI. The wing outline is a
schematic illustration with construction dimensions; it is not a fully constrained
parametric airfoil. Native viewport `saveImage` output and Qt widget captures were
inspected. A whole-window grab with software-GL framebuffer artifacts is excluded.

| Installed screen | Direct screenshot |
| --- | --- |
| Three-column dimensions | [Table](table.png) |
| Local ID and optional shared variable editor | [Editor](editor.png) |
| Horizontal dimension labels | [Horizontal](horizontal.png) |
| Labels aligned with measurement | [Aligned](aligned.png) |
| Orientation beside units | [Preferences](units-setting.png) |

## Installation and reproduction

[Installation manifest](install-manifest.json) verifies 13 installed payloads:
eight Python modules/tests and five native binaries. Source/build/installed script
hashes and build/installed binary hashes match. Owner user.cfg, system.cfg, launcher
and desktop shortcut hashes are unchanged. No owner CAD document was used.
Restart FreeCAD Plus to load native and Python changes together.

The runtime remains `C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus`.
Rollback payloads remain under `validation/local-dimensions-20261204/rollback`.
This uses the established current-user runtime; the historical GAMING-PC paths in
AGENTS.md are unavailable. Generated validation uses isolated profiles and bounded
processes, with a 90-second inactivity timeout and 240-second hard deadline.

The retained harness uses that runtime. From this evidence directory, run
`python run.py installed TestLocalDimensions.LocalDimensions,TestVariables.TestVariables,TestReferenceVariables.TestReferenceVariables`
with `MEASURE_RUNTIME=app` and
`MEASURE_EXCLUDE_TESTS=TestVariables.TestVariables.test_sketch_formula_popup_and_measurement_viewer`.
Then clear the exclusion and run that single test in a fresh process. `visual`
captures the native screens and saves a synthetic part; `reopen <part-path>` checks
its persisted formulas and copy choices. `tests` uses repository Python sources
over the selected native runtime. Runtime output belongs outside the checkout.

Publication is tracked by the implementation commit on
`codex/freecad-1.1.4-baseline` and verification of the same branch on `origin`.
The unrelated untracked `project.previewfirst.json` is excluded from the commit.
