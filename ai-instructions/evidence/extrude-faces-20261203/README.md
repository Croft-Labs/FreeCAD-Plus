# Extrude coplanar faces — December 3, 2026

## Cause and correction

The unchanged installed evaluator reproduced the owner's unwanted seams. Ruled
native draft lofts stored flat sides as BSplineSurface; ordinary refinement could
not merge them. Native `ExtrusionHelper::makeElementDraft` now uses the same
planar-surface normalization as Part Loft, preserving mapped topology and curved
surfaces before the existing refinement/fusion. Both native Pad and Part Extrusion
use this helper. The original sketch's segments are not modified.

Two-sided Plus sheets also retained two separate shells after fusion. The Sheet
evaluator now sews their matching boundaries before refinement, then discards
scratch naming caches before publishing the final feature names. Disconnected
sheet regions remain separate, and sheets remain uncapped. No UI controls,
measurement conventions, visibility rules, taper signs or Refine defaults changed.

This is a geometry correction to the existing approved Extrude workflow, not a
new interface. Refine result remains optional and enabled by default. Its disabled
state still preserves segmented faces. On existing saved features, the corrected
geometry is generated when the feature is edited/recomputed; saved files were not
mass-rewritten. Face topology really changes where faces merge, rather than merely
hiding their dividing edges.

## Native comparison

Synthetic rectangle: 20 x 15 mm, bottom edge split into three collinear segments;
lengths 5 and 3 mm, taper magnitude 5 degrees. Both before and after use Refine.

| Output / directions / draft | Before faces | After faces |
| --- | ---: | ---: |
| Solid, one side, zero | 6 | 6 |
| Solid, two sides, zero | 6 | 6 |
| Solid, one side, +5 | 8 | 6 |
| Solid, two sides, +5 / -5 | 13 | 6 |
| Solid, two sides, +5 / +5 | 14 | 10 |
| Sheet, one side, zero | 4 | 4 |
| Sheet, two sides, zero | 8 | 4 |
| Sheet, one side, +5 | 6 | 4 |
| Sheet, two sides, +5 / -5 | 12 | 4 |
| Sheet, two sides, +5 / +5 | 12 | 8 |

Equal draft signs are relative to opposite extrusion directions and form a real
crease. Its edge must remain. Opposite signs of equal magnitude produce one slope,
so planar sides merge through the sketch plane. Numeric [baseline](baseline-geometry.json)
and [installed geometry](installed-geometry.json) contain all native surface types.
Volumes from open sheets are not physical volume comparisons.

Actual native viewport captures, labeled outside the image:

Before: segmented drafted solid, +5 / -5.

![Before](before.png)

After: same recipe, continuous planar sides.

![After](after.png)

The images are real rendered geometry, not mockups. The corrected capture uses
an explicit camera framing; no edges were hidden or removed from the screenshot.

## Checks and delivery

- Six new regression cases cover collinear segments, one/two/symmetric directions,
  both draft signs, solid and sheet outputs, genuine draft/profile creases, Refine
  off, matching areas/solid volumes and Boolean differences, holes, circular
  taper, disconnected open sheets, rotated profiles, a downstream fillet on a
  merged planar face, feature identity, Undo/Redo and save/reopen/recompute.
- The broader staged run passed **53 tests**, zero failures/errors:
  [result](staged-result.json), [tests](staged-tests.txt). This includes the six
  new tests and the existing Extrude workflow/Sheet tests. The previously
  documented `TestSheetExtrude.test_curve_visibility_and_revolve_scope` failure
  remains excluded; its unchanged-baseline evidence is in
  [the preceding taper delivery](../taper-reversal-20261202/baseline-visibility-failure.txt).
- The final native build passed the six new tests plus both existing native
  `PartExtrusionTests` hole-taper regressions: **8 passes**,
  [result](final-kernel-result.json), [tests](final-kernel-tests.txt).
- Installed application, fresh isolated profile: the same **8 tests pass**,
  [result](installed-result.json), [tests](installed-tests.txt). A separate fresh
  process generated all comparison shapes and the accepted result image.
- `Part` and `FreeCADPlusScripts` built successfully; see [build log](build.log).
  Only `lib/Part.pyd`, `freecad_plus/extrusion.py` and `TestExtrudeFaces.py` were
  installed. Build/staged/installed native hashes and source/staged/installed
  Python hashes match in the [installation manifest](install-manifest.json).
  [Source hashes](source-hashes.json) identify the compiled source and test inputs.
  Owner settings and desktop shortcuts were unchanged. Rollback files are retained.
- All validation used synthetic documents and isolated settings. No user model was
  opened, edited or saved, and no owner application process was terminated.

During development, the first isolated run used the wrong native-module staging
path and failed initialization. The corrected path is app/lib/Part.pyd. Subsequent
focused runs exposed the separate-shell sheet seam; simple shell wrapping did not
solve it, while native sewing did. Only the final passing payload was installed.
