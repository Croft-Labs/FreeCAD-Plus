# Remaining drafted Extrude seams — December 3, 2026

## Correction

The earlier rectangle regression did not cover the owner's rounded profile with
unequal two-sided extents. Some exactly planar 2x2 BSpline control nets failed
OCCT's fitted-plane check, and the legacy refiner left same-surface conical patches
split. The geometry helper now proves planarity against every pole of that net;
it retains the existing tolerance and does not flatten twisted surfaces.

`removeSplitter(True)` opts into OCCT same-domain unification with native history
mapping and validity/closedness checking. The no-argument behavior is unchanged.
Plus solid/sheet Extrude selects this path when Refine is enabled. Existing shape
locations are composed into the component/body conversion before final placement.

Saved aliases follow shared native names. Initial geometric alias recovery only
runs when face counts differ and the whole shape remains geometrically equivalent;
it requires a unique surviving vertex, entire edge or containing merged face.
Removed seams receive no arbitrary replacement. This is a geometry correction;
the workflow, taper conventions and Refine option are unchanged.

## Checks

- Native `Part` and `FreeCADPlusScripts` build succeeds; [final build](build.log).
- [63 staged tests](staged-tests.txt) pass: all nine face tests, solid and sheet
  Extrude workflows, native hole-taper tests, and five mesh recompute tests.
  The previously documented unchanged-baseline
  `TestSheetExtrude.test_curve_visibility_and_revolve_scope` remains excluded;
  see [baseline evidence](../taper-reversal-20261202/baseline-visibility-failure.txt).
- New regressions cover rounded planar/conical side merging on unequal extents,
  solid/sheet areas and solid Boolean differences, planar versus twisted bilinear
  patches, and a saved external projection through refinement, edits and reopening.
- [12 installed checks](installed-tests.txt) pass in a fresh isolated profile:
  all nine face tests, two native taper tests and the reference-end placement test.
- [Installation manifest](install-manifest.json) verifies source/build, staged and
  installed hashes for the native Part module and two Python files. Owner settings
  and shortcuts are unchanged; rollback files are retained. [Source hashes](source-hashes.json).

The initial broad run caught a location regression in the new native unifier path.
It was corrected before the final 63-test run and installation. Private-file
validation also caught an invalid projection despite its cached curve displaying
normally; the final checks inspect the native Missing flag explicitly.

## Private model verification

The installed application rebuilds the user's saved solid from **12 to 6 faces**
(five planes, one cone), and its downstream subtraction from **17 to 10**. Both
remain valid solids with unchanged volume; the original/refined solid symmetric
Boolean difference is zero. A native viewport capture confirms the top strip and
extra side divisions are removed. The capture and model stay outside the repository.
See [sanitized results](private-check-summary.json).

One downstream sketch projected a seam at the original profile plane. That seam
no longer exists after refinement. In a separate private repaired copy, its source
is retargeted to the uniquely identical original sketch edge. The 14 constraints,
internal curves, reference/construction modes and sketch length are retained after
save/reopen, with no Missing external geometry. The first repair attempt exposed
stale projection-group defining metadata; the repair explicitly preserves the
actual native defining/construction flags. This is a file-specific repair, not
automatic global retargeting of removed edges.

The original Google Drive file is byte-for-byte unchanged. Delivered artifacts are
in the workspace parent `deliverables/desk-tv-lift-refined`. No user application
was terminated. Only a failed isolated validation process was stopped during
development. This result supplements the incomplete first face correction.
