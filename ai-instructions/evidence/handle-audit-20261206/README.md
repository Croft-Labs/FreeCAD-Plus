# Modified-operation handle audit — December 6, 2026

**Follow-up:** the owner subsequently authorized all fixes in this audit.
They are implemented and installed; see the [correction evidence and screenshots](../handle-fixes-20261206/README.md).
The report below preserves the original pre-correction findings and baseline.

The owner reported that the migrated Fillet arrow points outward, and asked for
the same behavior check across modified operations. One handle for one dimension
is explicitly acceptable. This delivery is an **audit**: no application source,
installed modules, solver, owner document, preferences or shortcut was changed.
Corrections below remain pending; the previous migration acceptance reports are
not proof of directional or control-count parity.

## Findings requiring correction

| Operation / mode | Verified finding | Correction boundary |
| --- | --- | --- |
| Fillet and Chamfer | The arrow uses `edge.CenterOfMass - solid.CenterOfMass`. On the 10 × 8 × 12 mm box's Edge1 it points outward `(-0.780869, -0.624695, 0)`. A point along that arrow is outside the solid; the opposite step is inside. | Derive a meaningful direction from the selected edge and its adjacent faces. Keep one radius handle if desired. Do not simply invert a center-of-mass vector for every concave/curved case. |
| Fillet/Chamfer placement | The fixed-length arrow stays at the original edge as the dimension changes. For a circular rim, its center of mass is not on the curve: the tested handle was **10 mm away from the selected 10 mm-radius edge**, at the circle center. | Use a point on the edge and a dimension-aware presentation. Recheck non-right-angle face geometry and the accepted collinear-continuation behavior. |
| Chamfer — Two distances / Distance and angle | All three Chamfer modes create only the first-distance handle. The independent second distance or angle has no handle. Flip also does not change its face association. | Keep independent dimensional controls. Stock FreeCAD uses two distance handles, or a distance handle plus an angle handle; equal-distance duplicate handles can be reduced to one. |
| Fillet/Chamfer — Use all edges | Valid results have **zero handles** when explicit references are empty. `create_handles()` returns immediately although the operation still has an editable dimension. | Resolve a representative eligible edge from the actual operation inputs. |
| Extrude | Length handles work in tested normal, reversed, two-sided, symmetric and oblique-measure cases. **Taper-angle handles are missing**, including with a nonzero taper. Stock FreeCAD has a separate angle handle for each applicable side. | Restore taper controls without changing extrusion evaluation. |
| Revolve | Reversed and second-side arrows keep the positive angular visual while their dimension scale is negative. Following the arrow **decreases** the positive angle. Numeric drag mapping itself is signed correctly. | Make the arrow visual agree with increasing the controlled dimension; retain angle mapping, reverse and symmetric semantics. |
| Whole-shape Polar Pattern | Same arrow/sign mismatch when reversed. | Correct angular-arrow presentation. Normal and reversed **linear** body patterns already orient their linear arrows correctly. |
| Sketch Linear, Circular and Radial Patterns | Reversed and backward/second-dimension handles retain the positive-axis/positive-angle arrow while their scale is negative. Following the arrow decreases spacing/angle. | Correct arrow orientation independently of the existing signed calculation. Preserve the tested pitch/total/symmetric scaling. |
| Shell — earlier Plus conversion | A separate installed Shell fixture produced a valid shell with **zero native draggers**. The legacy Part Design Thickness task supplies a thickness gizmo. This omission predates the shared-library batch. | Restore the thickness control when correcting the missing handles; keep Shell's existing calculations. |

The shared linear arrow and angular cone are also fixed in model units rather
than using the legacy camera-dependent gizmo sizing. This is a **source-verified
presentation difference**, not a measured failure threshold: small or large model
scales can make the controls disproportionately large or hard to pick. Review
screen-size behavior when correcting shared handle rendering.

## Coverage and results

- [60 distinct scenarios](summary.json): 59 valid operation cases and one actual
  Fillet mouse drag; [main installed observations](plus-result.json),
  [additional Extrude cases](plus-extrude-result.json).
- 61 native handle samples exercised both positive and negative Coin dragger
  callbacks. Draft round trips and document-object counts were preserved.
  The default 360° polar angle correctly clamps further increases to its limit.
  These numerical checks **do not make the direction findings above pass**.
- An actual viewport mouse press/move/release grabbed Fillet's native dragger:
  about 1 mm outward increased radius from 2 mm to 2.987889 mm. This demonstrates
  the reported direction defect in the installed app, beyond reading source.
- [Move/Rotate checks](plus-move-move-tests.txt): 3 passed, including real viewport
  arrow/ring dragging, release, Escape, translation/rotation callbacks, nested
  coordinate frames, plane dragging and snapping. Camera animation was disabled
  only in the disposable fixture; an initial animated-camera attempt missed the
  handle. Owner camera/navigation settings were not changed.
- Thicken normal/opposite/symmetric, Helix's four definitions in both directions,
  Trim/Slice offset, Mirror offset, body Linear Pattern, Plane and Sketch placement
  offsets including flipped normals and negative offsets had consistent direction
  and scaling in the tested cases. Multi-transform supplied one handle per tested
  step and updated the corresponding field.
- Loft, Sweep/Pipe, Boolean, Projection and Intersection currently supply no
  dimension handle; there is no existing arrow direction to validate for these.
- [Separate Shell check](plus-shell-result.json): valid preview, zero draggers,
  normal process exit. This is additional to the 60-scenario shared-panel audit.
- Formula-driven/measurement lock guards remain in the existing shared binding
  and operation adapters. This audit did not change or rerun their full formula
  acceptance suite. Arbitrary curved/concave dress-up topology, every multi-step
  transform combination, every camera/zoom and every reference type are not
  exhaustively certified by these synthetic fixtures.
- The final main, additional Extrude, Move/Rotate and stock runs exited normally.
  Initial harness experiments used forced exit and are not counted as passing
  runs. Final native logs retain existing delayed `Formula` cleanup warnings and
  a Coin wrapper leak warning; no claim of warning-free application cleanup.

The earlier migration tests checked callback-to-field updates, formulas and
lifecycle, but did not assert face-aware placement, arrow sign or the complete
legacy set of independent dimensional controls. Add those checks with fixes.

## Unchanged FreeCAD comparison

The baseline was the separate installed executable
`C:/Program Files/FreeCAD 1.1.4/bin/FreeCAD.exe`, revision
`4fd3bf320d9566a27e60069fc8387448aaa3a094` — **not Classic UI inside Plus**.
Its isolated test profile enabled native gizmos. The application files were
unchanged. [Fillet native scene](stock-Fillet-result.json),
[Chamfer native scene](stock-Chamfer-result.json),
[Extrude native scene](stock-Extrude-result.json).

On the identical box/edge/radius fixture, stock Fillet has two native linear
gizmos at `(0, 0, 6)`. Their local +Y arrow directions resolve to world +Y and +X,
along the adjacent faces into their material. Plus has the single outward arrow
above. Stock Extrude's live scene contains visible length and taper-angle gizmos;
the second-side counterparts are present but hidden in one-side mode. Native
Chamfer's mode-specific second-distance/angle bindings were also inspected in
the retained upstream implementation.

FreeCAD's offscreen viewport export omits stock editing gizmos and the Qt-window
capture omits its OpenGL viewport in this test host. Those incomplete images are
not presented as visual proof of stock handle directions. The baseline evidence
is the actual running stock application's native scene nodes and matrices,
cross-checked against `TaskFilletParameters`, `TaskChamferParameters`,
`TaskExtrudeParameters` and `Part/App/GizmoHelper`.

## Direct installed Plus captures

These are native viewport exports, not mockups. Each operation's task form is
linked separately; labels are outside the app images. Fixtures use an isolated
theme and synthetic shapes, not the owner's Desk TV Lift file.

| Case | Viewport | Task panel |
| --- | --- | --- |
| Fillet outward arrow | [Image](Fillet.png) | [Panel](Fillet-panel.png) |
| Fillet circular-rim placement | [Image](Fillet-circular-rim.png) | [Panel](Fillet-circular-rim-panel.png) |
| Chamfer two distances | [Image](Chamfer-Two-distances.png) | [Panel](Chamfer-Two-distances-panel.png) |
| Reversed Revolve | [Image](Revolve-reversed.png) | [Panel](Revolve-reversed-panel.png) |
| Sketch Linear Pattern, two dimensions | [Image](Sketch-Linear-Pattern-two-dimensions.png) | [Panel](Sketch-Linear-Pattern-two-dimensions-panel.png) |
| Reversed sketch radial pattern | [Image](Sketch-Radial-Pattern-reverse.png) | [Panel](Sketch-Radial-Pattern-reverse-panel.png) |
| Extrude, 5° taper | [Image](Extrude-taper-five-degrees.png) | [Panel](Extrude-taper-five-degrees-panel.png) |

## Reproduction and preservation

The retained `run.py`, `audit.FCMacro` and `audit.py` were run from
`C:/Users/dgium/Documents/__Apps/FreeCAD/handle-audit-validation` with independent
profiles. `run.py plus` exercises the installed operations; optional groups
include `extrude`, `move`, `mouse`, `radial`, `extras`, `construction`, `main`,
`secondary`, `sketch-linear`, `sketch-circular`. `run.py stock Fillet` (or Chamfer,
Extrude) inspects the genuine stock application. Source and installed hashes of
[13 handle/adapter modules](preservation.json) match the pre-audit baseline.
No application source changes or installation are included in this report.
