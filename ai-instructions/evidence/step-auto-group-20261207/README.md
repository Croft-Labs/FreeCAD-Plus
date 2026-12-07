# Automatic grouping by aligned edges — December 7, 2026

The owner requested automatic grouping by aligned edges and specifically raised
the ambiguity between a bearing and the wheel recess containing it. This updates
the algorithm behind the already approved **Find groups** action. The existing
three-tier task, controls, navigation, confirmation and sewing workflow are retained;
no new UI or task-panel migration is introduced.

## Use and interpretation

Restart the installed Plus app. In **Modeling > Other > Surface groups**, select
the group containing loose imported surfaces and click **Find groups**. The existing
Maximum edge distance supplies the grouping tolerance, independently of the later
sewing tolerance. Review the new groups, adjust membership with Move/Copy, confirm
each intended body, then Apply and continue to Sew / Solid. Search cancellation
leaves memberships unchanged; task Cancel discards the unaccepted suggestions.

The algorithm runs within the active source part and selected group. Existing STEP
part boundaries are retained by import. Within a part, original valid shell
membership takes precedence over proximity: separate shells are never merged by
this automatic pass. Their original membership remains unconfirmed for the later
sewing workflow, just like geometrically inferred groups.

For loose faces:

1. Cache geometry and reject distant face pairs with bounding boxes and an X-axis
   sweep. Ignore degenerate edges and periodic seams as candidate boundaries.
2. Compare full edge lengths, bounding boxes and samples projected in both
   directions. Mere minimum distance, intersection at a point and tangency do
   not establish an aligned boundary.
3. Use native fuzzy face intersection to detect overlapping/contact faces within
   the requested distance. Leave these separate with an **overlapping surfaces**
   review label. This also protects nearly coincident parallel sheets.
4. Check each surviving face pair with the native sewing operation. A sampled
   boundary resemblance alone is insufficient to join faces.
5. Join across a boundary only when both sides have a unique matching mate. If
   several faces compete for an edge, omit that connection and label affected
   suggestions **competing edges**. Other unambiguous boundaries can still connect
   the rest of each part.
6. Validate each inferred cluster as a connected, valid native shell. Failed
   classification/cluster checks leave conservative review groups. Preserve every
   source reference exactly once in the returned suggestions and never confirm
   membership or create solids automatically.

Known shell membership is authoritative input, not inferred from color, object
names, normal direction or what happens to be tangent. The native sewing API
assembles contiguous shapes and exposes topology checks; it does not recover
lost engineering part intent. [OCCT sewing reference](https://www.occt3d.com/dev/doc/refman/html/class_b_rep_builder_a_p_i___sewing.html).

## Bearing and wheel example

The native fixture uses a wheel with a cylindrical bore and an annular bearing
whose outside cylinder occupies the same interface. Each has four faces.

- With retained shells: **two four-face groups**, preserving the complete wheel
  and bearing. Both can be sewn into valid solids after explicit confirmation.
- With only loose faces: **two three-face groups plus two separate contact faces**.
  Each contact face remains for review; the algorithm does not assign it to the
  wrong part or combine the wheel and bearing. Every group remains unconfirmed.

If the exporter removed one of the coincident faces, geometry alone may not say
which component owned it or whether both components need a copy. The user can use
Copy surfaces to assign a retained surface to both groups after reviewing intent.
There is no automatic arbitrary assignment, duplication or surface creation.

## Limits and preservation

This is conservative body recovery, not a proof of original component identity.
Two different open sheets can have one perfectly compatible shared edge; without
source structure their intended separation can be underdetermined. All proposals
therefore require membership review, even when the result forms a closed shell.

Full-boundary matches are supported; partial overlaps and one long edge matched
to several shorter edges remain for manual grouping. This increment does not add
global search across separate parts, cavity inference, geometry splitting, hole
filling, automatic orientation-based assignment, or probabilistic confidence scores.
Large tolerances can still connect unintended edges: use a distance appropriate
to the import and inspect the proposals before sewing.

The surface search does not edit BReps, placements, native owners, materials or
document objects. It returns draft memberships using the existing guarded source
references. Apply/Undo, save/reopen, visibility restoration, History editing,
manual move/copy and the separate Show adjacent objects action retain their
existing behavior. No schema, public command ID, native library or UI layout changed.

## Verification and delivery

| Check | Retained evidence |
| --- | --- |
| Source acceptance | **96 passed**, zero failures/errors: [receipt](source-result.json), [log](source-tests.txt) |
| Installed acceptance | **96 passed**, zero failures/errors, 64.776 seconds: [receipt](installed-result.json), [log](installed-tests.txt) |
| Actual installed bearing/wheel workflow | Both source representations produce the expected groups with unchanged source BReps: [receipt](capture-result.json) |
| Loose-face ambiguity screenshot | [Four review groups](loose-surfaces.png), [native geometry](loose-surfaces-geometry.png) |
| Retained-shell screenshot | [Two complete groups](retained-shells.png), [native geometry](retained-shells-geometry.png) |
| Packaging and installation | [Script target build](script-build.log), [two-file hashes, 302 protected files and rollback](installation.json) |

Screenshots are actual installed FreeCAD task controls operating on native fixture
geometry, not mockups. The same approved panel renders both outcomes; differences
are inferred membership and review labels, not UI changes.

Source suite: **96 passed**, zero failures/errors, including the preceding 86
STEP/grouping/import/mesh/file-workflow checks and ten new auto-group cases.
Native cases include the wheel/bearing fixture with and without retained shells,
point/edge/face contact between boxes, tangent cylinders, crossing/partial edges,
nearly overlapping sheets, complete circular boundaries, a tolerance-sized gap,
three-way edge competition, cancel/Apply/reopen and preservation of all inputs.
The existing 312-face fixture still yields twelve unconfirmed 26-face groups.

An initial check caught two nearly overlapping sheets being grouped because
exact intersection did not see their small gap. Native fuzzy intersection using
the requested distance fixed that case before installation. The passing source
suite completed in 64.640 seconds.

The scoped installer packages only `surface_groups.py` and `TestSurfaceGroups.py`,
backs up both, verifies source/build/runtime hashes and preserves 302 other runtime
files. The existing owner session, documents and settings stay untouched. Restart
the same FreeCAD Plus app to load the new module.

Runtime: `C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/app`.
`run.py regressions` tests the source; `install.py` performs the guarded two-file
installation; `run.py installed regressions` tests normal installed startup;
`run.py installed capture` creates the native bearing/wheel screenshots.
Each runner uses a unique disposable document directory and isolated profile.
Final validation directories are `step-auto-group-source/run-5b85de2337`,
`step-auto-group-installed/run-dbabdc3882` and
`step-auto-group-installed/run-6ddf913d2b` beneath the runtime's `validation` folder.
No hosted CI or native build is needed; publication uses `[skip ci]` under the
December hosted-minutes policy. Retained build log whitespace may be trimmed.
