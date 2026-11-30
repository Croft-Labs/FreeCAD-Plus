# External projection groups — November 29, 2026

Owner approved the direct Qt proposal screenshots with “implement”. The preview
scope, capture fingerprint and chat approval are recorded in TASK_PANEL.md.
Preview-prefixed images are simulations. Native installed captures are separately
labeled; no dashboard approval state was written on the owner's behalf.

## Implementation

- `projection_task` embeds the source collector in the native Sketcher task panel.
  Click adds once, Shift-click removes, and Delete/Remove/Clear affect pending picks.
  Apply commits a group and resets the list; Done applies then closes; Cancel
  discards only the uncommitted edit. Native curve picking stays active.
- Hidden, versioned `ProjectionDefinitions` metadata owns persistent native external
  curve IDs. Edits retain surviving IDs and native source references. Edge, face and
  point inputs retain defining/reference mode and component/occurrence admission.
  Legacy ungrouped projections remain unchanged; Classic documents keep their workflow.
- A display-only projection relationship uses the existing pattern selection path:
  one viewport icon, Constraints row and condensed Elements row. Double-clicking
  reopens the task. These relationships add no equations to the solver.
- Elements Delete removes the projection's curves. Constraints/viewport relationship
  Delete releases them as ordinary editable curves and expands their Elements rows.
  Existing authored constraints and geometry identities are preserved on release.
  Dependency guards reject removal that would orphan references; failed edits abort.
- Native `externalGeometryInfo` reads IDs directly, including points whose Python
  wrapper does not retain geometry extensions. `externalSource` resolves native refs.
  `releaseExternal` retains IDs and remaps constraints before external removal.
- Constraints visibility controls the marker; Elements visibility controls curves.
  Recomputing retained external curves preserves their optional GUI visual-layer
  extension without introducing an App-to-Gui link. Coordinate axes are unchanged.

## Validation

- Built `FreeCADPlusScripts` and native `SketcherGui` with its Sketcher dependency.
- All 17 new staged tests pass: native task lifecycle and selection gestures; marker
  hit testing, selection and double-click editing; both native Delete routes;
  stable identity, source update, face/point input, reference mode, dependency
  guards, Undo/Redo, save/reopen, visibility and source recomputation.
- Broader staged run: 52 tests, 50 pass, two existing inch-pattern failures.
  Both reproduce identically in the unchanged installed runtime before installation:
  `test_dense_inch_grid_defers_labels_and_preserves_chains` parses `0.10 minm`;
  `test_group_pitch_editor_preserves_units` expects `in` but sees an empty unit.
  Baseline and staged failure logs are retained. These are not counted as passes.
- Seven staged fresh-process checks pass: reopening a saved native .cadprt, group
  identity/source recovery, edit/cancel, isolated task layout, subsequent source
  update with stable IDs, and grouped lists. The fixture is synthetic.
- Installation replaces nine verified payloads (seven Python files and two native
  modules). Build, stage and installed hashes match. Protected owner settings and
  desktop shortcut hashes are unchanged. Loaded previous modules are retained for
  rollback; the owner's running session and model files are not modified.

- Installed regression run: **67 tests pass**, zero failures/errors. This includes
  the 17 new cases plus the 50 passing pattern, selection-admission and intersection
  regressions. The two separately reproduced baseline failures above are excluded
  from this installed pass count.
- Reopened the preserved desktop shortcut: target `Launch FreeCAD Plus.bat`, empty
  arguments, working directory at the external FreeCAD-Plus runtime root. Its
  unchanged launcher starts `app/bin/FreeCAD.exe` with the owner-test profile.
- Restart FreeCAD Plus to load both the Python and native modules together.

## Installed native captures

All seven fresh-process checks also pass in the installed runtime. The saved
projection reopens and edits correctly, Cancel leaves IDs unchanged, and source
updates remain linked. These images show the actual installed native widgets and
viewport in an isolated synthetic document.

![Installed External Projection task](projection-task.png)

![Installed Constraints group](listWidgetConstraints.png)

![Installed Elements group](listWidgetElements.png)

![Installed native projection marker](projection-viewport.png)

## Reproduction

`TestProjectionGroups.py` lives in `src/Mod/FreeCADPlus`. Run it inside the built GUI
with `PLUS_TEST_DIR` and an isolated settings profile. Included `tests.FCMacro`
loads named suites from `PLUS_TEST_NAMES`; `scene.FCMacro` performs the second-process
saved-fixture check. The local runner names test directories sN/iN and uses the
external validation runtime. Its scene fixture path refers to the successful s5
producer run. No owner CAD archives are included here.

The native viewport is captured with `activeView().saveImage`. Task and list images
use Qt widget grabs. Whole-window Qt grabs showed OpenGL stipple artifacts in the
software test renderer, so they are not used as visual evidence.
