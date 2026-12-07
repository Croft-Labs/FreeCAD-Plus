# Two-listbox Loft implementation — December 6, 2026

The owner explicitly approved implementing, testing and installing the reviewed
[two-listbox preview](../loft-profiles-preview-20261206/README.md). Guide curves
remain deferred. Companion approval metadata was not changed on the owner's behalf.

## Delivered workflow

Profiles provides Add profile, Remove, Up/Down and drag reordering. At least two
rows remain; new/after-Apply drafts start with two empty rows. Clicking a row
shows its curves in the second checkbox list. Select all, Clear, viewport picks
and Shift-click removal retain independent selections when rows are changed or
reordered. Delete removes the active curve or, above the minimum, a profile.
The source picker uses actual eligible component objects, not preview fixtures.

New grouped inputs must form one connected, non-branching contour per profile.
Solid requires closure; Sheet permits open contours. Native vertex endpoints
remain available. Invalid selections keep their highlights, report section-local
errors and cannot commit. Shared naming, preview modes, visibility ownership,
Done/Apply/Cancel, target behavior and all other Loft options are retained.

## Necessary input adaptation; calculations preserved

The previous input path converted sketch-edge picks into whole-sketch profiles.
That could not express a subset independently for each ordered source. The new
adapter retains the existing `ProfileReferences` source sequence and stores
selected curves in native `LoftCurveReferences` LinkSubListGlobal entries.
`Loft_profile_sizes` partitions that linked list into ordered groups. Native
links provide dependency tracking and element remapping; edge names are not
stored in a separate JSON geometry recipe.

Grouped contours become wires at the existing section-input boundary. The native
PartDesign AdditiveLoft / Part.makeLoft calculations, section compatibility,
target fuse/cut, refine, naming and result validation body are text-identical to
baseline `24e4ab5369fb83db4da51c68cf28e85b68adcc1c`.
Existing whole-profile recipes use the old path until curve selection is edited,
including multi-loop sections with holes. Opening/canceling an old feature adds
no properties. Accepted edits add the optional properties inside the existing
transaction. Source object identity, feature identity, Undo and recompute remain
under the existing save implementation.

`modeling_panels.py` only imports the Loft adapter and adds it to LoftPanel's
inheritance. Other panel classes are AST-identical. The shared renderer,
controllers, fields, geometry evaluators and other operation files are unchanged.
[Preservation receipt](preservation.json).

## Validation

38 distinct native checks cover the new workflow and existing Loft/main-modeling
regressions. Source validation ran the original 35 checks plus three additional
interaction/persistence checks. The installed combined suite passes all 38 with
zero failures, errors or skips. A final eight-check installed Loft run verifies
the final profile-label wording and produces the native captures below.

Coverage includes actual Shift-clicks and Add-profile dialog interaction,
minimum rows, drag/button order, independent subsets, connected/open/branched
curves, multiple groups from one source, face and point profiles, selection
visibility after failures/focus/preview changes, whole-profile geometry parity,
Apply/reset/Done, identity-preserving edits, Cancel, Undo/Redo, moved-source
recompute, native linked-reference save/reopen and legacy holes. Existing checks
also cover targets, Boolean contact, transformed components, downstream faces,
classic/Plus command routing and Revolve/Sweep/Helix preservation.

- [Source regression receipt](source-regression.json), [interaction receipt](source-controls.json), [repeated-source receipt](source-repeated.json).
- [Installed regression receipt](installed-regression.json), [test log](installed-regression.txt).
- [Final Loft receipt](installed-loft.json), [test log](installed-loft.txt), [capture state and loaded module paths](captures.json).

The initial candidate caught a close-time access to a deleted list widget;
closed-state guards corrected it before installation. The initial combined
installed run exposed a synthetic QTest Shift modifier left active by a new
interaction test; sending its matching key release corrected test isolation.
The target/profile cases then passed individually and in the combined suite.
The broad suite also logs queued `Formula.grow` teardown warnings from the
unchanged formula module; those are outside this Loft change and do not fail
the regression assertions. No hosted build or CI run was launched.

## Installed screenshots

These are actual installed native Qt controls and evaluated CAD geometry, not
the earlier prototype. Combined captures place the native viewport beside the
complete task form; headings are outside the app captures. Disposable profile
theme/settings were used without changing the owner's preferences.

- [Solid overlay with selected profiles](solid-overlay.png).
- [Open contour rejected for Solid; selection retained](open-solid-error.png).
- [Open Sheet overlay](open-sheet-overlay.png).
- [Sheet final result](sheet-final-result.png).
- [Uncomposited application window](solid-overlay-window.png).

## Installation

Seven scoped Python files (four production files and three test files) are
installed in the existing FreeCAD Plus `app/Mod/FreeCADPlus` package and match
source hashes. 144 other Python modules, FreeCAD.exe, Part.pyd, PartDesignGui.pyd,
SketcherGui.pyd, launcher and desktop shortcut retain their hashes.
[Installation receipt](install.json). The existing shortcut still launches
`Launch FreeCAD Plus.bat` in the existing FreeCAD-Plus directory.

No native rebuild was necessary. Validation used disposable documents and
isolated configuration files. The owner's open documents/session were not
closed or reloaded. Restart FreeCAD Plus to load the new Python modules.
