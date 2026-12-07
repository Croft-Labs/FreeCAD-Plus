# Implementation contract: internal smoothness first

## Phase 2 status — current preparation

The [Phase 2 report](PHASE2.md) updates this initial contract. S1 now has a working exact compatibility layer for ordered single-curve networks, including orientation, trimming, closed seam relocation and rational cubic parameter composition. S2/S3 now have a coupled closed construction, bounded rational denominator handling and a native shell/solid builder. The earlier closed-strip failure is resolved on the qualified fixtures; it is no longer the blocking defect described in the initial plan below.

Native tests cover nonuniform/reversed open inputs, asymmetric closed profiles with displaced seams, all three saved 3D Curve methods (From Two Sketches only with explicit bounded approximation), and an actual Sketcher/saved-Through-Points closed solid. Independent BRep audits check 352 shared side seams across three solids. The original nine checks still pass.

Remaining work is production qualification and S4/S5 integration: general wire/edge adapters, broader adversarial/model-scale tests, topology identity and downstream references, cancellation/performance, the explicit approximation policy, dependency packaging, persistence, undo/recompute and approved panel UI. Fixed-grid regularity screens are not a proof for all possible inputs. Initial limitations and proposed tasks below are retained as context; use Phase 2 for the current evidence and limits. No production source or installed application has changed.

## Scope and behavior

Introduce an opt-in Smooth mode for guided Loft that guarantees tangent-plane agreement across its internal profile/guide seams within a documented angular tolerance. Position mode retains the existing result. This first feature does not impose tangency to external faces, change source sketches/3D curves, remove intended corners, or add G2 curvature continuity.

Use the existing common task-panel controls and the existing profile/guide pickers. Propose Position and Smooth choices in the Loft options, with a concise explanation that Smooth preserves the selected curves and removes internal creases where the constraints permit it. The exact control, labels, error presentation and interaction must be rendered and approved before visible integration. These notes are not preview approval.

The geometry admission rules must drive availability and diagnostics. Rejecting a network must identify the first failing profile/guide and its location, rather than silently producing the Position result or altering its input. For example: “Curve3D002 changes tangent direction near this point. Edit the 3D curve or use Position.” Keep the 3D Curve tool separate; provide a navigation action only where it helps resolve the actual problem.

## S1 — Compatibility and diagnostics, before connecting the panel

1. Reuse existing ordered profile/guide references and intersection validation. Preserve stable subelement dependencies. Convert coordinates to a common frame, retain edge orientation and detect repeated, missing, multiple or nearly coincident crossings.
2. Record a crossing table: source object and subelement, parameter, position, one-sided tangent, parameter scale and intended seam/crease status. Numerical parameter normalization alone does not align interior intersections between different curves.
3. Evaluate geometric continuity using one-sided derivatives, including direction reversal and singular derivatives. Knot multiplicity supplies a lower bound, not proof of a geometric crease. The saved Sketch + Depth example demonstrates this distinction. A degree-one segmented approximation should not pass solely because its tool settings say Smooth.
4. Establish a common ordered parameter grid. Exact reparameterization must be distinguished from approximation; arbitrary monotone remapping is not generally an exact low-degree B-spline operation. A monotone interpolant or dense point sampling alone is not a finished solution.
5. If approximation is needed, fit under an explicit positional tolerance and crossing constraints, and independently measure curve deviation and derivative behavior. Keep the original source authoritative. Do not offer approximation silently or rewrite its feature. An exact-only initial release may reject incompatible networks with a useful reason.
6. Set pole/degree/network-size limits before allocation. Cap growth from knot union, rational denominators and dense polyline sources. Report an unsupported network instead of exhausting the app or guessing an acceptable result.

Deliverable: a pure preflight result with named constraints and structured failure reasons, tested against all three native 3D Curve methods, straight curves, transformed sketches and mixed sources. The current experiment supplies an exact-compatible path and negative fixtures, not this complete admission layer.

## S2 — Solve one network and certify the result

For compatible nonperiodic networks, port the homogeneous Gordon experiment into a dedicated backend module after review. The construction sums the profile and guide interpolants and subtracts their intersection interpolant. It does not construct unrelated per-cell patches and hope their normals agree.

The current implementation requires equal homogeneous values at crossings, including rational weights. Euclidean coincidence alone is insufficient. General rational gauge reconciliation, arbitrary intersection parameter alignment and high-degree growth remain open work. Never scale individual control weights independently as a shortcut: that changes the curve.

Validate positive weights, derivative regularity, positional residuals, one-sided normals and native topology/BOP validity. Use adaptive checks around knots, extrema, high curvature and suspected singularities; a fixed grid can miss a narrow defect. Report measured errors and the offending seam. Separate angular units (degrees) from the application's positional tolerance (FreeCAD millimeters).

Proposed initial acceptance targets are 0.01 degree for G1 seam agreement and the existing 1e-7 mm intersection tolerance for exact fixtures; final production tolerances must match model scale and kernel behavior. The experimental regression limits are stricter (1e-6 degree and 1e-7 mm) and are not a claim that every surface has a global maximum-error proof.

Check oriented normals separately from tangent-plane agreement. The experiment uses an unoriented angle, so it cannot by itself detect an inverted face. Solid construction must sew/orient consistently and validate closure/volume.

## S3 — Closed profiles and intentional creases

This is a release gate for general closed-profile Smooth Loft. The closed-strip negative fixture preserves every selected profile/guide but leaves a 1.7316-degree crease around guides between profiles. Passing circular symmetric examples is insufficient.

Choose a coupled periodic construction or a multi-patch solve with explicit cross-boundary derivative constraints. Verify wraparound continuity and normals for the complete profile cycle, not just between successive profile stations. Retain genuine profile corners as declared creases; a global smooth promise cannot coexist with an unacknowledged incompatible corner. Collapsed spans, pole ends, holes and branch-like networks stay explicitly unsupported until qualified.

An initial restricted release must state its restrictions accurately. Do not label separate smooth strips as full G1 support. Open sheet support alone is not a replacement for the existing closed-profile solid workflow.

## S4 — Persistence and feature integration

- Add a persisted mode, proposed key `Loft_continuity`, with default `Position` for old and new documents until a user opts in. Include a solver-version identifier if algorithm changes can change shape. Final property naming should follow the actual feature store.
- Missing properties preserve existing loft behavior. Do not silently regenerate a legacy document with a new solver. Do not change the no-guide native Loft path.
- Pass the same evaluated settings through preview, commit and recompute. A failed smooth recompute must expose its error and avoid presenting a stale shape as valid.
- Preserve source visibility, transactions, cancel, undo/redo, dependencies, object naming and downstream references. Do not duplicate or mutate source geometry to hide incompatibility.
- Reuse shared panel infrastructure and existing guide controls. Provide a direct reason when Smooth is unavailable. Preview approval precedes the UI implementation.

Likely integration touchpoints, subject to reconciliation after the active import work lands: `loft_guides.py`, a new smooth-network module, `loft_guide_panel.py`, Loft settings/metadata defaults, test registration and `src/Mod/FreeCADPlus/CMakeLists.txt`. That CMake file is currently involved in the other task; leave it untouched during preparation. No import or History module changes are needed for the solver itself.

## S5 — Required integrated acceptance matrix

| Case | Required result | Current preparation coverage |
| --- | --- | --- |
| Compatible open polynomial network | Exact profiles/guides, internal G1, regular native surface | Native prototype passes |
| Nonuniform crossings | Common parameter grid, retained geometry, G1 | Prepared compatible grid passes; automatic alignment absent |
| Rational closed profiles | Exact arcs, around-guide and through-profile continuity | Symmetric solid passes; general wraparound remains open |
| Nontrivial radial variation | Detect or eliminate closed-strip crease | Negative fixture detects limitation |
| Sketcher + Through Points guides | Correct placements and references, source update propagation | Native geometry passes; feature recompute not integrated |
| From Two Sketches guides | Smooth native curve or actionable rejection with measured error | Saved source audited; fitting/recompute absent |
| Sketch + Depth guides | Correct distinction between parametric and geometric continuity | Saved source audited; prototype admission conservative |
| Straight and intentionally kinked curves | Preserve lines and declared creases, reject impossible smoothness | C0 negative case only |
| Misordered/missing/multiple crossings | Identify affected sources without mutation | Basic parameter/order rejection only |
| Dense, rational, nearly collapsed or self-intersecting inputs | Bounded work, no invalid result claimed smooth | Needs production limits and adversarial tests |
| Rotation, translation and scale | Placement-independent result within dimensional tolerances | Rigid transform passes; scale qualification pending |
| Saved feature/reopen/recompute/undo/redo | Stable settings and dependencies; same accepted shape | BRep reopen only |
| Downstream boolean and reference use | Valid operations and stable dependencies | Native fuse/cut pass; integrated references pending |
| Legacy/no-guide Loft and Position mode | Existing regression suite unchanged | Existing solver read only for comparison; integration regression pending |
| UI preview/commit/cancel | Shared panel and consistent diagnostics | No UI changes or preview approval in this preparation |

## Separate optional native binding repair

`optional-filling-binding-fix.patch` fixes missing varargs slots identified by static audit in the baseline Python wrapper. Keep this repair separate from the network solver. Before using it, compile and exercise both functions with default calls, positional and keyword arguments, valid/invalid surface/support/order values, and a measured G1 support-face fixture. Check whether `surface=None` is part of the intended public API. Patch applicability is not runtime correctness.

## Handoff order

1. Preserve the other conversation's in-progress changes and wait for its shared files/build to be available before integration.
2. Review this evidence branch and the restriction policy; finish S1, then the exact compatible S2 path in a feature branch based on the current integrated baseline.
3. Resolve S3 before promising general closed-profile smoothness. Continue source-curve accuracy work independently if needed.
4. Render and obtain approval for the actual common-panel proposal, then implement S4 and run S5 with the installed app only when the active build work is clear.
5. Commit/push checked integration under the standing project authorization. Do not merge this experiment wholesale into production imports or trigger a kernel upgrade as a side effect.
