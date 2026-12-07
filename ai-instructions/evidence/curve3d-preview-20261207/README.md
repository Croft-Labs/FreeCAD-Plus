# Separate 3D Curve: existing capability and proposed workflow

December 7, 2026. Requested: show the existing 3D curve tool, if present, and
show how it would adopt the new shared task-panel workflow before guided Loft.

## Existing tool check

Draft workbench already supplies **B-Spline**, command `Draft_BSpline`, shortcut
B then S. Its interpolation accepts noncoplanar XYZ points. Relevant source:
`src/Mod/Draft/draftguitools/gui_splines.py`,
`src/Mod/Draft/draftmake/make_bspline.py`, and
`src/Mod/Draft/draftobjects/bspline.py`.

The native experiment created a valid curve through (0,0,0), (20,12,20),
(8,26,40), and (25,9,60) mm. Their scalar triple product was 18680 mm cubed,
confirming they are not coplanar. Maximum point-to-curve distance was
3.552713678800501e-15 mm. Curve length was 99.92192177156173 mm.

The existing `Points` property stores coordinate snapshots. Moving the second
source profile 5 mm did not change those points or the resulting curve. This
test does not assert that Draft has no placement/attachment support; it verifies
the lack of per-point source association in this construction path.

The baseline capture ran the actual `Draft_BSpline` command and captured its
native input widget. In this isolated installed Plus context, Y/Z labels were
present but their input widgets were hidden; the receipt records visibility.
That observation has not been diagnosed or fixed. The geometry capability was
tested through the native Draft API independently of that UI issue.

## Workflow preview

- [Existing and proposed panels](comparison.png)
- [Actual 3D geometry with proposed panel](candidate/overview.png)
- [Coordinate and point-on-curve definitions](point-definitions.png)
- [Empty and missing-reference states](validation-states.png)
- [360 px panel](candidate/narrow.png)

These are **screenshots of a native Qt presentation prototype**, not an
installed command or an interactive preview delivered to the owner. The curve
in the viewport is real Draft geometry; candidate controls do not drive it.
No production modules, installed files, owner documents, settings, shortcuts,
or approval state were changed. The existing Draft command remains intact.

Proposed entry: **Curves > 3D Curve > Through Points**, independent of Sketcher
and Loft. This preview does not add or relocate ribbon buttons. First scope:

1. Pick an ordered sequence of linked vertices, positions on edges, or free
   coordinate points. Reorder with Up/Down; Remove/Delete or Clear explicitly.
2. Inspect the selected point. Linked coordinates are read-only. A coordinate
   point has editable XYZ with the shared quantity/formula tools.
3. For an edge point, specify a percentage of arc length measured from the
   oriented edge start (proposed persistence semantics, not raw knot parameter).
   Source and edge position determine the point, so it lies on that profile.
4. Choose open/closed and the existing Draft interpolation parameterization:
   chord length, centripetal, or uniform. These change the shape between points;
   the curve still interpolates the listed points.
5. Name and preview the result, then Apply or Done through the shared lifecycle.
   Save a reusable curve feature which Loft or Sweep can reference.

The panel uses the actual shared Section, SelectionList, GeometryField,
ReferenceCollector, QuantityNumber, FormulaEditor, Names, TaskStatus, and
CompletionButtons controls. Final integration must adopt all applicable shared
selection, keyboard, lifecycle, preview, cancellation, and editing behavior.
Full-content captures represent a scrolling task panel, not a verified dock
integration. No changes to Classic viewport rendering or axes are proposed.

For Loft, selecting one linked point on each selected profile contour avoids
requiring the user to manually aim a free-space curve at each profile. Additional
free points can adjust the shape between profiles. Loft must still verify
intersection, order, multiplicity, self-intersection, and surface compatibility;
point interpolation alone does not guarantee a valid guided surface. If a guide
misses a contour, Loft should identify it and offer access to this separate
tool. Resuming a saved Loft draft after that handoff remains implementation work.

## Backend feasibility and remaining work

Reuse the existing Draft/Part interpolation implementation through a narrow Plus
adapter. The demonstrated native solver is already sufficient for a basic 3D
through-points curve. The necessary new behavior is reference resolution and
feature lifecycle, not a replacement spline solver.

Before implementation, define ordered point records with kind, persistent
source subelement/occurrence reference or XYZ expressions, and edge position.
Resolve all records into component coordinates; preserve native FreeCAD mm
storage and unit-aware expressions. Recompute linked points when source geometry
or placements change, and report stale references without silently substituting
old coordinates. Use the project's reference contracts rather than saving labels.

The feature must support editing, transactions/Undo, save/reopen, dependency
cycle detection, component transforms, stable references, and scoped preview
cleanup. Validate distinct points, degenerate/repeated data, closed seams,
invalid edges, and kernel failures before completion. Verify reference movement,
edge reversal semantics, transformed occurrences, Undo/Redo, and reopened models.
Two-point/open and three-point/closed minimum counts in this prototype are UI
states, not sufficient geometric validation. Full 3D sketch constraints,
control-pole editing, tangent/curvature constraints, and automatic Loft repair
are outside this initial through-points proposal.

## Verification and provenance

Both runs passed real native geometry assertions and produced matching geometry
receipts and shared-module hashes. Candidate additionally passed nine UI fixture
checks covering read-only/editable fields, reorder, edge-position visibility,
missing-reference retention/recovery, empty task, and open/closed count states.
These are presentation checks: the two-point fixture uses identical placeholder
coordinates and does not test a real distinct-point validator. Picking, formula
commit, percentage-to-geometry evaluation, save, and completion callbacks are
not connected. Edge-point coordinates displayed in the screenshot are mock data.

The native `scene.FCMacro`, baseline/candidate adapter sources, and JSON receipts
are retained here. `render.py` and `compose.py` preserve the machine-specific
capture recipe; their paths refer to the original workspace harness and scratch
output. They are evidence, not portable installed commands. Recreate that harness
layout or update those paths before rerunning. Disposable profiles and raw logs
are removed after durable evidence is saved.

Companion session: `5a4edd267006`; source seed baseline
`c1a738697b6c681df9d5fd30e1c9fff101668ef2`; exact candidate allowlist
`curve_panel.py`; final fingerprint
`9c7527c77d493ab8aa244186095685f6d5df8fd5341f2a656e8564ac30dc5b4b`.
Final inspection: fresh capture, no scope violations, **not approved**.
Project starting HEAD: `074acdf8fb5f15036b7cca07b1795b0adec999bc`.
Concurrent shared-panel keyboard changes and untracked `project.previewfirst.json`
were preserved and are excluded from this evidence-only change.

Owner approval of the direct screenshots is still required before functional
integration under the preview-first policy. This evidence does not record a
new approved UI contract, implementation, installation, or release.
