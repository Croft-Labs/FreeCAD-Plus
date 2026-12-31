## 2026-12-30 · Recovery during PLM Save

The owner approved the draft.html interaction in chat after reviewing
the Save conflict simulation against 37b809a02d. See the
[save workflow](CROFT_PLM.md#save-current-edits-with-a-different-working-copy)
and [verification](WORK_STATE.md#2026-12-30--recovery-during-plm-save).

## 2026-12-30 · History group preferences

Owner approved [local History preferences](ui-ux-specs/COMPONENT_PANEL.md#history-group-preferences--december-30-2026)
in chat. See [verification](WORK_STATE.md#2026-12-30--history-group-preferences).

## 2026-12-30 · Feature switching

The owner approved the [switch prompt](ui-ux-specs/TASK_PANEL.md#switching-features--december-30-2026)
in chat. [Installed verification](WORK_STATE.md#2026-12-30--feature-switching-and-visibility-after-sketcher)
includes the empty visibility transaction regression.

## 2026-12-30 · One-way plane sharing

Private supports use Private_Plane_XX. Sharing assigns a public Plane_XX default and preserves links. A separate New Plane can replace a feature's support while the shared plane stays in History.

## Completed December 29, 2026 — Reorder features with private support planes

A local support travels with the first feature that consumes it. History still
enforces its real upstream dependencies and protects explicit History planes.

## Completed December 29, 2026 — History reference image attachment warnings

Invalid insertion lines indicate the dependency restriction. On release, the
dialog and Components panel identify the image and plane and describe the outcome.

## Completed December 29, 2026 — History previews for hidden sketches and images

Selecting hidden sketches and reference images in History displays their geometry in
the configured selection color. Deselecting removes the preview. Stored visibility,
Undo and viewport picking stay independent of the temporary display.

## Completed December 29, 2026 — Extrude repeat Apply checks

The disposable UI check covers a second Apply after clearing references, switching
limit modes, and selecting a new profile. Cancel preserves committed geometry.

## Completed December 29, 2026 — Consecutive Extrude operations

Regression coverage applies a second extrusion to a picked face in the same task.
The second feature owns its own references. Cancel leaves both applied results intact.

## Completed December 29, 2026 — Extrude after Apply

Apply brings the profile list into view and directs the next selection to it.
Cleared references stay empty when toggling between face and shape.

## Completed December 29, 2026 — Extrude start and end references

Extrude has separate face, plane and shape picks for each active limit. Each limit
can return from its own plane editor. Both sides preserve their selections when
changing the number of sides during editing.

## Completed December 29, 2026 — Axis reselection

Clearing either point reactivates that field. Only the active axis references
are highlighted, and point fields use the viewport endpoint hints.

## Completed December 29, 2026 — Shared axis picker

Revolve and linear and polar pattern steps support an ordered pair of linked 3D points.
Existing straight references and component defaults remain available.

## Completed December 29, 2026 — Preview click tolerance

Allow slight pointer drift when picking planes through an image, with full
movement after the drag threshold and precise resize and rotation handles.

## Completed December 29, 2026 — Reference Image preview

Pick existing attachment planes through a visible preview. Regression checks verify
the underlying plane, attached field, image width and transparency.

## Completed December 29, 2026 — Plane source picker

Sketch, Reference Image, Trim / Split, Mirror and Extrude now share radio choices
for picking existing support and creating or editing a plane. Verified view and
History selection, draft restoration and narrow panel feedback in the isolated harness.

## In-task construction planes | December 29, 2026

- [x] Host the [Plane editor](ui-ux-specs/TASK_PANEL.md#one-level-plane-editor--december-29-2026)
  one level deep in Sketch, Reference Image, Trim / Split, Mirror and Extrude.
  Keep a new support local by default, support promotion and reopen, and group
  plane creation and editing with the parent's native Undo step.

## Cached intersection diagnostics | December 29, 2026

- [x] Warn on restore and recompute for missing saved intersection curves,
  including apparently healthy section sketches. Reset after repair.

## Sketch reference loss | December 29, 2026

- [x] Warn before [sketch deletion](ui-ux-specs/MODEL_VIEW_WINDOW.md) breaks
  downstream subelement links and identify missing Revolve profile and axis picks.

## Reference image transparency | December 29, 2026

- [x] Make [reference image transparency](ui-ux-specs/TASK_PANEL.md) default
  to zero and keep the editor usable across 0-100% at high zoom. Test a
  fully transparent saved reference and restoration in the same session.

## Sketch selection on press | December 29, 2026

- [x] Recheck [symbol and geometry picks](ui-ux-specs/MODEL_VIEW_WINDOW.md)
  on mouse press when hover is stale. Cover crossing strokes and blank space.

## Constraint symbol picking | December 29, 2026

- [x] Give visible symbols priority over sketch strokes in
  [nearby selection](ui-ux-specs/MODEL_VIEW_WINDOW.md). Verify overlapping
  spline symbols in disposable copies at two magnifications and preserve
  the separate geometry and constraint choices.

## Constraint hover and selection | December 29, 2026

- [x] [Constraint hover](ui-ux-specs/MODEL_VIEW_WINDOW.md) previews geometry
  for the duration of the hover. Picking keeps only the constraint selected
  and clears the temporary preview without requiring pointer movement.

## Sketch constraint coverage | December 29, 2026

- [x] Cover all 19 native constraint types in the
  [nearby selection](ui-ux-specs/MODEL_VIEW_WINDOW.md) suite. Include hidden
  spline Weight, Internal Alignment and three-reference previews.

## Sketch constraint selection | December 29, 2026

- [x] Fix [nearby sketch selection](ui-ux-specs/MODEL_VIEW_WINDOW.md)
  for coincident vertices, constraint picks, hover feedback and spline Block placement.
  Verified in the working installation on disposable sketches.

## Sketch spline editing | December 29, 2026

- [x] Remember the [spline editing mode](ui-ux-specs/TASK_PANEL.md#b-spline-creation)
  and ordered through points across editing, saving and reopening. Approved
  for the working installation with disposable sketch verification.

## December 29, 2026 | Sketch selection and History labels

- [x] Approved in chat with distances omitted. Implemented and installed
  [Select…](ui-ux-specs/MODEL_VIEW_WINDOW.md#selection-behavior),
  [Local variables](ui-ux-specs/TASK_PANEL.md#sketch-local-dimensions-and-shared-variables--december-4-2026)
  and [native feature labels](ui-ux-specs/COMPONENT_PANEL.md#history-feature-names--december-15-2026).
  [Checks and rollback](WORK_STATE.md#nearby-selection-and-labels--december-29-2026).

## December 29, 2026 | Sketch dimension units

- [x] Preserve [units entered in the sketch table](ui-ux-specs/TASK_PANEL.md#sketch-local-dimensions-and-shared-variables--december-4-2026)
  on individual constraints. [Installed P-51 checks](WORK_STATE.md#sketch-table-units--december-29-2026).

## December 29, 2026 | Sketch reference loading

- [x] Defer the premature geometry lookup when a linked sketch loads after
  its dependent. [Verified in the working installation](WORK_STATE.md#sketch-reference-loading--december-29-2026).

## December 29, 2026 | PLM project revisions

- [x] Default all active projects to [Latest at all levels](CROFT_PLM.md#project-actions-and-child-working-copies)
  with an explicit As saved choice. See [installation checks](WORK_STATE.md#latest-at-all-levels--december-29-2026).
- [x] Approved and installed [part-based projects and current revision actions](ui-ux-specs/COMPONENT_PANEL.md#project-revisions-and-plm-actions--december-29-2026).
  [Working installation checks](WORK_STATE.md#plm-project-revisions--december-29-2026).

## December 28, 2026 | Relationships

- [x] Approved and delivered [adjustable columns and linked History and viewport selection](ui-ux-specs/COMPONENT_PANEL.md#inspect-a-related-item).
  [Installed verification](WORK_STATE.md#relationships-selection--december-28-2026).

## December 25, 2026 | Components panel

- [x] Create dependency-checked History groups, reveal viewport picks in
  History, outline selected reference images, show PLM status badges, and
  default to a two-thirds Components and one-third Properties split.
  See the [Components panel specification](ui-ux-specs/COMPONENT_PANEL.md).

## December 25, 2026 | PLM projects

- [x] Open and manage the top-level file from Projects, identify the active
  component, and resume child working copies through Save and separate Check In.
  See the [verified working installation](WORK_STATE.md) and [project workflow](CROFT_PLM.md).

## December 17, 2026 · Croft PLM navigation

- [x] Implement the December 21 [approved Last Edited and Recent Files behavior](ui-ux-specs/COMPONENT_PANEL.md#croft-plm-document-navigation--december-17-2026).
- [x] Implement the approved [single-document workflow](CROFT_PLM.md#croft-plm-document-workspace--december-17-2026)
  for projects, nested collections, component browsing and saved-revision comparisons.

## December 17, 2026 · Modeling follow-up

- [x] Clone browsing with excluded children, material snapshots, linked
  topology names, PLM tree teardown and sketch confirmation.
- [x] Pattern input diagnostics, surface error details and degree formatting.
- [x] Cap shape and orientation, blend setbacks and joining, fold and
  curvature checks, extended materials, CAM and FEM startup recognition,
  and purchased product link inheritance.

## December 16, 2026 · Engineering and modeling

- [x] [Procurement](CROFT_PLM.md), source relationships, lists, costs and filters.
- [x] Materials, natural finishes, physical properties, measured overrides,
  native CAM and FEM handoff and saved PLM summaries.
- [x] Searchable History geometry for Clone and Copy / Extract Bodies.
- [x] Tangent Cap, Surface Blend, guided terminal points and loft checks.
- [x] [Five modeling repairs](MODELING_ISSUES.md), placement transparency and
  History visibility regression coverage.
- [ ] Future stock allocation, cutting plans, kerf, allowances and remnants
  remain excluded by the owner.

## Approved development changes · December 15, 2026

- [x] Filter and bulk-select checked-in drafts in [Release revisions](CROFT_PLM.md#release-selection).
- [x] Separate the number and name in History, put part numbers on document
  tabs and keep the application name and version in the main window title.
- [x] [Copy / Extract Bodies](ui-ux-specs/TASK_PANEL.md#copy--extract-bodies)
  in the active component, including local associative copies and snapshots.
- [x] Install the complete verified batch and the previously deferred
  changes in the [working copy](WORK_STATE.md).

## Croft PLM collection save · December 15, 2026

- [x] Recover from [temporary Windows rename failures](MODELING_ISSUES.md#intermittent-access-denial-during-save-collection)
  without rebuilding the selection or overwriting an existing collection.

## Croft PLM purchasing · December 15, 2026

- [x] Implement [four purchasing columns](CROFT_PLM.md#purchasing-details),
  a private per-part reference and optional one-time import in development.
  The owner subsequently authorized the working installation.

## Viewport defaults · December 15, 2026

- [x] Start Extrude and linear patterns at a [rounded quarter of the shorter visible side](ui-ux-specs/TASK_PANEL.md#viewport-defaults-for-extrude-and-linear-patterns--december-15-2026).
  Cover body, sketch and component patterns, both grid directions and
  linear steps in multi-transforms. Preserve edited and saved dimensions.

See the [development checks and working copy status](WORK_STATE.md).

## Reusing child geometry · December 15, 2026

- [x] Add optional [Unite bodies](PARTS_COLLECTIONS.md#united-clones) to Clone.
  Preserve the source occurrences, visible finishes and one patternable solid.
  Show invalid contact directly beneath the checkbox.
- [x] Explain all four Part Type choices. [Unload independent children](PARTS_COLLECTIONS.md#excluding-an-independent-child--december-15-2026)
  while retaining promoted geometry, downstream patterns and Croft placement pins.
- [x] Support repair of the existing Clone after a revision loses the recognized
  source body. Keep the downstream feature identities.
- [x] Review named clones and dependent patterns when removing an instance.
  Require confirmation and restore the whole change with Undo.

See [source and runtime evidence](WORK_STATE.md). Installation is tracked separately.

## Croft PLM for FreeCAD Plus — December 14, 2026

- [x] [Managed plate history](CROFT_WORKSPACE.md) with protected setup copies, FFF outputs, verified local export and schema 6 recovery.
- [x] Shared [project workspace](CROFT_WORKSPACE.md), explicit project roots,
  related files, downstream artifact storage and pinned CAD mesh publication.

Use the owner's nine-step sequence. Checkmarks record completed scope.
All nine steps have been checked with isolated FreeCAD profiles.
Migration of personal files is an explicit user action.

- [ X ] 1. Finish [independent part files and collections](PARTS_COLLECTIONS.md).
- [ X ] 2. Establish the [Croft PLM engine and relational database architecture](CROFT_PLM.md#data-integrity-and-recovery).
- [ X ] 3. Implement optional [PLM preferences, storage and backups](CROFT_PLM.md).
- [ X ] 4. Implement the [PLM browser and managed file operations](CROFT_PLM.md).
- [ X ] 5. Implement checkout, check-in, change sets and abandonment.
- [ X ] 6. Implement revisions, releases, obsolescence and effectivity.
- [ X ] 7. Implement revision-controlled assemblies and dependency management.
- [ X ] 8. Implement BOM, where-used, comparison and historical reconstruction.
- [ X ] 9. Complete [migration, recovery and regression testing](evidence/croft-plm-recovery/README.md).

- [ X ] Follow-up to Step 9. [Native backup and recovery](ui-ux-specs/COMPONENT_PANEL.md#croft-plm-native-backup-and-recovery--december-14-2026)
  approved and verified in the development runtime.

## Parts and collections migration — December 13, 2026

- [ X ] 1. Preserve the source and working app, rehearse recovery and freeze representative [test documents](evidence/parts-collections-phase1/README.md).
- [ X ] 2. Define [file formats, identities and reference rules](PARTS_COLLECTIONS.md).
- [ X ] 3. Separate part storage while retaining legacy compatibility. [Native checks](evidence/parts-collections-phase3/README.md).
- [ X ] 4. Preserve editing, save, Undo/Redo and recomputation across files in one tab. [Native checks](evidence/parts-collections-phase4/README.md).
- [ X ] 5. Implement collection membership, nesting and cycle prevention. [Membership checks](evidence/parts-collections-phase5/README.md).
- [ X ] 6. Organize the Parts panel and handle duplicate and unavailable memberships. [Working panel](evidence/parts-collections-phase9/README.md).
- [ X ] 7. Support independent file and collection operations. [Backend checks](evidence/parts-collections-phase7/README.md).
- [ X ] 8. Convert copies of legacy documents and verify references. [Checks](evidence/parts-collections-phase8/README.md).
- [ X ] 9. Exercise the modeling, assembly and recovery regression suite. [Results and pre-existing failures](evidence/parts-collections-phase9/README.md).

Independent creation and copy-only conversion are installed under Parts →
Files & collections. Ordinary New remains schema 10. No owner files were converted.

## Image Trace curve refinement — December 13, 2026

- [ X ] Merge neighboring segments and fit smooth tangent joins within tolerance.
- [ X ] Produce true circles, ellipses and compact periodic splines where suitable.
- [ X ] Preserve older profiles on recompute and verify closed DXF, editing and extrusion.
[Results](evidence/trace-fit-20261213/README.md).

## Image Trace — December 13, 2026

- [ X ] Review the task and separate blur, threshold and smoothing controls.
- [ X ] Support reference images and embedded files with shared placement.
- [ X ] Create editable closed profiles and export scaled closed DXF polylines.
- [ X ] Check extrusion, calibration, linked updates, persistence and DXF.
[Workflow evidence](evidence/image-trace-20261213/README.md).

## Editable Text, shared anchors and multi-body Extrude — December 13, 2026

- [ X ] Obtain direct review of Text, Extrude and the shared placement supplement.
- [ X ] Add closed editable lettering and a reusable custom point picker for Text and Reference Image.
- [ X ] Keep one Extrude History entry while allowing separate New bodies and partial cutter contact.
- [ X ] Verify seven fonts, installed workflows, downstream protection, Undo and cold reopen.
- [ X ] Install checked Python files with rollback. [Evidence and baseline exception](evidence/text-profile-20261213/README.md).

## Fixed to parent (Ground) — December 10, 2026

- [ X ] Obtain direct screenshot approval for the single Assembly toolbar button.
- [ X ] Apply per-component direct-parent locks immediately, retaining current poses.
- [ X ] Verify multiple children/parents/documents, rollback, Undo/Redo and persistence.
- [ X ] Pass 63 source and 63 installed assembly checks; test copied relay and cold reopen.
- [ X ] Install eight Python payloads; preserve 352 protected files and five original CAD files.

[Approval, implementation and delivery](evidence/fixed-parent-20261210/README.md).

## Assembly constraint crash and type audit — December 10, 2026

- [ X ] Reproduce and repair the complex input highlight crash on a copied assembly.
- [ X ] Exercise all 13 native constraint types through creation, editing and persistence.
- [ X ] Reject singular Plus Gears/Belt inputs before entering the native solver.
- [ X ] Install four scoped payloads; verify 61 passing checks and record three
  unchanged baseline selection failures, preserving five original model files.

[Cause, coverage and receipts](evidence/assembly-constraints-20261210/README.md).

## Saved-model backup cleanup — December 10, 2026

- [ X ] Implement exact-model FCBak cleanup after successful save and committed close.
- [ X ] Verify native save/close prompts, failure preservation and application exit.
- [ X ] Install four Python files and pass 17 installed checks with protected files unchanged.

[Implementation and delivery](evidence/backup-cleanup-20261210/README.md).

## Parts deletion repair — December 8, 2026

- [ X ] Reproduce native definition deletion leaving a broken incoming instance.
- [ X ] Obtain direct preview approval for atomic part/instance deletion review.
- [ X ] Implement scoped key routing, reference/context guards and transactional cleanup.
- [ X ] Pass 17 source and 17 installed checks, plus real-file Delete/Cancel,
  Undo/Redo, original-file preservation and separate saved-copy reopening.
- [ X ] Install five Python payloads; verify 293 protected files and the shortcut.

[Approval, evidence and delivery](evidence/part-delete-20261208/README.md).

## Coordinate display and split-import cleanup — December 7, 2026

- [ X ] Reproduce hidden-ancestor axes and missing label alpha in the owner file.
- [ X ] Preserve ancestor Bodies Only filtering and native image annotation alpha.
- [ X ] Remove redundant imported compounds after child-solid separation, retaining
  loose content and provenance; verify transactional and save/reopen behavior.
- [ X ] Install the scoped update and reopen the cleaned owner document with its
  56 named parts, hierarchy, appearance and visibility preserved.
  [Verification and baseline limitations](evidence/coordinate-import-20261207/README.md).

## Active-part focus and viewport component selection — December 7, 2026

- [ X ] Inspect fade and selection paths; render native baseline and proposal.
- [ X ] Approve [direct preview](evidence/component-focus-preview-20261207/README.md).
- [ X ] Implement view-local 75% fade outside the active subtree across editing
  contexts, and geometry-to-component highlighting in Parts and Assembly.
- [ X ] Verify repeated/imported/nested components, lifecycle and preservation;
  install and check the existing Plus app. 122 targeted installed checks pass.
  [Delivery and native screenshot](evidence/component-focus-20261207/README.md).
- [ X ] Verify the actual 56-solid owner STEP file; correct native cache refresh
  truncating the active occurrence to an ancestor. All 56 installed fade/activation/
  viewport-click checks and ten focused regressions pass; source stays unchanged.
  [Real-file correction and evidence](evidence/component-focus-file-20261207/README.md).

## Guided Loft implementation — December 7, 2026

- [ X ] Optional shared guide collector with per-profile intersection feedback.
- [ X ] Rational curve-network solid/sheet evaluator; preserve ordinary Loft.
- [ X ] Linked guide slots, recompute, save/reopen and edit lifecycle.
- [ X ] Sketch guides and all three 3D Curve methods exercised in the native app.

[Delivery and verification](evidence/loft-guides-implementation-20261207/README.md).
This later implementation supersedes the earlier guided-Loft deferrals below.
Tangent/curvature constraints, guided holes and guided Closed/Ruled modes remain
outside the bounded first release.

## File import rework — three-tier workflow delivered December 7, 2026

- [ X ] Prepare owner-requested individual-solid stage-2 workflow and direct previews.
- [ X ] Approve expanded screens, implement solid/mixed group membership and
  visibility, skip solids only in sewing, verify persistence and the owner file.
- [ X ] Separately approve and implement optional child part per solid beneath
  preserved source parts; retain hidden original geometry, colors and placements.
  123 source/installed checks and both workflows on the owner's file pass.
  [Delivery and direct screenshots](evidence/step-solid-groups-20261207/README.md).

- [ X ] Diagnose the logged import ownership failure and whole-panel blanking path.
- [ X ] Prepare STEP workflow, isolated Qt proposals, format inventory and acceptance plan.
- [ X ] Owner implementation authorization; native isolated ownership-error reproduction.
- [ X ] First IMP-02–05 increment: read-only History recovery, staged STEP/IGES/BREP mapping,
  shared/native insert guards, 63 source/installed checks and independent STEP reopen.
- [   ] Finish IMP-02–05 breadth: third-party STEP/AP242 corpus, legacy command routing,
  large assemblies and additional unsupported source graph cases.
- [ X ] Route bundled STEP entry points through review before native options:
  File Import/STEP with colors, Part plain/colored import, Open, reader aliases,
  recent/drop dispatcher paths and compressed STEP. Correct native command Apply
  transaction ownership. [Routing audit and evidence](evidence/step-routing-20261207/README.md).
  The historical Part_ImportStep command is not registered in this build;
  third-party routes and other format qualification remain outside this audit.
- [   ] IMP-06–08: qualify remaining formats in the planned batches.
- [ X ] Restore visible three-stage intake navigation and direct surface-review
  handoff; explain solid-only imports and correct the idle native busy cursor.
  111 source/installed checks, including real menu-to-solid creation, pass.
  [Diagnosis and delivery](evidence/step-handoff-20261207/README.md).
- [ X ] Prepare Sew surfaces / Solid body utility previews and backend findings.
- [ X ] Revise proposal for STEP-declared structure plus many surface/body groups.
- [ X ] Preserve native STEP product hierarchy/shared instances; keep ordinary
  surface leaves in their owning part instead of making a synthetic part per face.
- [ X ] Implement expandable/visible groups, isolation, adjacent-edge search,
  move/copy and explicit membership confirmation within the active source part.
- [ X ] Separate third-tier native sewing/solid preview and atomic per-group output;
  verify tolerance binding, topology, History editing, Undo and persistence.
- [ X ] Strengthen Find groups: preserve retained shells, require mutually unique
  aligned full edges and native sewing validation; leave overlapping/contact faces
  and competing mates for review. [Automatic grouping evidence](evidence/step-auto-group-20261207/README.md).
- [ X ] 86 source/installed checks; real STEP twelve-group/eight-solid workflow
  and independent reopen after source-file removal.
- [ X ] Mixed solid/surface compounds: atomic solids, loose-face-only sewing and
  retained residual curves/points; optional separate child parts for solids.
- [   ] Cross-part surface recovery and
  multi-shell cavity inference remain outside this bounded implementation.

[Approved three-tier delivery and direct installed screenshots](evidence/step-workflow-20261207/README.md)
supersede the earlier two-tier and single-group proposals.

[Import rework plan and direct preview evidence](IMPORT_REWORK_PLAN.md).
[Installed import delivery](evidence/import-fix-20261207/README.md) and
[preview-only sewing proposal](evidence/sew-surfaces-preview-20261207/README.md).
Stable IMP work items and remaining exit gates live in the plan.

## Unified 3D Curve and first-object numbering — December 7, 2026

- [ X ] Owner-approved radio-method panel and Straight/Smooth options.
- [ X ] Through Points, From Two Sketches, and Sketch + Depth in the shared workflow.
- [ X ] Associative source slots, quantities, transactions, editing and persistence.
- [ X ] Start default sketch/3D curve names at 001; preserve existing names and other types.
- [ X ] Native build, scoped installation, 27 installed checks, independent reopen and six output captures.

Current input boundaries and delivery evidence are recorded in the
[implementation record](evidence/curve3d-implementation-20261207/README.md).
Multi-edge sketch contours, closed depth laws, automatic corner rounding and
guided Loft integration remain outside this first increment.

## Shared panel keyboard controls — December 7, 2026

- [ X ] Approved native keyboard preview: Tab/Shift+Tab navigation and Enter-to-Done.
- [ X ] Shared implementation preserving existing validation, calculation and rendering.
- [ X ] 47 final source and 47 installed checks, including real keyboard commits.
- [ X ] Install one shared runtime module plus five regression modules; preserve 275 other files.

[Keyboard delivery evidence](evidence/task-panel-keyboard-20261207/README.md).

## Guided Loft preview and feasibility — December 7, 2026

- [ X ] Render the optional guide collector and invalid/no-guide states using native Qt.
- [ X ] Assess current solver and execute isolated upstream guided-sheet/solid experiments.
- [ X ] Record valid geometry/Boolean evidence and failed automatic strict-accuracy checks separately.
- [ ] Owner review of the concrete workflow and proposed bounded scope.
- [ ] Implement guided evaluation, tolerance enforcement, persistence and full native acceptance after authorization.

[Preview and backend assessment](evidence/loft-guides-preview-20261207/README.md).
Production/installed Loft remains unchanged; guide functionality is not delivered.

## Loft profiles and curves — December 6, 2026

## Remaining Plus workflow migration — December 7, 2026

Completed and installed the owner-selected remaining table: Shell; Clone/Extract;
Sketch Symmetry; instances; Move Components; assembly constraints/joints; Mesh From
Shape; measurements and measurement popups; Reference Image; Appearance; Variables;
missing-file recovery; and native Part naming/confirmation tasks. Shared native
adapters retain the original calculations and specialized previews. Primitives
and Loft guide curves remain deferred.

219 distinct installed regression checks pass across isolated GUI runs. The final
adapter patch passes 45 host/joint and 16 Sketch Symmetry checks, plus two checks
and 14 actual installed panel captures. One Variables annotation test requires a
fresh GUI process; the grouped failure and successful isolated rerun are retained.
24 installed files match source/candidate hashes; 136 other Python modules/executable
and the launcher/shortcut are preserved, with 25 calculation/unselected source
files also verified unchanged. The original owner session remains open; restart
Plus to load the complete update. [Evidence and direct screenshots](evidence/remaining-task-panels-20261207/README.md).


- [ X ] Implement the owner-approved ordered Profiles / Profile curves lists, minimum two rows, reorder, per-profile subsets and connected/closed validation.
- [ X ] Retain shared rendering/lifecycle and native solid/sheet calculations; adapt only grouped inputs and their linked persistence.
- [ X ] Preserve legacy whole-profile recipes and verify editing, Undo/Redo, source recompute and save/reopen.
- [ X ] Install the scoped Python files; all 38 installed Loft/main-modeling regression checks pass.
- [ ] Guide curves — explicitly deferred by the owner.

[Implementation and installed evidence](evidence/loft-profiles-20261206/README.md).

## Handle audit — December 6, 2026

- [ X ] Audit modified-operation direction, placement, signed drag updates and existing legacy controls in installed Plus and unchanged FreeCAD.
- [ X ] Correct the confirmed dress-up placement/direction, missing independent controls and reversed-arrow presentation findings, with focused regression checks.
- [ X ] Restore Shell thickness, add camera-sized shared graphics and native on-top picking, and install the scoped Python update without changing evaluators.

[Original audit](evidence/handle-audit-20261206/README.md) and [installed correction evidence](evidence/handle-fixes-20261206/README.md).

## Construction and sketch shared panels — December 6, 2026

- [ X ] Owner explicitly resumed Plane creation/editing, Sketch placement, Projection, Intersection and Sketch Linear/Circular Patterns.
- [ X ] Adopt the applicable shared controls, previews, persistent selections, handles, errors and completion lifecycle.
- [ X ] Preserve existing calculations/persistence and unselected workflows; 41 files verified unchanged.
- [ X ] Package/install ten Python files and verify 144 scoped source, eight final source and 17 installed checks.
- [ X ] Record actual native overlay/result screenshots and explicit broad-suite limitations.

[Evidence](evidence/construction-panels-20261206/README.md). Further tools still require the owner's selection.

## Secondary modeling shared panels — December 6, 2026

- [ X ] Owner selected Fillet/Chamfer, Thicken, Boolean, Trim & Slice, Mirror and Pattern.
- [ X ] Integrate shared controls, previews, selection lifetime and completion lifecycle.
- [ X ] Preserve existing calculation/save modules and unselected workflows.
- [ X ] Complete scoped installation: 143 secondary/library/regression checks and 28 main-panel preservation checks pass.
- [ X ] Apply the fuchsia modification palette; preserve construction/sketch workflows per the owner's final scope correction.

[Evidence](evidence/secondary-panels-20261206/README.md).

## Main modeling shared panels — December 6, 2026

- [ X ] Owner selected Revolve, Loft, Sweep/Pipe and Helix; approvals waived for this batch.
- [ X ] Extract common Extrude plumbing and integrate all four panels.
- [ X ] Complete source/installed regression checks and scoped installation: 133 installed checks pass.
- [ X ] Owner selected the secondary batch above.

[Evidence](evidence/main-modeling-panels-20261206/README.md).

## Shared task-panel library — December 6, 2026

- [ X ] Create the opt-in shared library and preserve existing operation code.
- [ X ] Record the complete standard for future Plus conversions and the
  operation-by-operation migration plan.
- [ X ] Validate controllers and native Qt control reuse; verify package contents.
- [ X ] Owner selected Extrude; integrate its applicable shared controls and
  presentation without changing calculations or sibling workflows.
- [ X ] Complete Extrude model/Undo/persistence checks and authorized installation.
  Owner suspended preview-first for this migration only. [Delivery evidence](evidence/extrude-panel-20261206/README.md).

[Architecture and migration procedure](SHARED_TASK_PANEL.md) ·
[Foundation evidence](evidence/task-panel-library-20261206/README.md).
No existing operation or installed runtime is changed by this foundation delivery.

## Collinear fillets and error highlights — completed December 6, 2026

Owner-approved selection-driven continuation and persistent input highlighting
are installed. All 32 installed regressions, 18 private geometry cases and fresh
process reopening pass. [Delivery evidence](evidence/fillet-continuation-20261206/README.md).

## Assembly opening readiness — December 4, 2026

Troubleshooting reproduced false import-identity errors during native restoration
and a missing-view exception for hidden dependencies. The Components panel now
waits until loading completes and requires a usable view. Saved-file validation
is unchanged. Installed verification: 12/12 opening/context checks; the private
five-file assembly opens without either error and passes recompute/shape checks.
All project files and owner settings remain unchanged. Restart to load the fix.
See [cause, regression checks and delivery](evidence/assembly-restore-20261204/README.md).

## Sketch-local dimensions — December 4, 2026

Approved, implemented and installed: stable L/D/R/A dimension IDs, complete
`L3 = 15 mm` leaders, local formulas and independent Carbon Copy. The sketch's
three-column table separates automatic IDs, optional shared names and values /
expressions. Single-letter-plus-digits names are reserved for local dimensions;
legacy bindings are preserved. Units settings offer horizontal or aligned text.
All 62 installed acceptance checks pass across grouped and isolated runs; the
existing grouped measurement-viewer failure is documented. Saved-part reopening,
copy choices and Preferences Apply/Cancel also pass. Restart FreeCAD Plus to load
the installed native modules. See [checks, screenshots and compatibility notes](evidence/local-dimensions-20261204/README.md).

## Workflow selection lifetime — December 4, 2026

Approved, implemented and installed: eligible preselection populates task inputs
and stays highlighted; rejected picks deselect. Successful Apply clears geometry
inputs, native selection/preselection and queued picks. Failed Apply retains the
draft. Projection/Intersection capture preselection before native activation;
ordinary Sketcher quick-operation persistence is unchanged. Final acceptance:
28/28 staged and all 28 installed checks (one viewer test on isolated rerun).
Owner settings/launcher are preserved; restart
to load the updated modules. See [implementation, checks and baseline limitations](evidence/workflow-selection-20261204/README.md).

## Persistent error reporting — December 4, 2026

Implemented and installed local rotating JSONL diagnostics with affected-file and
feature identity, Plus transaction/task failures and available tracebacks. Native
features use existing console output, warning dialogs and basic recompute status.
Logging preserves previous sessions and never changes modeling or Undo behavior.
See [log locations and usage](DIAGNOSTICS.md) and
[50-check native verification](evidence/diagnostics-20261204/README.md).

## Assembly-aware Parts activation — December 4, 2026

Approved and installed: double-click and context-menu activation retain the active
assembly for its own/nested members; outsiders become the active part and assembly.
The notice names both parts and defaults Don't show me this again to checked.
Suppression persists per user; cancellation/failure never changes the preference.
See [verification and baseline limitations](evidence/assembly-activation-20261204/README.md).

## Trim & Slice moved to Other — December 3, 2026

The approved Plus Trim & Slice button is installed in Modeling > Other with its
own split-solid/cutting-plane SVG, also used in History. The old Boolean inventory
injection is removed; Classic tools remain intact. Source, staged, built and
installed resources match. See [approval and checks](evidence/trim-other-20261203/README.md).

## Remaining drafted Extrude face seams — December 3, 2026

The rounded owner model exposed planar bilinear patches missed by the first fix,
and conical patches unsupported by the legacy face refiner. Exact planar control-net
checking plus opt-in same-domain unification now reduces the saved Extrude from
12 to 6 faces without changing its volume. Stored boundary aliases and nonzero
placements are retained. Installed validation passes; a separate private repaired
copy retargets one removed-seam projection to its identical source sketch edge.
The original file is untouched. See [checks and delivery](evidence/extrude-continuity-20261203/README.md).

## Mesh recompute independent of active component — December 3, 2026

Saved Mesh from Shape features now validate their stored owner and source links
without interactive selection admission. Ownership, valid geometry and History
checks remain; creation/edit picks still require the correct active component.
Source edits update meshes with another component/file active or no active document.
Installed checks and the private owner-file reproduction pass. See
[verification and delivery](evidence/mesh-recompute-20261203/README.md).

## Extrude coplanar face correction — December 3, 2026

Native drafted extrusion now normalizes genuinely planar spline surfaces before
refinement. Plus two-sided sheets sew their matching boundaries before refinement,
so continuous faces merge across the sketch plane. Real creases, curved faces,
holes, disconnected sheets and the Refine result option remain intact. The native
Part kernel and Python evaluator are installed. See
[diagnosis, regression checks and delivery](evidence/extrude-faces-20261203/README.md).

## Trim & Slice Modeling button restored — December 3, 2026

The native Part Boolean Tools inventory replaced the Plus layout and omitted
`Plus_TrimBody`. The ribbon now preserves its dedicated Trim & Slice button after
Part initializes, without duplicating it. The existing keep-one/keep-both workflow
remains intact. See [installed checks](evidence/trim-button-20261203/README.md).

## Measurement selection correction — December 2, 2026

The shared dimension utility now owns viewer and History picks without changing
the parent feature inputs. Offset-plane/XY distance, linked Extrude recomputation,
saved editing, Cancel and native click gestures pass installed checks. See
[verification and delivery](evidence/measurement-selection-20261202/README.md).

## Tapered reference-end correction — December 2, 2026

The clarified XY-plane failure is the removed Length-only restriction. Existing
Up to face/shape controls now retain their associative parallel-plane reference
while applying native taper, with actual cap coverage checks. See
[verification and delivery](evidence/taper-reference-ends-20261202/README.md).
Curved/tilted stopping faces remain explicitly unsupported for nonzero taper.

## Extrude taper reversal installed — December 2, 2026

The approved per-side Reverse taper buttons are implemented and installed.
All 48 applicable installed regressions and fresh-process reopening pass; one
pre-existing visibility failure reproduces on the unchanged baseline and remains
excluded. The later reference-end correction above addresses the clarified angle
error. See [button-delivery evidence](evidence/taper-reversal-20261202/README.md).

## Saved feature editing visibility — November 29, 2026

Features remember the scene chosen during creation or the last accepted edit.
Reopening restores it independently of geometry inputs; Cancel and exit restore
the normal document view. Context survives file reopening and copied parts rebase
its identities. Legacy features learn their context on the next accepted edit.
See [implementation and installed checks](evidence/feature-visibility-20261129/README.md).

# Remaining variable-name preview installed — November 29, 2026

Properties constraints/variables, related tooltips and native formula completion
show public variable names. Stored references and value-edit targets are unchanged.
The previously pending variable-name surfaces are now delivered. Save and restart
FreeCAD Plus to load the native update. See the
[verification record and native captures](evidence/variable-surfaces-20261129/README.md).

# External projection workflow installed — November 29, 2026

The approved source-list task and all three grouped projection surfaces are
implemented and installed. Source links, edit/cancel, deletion, release, visibility
and Undo/Redo are checked in native GUI tests. Save work and restart FreeCAD Plus
to load the native update. Two existing inch-pattern regression failures reproduce
on the pre-change installation and remain separately recorded. See the
[delivery evidence](evidence/projection-groups-20261129/README.md).

# Versioned file opening — November 29, 2026

Completed independent version tabs, filename uniqueness, scoped variable/assembly
resolution and identity-safe copying/recovery. See the [verification record](evidence/versioned-files-20261129/README.md).

# Document tabs and Start navigation — November 29, 2026

Implemented, built, tested and installed the approved wheel behavior, plus Start
tab, Open File ordering and originating-Start replacement. See
[installed checks and native screenshots](evidence/start-tabs-20261129/README.md).

# Constraint variable list — November 29, 2026

Implemented, built, tested and installed names/variable markers with identity-safe
rename and Undo/Redo. See [47 installed checks and native screenshot](evidence/constraint-variables-20261129/README.md).

# Copy part correction — November 29, 2026

Implemented and installed owning-component recomputation for copied Extrude and
Revolve features, plus the approved source-name line in Copy part. See the
[verification record](evidence/part-copy-fix-20261129/README.md).

# Pattern projection and measured-input corrections — November 29, 2026

Implemented and installed persistent curve lookup after pattern edits and phased
same-sketch measured pattern inputs, with feedback rejection. Native regression
and saved-model recovery results are in the
[validation record](evidence/pattern-projections-20261129/README.md).

# Variable dimension labels installed — November 29, 2026

Sketch dimension leaders display the user variable name while preserving native
constraint identities and expression links. Existing variables open with their
section expanded; new/unbound dimensions remain collapsed. Named constraint paths
are recognized when reopening. All 63 staged and 63 installed checks pass, including
rename, Undo/Redo, save/reopen, formulas and reference variables. Four payload hashes
match and settings/shortcut are preserved. Restart required. See
[implementation and native screenshots](evidence/variable-labels-20261129/README.md).

# Named dimension formula acceptance fixed — November 29, 2026

The valid sketch formula `1.4 mm * 0.7` now saves as the named variable
`between_tines` with value 0.98 mm. Unit detection no longer mistakes scalar
arithmetic for a unit suffix. Exact native acceptance, Cancel, save/reopen and
ordinary/reference-variable regressions pass: 62 staged and 62 installed checks.
Two Python payloads match build/staged/installed; settings and shortcut unchanged.
Restart required. See [diagnosis and evidence](evidence/dimension-formula-fix-20261129/README.md).

# Reference dimension variables installed — November 29, 2026

Reference dimensions can publish live measured variables through the approved
collapsed variable section. Their values stay read-only and can drive independent
geometry within the same sketch, later sketches and downstream features. Native
phased solving orders measurements and consumers; feedback cycles are rejected.
All 100 installed checks passed, including normal variables/formulas, linked
patterns, sketch error timing, deferred recomputation, rename, Undo/Redo and
save/reopen. Twelve installed files match build/staged hashes. Owner settings and
the verified desktop shortcut are unchanged; restart required.
See [implementation and native evidence](evidence/reference-variables-20261129/README.md).

# Sketch visibility and pattern deletion installed — November 29, 2026

The approved History eye stays on while editing a sketch and native visibility
restores on exit. Elements Delete removes a complete pattern; deleting the
viewport/Constraints relationship releases its curves and lists them individually.
Linked, legacy and free-copy patterns retain original input constraints, stable
identities and Undo/Redo. All 58 staged and installed checks passed. Nine payload
hashes match; owner settings and shortcut are preserved. Restart required.
See [native validation and screenshots](evidence/sketch-pattern-delete-20261129/README.md).

# November 29: Approved dimension display updates installed

Delivered plain sketch dimension leaders and the collapsed-by-default variable
section. The native renderer and real sketch dialog are verified; formulas,
precision, variable identity, Undo and Cancel remain covered. All 60 staged and
installed checks pass. Four payload hashes match; owner settings and shortcut
are preserved. Restart required. See
[delivery evidence](evidence/dimension-display-20261129/README.md).

# November 29: Mesh History edit lock fixed

Delivered the imported-mesh double-click guard: no empty native edit session or
transaction, with existing Plus mesh recipe editing preserved. All 13 staged and
installed checks pass. Source/build/staged/installed hashes match for both Python
files; owner settings and shortcut are unchanged. Restart required.
See [evidence](evidence/mesh-history-edit-20261129/README.md).

# November 29: Dimension error timing installed

Plus dimension draft errors stay hidden while the field has focus. Blur reveals
remaining errors; correcting the value clears them. Explicit Enter/OK/Apply still
validates, and invalid drafts cannot be applied. Shared task/property fields,
native quantity adapters and sketch dimension dialogs use the same timing.

All 41 staged and installed checks pass, including formulas, units/precision,
properties, native sketch commands, Cancel, Undo and save/reopen. The actual native
dialog verifies quiet typing, blur, re-entry, correction and unchanged Cancel.
Five source/build/staged/installed hashes match; settings and shortcuts are
preserved. Restart FreeCAD Plus for the Python update. See
[delivery evidence and screenshots](evidence/dimension-errors-20261129/README.md).

# November 29: Deferred sketch dependencies installed

Dependent feature recomputation is deferred while a Plus sketch is being edited.
The solver stays live; exiting updates the sketch source and open dependent files.
Invalid profiles report normal feature errors after exit. Native Classic documents
and manual recompute-freeze settings retain their existing behavior.

All 34 focused staged and installed checks passed, including the ten new lifecycle
checks. Fresh-process reopening of files saved during and after editing passed.
Four installed payload hashes match the staged/build outputs; owner settings and
shortcuts are unchanged. Restart FreeCAD Plus to load the updated native modules.
Two existing placement-test failures reproduce on the unchanged baseline; see
[delivery evidence](evidence/sketch-deferred-20261129/README.md).

# November 28: Assembly visibility installed

The approved active assembly root now stays expanded and uses a visibility eye
in place of its collapse arrow. Hiding a parent gates all descendants while keeping
their individual visibility choices; showing it restores exactly those choices.
Inherited-hidden eyes and Visibility actions are disabled with a parent-naming
tooltip. Nested arrows and the four root controls remain intact.

The installed native UI verifies three visible children to zero and back to the
same three, including resize/scroll hit testing. Undo/Redo, imported source ownership,
repeated occurrences, unused isolation and fresh-process saved-state restoration
are covered. Nine source/build/staged/installed payload hashes match; owner settings
and shortcuts remain unchanged. Restart FreeCAD Plus to load the Python update.
See [delivery evidence and screenshots](evidence/assembly-visibility-20261128/README.md) for exact test results, broader regression limitations and screenshots.

# November 28: Independent Copy part installed

Owner simplified the approved Parts action to a name-only popup and authorized
implementation. Independent native/Plus history and dependency copies, naming,
selection, Cancel, Undo/Redo and persistence are installed. All 27 scoped staged
and installed checks and fresh-process checks pass. See
[delivery evidence](evidence/part-copy-20261128/README.md).
Four pre-existing clipboard regression failures are documented with unchanged
baseline reproduction. Assembly root visibility is now delivered; see the entry above.

# November 28: Solid Boolean installed

Owner authorized the existing combined Union / Intersection / Subtract preview.
Implementation, native build and installed delivery are complete. All 45 focused
installed checks and fresh-process verification pass. The shared task retains tools optionally,
creates separate result bodies, and edits one associative recipe. See
[workflow contract](ui-ux-specs/TASK_PANEL.md#combined-solid-boolean--approved-november-28-2026).
See [delivery evidence](evidence/boolean-20261128/README.md).

## Deferred: Section as a modeling feature

Owner direction, November 28: revisit Section while rounding out modeling
functionality. It creates intersection curves (and sometimes points), so plan
a distinct modeling/curve workflow, potentially named Intersection Curve, rather
than a fourth solid Boolean mode. Future scope must cover geometry selection,
curve output ownership, previews and downstream references. This is a recorded
follow-up, not authorization to implement or relocate it now. Preserve native
Section until that work is requested.

# November 28: Combined Fillet & Chamfer installed

The combined solid dress-up workflow is implemented and installed, with
Fillet/Chamfer switching, an inferred source-solid collector, all three native
chamfer modes and precision-preserving quantity fields. All 57 focused staged and
17 installed checks pass, as do actual ribbon and fresh-process reopen/recompute/
Cancel checks. See [delivery evidence](evidence/fillet-chamfer-20261128/README.md).
Variable radius and sheets are outside this scope; Boolean and Copy Part previews
and the existing full-suite backlog remain separate work.

# November 28: Combined Helix installed

Combined Solid/Sheet Helix with New/Add/Subtract, four native definition modes,
shared precision-preserving quantity fields, preview/edit lifecycle and history
routing is implemented and installed. Decimal preferences control default display
without limiting entered precision. All 77 focused staged and 16 installed Helix
checks pass, as do the actual ribbon and fresh-process recompute/Cancel checks.
See [delivery evidence](evidence/helix-20261128/README.md). Other modeling previews
and the documented full regression backlog remain separate work.

# November 28: Combined Sweep installed

The approved combined Sweep workflow is implemented and installed: Solid/Sheet,
New/Add/Subtract, Constant/Multisection sections, separate path collectors and native
orientation/corner options. Sheet is uncapped and New-only. Native Pipe features
retain their editors. All 58 installed checks pass, including source edits, Undo,
save/reopen, Body-edge paths, downstream faces and native command routing. Fresh
process editing and the actual ribbon button pass. Ten installed payload hashes,
owner settings and shortcut preservation are verified. See
[approval, screenshots and delivery evidence](evidence/sweep-20261128/README.md).

# November 28: Trim & Slice delivered

Approved direct screenshot implemented: one/both-side radio choices, two linked
Body outputs, shared editing and protected mode changes. All 20 installed checks,
fresh-process reopening, actual ribbon entry and payload preservation pass.
See [approval and delivery evidence](evidence/trim-slice-20261128/README.md).

# November 28: Shared inline dimension formulas delivered

Implemented and installed the approved shared editor in model task/dialog controls
and Properties. Completion, saved native expressions, stable variable references,
units, row expansion and Undo/Cancel are verified. All 66 installed checks pass.
See [delivery evidence](evidence/dimension-formulas-20261128/README.md).

# November 28: Preview focus preservation delivered

The approved focus repair preserves drafts during background editor/task refreshes,
while retaining deliberate commits and manual previews. Both focus regressions pass.
See [installed verification](evidence/preview-focus-20261128/README.md).

# November 28: External import fixture repair delivered

The three previously blocked Extrude/Revolve/Loft import fixtures now pass, without
relaxing component-name validation. Installed fixtures and fresh-process reopening
are verified. See [results and broader-suite limitation](evidence/import-fixtures-20261128/README.md).

# November 28: Feature result naming delivered

Approved editable result names are installed in Preview throughout component History
workflows. Automatic names remain, with part-prefixed numbered mesh defaults and one
field per output. All 58 executed installed checks pass; native binaries and Python
payload hashes match. See [delivery evidence](evidence/result-names-20261128/README.md).

# November 28: Body-pattern units delivered

## Entered-unit persistence — November 28, 2026

Mesh settings, reference images, component-instance patterns and sketch-plane offsets
now save and restore entered units when edited. Physical values stay unchanged.
All 59 source checks plus 10 final mesh checks pass. See
[unit persistence evidence](evidence/unit-persistence-20261128/README.md).

## Linear units across workflows — verified November 28, 2026

Audited Plus length fields and repaired the remaining fixed-mm Trim Body offset.
Inch entry, saved units and geometry pass all 24 installed checks; other audited
length controls already support inches. See
[workflow units evidence](evidence/workflow-units-20261128/README.md).

Length fields now accept inches and preserve the entered unit when editing saved
patterns. Ten installed checks pass; source/build/app hashes match. See
[unit-entry repair evidence](evidence/body-pattern-units-20261128/README.md).

# November 28: Linked sketch patterns delivered

The approved linked sketch pattern workflow is implemented and installed. Advanced
options and Make independent are side by side. New patterns generate exact copies
of solved source geometry without per-copy constraints or independent solver
unknowns; legacy mode remains in Advanced and existing files retain their behavior.

All 35 final staged and 35 installed checks pass, plus the earlier 60-check
geometry/legacy regression run. Seven source/build/app payload hashes match; owner
settings and desktop shortcut are preserved. See
[delivery evidence](evidence/linked-sketch-pattern-delivery-20261128/README.md).

# November 27: Revised mesh workflow and saved active part delivered

The approved revised Mesh From Shape workflow is implemented and installed: mixed
exact solids/sheets/faces, no picker modes, Standard deviations, Advanced mesher
radio buttons/defaults, dynamic main controls and Apply/reset. Saved recipes reopen
through History; Mesh/Transform/Trim edit routing is explicit. Last-active-part
metadata restores exact occurrences/isolation with safe legacy fallbacks.

All 48 exact staged and 48 installed checks pass, including the earlier intersections,
whole-body patterns, actual Modeling ribbon buttons, clone appearance and Trim Body.
Eleven source/build/app hashes match; owner settings and shortcut are preserved.
The existing native Netgen failure and unverified successful Gmsh run remain bounded
limitations. See [delivery evidence](evidence/mesh-settings-delivery-20261127/README.md).

# November 27: Approved workflow batch

- [x] Route all four native transformation buttons directly to whole-shape workflows.
- [x] Implement unified earlier-history linked sketch intersections and native picking.
- [x] Create one component-owned mesh from post-open solids/surface selection.
- [x] Implement one-boundary Trim Body with finite-tool validity, offset and reverse.
- [x] Inherit child clone appearance at creation; preserve later local edits.
- [x] Move document tabs to the top and implement creation/task plane visibility.
- [x] Build, verify staged/installed runtimes and preserve owner settings/shortcut.

[Approval, tests and installation evidence](evidence/approved-workflows-20261127/README.md).
Netgen's unchanged native failure and unverified successful Gmsh execution are
explicitly documented. Saved active-part restoration is delivered in the mesh/defaults batch above.

# November 27: Camera transition correction

- [x] Reproduce mismatched fit endpoints, camera overwrite and origin-size feedback.
- [x] Serialize native fits/restoration, preserve saved Plus cameras and navigation preferences.
- [x] Verify Parts/Assembly activation, new component views and file reopening.
- [x] Install checked native library and tests; all 33 focused installed checks pass.

Five unrelated broader-suite failures reproduce on baseline; see
[evidence](evidence/camera-transitions-20261127/README.md).

# November 27: History operation display

- [x] Use yellow New/Add and red Subtract glyphs in History only.
- [x] Append operation/output suffixes without changing saved labels or identities.
- [x] Refresh after feature edits, rename, Undo and reopening; retain History interactions.
- [x] Build/install three Python payloads; pass 20 source and 20 installed checks.

See [delivery evidence](evidence/history-operations-20261127/README.md).
Whole-body transformations and plane visibility are delivered in the approved batch above.

# November 27: Assembly visibility and selection fixes

- [x] Place child visibility eyes between native triangle and component icon.
- [x] Protect the active assembly and omit its root eye; retain group Undo behavior.
- [x] Correct grey anchored Assembly rows and normalize Clone viewport picks.
- [x] Preserve Appearance fill preferences with contrasting true face boundaries.
- [x] Install 14 checked Python payloads; pass all 63 installed regressions.

See [delivery evidence](evidence/assembly-selection-20261127/README.md).

# November 27: Single-part opening correction

- [x] Activate the sole local part on opening and populate History without tab switching.
- [x] Cover recovered files and sub-file windows, including unused/repeated definitions.
- [x] Preserve hidden import context, geometry, visibility, Undo and explicit live file Edit.
- [x] Build/install five payloads and pass all 17 focused installed checks.

See [delivery evidence](evidence/single-part-open-20261127/README.md).
Saved active-part restoration is delivered in the mesh/defaults batch above.

# November 27: Reference image View button

- [x] Add the approved large Reference image action to View > Reference.
- [x] Build/install the Python toolbar and verify native task entry and Cancel.
- [x] Verify eligibility without an active component and unchanged owner settings.

See [approval and delivery evidence](evidence/view-image-button-20261127/README.md).

# November 27: Reference image workflow

- [x] Add Reference image to Design Tasks for the active component.
- [x] Attach to fundamental or created planes with distance offset; retain free placement.
- [x] Support fixed preset/picked anchors, calibration, transparency and 0.01-degree rotation.
- [x] Embed images, preserve attachments, and reopen the same task from History.
- [x] Verify Apply/reset, Cancel, Undo, imported editing and missing-plane recovery.
- [x] Build/install ten payloads; all 45 installed checks pass.

See [approval and delivery evidence](evidence/reference-image-20261127/README.md).

# November 27: Design toolbar update

- [x] Remove Design All Tools and reduce Home to the requested controls.
- [x] Add New component beside Save As and to Assembly; use the sheep Clone icon.
- [x] Match Modeling Boolean Tools exactly to the current Part tab.
- [x] Open existing Appearance from Modeling with active-component selection routing.
- [x] Preserve other modes and native commands; all 12 installed regressions pass.

See [approval and delivery evidence](evidence/design-toolbar-20261127/README.md).

# November 27: History Appearance and face highlighting

- [x] Preserve prior selected bodies/faces from the History part menu.
- [x] Target the exact clicked History feature, including older Body features.
- [x] Keep empty Appearance selection empty and highlight only selected faces.
- [x] Verify materials, visibility, Cancel/Apply/reset, Undo and imported ownership.
- [x] Install seven checked files; all 22 installed regressions pass.

See [approval and delivery evidence](evidence/history-appearance-20261127/README.md).

# November 27: Joined surface extraction

- [x] Default Join surfaces on; create one connected surface History result.
- [x] Reject disconnected, point-only, overlapping and invalid joined selections atomically.
- [x] Keep unchecked extraction as one separate History result per face.
- [x] Persist multiple references and join mode; preserve edit identity, Cancel and Undo.
- [x] Verify native geometry, source updates, external ownership, save/reopen and selection.
- [x] Install five checked Python payloads with rollback and preserved settings.

See [delivery evidence](evidence/joined-extraction-20261127/README.md).

# November 27: Pending workflow delivery

- [x] Implement Edit within assembly and Edit in isolation, retaining exact occurrences.
- [x] Default a file with one local part to that active assembly unless a valid choice exists.
- [x] Enable Symmetry constraints by default; use Coincident for source points on the axis.
- [x] Give toolbar tabs equal widths with text-safe shrinking and overflow scrolling.
- [x] Move Plus task Done/Apply/Cancel below fields and reset successful Apply inputs.
- [x] Use configured selected/preselected face colors and respect their enable flags.
- [x] Switch face-only collectors to Single/Connected/Tangent surface selection.
- [x] Build, verify source and installed behavior, and install 31 verified payloads.

See [test results and baseline limitations](evidence/pending-workflows-20261127/README.md).

# November 27: Corrected Assembly instance views

- [x] Remove disclosure arrows from condensed groups; guard keyboard and selection folding.
- [x] Preserve numbered expanded occurrences, real assembly disclosure and full group menus.
- [x] Verify 26 installed regressions and three payload hashes; preserve settings/shortcut.

See [delivery evidence](evidence/instance-views-20261127/README.md).
Separate component edit-mode menus were subsequently installed above.

# November 27: FreeCAD Plus 2.0.0 branding

- [x] Apply approved product name, version and Plus logo resources.
- [x] Build and verify native GUI, CLI, Windows properties and file/navigation behavior.
- [x] Install seven verified binaries and rename the development shortcut; preserve settings.
- [x] Update packaging identity/assets without publishing packages.

See [delivery evidence](evidence/branding-20261127/README.md).
The separate component edit modes were subsequently approved and installed above.

# November 27: Approved Components panel previews

- [x] Retain tabs/tree expansion during component activation; save active assembly.
- [x] Add inline Assembly controls, per-parent grouping and complete group menus.
- [x] Create linked part files; copy dependent parts or bake final geometry.
- [x] Open sub-files, locate missing files, and search folders with verified matches.
- [x] Pass source, fresh-process and installed checks; install 17 verified files.

See [approval and delivery evidence](evidence/components-20261127/README.md).

# November 27: Appearance task and Parts menu

- [x] Implement the approved Body/Face task, native material edits and menu groups.
- [x] Preserve preselected faces; verify mixed values, Cancel, linked Undo and save/reopen.
- [x] Pass 43 source regressions and 11 installed checks; inspect native colored-Body render.
- [x] Install eight hash-verified files with rollback; preserve owner settings and shortcut.

See [approval and delivery evidence](evidence/appearance-20261127/README.md).
Navigation and saved active-assembly persistence were subsequently implemented above.

# November 26: Save All and Hidden line correction

- [x] Apply the reviewed Save All toolbar placement and native renderer correction.
- [x] Build FreeCADGui/PartGui; pass 49 staged regressions.
- [x] Install three hash-verified files with rollback copies; pass 14 installed checks.
- [x] Verify all-open/imported saves and native outlines/selection/placement renders.
- [x] Preserve owner settings/documents and archive direct screenshots. Restart required.

See [approval and delivery evidence](evidence/save-hidden-20261126/README.md).

# November 26: Mesh import ownership repair

- [x] Reproduce orphan mesh and blank component tabs from the saved owner file.
- [x] Route File/Mesh imports into active-component History with atomic Undo.
- [x] Build native MeshGui and verify source/installed focused checks 26/26.
- [x] Verify fresh reopening, original STL import and unchanged geometry/identities.
- [x] Install six hash-verified files; deliver a repaired copy without overwriting
  the original. Restart required. [Evidence](evidence/mesh-import-20261126/README.md).

# November 26: Placement display and active-component additions

- [x] Apply the approved native draw styles and 50% preview face-transparency floor.
- [x] Add Parts context insertion into the active component, retaining batch Undo.
- [x] Confirm outside-assembly destinations before switching assembly and adding.
- [x] Verify 66 installed regressions, ten shortcut checks and fresh saved reopening.
- [x] Install five hash-verified Python files with rollback copies; restart required.

The separate native Hidden line artifact remains a documented limitation.
See [evidence](evidence/placement-workflow-20261126/README.md).

# November 26: Recent Files thumbnails and icon outline

- [ X ] Route `.cadprt` embedded previews through the existing native reader.
- [ X ] Apply the approved white outer silhouette to the Plus SVG/ICO resources.
- [ X ] Build and install in the existing app; focused 6/6, regressions 30/30 and
  existing-shortcut 10/10 pass; verify all four owner files/settings are unchanged.

See [approval, delivery and blank-preview limitation](evidence/thumbnails-outline-20261126/README.md).

# November 25: Open/import filters and conversion cursor

## FreeCAD Plus icon B - installed November 25, 2026

The approved lower-right green plus now identifies the application, desktop shortcut
and .cadprt files. Transparent ICO frames cover 16-256 px; original Classic assets
and .FCStd association remain intact. Native build/resources pass, all 27 file
workflow checks pass, focused icon checks pass 3/3 and existing-shortcut checks pass
3/3. Ten installed payload hashes match. Current-user association uses a separate
FreeCADPlus.Document ProgID with a rollback snapshot. Restart the app to see its
updated window icon. See [evidence](evidence/plus-icon-20261125/README.md).


- [x] Combined `.cadprt`/`.FCStd` default for Open and Plus/native component Import.
- [x] Normal pointer while the conversion dialog waits; busy only during acceptance.
- [x] Native build, source/installed 27/27 and existing-shortcut 5/5 checks.
- [x] Existing payload updated, hashes verified and rollback copies retained.

See [evidence](evidence/file-dialog-fix-20261125/README.md). Restart FreeCAD Plus.

# FreeCAD Plus: Development roadmap

## Condensed/expanded instance display — installed November 25, 2026

- [x] Apply the prepared native layout after the owner's renewed implementation instruction.
- [x] Number repeated siblings; condense by defining identity and immediate parent.
- [x] Preserve occurrence selection/actions, subtree folds and own constraint collectors.
- [x] Persist view preference without document/Undo mutation; verify fresh reopening.
- [x] Install three checked Python files; focused 9/9 and shortcut 3/3 pass.

See [evidence and broader regression limitations](evidence/instance-display-20261125/README.md).
Restart FreeCAD Plus. Clone, removal and quantities/patterns are installed below.

## Unified Clone and Extract geometry - installed November 25, 2026

- [x] Apply the prepared native forms after renewed owner implementation authorization.
- [x] Clone whole direct-child objects into parent-owned associative dumb geometry.
- [x] Separate face extraction yielding extracted surface; shared create/edit forms.
- [x] Verify source/occurrence updates, native feature/Boolean use, guards and Undo.
- [x] Verify four result types, external links and independent export after fresh reopening.
- [x] Install 19 checked Python files and verify the existing shortcut (3/3).

Source focused 13/13; installed 87-case regression initially had two duplicate-name
fixture errors, corrected and passed in the final 15/15 focused run. Final profile
routing/native modeling checks pass 7/7. See [evidence](evidence/clone-extract-20261125/README.md).

## Assembly-wide component names — November 25, 2026

- [x] Verify the archived and current defining-file label convention.
- [x] Enforce uniqueness across imported catalogs and loaded reverse importers.
- [x] Guard create/import/rename/copy/property edits and native save workflows.
- [x] Preserve shared identities and allow repair of older conflicting files.
- [x] Pass 81 installed affected checks, fresh reopening and five shortcut checks.
- [x] Install with verified hashes and rollback files; restart required.
  See [evidence](evidence/component-names-20261125/README.md).

## Remove individual instances — November 25, 2026

- [x] Audit native ownership and render menu/review states.
- [x] Apply the prepared layout after the owner's renewed implementation instruction.
- [x] Implement identity-based removal and dependency/context revalidation.
- [x] Verify native links/constraints, rollback, Undo/Redo, sharing and safe Delete routing.
- [x] Verify fresh-process persistence, preserved unused geometry and source ownership.
- [x] Install five checked Python files; installed 41/41, focused 12/12, final review
  4/4 and existing shortcut 3/3 pass.

See [implementation evidence](evidence/instance-removal-20261125/README.md).

## Instance quantity and patterns — November 25, 2026

- [x] Audit existing behavior and render native navigator/create/edit controls.
- [x] Apply the prepared layout after the owner's renewed implementation instruction.
- [x] Implement quantities, parent-relative patterns, same-form editing and atomic Undo.
- [x] Verify cycle/reference guards, stable identities, constraint/Move protection,
  preview/Cancel, fresh-process persistence, linked ownership and editable export.
- [x] Install thirteen checked Python files; installed 54/54 and shortcut 3/3 pass.

See [implementation evidence](evidence/instance-quantity-20261125/README.md).

## Move Components — November 25, 2026

- [x] Owner authorizes the reviewed Type/Method workflow.
- [x] Implement Assembly entry points, fixed root and occurrence-aware siblings.
- [x] Implement all Move/Rotate/Align methods and native drag/pivot/snap controls.
- [x] Verify scene-only preview, owning-document Apply/Undo, sharing and persistence.
- [x] Install eleven Python files and pass four existing-shortcut checks.
- [ ] Resolve the broader order-dependent constraint-preselection test; it passes
  alone but fails in the combined run. Movement acceptance is complete separately.
  See [evidence and boundaries](evidence/move-components-20261125/README.md).

## Responsive component tabs — November 25, 2026

- [x] Approve native wide/intermediate/text-fit-minimum screenshots.
- [x] Add a common native-text-fit minimum while retaining the padded maximum.
- [x] Verify equal widths, full selected labels, three tab clicks and overflow recovery.
- [x] Install the single Python module and verify the existing desktop shortcut.
  See [evidence](evidence/responsive-tabs-20261125/README.md).

## Multi-part insertion and editable export — November 25, 2026

- [x] Owner approves direct native dialog screenshots after renewing the request.
- [x] Open source files and select multiple linked children in Add existing.
- [x] Export selected definitions and their shared children into an independent file.
- [x] Preserve native history, expressions, display states and nested constraints.
- [x] Verify one-step batch Undo, Cancel, cycles, failed saves and no-overwrite races.
- [x] Pass 80 installed cases, fresh saved reopening and five desktop-shortcut checks.
- [x] Install nine Python files with rollback copies and matching payload hashes.
  See [approval and delivery evidence](evidence/part-transfer-20261125/README.md).

## Part-owned assembly constraints — November 25, 2026

- [x] Owner approves first-child collectors at every nesting level and the assembly frame.
- [x] Separately approve equal padded, left-aligned Parts/Assembly/History tabs.
- [x] Integrate native joints, editor, Solve, local coordinates and schema 6 ownership.
- [x] Preserve Cancel, native identities, Undo/Redo, geometry and unchanged Classic routing.
- [x] Pass all 30 new native cases, source/installed saved reopening and six shortcut checks.
- [x] Install the native/Python update into the existing app with verified rollback/hashes.
- [ ] Separately reconcile the older protected-coordinate deletion test: source/installed
  suites pass 81/82; that same case fails on the unchanged prior runtime.
  See [approval and delivery evidence](evidence/assembly-constraints-20261125/README.md).

## Add Component — November 24, 2026

- [x] Owner approves always-open Add existing/Add new menu, distinct from New Component.
- [x] Replace Plus New Assembly/Insert presentation with the approved Add menu.
- [x] Add children under Edit's component; preserve Edit and assembly navigation.
- [x] Validate cycles/context and transact definition/import/link changes atomically.
- [x] Pass 55 installed affected checks, domestic/external fresh-process reopen
  and six existing-shortcut checks.
  See [approval and delivery](evidence/add-component-20261124/README.md).

## Active assembly selector — November 24, 2026

- [x] Owner approves current-file rows with counts and collapsed loaded-file groups.
- [x] Add Assembly button and Parts context action; replace filename root with a part.
- [x] Keep Edit independent; preserve native membership, geometry, names and History.
- [x] Validate nine new assembly cases, 13 final source checks and saved reopening.
- [x] Install with rollback copies; broader installed run passes 68 of 75 checks,
  and all 14 existing-shortcut checks pass.
- [ ] Resolve seven prior unused-display/cleanup failures separately; each also
  reproduces on the previous runtime. See [evidence](evidence/active-assembly-20261124/README.md).

## Active component in History — November 24, 2026

- [x] Owner approves revised far-left identity row and right-click Rename.
- [x] Integrate existing shared-definition naming with active-context guards.
- [x] Preserve feature eyes, geometry selection, coordinate rows and drag ordering.
- [x] Pass 44 source and installed checks, fresh-process reopening and five
  existing-shortcut checks; install Python update with rollback copies.
  See [approval and evidence](evidence/history-component-20261124/README.md).

## Single Pattern item in Elements — November 24, 2026

- [x] Owner directs completion of the existing single-row preview; verify freshness.
- [x] Resolve stable saved membership into one native row with no child items.
- [x] Integrate selection, visibility, filters, Delete/Undo and the existing editor.
- [x] Retain operation identity for free copies and clean up deleted recipes.
- [x] Pass 102 affected checks, six final installed Elements checks, four saved-file
  edits/reopens and the existing shortcut. Install with verified hashes/backups.
  See [evidence](evidence/pattern-elements-20261124/README.md).

## Persistent pattern allocation failure — November 24, 2026

- [x] Correct the earlier GUI harness: commit and assert 0.100 in values;
  earlier screenshot probes accidentally retained 20 mm pitches.
- [x] Install full failure traceback logging; verify rollback, retained inputs,
  retry, seven installed task checks and the existing shortcut.
- [x] Obtain exact source sketch and reproduce the failure at its dense camera scale.
- [x] Hide generated labels before solving, then restore final Pattern visibility.
- [x] Install and verify exact-file Apply (16.86 seconds), 96 regression tests,
  fresh-process editing/reopening at 420 instances and the existing shortcut.
  Preserve the original file, chains, Equal sizes, units and Undo/Redo. See
  [correction and evidence](evidence/pattern-label-allocation-20261124/README.md).
- [x] Owner directs completing the Elements-list single Pattern row; tracked above.

## Large circle-pattern memory — November 24, 2026

- [x] Measure the reported 20-by-20 circle Apply path in an isolated task.
- [x] Avoid unnecessary dense allocations and overlapping sparse factorizations.
- [x] Preserve dependency, redundancy/conflict diagnosis and native constraints.
- [x] Add 400-circle chain/size/edit/Undo regression and native solver comparisons.
- [x] Build, install, verify memory/timing, saved-grid reopening and the existing shortcut.
  The exact reported OOM did not reproduce; see [measured reductions and limits](evidence/pattern-memory-20261124/README.md).

## Existing Sketch Pattern editing — November 24, 2026

- [x] Obtain explicit approval of the populated editor and Done/Apply/Cancel workflow.
- [x] Route both the native Pattern icon and constraint-list double-click to the dedicated task.
- [x] Persist full definitions using native geometry IDs; retain surviving copies and group identity.
- [x] Preview replacements without saved mutations; rebuild constraints/chains atomically with Undo.
- [x] Recover unambiguous older groups and explain unsupported/dependent edits.
- [x] Install and pass 93 application checks, 88 native tests, four fresh-process file
  edits and three checks through the existing desktop shortcut. Local 12-by-12 line
  editing: 3.80 seconds. See [evidence](evidence/pattern-edit-20261124/README.md).

## Pattern groups and fixed-length grid speed — November 24, 2026

- [x] Obtain approval of the single entry/icon and complete hidden-chain presentation.
- [x] Eliminate redundant fixed-length line endpoint equations while retaining helpers and Equal sizes.
- [x] Persist group identity, present one icon/row, retain pitch editing, group deletion and Undo.
- [x] Hide all associated viewport constraint graphics with spacing chains.
- [x] Build/install and pass 79 application checks, 88 native tests and fresh-process persistence checks.
  Installed fixed-line 12-by-12 Apply: 4.12 seconds, resolving the earlier 57.28-second case.
  See [results](evidence/pattern-group-20261124/README.md).

## Pattern batching — prior update, November 24, 2026

- [x] Profile the 12-by-12 grid and identify repeated solves and visibility redraws.
- [x] Implement approved batching with protected source/Equal constraints and conflict rollback.
- [x] Verify size/pitch edits, connected chains, source freedom, hide/show, Undo/Redo and persistence.
- [x] Install and verify 72 application checks, a fresh-process saved grid and the existing shortcut.
  Actual circle-grid task Apply is 1.54–1.57 seconds. Fixed-length grids remain slower
  (57.28 seconds for the additional 12-by-12 line benchmark); further native redundancy
  optimization is not implemented. See [results](evidence/pattern-batching-20261124/README.md).

## Pattern/task corrections — November 24, 2026

- [x] Audit clipping, preview gating, copied dimensions and completion pairs.
- [x] Prepare [narrow native Qt simulations and workflow](evidence/pattern-corrections-preview-20261124/README.md).
- [x] Obtain direct screenshot approval, then implement the scoped corrections.
- [x] Verify native layout, partial/helper previews, size propagation, completion/reset,
  Undo/reopen and existing-shortcut delivery: 68 installed application checks, 88 native
  tests, five fresh-process files and four shortcut checks pass. See
  [installed evidence](evidence/pattern-corrections-20261124/README.md).

## Spacing chains and persistent quantity units — November 24, 2026

- [x] Confirm one driving length per independent pitch.
- [x] Prepare General preferences, precision/unit and line/arc-chain previews.
- [x] Obtain approval of [the new screenshots and contract](evidence/spacing-units-preview-20261124/README.md).
- [x] Implement native spacing chains and reversible persistent helper visibility.
- [x] Implement shared six-decimal task entry, explicit-unit persistence/editing/labels,
  and secondary unit-system/display-precision preferences.
- [x] Validate solver freedoms, edited pitch propagation, task coverage, expressions,
  visibility, legacy files, Undo/Redo, fresh reopen and existing shortcut delivery.

## Sketch Pattern task - November 24, 2026

- [x] Prepare native-widget previews for linear and angular/radial patterns,
  independent one/two/symmetric extents, and total instance counts.
- [x] Obtain explicit approval of [the screenshots and workflow](evidence/sketch-pattern-preview-20261124/README.md).
- [x] Implement native pattern creation, reference selection and optional dimensions.
- [x] Validate geometry, constraints, native task lifecycle, Undo/Redo, persistence
  and the updated local application within applicable build authorization.

All 53 installed checks, the existing shortcut and fresh-process reopen passed;
see [implementation and delivery evidence](evidence/sketch-pattern-20261124/README.md).

## Compatible symmetry redundancy - November 24, 2026

- [x] Reproduce the rectangle constraint failure and correct solver diagnosis.
- [x] Preserve real conflicts, unrelated diagnostics and saved constraints.
- [x] Validate native commands, edits, Undo/Redo, persistence and downstream use.
- [x] Rebuild dependent modules, install with rollback, and verify the existing shortcut.

See [acceptance and test evidence](evidence/constraint-symmetry-20261124/README.md).

## Fillet selection repair — November 23, 2026

- [x] Reproduce and repair the consuming-picker notification loop and mapped seed toggle.
- [x] Remove implicit all-edge selection in Plus Fillet; retain explicit and legacy options.
- [x] Validate component target routing, native picking, persistence and installed shortcut.

See [implementation and acceptance](evidence/fillet-20261123/README.md).

## Shell entry — November 23, 2026

- [x] Prepare native UI prototype for empty/invalid preselection and selection after opening.
- [x] Amend to a face list without target field or Select/Confirm toggle; record shared collector migration.
- [x] Obtain amended face-list preview approval for Shell and shared dress-up collectors.
- [x] Validate and install Shell creation/editing and Fillet/Chamfer/Draft list controls (20 focused + 99 installed tests, reopen and shortcut).

See [amended preview](evidence/shell-list-preview-20261123/README.md) and
[implementation and acceptance](evidence/dressup-lists-20261123/README.md).

## Unified Loft — November 23, 2026

- [ X ] Prepare [direct native UI proposal](evidence/loft-workflow-preview-20261123/README.md), including Solid/Sheet amendment.
- [ X ] Obtain approval of the concrete workflow/layout: "Approved. Implement".
- [ X ] Implement Solid/Sheet and shared New/Add/Subtract creation/editing, plus combined Plus task entries.
- [ X ] Verify geometry, routing with absent/different native Body, targets/colors,
  history/access, edit identity, Cancel/Undo/reopen and Classic/legacy compatibility;
  install with rollback and verify the existing shortcut.
  See [installed acceptance](evidence/loft-20261123/README.md).

## Shell, Thicken and Surface section — November 23, 2026

- [x] Preview combined Shell/Thicken scope and Modeling Surface placement; obtain chat approval.
- [x] Implement native Shell naming/preflight/entry rollback and associative Thicken New/Add/Subtract.
- [x] Move six native Surface actions with Thicken into Modeling, retaining Classic/native access.
- [x] Validate build, installed regressions, direct UI, fresh-process persistence and existing shortcut.
- [x] Install with rollback copies and record [acceptance](evidence/thicken-20261123/README.md).


## Component routing without an active Body — November 23, 2026

All implemented/modified Plus operations must follow the owner's
[Component-only routing rule](DEVELOPMENT_GUIDELINES.md#component-routing-without-an-active-body--november-23-2026).
Include divergent/absent native active-Body cases in every feature migration.
See [Shell and profile-dispatch repair](evidence/shell-routing-20261123/README.md).

## Shared feature workflow migration contract — November 23, 2026

Owner instruction: combining feature workflows also combines their Plus task-panel
entries. For example, when Additive/Subtractive Loft becomes one Loft workflow,
show one Loft task entry. Classic retains its original buttons and opens the same
workflow with the corresponding operation selected. Apply this to future Pipe,
Helix and similar migrations as they are implemented. Include task entry labels,
mode switching and command routing in each migration's acceptance checks.
See [task-panel requirements](ui-ux-specs/TASK_PANEL.md#sketch-selected-modeling-workflows--november-23-2026).

## Unified Revolve and selected-curves list — November 22, 2026

- [x] Record the owner's shared workflow, axis and angular-field requirements.
- [x] Prepare direct native staged screenshots for New Solid, Add/Subtract and
  valid/invalid colors, with the larger scrollable profile list.
- [x] Obtain chat approval of the [proposal](evidence/revolve-workflow-preview-20261122/README.md).
- [x] Implement shared creation/editing, native axis/angular geometry and persistent
  references; carry over selected targets, preview validity and task visibility.
- [x] Apply the approved larger selection list to Extrude and Revolve.
- [x] Validate native geometry, identity, editing, Undo, save/reopen and installed UI;
  install with rollback, restart the existing shortcut, commit/push and remote-verify.

## Sketch dimensions and feature-task History — November 22, 2026

- [x] Obtain approval for the combined direct native storyboard.
- [x] Prevent cursor-updated numeric fields from creating automatic sketch dimensions.
- [x] Preserve applicable geometric constraints, deliberate entry and numeric commit timing.
- [x] Temporarily select History for custom/native feature tasks and restore the prior tab.
- [x] Cover sketch handoff, standalone Part dialogs, external sources and teardown.
- [x] Pass 155 installed tests plus separate native GUI/save-reopen checks.
- [x] Retain rollback installation and verify restart through the existing shortcut.
  See [acceptance](WORK_STATE.md#sketch-dimensions-and-feature-task-history--november-22-2026).

## Extrude visibility and shared tree controls — November 22, 2026

- [x] Obtain direct approval for native visibility/target-color previews.
- [x] Enable shared tree visibility during feature tasks while preserving transactions.
- [x] Filter new Extrude geometry and isolate profile/target when editing.
- [x] Add temporary translucency and preference-based target coloring with full restoration.
- [x] Support associative planar solid/sheet face profiles through native Extrude evaluation.
- [x] Pass 134 installed native tests and separate viewport/eye/save-reopen checks.
- [x] Verify rollback installation and restart through the existing desktop shortcut.
  See [acceptance](WORK_STATE.md#extrude-visibility-and-shared-tree-controls--november-22-2026).

## Coordinate System History — November 22, 2026

- [x] Obtain approval for the direct native hierarchy/eye preview.
- [x] Project native Origin point and grouped Axes/Planes with individual eyes.
- [x] Add aggregate group visibility, source-owned Undo/Redo and sketch-task support.
- [x] Enable coordinate objects only when creating new components.
- [x] Pass 63 native cases; install and verify saved visibility in a fresh process.
  See [acceptance](WORK_STATE.md#coordinate-system-history--november-22-2026).

## Design toolbar layout — November 22, 2026

- [x] Render all nine Design tabs in Light/Dark and obtain direct chat approval.
- [x] Add icon borders enclosing split arrows, logical separate dropdown columns,
  a single three-menu Constraints column, and dividers between sections.
- [x] Remove surplus preview column/caption spacing before installation; preserve
  natural button widths and horizontal scrolling in narrow windows.
- [x] Build/install and pass 13 native regression cases, including layout, actual
  menu/icon clicks, remembered choices, theme changes and native widget ownership.
- [x] Verify saved choices in a fresh process and exact installed/preview image
  matches for all nine tabs, including both themes and All Tools scrolling.
  See [acceptance](WORK_STATE.md#design-toolbar-layout--november-22-2026).

## Extrude shading and sketch visibility correction — November 22, 2026

- [x] Reproduce rectangular preview artifacts and hidden component rendering in
  native sketch edit; deliver direct screenshots and obtain explicit approval.
- [x] Correct solid preview winding/transparency without changing BRep geometry.
- [x] Preserve existing geometry visibility in new/existing component sketches,
  retaining hidden supports, explicit History changes and native document behavior.
- [x] Build/install; verify 107 native cases, rendered and persisted visibility,
  actual screenshots and independent reopen. See
  [acceptance](WORK_STATE.md#extrude-rendering-and-sketch-visibility-correction--november-22-2026).

## Design interaction refinements — November 22, 2026

- [x] Obtain approval of all three native previews in chat.
- [x] Reveal fundamental sketch planes temporarily and allow History eyes during
  placement/drawing, retaining explicit visibility choices and source ownership.
- [x] Offer four idle actions and connect component-owned native Datum Line/Point
  creation/editing without requiring a Body.
- [x] Defer typed values while publishing numeric arrow steps immediately across
  shared and native editors; preserve manual preview.
- [x] Build, install, verify 103 affected native checks, fresh-process persistence,
  actual UI screenshots and the desktop shortcut. See
  [acceptance](WORK_STATE.md#design-interaction-implementation--november-22-2026).

## Sketch offset and local axes — November 21, 2026

- [x] Render the isolated [Offset/orange-axis proposal](ui-ux-specs/TASK_PANEL.md#sketch-offset-and-local-axes-proposal--november-21-2026).
- [x] Obtain owner approval before changing the installed workflow.
- [x] Implement shared create/edit offset persistence and the approved local-axis
  style; verify support updates, transformed components, Cancel, Undo and reopen.

## Archive-guided plane improvements — November 21, 2026

- [x] Review archived plane source and record compatible improvements and rejected
  legacy behavior in [ARCHIVE_REFERENCE](ARCHIVE_REFERENCE.md#plane-workflow-review--november-21-2026).
- [x] Render and check the isolated [interaction proposal](ui-ux-specs/TASK_PANEL.md#archive-guided-plane-proposal--november-21-2026).
- [x] Obtain owner approval before implementing the UI changes; implement the
  concepts without copying archived code.
- [x] Implement approved behavior in shared creation/editing, persist axis reversal,
  and verify Cancel, Undo/Redo, save/reopen and transient-highlight cleanup.
- [ ] Review the archived Sketch workflow separately. Extrude review is complete below.

## Extrude task workflow — November 21, 2026

- [x] Render the isolated New Solid/Add/Subtract proposal with profile and target
  selection, length controls and deferred preview updates.
- [x] Review archived Extrude concepts and render a fresh proposal with start/end
  conditions, profile selection, advanced controls and tool/result preview modes.
- [x] Obtain approval of the revised [direct preview](ui-ux-specs/TASK_PANEL.md#archive-guided-extrude-proposal--november-21-2026),
  including the November 22 vertical New Solid/Add/Subtract radio-button amendment.
- [x] Implement the approved task and shared operation editing; verify geometry,
  targets, identity, Cancel, Undo/Redo and save/reopen separately from the mockup.
  See [installed acceptance](WORK_STATE.md#extrude-implementation--november-22-2026).

## New Sketch placement workflow — November 21, 2026

- [x] Render the plane/face → origin/orientation → sketch creation proposal and
  verify preselection in the isolated native task.
- [x] Obtain approval of the [direct preview](ui-ux-specs/TASK_PANEL.md#new-sketch-placement-workflow--november-21-2026).
- [x] Integrate creation and placement editing, preserving sketch identity,
  native drawing/constraints, references, Cancel/Undo and deferred numeric updates.
- [x] Verify native build, installed workflow, affected regressions and independent
  reopen; see [acceptance](WORK_STATE.md#new-sketch-placement-implementation--november-21-2026).

## New Plane workflow — November 21, 2026

- [x] Obtain approval for the simplified combined Origin and Orientation UI;
  [task contract](ui-ux-specs/TASK_PANEL.md#new-plane-workflow-revision--november-21-2026).
- [x] Route New Plane to component-owned associative planes with real selection,
  purple preview/frame, point-origin fallback, X/Y references and Flip normal.
- [x] Preserve Cancel, source-owned transactions, Undo/Redo and persistence.
- [x] Apply focus-leave numeric updates to shared Qt/native editors and Move/Rotate.
- [x] Verify installed command/task, focused native tests and fresh-process
  downstream recompute; [acceptance and baseline failures](WORK_STATE.md#new-plane-implementation--november-21-2026).
- [x] Connect History plane preselection through the approved New Sketch task above.

## Grouped History and left-margin visibility — November 21, 2026

- [x] Obtain direct screenshot approval for automatic History, grouped Origin/
  axes/planes and fixed left-margin eyes; see the
  [owning UI contract](ui-ux-specs/COMPONENT_PANEL.md#history-and-legacy-files).
- [x] Implement component activation, native origin projection and independent
  eye/name columns without adding model objects or exposing backend Bodies.
- [x] Wire native visibility, internal parent containers, source-owned Undo/Redo,
  exact occurrence/context validation and task/pending-operation guards.
- [x] Validate the affected panel, native editing and feature-centered modeling;
  installed-app and persistence evidence is recorded in
  [WORK_STATE](WORK_STATE.md#grouped-history-and-left-margin-visibility--november-21-2026).

## Feature-centered Add/Subtract targets — November 21, 2026

- [x] Route existing Pad/Pocket commands from standalone component sketches to
  explicit current results; retain sketch-only New Solid and sole-target Pocket.
- [x] Preserve target and edited-component context through the native profile picker.
- [x] Enforce ownership and original-occurrence eligibility before mutation.
- [x] Preserve transformed/attached profiles, visibility, native geometry and
  source-owned Cancel/Undo/Redo.
- [x] Verify 29 native checks in build and installed app, plus independent
  save/reopen/recompute; see [WORK_STATE](WORK_STATE.md#feature-centered-addsubtract-targets--november-21-2026).

No UI changes. Current targets are single-solid current PartDesign results in the
edited component's directly owned Bodies. Imported Part targets, consumed-profile
reuse, deletion cleanup and the alternate PartDesign New Sketch path remain work
to define and implement. Any UI change still requires preview/approval first.

## Feature-centered command integration — November 21, 2026

- [x] Connect the existing ribbon New Sketch command to component-owned sketches
  using its native orientation/attachment dialogs and editor.
- [x] Connect Extrude's new-solid Pad path, including single/multiple profile
  selection, selected curves and native OK/Cancel transaction ownership.
- [x] Preserve profile ownership/visibility on Cancel and one-step Undo/Redo.
- [x] Preserve external source ownership and native Sketcher selection restoration.
- [x] Verify native backend/command compatibility, installed app and fresh-process
  persistence; see [WORK_STATE](WORK_STATE.md#feature-centered-command-integration--november-21-2026).

No UI redesign was implemented. Add/Subtract result targeting is covered above.
The separate native PartDesign New Sketch workflow, profile reuse and deletion
cleanup remain outside this increment; visible changes require owner preview/approval.

## Feature-centered modeling foundation — November 21, 2026

- [x] Adopt owner terminology: body-centered modeling / feature-centered modeling.
- [x] Add backend sketch creation without a Body prerequisite.
- [x] Create the internal Body only with the first solid-producing feature, with
  atomic rollback/Undo and native parameter/identity preservation.
- [x] Validate component/source ownership, independent solids, rejection paths,
  existing body-centered regressions and fresh-process save/reopen/recompute.
- [x] Integrate ribbon New Sketch/new-solid Extrude and native OK/Cancel lifecycle;
  see the command-integration increment above for scope and compatibility paths.
- [x] Extend explicit current PartDesign result targets for Add/Subtract; see above.
- [ ] Define and implement source-sketch reuse and feature deletion cleanup.

UI changes require preview and owner approval before implementation. This increment
adds backend services only; the current UI continues its existing command path.
[WORK_STATE](WORK_STATE.md#feature-centered-modeling-foundation--november-21-2026)
records delivery and exact validation boundaries.

## Right-hand Tasks dock — November 21, 2026

- [x] Owner approved the native docked preview directly in chat.
- [x] Apply the right-hand default once, preserving subsequent customization and
  other overlay memberships.
- [x] Build/install, verify fresh and existing profiles, native modeling tasks,
  independent restarts and installed screenshots.

[WORK_STATE](WORK_STATE.md#right-hand-tasks-dock--november-21-2026) records runtime
evidence and the restart requirement for the open owner session.


## Ribbon theme background — November 21, 2026

- [x] Owner approved the native Light/Dark preview directly in chat; see the
  [toolbar specification](ui-ux-specs/TOOLBARS_AND_BUTTONS.md#ribbon-theme-background--november-21-2026).
- [x] Make the ribbon content background inherit the selected application theme.
- [x] Reproduce the original bug, pass six native checks, inspect both themes and
  update the local app module. [WORK_STATE](WORK_STATE.md#ribbon-theme-background--november-21-2026)
  records evidence and the restart requirement for the open owner session.

## Unified startup component card — November 20, 2026

- [x] Owner approved the isolated Qt proposal directly in chat; see
  [startup specification and evidence](ui-ux-specs/MODEL_VIEW_WINDOW.md#startup-and-workspace-stability).
- [x] Replace Parametric Body/Assembly with New Component using shared creation.
- [x] Build, native card interaction in both presentations, existing creation
  regressions, independent save/reopen and local app module update verified.

[WORK_STATE](WORK_STATE.md#unified-startup-component-card--november-20-2026)
records evidence and the restart requirement for the already-running owner app.

## Clean stable baseline — October 10, 2026

- [x] Verify official latest stable is 1.1.4; distinguish 26.3 RC1 prerelease.
- [x] Start clean branch from official 1.1.4 commit with its pinned submodules.
- [x] Preserve owner UI specifications/evidence and segregate old implementation documents.
- [x] Verify source equivalence and preserved-document integrity.
- [x] Publish the baseline branch and make it the fork's default working branch.
- [x] Record final status and remove temporary staging.

Source checkout, build, runtime validation and owner delivery are separate stages.
Original workbench source is retained.

## Light baseline verification — October 10, 2026

- [x] Confirm stable-release status and successful upstream release/CI workflows.
- [x] Recheck source equivalence and four pinned submodules.
- [x] Verify official Windows package checksum and executable signature.
- [x] Inventory runtime versions, shipped modules and all registered workbenches.
- [x] Check basic modeling, recompute, Undo/Redo, expressions, links and file exchange.
- [x] Check FCStd save/reopen and separate-process reopen/recompute.
- [x] Inspect exported model image; verify event processing and normal test exits.
- [x] Isolate capture artifacts; verify clean viewport buffers through automated rotation, zoom, resizing, workbench changes and idle stability.

[WORK_STATE](WORK_STATE.md#stable-baseline-inventory-and-light-runtime-check--october-10-2026)
owns inventory, provenance, results and limitations. Core checks pass using the
official binary matching this checkout. No local compilation or owner shortcut
delivery occurred. The light baseline display gate is closed; exhaustive GUI or
long-session jitter acceptance is not claimed.

## Group 1 — component panel and document structure

Owner authorized Group 1 on October 10, 2026, with a stop after the current task's
checks pass. Work proceeds in reviewable stages; subsequent groups remain outside
scope. [ARCHITECTURE](ARCHITECTURE.md) owns the structural contract.

**Owner scope correction:** menu access does not make the launched operation part
of Component Panel implementation. Group 1 owns Models/Part Tree/History, document
and instance structure, selection/Edit context, tabs, presentation and menu routing.
Move Components workflows belong to operation/task-panel work. They are not gates
for completing Group 1. Their historical IDs and completed evidence are retained
under the separate operation section below. Next increment: **G1.7b3 remaining Part Type integration**, not
Point to Point.

- [ X ] **G1.1 — Structural contract.** Define native service reuse, file/definition/
  instance ownership, persistent identity, `.cadprt` storage and legacy-conversion
  boundaries. Checked against confirmed requirements and current native source;
  documentation links and whitespace pass. No runtime implementation claimed.
- [ X ] **G1.2 — Single-component pilot.** File root, one domestic Part001
  definition and one native linked instance; explicit Edit context; an existing
  Sketch -> Pad workflow with backend Body; genuine versioned `.cadprt` persistence.
  Acceptance: correct ownership/instance count, valid editable geometry, recompute,
  transaction rollback and Undo/Redo, save/reopen in a fresh process, stable identities
  and placement, exact filename, no duplicate root on reopen, and unchanged original
  command behavior outside the pilot. Native mapping validated in the opt-in module.
  Six native GUI-process tests passed, plus separate-process reopen/edit/save and
  native Sketch/Pad editor acceptance; clean normal framebuffer inspected. Script-only
  CMake build/install passed. No native rebuild, full panel or owner-build delivery.
  Detailed evidence and stopping boundary are in [WORK_STATE](WORK_STATE.md).
- [ X ] **G1.3 — Initial legacy conversion.** Simple `.FCStd` fixtures; preserve
  originals and editability, explicitly report fallback geometry, test fresh reopen.
  Completed for empty files, single native Bodies, Boxes and static shapes/curves;
  explicitly requested standalone geometry fallback is persistently reported.
  Eleven native-process tests (five conversion, six pilot regression) and a separate
  process reopen/edit/save passed. Schema 1 remains readable; schema 2 adds direct
  geometry ownership. Script build/install passed. No owner executable or full UI
  delivery. See WORK_STATE for source protection, limits and identity handling.
- [ X ] **G1.4 — Hierarchy and shared instances.** Nested components, shared edits,
  parent-owned transforms, cycle prevention and matching conversion cases.
  Sixteen native-process tests (five hierarchy plus eleven prior regressions), fresh
  reopen/edit/save of both new and converted hierarchies, and native Sketch/Pad
  editing through the second occurrence passed. Clean four-solid viewport inspected;
  script build/install passed. No owner executable or full panel delivery claimed.
  WORK_STATE records evidence and the explicit schema-3 upgrade boundary.
- [ X ] **G1.5 — External definitions.** Nested native import catalogs, defining-file
  Edit/save ownership, independent recursive copies and explicit replacement selection.
  Twenty-three native-process tests (seven external cases plus sixteen prior regressions),
  fresh-process identity/reopen/shared-update checks, and native Sketch/Pad editors
  through a nested external occurrence passed. Missing/wrong/future dependencies,
  unsaved source/catalog ordering and failed saves were refused and recovery checked.
  Clean two-instance viewport inspected; all thirteen script build/install files matched.
  No owner executable, full panel or storage/replacement dialogs delivered. WORK_STATE
  and ARCHITECTURE record schema-4 boundaries and exact-path recovery limitations.
- [   ] **G1.6 — Component panel.** Overall panel stage remains incomplete; split into
  reviewable increments so the owner can stop after each increment's checks.
- [ X ] **G1.6a — Panel foundation.** Opt-in Models/Part Tree/History, pinned file row,
  nested imported catalogs, placed-component Edit, occurrence tracking/highlighting,
  native selection and file-origin visibility controls. Stable rows and coalesced
  native observers preserve interaction state; no polling while idle. Twenty-nine
  combined native/Qt tests passed, plus fresh-process panel reopen/identity checks,
  inspection of all three tabs and file History, and fifteen-script build/install.
  No owner executable or full G1.6 completion claimed; WORK_STATE records boundaries.
- [ X ] **G1.6b — Unused-model editing.** Domestic and external definitions support
  the temporary last Part Tree row, save-safe isolation, viewport picking and native
  Sketch/Pad editing in the assembly view. History uses native command transactions;
  external edits and Undo/Redo belong to the defining file. Per-view native contexts
  are cleared on context exit, import removal, panel/view/source closure and deletion.
  **Build:** native 1.1.4 development targets and required runtime resources passed.
  **Validation:** 9/9 focused and 38/38 combined tests, zero skips; fresh-process
  identity/save/reopen and source-only save checks passed. Normal viewport captures
  verified isolation/restoration and live Sketch/Pad preview; Part Tree inspected.
  **Publication:** source milestone `54ea2843a3` pushed to origin/codex/freecad-1.1.4-baseline
  and remote revision verified; no release or owner-build delivery.
  This is a bounded development build, not full-workbench or complete-panel acceptance.
  WORK_STATE records details; the remaining panel actions are separate increments.
- [ X ] **G1.6d - Independent Classic/Plus presentations.** Three Plus-default
  General/Application selectors, normal Components startup/menu access, combined
  and independent native tree/property layouts, and shared backend context. Toolbar
  and task presentations initially share Classic definitions. Native Pad/Pocket
  share extrusion; future consolidated workflows remain separate. WORK_STATE owns
  focused runtime and shortcut delivery evidence. Source checkpoint `8cbfa2cad8`
  pushed to origin; exact remote revision verified.

- [ X ] **G1.6e - Native creation command integration.** New File initializes the
  specified Part001 component document; New Part adds only a definition to Models
  in both presentations, with source-owned Undo when editing external components.
  Creation/placement are separate. Native command, Undo/Redo and independent reopen
  checks passed; WORK_STATE owns evidence. Storage chooser, instance-placement task
  and remaining Open/Save/legacy workflow integration are not completed here.

- [   ] **G1.6c — Remaining confirmed panel actions.** Component file tabs, structural
  actions and confirmed menu routing. A menu entry opens its separately owned operation;
  it does not authorize implementing that operation within Group 1. Deferred Add
  Component and unconfirmed checklist/destructive-action details remain unapproved.
- [ X ] **G1.6c1 — Component file tabs.** Open in new window from Models/Part Tree;
  retain per-view Edit/camera and source ownership, native editor guards and cleanup.
  **Build:** eighteen-script payload copied/verified in the existing native development build.
  **Validation:** 6 focused and 44 combined tests passed, zero skips; fresh-process
  identity/source-only save/reopen and inspected tab/panel/viewport captures passed.
  Test cameras were made deterministic after diagnosing an animation/fitAll race.
  **Publication:** source milestone `a7c3adf492` pushed to origin/codex/freecad-1.1.4-baseline
  and remote revision verified; no release or owner-build delivery.
  WORK_STATE records evidence and limitations; remaining actions are separate increments.
- [ X ] **G1.6c2 — Linked-instance Copy/Paste.** Part Tree menu/keyboard actions
  create shared native links under the selected parent, preserving copied local
  placements. Batch preflight/Undo and source-file ownership are implemented.
  **Build:** script payload updated in the existing native development tree.
  **Validation:** six focused and 50 combined tests passed, followed by independent
  save/reopen and inspected viewport/tree/menu captures. Dock reopening also handles
  a temporarily absent active subwindow. WORK_STATE records evidence and limitations.
  **Publication:** source milestone `e092033275` pushed to
  origin/codex/freecad-1.1.4-baseline and remote revision verified; no owner-build delivery.
  The announced destination convention remains subject to owner correction.
- [ X ] **G1.6c5 - Shared definition Rename.** Component menus rename the defining
  object in its own file, updating all occurrences while retaining identity. Unique
  per-file names, no-op/Cancel, guarded dialogs and native Undo are supported. Script
  build, four new cases plus one affected window regression, and independent domestic/
  external reopen passed across the bounded status-observation correction. WORK_STATE
  owns exact evidence and limits. Source milestone `50d9d1c4ab` pushed to origin;
  exact remote revision verified. No owner delivery; stop here.
- [ X ] **G1.6c6 - Models file import.** Menu/chooser imports saved catalogs into
  the edited definition's owning file without placement or extra tabs. Nested
  catalogs, external Edit, Undo, cancellation, duplicate/cycle/error guards and
  independent domestic/external reopen passed. Five distinct native cases completed
  across bounded test-driver/fixture corrections; WORK_STATE owns exact evidence.
  Script build passed; source checkpoint `6eda0296fc` pushed to origin and exact
  remote revision verified. No owner delivery; stop here.
- [x] **Part Type follow-up on the development copy.** Use the [direct-child matrix](ui-ux-specs/COMPONENT_PANEL.md#direct-child-part-type-and-loading).
  Test both active contexts, independently filtered parent and child construction
  geometry, Empty activation blocking and earlier saved settings. Keep the
  [loading study](ui-ux-specs/COMPONENT_PANEL.md#selective-and-lightweight-loading-study)
  separate pending design review. December 28, 2026.
- [   ] **G1.7 — Contextual display.** Confirmed Part Type, visibility, reference
  restrictions and edit display; resolve undefined task interactions first.
- [ X ] **G1.7a — Part Type and visibility state.** Completed saved-state increment:
  parent-owned saved direct-child settings, separate Shown/Hidden state, corresponding
  tree controls and restoration on Edit. Follow the confirmed Component Panel contract.
  Viewport rendering belongs to MODEL_VIEW_WINDOW; Add Reference Feature and other
  operation dialogs remain separately scoped. Native script-copy build passed.
  Six new state cases and affected regressions passed after focused corrections;
  independent reopen and inspected menus passed. WORK_STATE owns exact run evidence.
  Source milestone `47f766073d` pushed to origin/codex/freecad-1.1.4-baseline;
  remote revision verified. No owner-build delivery.
  See [saved-state contract](ARCHITECTURE.md#saved-part-type-and-visibility-state-g17a).
- [   ] **G1.7b — Contextual viewport integration.** Apply saved Part Type and
  visibility without global visibility leaks, restore per-view state, fade other
  occurrences, and enforce Reference/Excluded eligibility. Separate Add Reference
  Feature operation remains deferred. Split into bounded increments below.
- [ X ] **G1.7b1 — Explicit per-view hiding.** Hidden/Excluded and nested Reference
  filtering use native view-local paths; clear on context changes, unused isolation,
  panel/view closure. No native Visibility writes. Native build, focused tests,
  affected regressions, independent reopen and normal-buffer inspection are recorded
  in WORK_STATE. Final five display/lifecycle cases passed, zero failures/errors/skips.
  Implementation and planned checks are complete; stopped. Source milestone
  `8b7b382834` pushed to origin/codex/freecad-1.1.4-baseline; remote verified.
  No owner-build delivery.
- [ X ] **G1.7b2 — Contextual fading.** Active occurrence and descendants keep
  authored appearance; other occurrences use at least 75% transparency, preserving
  greater authored transparency. File Edit and context exit restore appearance.
  Native development build, all five fading cases, independent reopen and normal
  framebuffer inspection passed. Shared mixed-material fading is corrected by a
  native primitive-cache material dependency. Planned checks complete; stopped.
  Source milestone `fbcecf8440` pushed to origin; remote revision verified.
  WORK_STATE owns evidence. No saved material property mutation or owner-build delivery.
- [   ] **G1.7b3 — Remaining content/eligibility integration.** Reference-use
  eligibility and its panel/operation boundary remain unfinished. Recover the latest
  owner conversation before treating further workflow details as undefined. Saved
  unused-preview display and Bodies Only filtering are complete in the increments
  below. Right-click access does not make a separate operation part of Group 1.
- [ X ] **G1.7b3a — Saved display in unused previews.** Self/child Hidden/Excluded
  and nested Reference choices apply without creating instances or changing native
  visibility. Native build, focused behavior/regression checks, independent reopen
  and inspected normal-buffer display passed. Planned checks complete; stopped.
  Source milestone `ad4fa8d26a` pushed to origin; remote verified.
  WORK_STATE owns evidence. No owner-build delivery.
- [ X ] **G1.7b3b — Bodies Only content filtering.** Native body results and eligible
  nested components remain; construction/history content is filtered per view.
  Saved types, native visibility, identities and source ownership are preserved.
  Script target, affected native regressions, Sketch editor, independent reopen
  and inspected normal-framebuffer comparison passed. WORK_STATE owns the exact
  initial failures, bounded snapshot fix and focused results. Source milestone
  `93f6ac4f38` pushed to origin; exact remote revision verified. Stop; no owner delivery.
- [ X ] **G1.7b3c — Shared geometry eligibility and existing consumers.** Read-only
  occurrence checks reject raw Reference/Excluded geometry before existing Move
  reference reads, preserving Edit access and owned derived features. Native scripts
  build, five eligibility cases, affected Move/Rotate/display regressions and an
  independent reopen passed. WORK_STATE records corrections and exact results.
  Source milestone `10ae708413` pushed to origin; exact remote revision verified.
  Stop here; no new operation or owner delivery. Remaining native modeling/export
  consumers still need integration; full G1.7b3 is not complete.
- [ X ] **G1.7b3d — Native export eligibility.** File > Export validates unresolved
  occurrences and its actual object payload before exporter options/writing. The
  existing source-owned unused Edit context supplies external export selections.
  Native build, four actual Export cases, five shared-policy regressions and an
  independent reopen passed; WORK_STATE records initial failures and corrections.
  Source milestone `8baa8ca44e` pushed to origin; exact remote revision verified.
  No owner delivery. Direct exporter and view-output routes remain separate
  integration work; full G1.7b3 is unfinished.
- [ X ] **G1.7b3e — Native modeling intake eligibility.** Shared native bridge checks
  PartDesign profile preparation/picking and Sketcher Projection/Intersection inputs
  before mutation, using original occurrence and explicit component Edit ownership.
  Batched native build, four focused modeling cases, five shared-policy cases and
  independent Pad/projection reopen passed across bounded corrective runs. WORK_STATE
  records exact coverage, fixture corrections and the inherited seam-reference limit.
  Source milestone `8aeb91a305` pushed to origin; exact remote revision verified.
  No owner delivery. Full G1.7b3 and Group 1 remain incomplete.
- [ X ] **G1.7b3f — Native attachment and shared picked references.** Native attachment
  checks picked/typed inputs and the full initial batch before mutation. The shared
  PartDesign axis/direction/plane collector checks original occurrence before native
  copy/reference handling. Batched native build, four focused cases and independent
  saved attachment/axis downstream checks passed. WORK_STATE records exact driver
  corrections and limits. Source milestone `5212b219b3` pushed to origin; exact remote
  revision verified. No owner delivery.
- [ X ] **G1.7b3g — Separate attachment and Extrude face/shape inputs.** Python
  attachment guards initial/picked/typed references, preview and Apply/OK; component
  Cancel closes Apply's lazy transaction before restoring display state. Native
  Extrude guards both sides' face/shape picks and typed face ownership before mutation.
  Batched native build, five focused cases across bounded corrective runs and
  independent saved-file/downstream checks passed. WORK_STATE records the actual
  transaction fix, driver correction and retained native link-scope warning.
  Source milestone `7bf802ac7a` pushed to origin; exact remote revision verified.
  No owner delivery.
- [ X ] **G1.7b3h — Loft/Pipe reference admission.** Shared component eligibility
  before picked profiles/sections and main/auxiliary path mutation; native workflows,
  legacy bypass and section cleanup remain. Batched native build, four focused cases
  across bounded driver corrections, and independent saved-file/source-update checks
  passed. WORK_STATE records exact runs and limits. Source milestone `0fdfdbf08a`
  pushed to origin; exact remote revision verified. No owner delivery.
- [ X ] **G1.7b3i — Shared dress-up/transformed input admission.** Guards new
  edge/face and Original additions before mutation; shared Add All Edges and both
  Fillet/Chamfer Use All Edges enforce component context/source eligibility. Removal
  cleanup and native legacy behavior remain. One batched native build, four focused
  cases across bounded driver corrections and independent reopen/source-change
  checks passed. WORK_STATE records the notification timeout, corrections and limits.
  Source milestone `4a047f0cb3` pushed to origin; exact remote revision verified.
  No owner delivery; command-start coverage follows in G1.7b3j.
- [ X ] **G1.7b3j — Dress-up/transformation command admission.** Full unresolved
  selection and active consumer checked before shared preparation and separate
  Multi-Transform conversion. Pattern Original picks no longer fall into direction
  parsing. Chamfer retains selection when preparation rejects. Initial and corrective
  native builds, eight focused cases across bounded corrective runs, and independent
  three-file reopen/source-change checks passed. WORK_STATE records the actual
  cleanup fix, driver corrections and unavailable upstream Scale command coverage.
  Source milestone `b35f8423e1` pushed to origin; exact remote revision verified.
  No owner delivery. Stop here. Next: component eligibility for
  existing PartDesign Boolean inputs. Full G1.7b3 and Group 1 remain incomplete.
- [ X ] **G1.7b3k — Same-component Boolean ownership prerequisite.** Native
  Boolean tool ownership is recognized by validation and eligibility; History hides
  nested Body containers and preserves tool features before their consuming Boolean.
  Full owned paths support selection/Edit. Script payload build, four new cases,
  two affected existing regressions and independent reopen/source-change passed.
  WORK_STATE records exact evidence and limits. Source milestone `2c48da7f9d`
  pushed to origin; exact remote revision verified. No owner delivery.
- [ X ] **G1.7b3l - Preserve legacy Boolean-owned tool graphs.** Standalone Body
  and native Part/shared-link conversion retain nested native tool ownership,
  expressions, identity and editing. Shared preflight rejects unsupported nested
  scripts and unowned content. Script payload build, four new conversion cases,
  two affected regressions and independent two-file reopen/source-edit passed.
  WORK_STATE owns exact evidence and limits. Source milestone `82028b9c0a` pushed
  to origin; exact revision verified. No owner delivery; stop here.
- [ X ] **G1.7b3m - Placed external export context.** Native dispatch retains
  originating assembly occurrences when external members resolve into their source
  file. Reference/Excluded checks precede exporter options/writing; source catalog
  fallback is refused. One native build, three new export cases, two affected
  regressions and independent assembly/source reopen passed. WORK_STATE owns exact
  evidence and limits. Source milestone `b9d3692472` pushed to origin; exact remote
  revision verified. No owner delivery; stop here.
- [ X ] **G1.7b3n - PartDesign Boolean Reference/Excluded input admission.** Full
  unresolved command selection and original picked occurrence checked before native
  mutation. Rejected picker state and removal cleanup retained. One native build,
  six focused cases and independent reopen/source-edit passed; WORK_STATE owns
  exact acceptance. Source checkpoint `751e77cbb2` pushed to origin; exact remote
  revision verified. This does not decide cross-component Full Component tool
  ownership. Next: remaining Part-workbench Boolean entry points.

- [ X ] **G1.7b3o - Core Part Boolean eligibility/ownership.** Cut/Common/Fuse
  and dialog Apply preflight component inputs. Native results retain input ownership
  and join the edited definition's History; legacy behavior remains. One native build,
  four focused cases and independent reopen/source-edit passed first run. WORK_STATE
  owns exact evidence and support limits. Source checkpoint `eae09d9177` pushed to
  origin; exact remote revision verified. Next: direct Part Section.

- [ X ] **G1.7b3p - Direct Part Section integration.** Shared input preflight and
  component-aware native result creation preserve ownership/History and line color.
  Original legacy parenting remains. One native build, four focused cases and
  independent reopen/source-edit passed first run. WORK_STATE owns evidence and
  limits. Source checkpoint `e6b3183c69` pushed to origin; exact remote revision
  verified. Next: compound input/result ownership. No owner delivery.

- [ X ] **G1.7b3q - Part Compound creation integration.** Shared input preflight,
  edited-definition result ownership and unchanged native Links/geometry. One build,
  four focused cases and independent reopen/source-edit passed first run. WORK_STATE
  owns evidence and limits. Source checkpoint `abcfa2a260` pushed to origin;
  exact remote revision verified. Next: Compound link-edit intake. No owner delivery.

- [ X ] **G1.7b3r - Compound link-edit admission.** Native drop/replacement and
  property-link additions share component checks; component drops preserve ownership.
  Six focused cases passed after correcting transfer permission and stable reference
  comparison; independent reopen/source-edit passed. WORK_STATE owns build evidence,
  correction history and limits. Source checkpoint `0dae6b5743` pushed to origin;
  exact remote revision verified. Next: split/join inputs/result ownership. No owner delivery.

- [ X ] **G1.7b3s - Split/join creation integration.** Seven native commands share
  occurrence-aware admission and edited-component ownership. Slice Apart keeps its
  native Slice/filter features directly in History; legacy grouping remains. Five
  focused cases and independent reopen/source-edit passed after correcting duplicate
  related-filter batch insertion. WORK_STATE owns evidence and limits. Next:
  split/join input editing admission. Source checkpoint `6416f489b1` pushed to origin;
  exact remote revision verified. No owner delivery.

- [ X ] **G1.7b3t - Split/join property-editor admission.** Eleven explicit native
  input properties share atomic dialog/property-item admission, cleanup and edited
  owner checks. Four focused cases, two affected Compound regressions and independent
  reopen/source-edit passed. WORK_STATE records build evidence, harness corrections
  and limits. Source checkpoint `3d6e6ddfdf` pushed to origin; exact remote revision
  verified. Next: split/join tree drop/replacement. No owner delivery.

- [   ] **Boolean input eligibility — pending owner decision.** Native Boolean
  grouping can transfer tools out of another shared component. Ask whether an owned
  linked reference is required first, created automatically, or ownership intentionally
  transferred. The question is outstanding; do not choose from current UI behavior.
  Complete command-start/picker guards once settled. Do not rerun G1.7b3k's completed
  checks without an affected change.
- [   ] **G1.8 — Group acceptance.** Representative legacy fixtures and combined
  persistence, dependency, original-workbench and responsiveness regression checks.

Each stage records implementation, runtime validation and owner delivery separately.
Do not claim all Group 1 tests are complete because G1.1 documentation checks pass.
Do not repeat the completed baseline checks without a new relevant concern.

## Plus toolbars — authorized October 11, 2026

- [ X ] **TB.1 — Separate ribbon foundation.** Plus-owned widgets/layout, documented
  modes and tabs, copied native toolbar actions and remembered Classic split menus,
  independent presentation preference and Classic layout restoration. Native build,
  four focused interaction cases and independent restart passed;
  WORK_STATE owns exact evidence and remaining coverage boundaries.
- [   ] **TB.2 — Remaining ribbon coverage.** Complete precise tab/group sizing and
  placements, Selection/Layers integration and remaining Plus-only commands. Preserve original
  access and keep operation/task implementations separately scoped.

- [ X ] **TB.2a — Complete Classic workbench/toolbar inclusion.** Build all enabled
  source workbenches; expose their full toolbar groups in every mode's All Tools
  tab, including native widget controls, expanded groups and custom toolbars.
  Compare realized native/Plus actions in all nineteen baseline workbenches plus
  None; verify Classic restoration, native split behavior and new-workbench routing.
  Complete native build, eight interaction cases, all twenty registered-workbench
  audits and independent restart passed. WORK_STATE owns the exact evidence.

- [ X ] **TB.2a1 — Preserve workbench routes with duplicate mode names.** Route
  modes and Design controls by native workbench identity, retaining display labels.
  Native duplicate/renamed-label acceptance, affected toolbar regressions and full
  Classic inventory checks are recorded in WORK_STATE.

- [ X ] **TB.2a2 — Available alternatives in Plus split groups.** Keep the arrow
  usable when the remembered command is unavailable but another choice is enabled.
  Preserve native action states, unavailable-action guards and last-choice memory.
  WORK_STATE owns native interaction and preservation acceptance.

- [ X ] **TB.2b — Caption and unavailable-control presentation.** Keep medium/small
  placeholders icon-only with accessible names/tooltips; retain full captions in
  at most two lines and reserve scrollbar height. Nine native interaction/layout
  cases and all twenty workbench inventory audits passed; WORK_STATE owns evidence.

- [ X ] **TB.2c1 — Directional Selection.** Add the saved, default-on Design control
  and opt-in native model/Sketcher enclosure/crossing policy. Preserve Classic, native
  selection gates and distinct rectangle feedback. Native build, twelve toolbar
  cases and independent preference restart passed; WORK_STATE owns exact evidence.
- [ X ] **Design Layers — December 14, 2026.** Deliver the approved compact
  dock, neutral History indicators, toolbar actions and saved assignments.
  [Approval, checks and scope](evidence/design-layers-20261214/README.md).
- [   ] **TB.2c2 — Remaining Selection controls.** Complete Persistent Selection
  and remaining selection behavior through their owning native services.
  Do not introduce nonfunctional toggles.
- [ X ] **TB.2c2a — Curve Intent.** Add the saved Single/Connected/Tangent split button
  and native viewport traversal within the selected geometry owner. Preserve mapped
  names, construction indices, occurrence paths, native filters and Classic behavior.
  Script synchronization and fifteen native toolbar cases passed; WORK_STATE owns
  coverage, restart evidence and remaining scope.

- [ X ] **TB.2c2b — Selection categories.** Add the saved eight-category checkbox
  menu and independent native viewport gate, intersecting command rules in hover,
  single and batch selection. Preserve linked/mapped names, independent Points/
  Curves choices, Classic and scripted selection. Native build and nineteen toolbar
  cases passed; WORK_STATE owns inventory, restart and visual acceptance evidence.

- [ X ] **TB.2c2c — Sketcher click-selection semantics.** Completed Plus plain
  point/edge/constraint replacement, repeated-click retention, Ctrl/Shift native
  multiselection, modified empty-click preservation and selected Escape clearing.
  Preserve Classic, Curve Intent, boxes and drag initiation. Native build and three
  focused cases passed; WORK_STATE owns combined regression/coverage evidence.
  This is a prerequisite to Persistent Selection, not operation retention itself.

- [ X ] **TB.2c2d — Equal/Construction persistence and native status ownership.** Add
  the saved default-on Persistent Selection toggle and retain native sketch inputs
  after Equal and Construction. Preserve off/Classic clearing, rejected inputs,
  native Undo and selection cleanup. Exclude BIM's native status toolbar from Plus
  ribbon visibility ownership. Native build and focused persistence/status tests
  passed; WORK_STATE owns combined, visual, inventory and restart acceptance.
  Other operation integrations and the contextual palette remain unfinished.

- [ X ] **TB.2c2e — Basic preselected constraint persistence.** Extend the saved
  policy to Horizontal/Vertical/HorVer, Parallel, Block, coincidence/concentric,
  Point on Object and all Symmetric input forms. Preserve native input identities,
  transactions, off/Classic behavior and continuous picking cleanup. Rejected Plus
  inputs remain selected; native tangency substitutions preserve selected geometry.
  Native build and six focused cases passed; WORK_STATE owns combined, visual,
  inventory and restart acceptance. Dimensions and other operations remain unfinished.

- [ X ] **TB.2c2f — Preselected dimensions and Curve Intent sizing.** Route native dimension
  completion through Persistent Selection, preserving native dialog commit/abort,
  expressions, solver, Undo and continuous picking. Cover distance, angle, circular,
  batch, reference/no-dialog and Cancel paths. Reserve separate native icon/arrow
  hit areas for Curve Intent using native style metrics. Build and 39-case combined
  acceptance passed; WORK_STATE owns visual, full inventory and restart evidence.

- [ X ] **TB.2c2g — Direct Tangent/Perpendicular persistence.** Connect native
  preselected edge/endpoint/via-point and conic-helper completion, including native
  constraint substitutions and rejected B-spline input. Preserve continuous picks,
  solver/transaction ownership and Classic clearing. Native build and all 45 toolbar
  tests passed in two bounded batches; WORK_STATE owns visual, full Classic inventory,
  independent restart and precise geometry-family acceptance limits.

- [ X ] **TB.2c2h — Constraint states and Refraction persistence.** Connect native
  selected Driving/Reference and Active toggles plus Refraction completion to the
  existing Plus policy. Preserve creation-mode icons, menu placement, native
  transactions/solver and Classic cleanup; retain rejected/no-op Plus inputs.
  Return safely after invalid Refraction object selection. Native build and all
  51 toolbar tests passed; WORK_STATE owns visual, full Classic inventory and
  independent restart evidence. Other operation integrations remain open.

- [ X ] **TB.2c2i — Preselected contextual Dimension persistence.** Preserve Plus
  inputs through native activation and completed preselected Dimension operations;
  retain Cancel/no-op inputs and preserve native continuous picking, M-key choices,
  dialogs, autoscale transactions and Classic cleanup. Native build and all 57
  toolbar cases passed; WORK_STATE owns final visual, complete Classic inventory,
  independent restart and geometry-family acceptance limits. The contextual
  palette and other operation integrations remain unfinished.

- [ X ] **TB.2c2j — B-spline degree elevation persistence.** Connect the native
  Increase B-spline Degree command to idle Plus selection retention. Preserve
  native curve identity, helper geometry, warnings, transactions and Classic
  cleanup; retain Plus no-op inputs. Native build, two focused cases and ten
  affected toolbar regressions passed. WORK_STATE owns inventory/restart evidence
  and limits. Other B-spline operations and the contextual palette remain open.

- [ X ] **TB.2c2k — Delete All Constraints selection cleanup.** Preserve surviving
  Plus geometry inputs after confirmed deletion, remove deleted constraint entries,
  and retain Cancel/no-op inputs. Prevent programmatic Constraints-list row removal
  from clearing Plus viewport selection; keep native user clicks and Classic cleanup.
  Native build, three focused cases and 23 affected regressions passed. WORK_STATE
  owns exact inventory/restart evidence and remaining scope.

## Operation workflows reached from the panel — outside Group 1

Historical IDs below remain stable for existing references; the G1 prefix does not
make these operations Component Panel scope. Translate/Rotate remain implemented;
their passing checks need no repetition for this documentation-only scope correction.

- [ X ] **G1.6c3 — Move Components foundation and Translate.** Implemented:
  sibling/parent context, component collector, transient preview/Apply/OK/Cancel,
  parent axes/picked directions and native length input. Copy remains separate.
  **Build:** script copy passed in the existing native development tree.
  **Validation:** 56 combined cases passed; six affected cases passed after final
  visibility/label corrections. Independent save/reopen and inspected preview,
  Cancel, committed placement and Tasks captures passed. WORK_STATE owns details.
  **Publication:** source milestone `6e18b9289d` pushed to
  origin/codex/freecad-1.1.4-baseline and remote revision verified; no owner-build delivery.
- [ X ] **G1.6c4 — Rotate.** Implemented in the shared task: parent/picked/two-point
  axes, optional pivot, native angle/Reverse, rigid group rotation and axis display.
  **Build:** FreeCADPlusScripts passed in the existing native development tree.
  **Validation:** 12 focused and 62 combined cases passed; independent save/reopen
  and inspected preview, Cancel, committed rotation, task and tree captures passed.
  WORK_STATE owns detailed results and limitations. Stopped after planned acceptance.
  **Publication:** source milestone `b14a8bc724` pushed to
  origin/codex/freecad-1.1.4-baseline and remote revision verified; no owner-build delivery.
- [   ] **G1.6c5 — Point to Point (operation, parked).** Unvalidated source and tests
  preserved locally on `codex/point-to-point-parked`, commit `288f99e69c`.
  Static parse/script copy completed; no runtime tests ran. Not on the baseline branch
  or active development payload. Resume only as separately scoped operation work.
  Align Axes, Align Coordinate Systems and Interactive also remain outside Group 1.

The [old roadmap](archive/pre-restart-docs/DEVELOPMENT_ROADMAP.md) records archived
work only. Its checked milestones and outstanding tasks do not describe this source
branch or authorize restoring old code. This file is the only current roadmap.
