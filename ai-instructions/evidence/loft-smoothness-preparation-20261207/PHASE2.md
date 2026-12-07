# Curve compatibility and closed-profile smoothness — isolated Phase 2

Owner authorization: continue curve compatibility and closed loft smoothness in the isolated branch without interfering with the concurrent implementation. All code and evidence remain in this preparation directory on `codex/loft-smoothness-preparation`. There are no changes to production modules, packaging, UI, shared CMake files, installed app files, the owner process, or the other checkout. Tests use independent headless processes/profiles and the existing native runtime, not the owner's GUI or build tree.

## What changed

| Component | Implemented behavior |
| --- | --- |
| `exact_splines.py` | Bounded Bernstein arithmetic, native rational-curve decomposition, exact products/composition, one-sided derivative checks and native export |
| `curve_compatibility.py` | Native crossing discovery, ordered-network validation, automatic reversals, open trimming, closed seam rotation, a common crossing grid and monotone piecewise cubic reparameterization |
| `closed_network.py` | A single rational Gordon network with periodic cardinal functions around closed profiles, common-denominator construction, bounded native face splitting and planar-capped solid construction |
| `segmented_curve_fit.py` | Separate opt-in cubic approximation for nonrational degree-one curves; preserves required crossings and checks a control-hull error bound against every source segment |
| `advanced_probe.py` | Eight native check groups, including solids, booleans, saved 3D curves and live headless Sketcher geometry |
| `review_probe.py` | Fresh-process BRep validity and oriented-normal audits on actual shared edges, plus a scientific comparison plot |

The exact path composes rational curves with a monotone parameter map; it does not fit a point cloud. It also equalizes compatible one-sided speeds at geometrically smooth source knots. A C0 knot-basis label therefore no longer automatically rejects a smooth curve. Real tangent jumps and singularities at the checked locations still reject the exact path.

The closed construction blends the entire cyclic profile network. It uses periodic scalar functions and complete profile curves, so adjacent angular regions share the same solution. This addresses the earlier independent-strip failure rather than masking it with tessellation or display settings. “Closed” here means a closed cross-section; connecting the last profile back to the first along the loft direction is not implemented.

## Quantitative evidence

Results come from native OCCT 7.8.1. Absolute positional units remain millimeters under the FreeCAD exception. [Advanced receipt](phase2/results.json) and [fresh native audit](phase2/independent-review.json) contain full values.

| Fixture | Curve preservation, maximum sampled error | Continuity/native result |
| --- | --- | --- |
| Open network with unequal knot spacing and reversed profiles/guides | 2.85e-14 mm | All internal seam samples below 4.81e-11 degrees; native BOP passes |
| Radial closed network that previously failed | 1.79e-14 mm | Earlier strips reach approximately 1.73 degrees; coupled network and reopened solid are below 1e-11 degrees |
| Asymmetric closed network, displaced seam, unequal parameters and reversals | 2.34e-14 mm | Reopened shared-edge normals below 4.55e-10 degrees; valid closed solid, fuse/cut and reopen pass |
| Four actual Sketcher circle profiles with four translated copies of the saved Through Points guide | 9.73e-14 mm | Valid closed solid; reopened shared-edge normals below 1.75e-11 degrees |
| Saved Through Points guide in an open sheet | 5.59e-14 mm | Exact composition and native BOP pass |
| Saved Sketch + Depth guide in an open sheet | 6.00e-14 mm | Exact composition and native BOP pass; no rejection based solely on C0 knot metadata |

The independent reader imports none of the new compatibility/arithmetic/surface builders for its audits. It reopens archived BReps, checks native validity/BOP, finds topologically shared side edges, projects their sample points onto both adjacent faces, and compares oriented normals. Across the three solids it checks **352 shared side seams** (42 + 247 + 63). The largest projection residual is 1.01e-13 mm. End-cap transitions are intentionally excluded from tangency requirements; those caps are not tangent to the side walls.

All eight advanced groups pass. The independent process passes three solid audits plus its plot check. The original nine Phase 1 checks also pass with the extended runner; see [baseline regression](phase2/baseline-regression.json). These counts describe check groups, not a claim of broad installed regression coverage.

## From Two Sketches: explicit approximation only

The saved Smooth example contains a 2,832-segment polynomial curve. Exact preservation of its small tangent jumps is incompatible with an everywhere-smooth guide, so the exact path continues to reject it. The separate fitter requires the caller to provide a positive positional tolerance and mandatory crossing parameters. It does not change the original shape or feature and is not called automatically by `prepare`.

For a requested **0.001 mm** tolerance, the fitter produced **31 cubic spans** while interpolating four required crossings. The computed Bernstein control-hull error bound is **0.000700117 mm**, including a 4e-11 mm numerical allowance. A separate 4,001-point comparison measures 0.000429441 mm; required-crossing error is 3.55e-15 mm. The resulting guide produces a valid smooth native sheet.

The bound partitions at every original and candidate knot. Within each interval, the cubic candidate minus the original line is a cubic Bezier polynomial; its control-vector norms bound the deviation. This is stronger than sample-only admission, but the implementation uses ordinary floating point plus a stated allowance, not certified interval arithmetic. The code also checks stationary points of squared derivative magnitude for the fitted cubic curve. Zero tolerance and an insufficient span budget reject explicitly. A straight-line fixture remains straight.

This test does **not** establish projection accuracy against the two originating sketches, because it compares to the saved 3D polyline. Before exposing approximation, integration must preserve crossing constraints for the full selected network and decide how sketch-projection requirements are reported. User-visible choice of exact versus tolerance-limited behavior still requires a workflow proposal and approval.

## Native representation and practical limits

The exact arithmetic initially emits rational pieces with C0 knot multiplicities even when geometric derivatives match. OCCT BOP checks reject some unsplit faces based on that representation. The native builder splits the **already coupled solution** at its knots into Bezier faces, then sews them; it does not independently solve those faces. Caps use the solved boundary parameterization, avoiding invalid pcurves that arose when sewing an equivalent but differently parameterized original profile.

That representation is functional but can be expensive. The asymmetric fixture has degree 21 by 9, 24,934 control points and 130 side faces (132 including caps); its complete build/validation/booleans test took about 15 seconds in this run. The radial fixture uses 24 side faces and took under one second. Production use needs a cost estimate, cancellation, preview scheduling and possibly exact knot/degree reduction before offering an interactive guarantee.

Current guards are 2–12 ordered profiles and guides, 128 polynomial spans, degree 25, 50,000 surface control points and 256 side faces. The optional fitter accepts at most 10,000 source poles and defaults to 64 output spans. These bounds reject unsupported cases instead of allowing unbounded expansion. Identical denominators are shared within numerical roundoff; different rational denominators are multiplied exactly in coefficient form and may hit the degree guard.

Input adapters currently accept single native B-spline curves, with user-supplied profile/guide order. They do not reconstruct arbitrary multi-edge wires, infer an unordered network, preserve intentional corner/crease semantics, support holes or collapsed ends, or enforce tangency to external faces. Closed-profile rotation/orientation is implemented; longitudinally periodic lofts are not. Native minimum-distance intersections are checked for the cases returned by OCCT, but arbitrary coincident/self-overlapping curves still need broader qualification.

The arithmetic uses exact polynomial operations up to floating-point roundoff. Residuals, normal comparisons and sampled Jacobians validate the fixtures, but do not prove global regularity, absence of all self-intersections, or correctness for every model scale. Source mutation is avoided; source-feature recompute, save/reopen, undo and downstream subelement identity are still integration work.

## Remaining work before application integration

1. Review this bounded backend and choose exact-only versus explicit approximation behavior. Retain the approximation provenance and tolerance; never present an approximated guide as exact preservation.
2. Add adapters for the actual ordered profile/guide references, multi-edge profiles, component placements and stable names; translate indexed diagnostic failures into source object/subelement references.
3. Broaden numerical qualification for near-tangent/multiple intersections, extreme scales, singularities, difficult rational denominators and intentional corners. Decide how unsupported geometry is surfaced without changing the source.
4. Manage face-count growth, cancellation and preview cost. Qualify topology identity and downstream references before treating exact face splitting as a transparent replacement for the current feature.
5. Verify SciPy/NumPy availability and packaging for supported runtimes, or port the small interpolation/root-solving dependencies behind a project-owned interface. No kernel upgrade or native filling-wrapper patch is required by this path.
6. After the concurrent implementation is clear, prepare the common-panel UI preview, then integrate persistence, preview/commit/recompute, transactions and the full installed regression matrix. No panel approval is supplied by these scientific plots.

## Reproduce and inspect

Run from the isolated checkout with the existing app's `bin/python.exe`. Each output directory must be dedicated to this task, never an owner profile or another chat's validation directory.

```powershell
& '<app>/bin/python.exe' ai-instructions/evidence/loft-smoothness-preparation-20261207/run_probe.py --probe advanced_probe.py --app '<app>' --out '<phase2-output>'
& '<app>/bin/python.exe' ai-instructions/evidence/loft-smoothness-preparation-20261207/run_probe.py --probe review_probe.py --app '<app>' --out '<independent-review-output>'
& '<app>/bin/python.exe' ai-instructions/evidence/loft-smoothness-preparation-20261207/run_probe.py --app '<app>' --out '<baseline-regression-output>'
```

The independent reader deliberately uses the committed `phase2/native-geometry.zip`, not in-memory surfaces from the builder. To review a new candidate, replace that archive with the explicitly selected BReps from its successful advanced run before running the reader. The archive retains open/approximate sheets, three closed solids, and the fitted guide; it does not include user documents or profiles. The runner has a 120-second hard deadline, a 45-second inactivity deadline, a process lock and one numerical-library thread. Temporary validation profiles are removed after durable evidence is retained.

![Native closed-network comparison and seam measurements](phase2/closed-smoothness-comparison.png)

This is a scientific plot of native geometry and measured seam errors, not an installed UI, proposed panel or interactive preview. The denser plot sampling finds 1.73344 degrees for the earlier strips; the original coarser Phase 1 test recorded 1.73158 degrees.

Reference context: [OCCT network-surface documentation](https://occt3d.com/dev/doc/refman/html/class_geom_fill___network_surface.html) describes exact common-denominator construction and degree-growth limits in newer kernels. This implementation uses coefficient operations and the existing 7.8.1 native surface API. [SciPy CubicSpline](https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.CubicSpline.html) documents the periodic endpoint derivative conditions used for scalar cardinal interpolation.
