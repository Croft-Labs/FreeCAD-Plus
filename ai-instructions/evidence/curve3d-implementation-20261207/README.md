# 3D Curve and initial 001 numbering — December 7, 2026

The owner approved implementation after reviewing the unified panel, including
the method radios and Straight/Smooth options. **Sketch + Depth** is the exact
requested name. Initial 001 numbering was separately requested for sketches and
3D curves only. The current implementation is installed in the existing Plus
development application; this is not a release or an Expo/EAS build.

## Workflow and geometry

Entry: **Modeling > Surface > 3D Curve**, command `FreeCADPlus_Curve3D`.
One shared task offers Through Points, From Two Sketches, and Sketch + Depth.
Changing the selected method preserves each unfinished input list during that
task. Only the active method is committed. Double-click a saved curve to edit it.
Apply commits once and resets the draft; Cancel cannot undo accepted Applies.

- Through Points accepts ordered linked vertices, arc-length positions on edges,
  and XYZ coordinate points. Native Part/Draft-style interpolation is used for
  smooth curves, with chord-length/centripetal/uniform parameterization. Straight
  output joins the same points; optional closure supports both output types.
- From Two Sketches projects selected sketch edges along their transformed plane
  normals and uses the native surface-section operator. Connected output branches
  are ordered geometrically and offered in a branch selector. Parallel and nearly
  parallel planes, no intersection, and missing branches produce errors.
- Sketch + Depth lifts a selected sketch curve along its plane normal. Positions
  use oriented arc length, and depths are signed. Depth can come from an explicit
  quantity/expression or a linked vertex whose projection lies on the sketch.
  Rational B-spline/Bezier multiplication constructs the lifted curve while
  retaining the sketch projection, including circular arcs. Smooth depth uses an
  interpolated depth law; straight output uses a piecewise-linear depth law and
  a segmented approximation of the resulting spatial curve.
- Segment approximation subdivides B-spline spans until all poles lie within
  tolerance of each chord. Positive rational weights give the convex-hull bound;
  the procedure does not rely only on uniform point samples. A finite subdivision
  budget rejects impractical tolerances instead of silently exceeding them.

Current boundaries are explicit: sketch-based methods accept one selected edge
per sketch (a whole sketch is accepted when it contains one edge). Sketch + Depth
requires an open curve and distinct stations including 0% and 100%. Multi-edge
contour joining, a closed depth law, and arbitrary projection directions are not
included. Smooth two-sketch output retains the native geometry; hard junctions
requiring corner rounding are rejected with guidance to smooth the source or
choose straight output. The tool does not automatically repair Loft guides or
implement guided Loft. Loft must independently validate guide compatibility.

## Shared panel and persistence

`curve3d_task.py` uses PanelUI, native Layers, PreviewController/Scheduler,
TaskController, ResourceScope, Section/SectionErrors, GeometryField and
ReferenceCollector, SelectionList, DimensionFields/FormulaEditor/QuantityNumber,
Names, TaskStatus and CompletionButtons. Native XYZ/depth drag handles are used
only for editable unlinked dimensions. No second expression parser or global
keyboard hook was introduced. Tab/Enter use the common completion controls.

Source eligibility, owned-component transforms, history ordering, context guards,
and dependency checks reuse `planes`, `document`, `modeling`, and `editing`.
Input highlights persist independently of native selection and preview display.
Preview geometry and handles live only in the view's temporary scene layer.
Existing geometry, camera policy, axes, visibility conventions, and unrelated
feature calculations are unchanged. User documents/settings were not opened or
rewritten by validation.

Saved curves are component-owned `Part::FeaturePython` objects with version 1,
JSON method settings, and individual `App::PropertyLinkSubGlobal` source slots.
Individual slots prevent a deleted early source from shifting later recipe
indices. Missing sources clear invalid geometry and expose CurveError while
preserving the remaining links for correction/Undo. Quantity expressions and
measurements use the common typed quantity bindings, retaining FreeCAD mm storage.

Default labels start at **Sketch001** and **3D Curve001**. New sketch identity
allocation starts at Sketch001 in Plus creation paths and native Sketcher/
PartDesign commands. New curve identities start at Curve3D001. Existing saved
identities/labels and explicit custom names are preserved; other feature types
retain their current naming. This implements the staged owner naming rule, not
a migration of old documents or a global rename of every type.

## Verification and installation

Final source checks: 26 passing; final installed checks: 27 passing (including
the additional shared Enter acceptance check). Independent installed reopen
passed. Native Sketcher_NewSketch and PartDesign_NewSketch both produced
Sketch001, and all six captured output states were valid. See the retained test
logs and JSON receipts. Coverage
includes native point interpolation, straight/closed output, duplicate/missing
inputs, oriented edge positions, linked-source movement and Undo/Redo, two-sketch
intersection and segment error sampling, exact projected footprints and depth
stations for spline and rational-arc fixtures, signed depths, transformed linked
depth vertices, endpoint validation, cycle rejection, saved quantity expressions,
method switching, create/edit/Apply/Cancel, manual preview, preselection, scene
cleanup, missing-source slot preservation/Undo, and shared Enter completion.
Affected sketch naming/placement/edit and Plane/Extrude preservation checks are
included. A separate process reopens and recomputes all three saved methods.

The scoped CMake targets SketcherGui, PartDesignGui, and FreeCADPlusScripts built
successfully using the existing native build tree. The generated script target
was refreshed after final Python edits. Installation copies only 12 task/test/
integration Python files and the two rebuilt native GUI modules. The manifest
records matching hashes, a scoped rollback folder, and 270 preserved unrelated
Python modules/executable/launcher files. The existing executable and launcher
were not replaced. Hosted CI was not run under the December rationing rule.

An exploratory broader TestResultNames run failed/stalled at the unrelated native
Part_Fuse dialog case and was stopped; it is **not** counted as passing coverage.
The six directly affected naming/sketch/plane/extrude cases were subsequently
isolated and passed. A capture-only native Sketcher check initially waited on its
normal attachment-choice dialog; the harness was corrected to accept that dialog.
No owner process was stopped. Source and installed test processes use disposable
profiles. Final screenshots, checks, and hashes are durable; temporary validation
profiles/logs are removed after evidence preservation.

## Direct installed screenshots

[Openable curve examples](curve-examples.cadprt) contain saved features for all
three methods, reopened and recomputed in a separate installed process.

These show actual installed controls and actual generated curves, not the earlier
presentation prototype. Captions are outside the captured interface.

- [Through Points — smooth](points-smooth.png)
- [Through Points — straight](points-straight.png)
- [From Two Sketches — smooth](two-sketches-smooth.png)
- [From Two Sketches — straight](two-sketches-straight.png)
- [Sketch + Depth — smooth](depth-smooth.png)
- [Sketch + Depth — straight](depth-straight.png)

The [approved prototype](../curve3d-methods-preview-20261207/README.md) and the
[owner UI contract](../../ui-ux-specs/TASK_PANEL.md#3d-curve--approved-december-7-2026)
remain separate from installed evidence.
