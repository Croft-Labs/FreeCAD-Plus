# STEP solid organization and optional child parts — December 7, 2026

Owner approved individual solid organization: “Approved, implement it now.
Stage 2 needs to organize all 56 solids individually while preserving the STEP
structure. Only sewing should be skipped for solids.” The later requested
“Make each solid its own part” importer option was separately previewed and
approved with **“Approve and implement.”**

## Use

- To keep the imported source structure and organize its solids, leave **Make
  each solid its own part** unchecked and choose **Import and organize geometry**.
  Stage 2 exposes individual `SolidN` members, expandable groups, group/member
  visibility, Show/Hide selected, Show only selected/group, Restore view,
  adjacent-object search and move/copy memberships. Apply retains groups;
  Cancel discards only later draft changes. Done finishes organization.
- To create separate parts during import, check **Make each solid its own part**
  and choose Done or Apply. This adds one child part per solid beneath its
  original source part. Placements and face colors are preserved; the original
  compound remains hidden source geometry. Loose faces/curves remain under the
  source part. The new child parts appear in the existing Parts/Assembly workflow.
  An explicit later geometry-group task operates within the chosen child part.
- Stage 3 processes only loose surfaces, including the surface subset of mixed
  groups. Existing solids stay intact and are explicitly skipped. Solid-only
  imports complete at stage 2 without invoking sewing.

Group copy adds membership in another group referencing the same original
geometry; it does not translate or duplicate the original STEP source. Visible
copies are displayed once. Grouping remains within the source definition;
it does not move parts across assemblies or create occurrence-specific edits.
Repeated source products retain shared definitions. Optional child-part creation
also happens once per source definition, so repeated instances remain shared.

## Approval and narrow scope

The [solid-group preview](../step-solid-groups-preview-20261207/README.md) is approved,
superseding its earlier pending status. Companion `c4e82735f9ba` was re-inspected
with valid fingerprint
`24bb26232f57589b25f69d370beda06cf53094903b468d0157eeecf7294a51c6`.

The added option has its own [direct screenshot](proposed-solid-parts.png) and
[Qt mockup source](solid-parts-preview.py), companion `6dadd3351ee9`, valid fingerprint
`8c3514031d4b82fa1b2f30a7441fc450b2adf5f454f622071379b360b664c08b`.
Its baseline is the approved solid-group mockup, commit
`051fc47` in the isolated preview fixture. Only `preview.py` was allowed to change.
No tool approval state was set; the explicit chat replies supply approval.
Mockups use synthetic data and are distinct from the installed captures below.

Production scope is four existing operation modules: `shape_import`,
`shape_import_task`, `surface_groups`, `surface_group_task`, plus their two test
modules. Shared task controls, native sewing evaluator, native libraries,
unrelated rendering, owner session/settings and source STEP remain unchanged.
The new member presentation is scoped to geometry groups and their task.

## Data, display and recovery

Inventory retains each `SolidN` as an atomic source reference and indexes only
faces outside those solids as `FaceN` sewing candidates. Persisted groups retain
the existing `SurfaceSource*` link slots and object identities. Accepted edits
upgrade `SurfaceGroupVersion` to 2 and add `HiddenMembers` indexes. Reading old
version-1 face groups does not migrate them; they remain editable, and old sewing
results keep working. Version-2 mixed groups require the updated app; the old
face-only implementation must not be used to edit them.

Group compounds contain all member geometry independently of visibility. Their
scoped native Coin presentation draws only visible memberships, retains face
colors/transparency and suppresses duplicate visible membership. The original
source BReps remain unchanged. Residual curves/points in mixed compounds get a
retained derived presentation, so hiding the original compound cannot erase them.
Temporary selection/isolation stays in the task and restores on Cancel/close.

Sewing obtains guarded loose-face references both in task preview and in saved
result recompute; it never flattens solid members through a mixed compound's
`Shape.Faces`. Source geometry and any existing solids remain untouched by sewing.
Atomic group Apply and importer Apply retain the existing shared lifecycle.

Identity checks include topology and member location, detect reordered/replaced
solids and preserve original face-only guard compatibility. New guards use native
analytic bounds with triangulation disabled: normal display meshing can otherwise
change curved-shape bounding boxes. The owner's file exposed five remaining
rounding differences of roughly `1e-9` in mass properties after reload. Typed
guard comparisons allow only `1e-8` absolute / `1e-12` relative numeric variation,
while preserving exact structure, counts and strings. A bounded native-shape
cache avoids repeatedly evaluating unchanged analytic geometry.

Child-part creation runs inside the import transaction: Cancel before Apply
creates nothing, failures roll back, and Undo removes import plus child parts
together. Each child contains a stored native solid with source provenance;
unique part labels are generated. The retained source compound is marked as
separated and excluded from subsequent group inventory to avoid offering the
same solids again. Children are independent stored solids, not live sewing results.

## Verification and delivery

The source suite passes **123 checks**, including the original surface/import
coverage and new whole-solid, mixed-group, curved-meshing, visibility, legacy,
rollback, Undo, repeated-definition, colors, placements and save/reopen cases.
[Source receipt](source-result.json) · [source log](source-tests.txt).

The owner's actual file was exercised through File > Import > STEP with colors,
normal cursor/input, direct stage-2 handoff, individual visibility and isolation,
move/copy, group Apply, sewing exclusion and save/reopen. All 56 members remained
present. Optional import produced 56 child parts and reopened independently;
each child's volume and center exactly matched its corresponding source solid,
and colors matched. Source-file SHA-256 was unchanged. Private documents,
geometry, labels, screenshots and detailed numeric diagnostics remain outside
the repository. Aggregate native compound volume differs from the sum of its
members in this file; preservation is checked against each actual source solid,
not that different aggregate measure.

Installed verification also passes **123 tests**, zero failures/errors, in
88.803 seconds ([result](installed-result.json), [test log](installed-tests.txt)).
The installed owner-file run passes both workflows and save/reopen
([sanitized result](private-file-result.json)); all detailed private geometry
diagnostics remain external. The public synthetic capture also passes both
workflows ([result](capture-result.json)). Direct screenshots of real installed
functionality, using synthetic geometry:

- [Importer and stage navigation](import-review.png)
- [Individual solid group controls](groups.png)
- [Organized geometry viewport](organized-viewport.png)
- [Existing solids skipped only in sewing](solids-skip-sewing.png)
- [Make each solid its own part](make-solid-parts.png)
- [Created child-part geometry](parts-viewport.png)

All six screens were inspected. The capture waits for native repaint after
finishing import; capturing before that repaint produced a blank early image,
which is not retained as final evidence. Six script copies are delivered with rollback; the
installation manifest protects **302 other runtime files**, including native
modules, executable and launcher. Restart the existing FreeCAD Plus app to load
the update. No owner session or separately installed app is modified.

`run.py regressions` runs source overlays; `run.py installed regressions` tests
normal startup. `capture` executes both real native workflows, defaults to a
synthetic 56-solid STEP, or accepts `input=<local STEP>` for a private isolated
run. Reopen diagnostics accept `reopen-from=<validation directory>`.
`install.py` packages only the six listed script copies after passing source
checks. Runtime/validation stay under the existing external FreeCAD-Plus root.
Hosted Actions are skipped under the December allowance policy; commits use
`[skip ci]` and the configured fork is verified after push.
