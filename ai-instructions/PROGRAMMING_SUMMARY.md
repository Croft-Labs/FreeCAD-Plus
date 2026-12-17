## Croft PLM document workspace · December 17, 2026

FreeCAD hosts one internal [PLM workspace](CROFT_PLM.md#croft-plm-document-workspace--december-17-2026),
with its own navigation, actions and saved-revision viewer. The shared
workspace and slicer schema retain their contracts. FreeCAD folder
organization is stored in optional catalog tables. Check In records
revision history independently of project grouping.

## Cross-file geometry and material setup · December 17, 2026

Use `derived_geometry.linked_shape` for a direct external Clone and its
selection outline. Keep the occurrence transform and mapped names, with no
foreign document string handles on the copy. The picker skips unloaded
identities. Before detach, freeze the common material or the disjoint
material regions of a mixed united clone. Reconnection uses live sources.
Existing exclusions without a snapshot may require reconnecting the child
and excluding it again to capture its material.

`material_library.Setup` checks new native jobs and analyses after their
factories populate references. Ignore restoration, undo, managed parts and
existing assignments. The Plus transfer actions continue to create separate
native snapshots. See [engineering controls](ui-ux-specs/TASK_PANEL.md)
and [source URL inheritance](CROFT_PLM.md).

## Procurement, materials and surfaces · December 16, 2026

- Read [Procurement](CROFT_PLM.md#procurement-and-material-use--december-16-2026)
  for the distinction between checkout dependencies, physical quantities and
  shopping. The catalog side table is keyed by part ID. Missing rows read as
  Unspecified. The per-revision physical summary travels in the managed file.
- `physical_material` resolves current tips, inherited assignments and measured
  overrides. For a mixed Union, credit overlap to the target once. Transforms
  already include the seed. A linked copy follows its source. A detached copy
  can retain a common assignment. An unresolved mixture requires review.
- A native material UUID must refer to a persistent card. Reuse stock cards
  for matching grades. Store custom definitions in the profile's User library.
  Materials in CAM and FEM start as native snapshots with a separate lifecycle.
- `geometry_picker` uses History numbering and the existing source validators.
  `surface_finish` solves in a scratch document. `loft_sections` limits the
  alternate interpolator to smooth, open-sequence, aligned, single-edge thin
  spline loops. Other profiles continue through the regular or guided solver.
- See the [modeling issue log](MODELING_ISSUES.md) and [verification](WORK_STATE.md)
  for repair boundaries. Existing documents and catalog records were left intact.

## Task diagnostics and sketch pattern spacing · December 15, 2026

Shared panels distinguish [preview input and failed submissions](DIAGNOSTICS.md#what-is-recorded).
Constraint-based sketch patterns retain typed numeric spacing as editable
dimensions. Their expression bindings use the full formula before dividing
a total span into pitches. See [development verification](WORK_STATE.md).

## Copy / Extract Bodies, identity and release selection · December 15, 2026

Local copies use derived geometry format 4. The feature stores references
to the chosen stages or an independent shape. The existing derived geometry
proxy handles recompute with `copy_geometry.py`. The shared task uses
`copy_task.py` for local selections and per-copy placement. Continue using
Clone for child occurrences. Older Clones and extracts keep their readers.

The History heading and part tabs read the existing definition identity.
Release filters operate on checked-in drafts and preserve the catalog's
release plan. [Working installation and checks](WORK_STATE.md).

## Croft PLM collection save · December 15, 2026

[Save Collection](CROFT_PLM.md) now retries a blocked final rename on
Windows. See [verification](WORK_STATE.md#save-collection--december-15-2026)
and [recovery events](DIAGNOSTICS.md#what-is-recorded).

## Croft PLM purchasing · December 15, 2026

The [purchasing fields](CROFT_PLM.md#purchasing-details) live in a
FreeCAD-only adapter over the shared workspace and the CAD file manager.
The private inventory identifier is local to a profile and never required
to browse a catalog. See [verification and deployment status](WORK_STATE.md).

## Viewport defaults · December 15, 2026

See the [development checks and installation record](WORK_STATE.md)
and [task behavior](ui-ux-specs/TASK_PANEL.md#viewport-defaults-for-extrude-and-linear-patterns--december-15-2026).
`viewport_defaults.py` reads the view once for each new task. Only the
starting dimensions and the handling of overlapping Extrude arrows
change. The camera is never a stored dependency.

## Clone solid union · December 15, 2026

[Unite bodies](PARTS_COLLECTIONS.md#united-clones) uses the existing Clone
task and native Union kernel. The result keeps the first source link and
adds ordered local occurrence paths, revision checks and inherited face
materials. The [approved panel](ui-ux-specs/TASK_PANEL.md#clone--unite-bodies--approved-december-15-2026)
reports failure directly below the checkbox. See [development checks](WORK_STATE.md).

## Excluded child components · December 15, 2026

See the [independent child contract](PARTS_COLLECTIONS.md#excluding-an-independent-child--december-15-2026)
and [Part Type](ui-ux-specs/COMPONENT_PANEL.md). The native load graph can omit
an excluded child. Croft still validates the physical revision graph. Keep
Reference loaded when its display is filtered outside its direct parent.

## Managed slicing · December 14, 2026

The optional [Croft PLM workspace](CROFT_WORKSPACE.md) now shares schema 6. Both clients read project setups and archived output summaries. PrusaSlicerPlus owns plate capture, protected drafts, local FFF slicing and verified file export. Physical print records stay separate.

## Croft PLM native backup and recovery · December 14, 2026

Subsequent [shared workspace](CROFT_WORKSPACE.md) work adds schema 5.
The shared Python module owns the workspace and project records.
The CAD controller hosts the document tab and publishes verified meshes.

The Preferences button loads `plm_recovery.py` on demand. Live backup
uses the connected catalog on the GUI thread. Inventory and verified
copy restoration run with independent SQLite connections. Only applying
the settings can activate a selected copy. No schema change.
[Workflow](CROFT_PLM.md#back-up-and-recover-from-preferences).

## Croft PLM Step 9 · December 14, 2026

Legacy split maps now enter the existing Import and Check In flow.
Schema 4 is unchanged. The engine validates previous schemas before
upgrading and provides backup inventory and verified restore to a new
local path. Restored catalogs isolate their local file lists and rebuild
active checkout state from SQLite. [Workflow and recovery](CROFT_PLM.md#legacy-migration-and-restore).

## Croft PLM historical reports · December 14, 2026

Catalog.relationships counts incoming or outgoing paths over the exact
revision graph. Compare matches permanent part identity across labels.
Library.package validates the complete temporary CAD graph before the
vault publishes the files and inventory together. Internal checkout and
duplication remain CAD-only. No schema change. [Workflow](CROFT_PLM.md)

## Croft PLM assembly dependencies · December 14, 2026

Use the exact revision graph for checkout and dependency changes.
Catalog.replace_dependencies creates one draft per affected assembly
in child-first order. Keep the expected owner heads from review and
validate the complete native layout before commit. The same CAD bytes
can appear with different child pins. Schema 4 already stores every
occurrence. [Workflow](CROFT_PLM.md)

## Croft PLM releases · December 14, 2026

Schema 4 keeps the original disposition and appends earlier end dates.
Use Catalog.release_plan for review and Catalog.release to validate the
selection again under the write lock. Resolve the current release with
effective(part_id, on). Use the exact revision ID for historical links.
[Workflow and recovery](CROFT_PLM.md)

## Croft PLM change sets · December 14, 2026

Schema 3 records actor-owned checkouts, their closures and numbered
change sets. Profile bindings cache local references. SQLite owns active
checkout state. Validate the session, expected head, path and base in
the same write transaction that seals the revisions and closes selected
checkouts. Keep Save local and Import explicit. See [Step 5](CROFT_PLM.md).

## Croft PLM browser · December 14, 2026

Use the [nine-step sequence](DEVELOPMENT_ROADMAP.md) for future PLM
work. Steps 1–4 cover storage, the engine, opt-in settings and the
browser. Review existing partial capabilities before starting Steps 5–9.
Managed file operations reuse independent-file validation. The final
private copy uses native Save beside its destination so XLinks remain
relative. Ordinary Save and the native Save Copy command are unchanged.

## Croft PLM controls — December 14, 2026

Register only the preferences and optional entry points at startup.
Keep the engine and FreeCAD adapter lazy. The ribbon and component
menus call `plm_ui` and `plm_controller`. The `plm_work` module binds
saved working paths to exact revisions per profile and workspace.
Preserve the normal Save path, immutable releases and independent
checkout directories. See [workflow and recovery](CROFT_PLM.md).

## Croft PLM database and revision engine — December 14, 2026

Keep the standalone `croft_plm` package independent of FreeCAD and Qt.
Use `freecad_plus.plm.prepare` to inspect saved schema 11 archives and
`Catalog.check_in` to publish the selected change set. Keep optional
collections out of physical references and never open a vault object as
a working file. See [the API and storage rules](CROFT_PLM.md) and
[the installed verification](evidence/croft-plm-engine/README.md).

## Part numbers and component columns — December 14, 2026

Use `part_identity.number`, `part_identity.name`, and
`part_identity.auto_number` with the definition. Use `renumber` or
`hierarchy.rename_definition` for undoable edits. Keep the hidden
auto-number stable for placements and recovery copies. Renew it for
independent copies. Use `TestPartIdentity` with an isolated profile.
[Installed screenshots and verification](evidence/part-identity-20261214/README.md).

## Design Layers — December 14, 2026

`layers.py` owns file-local assignments, creation and visibility masks.
`layer_ui.py` owns the dock, History column and Design toolbar actions.
The native coverage is in `TestDesignLayers`. See the
[storage contract](ARCHITECTURE.md#design-layers) and
[approval and verification](evidence/design-layers-20261214/README.md).

## Legacy conversion

Use [legacy_split.convert](PARTS_COLLECTIONS.md#legacy-conversion) with
closed legacy Plus inputs and a new output directory. Submit related
assemblies together to retain one output per shared definition. The
service verifies a relocated copy before publishing the complete set.
Run `TestLegacySplit` with the [phase 8 test setup](evidence/parts-collections-phase8/README.md).

## Independent file operations — December 14, 2026

Use [the phase 7 services](PARTS_COLLECTIONS.md#independent-file-operations)
for explicit split creation, opening by verified collection route, independent
or recovery copies, and relinking. Build `Gui/Application.cpp` with the phase 4
Save integration. Delayed cleanup must retain a reopened owner even when
its path, UUID and native name are unchanged. [Checks](evidence/parts-collections-phase7/README.md).

The Parts panel uses `collection_panel.Files` to cache folder indexes per
view. It rechecks paths and identities before editing. `MDIView` accepts
a temporary collection owner for the explicit external edit. Keep the native
dependency graph limited to physical links. See [the installed workflow](PARTS_COLLECTIONS.md#using-independent-files-and-collections)
and [validation](evidence/parts-collections-phase9/README.md).

## Collection membership — December 14, 2026

Use `collection_store.create/read/save_members/resolve` for independent
collection files. Use `collection_links.attached/set_attachments` for a
split owner's ordered groups. Preserve offline reference records and
compare successful `Member.binding` values across groups. Ordinary New
remains schema 10. [Implementation checks](evidence/parts-collections-phase5/README.md).

## Single-tab editing — December 14, 2026

Build the native Save dispatch and install `single_tab.py` together.
The explicit component Edit path controls Save for split documents.
Native transaction groups keep the active assembly's history in order.
Refresh cross-file geometry after group completion and on restore.
Run [TestSingleTabStorage](evidence/parts-collections-phase4/README.md)
with a fresh GUI profile and synthetic files.

## Independent native storage — December 13, 2026

`document.new_document(name, split=True)` and
`file_actions.create_linked_file(host, path, owner=definition)` create
schema 11 documents. `split_storage.py` maps native identities and checks
live and serialized physical dependencies. `external.py` keeps the existing
graph preflight. The ordinary New command remains schema 10.
[Native verification](evidence/parts-collections-phase3/README.md).

## Parts and collections contract — December 13, 2026

`freecad_plus/file_contract.py` defines source-only checks for split part
metadata and a UTF-8 collection format. Run `TestFileContract.py` directly
from source. No imports from the live app or changes to native persistence.
See [the contract and compatibility rules](PARTS_COLLECTIONS.md).

## Image Trace curve fitting — December 13, 2026

The second fitter merges line and arc runs across the loop seam and uses
constrained least squares to match tangents at smooth joins. It recognizes
closed circles and ellipses. A periodic cubic B-spline is eligible only for a
smooth, fragmented loop where its poles use fewer parameters. DXF keeps
closed polylines with arc bulges. A single closed native edge can drive
Extrude even when component selection unwraps the wire. Unversioned profiles
retain the original fitter on recompute until an explicit Image Trace edit.
[Comparison and validation](evidence/trace-fit-20261213/README.md).

## Image Trace — December 13, 2026

`image_trace` stores the reference link or an included raster and plane.
`trace_geometry` loads OpenCV and NumPy on demand, extracts subpixel
contours, fits lines and circular arcs and validates nested wires as faces.
DXF uses the same paths, fitted bulges and physical scale. Extrude and
Revolve accept the whole wire profile. Explicit edits reconcile dependent
New bodies through the existing Extrude output planner.
[Workflow evidence](evidence/image-trace-20261213/README.md).

## Editable text and multi-body Extrude — December 13, 2026

`text_profile` stores a plane or face link and editable lettering parameters.
`text_task` and Reference Image share `task_panel.placement`. In New mode
`extrude_outputs` distributes validated Extrude solids to separate native
Bodies, with one recipe and one History row. Explicit edits reconcile output
counts transactionally. Recompute never creates or deletes Bodies.
[Approval and validation](evidence/text-profile-20261213/README.md).

## Fixed to parent (Ground) — December 10, 2026

`fixed_parent` supplies the one-click Assembly button and direct-parent lock;
`fixed_parent_feature` persists captured native Fixed connectors without presolve.
The approved toolbar placement and no-editor collector entry retain other joints.
[Approval, native checks and delivery](evidence/fixed-parent-20261210/README.md).

## Assembly constraint crash and type audit — December 10, 2026

`task_selection.py` retains borrowed Inventor buffer memory during complex input
highlighting. `AssemblyObject.cpp` rejects singular Plus gear/belt inputs before
the native solver. `TestAssemblyConstraintTypes` covers all 13 joint lifecycles.
[Cause, validation and delivery](evidence/assembly-constraints-20261210/README.md).

## Saved-model backup cleanup — December 10, 2026

`backup_cleanup.py` observes native successful saves and committed tab/app closes.
Clean saved models lose their own FCBak files; failed saves, cancelled closes and
discarded edits retain backups. Four Python payloads installed; 17 source and
17 installed native checks pass. Restart Plus. [Delivery](evidence/backup-cleanup-20261210/README.md).

## Parts deletion repair — December 8, 2026

Approved Parts Delete confirmation uses `part_delete_ui` and `part_delete` to
remove the definition, owned geometry and reviewed local instances atomically.
The keyboard route no longer strands broken links or disables Components.
[Approval, source/runtime checks and delivery](evidence/part-delete-20261208/README.md).

## Coordinate display and split-import cleanup — delivered December 7, 2026

Nested editing respects ancestor Bodies Only filtering. Native axis-label images
retain their pixel alpha during contextual fading. Split imports remove the
redundant source compound while preserving child geometry and loose content.
The owner's 56-part document was backed up, cleaned, saved and reopened in the
updated app. [Verification and baseline test limits](evidence/coordinate-import-20261207/README.md).

## Actual 56-solid STEP focus validation — delivered December 7, 2026

The owner's file exposed native cache invalidation truncating the active part's
scene path to its ancestor. Exact node/index retention fixes the resulting fade
bypass. All 56 solids pass fading, active appearance and actual viewport-click
checks in the installed app; both tree selections match each part. Ten focused
regressions pass. Two files installed, 296 protected files unchanged. Restart Plus.
[Real-file verification and native correction](evidence/component-focus-file-20261207/README.md).

## Active-part focus and viewport selection — delivered December 7, 2026

Approved implementation extends view-only 75% fading to isolated assembly edits;
active parts and descendants retain authored appearance. Geometry clicks highlight
the owning part and exact instance in Parts/Assembly without changing active
context or native geometry selection. Native mouse-click and pixel checks pass;
122 targeted installed checks pass, including STEP/assembly regressions. Five
files installed, 293 protected files unchanged. Restart Plus.
[Delivery, native screenshot and baseline test limitations](evidence/component-focus-20261207/README.md).

## Individual solid organization and child parts delivered — December 7, 2026

Approved Stage 2 now groups, hides, isolates and moves/copies individual solids
while preserving source STEP structure. Only sewing skips solids. The separately
approved **Make each solid its own part** option adds child parts beneath the
source part and retains the original compound as hidden source geometry.
123 source and 123 installed checks pass. The owner's 56-solid file passes both
workflows, color/placement preservation and save/reopen without changing the file.
Six scripts are installed; 302 other runtime files are preserved. Restart Plus.
[Approval, direct installed screenshots and verification](evidence/step-solid-groups-20261207/README.md).

## STEP review stages and idle cursor corrected — December 7, 2026

The import review now exposes all three approved stages, topology counts and
solid-only guidance. Import and review surfaces applies once and opens Groups
for the imported source part. Native Import's false busy cursor is corrected;
the reported file reproduced an idle, responsive review rather than a hang.
111 source and 111 installed checks pass, including menu-to-grouping-to-solid
creation. Two scripts are installed; 306 other runtime files are preserved.
Restart the existing app. Solid compounds remain intact; sewing is for loose
surfaces. [Diagnosis, screenshots and verification](evidence/step-handoff-20261207/README.md).

## STEP entry-point routing repaired — December 7, 2026

File Import's STEP with colors, plain Part imports, Open, direct reader aliases
and compressed STEP now enter the existing Plus review before native options.
Recent-file/drop routes share the same dispatcher. An ordinary/no-document target
in Plus mode gets a new reviewed Plus document; existing Plus targets retain their
active-component destination. Native menu transaction guards no longer defer Apply.
106 source and 106 installed checks pass; actual Import/Open/recent/drop captures
verify review, Apply and organizer availability. Five script copies are installed;
restart the existing app. Native libraries and 303 other runtime files are preserved.
[Route audit, verification and installed scope](evidence/step-routing-20261207/README.md).
This supersedes the prior legacy-command routing qualification below for bundled
STEP entry points; other formats and additional STEP source graphs remain separate.

## Aligned-edge automatic grouping — December 7, 2026

The existing Find groups action now preserves native shell membership and groups
loose faces through mutually unique aligned boundaries verified by native sewing.
Point/tangent contact is insufficient; overlapping surfaces and competing edge
mates remain review cases. The bearing/wheel fixture preserves two known shells
or separates ambiguous loose contact faces. All proposals remain unconfirmed.
96 source and 96 installed checks pass; the two-file update is installed with
302 unrelated runtime files preserved. Restart the existing app to load it.
[Algorithm, limits and native verification](evidence/step-auto-group-20261207/README.md).
This supersedes the initial minimum-edge-distance grouping heuristic below.

## Three-tier STEP workflow installed — December 7, 2026

Owner approved the expanded screens and implementation. STEP intake now retains
source products, hierarchy and shared instances without making ordinary surface
leaves into separate parts. Surface groups provide expand/collapse, visibility,
isolation, adjacent-edge search, move/copy and confirmed membership. A separate
Sew / Solid tier previews and creates independent native results per group.
History editing returns to the organizer/result task. Grouping is within the
active source part; it does not reorganize assembly definitions.

86 source and 86 installed checks pass. A real STEP workflow saved twelve groups
and eight solids, then reopened independently after removing the STEP source.
The Part tolerance binding and nine scripts are installed; restart the existing
app to load them. [Screens, usage, verification and boundaries](evidence/step-workflow-20261207/README.md).
This delivery supersedes the proposal-only status below.

## STEP structure and body recovery — historical proposal December 7, 2026

Owner clarified two tiers: preserve declared STEP assemblies/parts, then organize
loose surfaces into independently reviewable body groups. Preserve known membership;
show inferred groups as suggestions. Solids and assembly parts are separate choices.
[Revised previews and implementation plan](evidence/step-organization-preview-20261207/README.md).
Preview/docs only; the installed import fix below remains unchanged. The current
default normalization can still create a part per surface; that limitation is
explicitly addressed by the proposed next increment.

## STEP import and History recovery — December 7, 2026

Implemented and installed staged STEP/STP, IGES and BREP import with review,
Plus ownership mapping, transactional commit and read-only History recovery.
63 source and 63 installed checks pass, plus independent saved STEP reopening.
Ten script copies were delivered; 291 unrelated runtime files were preserved.
Restart Plus to load the update. [Evidence and remaining boundaries](evidence/import-fix-20261207/README.md).
The [Sew surfaces / Solid body utility](evidence/sew-surfaces-preview-20261207/README.md)
has direct Qt previews only; its production implementation remains pending review.

## Guided Loft implementation — December 7, 2026

Loft now has optional sketch/3D Curve guides in the common task panel. The bounded
rational Coons network preserves curve boundaries without automatic fitting;
empty guide selections retain the original solver. Guide links are associative
and retain their slots after deletion. Positional continuity is supported;
tangent matching, holes, point ends and Closed/Ruled guided modes are excluded.
[Delivery, tests, direct screenshots and limits](evidence/loft-guides-implementation-20261207/README.md).
This implementation supersedes the earlier guide deferrals and feasibility-only status below.

## Unified 3D Curve and first-object numbering — December 7, 2026

Owner-approved 3D Curve uses top method radios for Through Points, From Two
Sketches, and Sketch + Depth, with Straight/Smooth output and shared task controls.
The installed feature supports linked sources, quantities/formulas, editing,
Undo and persistence. New default sketches and 3D curves begin at 001; other
types and existing names are unchanged. 27 focused installed checks pass.
[Scope, input limits, native evidence, installation and screenshots](evidence/curve3d-implementation-20261207/README.md).

## Shared panel keyboard controls — December 7, 2026

`task_panel.controls.CompletionButtons` now owns scoped Tab/Shift+Tab navigation
and Enter/keypad Enter through each panel's existing Done handler. Native formula
validation, popup choice, multiline editing and unrelated-window shortcuts remain
in their owning controls. Installed; 47 final source and 47 installed checks pass.
[Scope, preservation and native evidence](evidence/task-panel-keyboard-20261207/README.md).

## Guided Loft preview and feasibility — December 7, 2026

Native UI proposal and isolated Gordon-surface capability tests are recorded in
[the guided Loft assessment](evidence/loft-guides-preview-20261207/README.md).
Valid sheet/solid/Boolean examples establish feasibility, with automatic-fitting
accuracy still requiring enforcement. No installed feature or production backend
changed; implementation and associative persistence remain pending review.

## Loft profile/curve workflow — December 6, 2026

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


The owner approved the two-listbox [native-widget preview](evidence/loft-profiles-preview-20261206/README.md).
`freecad_plus/loft_panel.py` adapts the shared panel to ordered profile rows and
per-profile curve checkboxes. `loft_profiles.py` validates grouped contours and
stores native linked curve references; `loft.py` feeds those wires into its existing
solid/sheet solvers. Legacy whole-profile recipes retain their interpretation.
Guide curves remain deferred. [Implementation and installation evidence](evidence/loft-profiles-20261206/README.md).

## Sketch operation header — December 6, 2026

Owner requested an operation title plus Done (formerly Cancel) for sketch tools
without full workflows, and Exit Sketch only when no operation is active.
The owner approved the [native-widget preview](evidence/sketch-operation-header-20261206/README.md).
Native handler titles, Done, idle-only Exit Sketch and embedded full-workflow
lifecycle registration are implemented and installed. Existing calculations,
rendering and Escape semantics are unchanged. Ten candidate and ten installed
checks pass, including 25 simple-tool cases and partial-drawing Escape parity.
Restart Plus to load the update; the running owner session is preserved.
[Implementation evidence and installed captures](evidence/sketch-operation-header-20261206/implementation.md).

## Handle audit — December 6, 2026

Owner-requested audit of modified-operation handles found dress-up direction and
curved-edge placement errors, missing Chamfer secondary/taper-angle Extrude
controls, missing all-edge dress-up handles, reversed angular/sketch-pattern
arrow signs, and an earlier Shell conversion's missing thickness handle.
The owner subsequently authorized all audit corrections. Face-aware dress-up
placement, independent Chamfer and taper controls, Shell thickness, signed arrow
visuals, on-top picking and camera sizing are implemented and installed. Existing
calculations and BRep preview rendering are preserved. Eight installed files
match source; 24 evaluator/support modules and the executable/launcher/shortcut
remain unchanged. [Correction checks and installed screenshots](evidence/handle-fixes-20261206/README.md).
Restart Plus to load the update. The original [audit and unchanged stock FreeCAD comparison](evidence/handle-audit-20261206/README.md) remain historical evidence.

## Construction and sketch shared panels — December 6, 2026

Plane creation/editing, Sketch placement, Projection, Intersection and Sketch
Linear/Circular Patterns are migrated and installed. Shared `task_panel.session`
composition supplies controls, lifecycle, caching, persistent inputs and native
handles; the existing placement, external-geometry and pattern services still
calculate and save results. No sibling workflow or C++ changes. Ten installed
files match source; 41 calculation/support/unselected files remain unchanged.
144 scoped source checks, eight final source checks and 17 installed checks pass.
The broad legacy suite has documented pre-existing/obsolete UI exceptions; this
is not a claim that all legacy tests pass. [Evidence and direct native screenshots](evidence/construction-panels-20261206/README.md).
Restart Plus to load the update; the owner session and launcher were preserved.

## Secondary modeling shared-panel migration — December 6, 2026

The owner selected Fillet/Chamfer, Thicken, Boolean, Trim & Slice, Mirror and
Pattern (linear, polar and multi-transform). Narrow adapters reuse the shared
library; existing evaluators, saved recipes and geometry code remain unchanged.
Trim and transform forms use `task_panel/standalone.py`, with save and reset
separated under the shared lifecycle. Modification previews now use **fuchsia**
per the owner's correction; Mirror/Pattern copies remain purple.
Installed and checked: 171 checks pass, 17 installed file hashes match, and 33
calculation/support/unselected-workflow files remain unchanged. Construction and
sketch migration was held at that stage and later explicitly authorized above. Save work and restart Plus to load
the installed modules. The pre-existing main-tool visibility warning is documented.
[Scope, validation and delivery record](evidence/secondary-panels-20261206/README.md).

## Main modeling shared-panel migration — December 6, 2026

Owner selected Revolve, Loft, Sweep/Pipe and Helix and explicitly waived approvals
for this migration batch. These four panels use the applicable shared library.
Pipe commands continue to enter Sweep. Secondary tools remain unchanged.
Calculations, persistence and reference semantics retain their original backends.
`task_panel/modeling.py` owns the common plumbing previously in Extrude's adapter;
narrow operation adapters retain their fields and selection rules.
[Implementation and delivery evidence](evidence/main-modeling-panels-20261206/README.md).

## Collinear fillet profiles — December 6, 2026

`fillet_continuation` detects planar straight stepped ridges; `dressup` persists
the new recipe while retaining legacy native evaluation. `dressup_task` keeps
input highlights independent of solver success. Installed checks and preservation
evidence: [fillet continuation](evidence/fillet-continuation-20261206/README.md).

# FreeCAD Plus: Programming Summary

## Extrude shared-panel migration — December 6, 2026

Extrude now opts into the shared task-panel library through `extrude_panel`.
Bottom Done/Apply/Cancel, section errors, geometry collectors, formula controls,
cached native previews and real dimension draggers share the library contracts.
The extrusion evaluator/save path and all other workflow implementations remain
unchanged. Owner suspended preview-first for this migration only and explicitly
requested implementation, testing and installation. See [delivery and preservation
checks](evidence/extrude-panel-20261206/README.md). Restart Plus to load the installed Python modules.

## Shared task-panel library — December 6, 2026

`freecad_plus/task_panel` supplies opt-in lifecycle, reference collectors, preview
policy/cache, temporary-state ownership, dimension-handle contracts and Qt
composition of existing controls. No existing operation is migrated or changed
by importing it. [Architecture, adapters and migration plan](SHARED_TASK_PANEL.md).
New Plus conversions must adopt all applicable shared components immediately;
existing operations migrate one at a time. Status: [roadmap](DEVELOPMENT_ROADMAP.md#shared-task-panel-library--december-6-2026).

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

## Measurement selection inside feature tasks — December 2, 2026

`measurement_task` intercepts dimension-utility viewer picks before parent Coin
callbacks; `panel` routes History picks to that utility. `Part::MeasureClient`
registers origin geometry for native distance/angle calculation. See
[diagnosis and installed verification](evidence/measurement-selection-20261202/README.md).

## Tapered Extrude reference ends — December 2, 2026

`extrusion.tapered_reference_end` derives the live distance to a parallel stopping
plane while retaining saved face/shape references; `check_taper_end_coverage`
validates the actual tapered cap. This resolves the owner's XY-plane rejection.
See [native checks and delivery](evidence/taper-reference-ends-20261202/README.md).

## Extrude taper reversal — December 2, 2026

`extrude_task.ExtrudeTask.reverse_taper` reverses each signed taper independently,
retaining formulas, units and dependencies. Native checks cover editing, saved
reopening, Undo and Cancel. See [delivery and investigation evidence](evidence/taper-reversal-20261202/README.md).

## Saved feature editing visibility — November 29, 2026

Features remember the scene chosen during creation or the last accepted edit.
Reopening restores it independently of geometry inputs; Cancel and exit restore
the normal document view. Context survives file reopening and copied parts rebase
its identities. Legacy features learn their context on the next accepted edit.
See [implementation and installed checks](evidence/feature-visibility-20261129/README.md).

## Native variable names installed — November 29, 2026

Properties rows, property/formula-icon tooltips and native autocomplete now use
public variable names. Properties retain `[Variable]`; completion inserts the same
canonical paths. Native identities, ordinary names and Classic presentation remain
intact. Renames/Undo, editing, document context and persistence are verified. See
[implementation, installed checks and screenshots](evidence/variable-surfaces-20261129/README.md).

## External projection groups installed — November 29, 2026

The approved Plus task collects native source curves with Done/Apply/Cancel.
Projection relationships have a viewport icon, Constraints row and condensed
Elements group. Editing retains source identities; Elements Delete removes the
projection while relationship Delete releases editable curves. Existing authored
constraints are retained and orphaning dependencies are guarded. See the
[implementation, native captures and verification](evidence/projection-groups-20261129/README.md).

## Versioned file opening installed — November 29, 2026

Document UUIDs are scoped by owning file/document. Open/recovery reject duplicate
filenames, not independently opened revisions. Native path/target-UUID validation
and imported part-name checks remain. Context and copy metadata disambiguate
matching UUIDs. See the [verification record](evidence/versioned-files-20261129/README.md).

## Document tabs and Start navigation installed — November 29, 2026

Native tab wheel switching is disabled; the persistent plus creates independent
Start tabs. Start actions replace their source tab and Open File comes first.
Scoped ModuleIO success notifications preserve cancellation and existing unsaved
documents. Start timers cancel with their view. See the
[native workflow and regression evidence](evidence/start-tabs-20261129/README.md).

## Constraint variable markers installed — November 29, 2026

TaskSketcherConstraints resolves shared variable aliases and shows `[Variable]` with
native driving/driven icons. Public rename preserves solver identities. See the
[implementation and 47 installed checks](evidence/constraint-variables-20261129/README.md).

## Copy part ownership correction — November 29, 2026

Extrude/Revolve saved-input evaluation uses `planes.canonical(..., stored=True)`;
interactive picks retain admission checks. `part_copy_ui` shows the source name.
See [diagnosis, approved dialog and validation](evidence/part-copy-fix-20261129/README.md).

## Pattern projections and measured pattern inputs — November 29, 2026

Persistent sketch element recovery lives in `SketchObject::getElementName`.
Same-sketch pattern measurements use `reference_dimensions`, `quantity_links`,
`sketch_pattern_linked` and the native phased solver. See
[diagnosis, tests and installation](evidence/pattern-projections-20261129/README.md).

## Variable dimension labels installed — November 29, 2026

Sketch dimension leaders display the user variable name while preserving native
constraint identities and expression links. Existing variables open with their
section expanded; new/unbound dimensions remain collapsed. Named constraint paths
are recognized when reopening. All 63 staged and 63 installed checks pass, including
rename, Undo/Redo, save/reopen, formulas and reference variables. Four payload hashes
match and settings/shortcut are preserved. Restart required. See
[implementation and native screenshots](evidence/variable-labels-20261129/README.md).

## Named dimension formula acceptance fixed — November 29, 2026

The valid sketch formula `1.4 mm * 0.7` now saves as the named variable
`between_tines` with value 0.98 mm. Unit detection no longer mistakes scalar
arithmetic for a unit suffix. Exact native acceptance, Cancel, save/reopen and
ordinary/reference-variable regressions pass: 62 staged and 62 installed checks.
Two Python payloads match build/staged/installed; settings and shortcut unchanged.
Restart required. See [diagnosis and evidence](evidence/dimension-formula-fix-20261129/README.md).

## Reference dimension variables installed — November 29, 2026

Reference dimensions can publish live measured variables through the approved
collapsed variable section. Their values stay read-only and can drive independent
geometry within the same sketch, later sketches and downstream features. Native
phased solving orders measurements and consumers; feedback cycles are rejected.
All 100 installed checks passed, including normal variables/formulas, linked
patterns, sketch error timing, deferred recomputation, rename, Undo/Redo and
save/reopen. Twelve installed files match build/staged hashes. Owner settings and
the verified desktop shortcut are unchanged; restart required.
See [implementation and native evidence](evidence/reference-variables-20261129/README.md).

## Sketch visibility and pattern deletion installed — November 29, 2026

The approved History eye stays on while editing a sketch and native visibility
restores on exit. Elements Delete removes a complete pattern; deleting the
viewport/Constraints relationship releases its curves and lists them individually.
Linked, legacy and free-copy patterns retain original input constraints, stable
identities and Undo/Redo. All 58 staged and installed checks passed. Nine payload
hashes match; owner settings and shortcut are preserved. Restart required.
See [native validation and screenshots](evidence/sketch-pattern-delete-20261129/README.md).

## Plain dimension leaders and compact variable section installed — November 29, 2026

Sketch formula leaders now show ordinary dimension values/colors without the
formula suffix. The approved "Set value as a variable" section starts collapsed,
resizes on toggle and retains entered names/notes. Formula behavior and precision
remain intact. All 60 staged and installed checks pass, with final native captures.
Four payload hashes match build/staged/installed and owner settings/shortcut are
preserved. Restart required. See [evidence](evidence/dimension-display-20261129/README.md).

## Mesh History edit lock fixed — November 29, 2026

Double-clicking an imported mesh no longer starts an invisible native editor.
History explains that the mesh has no feature editor; Plus-generated meshes
retain their saved settings task. All 13 staged and installed checks pass.
The two Python payload hashes match source/build/staged/installed, and owner
settings and shortcut are preserved. Restart FreeCAD Plus for this update.
See [diagnosis and delivery evidence](evidence/mesh-history-edit-20261129/README.md).

## Dimension error timing installed — November 29, 2026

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

## Deferred sketch dependencies installed — November 29, 2026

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

## Assembly visibility installed — November 28, 2026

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

## Naming-only Copy part installed — November 28, 2026

The owner-approved Parts context-menu entry is implemented with only a name field
and Cancel/Create copy. It creates an independent editable part in the host file,
selects it in Parts, and preserves active Edit context, camera and existing assembly
instances. Required definitions, native history, materials and supported Plus
quantity metadata are copied independently. See `part_copy`, `part_copy_ui` and
the shared `file_actions.copy_parts` service.

All 27 focused staged and installed checks pass, including the actual menu/dialog.
Fresh-process checks pass for variables, Boolean, patterns and native dependencies.
Seven payload hashes match; owner settings/shortcut are unchanged. Restart FreeCAD
Plus for the Python module update. Four expanded clipboard failures reproduce on
the unchanged installed baseline and remain separate backlog. See
[direct screenshots and evidence](evidence/part-copy-20261128/README.md).
Assembly root visibility is now delivered; see the entry above.

## Combined Boolean installed — November 28, 2026

The owner-authorized Union / Intersection / Subtract workflow is implemented and
installed as one Boolean entry. One target and multiple tools feed an editable
recipe with Keep tool bodies, separate disconnected output bodies, native solid
geometry, result/input previews, Refine and precision-preserving fuzzy tolerance.
Existing native features retain their editors; non-solid Part selections retain
native tools. Section is recorded as a deferred modeling/curve feature, with its
existing behavior preserved. Assembly visibility and Copy Part remain pending.

All 45 focused installed checks pass, together with actual panel/ribbon and
fresh-process Boolean, multi-output, legacy graph and Section recompute checks.
All 13 payload hashes match source/build/staged/installed; settings and shortcuts
are unchanged. Restart FreeCAD Plus to load the native update. See
[direct screenshots and delivery evidence](evidence/boolean-20261128/README.md).
This scoped delivery does not resolve the existing full application test backlog.

## Combined Fillet & Chamfer installed — November 28, 2026

The approved combined task is implemented and installed: Fillet/Chamfer radio
buttons, one-solid edge/face collector, explicit all-edge selection, constant
radius and all three chamfer modes. Defaults follow Settings decimals while
retaining extra entered precision, units and formulas through save/edit/reopen.
Operation switching retains feature identity. All 57 focused staged and 17
installed checks pass, including original native kernel tests; the actual ribbon
and fresh-process precision/recompute/Cancel checks pass. Nine installed hashes
match; owner settings and shortcuts are unchanged. Restart FreeCAD to load the
native routing update. See [screenshots and evidence](evidence/fillet-chamfer-20261128/README.md).
Two unrelated pattern-editor errors reproduce on the unchanged baseline and
remain in the full regression backlog. Boolean and Copy Part previews remain pending.

## Combined Helix and preferred decimal display installed — November 28, 2026

The approved Helix workflow is implemented and installed: Solid/Sheet,
New/Add/Subtract, four native parameter modes, axes, handedness, reverse and shared
preview/edit lifecycle. Dimension defaults follow Settings decimal places while
retaining additional entered precision through save/edit/reopen and recompute.
All 77 focused staged checks and 16 installed Helix checks pass. The actual ribbon
button and fresh-process precision/recompute/Cancel checks pass; 13 payload hashes
match and owner settings/shortcuts remain unchanged. Restart FreeCAD to load the
new native modules. See [direct screenshots and evidence](evidence/helix-20261128/README.md).
Four failures from expanded test discovery reproduce on the unchanged baseline
and remain in the existing regression backlog. Other modeling previews remain
outside this Helix implementation.

## Pattern colors and separate-copy placements installed — November 28, 2026

Linear, Polar, Mirror and Multi-transform preserve source body/face appearance.
Merged results retain refined geometry; edited results keep authored materials
and new faces/copies inherit source materials. Separate solid copies retain their
translation/rotation. All 58 focused installed checks and independent reopen/Cancel
verification pass. See [installed screenshot and evidence](evidence/pattern-appearance-20261128/README.md).
Owner limited this completion to pattern work; the full regression findings below
remain a separate recorded backlog.

## Full Plus regression audit — November 28, 2026

All 95 current Plus test modules were attempted: 1,127 cases, with 1,005 passes,
70 assertion failures, 46 errors, five timeouts and one fixture-dependent skip
in the first pass. The 43 fresh-process verifiers produced 29 passes, four
failures and ten blocked checks whose prerequisite fixtures were not saved.
The suite is not clean. Isolated follow-up outcomes and traces are recorded in
the [audit report](evidence/full-regression-20261128/README.md).

The preview-focus fixture now exercises the visible expression editor; all 34
Extrude checks pass with that correction. Legacy toolbar datum expectations have
a bounded timeout and remain explicit failures. Installed Python files match
source. Concurrent Sweep and clone updates mean this audit spans the recorded
runtime revisions, rather than one immutable build.

## Cloned pattern union seams fixed — November 28, 2026

Cloning now preserves analytic planes and cylinders through rigid placements,
allowing merged patterns to refine coplanar seams correctly. All 37 focused
installed checks pass. The reported model remains one valid solid, with its
redundant seams removed and object identities preserved; a corrected local copy
is available and the original is unchanged. Existing cached clones need a
recompute. See [delivery evidence](evidence/pattern-union-20261128/README.md).
The separate full regression audit above is complete and is not clean.

## Combined Sweep installed — November 28, 2026

The approved combined Sweep workflow is implemented and installed: Solid/Sheet,
New/Add/Subtract, Constant/Multisection sections, separate path collectors and native
orientation/corner options. Sheet is uncapped and New-only. Native Pipe features
retain their editors. All 58 installed checks pass, including source edits, Undo,
save/reopen, Body-edge paths, downstream faces and native command routing. Fresh
process editing and the actual ribbon button pass. Ten installed payload hashes,
owner settings and shortcut preservation are verified. See
[approval, screenshots and delivery evidence](evidence/sweep-20261128/README.md).

## Variable renames by immutable identity — installed November 28, 2026

Renaming refreshes open task, sketch, variable-grid and Properties formulas without
changing stored references or calculated values. Native Properties also displays
current names outside editing. Canonical source expressions use immutable property
paths; UUIDs survive name reuse, swaps, save/reopen and Undo/Redo. Conflicting edits
remain guarded. All 79 installed checks pass; 11 payload hashes and unchanged owner
settings/shortcut are verified. See
[delivery evidence](evidence/variable-identity-20261128/README.md).

## One expression field — installed November 28, 2026

Dimensions, including sketch datums and Properties, now use one expression field.
fx only expands/collapses; numerical formulas and entered units survive save/reopen.
Bare values use the field's current units. All 73 installed checks pass; 17 payload
hashes and owner settings/shortcut preservation are verified. See
[delivery and native screenshots](evidence/single-expression-20261128/README.md).

## Trim & Slice — installed November 28, 2026

Trim Body is now Trim & Slice, with top Keep one side / Keep both sides choices.
Both mode creates two linked, separately named bodies; either result edits the
shared operation. Legacy one-side trims, quantities, appearance and Undo remain.
All 20 installed checks, fresh-process editing and actual ribbon entry pass;
eight payload hashes and owner settings/shortcut preservation are verified.
See [delivery and screenshots](evidence/trim-slice-20261128/README.md).

## Preview focus fixed — November 28, 2026

Background dimension-editor setup and delayed native watcher updates now preserve
active numeric drafts. Genuine blur, manual preview, formulas and Cancel are verified.
The previously failing preview-focus test passes. See
[diagnosis and installed verification](evidence/preview-focus-20261128/README.md).

## Shared dimension formulas — installed November 28, 2026

The approved inline formula editor and variable autocomplete now cover model
length/angle task fields, native-backed dialogs and Properties. Properties retains
Enter/Escape and Undo; native expressions and parametric recipes preserve variables,
units and save/reopen. All 66 final installed checks pass, with 17 payload hashes
and protected settings/shortcut verified. See
[implementation evidence and screenshots](evidence/dimension-formulas-20261128/README.md).

## External modeling import fixtures repaired — November 28, 2026

Extrude, Revolve and Loft external-source fixtures now use distinct component names,
so they exercise ownership and recomputation instead of failing import preflight.
All three repaired tests and fresh-process persistence verification pass. Application
collision validation remains unchanged. See [verification](evidence/import-fixtures-20261128/README.md).

## Variable workflow — installed November 28, 2026

The approved editable variable task/popup, stable variable identities and inline
sketch formulas are installed. The constraint-name field is removed. Renames retain
native references; new variable edits share the parent operation's Undo/Cancel.
Entered units, precise existing values, default truncation and caret completion are
verified. All 51 staged and 51 installed checks pass; 22 payload hashes and owner
settings/shortcut preservation are verified. See
[variable workflow evidence](evidence/variable-workflow-20261128/README.md).

## Measurement workflow — installed November 28, 2026

Measure now supports saved display units, Done/Apply/Cancel, component History and
virtual grouping. Dimension fields have viewer-driven measurement and VarSet actions;
native expressions and recipe adapters preserve explicit links. Pending measurements
commit with their parent operation. Schema 10 retains legacy readability. All 41
distinct installed checks pass across the feature suite and isolated viewport cases;
the long GUI suite's order-sensitive hit tests are documented. See
[measurement delivery evidence](evidence/measurement-workflow-20261128/README.md).

## Feature result names — installed November 28, 2026

Component History workflows now expose editable names in Preview, including native
feature tasks and immediate operation review. Existing default names are preserved;
meshes default to `<Part_Name>_Mesh001`. Multi-output fields, edit/Cancel and atomic
Undo are verified. All 58 executed installed checks pass. This delivery also installs
the previously committed unit-persistence payload. See
[naming evidence and screenshot](evidence/result-names-20261128/README.md).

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

## Body-pattern inch entry — fixed November 28, 2026

Linear, Mirror, Polar origin and Multi-transform length fields now accept explicit
units and preserve their display on reopening. Ten installed checks pass. See
[repair evidence](evidence/body-pattern-units-20261128/README.md).

## Linked sketch patterns — installed November 28, 2026

The approved linked sketch pattern workflow is implemented and installed. Advanced
options and Make independent are side by side. New patterns generate exact copies
of solved source geometry without per-copy constraints or independent solver
unknowns; legacy mode remains in Advanced and existing files retain their behavior.

All 35 final staged and 35 installed checks pass, plus the earlier 60-check
geometry/legacy regression run. Seven source/build/app payload hashes match; owner
settings and desktop shortcut are preserved. See
[delivery evidence](evidence/linked-sketch-pattern-delivery-20261128/README.md).

## Approved mesh defaults and saved active part — installed November 27, 2026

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

## Approved workflow batch — installed November 27, 2026

The owner's “Implement all” approved all seven fresh previews. All native Mirror,
Linear Pattern, Polar/Circular Pattern and Multi-transform buttons now open the new
whole-shape task directly. Unified linked sketch intersections, component-owned Mesh
from Shape, Trim Body, clone appearance inheritance, top document tabs and temporary
fundamental-plane visibility are implemented and installed.

The exact staged runtime passed 36 checks; all 20 focused batch checks passed after
scope corrections and in the installed application. The final native Sketcher scope
update passed all eight native checks in both runtimes. All 39 payload hashes match;
owner settings, documents and shortcut are preserved. Standard/Mefisto mesh engines
passed; the existing native Netgen failure is handled atomically. Successful Gmsh
execution remains unverified. See [delivery evidence](evidence/approved-workflows-20261127/README.md).
Saved active-part restoration is delivered in the mesh/defaults batch above.

## Part opening/activation camera correction — installed November 27, 2026

Native fits now share the navigation animator, use a single exact camera target,
and exclude screen-sized origin graphics from fitting. Explicit restoration and
projection changes cancel stale animations; Plus archives retain saved cameras.
All 33 focused installed checks pass, including 10 new camera regressions. Five
broader legacy failures match the unchanged baseline. Owner settings/shortcut are
preserved. See [evidence](evidence/camera-transitions-20261127/README.md).

## History operation display — installed November 27, 2026

History modeling glyphs use yellow for New/Add and red for Subtract. Display-only
operation suffixes retain saved names and object/reference identities. Supported
Plus operation settings and explicit native predecessor/output contracts drive
classification, with unknown features left unchanged. Icon copies are cached;
source/toolbar icons are untouched. All 20 source and 20 installed checks pass,
including real feature edit/Undo, save/reopen, selection and visibility behavior.
Three installed payloads match. See [evidence](evidence/history-operations-20261127/README.md).

## Assembly visibility and selection fixes — installed November 27, 2026

Inline child eyes preserve native triangles, indentation, selection and Edit
context. The active assembly stays visible and has no eye. Nested/imported eyes
update the defining parent; condensed groups support atomic mixed-state toggles.
Anchored assembly children no longer show misleading grey text. Clone normalizes
viewport topology picks to whole direct-child sources with exact placements.
Appearance overlays retain preference fills and contrast actual face boundaries,
including holes, without changing stored materials or exposing triangle edges.
All 63 installed regressions pass; 14 payloads match with preserved owner settings
and shortcut. See [delivery evidence](evidence/assembly-selection-20261127/README.md).

## Single-part opening correction — installed November 27, 2026

The opening path no longer forces file-level Edit for one-part files. It activates
the sole local component and populates History, retaining the selected tab. Normal,
recovered and sub-file-window opening share initialization; hidden imports and
explicit live file-level Edit remain unchanged. All 17 focused installed checks
pass; five installed payloads match and owner settings/shortcut are unchanged.
See [delivery evidence](evidence/single-part-open-20261127/README.md).

## Reference image View button — installed November 27, 2026

View > Reference now opens the existing Reference image task. The installed native
button was clicked successfully; Cancel preserves the document and the command is
disabled without an active component. The single Python payload matches the source
and build. See [delivery evidence](evidence/view-image-button-20261127/README.md).

## Reference image task — installed November 27, 2026

Design Tasks > Create Geometry now includes Reference image. Images attach to
fundamental or created planes with offset, or use free XYZ placement. The task
supports fixed preset/picked anchors, scaling/calibration, two-decimal rotations,
transparency, Apply/reset and History edit/hide/delete. Native attachment and
embedded images persist in schema 9. All 45 installed checks pass; ten payloads
match and owner settings/shortcut are unchanged. See
[delivery evidence](evidence/reference-image-20261127/README.md).

## Design toolbar update — installed November 27, 2026

Design has a reduced Home tab and no All Tools. New component is beside Save As
and on Assembly. Modeling includes Part's exact Boolean Tools group, the existing
Plus Appearance task entry and Clone's sheep icon. All 12 installed checks pass;
seven installed files match and settings/shortcut are unchanged. See
[delivery evidence](evidence/design-toolbar-20261127/README.md).

## History Appearance and face selection — installed November 27, 2026

History now offers Appearance on part headers and geometric features. Header
actions preserve prior selection; feature actions target the exact historical
feature. Empty selection stays empty. Highlight overlays now extract only the
selected face, preserving other faces' appearance. Source checks and all 22
installed checks pass, including imported-source Undo and saved materials.
Seven installed files match; settings/shortcut are unchanged. See
[delivery evidence](evidence/history-appearance-20261127/README.md).

## Joined surface extraction — installed November 27, 2026

Extract geometry defaults Join surfaces on. Connected faces produce one valid
shell (or one face); disconnected/overlapping/invalid selections fail atomically.
Unchecked creates independent History features. Version-2 Extract metadata stores
all face references, source-object identities, original face count and join mode;
version-1 Clone and legacy single-face Extract remain supported. Newer Extract
metadata is rejected by older validators rather than interpreted as a single face.
Global-scope native link properties permit component-owned geometry inside Bodies;
existing component ownership/cross-file admission remains enforced. Missing sources
stay visibly invalid until repaired. History editing preserves the first result
identity when splitting and uses one Undo transaction. Native build and 32 source/
32 installed checks pass; see [delivery evidence](evidence/joined-extraction-20261127/README.md).


## Pending workflow delivery — installed November 27, 2026

All six approved groups are implemented: exact-occurrence assembly/isolated editing,
single-local-part default assembly, Symmetry defaults and on-axis Coincident
constraints, responsive equal toolbar tabs, Plus task bottom buttons/reset and
selection-preference face highlights, and contextual surface-selection intents.
Surface adjacency uses shared native edges and OCCT face continuity. Native
face-only collectors declare their domain; mixed collectors retain curve behavior.
Native build passes. Final source checks pass 53/53 plus 2/2; installed checks
pass 89/91, with both viewport misses passing in a fresh 3/3 gesture rerun.
Six legacy isolation-test failures reproduce on the unchanged installed baseline.
All 31 installed files match; settings/shortcut are unchanged and rollback retained.
See [implementation and verification evidence](evidence/pending-workflows-20261127/README.md).

## Assembly instance-view correction — installed November 27, 2026

Condensed groups have no disclosure arrows and stay folded during selection,
double-click and keyboard/bulk expansion. Explicit Expand instances restores the
numbered rows; real assemblies retain normal arrows. Full group menus remain
available while editing a member. Final installed regressions pass 26/26; three
payload hashes match and owner settings/shortcut are unchanged. Restart required.
See [delivery evidence](evidence/instance-views-20261127/README.md).
The separate Edit within assembly/Edit in isolation menu revision was subsequently installed above.

## FreeCAD Plus 2.0.0 branding — installed November 27, 2026

Native title/taskbar metadata, About/splash, CLI and Windows properties now use
FreeCAD Plus 2.0.0, with the Plus logo in remaining product resource aliases and
platform assets. The desktop shortcut is FreeCAD Plus 2.0.0. Native build passes;
32 staged and 32 installed regressions pass, plus final branding/5 navigation
checks. Seven installed binary hashes match; owner settings are unchanged.
See [delivery evidence and package limits](evidence/branding-20261127/README.md).
The separate component edit modes were subsequently approved and installed above.

## Approved Components panel updates — November 27, 2026

All approved navigation, saved active assembly, compact Assembly controls, full
condensed menus and Parts file/copy/recovery workflows are installed. Native source
regressions pass 102/102; final focused/fresh-process checks pass 7/7; 38 installed
cases pass. Seventeen installed hashes match, with rollback copies and unchanged
owner settings/shortcut. Restart required. Delivery evidence is in
[Components validation](evidence/components-20261127/README.md).

## Appearance task and Parts menu — installed November 27, 2026

Parts > Appearance now edits owned bodies, meshes and selected CAD faces through
the approved native task. Body/Face conversion, color, linked transparency fields,
Done/Apply/Cancel, shared source/host Undo and saved materials are implemented.
The Parts menu uses the requested groups. Source regressions pass 43/43; installed
checks pass 11/11, with native colored-Body rendering verified. Eight installed
hashes match; owner settings and shortcut are preserved. Restart required.
See [approval, screenshots and delivery evidence](evidence/appearance-20261127/README.md).
Navigation and saved active assembly were subsequently implemented above.

## Save All and Hidden line — installed November 26, 2026

The common toolbar now orders Save, Save All, Save As; actual saves cover every
open document, hidden imports and nested imports. Native Hidden line now draws CAD
edges/curved silhouettes without face tessellation diagonals, including placement.
Native targets build; 49 staged regressions and 14 installed checks pass, along
with installed render/save exercises. Three payload hashes match; owner settings
and live documents are preserved. Restart required. See
[screenshots, approval and evidence](evidence/save-hidden-20261126/README.md).

## Mesh import ownership — installed November 26, 2026

File and Mesh imports now attach native meshes to the active component's History;
schema-8 validation accepts them. Both native dialogs, nested/external targets,
rollback, Undo and saved reopening pass in the 26/26 installed focused suite.
A separate repaired owner-file copy preserves mesh/sketch bytes and object IDs;
the original remains unchanged. Six payload hashes match. Restart required. See
[evidence and broader-test limitations](evidence/mesh-import-20261126/README.md).

## Placement display and active-component additions — installed November 26, 2026

Placement now follows native draw-style clicks and preserves source colors with a
50% face-transparency floor. Add existing/new target the active component; Parts
offers Add to active component. Outside-assembly destinations prompt to make that
component the active assembly or Cancel. Installed regression passes 66/66, existing
shortcut 10/10, and fresh reopening/edit/Undo checks pass. Five Python files match
installed hashes; owner settings remain unchanged. Native Hidden line triangulation
is a separate known renderer limitation. Restart FreeCAD Plus. See
[evidence](evidence/placement-workflow-20261126/README.md).

## Recent thumbnails and icon outline — installed November 26, 2026

Start reads embedded previews from `.cadprt` and `.CADPRT` through the native
FCStd reader. The app/shortcut/file icon has the approved white outer outline.
Native build, focused 6/6, file/icon regressions 30/30 and existing-shortcut 10/10
pass; all four owner preview bytes and unchanged files/settings are verified.
One owner file contains a blank saved PNG. Nine installed hashes match. Restart
FreeCAD Plus. See [evidence](evidence/thumbnails-outline-20261126/README.md).

## FreeCAD Plus icon B - installed November 25, 2026

The approved lower-right green plus now identifies the application, desktop shortcut
and .cadprt files. Transparent ICO frames cover 16-256 px; original Classic assets
and .FCStd association remain intact. Native build/resources pass, all 27 file
workflow checks pass, focused icon checks pass 3/3 and existing-shortcut checks pass
3/3. Ten installed payload hashes match. Current-user association uses a separate
FreeCADPlus.Document ProgID with a rollback snapshot. Restart the app to see its
updated window icon. See [evidence](evidence/plus-icon-20261125/README.md).


## Clone and Extract geometry - installed November 25, 2026

Modeling > Other now offers Clone and Extract geometry. Whole objects from direct
children become parent-owned associative dumb geometry; selected parent-owned faces
become extracted surfaces. History uses the same edit form. Child history remains
intact; native features/Booleans can consume the results. Atomic Undo, scene-only
preview, exact occurrence/source identities and schema-8 persistence are implemented.
Source tests pass 13/13. Installed regression checked 87 cases: two old duplicate-name
fixtures were corrected and pass in the final focused 15/15 run. Final profile-routing
checks pass 7/7, fresh-process reopen checks pass, and existing-shortcut checks pass 3/3.
Nineteen Python files installed with matching hashes and rollback copies. No native
rebuild required. Restart FreeCAD Plus. See [evidence](evidence/clone-extract-20261125/README.md).


## Open/import and conversion cursor correction — installed November 25, 2026

Open, Plus Import and component source choosers default to both `.cadprt` and
`.FCStd` together. Conversion/repair dialogs retain the normal pointer while idle;
acceptance shows busy and restores the cursor on success, error and Cancel.
Source and installed checks pass 27/27 each; existing shortcut checks pass 5/5.
Five installed hashes verified. Restart FreeCAD Plus. See
[evidence](evidence/file-dialog-fix-20261125/README.md).

## Assembly-wide component names — installed November 25, 2026

Unique definition names now span the full imported catalog, with reverse-importer
checks on source edits. Repeated instances remain valid; local/external tree labels
retain the owner's filename convention. Creation/import/rename/copy and native
saves enforce normalized uniqueness; old conflicts remain repairable. Installed
acceptance passes 81/81, source focused 15/15, fresh reopening and shortcut 5/5.
All 16 installed hashes match. Restart FreeCAD Plus. See
[evidence and boundaries](evidence/component-names-20261125/README.md).

## Remove individual instances — installed November 25, 2026

Assembly occurrence context menu > Remove instance and Assembly Delete now open the
same native review. One link and explicitly included dependent constraints are removed
in one owning-file transaction; definitions, other links, imports and geometry survive.
Shared-parent changes require acknowledgement. References, pattern-controlled members,
Edit ancestry, active roots and stale reviews are protected. No solver-driven movement
of survivors occurs during removal. Installed regressions pass 41/41, focused removal
12/12, final review checks 4/4, fresh reopening and shortcut 3/3. Five Python files
installed with verified hashes and rollback copies. Restart required. See
[implementation and evidence](evidence/instance-removal-20261125/README.md).

## Instance quantity and patterns — installed November 25, 2026

Add Component > Add existing/new > Next opens Quantity, Linear, Grid or Circular.
Counts apply per selected definition; Add new creates one definition. Patterns
remain editable through a member's Edit instance pattern menu. Shared native links,
parent-local placements, scene-only preview, atomic Undo and dependency guards are
implemented. Schema 7 persists parent-owned pattern metadata; schemas 1–6 remain
readable. Installed regressions pass 54/54; final shortcut checks 3/3 and fresh-process
reopen/reference/export checks pass. Thirteen Python files installed with verified
hashes and rollback copies. Restart required. See
[implementation and evidence](evidence/instance-quantity-20261125/README.md).

## Condensed/expanded instances — installed November 25, 2026

Assembly > Instances switches Expanded numbered siblings and Condensed quantity
groups, retaining native occurrence identity, selection and individual actions.
The view preference persists; imported labels and per-occurrence constraint
collectors remain intact. Final focused checks pass 9/9, fresh reopening and
existing-shortcut checks 3/3. Three Python files installed with verified hashes.
Restart FreeCAD Plus. Older clipboard/name fixtures fail on the unchanged baseline;
a viewport drag check fails in the combined suite but passes alone on both versions.
See [checks and boundaries](evidence/instance-display-20261125/README.md).

## Move Components — installed November 25, 2026

The approved Move/Rotate/Align workflow is installed in the existing owner payload.
Use the Assembly move button or a child occurrence's Move Components context menu.
Distance/vector, point-to-point, axis/angle, axes/frames and native drag handles
preserve the fixed active assembly, parent-relative/shared ownership and Edit context.
Preview, snapping, Apply/OK/Cancel and atomic Undo are implemented. All 22 affected
movement/reference/numeric checks pass; fresh reopening, six native method captures
and four existing-shortcut checks pass. The broader run passes 60/61, with one
order-dependent constraint-preselection check still unresolved (it passes alone).
See [exact evidence and limitation](evidence/move-components-20261125/README.md).
Eleven Python files were installed with hash verification and rollback copies;
no native rebuild. Restart FreeCAD Plus.

## Terminology

Owner clarification, November 25: a **component** can be a **part**, an **assembly**,
or **both**. Combining modeled geometry and child components is supported but not
recommended. This corrects potentially reversed terminology in the November 24
discussion. Follow the [canonical component terminology](ui-ux-specs/COMPONENT_PANEL.md#component-terminology--owner-clarification-november-25-2026).

## Native file formats and Classic conversion — installed

Plus saves/opens `.cadprt`; Classic uses `.FCStd`, independently of UI mode. Native
Open, Save/Save As/Save Copy/Save All and save-on-close follow this distinction.
Classic Open offers explicit conversion or Open Classic. Component import and Add
existing can convert Classic sources; export remains `.cadprt`. Mislabelled Plus
`.FCStd` files can be repaired into a new `.cadprt` without changing the original.
Conversion preserves supported editable content and refuses unsupported structures
without silent flattening or replacement. Native external links survive Save As,
Save Copy and repair to another directory. All 61 affected checks pass in the
installed app, as do six fresh-process reopen/edit/Undo cases and four shortcut
checks. Source regression and final workflow checks also pass. Restart FreeCAD
Plus to load the native DLL update. See [delivery evidence](evidence/file-formats-20261125/README.md).

## Unified Clone and Extract geometry — native preview prepared

November 25 owner direction: one Clone workflow selects geometric objects from
direct children only and creates native history-free geometry in the edited
parent. Child construction history remains in the child; only parent feature
operations modify/combine cloned geometry. This defines the earlier Add Reference
Feature concept. Follow the [current Clone contract](ui-ux-specs/COMPONENT_PANEL.md#clone-from-direct-children--november-25-2026);
Owner's latest refinement requires whole objects only and default labels cloned
body/surface/sketch/plane. Separate Extract geometry turns a face on cloned body
into extracted surface. Native create/edit task and browser screenshots are ready
for direct layout approval; runtime implementation remains pending. See
[proposal evidence](evidence/unified-clone-proposal-20261125/README.md).

## Responsive component tabs — installed

Parts/Assembly/History now shrink equally to the longest complete label, including
its selected bold state. The current padded width remains the maximum; tabs stay
left aligned. Source, installed-app and existing-shortcut native checks pass at
wide/intermediate/minimum widths, including clicks and overflow below minimum.
Restart FreeCAD Plus. See [evidence](evidence/responsive-tabs-20261125/README.md).

## Multi-part insertion and editable export — installed

Add Component > Add existing now opens other `.cadprt` files and adds checked parts
as linked children in one Undo step. Parts multi-selection offers Export parts to
file for independent editable copies, including shared children, history, expressions
and assembly constraints. Native File > Import is catalog-only. Source files and
Edit/active assembly remain unchanged; existing outputs are never replaced.
All 80 installed affected checks, fresh-process export/batch reopening, exported
constraint editing/Undo and five existing-shortcut checks pass. Nine Python payload
files were installed with rollback copies and verified hashes; no native rebuild.
Restart FreeCAD Plus. See [approval and delivery](evidence/part-transfer-20261125/README.md).

## Part-owned assembly constraints — installed

Every constrained part/subcomponent has a first-child, initially collapsed Assembly
constraints collector. Native joint creation/editing and Solve use the active assembly's
frame, with no mandatory child anchoring. Parts/Assembly/History tabs are equally padded
and left aligned. Schema 6 preserves native part/link identities and joint ownership.
All 30 new checks, saved reopening and six existing-shortcut checks pass. The broader
suite passes 81/82; the sole older coordinate-deletion assertion also fails unchanged
on the prior runtime. Restart FreeCAD Plus. See [approval and delivery](evidence/assembly-constraints-20261125/README.md).

## Add Component dropdown and child placement — installed

Add Component always opens **Add existing / Add new**. Both add one child beneath
the edited component; Add new creates its definition and instance together.
Standalone New Component remains definition-only and activates the new component.
New Assembly is removed from Plus tools; the active-assembly selector remains.
Cycle/stale-context checks, atomic Undo and external ownership are verified.
All 55 installed affected checks, two fresh-process reopen cases and six existing-shortcut checks pass. Restart
FreeCAD Plus. See [approval, screenshots and delivery](evidence/add-component-20261124/README.md).

## Active assembly selector — installed

Parts offers **Make active assembly**; Assembly shows the chosen part as its root
and has a selector button. The chooser lists current-file parts with nested instance
counts and collapsed groups for other loaded component files. Edit remains separate,
and the local workspace recalls the last explicit assembly choice. The approved
History heading/Rename remain intact. All nine new assembly checks and 13 final
source checks pass. The installed 75-case run passes 68; seven older unused-display
and cleanup failures also reproduce on the prior runtime. Fresh reopening and all
14 existing-shortcut checks pass. See
[screenshots, exact checks and delivery](evidence/active-assembly-20261124/README.md).
Restart running FreeCAD Plus sessions to load the Python update.

## Active component and Rename in History — installed

History now starts with the active component's icon/name aligned at the far left,
above the visibility eyes. The heading has no eye and offers right-click Rename.
Existing naming validation, shared labels, Undo/Redo, geometry and History ordering
are preserved. All 44 source and installed checks, fresh-process reopening and
five existing-shortcut checks passed. Restart the app. See
[approval, implementation and screenshots](evidence/history-component-20261124/README.md).

## Single Pattern item in Elements — installed

Native Elements groups saved pattern membership into one row, preserving originals
and unrelated rows, aggregate selection/visibility/filtering, native Delete/Undo
and the populated pattern editor. Free copies now save a recipe without adding
constraints. Fully deleted recipes are removed transactionally. The 102-case
affected suite, final six-case Elements rerun, four saved-file edits/reopens and
existing-shortcut check pass. Restart the app. See
[the owning evidence](evidence/pattern-elements-20261124/README.md).

## Persistent memory error — corrected and installed

The saved owner sketch reproduces the failure at verified 0.100 in pitches.
Suppressing temporary generated constraint labels before solve prevents oversized
intermediate image allocation; final Pattern grouping restores intended visibility.
The exact installed 20-by-20 Apply succeeds in 16.86 seconds. All 96 application
tests, fresh-process save/reopen/edit to 420 instances and the existing shortcut
pass. Chains, Equal sizes, pitch drivers, units and Undo/Redo remain verified.
Earlier GUI probes retained 20 mm pitches; corrected tests assert committed values.
No native rebuild was needed. See
[implementation and evidence](evidence/pattern-label-allocation-20261124/README.md).

## Large circle-pattern memory — installed

November 24, 2026. Owner reported an allocation error after applying a 20-by-20
circle grid. Sparse solver diagnosis now avoids dense Jacobian/factor copies and
reduces only needed dependency columns; factorization memory is reused sequentially.
The installed task completes in 17.43 seconds versus 32.78,
with peak private memory reduced from 1.54 GB to 1.21 GB.
All spacing/Equal relationships, conflict checks, pitch edits, hiding and Undo remain.
The exact original allocation error did not reproduce in the isolated fixture;
these are verified reductions in memory pressure, not a universal OOM guarantee.
91 native tests and 94 build-runtime application checks pass; 75 installed
cases have no failures/errors and one upstream skip. Saved-grid reopening and the
existing shortcut pass too. Restart the app.
See [measurements, implementation and limits](evidence/pattern-memory-20261124/README.md).

## Existing Sketch Pattern editing — installed

November 24, 2026. Owner approved the populated editor and Apply/Done/Cancel
workflow. Double-click either the single Pattern icon or constraint-list entry to
edit original geometry, counts, spacing and directions, including angular/radial
patterns and explicit units. Preview replaces the old instances without changing
the document. Done updates/closes; Apply updates/clears; Cancel discards pending
edits. Persistent native geometry IDs preserve definitions across save/reopen;
surviving copy identities and native spacing/Equal relationships are retained.
Recoverable older grouped patterns open with an equivalent layout; ambiguous or
dependent cases explain the blocker rather than discarding geometry.
All 93 installed application checks and 88 native tests pass, plus four
fresh-process saved-file edits and three existing-shortcut checks. A fixed-length
12-by-12 grid applies in 4.04 seconds and edits in 3.80 seconds locally.
Restart FreeCAD Plus to load the update. See
[implementation, native captures and delivery](evidence/pattern-edit-20261124/README.md).

## Pattern groups and fixed-length grid speed — installed

November 24, 2026. The owner approved one Pattern entry/icon without expandable
children. Fixed-length 12-by-12 line grids now apply in 4.12 seconds through the
installed task (3.81 seconds through the service), versus the previous 57.28 seconds.
Both endpoint spacing chains, 143 Equal copy lengths and two pitch drivers remain;
source length/orientation and pitch edits propagate correctly. Hide spacing chain
also hides all grouped constraint graphics while retaining the Pattern list entry.
Double-click the entry to edit its pitches with the normal unit-aware editor.
All 79 installed application checks and 88 native Sketcher tests pass. Fresh-process
reopening verifies grouped line/circle grids, renumbered constraints and legacy files.
The existing desktop shortcut passed both task/editor checks (4.04-second Apply).
Restart FreeCAD Plus to load the native update. See
[implementation, captures and delivery](evidence/pattern-group-20261124/README.md).

## Pattern batching — prior update (line slowdown resolved above)

November 24, 2026. Owner-approved batching groups geometry, constraints and spacing
visibility updates. The installed 12-by-12 circle grid applies in 1.54–1.57 seconds
through the task panel; the prior benchmark did not finish within its 100-second
deadline. Spacing chains, Equal size relationships, pitch/diameter edits and Undo
remain intact. All 72 installed application checks, fresh-process saved-grid editing
and existing-shortcut acceptance pass. Fixed-length line grids remain slower because
of redundancy checks (12-by-12 measured 57.28 seconds). See
[implementation, measurements and limits](evidence/pattern-batching-20261124/README.md).

## Pattern/task corrections — installed

November 24, 2026. Owner-approved narrow fields, partial-direction previews including
spacing helpers, Equal sizes instead of repeated copy dimensions, and Done-left/apply-close
versus Apply-right/apply-reset are installed. All 68 installed application checks and
88 native sketch tests pass, plus five fresh-process saved-file checks and four
existing-shortcut checks. Restart FreeCAD Plus to load the native update. See
[implementation and actual native screenshots](evidence/pattern-corrections-20261124/README.md).

## Spacing chains and quantities — installed

November 24, 2026. Owner-approved line/arc spacing chains, persistent hide control, shared six-decimal
entry, explicit units and secondary display preferences are installed. Native build,
88 C++ solver tests, 144 installed application checks, four fresh-process saved-file
checks and two existing-shortcut checks pass. Restart FreeCAD Plus to load the native
update; see [implementation and evidence](evidence/spacing-units-20261124/README.md).

## Sketch Pattern installed - November 24, 2026

Approved dedicated linear/circular task with independent one/two/symmetric extents,
total instance counts, angular/radial directions and optional native dimensions.
All 53 installed acceptance/regression checks passed, plus the existing shortcut
and fresh-process reopen. See [implementation, screenshots and delivery evidence](evidence/sketch-pattern-20261124/README.md).

## Compatible symmetry redundancy installed - November 24, 2026

Rectangle symmetry now accepts verified redundant equations while retaining all
constraints and actual conflict detection. Native build, 88 C++ tests, 39 installed
checks (one upstream skip), and the existing shortcut passed. See
[solver correction and acceptance](evidence/constraint-symmetry-20261124/README.md).

## Sketcher symmetry task installed - November 23, 2026

Approved dedicated symmetry task with enlarged Geometry list, reference field and
Apply/Done. Native geometry, constraints and Undo remain; normal sketch sections
restore on leaving the tool. All 41 installed regression checks passed.
See [acceptance and native captures](evidence/sketch-symmetry-20261123/README.md).

## Consistent feature input gestures installed - November 23, 2026

Plain click adds without duplicates; Shift-click removes feature inputs. Shared
Python collectors, native component dress-ups, History and deferred curve chains
carry the gesture consistently. All 134 installed checks and the existing shortcut
passed. See [acceptance and source scope](evidence/feature-pick-20261123/README.md).

## Fillet selection repair installed — November 23, 2026

Deferred guarded curve-chain delivery prevents the native consuming-picker loop;
canonical seed names prevent double toggles. Plus Fillet opens whole-solid inputs
with an empty edge list and routes by selected/sole component result, not ambient
Body. Eight build and 90 installed checks, viewport picking, reopen/edit and shortcut
checks passed. See [repair evidence](evidence/fillet-20261123/README.md).

## Unified Loft installed — November 23, 2026

Loft combines Solid/Sheet and New/Add/Subtract in one creation/edit task with
ordered sections. Plus task entries are combined; Classic aliases use shared
component routing without active-Body dependence. Native saved features retain
their native editors. Installed broad suite 120 checks and final Loft suite 17
passed, with native UI/colors, binder-entry, fresh-reopen and shortcut verification.
See [acceptance and screenshots](evidence/loft-20261123/README.md) and
[architecture](ARCHITECTURE.md#unified-loft--november-23-2026).

## Component-only routing repair installed — November 23, 2026

Shell now resolves the selected solid's Body regardless of Classic active-Body state;
empty Plus selection asks for a solid instead of silently using that state. Older
Body-owned sketches stay in shared Extrude/Revolve tasks. The owner's rule that
Plus has an active Component and no active Body is recorded for every modified
workflow and future feature migration.

All 31 build and 31 installed checks pass, plus the native multi-solid/migrated-
creation audit, fresh-process reopen and existing shortcut check. Four payload
files have rollback copies; owner sessions/settings were preserved. See
[repair, audit and screenshots](evidence/shell-routing-20261123/README.md).

## Installed Shell, Thicken and Surface layout — November 23, 2026

Modeling now contains the six native Surface actions plus Thicken, replacing the
Plus Surface tab. PartDesign Thickness is presented as Shell, with invalid-input
preflight and failed-entry cleanup. Thicken shares the feature task/persistence
services for New/Add/Subtract sheet offsets and associative editing. Native build,
107 distinct installed regression cases, direct UI, fresh-process recompute and
shortcut checks passed. See [acceptance](evidence/thicken-20261123/README.md).


## Installed Revolve Solid/Sheet — November 23, 2026

Revolve now shares Extrude's approved Solid/Sheet controls. Sheet forces New and
rotates curves into uncapped sheets; Solid remains default and preserves legacy
features. Axis and angular workflows, edit identity and task visibility remain.
All 96 build and 96 installed checks pass, plus native task interaction, separate
process persistence/recompute and shortcut verification. See
[acceptance](evidence/revolve-sheet-20261123/README.md).

## Installed Extrude Solid/Sheet — November 23, 2026

Approved output choices now create native uncapped sheets from open/closed curves.
Sheet forces and locks New; Solid remains default and keeps New/Add/Subtract.
Persisted output defaults older features to Solid. Shared edit, identity, history,
visibility and Revolve behavior are preserved. Ten focused build and 88 installed
checks pass, plus native command/edit, fresh-process recompute and shortcut checks.
See [acceptance and supported extents](evidence/extrude-sheet-20261123/README.md).

## Installed selection-button correction — November 23, 2026

The curve-intent setting is a full-button dropdown with a normal theme background;
the selected checkmark remains in its menu. Five build and five installed checks
pass, including both themes and native picking. See
[repair evidence](evidence/selection-button-repair-20261123/README.md).

## Installed selection toolbar and sketch task controls — November 23, 2026

Named chain settings, readable category summaries, Select all/reset and safe
Select 1 category replacement are installed. Empty filters are prevented/repaired.
Sketch tasks show Exit Sketch and action-only Cancel with native Escape semantics
in both modes. All 16 build and 39 installed checks, visual cases, fresh-process
settings and existing-shortcut checks passed. See
[acceptance](WORK_STATE.md#selection-toolbar-and-sketch-buttons-installed--november-23-2026).

## Installed creation selection repair — November 23, 2026

New-component navigation now clears selection after opening History while retaining
the active component, restoring the approved idle geometry tasks. Eight installed
checks and three native creation-path checks pass. See [acceptance](WORK_STATE.md#creation-selection-repair-installed--november-23-2026).

## Installed component/task workflow updates — November 23, 2026

New components activate with History selected. New Body starting task cards are
removed. Plus sketch tasks use Extrude/Revolve; Classic buttons open the same shared
component workflows. Future additive/subtractive migrations must combine Plus task
entries too. Eight focused checks, 113 installed regressions, five startup checks
and native visual checks passed. See [acceptance](WORK_STATE.md#component-creation-and-modeling-task-updates-installed--november-23-2026).

## Installed prominent task-error styling — November 23, 2026

The owner approved shared amber error emphasis matching the Extrude target field.
`task_status.TaskStatus` is installed in Plane, Sketch, Extrude and Revolve, with
bounded reveal, focus preservation and valid-state recovery. Future inline task errors
reuse it. All 122 installed regression checks, five fresh startup checks and four
installed visual cases passed. See [acceptance](WORK_STATE.md#prominent-task-errors-installed--november-23-2026).

## Attach Sketch sequential-order repair — November 23, 2026

The owner-reported `Sketcher_MapSketch` bypass is repaired: validate support against
History before native attachment mutates dependencies, with reorder-and-retry guidance.
Sketch support-property picks share the boundary. See [repair status and acceptance](WORK_STATE.md#attach-sketch-sequential-order-repair--november-23-2026).

## Latest Plane/Sketch placement and History reordering — November 23, 2026

Both approved workflows are installed: shared compatible/conflicting reference
collection and normal-through-point placement, plus persistent dependency-safe
History dragging with corrected-position popups and a fixed first Coordinate System.
Older saved plane construction, native identities/references and source ownership
are preserved. Undo/Redo and fresh-process save/reopen passed.

Validation covers 213 installed regression checks (212 broad plus the repaired
external-source fixture), five startup checks, 62 build checks and installed Qt
drop/selection cases. Actual OS mouse dragging remains unverified because both
computer tools failed window attachment. See [current acceptance](WORK_STATE.md#planesketch-placement-and-history-reordering-installed--november-23-2026).

## Historical History drag preview — November 23, 2026

The owner requests manual feature order constrained by dependencies, a fixed first
Coordinate System, and correction before the earliest dependent plus a popup for
invalid downward moves. The native UI demonstration passes its three specimen drop
cases and coordinate-subtree lock. Both proposals were later approved and implemented
in the increment above.
See [current preview and scope](WORK_STATE.md#history-drag-reorder-preview--november-23-2026).

## Historical plane-selection preview — November 23, 2026

The owner requests shared compatible/conflicting selection behavior for Plane and
Sketch placement, line+point normal-through-point construction, and equivalent
plane/face, line/straight-edge and point/vertex inputs. All 16 native UI specimen
cases pass. The owner later approved implementation together with History ordering.
See [current preview and next scope](WORK_STATE.md#plane-selection-preview--november-23-2026).

## Latest target selection and coordinate-system protection — November 23, 2026

Approved changes are installed: Extrude/Revolve Add/Subtract automatically select the
sole eligible solid; otherwise they highlight Target solid with inline guidance before
curve selection. Existing valid targets and hidden-target display are preserved. The
native base coordinate frame and its point/axes/planes cannot be deleted individually
in Plus documents, including through the document API. Whole-owner deletion, Undo/Redo,
custom datums and legacy documents remain supported.

All 16 focused build checks and 207 installed regression/startup tests passed, plus
12 installed UI cases and fresh-process save/reopen protection checks. The existing
shortcut launched the updated application with isolated settings; rollback files remain.
See [acceptance](WORK_STATE.md#target-selection-and-coordinate-system-persistence--november-23-2026).

## Latest strict sequential History — November 22, 2026

The approved change is installed: component History follows native dependencies
across Body boundaries, keeping sketches and other inputs before their consumers.
Shared editors reject later/self inputs before mutation. Existing graphs retain
geometry, identity, ownership and saved schema. All 28 targeted development and
165 unique installed checks passed, plus actual History-click and fresh-reopen checks.
A separate updated app was launched through the existing shortcut with isolated settings.
The owner's unsaved Unnamed window was preserved and needs a restart after saving.
See [acceptance](WORK_STATE.md#strict-sequential-history--november-22-2026).

## Latest History coordinate presentation — November 22, 2026

The approved change is installed: Axes/Planes use their children's native icons;
Coordinate System and descendants start collapsed. Refresh preserves manual expansion
choices and geometry visibility. All 14 existing native panel/History checks and a
separate installed visual check passed. The existing shortcut was restarted with
isolated settings. See
[acceptance](WORK_STATE.md#history-coordinate-icons-and-collapsed-defaults--november-22-2026).

## Latest unified Revolve and selection lists — November 22, 2026

Approved changes are installed. Extrude and Revolve share an at-least-five-row
scrollable profile collector. Revolution/Groove commands now share New Solid/Add/
Subtract creation and editing for component profiles, with axis references/guide,
degree-based offsets and angles, symmetric/two-sided rotation, selected-target display
and validity colors. Native saved links, identity, source ownership and Undo remain
intact. All 11 focused build checks and 188 installed tests passed, plus separate
native visual and saved-file reopen checks. Native To first/To last remain disabled;
angular references require planes through the axis. See
[acceptance](WORK_STATE.md#unified-revolve-implementation--november-22-2026).

## Latest Extrude target and preview colors — November 22, 2026

The approved change is installed: hidden targets selected in History display in the
configured selection color while their eyes remain unchanged. Visible targets retain
native reference picking. Add tools are green/yellow for valid/invalid results;
Subtract tools are red/pink. Invalid native operations retain the actual tool for
preview but remain impossible to accept. Source visibility/materials and transactions
are preserved. Eight focused build tests, all 177 installed native tests, four native
visual cases and fresh save/reopen checks passed. The existing shortcut was restarted
with isolated settings. See
[acceptance](WORK_STATE.md#extrude-selected-targets-and-validity-colors--november-22-2026).

## Latest sketch exit framing — November 22, 2026

The approved change is installed: leaving a new or existing nonempty sketch fits
the visible model to include the full sketch while retaining exit orientation.
It runs after native cleanup and skips empty/deleted sketches, cancelled placement
and stale views/editors. Visibility, selection, History restoration and Undo remain
intact. Seven focused build tests, all 169 installed tests, and separate native
Close-button/save-reopen checks passed. See
[acceptance](WORK_STATE.md#view-fitting-after-sketch-exit--november-22-2026).

## Latest sketch coordinate visibility — November 22, 2026

The approved change is installed: entering new or existing sketch drawing hides
the component Coordinate System temporarily. Plane selection still shows planes;
Sketcher's axes and other geometry remain visible as before. History eyes remain
usable, and exit restores prior display with native semantics for explicit choices.
Automatic hiding changes no saved visibility or transaction data. All 162 tests
passed in both build and installed payloads; separate drawing/save-reopen checks
and the existing shortcut restart passed with isolated settings. See
[acceptance](WORK_STATE.md#sketch-coordinate-system-visibility--november-22-2026).

## Latest sketch/task update — November 22, 2026

Approved changes are installed: mouse-only sketch creation adds no unsolicited
dimensions while geometric constraints and deliberate dimensions remain available.
Feature creation/edit temporarily selects History and restores the prior tab on
exit, including sketch placement-to-drawing and standalone native Part dialogs.
All 155 installed tests and separate GUI/save-reopen checks passed. The app was
restarted through the existing shortcut with isolated settings. See
[acceptance](WORK_STATE.md#sketch-dimensions-and-feature-task-history--november-22-2026).

## Latest Extrude update — November 22, 2026

Approved Extrude visibility behavior and shared task tree controls are installed.
New tasks filter unusable geometry; edits isolate profile/target; solids become
translucent with target-field selection coloring. Planar solid/sheet faces are
associative profiles. Temporary display restores cleanly; explicit eye choices
remain undoable. All 134 installed native tests plus separate GUI/reopen checks
passed, and the existing shortcut was restarted with isolated settings. See
[acceptance](WORK_STATE.md#extrude-visibility-and-shared-tree-controls--november-22-2026).

## Latest History update — November 22, 2026

Approved Coordinate System hierarchy is implemented and installed: native Origin
point, Axes and Planes subgroups, group and individual left-margin visibility eyes.
New components show their origin/axes/planes; existing saved visibility is retained.
63 native checks and installed fresh-process verification passed. See
[acceptance](WORK_STATE.md#coordinate-system-history--november-22-2026).

## Current baseline

November 22 approved toolbar layout is installed across all nine Design tabs:
bordered icons, separate icon/arrow segments, logical groups with separate dropdown
columns, and vertical section dividers. The three Constraints menus share a column.
Surplus spacing in the proposed renders was removed before installation; compact
natural-width buttons retain their arrow area on narrow scrolling pages. Thirteen
installed native regression cases passed. See
[acceptance](WORK_STATE.md#design-toolbar-layout--november-22-2026).

November 22 approved corrections are installed: rectangular Extrude previews no
longer show diagonal rear-face shading, and new/existing component sketch editing
preserves shown/hidden geometry, including native rendered LinkVisibility. The
previous checks covered saved flags but missed this rendering distinction. All 107
expanded native checks and independent GUI/save-reopen checks passed; see
[acceptance](WORK_STATE.md#extrude-rendering-and-sketch-visibility-correction--november-22-2026).

November 22 approved Design interactions are installed: New Sketch automatically
shows fundamental planes; History eyes remain usable during placement and native
drawing; idle Design offers New Sketch, Datum Plane, Datum Line and Datum Point.
Typed numeric values wait for field leave; arrow steps update immediately with
focus retained, including native quantity editors. Line/Point reuse native tasks
with component ownership. All 103 affected native checks and independent reopen/UI
verification passed; see [acceptance](WORK_STATE.md#design-interaction-implementation--november-22-2026).

November 22 approved Extrude is implemented and installed, including vertically
stacked New Solid/Add/Subtract radio buttons. The shared creation/edit task uses
explicit targets, sketch/curve/region picks, start/end references, independent
sides, direction/taper and transient tool/result previews. Numerical recompute
waits for field leave for typed values; explicit arrow steps update immediately. Managed operations retain native feature identity and use
internal Bodies. The native build, 90 installed checks, fresh-process persistence
and actual GUI acceptance passed; see [acceptance and boundaries](WORK_STATE.md#extrude-implementation--november-22-2026).

November 21 approved Sketch Offset/Reverse offset and orange local Plane/Sketch
axes are implemented. Offset persists in the shared creation/editing task, follows
the support normal and is unaffected by sketch normal reversal. Typed numeric previews
still wait for field leave; older managed sketches default to zero. See
[acceptance](WORK_STATE.md#sketch-offset-and-orange-axes-implementation--november-21-2026).

November 21 archive-guided plane improvements implement the approved concepts
afresh in current modules: next-pick guidance, numbered reference highlights,
repeat-pick/Delete removal and saved independent axis reversal. Creation/editing
share the task; older planes remain unchanged until acceptance. See
[acceptance](WORK_STATE.md#plane-guidance-implementation--november-21-2026).

November 21 approved New Sketch placement is installed: plane/face preselection,
automatic plane-frame inheritance or part-origin/X projection, editable references,
and the shared placement-edit task. Sketches retain native identity and drawing;
placement remains associative after extrusion and save/reopen. See
[installed acceptance](WORK_STATE.md#new-sketch-placement-implementation--november-21-2026).

Owner rule: every feature/operation must reuse its creation task for editing, with
saved inputs prefilled, identity-preserving acceptance and unchanged Cancel. Plane
editing has been verified through both existing entry routes; follow the
[shared task contract](ui-ux-specs/TASK_PANEL.md#shared-task-patterns) for all further work.

November 21 approved New Plane workflow is installed: the existing command opens
the right-hand task panel for Plus components, with associative geometry references,
point-only origin, X/Y direction assignment and Flip normal. Planes belong directly
to the component; no Body is created. Shared numerical editors and Move/Rotate
previews defer updates until focus leaves. See
[WORK_STATE](WORK_STATE.md#new-plane-implementation--november-21-2026) for installed
acceptance, persistence evidence and two independently reproduced baseline test failures.

November 21 approved History UI: component activation opens History, with native
Origin grouping its three axes and three fundamental planes. Every part History
item has a fixed left-margin visibility eye. Source-owned native visibility,
parent containers, task/context guards and Undo/Redo remain in use. See
[WORK_STATE](WORK_STATE.md#grouped-history-and-left-margin-visibility--november-21-2026)
for installed/native evidence and the component specification for direct approval.

November 21 owner terminology: original FreeCAD uses **body-centered modeling**;
FreeCAD Plus uses **feature-centered modeling**. The new backend module
`freecad_plus/modeling.py` creates sketches without Bodies and atomically supplies
a native Body when extruding a new solid. The existing ribbon New Sketch and
Extrude commands initially routed to these services. The approved sketch placement
task replaces the initial native placement dialog; drawing stays native. The
November 22 Plus Extrude task now owns creation/editing of managed operations and
explicit Add/Subtract targets. Classic commands and existing Body-owned chains
retain native compatibility through the original routing adapters.
See [architecture](ARCHITECTURE.md#feature-centered-modeling-foundation--november-21-2026)
for API scope and [WORK_STATE](WORK_STATE.md#feature-centered-modeling-foundation--november-21-2026)
for initial native acceptance and the newer
[command integration](WORK_STATE.md#feature-centered-command-integration--november-21-2026)
for command/installed-app validation. The newer
[Add/Subtract increment](WORK_STATE.md#feature-centered-addsubtract-targets--november-21-2026)
records target routing, Cancel/Undo/Redo and persistence acceptance. Arbitrary
imported Part targets, consumed-profile reuse and feature deletion remain
outstanding; this is not a completed replacement of every body-centered workflow.

This checkout starts from official **FreeCAD 1.1.4** source at
`4fd3bf320d9566a27e60069fc8387448aaa3a094`, plus owner documentation, an agent entry
point and focused generated-file ignore rules. Branch: `codex/freecad-1.1.4-baseline`.
No previous Plus application changes have been carried into this branch. Group 1
now has validated, opt-in domestic/external catalogs, hierarchy, shared-instance,
independent-copy and legacy-conversion services under src/Mod/FreeCADPlus.
G1.6a adds an opt-in Models/Part Tree/History panel foundation with placed-component
Edit and native selection. G1.6b domestic/external unused-model editing is validated
in the native development build, including source-owned Undo/save, picking and
per-view cleanup. G1.6c1 component file tabs are validated in the development
build; WORK_STATE records tests, fresh-process persistence and inspected captures.
G1.6c2 Part Tree linked-instance Copy/Paste is validated in the development build;
WORK_STATE records 50 combined tests, fresh-process persistence and inspected captures.
The November 25 Move Components workflow supersedes the earlier Translate/Rotate
foundation and parked Point to Point increment. It supplies all approved Move,
Rotate and Align methods, native dynamic handles and active-assembly routing.
Move Components remains operation/task-panel work. G1.7a saved Part Type
and visibility state is validated in the development payload; WORK_STATE records
acceptance and limits. G1.7b1 adds view-local explicit hiding/restoration; WORK_STATE
records its validation. G1.7b2 contextual fading is validated in the development
payload, including shared mixed face materials and independent reopen. Its planned
checks are complete. G1.7b3a saved self/child display in domestic/external unused
previews is also validated. G1.7b3b Bodies Only filtering is validated in placed
and unused views, with bounded native link-snapshot synchronization. G1.7b3c adds
validated occurrence-aware Reference/Excluded eligibility and guards the existing
Move Components reference consumers. G1.7b3d guards native File > Export before
options/writing and fixes source selection for external unused component exports.
G1.7b3e adds native PartDesign profile and Sketcher Projection/Intersection input
eligibility. Its focused native tests and independent reopen/source-update checks
passed. G1.7b3f native attachment and shared picked axis/direction/plane references
also passed focused native and independent reopen/downstream checks. G1.7b3g covers
the separate attachment editor and Extrude face/shape intake, with validated Apply/
Cancel cleanup and independent downstream checks. G1.7b3h Loft/Pipe picked profiles,
sections and main/auxiliary paths passed focused native and independent reopen checks.
G1.7b3i shared dress-up/transformed input guards, including whole-edge controls,
passed targeted native and independent reopen checks. G1.7b3j command-start
selection checks and Pattern feedback routing passed focused native and independent
reopen checks, including the Chamfer rejected-selection cleanup correction.
G1.7b3k same-component native Boolean ownership, History and nested edit paths passed
focused native and independent reopen checks. G1.7b3l extends isolated legacy
conversion to those native Boolean-owned tool graphs; focused conversion and
independent reopen/source-edit checks passed. G1.7b3m placed external export context
passed native build, focused export and independent reopen checks. Stop here.
WORK_STATE owns acceptance evidence. Boolean Reference/Excluded command and picker
admission passed focused native and independent reopen checks in G1.7b3n;
ownership of tools from another Full Component is
still undefined. Direct exporter/view-output paths still need integration. Check latest
owner conversations before asking design questions. Full G1.7b and Group 1
remain incomplete. WORK_STATE owns acceptance evidence.
G1.6c5 shared definition Rename passed native menu/dialog, source-owned Undo and
independent reopen checks. The complete G1.6 panel is unfinished.
G1.6c6 Models file import passed native menus/chooser, source-owned catalog/Undo,
closed-source hidden loading and independent reopen. It creates no placed instances.
The October 11 owner clarification explicitly requires all Reference geometry to
enter the active component's History through Add Reference Feature before any use.
G1.7b3o core Part Boolean admission and retained input/result ownership passed native
and independent reopen/source-edit checks. G1.7b3p direct Part Section also passed
native command/dialog and independent reopen/source-edit checks. G1.7b3q Compound
creation passed four focused native cases and independent reopen/source-edit.
G1.7b3r Compound drop/replacement and Links-editor intake passed six focused native
cases after two targeted corrections, plus independent reopen/source-edit.
G1.7b3s split/join command admission and result ownership passed five focused native
cases after correcting related-filter insertion, plus independent reopen/source-edit.
G1.7b3t split/join property editing passed four focused native cases, two affected
Compound regressions and independent reopen/source-edit. Next: split/join tree drop
and replacement. Other consumers remain unfinished; WORK_STATE owns support/stopping
boundaries.
The official 26.3 RC1 is a prerelease, not the stable version selected by the owner.

G1.6d supersedes the developer-only startup boundary: General/Application now has
independent model/components, toolbar and task-workflow selectors, all Plus by
default. InitGui installs the panel presentation controller; Classic preserves the
same component backend. Plus toolbars now have a separate ribbon module; tasks still share Classic definitions. Native
Pad/Pocket share FeatureExtrude; a consolidated Plus task is still future work.
WORK_STATE records startup, mixed-mode, active-task and persistence acceptance.
G1.6e connects native New File to document.new_document and New Part to
hierarchy.new_part: a catalog definition only, with placement kept separate.
WORK_STATE records bounded native command/Undo/reopen acceptance.

TB.2a completes Classic workbench/toolbar inclusion in the separate Plus module.
The full native development build now contains all nineteen baseline workbenches
plus None; All Tools preserves native groups, commands, specialized widgets and
custom toolbars. Eight interaction tests, every-workbench inventory audit and
independent restart passed. WORK_STATE owns evidence and the stopping boundary;
remaining curated layouts and Plus-only workflows are still separate work.
TB.2a1 routes modes by native workbench identity so duplicate/renamed labels preserve
added-workbench access and Design-only control scope; WORK_STATE owns acceptance.
TB.2a2 keeps enabled alternatives reachable in Plus split groups when the remembered
command is unavailable, without changing native command state or last-choice memory.
TB.2b adds validated complete two-line captions and icon-only unavailable controls;
nine interaction/layout cases and all-workbench coverage passed. TB.2c1 adds the
saved Design Directional Selection control and native model/Sketcher behavior.
TB.2c2a adds the saved Single/Connected/Tangent Curve Intent split button with native
viewport edge traversal and mapped Sketcher/occurrence handling. WORK_STATE owns
build and runtime evidence. TB.2c2b adds saved category-checkbox filtering with an
independent native selection gate, including model and Sketcher batch admission.
TB.2c2c corrects Plus Sketcher plain-click replacement, modified empty clicks and
selected Escape handling. Native build and focused point/edge/constraint interaction
checks passed; WORK_STATE owns combined acceptance and coverage evidence.
TB.2c2d adds the saved Persistent Selection toggle and native Equal-to-Construction
retention, plus a correction that preserves BIM status-toolbar ownership. WORK_STATE
owns native acceptance. TB.2c2e extends retention to basic preselected sketch
constraints, including point alignment, coincidence, symmetry and native tangency
substitutions. Continuous constraint picking retains its own cleanup. WORK_STATE
owns acceptance. TB.2c2f integrates named preselected distance, angle and circular
dimensions through native dialog completion, including Cancel and reference/no-dialog
paths, and fixes Curve Intent icon/arrow sizing under native styles. Continuous
dimension picking keeps native sequence cleanup. TB.2c2g connects direct Tangent/
Perpendicular completion and conic commit outcomes to the same retention policy;
WORK_STATE owns native acceptance and geometry-family limits. TB.2c2h extends
retention to selected Driving/Reference and Active toggles and menu-only Refraction,
including rejection/no-op handling and native creation-mode preservation. All 51
toolbar cases, full Classic inventory and independent restart passed; WORK_STATE
owns evidence. TB.2c2i integrates preselected contextual Dimension through native
activation, dialog/commit and handler teardown while preserving continuous picking
and native autoscale transactions. All 57 toolbar cases, complete Classic inventory
and independent restart passed; WORK_STATE owns acceptance limits. TB.2c2j adds
idle B-spline degree-elevation retention through the existing native identity and
transaction services. TB.2c2k retains surviving geometry through Delete All Constraints
and prevents native list refresh from clearing idle Plus selection. Native cleanup
uses original selection references for deleted constraints, including nested paths.
WORK_STATE owns targeted acceptance and preservation checks. Other operation integrations and unfinished Plus workflows remain outstanding.

## Where to go

| Task | Reference |
| --- | --- |
| Component/document target contract | [Architecture](ARCHITECTURE.md), [Group 1 stages](DEVELOPMENT_ROADMAP.md#group-1--component-panel-and-document-structure) |
| Intended UI/workflows | [UI specification index](UI_UX_SPEC.md) |
| Unconfirmed implemented ideas from old fork | [Review inventory](ui-ux-specs/UNVERIFIED_IMPLEMENTED_CHANGES.md) |
| Conversation evidence and conflicts | [Evidence ledger](ui-ux-specs/EVIDENCE_AND_DECISIONS.md) |
| Prior fork recovery | [Archive reference](ARCHIVE_REFERENCE.md) |
| Current work/status | [Roadmap](DEVELOPMENT_ROADMAP.md), [WORK_STATE](WORK_STATE.md) |
| Stable baseline inventory and local checks | [Runtime inventory and completed display check](WORK_STATE.md#stable-baseline-inventory-and-light-runtime-check--october-10-2026) |
| Execution/build guidance | [Development guidelines](DEVELOPMENT_GUIDELINES.md), [guide](DEVELOPMENT_GUIDE.md) |
| Product scope | [Product specification](PRODUCT_SPEC.md) |
| Old implementation records | [Historical documents](archive/pre-restart-docs/README.md) |

## Source map

- src/Mod/FreeCADPlus/freecad_plus/toolbars.py: separate Plus ribbon widgets, native action/menu adapters and Classic visibility restoration.
- src/Mod/FreeCADPlus/freecad_plus/selection_toolbar.py and src/Gui/Selection/PlusSelection.h: saved Design selection toggle and transient native selection policy.
- src/Mod/FreeCADPlus/freecad_plus/toolbar_layout.py: Plus mode/tab/group definitions.
- src/Mod/FreeCADPlus/freecad_plus/curve_selection.py: viewport-only native curve/edge connectivity and tangent traversal.
- src/Mod/FreeCADPlus/TestPlusToolbars.py: native split-button, mode/tab, independent preference and Classic restoration acceptance.

- src/App and src/Gui: upstream document/application and desktop services.
- src/Mod: original workbench modules; retain their source and availability.
- src/Mod/FreeCADPlus/freecad_plus/document.py: schema, native owned_children/owned_path traversal, History projection and creation/open/save.
- src/Mod/FreeCADPlus/TestPartBooleanInputs.py: native Part Boolean/Section/Compound admission, input/result ownership, Undo, dialog Apply, legacy bypass and persistence.
- src/Mod/Part/Gui/ComponentBoolean.h and src/Mod/Part/BOPTools/BOPFeatures.py: Part Boolean preflight bridge and component-owned native result creation.
- src/Mod/Part/Gui/ViewProviderCompound.cpp and src/Gui/Dialogs/DlgPropertyLink.cpp: Compound native input-edit admission; Tree and PropertyItem preflight context/multi-target edits.
- src/Mod/FreeCADPlus/TestComponentBooleanInputs.py: Boolean command/picker occurrence admission, atomic rejection, cleanup and legacy bypass.
- src/Mod/FreeCADPlus/TestComponentBooleanOwnership.py: same-component Boolean ownership, nested History/Edit, Undo/Cancel and independent persistence checks.
- src/Mod/FreeCADPlus/freecad_plus/editing.py: per-view Edit, backend Body and native feature adapters.
- src/Mod/FreeCADPlus/TestComponentPilot.py: G1.2 regression suite and fresh-process check.
- src/Mod/FreeCADPlus/freecad_plus/conversion.py: isolated legacy conversion and persisted loss report.
- src/Mod/FreeCADPlus/TestLegacyBooleanConversion.py: native Boolean graph conversion, source isolation and independent persistence checks.
- src/Mod/FreeCADPlus/TestLegacyConversion.py: G1.3 fixtures and fresh-process acceptance.
- src/Mod/FreeCADPlus/freecad_plus/hierarchy.py: domestic graph, placement and occurrence paths.
- src/Mod/FreeCADPlus/freecad_plus/legacy_hierarchy.py: native Part/link conversion.
- src/Mod/FreeCADPlus/TestComponentHierarchy.py: G1.4 regression and fresh-process checks.
- src/Mod/FreeCADPlus/freecad_plus/external.py: native import catalogs, file identity/preflight, defining-file saves and independent copies.
- src/Mod/FreeCADPlus/TestExternalDefinitions.py: G1.5 regression and fresh-process checks.
- src/Mod/FreeCADPlus/freecad_plus/panel.py: opt-in panel, stable row projection, selection/Edit and native document observers.
- src/Mod/FreeCADPlus/TestComponentImport.py: Models import menus/chooser, nested catalogs, external ownership, guards and independent reopen.
- src/Mod/FreeCADPlus/TestComponentRename.py: shared definition Rename, native menus/dialogs, source-owned Undo and persistence.
- src/Mod/FreeCADPlus/TestComponentPanel.py: G1.6a actual Qt interaction, lifecycle and persistence tests.
- src/Mod/FreeCADPlus/freecad_plus/isolation.py: transient per-view unused-definition display and cleanup.
- src/Mod/FreeCADPlus/TestUnusedModels.py: unused-model interaction, native editors/picking, source-owned Undo/save and lifecycle checks.
- src/Mod/FreeCADPlus/TestComponentWindows.py: component-tab menus, per-view context/camera, guards, cleanup and fresh-process persistence.
- src/Mod/FreeCADPlus/TestComponentClipboard.py: linked Copy/Paste menus/keys, batch Undo, shared identity, source ownership and save/reopen.
- src/Mod/FreeCADPlus/freecad_plus/geometry.py: occurrence-aware Reference/Excluded geometry eligibility, independent of display/selection.
- src/Mod/FreeCADPlus/TestComponentEligibility.py: consumer guard, shared/external ownership and fresh-process acceptance.
- src/Gui/ComponentGeometry.h: shared native modeling eligibility bridge for PartDesign/Sketcher.
- src/Mod/FreeCADPlus/TestComponentCommandInputs.py: native dress-up/transformation command starts, Pattern routing and independent persistence checks.
- src/Mod/FreeCADPlus/TestComponentDressUpInputs.py: native dress-up/transformed admission, whole-edge context guards, transactions and independent persistence checks.
- src/Mod/PartDesign/Gui/TaskDressUpParameters.cpp and TaskTransformedParameters.cpp: shared picked-input guards; TaskFilletParameters.cpp and TaskChamferParameters.cpp also guard Use All Edges.
- src/Mod/FreeCADPlus/TestComponentSweepInputs.py: Loft/Pipe reference admission, native transactions and independent recompute/persistence checks.
- src/Mod/PartDesign/Gui/TaskLoftParameters.cpp and TaskPipeParameters.cpp: picked profile, section and main/auxiliary path admission.
- src/Mod/FreeCADPlus/TestComponentInputEditors.py: Python attachment/Extrude input acceptance, confirmation/Undo and independent downstream checks.
- src/Mod/Part/AttachmentEditor/TaskAttachmentEditor.py and src/Mod/PartDesign/Gui/TaskExtrudeParameters.cpp: component admission for remaining attachment and Extrude face/shape inputs.
- src/Mod/FreeCADPlus/TestComponentReferences.py: native attachment/axis collector, atomic rejection, legacy bypass and downstream acceptance.
- src/Mod/Part/Gui/TaskAttacher.cpp and src/Mod/PartDesign/Gui/ReferenceSelection.cpp: component input guards for native attachment/shared picked references.
- src/Mod/FreeCADPlus/TestComponentModeling.py: native intake, transactions, legacy bypass and independent reopen checks.
- src/Mod/FreeCADPlus/TestComponentExternalExport.py: original external export occurrences, source payload and independent reopen checks.
- src/Mod/FreeCADPlus/TestComponentExport.py: native File > Export rejection, BREP/legacy/source-owned export and independent reopen.
- src/Gui/Application.cpp and CommandDoc.cpp: component-only export preflight and external unused source-selection routing.
- src/Mod/FreeCADPlus/freecad_plus/movement.py: active-assembly Move/Rotate/Align task, transient preview and atomic commit.
- src/Mod/FreeCADPlus/TestComponentMove.py: task/placement/source ownership and fresh-process persistence checks.
- src/Mod/FreeCADPlus/freecad_plus/display.py: schema-5 saved self/direct-child choices and occurrence hide-path resolution.
- src/Gui/View3DPy.cpp: native per-view hide wrapper and fading context; no saved display-property changes.
- src/Gui/Selection/SoFCSelectionAction.cpp: per-view transparency floor in native shape rendering.
- src/Mod/FreeCADPlus/TestComponentFading.py: normal-framebuffer blending, separate views, material/identity and reopen checks.
- src/Mod/FreeCADPlus/TestComponentVisibility.py: hiding, independent views, cleanup, recompute and reopen checks.
- src/Mod/FreeCADPlus/TestComponentBodiesOnly.py: content filtering, native editor, nested/shared/unused contexts and reopen checks.
- src/Mod/FreeCADPlus/TestComponentDisplay.py: panel/state ownership, migration, copy and persistence checks.
- src/Mod/FreeCADPlus/TestComponentRotate.py: located-axis/pivot rotation, shared placement and fresh-process acceptance.
- tests and per-workbench tests: upstream test infrastructure.
- CMakeLists.txt, CMakePresets.json and .github/workflows: this release's build definitions.
- .gitmodules: this release's pinned GSL, OndselSolver, AddonManager and GoogleTest.

Existing external FreeCAD Plus builds use the archived implementation. They do not
validate or represent this clean checkout. Reimplementation begins only from an
explicit task and confirmed requirements; historical backlog entries do not restart work.
