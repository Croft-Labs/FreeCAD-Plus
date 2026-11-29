# Cloned pattern Boolean-union seams

The owner reported a merged linear pattern that looked like separate bodies.
Inspection of a temporary copy of the supplied model found one valid saved solid,
but all cloned faces had become B-spline surfaces. The pattern's Boolean union
could not refine four redundant seams between coplanar surfaces.

`Derived.execute` used `transformGeometry` for a matrix composed entirely of
rigid placements. It now uses the native `transformShape(..., True)` operation,
preserving analytic planes and cylinders while baking the same placement into
an independent shape. Pattern evaluation continues to use native Boolean union
and refinement. No component ownership, references, labels or UI changes are made.

## Verification

- The new regression fails on the installed baseline at its analytic-surface
  assertion and passes with the corrected implementation.
- All 18 focused native clone and transformation tests pass with the source fix.
  Coverage includes a rotated occurrence, circular hole, exact volume, one-solid
  refined pattern, source hiding, object identities and save/reopen/recompute,
  plus the existing editing, Undo and native-feature checks.
- The supplied model recomputes from 18 to 14 result faces, retaining one valid
  solid and all document-object identities. The corrected temporary copy passes
  an independent close/reopen check. The original file's SHA-256 is unchanged.
- User model files and screenshots remain local and are excluded from Git.

## Installed delivery

The corrected `derived_geometry.py` and `TestDerivedGeometry.py` are installed in
the existing app and staged script trees. All four installed file hashes match
the source. Rollback copies are retained under the runtime's
`rollback/pattern-union28` directory. The installation's before/after hashes of
the owner profiles and desktop shortcuts match.

All 37 installed checks pass: DerivedGeometry (14), ShapeTransforms (4),
BodyPatternUnits (5), ClonePicking (6), and ApprovedNative (8). See
[installed test output](installed-tests.txt). An initial combined runner also
collected an imported fixture class twice; those duplicate file-output collisions
were eliminated by selecting each test class explicitly in the final run.

Existing cached clones need a recompute to regenerate analytic surfaces. A
corrected copy of the supplied model was saved locally without changing the
original. No automatic document migration or original-file overwrite is performed.

The separately requested [full regression audit](../full-regression-20261128/README.md)
is complete and records remaining failures. Another workspace update changed
installed scripts during that run; the report identifies that limitation rather
than claiming one immutable build was tested. The focused pattern checks above
remain clean.
