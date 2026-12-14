# Image Trace in FreeCAD Plus

## Owner review on December 13, 2026

The direct review covered [the existing image task](before.png), tracing
[a linked reference](approved-linked.png) or [a file](approved-file.png),
[placement](approved-placement.png) and [DXF export](approved-dxf.png).
The supplemental [automatic](approved-auto.png), [manual](approved-manual.png)
and [DXF](approved-dxf-controls.png) controls supersede the original fit
tolerance. These were UI examples with pre-drawn contours. The owner directed
implementation and thorough testing in chat. Inspection found fresh preview
captures and no file scope violations. Companion approval state was left alone.
The production starting point was `49e89df5a87ec78ff7596b14051c19056588aad8`.

| Review | Isolated baseline | Capture fingerprint |
| --- | --- | --- |
| 3629400045c2 | 9c651eea274ed9d24e4bffbb3dab17f2478a35ef | dd4a431363653593da2504e0574729174de6bd50d9de7967de0d01d8eae94f5d |
| fb7fb05703dd | e7b28e90f9da87546e7c72a2073d2a31b2991d38 | 648c4d7ad72721fffd0876b5190dc7d6f4806598db84ecb9cce6f672c5b47f23 |

## Installed workflow

The [View tab](installed-ribbon.png) opened the [Image Trace task](installed-linked.png)
in the active component. A [file](installed-file.png) embeds the image on
commit and supports sizing, two-point calibration, placement and rotation.
A linked reference follows the native image's size and placement. A named
[History row](installed-history.png) reopens the task. The [DXF path](installed-dxf.png)
uses a save dialog and atomic write without adding document objects.

The [original scan](installed-original.png), [overlay](installed-overlay.png)
and [resulting wires](installed-curves.png) are actual viewport captures of
the same 960 × 640 pixel gasket sized at 120 × 80 mm. Auto measured threshold
155 and transition width 11 pixels. At 0.10 mm smoothing, six closed contours
made one region with five holes. The [extruded solid](installed-result.png)
and [History](installed-extrude-history.png) were produced with the native
Extrude task. [Run values](example.json).

## Geometry and limits

The delivered runtime already contains OpenCV 4.10.0 and NumPy 1.26.4.
They load when tracing. No external converter, additional workbench or
package installation is needed in this runtime. Transparent pixels composite
onto white. Auto chooses the midpoint of the Otsu threshold interval and
estimates a characteristic transition width from crossing gradients.
Manual blur tolerance checks this image-wide estimate. It does not measure
a separate width at every pixel. A contrast-limited filter allows small
shifts near corresponding raw and filtered edges. One interpolated brightness
contour follows a soft boundary. A filled stroke has an outline on each side.
This tool does not infer a stroke centerline or reconstruct missing detail.

The fitter uses model-space sample distances to constrain line and arc fits.
Closed paths undergo native wire, intersection and nested-face checks.
The profile stores an embedded file or a reference link, settings and wires.
Explicit edits reconcile dependent New bodies transactionally. A change in
region count during ordinary recompute may require reopening Extrude.
DXF uses closed 2D LWPOLYLINE entities, signed circular bulges, image-centered
XY coordinates and the chosen physical unit. File placement is independent
of the DXF coordinates.

Very dense scans may need cropping, resampling or filtering. Guards cover
16 million pixels, 250,000 crossings per axis, 350,000 boundary cells, 512
retained paths and 6,000 fitted segments. Poor contrast, low resolution and
aggressive smoothing can lose details. Inspect the overlay before machining.

## Native checks

- All 24 [source](source-tests.txt) and [installed](installed-tests.txt)
  cases passed. They include inversion and transparency, sharp corners,
  faint and narrow slots, linking and source replacement, picking in the
  viewport, calibration in inches, formula links, disabled preview, manual
  refresh, keyboard completion, cancel, Undo and Redo, failed edits,
  rotated planes, New, Add, partial and missed Subtract, and Revolve.
- A fresh process reopened the saved trace after deleting the input raster,
  recomputed the embedded image and checked both solids.
- [Four DXF round trips](roundtrip.json) used sharp and blurred images,
  each exported in millimeters and inches. FreeCAD's native importer recovered
  six closed wires and 34 circular arcs each time. Every imported face
  extruded. The largest absolute area difference was below 0.000001 mm².
- The 28 noise checks used Gaussian blur of 0 through 6 pixels and seeded
  brightness noise of 0, 2, 4 or 6 gray levels. Every result retained one
  region, five holes and a valid solid. The [initial filter](initial-noise.json)
  produced 603 edges on the strongest combination. The [final filter](roundtrip.json)
  gave 44 on that case and 43–47 across all 28.
- Two runs of 137 related checks covered Reference Image, shared task
  controls, Text and Extrude. Each passed 135. The [first run](regressions.txt)
  had two numeric editor focus failures. Both passed in an
  [active window](focus-tests.txt) and in the [second run](regressions-active.txt).
  That second run missed a viewport arrow drag and initial keyboard focus.
  Both had passed in the first run and passed again in a [fresh profile](drag-key-tests.txt).
  Every check passed at least once. Neither combined run was entirely green.
  No assertions or production focus behavior were changed for these checks.

## Development installation

The [installation manifest](installation.json) records 13 Python files.
Eight existing modules were backed up under the development runtime's
`rollback/image-trace-20261213` directory. Five new paths are recorded there.
The remaining 299 protected files, including the executable, launcher,
desktop shortcut and other Plus modules, were unchanged. Installed files
and rollback hashes were verified. The FreeCAD Plus 2.0.0 shortcut still
points to Launch FreeCAD Plus.bat, with the development directory as its
working directory and no arguments. Restart Plus to load the update.
No native rebuild, external tool installation or public release was made.
Validation ran on synthetic files in isolated FreeCAD Plus profiles.
