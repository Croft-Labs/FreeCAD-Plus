# File import rework: STEP first, then all registered formats

## Status and scope — December 7, 2026

The later owner-reported File Import > STEP with colors bypass is addressed by
the [STEP entry-point routing repair](evidence/step-routing-20261207/README.md).
Bundled menu, Part, Open, reader aliases and compressed STEP route into review;
recent/drop paths share that dispatcher. Native options run only on the explicit
Classic path. This closes that bundled STEP command-routing gap, not third-party
format or broader source-graph qualification.

Later owner request strengthens automatic grouping at aligned edges. Find groups
now preserves known shells and uses mutually unique, native-sewable full-boundary
matches for loose faces. Tangent contact alone never decides membership; coincident
surfaces and competing matches remain for review. [Algorithm and verification](evidence/step-auto-group-20261207/README.md).
Partial/segmented-edge recovery and original intent lost from the file remain
explicit limits; every inferred group still requires confirmation.

Latest owner approval: **“Approve these screens and implement.”** The expanded
three-tier workflow is implemented and installed: preserve STEP product hierarchy
and shared instances; organize surfaces with expandable/visible groups, isolation,
adjacency and move/copy; then preview/sew confirmed groups into separate surfaces
or solid bodies. Ordinary geometry leaves remain in their source part. Inferred
memberships require confirmation and are not represented as original source parts.
[Current delivery, installed screenshots and limits](evidence/step-workflow-20261207/README.md)
supersede the earlier two-tier and single-group preview-only status.

86 source and 86 installed checks pass. A generated real STEP assembly was
organized into twelve groups and eight solids; a separate process reopened the
saved file with all memberships and solids intact after deleting its STEP source.
Grouping is scoped to the active part. Cross-part recovery, mixed solid/surface
extraction, multi-shell cavity inference and the qualification batches below
remain open. Restart the existing Plus app to load the installed update.

Before this extension, the owner requested implementation. The first increment was
now installed: staged STEP/STP, IGES/IGS and BREP/BRP intake, Plus ownership mapping,
shared-dispatch/native insert guards and inspection-only History recovery.
63 source and 63 installed checks pass, plus independent saved STEP reopening.
[Delivery, actual screenshots and limits](evidence/import-fix-20261207/README.md).
This supersedes the original design-only status; it does not mark every exit gate
below complete. The remaining format batches, legacy command audit, third-party
STEP corpus and broader assembly cases remain open. The earlier
[Sew surfaces utility preview](evidence/sew-surfaces-preview-20261207/README.md)
is retained as historical design evidence.

The remainder retains the original design/handoff contract and source diagnosis
as historical context. Where it describes a proposed control beyond the bounded
delivery (such as Undo last import), the implementation record governs actual
availability. Existing owner documents and the active GUI session remain untouched.

Inspected source baseline: `96af07def7c2af9766debe00ccb327b58d232c25`.
Concurrent Loft guide source edits were present and excluded. Implementation must
recheck the current source and shared panel interfaces before applying this plan.

The current [component UI specification](ui-ux-specs/COMPONENT_PANEL.md),
[shared task-panel contract](SHARED_TASK_PANEL.md) and
[document diagnostics contract](DIAGNOSTICS.md) remain authoritative. Proposed
new behavior beyond the delivered increment still needs review and implementation.

## 1. Diagnosis and confidence

### Observed incident

The installed session log records `plus_panel_error` at **10:29:01 and 10:29:56
America/New_York on December 7, 2026**:

> Document contains content outside component ownership

The first event follows `Transaction: Import` at 10:29:01.091 in the same
document. The log identifies the destination document, but records no feature,
import source path, selected reader or created-object list. This confirms the
ownership error and its timing; it does not establish the exact STEP entity or
reader options that produced it. The private filename and raw log are deliberately
excluded from repository evidence. The original file was not opened or repaired.

### Source-confirmed failure chain

| Location | Finding | Consequence |
| --- | --- | --- |
| `src/Mod/Part/Init.py` | STEP/STP register `Import`; BREP and IGES register `Part`. | These are native readers, not Plus component import. |
| `src/Ext/freecad/module_io.py:OpenInsertObject` | Only `Mesh` + `insert` gets the Plus `insert_mesh` adapter. | STEP and other readers can insert directly into a Plus document. |
| `freecad_plus/document_import.py:insert_mesh` | Resolves the edited component's defining file, owns created meshes and validates within one transaction. | A useful established ownership/Undo pattern, but insufficient for STEP assemblies. |
| `freecad_plus/document.py:_validate_local` | Requires every document object to have exactly one supported structural owner. Direct definition members have type/schema checks. | Orphan content, raw LinkGroups, unsupported containers or invalid links fail validation. |
| `freecad_plus/panel.py:projection` and `document.history` | Both call full document/graph validation before building rows. | One bad object can prevent every tree's projection. |
| `freecad_plus/panel.py:ComponentPanel.refresh` | Its error handler reconciles all three trees to empty tuples. | Parts, Assembly and History go blank together. |
| `freecad_plus/panel.py:_message` | Logs a panel error but lacks the specific failed object/import identity. | Diagnosis loses the most useful causal detail. |

Paths abbreviated as `freecad_plus/...` are under `src/Mod/FreeCADPlus/`.
The error is not evidence that STEP geometry itself is unusable or that a new
History icon would fix it. `Part::Feature` is already permitted from schema 2;
the ownership graph and the whole-panel failure policy are the critical layers.

`src/Mod/Import/App/ImportOCAF2.cpp` can create `Part::Feature`, compounds,
`App::LinkGroup` and links to shape objects. A Plus occurrence must instead link
to a registered part definition. Simply calling `definition.addObject()` for
every reader result would not safely normalize an assembly.

Additional routes require attention: `Part_Import` directly invokes
`ImportGui.insert`/`Part.insert`, bypassing `module_io`. Legacy `Part_ImportStep`,
`Import_Iges` and `Import_ReadBREP` have separate command paths. STEPZ's
`insert(filename, doc)` currently replaces its destination argument with
`FreeCAD.ActiveDocument`, delegates via `ImportGui.open`, and fits the view.
STEPZ therefore needs its own integration qualification, not an extension alias.

## 2. Change contract

**Outcome:** successful imports produce supported, owned native objects that
remain visible in History after recompute, Undo/Redo and save/reopen. Failed or
canceled imports leave the destination unchanged. Preexisting invalid content
remains inspectable without weakening document correctness checks.

**Allowed implementation surface, after authorization:** import dispatch and
Plus intake adapters; STEP graph normalization; read-only panel recovery;
import/object diagnostics; narrowly required native command routing; relevant
tests, packaging registrations and documentation. Introduce a small Plus intake
service shared by proven consumers; retain the native readers and geometry kernel.

**Preserve:** Classic document import behavior; modeling/Loft evaluators; ordinary
feature order, identities and references; geometry tolerances; native appearance,
per-face colors and rendering; coordinate graphics; user preferences; existing
file tabs/cameras; imported component defining-file ownership; native Undo;
existing `.cadprt`/`.FCStd` conversion and reference recovery. FreeCAD retains
its own unit/storage conventions under the explicit FreeCAD measurement exception.

**Non-goals:** original CAD feature-history reconstruction from STEP; automatic
healing, sewing, fusing, simplification or flattening; associative external STEP
refresh/replacement; arbitrary extension support; schema-wide acceptance of any
object; changes to another chat's feature work; repair of private files now.

## 3. History must survive unsupported content

Separate strict edit/save validation from bounded, read-only presentation.
Do not relax `document.validate`, catch its error and pretend the graph is valid.

1. Introduce a structured issue description: category, document identity,
   object identity/type when known, safe ownership path and readable reason.
   Keep raising on invalid writes. A separate inspection path must tolerate
   missing properties, deleted wrappers, missing external files and graph cycles.
2. Project Parts, Assembly and History independently. A per-object display error
   yields a diagnostic row; an unavailable branch yields a branch-level message.
   If even the root cannot be trusted, show a document-level recovery view with
   an object inventory. Never synthesize a normal modeling history from a broken DAG.
3. Keep valid active-part rows in their established order. Show unowned objects
   under **Import needs attention**, clearly a diagnostic group rather than part
   ownership. Distinguish imported geometry with no feature editor from malformed
   objects; absence of an editor alone is not an invalid document.
4. Preserve selection, expanded state and scroll using identity-qualified keys.
   Revalidate all retained references after deletion, Undo and file/view changes.
   Never display a different document's cached rows as the current document.
   A last-good snapshot may only be used if explicitly marked stale and noninteractive.
5. In a structural error state, inspection/navigation remain available where safe;
   modeling, reorder, destructive menus and ordinary save remain blocked.
   New imports preflight destination validity and refuse an already-invalid target.
6. **Inspect import…** shows object/type/ownership issues and diagnostic details.
   **Undo last import** appears/enables only if an identified import transaction is
   still the next undo item in its defining file. Never undo later unrelated work.
   **Retry** reruns read-only inspection after a correction; it never reimports.
7. Existing orphan adoption is a separate explicit repair transaction. Offer it
   only after supported shape objects and their dependency closure have been
   classified and a destination part selected. Preserve IDs/references for in-place
   adoption; otherwise prepare a separate copy and report limitations. Never auto
   delete, flatten, reparent arbitrary objects or overwrite the user's original file.

Unknown types need capability-based menus: inspect when readable, eye/selection
only with a verified view provider and ownership route, Edit only with an actual
registered editor, and delete/reorder only under existing dependency rules.

## 4. STEP intake workflow

### User sequence

1. Use File > Import in a Plus document. Keep native file browsing and native
   STEP options. Resolve the actual active part/occurrence and its defining file;
   never use Classic active-Body state as the destination.
2. Read into an isolated staging document using the existing STEP translator.
   The live destination must receive no raw reader objects. Show cancelable
   progress at supported reader checkpoints; never force-terminate the owner GUI.
3. Present **Import STEP** with source basename, destination, object/part/instance
   counts, detected units and actionable warnings. Resolve name conflicts before
   commit using the current naming contract. Do not silently change native options
   or persist temporary importer preferences.
4. Default to **Parts and assembly — preserve source structure**. Retain nested
   relationships and repeated instances. Place the imported root beneath the active
   part, or beneath the file root when file Edit is active. New definitions belong
   to the destination's defining file; existing definitions remain unchanged.
5. Offer **Geometry in active part** only for compatible flat shape inputs and a
   valid active part. Preserve separate solids/sheets/wires as separate native
   features; do not fuse them. For nested/repeated assemblies disable this option
   with a reason; flattening is not part of the first delivery.
6. Done commits once and closes. Apply commits once, clears the source/staging draft
   and lets the user choose another file. Cancel/Escape discard only the current
   draft; after Apply they do not undo accepted imports. Failed Apply keeps the
   draft and field-level error for correction. Disable duplicate submissions.
7. Success selects/reveals the imported result without silently changing the active
   part or assembly. Keep the current camera. Each imported part's own History
   shows its native shape objects with a presentation suffix such as `(STEP import)`.
   Imported geometry has Properties/inspection, not a fictitious parametric editor.

Use all applicable shared lifecycle, task controls, errors, keyboard traversal,
resource cleanup and preview ownership. No geometry collector, dimension handle,
or formula editor is needed merely because other feature panels have one.

For **Open STEP**, route through the same staged conversion but create a new,
unsaved Plus document, with Save As `.cadprt`; cancellation must not leave an empty
document/tab. Preserve an explicit Open Classic route and all ordinary Classic
intake. Do not broaden native `.cadprt` component-file linking into geometry import:
those are intentionally different operations.

### Backend boundary

`reader -> isolated source graph -> normalized import plan -> validation -> one commit`

- Identify reader by selected registry entry plus method, not just the extension.
  Preserve native choice for ambiguous formats and loaded-workbench registrations.
- Build an immutable plan: definitions, occurrences, native geometry payloads,
  placement chains, appearance/visibility, dependencies, source identity and units.
  A preflight hash/context token invalidates the plan if source or destination changes.
- Map source assembly/group containers to Plus part definitions and occurrences;
  map links to source shapes through a corresponding definition. Preserve repeated
  definitions once, with separate occurrence transforms. Do not leave cross-links
  into staging. Compound geometry remains compound unless its source structure
  provides a deliberate decomposition; hidden dependencies must not be lost.
- Preserve world-space placement exactly once through nested/transformed links.
  Check scale/mirror transforms: Plus currently rejects scaled occurrence links.
  Reject unsupported transforms with a precise reason in the first increment;
  geometry baking needs a separately specified and checked conversion case.
- Preserve names where valid, internal identity mapping, per-face colors, materials
  supported by the reader, placement and source visibility. Record metadata not
  represented by the reader as a disclosed loss; do not claim full STEP fidelity.
- Keep source units as provenance; use FreeCAD's native internal quantities.
  Do not apply display units again. Missing/ambiguous units need a confirmed unit
  decision; reject nonfinite or nonsensical scale values before geometry commit.
- Solids, shells, faces, wires and mixed compounds are separate content classes.
  Check null shapes, validity and topology; a sheet is not a defective solid.
  Never silently heal an invalid result or discard failing children. First delivery
  is all-or-nothing for one file, with a clear list of blocked objects.
- Commit the validated closure in the defining file through `document.transaction`.
  Coordinate the native lazy command wrapper; never consume a caller's live edit.
  Handle `Base.AbortIOException` explicitly because it bypasses ordinary Exception
  rollback. Restore destination context and clean only intake-owned staging files,
  documents, callbacks and temporary options on every success/error/cancel path.
- Multi-file selections are a sequence of per-file transactions. Failure of file B
  does not erase accepted file A; show the per-file outcome and pause the queue for
  retry/skip/cancel. Do not present a partial batch as all-success.
- Persist minimal versioned provenance on imported shape features: source basename,
  content hash, format/reader, options relevant to interpretation, unit decision and
  source entity identifier when supplied. Do not add an automatic external-file
  dependency. No full private path or embedded source payload by default.
- Existing schemas remain readable. Prove ordinary Part features/definitions and
  optional metadata work under schema 10 before adding a new schema. If a new
  structural object is unavoidable, specify a versioned migration and older-reader
  refusal before enabling its writer. No automatic rewrite of older documents.

### Routing checklist

Audit File Import/Open, drag/drop, Start/recent-file opening, `Part_Import`, legacy
STEP/IGES/BREP commands, compressed STEP and explicit importer APIs. Reuse the
lowest common dispatch where possible; route bypassing native commands narrowly
only for Plus documents. Direct third-party Python `Import.insert` calls must be
documented/tested: either explicitly guarded at a native boundary or identified
as unsupported for Plus with recovery available. Do not claim universal coverage
from a `module_io` patch alone.

## 5. All other import types: staged qualification plan

This is a source registration inventory, not a claim every plugin/reader is installed.
Reconcile it against runtime filters after loading workbenches. Use capabilities
per registry entry: **Plus geometry**, **Plus native document**, **reference image**,
**specialist/native only**, **unavailable**, or **unqualified**. Newly registered
addon formats start unqualified. Do not remove their Classic access.

| Priority | Family / observed formats | Proposed treatment and qualification |
| --- | --- | --- |
| P0 | STEP `.step`, `.stp` | Staging, graph mapping and History recovery above. Test native reader option variations. |
| P1 | Compressed STEP `.stpz` | Reuse qualified STEP mapping after unique temporary extraction; qualify ZIP/GZIP, multiple entries, size limits, cleanup and destination routing. Fix ActiveDocument/fit-view coupling in Plus path. |
| P1 | BREP `.brep`, `.brp`; IGES `.iges`, `.igs` | Owned native shape intake. Preserve compounds and open surfaces; qualify IGES units/colors independently. No forced solid conversion. |
| P1 | Native `.cadprt`, `.FCStd` | Retain current external component-file import, explicit Classic conversion/copy, missing-reference recovery, UUID and naming rules. Add failure/History regressions; do not route through STEP shape copying. |
| P2 | Mesh `.stl`, `.ast`, `.bms`, `.obj`, `.off`, `.ply`, `.smf`, `.3mf` | Extend/qualify existing mesh adapter, preserving meshes and colors/units where encoded. Unitless formats need an explicit source-unit policy. 3MF may contain hierarchy/instances; verify produced graph before treating it as a plain mesh. |
| P2 | Draft/drawing `.dxf`, `.svg`, `.dwg`, `.oca`, `.gcad`, airfoil `.dat` | Stage native reader outputs; map supported curves/faces and groups. Editable sketch conversion is explicit with documented losses; never imply all DXF/SVG entities are sketches. Preserve dimensions, layers, transforms and units when supported. DWG dependency availability is checked first. |
| P2 | Images: runtime Qt-supported formats | Reuse existing Plus Reference Image workflow and plane/size/embed semantics. Distinguish SVG geometry from SVG raster/reference intake. Do not guess the installed Qt codec list. |
| P3 | glTF `.gltf`, `.glb`; OBJ via BIM reader; `.dae`, `.3ds` | Treat tessellated scene graphs and materials as such; map transforms/hierarchy with explicit fidelity reporting. OBJ reader selection matters. Do not promise editable BRep solids. |
| P3 | PLMXML `.plmxml`, JT `.jt`, Assembly `.asmt`, IDF `.emn` | Preserve supported assembly/electronics graph semantics and source references; prove installed decoder availability. Specialist-only until qualified; a list of shapes is not assembly fidelity. |
| P3 | OpenSCAD `.csg`, `.scad` | Inspect native procedural feature/dependency graph and optional executable needs. Explicit frozen-shape conversion or qualified native-feature ownership; no silent loss of parametric behavior. |
| P3 | BIM `.ifc`, `.sh3d`; GIS `.shp` | Native/specialist document until semantic grouping, external dependencies, georeferencing and large coordinates are specified. Offer separate native document, not blind flattening into a Plus part. |
| P3 | Points `.asc`, `.pcd`, `.ply`, `.e57` | Point-cloud reference object category needs ownership/view support. No implicit surface reconstruction. Distinguish `.ply` point reader from mesh reader. |
| P3 | Spreadsheet `.csv`, `.xlsx`; material `.FCMat` | Non-geometric resource paths. Use separate native documents/resources until Plus ownership and formula/material dependencies are explicitly supported; do not place these into modeling History as shapes. |
| P3 | FEM meshes `.bdf`, `.dat`, `.inp`, `.med`, `.unv`, `.vtk`, `.vtu`, `.pvtu`, `.z88`; results `.frd`, `.txt`; FEniCS `.xml`, `.xdmf`; mesh YAML/JSON `.meshyaml`, `.meshjson`, `.yaml`, `.json`; optional VTK results `.vtm`, `.pvd` | Preserve analysis/mesh/result structures in native FEM documents. Add Plus support only with dedicated ownership and result lifecycle. The same extension can select different readers; `.dat` is also an airfoil format. |
| P3 | CAM `.nc`, `.gc`, `.ncc`, `.ngc`, `.cnc`, `.tap`, `.gcode` | Toolpath/native CAM document; no interpretation as part modeling history. Preserve units and machine/tool metadata. |
| P3 | Inventor `.iv`; VRML `.wrl`, `.vrml`, `.wrz`, `.wrl.gz` | Scene/reference content; qualify graph lifetime, placement and view-only semantics before Plus insertion. |
| Separate | `.py`, `.FCMacro`, `.FCScript`; third-party/new formats | Script execution retains its existing explicit action, never automatic staged geometry import. Unknown readers are blocked from Plus mutation with an explanation and separate native-document route where meaningful. |
| Not registered here | General PDF/Word documents and other attachments | Do not advertise them as CAD import. This request is interpreted as importing into FreeCAD documents; generic attachment support is a separate product decision. |

Sources: active registrations in `src/Mod/*/Init.py`, relevant `InitGui.py`,
`src/Gui/FreeCADGuiInit.py`, and dynamic image registration in
`src/Gui/StartupProcess.cpp`. Export-only extensions are not automatically imports.
The first dispatcher increment must refuse unqualified Plus insertions before
mutation, with a specific alternative; simply hiding filters leaves other routes open.

## 6. Implementation handoff and acceptance gates

| Work item | Files / responsibility | Exit evidence |
| --- | --- | --- |
| IMP-01 | Reproduce in isolated profile using generated STEP fixtures; inspect actual runtime registry and command routes. | Baseline orphan/blank-panel failure, reader options and created graph recorded without private files. |
| IMP-02 | `document.py` issue inspection plus `panel.py` independent recovery projection and diagnostics. | Valid rows remain; broken roots/cycles/deleted refs cannot blank/crash other branches; edit/save still reject corruption. |
| IMP-03 | `document_import.py`, new narrow intake/STEP adapter modules, `module_io.py`, required command routing only. | Atomic staged single/multipart STEP import with native reader and checked normalized graph. |
| IMP-04 | Shared task-panel STEP review adapter, naming/provenance and cancellation lifecycle. | Approved UI implemented with correct Done/Apply/Cancel, focus, errors and cleanup; no viewport redesign. |
| IMP-05 | STEP acceptance suite and qualified entry-point coverage. | Undo/Redo, reopen and downstream use pass; no staging references or unrelated changes. |
| IMP-06 | STEPZ, BREP, IGES and native-document regression qualification. | Per-reader evidence and clear unsupported cases; current component-file linking preserved. |
| IMP-07 | Mesh, drawing/airfoil, image adapters. | Type-specific preservation and unit tests; zero-mutation unsupported fallback. |
| IMP-08 | Specialist/import-resource families, in separate reviewed batches. | Native semantics preserved, supported capability advertised accurately. |

`IMP-02` and the dispatcher guard should land before broadening format support.
They prevent recurrence while later adapters are being qualified. Package tests
through the existing `src/Mod/FreeCADPlus/CMakeLists.txt`/test registration only
after coordinating with the feature implementation chat; do not overwrite its edits.

### Required STEP regression fixtures

- Single solid; multiple disconnected solids; face/shell/wire only; mixed compound.
- Nested assembly; repeated definition with different placements and face colors;
  shared shape links; LinkGroup output; native merge/reduce/link option combinations.
- Known inch/mm geometry with expected dimensions, bounding box, volume/area and
  placements; unsupported scale/mirror case. Match native translator precision,
  not a newly invented geometry tolerance.
- Names with spaces/Unicode, duplicates and catalog conflicts; uppercase extensions;
  empty/truncated/corrupt file; non-null invalid shape; source changed during review.
- Active domestic part, file Edit, nested occurrence and external defining file;
  different/absent Classic active Body; open task; pending unrelated transaction;
  read-only/unavailable destination; preexisting invalid document.
- Cancel at chooser/options/read/review; reader creates then throws; native abort;
  Apply twice; Apply then Cancel; multi-file B failure after A succeeded.
- Preserve preexisting object IDs, labels, topology, visibility, camera, selection,
  active context and preferences on every failed/canceled attempt. One Undo removes
  one accepted file; Redo restores its definitions, links, geometry and History.
- Save/reopen without source STEP present. Recompute and use imported faces/edges
  in representative sketch/fillet/Boolean/mesh workflows. Those references survive
  reopening and unaffected upstream edits; do not promise remapping across reimport.
- Inject unfamiliar object, missing view provider, deleted wrapper, broken external
  reference and dependency/ownership cycles: safe diagnostic rows and actionable
  logs; no automatic adoption; structural writes remain rejected.
- Verify every qualified entry point plus Classic nonregression. Log source reader,
  target defining file, operation phase and failed object without publishing private
  file paths. Reuse bounded local diagnostics and suppression.

### Review material and current verification limits

[Preview evidence and direct images](evidence/import-design-20261207/README.md)
contains a source-informed current failure reconstruction, proposed History recovery
and STEP review mockup. They use native Qt widgets with fictional records and
disconnected actions. They do not prove CAD import, native panel integration,
geometry preservation, rollback or recovery. No new FreeCAD build or runtime
regression suite was run for this planning-only task.

The main checkout was dirty with authorized concurrent work. A separate small
review repository was used, preserving the main source. Companion scope/freshness
checks and visual inspection cover only that fixture. UI approval is not recorded.
Future implementation requires approval of concrete current previews under the
workspace policy and an instruction to implement; this task expressly stops at
design/preparation. No approval is requested merely to finish this document.

Two relative guidance links in project AGENTS.md point to absent files at the
FreeCAD parent directory. The supplied global agreements and actual central
`__Apps/ai-instructions/CODEX_WORKSPACE_RULES.md`, `AGENTS_TEMPLATE.md` and
`APP_DEVELOPMENT_POLICY.md` were read instead. This did not block the design.
