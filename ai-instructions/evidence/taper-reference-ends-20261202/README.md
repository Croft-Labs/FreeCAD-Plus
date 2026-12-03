# Tapered Extrude to a reference plane — December 2, 2026

## Cause and correction

The owner clarified that Up to shape with the XY plane worked without taper and
Length worked with taper, but combining the two reported “Taper requires a Length
end condition.” The unchanged evaluator reproduces that exact message. Native
Pad's reference-end branch ignores TaperAngle, so merely removing the guard would
have silently produced an untapered solid. The native probe shows untapered volume
502.654824574 mm³ versus correctly tapered volume 620.611850485 mm³ for the same
4 mm-radius profile, 10 mm plane separation and 5° taper. See [probe](probe.json).

The geometry correction resolves parallel planar reference ends to a derived
distance on every evaluation, then uses the existing native tapered-length kernel.
The feature still stores Up to face/shape and the original native plane/face link;
the owner's dimensioned Length field is not substituted into the saved recipe.
Moving the profile or stop plane recomputes the result. End offset, custom direction
and length measurement convention remain correct. Actual tapered end area or edge
length is checked against finite face coverage, so widening past a small selected
face is rejected rather than silently extending beyond its boundaries.

This is a backend geometry correction within the existing approved Extrude
workflow. No UI layout, picker, control, color, coordinate graphic or native binary
changed. The Reverse taper buttons remain unchanged. The owning behavior and
boundaries are in [TASK_PANEL](../../ui-ux-specs/TASK_PANEL.md#tapered-reference-ends--december-2-2026-correction).

## Supported boundaries

Solid and closed Sheet profiles support nonzero taper with Up to face/shape when
the stopping face is planar and parallel to the profile. This includes origin XY,
parallel datum/reference planes, finite faces and the first applicable planar
face of a selected solid. New/Add/Subtract, One side/Two sides, holes, offsets and
positive/negative taper are covered. References behind or coincident with the
profile and insufficient finite coverage fail explicitly.

Tilted or curved stopping faces, symmetric tapered reference ends, and nonzero
taper with To first/To last/Through all remain unsupported with specific messages.
Open Sheet taper remains unsupported. Existing zero-taper reference-end geometry
and Length taper are preserved. This is not a claim of arbitrary-surface taper.

## Verification and installation

- Seven new native regression cases cover the XY-plane reproduction for both end
  labels and both output modes/signs, offsets and ignored stale Length values,
  whole-solid nearest-face resolution, actual finite-cap coverage, custom vectors
  with either measurement convention, independent two-sided ends, holes, start
  offsets, explicit invalid limits, native task reversal, saved links, source/limit
  movement, Add/Subtract, Undo/Redo, saved editing, Cancel and reopening.
- Initial focused run found a Compound-wire centroid assumption in Sheet mode;
  using a real profile vertex in the parallel plane corrected it. Source suite:
  54 passes, plus the additional moving-limit/Add/Subtract case passed separately.
- **55 installed tests pass**, zero failures/errors. The one existing unrelated
  `TestSheetExtrude.test_curve_visibility_and_revolve_scope` failure, independently
  reproduced on the unchanged installation during the preceding button delivery,
  remains explicitly excluded. See [installed results](installed-result.json),
  [test log](installed-tests.txt), and the [baseline failure](../taper-reversal-20261202/baseline-visibility-failure.txt).
- The real `PartDesign_Pad` command opened Extrude. Selecting origin XY through
  the active limit field, setting Up to shape and 5° taper, produced a valid preview
  and accepted solid spanning Z=0..10 mm with the correct tapered volume. The
  [installed screenshot](installed-taper-to-xy.png) shows actual controls and saved
  native geometry. It is not a prototype or an untapered stand-in.
- A separate fresh process reopened the saved result, retained the XY link and
  5° taper, moved the source from Z=10 to Z=12 while still stopping at Z=0, and
  verified Reverse taper followed by unchanged Cancel. See [delivery](delivery-result.json)
  and [reopening](reopen-result.json).
- `FreeCADPlusScripts` completed. Only `freecad_plus/extrusion.py` and
  `TestExtrudeWorkflow.py` were installed; source/build/installed hashes match.
  Rollback files are retained. Settings, launcher and desktop shortcut were
  hash-checked before/after installation. See [manifest](install-manifest.json).
  Restart FreeCAD Plus to load the corrected Python evaluator.

## Reproduction and publication

Tests remain in `src/Mod/FreeCADPlus/TestExtrudeWorkflow.py`. Included bounded
harnesses use synthetic documents and isolated settings in the existing external
runtime validation root. `run.py tests` uses source modules, `run.py installed`
uses installed modules. The known visibility failure is included unless its full
dotted ID is provided through `TAPER_EXCLUDE_TESTS`. `limitdelivery` creates the
native result and screenshot; `limitreopen` accepts that run directory as its next
argument. `limitprobe` documents the baseline rejection (on the fixed installation
the expected rejection is naturally absent). Original unrelated untracked
`project.previewfirst.json` remains untouched. Commit/push follows the standing
authorization; the final chat records the remotely verified commit.
