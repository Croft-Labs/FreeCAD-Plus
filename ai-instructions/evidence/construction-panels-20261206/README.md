# Construction and sketch shared panels — December 6, 2026

The owner authorized continuing the shared-library migration with Plane creation /
editing, Sketch placement, Projection, Intersection, and Sketch Linear/Circular
Patterns. The earlier instruction to stop after secondary modeling is superseded
for this explicit batch. The existing migration approval waiver remains in force.

## Preservation contract

Only these five command-entry modules opt into new adapters. Plane/Sketch placement
retain the existing `planes` / `sketch_placement` validation, placement, quantity
metadata and transaction services. Projection and Intersection retain native linked
external geometry and their existing save paths. Pattern retains native Sketcher
picking, linked/constraint modes, Advanced options, independent conversion, group
identity, geometry generation and constraints. Main/secondary modeling tools and
all unselected tasks retain their installed paths. No C++ or solver changes.

The shared `task_panel.session` composition uses the existing lifecycle, geometry
collectors, formula editors, section errors, preview cache, resources and native
dimension handles. It supplies independent result/input layers to construction and
embedded sketch hosts. It registers no global behavior merely by import.

- Bottom Done/Apply/Cancel; Apply stays open and resets accepted geometry; Done
  does not duplicate the previous Apply; Cancel preserves completed Applies.
- New Sketch Done retains its native create-and-enter-drawing handoff. Apply
  creates a placed sketch and stays in the placement collector. Editing changes
  the same sketch and preserves its geometry. Existing native drawing owns the
  new-sketch transaction on Done, as before.
- Names stay on Plane/Sketch placement, which create History features. Projection,
  Intersection and sketch patterns remain sketch-internal linked geometry/groups;
  no invented standalone History object or new naming schema is introduced.
- Physical dimensions reuse formulas, units, measurements and variables. Pattern
  counts and direction-vector components retain their existing non-length controls.
- New construction sheets / external curves are blue with contrasting boundaries;
  pattern copies are purple. Plane preview's local orange frame, global axes,
  source appearance and camera/navigation are preserved. Meaningful dimensions
  use red handles that change drafts only and respect formula/measurement locks.
- Overlay/result/off/manual modes retain selected inputs independently of focus
  and evaluation success. Projection preview calls native `addExternal` in an
  isolated scratch document with copied sources and matching projection settings.
  It does not add temporary geometry to the edited sketch. Intersection uses its
  existing section evaluator. Pattern preview uses its existing geometry generator.
- Saved model schemas, calculation modules and persistence services are unchanged.
  [Preservation hashes](preservation.json) cover 41 calculation/support/previously
  migrated workflow files against the committed and installed baseline.

## Verification and delivery

- [144 scoped source checks](source-acceptance-result.json) passed, including the
  existing placement, projection, linked/constraint pattern and shared-library
  checks. [Exact selection and exclusions](suite.json).
- [Eight final source checks](source-final-3-result.json) passed after the last
  presentation and cleanup fixes. They cover forward/backward drag handles,
  section errors, native preselection, failure highlights, Intersection source
  updates/save-reopen/body frames and an actual native viewport mouse pick.
- [17 installed checks](installed-final-result.json) passed: all 13 new migration
  acceptance methods plus four existing Intersection checks. This run loads the
  installed package, not the checkout. It also captures all six workflows in
  overlay and final-result modes and asserts a valid result and retained inputs.
- CMake module-only build/install staging passed. [Installation hashes](install-manifest.json)
  verify all ten source/staged/installed Python files. Scoped rollback originals
  remain in the workspace validation directory. The executable, launcher script
  and existing desktop shortcut are unchanged. [Shortcut target](shortcut.json).
- [41 preservation hashes](preservation.json) match the baseline commit, checkout
  and installation for calculation/support/previously migrated workflow files.
  No C++ build, model schema change, owner document edit or owner preference change.

The final checks caught a real Intersection lifecycle defect: the adapter retired
the old preview by deleting its timer, and native task exit attempted to delete it
again. That left a closed task registered and broke the next open/viewport pick.
The adapter now stops the retired drawing timer and leaves its single deletion to
the native host. Repeated exit/reopen and the unchanged native mouse-pick test pass.
This is a task lifecycle correction; intersection calculations remain unchanged.
The installer also caught a missing Projection entry in CMake staging before any
application file was copied; its selected command module is now explicitly packaged.

### Broad-audit limits

The unfiltered initial audit was **not green**: 166 tests, 27 failures and two
errors ([receipt](regression-1-result.json), [details](regression-1-tests.txt)).
Running the 28 affected old tests in the unchanged installed baseline reproduced
11 failures and two errors ([receipt](baseline-failures-result.json)). These include
old repeat-click toggle expectations, old numeric-focus tests, duplicate component
names in import fixtures, Move behavior and a viewport icon hit test. They were
not repaired by changing unrelated model code.

Twelve further legacy UI assertions inspect replaced classes/layers/default text
or assume synchronous preview updates. Their migrated interaction equivalents are
tested in `TestConstructionPanels`; the old tests themselves were not rewritten.
The scoped run excludes these 25 cases explicitly, rather than claiming the whole
legacy suite passes. Three other original failures were corrected and are included
in the passing scoped run. The additional Intersection mouse-pick regression found
in the final pass is fixed and passes unchanged in the installed run.

The retained harness was executed from
`C:/Users/dgium/Documents/__Apps/FreeCAD/construction-panel-validation`, beside this
checkout, with isolated `FREECAD_USER_HOME`/data/temp and `-u`/`-s` profiles. `run.py`
and `run.FCMacro` document the commands; `CONSTRUCTION_SOURCE=1` selects source,
`CONSTRUCTION_TESTS` selects unittest names, and `CONSTRUCTION_CAPTURE_AFTER_TESTS=1`
adds native captures. Restore that workspace layout when reusing these receipts.
The owner's running application is not hot-reloaded or closed. Save work and
restart **FreeCAD Plus** with its existing shortcut to load the installed update.

## Direct native screenshots

These are actual native viewports and complete Qt forms combined with labels
outside the interface, using identical synthetic shapes and operations. **Before
means pre-migration FreeCAD Plus, not unchanged upstream FreeCAD.** The disposable
profile's theme is not a change to the owner's theme. No mockups or dashboard links.

| Workflow | Before Plus | Installed overlay | Installed final result |
| --- | --- | --- | --- |
| Plane | [Before](before/Plane.png) | [Overlay](installed/Plane.png) | [Result](installed/Plane-final-result.png) |
| Sketch placement | [Before](before/Sketch-placement.png) | [Overlay](installed/Sketch-placement.png) | [Result](installed/Sketch-placement-final-result.png) |
| Projection | [Before](before/Projection.png) | [Overlay](installed/Projection.png) | [Result](installed/Projection-final-result.png) |
| Intersection | [Before](before/Intersection.png) | [Overlay](installed/Intersection.png) | [Result](installed/Intersection-final-result.png) |
| Sketch Linear Pattern | [Before](before/Linear-pattern.png) | [Overlay](installed/Linear-pattern.png) | [Result](installed/Linear-pattern-final-result.png) |
| Sketch Circular Pattern | [Before](before/Circular-pattern.png) | [Overlay](installed/Circular-pattern.png) | [Result](installed/Circular-pattern-final-result.png) |
