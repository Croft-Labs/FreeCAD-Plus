# Audited handle corrections — December 6, 2026

The owner authorized implementation of **all fixes** in the
[handle audit](../handle-audit-20261206/README.md). The scoped Python update is
installed in the existing FreeCAD Plus app. Save work and restart Plus to load it.
The separate sketch-operation header preview is not part of this update.
Source preservation was checked against baseline `bf2564a9a8066767906579139c95a6005457e519`.

## Changes and preservation

| Audit finding | Correction |
| --- | --- |
| Fillet/Chamfer pointed away from the solid | Derive perpendicular directions into the trimmed adjacent faces, using local surface probes rather than a solid-center guess. Convex, concave, curved and non-right-angle fixtures are covered. |
| Grip at a circular edge's center; no dimension tracking | Use an actual point on the curve. Position the handle at the current setback, with the fillet's face-angle correction. One radius handle is retained. |
| Continued fillet selection order | Reuse the existing read-only ridge/chain analysis to locate the profile-owning edge. Lower edge alone and either ordering of both selected edges have the same handle; upper-only remains local. Saved selection and the continuation evaluator are unchanged. |
| Chamfer lacked independent controls | Two distances has two distance handles. Distance and angle has a distance and angular handle. Flip exchanges the supporting-face association; equal distance keeps one control. |
| Use all edges had no handle | Resolve a representative eligible sharp edge even with an empty explicit reference list. |
| Extrude lacked taper controls | Restore a separate taper handle for each applicable length side, independently of length-field locking. Positive taper follows the existing outward-expansion convention, including reversed Solid/Sheet cases. Length, oblique measurement and symmetric calculations are unchanged. |
| Reversed/second-side arrows disagreed with increasing values | Reverse only the shared arrow graphic for negative drag scales. Preserve the existing signed numerical mapping for Revolve, whole-body Polar Pattern and Sketch Linear/Circular/Radial Patterns. |
| Shell lacked thickness control | Add one draft-only, reversible thickness handle at the selected face boundary. Keep Shell's existing workflow and evaluator. |
| Fixed model-unit graphic size | Size shared arrows/cones from the camera and viewport, including portrait viewport adjustment. A side-on linear arrow spans approximately 49 logical pixels through the tested tenfold zoom. Angular arc length adapts while its operation radius and drag mapping remain unchanged. |
| Inward controls could lose clicks to the solid | Use the native gizmo's `SHAPE_ON_TOP` pick style inside the handle branch. Actual viewport dragging now reaches controls overlapping solid faces. |

The shared `handle_geometry` helper is presentation-only. No calculation module,
feature schema, persistence recipe, C++ source or native executable changed.
The BRep preview `geometry` and `branch` functions are AST-identical to baseline;
source colors, edge visibility, transparency, preview palette and camera preferences
are not changed by handle drawing. Formula/measurement locks remain authoritative.
Callbacks and sizing timers are released on task/document close.

## Verification

- **14 final source tests passed**, including real mouse drags for Fillet,
  Extrude, Revolve and Helix: [results](source-final-result.json),
  [test details](source-final-tests.txt).
- **34 installed tests passed**, normal process exit, no failures/errors/skips:
  [results](installed-result.json), [test details](installed-tests.txt).
  This includes all new audit regressions, the four real mouse drags, measured
  projected arrow sizing, geometry parity for main/secondary tools, formula locks,
  source appearance, document cleanup, sketch draft behavior, and the complete
  fillet-continuation suite (selection, persistence, Undo/Redo and failure highlights).
- A broader candidate run exercised **111 tests: 107 passed and four mouse
  checks failed** before the final on-top picking and test-projection corrections.
  [Original results](source-broad-before-corrections-result.json) and
  [details](source-broad-before-corrections-tests.txt) are retained, not relabeled
  as a clean run. All four mouse checks pass in both final source and installed
  runs. The entire 111-test suite was not repeated after those final corrections.
- The mixed-run mouse misses were also affected by task-panel widths: FreeCAD
  1.1's `getPointOnScreen` uses an unadjusted view volume. The test helper now
  uses Coin's rendered projection, including its portrait adjustment; production
  handle sizing uses that adjustment too. See the primary
  [Coin camera implementation/documentation](https://github.com/coin3d/coin/blob/master/src/nodes/SoCamera.cpp#L252-L286).
  Fixture focus and cursor positioning are explicit. No native camera API was changed.
- Existing delayed Formula-widget cleanup warnings and the already documented
  native visibility-observer access-violation diagnostics can still appear in
  broad geometry tests. The final hosts exit normally; this is not a claim that
  these unrelated application-wide issues are fixed. Retained
  [installed process output](installed-process.txt), [fault trace](installed-fault.txt)
  and the [earlier baseline diagnosis](../secondary-panels-20261206/README.md#pre-existing-diagnostic-limits)
  distinguish them from the handle corrections.
  The capture host also retains the previously observed Coin/SWIG wrapper leak
  warning; no warning-free cleanup claim is made.

Fixtures are synthetic, use isolated profiles and do not open or edit owner
documents. Arbitrary topology, every camera angle and every possible mouse
gesture are not exhaustively certified by this suite.

## Installation and actual captures

CMake module staging includes the new helper and regression module:
[configuration](configure.txt), [staging](stage.txt).
[The installation manifest](install-manifest.json) verifies eight source/staged/
installed files, 24 unchanged evaluator/support modules, and unchanged executable,
launcher and desktop-shortcut hashes. Rollback copies are retained under
`C:/Users/dgium/Documents/__Apps/FreeCAD/handle-fixes-validation/installation-backup`.
No native rebuild, new app clone, shortcut replacement or owner-session restart
was performed.

These are actual installed-app viewport exports, with separate real Qt task-form
captures. They are not mockups; labels are outside the app images. The Shell
image retains its pre-existing presentation because this task adds its missing
handle, not a full workflow migration. [Capture states](capture-result.json).

| Operation | Viewport | Task form |
| --- | --- | --- |
| Fillet, inward radius | [Image](Fillet-inward.png) | [Form](Fillet-inward-panel.png) |
| Fillet, circular rim | [Image](Fillet-circular-rim.png) | [Form](Fillet-circular-rim-panel.png) |
| Chamfer, two distances | [Image](Chamfer-two-distances.png) | [Form](Chamfer-two-distances-panel.png) |
| Chamfer, distance and angle | [Image](Chamfer-distance-angle.png) | [Form](Chamfer-distance-angle-panel.png) |
| Extrude, two taper sides | [Image](Extrude-two-sided-taper.png) | [Form](Extrude-two-sided-taper-panel.png) |
| Reversed Revolve | [Image](Revolve-reversed.png) | [Form](Revolve-reversed-panel.png) |
| Shell thickness | [Image](Shell-thickness.png) | [Form](Shell-thickness-panel.png) |
| Reversed Polar Pattern | [Image](Polar-pattern-reversed.png) | [Form](Polar-pattern-reversed-panel.png) |
| Sketch Linear Pattern, two directions | [Image](Sketch-linear-two-directions.png) | [Form](Sketch-linear-two-directions-panel.png) |
| Reversed Sketch Circular Pattern | [Image](Sketch-circular-reversed.png) | [Form](Sketch-circular-reversed-panel.png) |

The retained `run.py`/`run.FCMacro` use the construction validation host with
`CONSTRUCTION_SOURCE=1` for source or `0` for installed modules and
`CONSTRUCTION_TESTS` for the explicit unittest list. `run_capture.py` and
`capture.FCMacro` reproduce the installed captures. `install.py` is the scoped
backup/hash-check installer; these scripts are evidence, not startup hooks.
