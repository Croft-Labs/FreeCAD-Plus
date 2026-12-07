# Guided Loft smoothness preparation — December 7, 2026

This is isolated backend preparation for **internal tangent continuity (G1)** in a Loft with guide curves. It is not an installed feature, a UI preview, or tangency to neighboring faces. Nothing here is imported by the application or added to its packaging.

## Latest: curve compatibility and closed-profile smoothness

The owner authorized further isolated work after the initial preparation. [Phase 2 results and remaining gates](PHASE2.md) supersede the initial prototype restrictions below where explicitly stated. The new path automatically aligns crossings, reverses curves, relocates a closed profile's seam, and exactly reparameterizes supported rational curves. A coupled closed network resolves the earlier 1.73-degree seam failure and passes harder asymmetric and mixed Sketcher/saved-3D-curve solid cases.

The saved Through Points and Sketch + Depth examples now work in the exact path. A **separate, explicit approximation** path also handles the segmented From Two Sketches example, preserving mandatory crossings with a computed error bound below the requested tolerance. It never edits the source feature or silently activates approximation.

Eight advanced check groups, three independent native solid/seam audits, the scientific comparison render, and the original nine baseline checks pass. These are geometry/preparation checks; no installed feature, persistence or GUI integration is claimed.

[Direct scientific comparison](phase2/closed-smoothness-comparison.png) · [Advanced results](phase2/results.json) · [Independent native audit](phase2/independent-review.json)

The preparation lives on `codex/loft-smoothness-preparation`, starting at `ed78ee09a6056e42eef5f8ee83d56e0c891369f6`, in an independent sparse clone. The concurrent import/History implementation retains its own checkout, branch, index, GUI and build. Only this evidence directory is changed here. The clone shares immutable Git objects, not a working tree or index. Do not merge this branch while the other implementation is still landing; review and port the useful pieces afterward.

## Phase 1 baseline retained for comparison

The following sections describe the initial experiment. See Phase 2 above for current capability and limitations.

### What was ready in Phase 1

- `network_experiment.py`: working native rational B-spline surface construction for prepared, compatible curve networks, using a homogeneous Gordon sum across the whole network.
- `probe.py` and `run_probe.py`: bounded headless native checks, including actual Sketcher profiles and geometry from the saved Through Points 3D curve example. No FreeCADGui import, installed module edits, or native build.
- `results.json`, `process.log`, native BRep fixtures and `geometry-comparison.png`: reproducible evidence from OCCT 7.8.1 in the existing app runtime.
- `IMPLEMENTATION.md`: integration contract, sequencing, acceptance cases and remaining engineering work.
- `optional-filling-binding-fix.patch`: separate, **unapplied** C++ review patch. It is not required by this prototype. It has only been checked for applicability to the baseline index; it has not been compiled or runtime tested.

## Measured results

All nine recorded checks pass. Two checks deliberately establish limitations/rejections; passing does not mean all networks are supported.

| Check | Observed result |
| --- | --- |
| Same 3-by-3 curve network, current independent Coons patches | Maximum sampled seam normal angle **10.3881 degrees** |
| Same network, experimental whole surface | Maximum seam normal angle **5.53e-14 degrees**; sampled curve error **8.88e-15 mm** |
| Nonuniform 4-by-4 network | Sampled curve error **1.08e-14 mm**; native validity/BOP check passes |
| Rigid transformation | Maximum sampled transformed-point error **5.90e-14 mm** |
| Rational circular-profile solid | Valid closed solid; native BOP check, fuse, cut and BRep reopen pass |
| Native Sketcher profiles + saved Through Points guide and translated copy | Sampled curve error **3.26e-14 mm**, seam angle **5.40e-13 degrees** |
| Closed loft with additional radial variation between profiles | Separate smooth strips still leave **1.7316 degrees** around guides; correctly recorded as an unsupported construction |
| Invalid network inputs | Mismatched intersection parameters, invalid ordering and C0 input are rejected |

The whole-network construction has a C1 basis and positive rational weights on these accepted fixtures. Combined with a regular surface this implies G1. The 25-by-25 Jacobian screen and sampled residuals are **not** a mathematical proof of global regularity or a maximum-error bound. Face validity and BOP checking supplement those samples. The rational solid's flat end caps are intentionally not tangent to its side walls.

The surface plot is a scientific rendering of real experimental native geometry, not an application screenshot or an interactive UI:

![Current and experimental native surfaces](geometry-comparison.png)

## Actual 3D curve findings

The audit reads saved BRep geometry from the pinned `curve-examples.cadprt`; it does not run its feature proxies or change that document. Results apply to these examples, not to every output of each tool.

| Saved method, with Smooth enabled | Geometry observed | Consequence |
| --- | --- | --- |
| Through Points | Cubic, six poles, C2 knot basis | Used successfully in the mixed Sketcher/3D-guide experiment |
| From Two Sketches | Degree one, 2,833 poles; 0.0798-degree maximum tangent jump among 101 sampled internal knots | Smooth flag is insufficient; preserve accuracy while producing a verified smooth curve, or reject the guide for Smooth Loft |
| Sketch + Depth | Degree four, nine poles; C0 knot-basis bound, but tangent directions match to numerical precision at its one internal knot | Knot multiplicity alone is too conservative for production admission; measure one-sided geometric derivatives before rejecting |

This prototype deliberately rejects any C0 knot basis, including potentially geometrically smooth curves. That conservative restriction must be replaced with a proper compatibility/admission layer, not silently advertised as complete 3D curve support.

## Reproduce

From a separate checkout of this preparation branch, using the existing Windows native app runtime:

```powershell
& '<app>/bin/python.exe' ai-instructions/evidence/loft-smoothness-preparation-20261207/run_probe.py --app '<app>' --out '<dedicated temporary directory>'
```

The runner requires NumPy, native FreeCAD/Part/Sketcher and Matplotlib for the plot. It uses a dedicated profile, a process lock, one numerical-library thread, a 120-second hard deadline and a 45-second inactivity deadline. Do not point `--out` at an owner's profile or another task's validation directory. The runner overwrites its own receipts and fixtures. The native document used by the mixed test exists only in the child process and is closed afterward. The source archive and baseline are pinned in the report.

To regenerate and statically check the optional binding patch:

```powershell
& '<app>/bin/python.exe' ai-instructions/evidence/loft-smoothness-preparation-20261207/prepare_binding_patch.py
```

No hosted CI, application installation, native compilation, GUI takeover or shared-checkout mutation was performed for this preparation. The `.cadprt` source audit is not a save/reopen test of an integrated Smooth Loft feature; only native BRep reopen was exercised.

## References for later implementation

OCCT provides a [Gordon surface builder](https://occt3d.com/dev/doc/refman/html/class_geom_fill___gordon.html) and a lower-level [compatible network surface builder](https://occt3d.com/dev/doc/refman/html/class_geom_fill___network_surface.html) in newer documentation. The installed kernel is 7.8.1; do not assume these classes are present or wrapped here. Kernel upgrade/backport and its project-wide validation are separate work, not a prerequisite imposed by this experiment.

The alternative [BRepFill_Filling API](https://occt3d.com/dev/doc/refman/html/class_b_rep_fill___filling.html) accepts tangency support constraints. A positional guide curve alone does not specify the support tangent plane. The local Python binding audit found missing parser arguments in both `makeFilledSurface` and `makeFilledFace`; the unapplied patch addresses those argument slots only. Supporting-surface behavior, optional `None` semantics, type errors, positional/keyword calls and actual G1 constraints still need compiled native validation before this API is used.
