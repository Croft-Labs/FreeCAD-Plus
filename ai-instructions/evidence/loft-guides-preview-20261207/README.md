# Guided Loft: UI preview and backend feasibility — December 7, 2026

The owner requested a preview of the current two-list Loft workflow extended with
guide curves, and an assessment of whether a functional backend is possible.
This delivery is **a presentation prototype plus an isolated geometry experiment**.
No production module, installed file, owner document, shortcut or saved Loft was changed.
Implementation and installation are not approved by this request.

## Workflow preview

- [Current and proposed native Qt panels](workflow-comparison.png)
- [No-guides and missing-intersection states](selection-states.png)
- [Proposed complete panel](panel.png)
- [Disconnected guide](disconnected-guide.png)
- [One-guide limitation](one-guide.png)

Keep Profiles and Profile curves unchanged. Add a collapsible **Guide curves ·
optional** section immediately below them. Clicking its list would activate
viewport/History picking; each entry shows how many selected contours it meets.
Selecting a row shows its source and the individual Base/Waist/Top checks.
Remove/Delete and Clear remove collected guides. Failure retains the draft and
identifies the missed selected contour, rather than another curve in that sketch.
Done/Apply are unavailable until the selection and geometry are valid. No guides
uses the existing Loft evaluator. Existing creation/editing, operation/target,
preview, naming, completion and selection colors must be retained on integration.

**Proposed first-release boundary, not a universal Loft rule:** use at least two
guides when guides are enabled. A single guide needs additional boundary generation
or a different algorithm and has not been demonstrated here. The illustrated
closed rectangular profiles have four rails. Open sheets require an appropriately
bounded curve network; closed profiles require seam/patch construction. Simply
intersecting every profile is necessary but not sufficient for a valid network.
Crossing, branching, repeated intersections and inconsistent order need rejection
or explicit correspondence, never silent input changes. Reordering profiles must
preserve the requested order or report an incompatible guide traversal.

The prototype uses real installed Loft widgets and the shared Section,
SelectionList and TaskStatus classes. Guide records and validation states are
fixtures; guide picking, highlighting, geometry evaluation, persistence and
completion callbacks are **not connected**. The nine fixture assertions in
[candidate.json](candidate.json) check presentation state, removal, error retention,
the proposed two-guide minimum and recovery. They are not production acceptance
tests. Both renders use the same disposable light palette, dimensions and three
rectangular profiles. [Baseline receipt](baseline.json). The ordinary Loft volume,
area, face count and sketch geometry/constraint counts were unchanged in both runs.
Labels are outside the captures. Owner settings were not changed.

## Backend feasibility

**Yes, a bounded guided-Loft backend is technically feasible in this runtime. It
is not a parameter that can be added to the current Loft call.**

The current `freecad_plus/loft.py:evaluate` calls native PartDesign AdditiveLoft
for solids and `Part.makeLoft` for sheets. The underlying
`Part/App/TopoShapeExpansion.cpp` uses `BRepOffsetAPI_ThruSections` with section
wires/vertices. The current Plus evaluator provides no guide references.
No-guides calls should remain on that existing path.

For the capability test, an unchanged external algorithm was loaded from an
isolated checkout of [CurvesWB](https://github.com/tomate44/CurvesWB), commit
`304dec2999b252d04a03ce0976675f84b9636c9b`. Its Gordon implementation uses
FreeCAD/Part B-spline operations and NumPy already present in the Plus Python
runtime. No Curves workbench was installed or registered. The actual local test
used FreeCAD Plus 2.0.0 and OCCT 7.8.1; no C++ rebuild was needed for the experiment.

The algorithm builds a surface from two curve families. That can serve a
profile-and-guide UI, provided the adapter constructs a suitable bounded network;
it does not require renaming the user's feature Boundary Surface.

### Observed geometry results

[Actual native geometry comparison](geometry-comparison.png): same profiles and
orange guides, ordinary Loft on the left, guided experiment on the right.
These are rendered BRep shapes, independent of the UI prototype.
The eight unmodified native shape/input files are in [geometry-fixtures.zip](geometry-fixtures.zip).

| Check | Observed result |
| --- | --- |
| Three open sections and three guides | One valid B-spline face |
| Three closed rectangular sections and four corner guides | Four guided side patches plus two caps; one valid closed six-face solid |
| Guide influence | Ordinary sheet missed sampled guide points by up to 6.8224 mm; guided sheet followed them much more closely |
| Solid union and subtraction | Each produced one valid solid with the expected volume change |
| BRep write/read | Valid solid retained volume within 0.00001 mm³ |
| Deliberately displaced guide | Geometric distance queries detected nonzero gaps to all three profiles |
| Already compatible parameters | Direct Gordon builder matched sampled sheet inputs to approximately 4.2e-15 mm |

### Accuracy finding and limits

The first test deliberately required sampled input-to-surface distance below
0.0001 mm. **Automatic fitting failed that check**: approximately 0.001019 mm
for the sheet and 0.001880 mm for the solid. Final [probe.json](probe.json)
retains those failures independently from valid-shape and Boolean results.
No tolerance was relaxed and presented as a strict-accuracy pass.

Inspection found that automatic network reparameterization fits sampled curves;
its approximation error is not returned to the caller as a hard geometric
acceptance bound. Passing `tol=1e-6` therefore does not certify that distance to
the original curves. Production must measure and enforce the application's
geometry tolerance, improve/refine fitting when necessary, and reject an
out-of-tolerance result. Forty-one samples per input curve are evidence for these
fixtures, not a certified continuous maximum-error bound.

The direct builder test first needed fixture parameter ranges normalized to
0..1; the earlier unnormalized harness failed. This is a test-input correction,
not a change to upstream code. The original script import also needed the
already-loaded `freecad` namespace extended to the isolated module directory.

No general assurance is established for arbitrary mixed-edge profiles, holes,
periodic seams, vertex ends, Closed or Ruled mode with guides, tangent/curvature
matching, self-intersecting networks, or more difficult geometry. Existing
profile-only capabilities remain unaffected. Those cases must be separately
implemented and validated or clearly rejected in guided mode.

### Proposed integration path

1. Keep the current evaluator for empty guide selections and legacy saved Lofts.
2. Add a narrow, explicitly selected guided evaluator. Resolve native linked
   profiles/guides in component coordinates; validate connected non-branching
   chains, intersections, order, seams and network boundaries before solving.
3. Build/validate sheet patches; for solid output, sew closed side shells and cap
   supported end profiles. Validate tolerance, shape, solid count and volume.
4. Feed the validated tool into the existing New/Add/Subtract flow. Retain the
   shared preview/cache/lifecycle, selected-input layer and atomic transactions.
5. Add linked guide persistence with a recipe version and no-guide migration
   behavior. Verify source edits, edit/Cancel, Undo/Redo, save/reopen, occurrences,
   downstream references, topology naming and failed-recompute recovery.

The experiment's BRep round-trip does **not** test associative FCStd persistence.
There is no implemented guided feature proxy, schema or migration in this delivery.

The upstream Gordon, B-spline and network-sorter modules declare Apache-2.0;
the imported `nurbs_tools` helper declares LGPL-2.1-or-later. Preserve original
notices and inspect the full dependency/license set when packaging a pinned
dependency. This experiment did not vendor upstream code into FreeCAD Plus.

## Provenance and reproduction

Companion session `3ee79966c0dd`, candidate allowlist `guide_preview.py` only.
Final capture fingerprint:
`28e0fca22791a52ff2335494b1f2b3a46ae9ed8713942e0fddc6c1559d6850d1`.
Inspection: fresh, no scope violations, not approved; no approval state modified.
Production source baseline: `293c009dbc0feaa4e4f3f7a82b41e651e0e153a1`.
The pre-existing untracked `project.previewfirst.json` was preserved.

Original isolated harness: `C:/Users/dgium/Documents/__Apps/FreeCAD/loft-guides-preview`.
Candidate: `C:/Users/dgium/Documents/__Apps/_temp builds/app-render-companion/sessions/3ee79966c0dd/candidate`.
Validation: `C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/validation/loft-guides07`.
Disposable validation files are removed after durable evidence is copied. To
repeat the geometry probe, clone CurvesWB at the recorded revision into this
validation directory first; the preview renderer recreates its own scratch folders.
The Python scripts/macros here are durable copies of that evidence harness, not
installed modules. Their absolute paths describe this machine's reproduction
environment; relocating them requires adjusting those paths.

The main checkout receives evidence and proposal documentation only. The
isolated preview seed repository has no remote; its baseline commit exists only
to support rendering. Durable evidence is committed/pushed in the main project.
No hosted build or test was requested; documentation/evidence push uses `[skip ci]`.
