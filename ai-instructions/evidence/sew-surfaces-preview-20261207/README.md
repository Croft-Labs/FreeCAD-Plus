# Sew surfaces utility — preview only, December 7, 2026

**Revised scope:** the owner's later clarification adds structure-preserving import
and management of many surface groups. See the [two-tier workflow proposal](../step-organization-preview-20261207/README.md).
This earlier single-group screen remains historical review material; it is not
the complete intended import/recovery workflow.

Owner request: after implementing import recovery, prepare a utility preview to
sew imported STEP surfaces with an option to make a solid body. This is the new
utility's review package, not authorization to implement it. The import fix is
separate: [delivery record](../import-fix-20261207/README.md).

## Proposed solid result — standalone Qt mockup

![Sew surfaces with solid-body output](solid-proposal.png)

## Proposed open-edge failure — standalone Qt mockup

![Open edges prevent solid creation](open-edges-proposal.png)

These are native Qt controls with fictional geometry/results and disconnected
actions. There is no CAD preview renderer or sewing engine connected to this
fixture. They demonstrate the proposed task only; the new utility is not installed.
The baseline was an empty fixture for an absent utility, not an existing FreeCAD
screen. Labels are outside the captured UI.

## Proposed workflow and preservation contract

Place **Sew surfaces** in Modeling > Other. Preselection or the shared collector
accepts sheet objects and individual faces from the active component, including
imported STEP surfaces. Imported occurrences must first be activated in their own
part, or explicitly cloned/extracted under existing reference rules. Do not silently
copy geometry across component ownership. Reject meshes, solids, wires and edges
as whole-object surface inputs; accept selected faces on eligible geometry under
the established same-component policy.

- Result modes: **Sewn surface** (default) or **Solid body**. Preserve input objects
  and their identities. Add one associative History feature; never mutate source BReps.
- Use the shared ordered collector and its click/Shift-click, Remove, Clear,
  duplicate suppression, current references and persistent highlight behavior.
  Expand sheet inputs to faces with duplicate-face suppression.
- **Maximum joining tolerance** is a positive native length quantity with shared
  units/formula controls. Proposed initial value: 0.001 mm expressed in the user's
  display units. Never silently increase it until a result succeeds. A larger value
  changes geometric admission; show it clearly in the saved recipe.
- Sew matching boundaries with the native kernel. Do not fill holes, create caps,
  fuse solids, alter analytic surfaces, refine away edges or run automatic healing.
- Report connected shells, open edges and validity. Highlight open boundaries in
  the temporary preview; a status row alone is insufficient for locating a gap.
- Initial scope: one connected shell. Disconnected results are an actionable error
  rather than silently retaining only the largest shell. Nonmanifold seams are an
  error for both modes. Open shells are valid Sewn surface results.
- Solid body requires one closed, valid, orientable manifold shell and a valid,
  positive-volume native solid. `Part.makeSolid` returning an object alone is not
  acceptance. Multiple nested shells/cavities and disconnected solids need later
  explicit semantics. Negative orientation must be corrected on the result copy
  and revalidated, never on the selected source faces.
- Reuse shared overlay/final-result preview, recompute control, cache, scoped
  errors, lifecycle and Done/Apply/Cancel. Apply clears accepted picks and begins
  a fresh draft; failed Apply retains picks; Cancel restores the original scene
  and discards only unaccepted work. Enter/Tab follow the shared keyboard policy.
- The feature belongs to the active component's defining document. In Solid body
  mode use a new background Body/result container under existing Plus conventions;
  no active-Body requirement. Do not merge with existing solids automatically.
- Double-click/Edit reopens the same task with saved source references, tolerance,
  mode and name. Recompute updates from the sources; deleted sources remain missing
  references for repair. Preserve IDs, source placements, Undo/Redo and save/reopen.
  Visual ambiguity from overlapping original/result objects uses existing temporary
  preview/source visibility rules; permanently hiding inputs needs explicit approval.

## Native backend finding and implementation gates

Source inspection found that `src/Mod/Part/App/TopoShapePyImp.cpp:sewShape` parses
an optional `tolerance` but calls `getTopoShapePtr()->sewShape()` without passing
it. `TopoShape::sewShape(double)` in `TopoShape.cpp` does forward its argument to
`BRepBuilderAPI_Sewing`. Before making the tolerance control functional, narrowly
fix and test that Python binding, or expose a separate verified tolerance-aware
native API. Do not simulate tolerance by changing units or moving faces.

The current task did not patch that binding or implement the utility. Required
future checks include six separate faces forming a box; a five-face open box;
two disconnected shells; duplicate faces; reversed orientation; nonmanifold edges;
gaps below/above a chosen tolerance; transformed inputs; source edit/delete;
expressions; downstream references; Undo/Redo; and fresh-process save/reopen.
Test actual boundary closure, topology and volume, not only sampled distances.

Review must also settle the final toolbar placement, default tolerance and whether
multiple connected results deserve a later option. These are proposals, not new
approved product defaults. No new model/proxy/schema is introduced before approval.

## Reproduction and capture evidence

Companion `18498c69c247`; candidate allowlist `preview.py` only; baseline commit
`f31463b088739522dc21b365f212a77b59fccc68`; fingerprint
`6cd42fa437a81b25cffac3d0699a914f3ed3037677c160105add3c224de4f298`.
Scope inspection passed with no violations and a fresh preview. Human approval
remains absent. Both proposed states were visually inspected. `preview.py`,
`baseline.py` and `render.py` retain the standalone fixture and local Qt runner.
