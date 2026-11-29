# Combined Helix delivery — November 28, 2026

The owner requested the Plus Helix workflow and approved implementation with:
“ensure that the helix dimensions display to the set number of decimal place in
the settings by default, but still allows the user to enter more decimal places.
then implement”. The prior native Qt preview was refreshed in companion session
`62200163513e`, fingerprint
`cd93e901d79df2bf1e568a8c040994e8519dbe04ccf4229757a86ec090aa148c`.
No companion approval state was changed on the owner's behalf. The direct images
below show installed functionality, not the earlier UI prototype.

## Delivered behavior

- One combined Helix task with Solid/Sheet and New/Add/Subtract. Sheet sweeps open
  or closed planar profile curves without caps and is New-only.
- Four native definition modes: Pitch + height, Pitch + turns, Height + turns,
  and Height + turns + growth, including a flat spiral with radial growth.
- Sketch/component axes or a selected straight edge/datum axis, handedness,
  reverse, Refine, native fusion tolerance and Subtract outside behavior.
- Default literals use the primary/secondary decimal preference. At two places,
  Pitch displays `6.00 mm`; entering `6.123456789 mm` retains that value through
  Accept, editing, save/reopen and recompute. Calculated summaries use the decimal
  preference independently. Units and formula bindings use the shared editor.
- Shared targets, preview/update controls, result naming, history display and
  editable errors. Save/edit preserves identities, downstream links and Undo/Redo.
  Imported component features recompute outside the active component edit context.
- Native Additive/Subtractive Helix creation routes to the combined task in Plus
  documents. Plus task cards show one entry; Classic retains native labels.
  Existing native Helix features keep their editor and default solid behavior.

The [task contract](../../ui-ux-specs/TASK_PANEL.md#unified-helix--approved-november-28-2026)
and [architecture](../../ARCHITECTURE.md#combined-helix--november-28-2026) own the
interface and persistence/kernel details. Fillet/Chamfer, Boolean and Copy Part
previews are outside this implementation.

## Verification and installation

- Native PartDesign and PartDesignGui builds passed. The final incremental build
  log is retained in [build.txt](build.txt).
- **77 focused staged checks passed**, zero failures/errors: Helix, dimension
  formulas, unit persistence, history display, Sweep and original native Helix.
  See [test log](staged-tests.txt) and [result](staged-result.json).
- **16 installed Helix checks passed**, zero failures/errors. Geometry subcases
  cover all four modes, solid/sheet, holes, handedness, flat spirals, Add/Subtract,
  outside, noncontact errors, axes, owner transforms and downstream fillets.
  Lifecycle checks cover source updates, expressions, precision, save/edit,
  Undo/Redo, reopen, imported owners, command dispatch and Classic/Plus cards.
  See [installed tests](installed-tests.txt).
- [Installed UI check](installed-ui.json) confirms the actual ribbon button opens
  Solid/New, default `6.00 mm`, acceptance of `6.123456789 mm`, and valid solid and
  sheet previews. [Fresh process check](fresh-process.json) confirms saved value,
  explicit recompute, valid shape, editor reopening and unchanged state on Cancel.
- All **13** source/build/staged/installed payload hashes match. Installation
  changed only scoped scripts and `lib/_PartDesign.pyd` / `lib/PartDesignGui.pyd`.
  [Manifest](install-manifest.json) records payload and protected-file hashes;
  owner settings and desktop shortcuts were unchanged, including after validation.
  Rollback and loaded-module copies remain in the build's `validation/helix28`.
- `FreeCAD Plus 2.0.0.lnk` was reread before and after installation. It still targets
  `C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/Launch FreeCAD Plus.bat`,
  has empty arguments and uses that build root as its working directory. The
  launcher still uses `app/bin/FreeCAD.exe` and `profiles/owner-test`.

Restart an already-running owner FreeCAD instance to load the new native modules.
Validation used isolated profiles and synthetic models; owner documents were not
opened or modified. The unrelated untracked `project.previewfirst.json` is excluded.

## Findings resolved and existing limitations

Initial checks found an imported-owner recompute error and a dimension-action
layout exception. Stored Helix references now validate ownership independently of
the editing context; dimension wrapping uses Qt's base layout accessor for task
sections that expose a layout attribute. The retained initial failure logs are
superseded by the passing final run. A Cancel fixture was corrected to snapshot
visibility before opening the task, rather than during temporary preview hiding.

The first module-level run unintentionally collected imported test fixtures:
147 cases with two failures and two errors. All four reproduce on the unchanged
installed baseline: mesh defaults, two duplicate external-component import
fixtures, and a hidden numeric-field focus expectation. See
[expanded initial log](initial-expanded-tests.txt) and
[baseline comparison](baseline-existing-failures.txt). They remain in the existing
[full regression backlog](../full-regression-20261128/README.md); this delivery does
not claim a clean full suite. Final focused discovery filters cases to the named
modules. Native self-intersection and degenerate geometry limits still apply.

## Direct screenshots — installed functionality

- [Default precision panel](solid-default-panel.png): two decimal places.
- [Extra precision panel](extra-precision-panel.png): nine entered decimal places.
- [Solid geometry](solid-default-geometry.png).
- [Sheet panel](sheet-panel.png) and [uncapped sheet geometry](sheet-geometry.png).
- [Fresh-process edit](fresh-edit-panel.png).

Native task-dock grabs and native `saveImage` geometry exports were visually
inspected. Generic whole-window Qt grabs corrupt this machine's OpenGL viewport;
the capture-only profile used software OpenGL for the geometry exports. The owner
graphics settings were not changed. [Harness](harness) retains the exact test,
build, staging, installation and capture scripts; no owner profiles are included.
