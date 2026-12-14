# Image Trace curve refinement

The owner requested a fitting improvement pass after discussing coincident
ends, simplifying lines and arcs, tangency, analytic ovals and a last-resort
spline. The task panel, available controls, display styles and output choices
are unchanged. The starting revision was `14051846f66ff4242dfb1d8258159084059ee14e`.

## Gasket measurements

The same 960 × 640 test rasters were traced at 120 × 80 mm, with automatic
threshold and blur, corner preservation, and 0.10 mm line smoothing.
The comparison runs the old and new fits on the same detected samples.
Each run produced one extrudable region with five holes.

| Input | Old native edges | New native edges | Largest measured error | Largest angle between new tangents |
| --- | ---: | ---: | ---: | ---: |
| Sharp | 44 | 19 | 0.0325 mm | Below 0.000001° |
| Blurred | 44 | 19 | 0.0494 mm | Below 0.000001° |

The new profile has four lines and four arcs on the perimeter, four arcs
per curved slot and three one-edge circles. Errors are distances from
every detected crossing to its corresponding fitted wire, measured with
the native kernel. They do not measure uncertainty in the raster itself.
[Measurements and DXF checks](comparison.json) include all 28 noise and
blur variants. The original fit took 43–47 edges, the new fit 19–23. Every
variant retained five holes and yielded a valid solid.

[Previous extrusion](../image-trace-20261213/installed-result.png) ·
[Updated extrusion](installed-result.png) · [Actual overlay](installed-overlay.png)

## Fitting rules and limits

- Refit neighboring spans, including the last and first, to the original
  samples. Try a line before a circular arc. Preserve protected points.
  Candidate joins can slide along the boundary. The final check always
  uses the chosen tolerance, including for candidates seeded more loosely.
- Constrain smooth joins to a common tangent where possible. Retry very
  shallow arcs as straight runs. Keep the simpler validated fit when the
  tangent solve cannot satisfy the samples. Large or intricate loops have
  bounded fitting work. This is a local simplifier with no global guarantee
  of minimum edge count or tangency at every junction.
- Recognize whole circles and rotated ellipses. For smooth, fragmented
  freeform loops only, test a periodic cubic B-spline with fewer scalar
  parameters than the segmented fit. Native shape and DXF both undergo
  closure and face validation. An invalid candidate falls back to the
  original line and arc fitter, which must also pass validation.
- Closed DXF LWPOLYLINE entities preserve line segments and circular bulges.
  Circles use two semicircles. The conic and spline fits reserve part of
  the smoothing tolerance for tangent arc approximation on export.
  Sharp and blurred gasket DXFs round-tripped in both millimeters and inches,
  each with six closed wires and 18 circular arcs. The new native tests also
  import and extrude both ellipse and freeform examples in both units.
- Unversioned saved profiles retain their original outline signature and
  topology on recompute. Accepting a task edit applies the new version.
  An intentional topology change can require reviewing downstream edge
  references. Undo restores the old profile.

## Verification and installation

All 32 [source](source-tests.txt) and [installed Image Trace tests](installed-tests.txt)
passed, including seam removal, tangent directions, per-sample fit checks,
legacy recompute, edit and Undo, and one-edge solids.
A fresh process reopened the saved embedded rasters, recomputed the ellipse
and spline without changing their outline signatures and validated the
resulting solids and the disconnected-body example. All 29 additional
[Text and Extrude regressions](regressions.txt) passed. The installed button
opened Image Trace, exported a DXF identical to the blurred millimeter
round-trip file, created a History row and extruded a valid gasket.

The [installation manifest](installation.json) covers five checked Python
files in the FreeCAD Plus development app. Four prior modules were backed
up in `rollback/trace-fit-20261213` and one new path was recorded. The other
308 protected files remained unchanged. The desktop shortcut, arguments,
working directory, rollback hashes and installed hashes were checked.
Tests used temporary native profiles and synthetic data. No rebuild,
additional dependencies or public release were needed. Restart Plus to
load the new fitter.
