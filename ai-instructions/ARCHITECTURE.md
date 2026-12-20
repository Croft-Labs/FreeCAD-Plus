## Part numbers and component columns — December 14, 2026

[part_identity.py](../src/Mod/FreeCADPlus/freecad_plus/part_identity.py)
owns the read-only, hidden decimal PlusAutoNumber, the native App::Part Id
used as Part Number, and the display name. The name follows the native Label
unless a duplicate needs an independent PlusPartName entry in the native
metadata map. Do not use a name or a part number as a link key. Split file
and occurrence IDs retain their existing storage roles. An independent copy
receives fresh identifiers. An extra placement retains the original part.

A legacy part without metadata derives its key deterministically from the
document UUID, native object name and part UUID. Merely viewing the columns
does not write CAD files. An explicit renumber records that key on the part.
A profile-local SQLite ledger retains normalized number reservations for
earlier saved states and Undo. The primary key on the normalized number
prevents conflicting assignments across saved parts within that profile.
Existing independent libraries meet at import or save. No central server
or synchronization between profiles is involved.

[component_columns.py](../src/Mod/FreeCADPlus/freecad_plus/component_columns.py)
orders sibling rows during reconciliation. Logical index 0 still holds
the label and row reference. The header displays index 1 first for the part
number. This keeps selection and occurrence references independent of order.

# Component/document architecture

## Design layers

Each defining file can store a versioned `PlusDesignLayers` JSON catalog on
the file root. Independent objects carry a `PlusLayerId` string. The keys
are opaque and local to that catalog. Absent metadata and unknown assignment
keys resolve to Base. Reading an older document adds no properties. Both
properties are hidden, use NoRecompute and add no dependency links.

`layers.Catalog` resolves native ownership, including separately layered
sketches and the result family of a multi-solid Extrude. New units take
the active layer before their native creation transaction closes. The view
filter combines layer masks with existing component, construction and task
masks for each occurrence. It writes no visibility flags. The dock uses
the edited definition's document, including inside a shared assembly view.
See [validation and scope](evidence/design-layers-20261214/README.md).

## Legacy conversion

`legacy_split.convert` reads the saved import graph and builds a separate
dependency order for definitions. The lookup key combines canonical
source path, document UUID and native object name. A synthetic assembly
uses the file root as its source key. Each output starts as a private
native snapshot. Rebind its children and supported promoted clones before
removing unrelated ownership trees. Preserve object names and IDs for
history, expressions and constraints. Reuse the independent copy service
to give local dimension metadata the new document identity.

After closing all writers, move the package and verify it under a different
path. Recheck identities, catalogs, shapes, meshes and source hashes, then
publish the whole directory. See [legacy conversion](PARTS_COLLECTIONS.md#legacy-conversion).

## Independent file operations — December 14, 2026

`file_actions.create_part` shares the exclusive creation path with
`create_linked_file`. The standalone call has no host. `independent_files`
opens a collection as an index and verifies a selected part again at
native restore. Copies use a private native snapshot. The service edits
only that snapshot, validates the resulting dependency graph and reopens
the output to check objects, placement targets and attachment text before
publishing. Collection copies rebase direct references to the new owner.
Nested references still belong to their existing child collections.

The native GUI assigns each loaded document a transient session number.
Queued orphan cleanup checks that number before closing an unreferenced
hidden child. Saved UUIDs and names can recur during the same event loop.
Session numbers never enter files. See [independent file operations](PARTS_COLLECTIONS.md#independent-file-operations).

## Collection membership — December 14, 2026

`collection_store.py` reads and writes ordered, schema 1 `.cadcol` snapshots.
It resolves owner-relative references by canonical path and verifies every
expected identity. The resolver visits a shared collection once per request.
It checks the proposed owner before writing and isolates cyclic groups in
damaged graphs. Native part preflight ends the membership traversal at a part.

`collection_links.py` reads optional groups on demand. It writes only the
schema 11 owner's `PlusCollections` text, with native Undo support. No group
enters `Imports`, creates a component link or changes the assembly graph.
See [collection membership](PARTS_COLLECTIONS.md#collection-membership).

## Single-tab storage — December 14, 2026

`View3DInventor::onMsg` asks `single_tab.save_target` to resolve an explicit
`PlusEdit` context for Save. The native GUI document performs the write.
Only schema 11 redirects to an external owner. The view keeps its native
transaction group and Undo/Redo order. The application observer waits for
group completion before recomputing the active split assembly.
`document.refresh_restored` also refreshes external clones after validation
on normal and relocated opens. See the [command rules](PARTS_COLLECTIONS.md#single-tab-editing).

## Parts and collections — December 13, 2026

The [file contract](PARTS_COLLECTIONS.md) defines native split storage,
the separate collection format and the distinction between direct component
links and optional Parts organization. Phase 3 enables explicit schema 11
creation in source and preserves the schema 10 default. File validation runs
on native open and save paths. Panel refresh and in-memory transactions
use naming checks without reading the archive graph on every edit.

## Versioned files and scoped identity — November 29, 2026

Two differently named files may retain the same saved UUID (for example, v02 and
v03). A UUID alone is not a globally unique lookup key among loaded documents.
`document.check_open_paths` enforces case-insensitive filename uniqueness across
open paths and incoming dependency graphs. `check_open_graph` additionally rejects
an existing path whose live UUID disagrees with its saved archive.

Native links retain their target paths and expected UUIDs. `external` validates
those pairs, actual document/path cycles, unique catalog targets and the existing
part-name scope. It does not reject UUID reuse across different file paths.
Recovery reuses only exact-path loaded documents. No source identity is rewritten.

Quantity metadata remains document-local: explicit owning context wins, otherwise
the active document disambiguates. Unscoped ambiguous resolution fails. Inline
editor pins and copied metadata include native document identity. Assembly
bookmarks add an optional fourth file-path element to existing references; old
three-element references resolve relative to their host. External bookmarks use
their explicit file, preventing another revision from being selected.

See [native acceptance and installation](evidence/versioned-files-20261129/README.md).

## Deferred dimension errors — November 29, 2026

`task_status.DimensionError` owns the presentation of pending validation errors
for the shared `dimension_formula.Editor` and `sketch_dimension.Editor`. It hides
messages during focused editing, checks focus again on queued blur/completion-popup
hide, and reveals errors on real blur or explicit confirmation. Focus re-entry
hides an existing message; valid evaluation discards it. The existing validators,
`_formula_error`/valid state, disabled acceptance and transaction paths remain
authoritative. No document or preference state is added. Queued error scrolling
ignores hidden labels, and destroyed-editor callbacks are safe.

See [tests and installed screenshots](evidence/dimension-errors-20261129/README.md).

## Sketch edit recompute deferral — November 29, 2026

`App/DependentRecompute.h` exposes a transient edit-session gate implemented in
`Document.cpp`. It holds native weak references to active roots, derives their
complete incoming dependency closure (including external links) on each recompute,
and excludes those downstream objects from execution and touched-flag clearing.
Direct and forced recomputes honor the same gate; the edited root and unrelated
objects remain eligible. No properties, read-only state, serialized freeze flags
or preferences are changed. Native deletion invalidates weak roots automatically.

`ViewProviderSketch` enables the gate after successful editor entry for Plus
component documents, releases it before exit recompute, and removes it on view
provider destruction. Exit recomputes the source and open dependent documents,
honoring manual recompute freeze. Classic documents retain native live updates.
Normal feature validation remains active after exit; temporary open profiles do
not replace last valid downstream geometry while the user is drawing.

See [acceptance evidence](evidence/sketch-deferred-20261129/README.md) and
`TestSketchDeferredUpdates.py` for editor, geometry, Undo and persistence coverage.

## Assembly visibility gates — November 28, 2026

`assembly_visibility.AssemblyTree.drawBranches` paints the active root eye in the
native disclosure gutter using the current style and palette. The root keeps its
normal child layout; no DontShowIndicator workaround or floating overlay is used.
The inline delegate retains existing child-eye positions. Collapse guards plus
refresh attachment keep the root expanded through keyboard and bulk actions.

The existing `display` self/child flags remain the only saved visibility state.
Ancestor hiding gates native component scene paths; it never recursively rewrites
child flags or maintains a separate restoration snapshot. The legacy
`protected_path` argument now identifies the selected assembly route whose self
visibility must be honored, rather than a force-visible exception. Explicit Hidden
also gates the route into Edit. Existing Part Type admission behavior is retained.
Unused/isolated preview switches respect the definition's saved visibility.

Eye/menu metadata resolves inherited hiding from the displayed ancestry and the
selected root's outer occurrence route. Disabled descendants name their blocker;
root and child changes use existing defining-file visibility transactions and
Undo. Native Visibility, geometry, identities and placements remain untouched.
See [acceptance evidence](evidence/assembly-visibility-20261128/README.md).

## Independent part copies — November 28, 2026

`appearance_ui.parts_menu` dispatches the single-definition Parts action through
`part_copy.show` and `part_copy_ui.CopyPartDialog`. The panel's bound host determines
destination even while editing an imported definition. A modal name-only draft
creates nothing until acceptance; shared naming, transaction and source identity
guards are reapplied at that point. Completion refreshes/selects the new Parts row
without changing active edit context or assembly membership.

`file_actions.copy_parts` is the shared independent graph-copy service. Optional
`name` gives one selected definition a requested label and reserves that label
before naming copied dependencies. `collect` discovers the definition closure;
native `copyObject` supplies editable geometry, link/expression remapping and an
explicit source-to-copy map. No copied native dependency may leave the created
graph. The new definitions and names commit in one transaction; invalid recompute
or metadata errors abort everything. Materials are restored after recompute, with
Body containers before individual features. File import/bake callers retain their
existing interfaces and semantics.

`part_copy.remap_metadata` rebases Plus quantity bindings, presentation references,
nested pattern/transform recipes and Boolean visibility snapshots. Copied variables
receive fresh UUIDs and unique document-level display names while native properties
and expressions remain editable. Transform output groups receive independent IDs.
Native sketch geometry identities remain intact. Stored transform recompute checks
owned predecessors directly rather than consulting ambient Edit context; creation
and interactive selection continue through strict occurrence admission.

Unsupported/incomplete saved references and pending quantity drafts fail atomically;
there is no silent baking fallback. The scoped copy tests cover supported native
and Plus histories, not arbitrary third-party Python proxies. See
[delivery evidence](evidence/part-copy-20261128/README.md).

## Combined solid Boolean — November 28, 2026

`boolean.py` evaluates complete component-owned solids through native shape
Booleans. Intersection folds common across every operand; Subtract cuts all
tools; Union multi-fuses them. Refine and nonnegative native fuzzy tolerance are
explicit. Canonical occurrence admission precedes whole-solid normalization;
stored links retain exact predecessors and execute outside the active Edit context.
No foreign geometry is silently transferred, and ambient active Body is irrelevant.

One `PlusBooleanVersion=1` feature stores target/tools, options, quantity bindings,
output count and component-frame pieces. Each solid occupies its own native Body;
secondary features link to the primary recipe and reopen its editor. Body-local
conversion bakes rigid placements. Overlap/proximity matches outputs across edits.
Count-changing edits preserve the primary identity and refuse to remove bodies
with downstream references. A count change during source recompute clears stale
outputs and asks for an explicit edit to reconcile the bodies.

Source results remain in History. Visibility consumption is transactional; Keep
tools exposes local tools. Removed inputs restore their saved display only when
another Boolean does not still consume them. Preview hiding uses shared transient
display services and Cancel restores authored visibility/materials. Existing
native Boolean graph ownership remains unchanged.

`boolean_task.py` shares the Extrude task lifecycle and collector infrastructure.
Native Part and PartDesign command bridges route Plus solid operations; the
immediate-operation naming adapter hands those commands to the combined task.
Non-solid selections and ordinary documents retain native paths. Section is
unchanged and recorded as a future modeling feature in the roadmap.

## Combined Fillet & Chamfer — November 28, 2026

`dressup.py` evaluates native `PartDesign::Fillet` / `PartDesign::Chamfer` snapshots
in `extrusion.kernel_document()`. Native Base edges/faces, UseAllEdges, Radius,
three ChamferType modes, Size/Size2/Angle, FlipDirection and Refine own geometry
semantics. Resolve mapped references against the exact source shape before making
the isolated snapshot. Existing native objects and geometry code are unchanged.

New `PartDesign::FeatureAddSubPython` objects persist `PlusDressUpVersion=1`,
`ProfileReferences`, `Target`, `DressUp_*` settings and `DressUpError`. The shared
save/execute lifecycle handles transactions, stable identity, source-local versus
component coordinates, downstream references, retargeting and Undo/Redo. Stored
reference evaluation checks ownership without requiring an active edit context;
interactive picks still enforce occurrence eligibility and History predecessors.

`dressup_task.DressUpTask` reuses shared quantity/formula fields, temporary target
presentation, overlays, result naming and task teardown. It replaces Extrude's
operation/profile controls with the approved two-operation, one-solid collector.
Manual preview changes clear stale results; acceptance always evaluates current
inputs. `PlusPreferenceDecimals` enables preferred literal display without
reducing stored precision. Native creation commands dispatch to this task only
for Plus documents, while saved native dress-ups retain their native editors.
See [verification](evidence/fillet-chamfer-20261128/README.md).

## Combined Helix — November 28, 2026

`helix.py` evaluates native `PartDesign::AdditiveHelix` snapshots in the shared
scratch document, retaining the upstream path, profile frame, Frenet pipe,
conical/spiral rules and tolerance. The native hidden `MakeSolid` property defaults
true for legacy compatibility. Its false branch sweeps one wire without capping
or solid Boolean work; Plus evaluates each sheet wire separately. No native
feature is converted. Plus applies explicit-target New/Add/Subtract and outside
intersection through the shared geometry/history lifecycle.

New `PartDesign::FeatureAddSubPython` features store `PlusHelixVersion=1`,
`ProfileReferences`, `Target`, `AxisReference`, `Helix_*` values and `HelixError`.
Recompute validates stored ownership without requiring an active component edit
context, including imported owners. New picks still require canonical editable
references and predecessors. Shared save/edit retains identities and downstream
links; previews use isolated native evaluation and restore visibility on Cancel.

`helix_task.HelixTask` uses shared `QuantityNumber` storage (15 decimal places),
unit presentation metadata and formula bindings. The opt-in
`PlusPreferenceDecimals` field property initializes visible literal editors with
the preferred decimal display. Extra precision and saved expressions remain
editable. `repr` supplies shortest round-trip fallback text instead of binary
padding; default decimal formatting is independent of stored values.
Dimension action wrapping obtains the QWidget layout through the Qt base accessor,
because collapsible task sections expose a `layout` attribute instead of a method.
See [build, runtime and compatibility evidence](evidence/helix-20261128/README.md).

## Combined Sweep — November 28, 2026

`freecad_plus.sweep` constructs native `Part.BRepOffsetAPI.MakePipeShell` snapshots
in the component frame. Closed planar solid profiles support corresponding hole
wires, subtracted from the outer swept solid. Sheet profiles may be open/closed;
the kernel is left uncapped. Matching wire counts are required for Multisection.
Path graph validation rejects missing/disconnected/branched/duplicate paths. Native
shape validity and one-solid/Boolean-contact checks reject degenerate output.

New `PartDesign::FeatureAddSubPython` features store `PlusSweepVersion=1`, ordered
`ProfileReferences`, `PathReferences`, `AuxiliaryReferences`, `Target`, hidden
`Sweep_*` settings and `SweepError`. Path links are native global subelement lists;
flattened role/index keys only exist in task/evaluation dictionaries. Shared save
hooks persist list-valued engine links and hide consumed sketches inside the existing
transaction. Shared feature execution preserves Body/component placements, appearance,
stable identities, undo and downstream named references. All sources must be owned
predecessors; stored external-source recompute does not require an active edit context.

`sweep_task.SweepTask` reuses shared Extrude lifecycle/target presentation and Loft
section reordering/change handling. Separate path collectors retain selection intent.
Native Additive/Subtractive Pipe creation dispatches to the combined task only in
component documents. Existing native Pipes keep native editing. Plus ribbon/task
cards use one Sweep entry, while Classic labels and ordinary documents stay native.
See [validation evidence](evidence/sweep-20261128/README.md).

## Variable rename identity contract — November 28, 2026

Variable UUIDs and their immutable native VarSet property paths are the stored
references. Editable names are presentation aliases. Registry source formulas,
dimension metadata, native expressions and pattern recipes use canonical property
paths; renaming does not replace properties or rewrite evaluated expression bindings.

The shared variable registry observer refreshes open dimension, sketch and variable
editors after committed renames and Undo/Redo. Editors compare rows by UUID before
translating displayed tokens, so reusing or swapping names cannot retarget a draft.
Unbound dimension editors retain their original document context. Pending drafts
can rebase name-only changes; concurrent value/type/notes/deletion edits and conflicting
renames still block acceptance. Invalid, duplicate and unit-symbol names are rejected
before mutation. Popup sibling editors receive the same identity snapshot once.

Native Properties `toString` methods resolve aliases only for presentation in Plus
mode. Native binding getters, evaluation and serialization remain canonical. A queued
viewport update refreshes non-editing cells without writing property values.

## Single dimension expression editor — November 28, 2026

The visible `variable_ui.Formula` owns every Plus length/angle draft, including
sketch datums and native Properties. The retained native quantity control is a
backend adapter; fx changes only presentation height. `dimension_expression`
evaluates with the native expression engine, qualifies dimensionless results using
the current field unit, and keeps canonical authored text separately from the
evaluated native expression. No custom arithmetic evaluator is introduced.

Optional `entered` and `saved_expression` keys extend existing quantity references.
`entered` preserves source formatting using stable variable property paths;
`saved_expression` verifies that Properties/sketch presentation metadata still
matches the native binding. Legacy references fall back to their existing expression.
All explicitly entered literals/calculations use the same native binding path.
Initial untouched quantities retain precision and do not gain spurious bindings.
Sketch acceptance saves presentation/reference metadata inside the native datum
transaction. Existing unit metadata and parametric recipes remain compatible.

Show events decorate new controls before initial focus; already focused legacy
controls still defer wrapping until genuine blur. Native programmatic reset/prefill
values synchronize without replacing a bound property's expression or active draft.
Properties lays out its row after delegate registration, and suppresses the old
numeric commit path in both compact and expanded presentation. Immediate commands
such as Move still consume evaluated quantities rather than introducing new features.

## Trim & Slice paired outputs — November 28, 2026

`trim_body.Trim` retains the existing `TrimTarget`, `TrimTools` and `TrimSettings`
contract; the optional `keep_both` recipe key defaults to false for legacy files.
Both mode adds a second component-owned PartDesign Body containing `SliceSide`,
whose `App::PropertyLinkGlobal TrimSource` references the primary Trim feature.
There is no reverse dependency: the primary's InList discovers its second output.
The primary owns quantity bindings and settings; the secondary evaluates the other
side from that same recipe. Reverse affects only one-side mode. Both feature
shapes use their own Body frame. A failed primary recompute explicitly clears its
paired feature because FreeCAD skips recomputing dependents of failed features.

Creation, in-place editing, result labels and mode conversion use one document
transaction. Either output routes to the primary's task. Converting to one side
rejects outside consumers of the second Body/feature/frame and later owned
features before native Body deletion; protected frame deletion stays native.
Saved properties and proxy identities are additive; no document schema increment
or old-file rewrite is required. See [verified behavior](evidence/trim-slice-20261128/README.md).

## Associative sketch patterns — November 28, 2026

`sketch_pattern_linked.py` extends version-1 `PatternDefinitions` with explicit
`behavior=linked`; existing records keep their constraint behavior. Persistent
geometry facade IDs and instance slots retain surviving output references.
Generated geometry carries the serialized `PatternGenerated` geometry-mode flag.
`Sketch::setUpSketch` puts those parameters in its fixed set without adding Block,
coincidence, equality, dimension or other substitute solver constraints.

`SketchObjectPatterns.cpp` invokes a synchronous dependency plan during native
solve and drag. Driving constraints connect editable source components; generated
copies and downstream components form an acyclic graph. Solve each editable phase,
generate exact transformed curves, then solve dependent geometry. Retain native
diagnostics and reference dimensions; commit geometry only after successful phases.
Source/copy feedback and independent driving constraints on generated copies fail
explicitly. Temporary drag regenerates from the saved origin each frame.

The native Elements row uses the saved recipe. Viewport icons are display-only
constraint facades; picking maps to actual generated edges and double-click opens
the saved group. Display indices never enter constraint-edit commands. Removing a
source, direction, partial group, or referenced instance is guarded before mutation.
Whole-sketch consumers remain supported; deleting outputs used by explicit LinkSub
consumers is conservatively refused. Legacy conversion and Make independent each
use one Undo transaction and preserve original source constraints.

Advanced options and Make independent share a horizontal action row. Advanced
Cancel discards drafts; Apply resets picks and defaults to Linked. Old recipes are
converted only on explicit mode choice and Apply. No document observer or iterative
recompute feedback loop implements the geometry dependency.

## Plus icon and Windows association — November 25, 2026

`freecad-plus.svg` is the approved lower-right green-plus overlay, separate from
retained Classic resources. Native AppIcon configuration, QRC and Plus catalog/file
rows resolve that name. `.cadprt` receives it explicitly in FileIconProvider;
Classic thumbnail/fallback behavior is unchanged. `build_plus_icon.py` renders ten
transparent PNG frames into the ICO used by GUI/CLI executable resources and the
installed `FreeCADPlus.ico`. CMake tracks explicit RC dependencies on the ICO.

The opt-in Windows registration script writes only current-user `.cadprt` and
`FreeCADPlus.Document` values, with a backup snapshot, quoted open arguments,
optional portable user configuration and shell cache notification. It does not
modify protected UserChoice, Classic associations or existing shortcut launch
settings. No document schema/identity change is involved. See
[installed checks](evidence/plus-icon-20261125/README.md).

## Parent-owned Clone and Extract geometry — November 25, 2026

Schema 8 permits explicit derived geometry; schemas 1–7 remain readable. The first
Clone/Extract transaction lazily upgrades older documents and Undo restores the old
schema. `display.enable` preserves newer schemas rather than resetting them to 5.

`derived_geometry.py` stores a versioned operation/kind, native PropertyLinkSubGlobal
Source and PropertyXLink SourceObject identity. Clone Source starts at one direct
child App::Link and ends at an entire owned BRep object, sketch or plane. Ownership
traversal may cross native Body/Boolean containers but never another component link.
Exact source identity prevents deletion/name reuse from silently rebinding. Extract
stores a face reference on a parent-owned object, retaining native topology mapping.
Missing sources/topology clear the result and report a repair error. Native topology
mapping applies; this is not a replacement geometry-matching system.

Solid results are native PartDesign::FeaturePython objects in internal Bodies;
surfaces/planes and whole curve/point objects are Part::FeaturePython results.
Sketcher::SketchObjectPython contains only nonconstruction source geometry, with no
copied driving constraints. Native Sketcher execute builds its Shape. Body geometry
is transformed into its native container frame; sketches also account for consumed
Body placement. Source geometry and defining operations remain untouched. Native
features and Booleans consume the resulting geometry normally. History Edit and
view-provider double-click reopen the shared source editor without replacing identity.

Runtime and archive catalog validation permit one narrow foreign dependency: a
marked Clone's exact SourceObject owned by the definition of its direct child link.
Archive preflight validates the saved occurrence and ownership route against declared
imports before restoration. Raw cross-file modeling inputs remain rejected. Native
copy/export remaps both properties into the independent destination. No parallel
geometry history or label-based source lookup is serialized.

`clone_task.py` binds the original view/edit context and result identity, observes
native selection with original Shift intent, and renders unpickable Coin previews.
No preview objects or Undo transactions are created. Creation batches all results in
one defining-document transaction; editing permits one same-kind source and rejects
self/downstream/forward references. Recompute on update pauses preview only. The
same controls handle missing-source repair. See [native evidence](evidence/clone-extract-20261125/README.md).

## Component names across imported catalogs — November 25, 2026

`naming.py` compares NFC-normalized, stripped, casefolded definition labels.
Scopes contain domestic definitions plus transitive Imports, including unused
definitions; identity deduplicates diamonds and repeated placements. Loaded
reverse importers participate in source creation, rename, import and save checks.
Unrelated open files do not share the scope. Diagnostic filenames expand to paths
when basenames would be ambiguous. Assembly labels retain their actual source stem.

Hierarchy create/add/rename, batch import and independent-copy preflight share this
service; new-part suggestions reserve the same names. Transaction completion
validates naming as well as native ownership. Rename preflights its new name and
permits incremental repair of older conflicts without requiring all conflicting
definitions to be renamed atomically. Native Label edits are observed and restored
to their old label on conflict; restore/Undo/Redo are not rewritten by the observer.

Native Document Save/Save As/Save Copy call the same validator, including a check
before Save As changes filename/label. Classic documents bypass it. Existing
conflicting files remain structurally navigable and show existing panel feedback;
save is blocked until repaired. A source change made while an importer is closed
can only be checked when that importer reopens. No closed-file global registry or
silent source rename is introduced. Independent export keeps its existing detached
copy behavior, now with normalized unique destination labels.

No schema or persisted identity changes; no new layout or dialog. See
[native validation and delivery](evidence/component-names-20261125/README.md).

## Native document formats and Classic conversion — November 25, 2026

`App/DocumentFormat.h` classifies Plus from the component-document marker and
normalizes native filenames to `.cadprt` or `.FCStd`. App Save As/Save Copy use
this rule; ordinary Save refuses a mismatched suffix. GUI saves use corresponding
filters, including Save All and close-time saves. When normalization changes an
existing destination, the GUI asks about the corrected target before replacement.
Presentation mode is not format authority.

`file_workflows.py` inspects archive metadata before selecting the Plus loader,
explicit Classic conversion, or extension repair. It preserves source archives
and live source edits, uses exclusive publication, and rejects existing targets.
The existing converter retains its bounded native Body/Part hierarchy/shared-link/
Boolean/primitive coverage; unsupported structures remain explicit errors, never
automatic geometry fallback. A corrected Plus copy receives a new file UUID and
retains native object/history identities.

Native Open and Classic import into Plus disable the enclosing automatic
transaction guard so conversion can commit its new document before saving. Source
choosers restore the original active document and close only newly created unused
documents. Add existing still places only upon its separate Add action. Save As
recalculates Plus external XLink paths against the new directory, including when
the destination does not yet exist. Save Copy retains the original document
filename and writes absolute external paths into the copy. Linked dependencies
are not made independent; component export remains the independent-copy workflow.

See the [owner workflow](ui-ux-specs/COMPONENT_PANEL.md#classic-and-plus-file-formats--november-25-2026)
and [acceptance evidence](evidence/file-formats-20261125/README.md).

## Part-owned native assembly constraints — November 25, 2026

`constraints.py` owns the Plus adapter; `constraint_task.py` subclasses the native joint
editor. Native joint and Solve command entry points route Plus documents through the
panel's selected assembly, not ambient active Part/Body. Ordinary documents retain
their existing routes. Constraint edits use the joint's saved owner, including when
its row is nested below the active assembly.

Schema **6** permits one backing `Assembly::AssemblyObject` in an `App::Part`
definition's Group. Its hidden `PlusAssemblyOwner` back-reference avoids a native
dependency cycle. It owns one `Assembly::JointGroup` and native `App::FeaturePython`
joints with the upstream Joint/ViewProviderJoint proxies and component-rooted XLinkSub
references. Child App::Links remain in their original part, with their original IDs
and placements. The backend is not a catalog definition or History feature. Native
GeoFeatureGroup flattens joint membership; `owned_children` visits each joint through
the collector once instead of counting the flattened membership twice.

Schemas 1–7 remain readable; new files now use schema 8 (derived geometry above).
Older files upgrade to at least schema 6 lazily in
the first constraint's transaction; Cancel/Undo restores the previous schema and graph.
Validation checks the fixed backend placement, unique ownership/collector and allowed
local reference roots. Native save/reopen supplies persistence; no parallel graph or
serialized placement cache is introduced. References to existing external components
are rooted at domestic App::Link occurrences, so solving changes the owning file's
placements without modifying the external definition.

The native solver treats the owning part's origin and own non-link geometry as fixed
in that part's local frame. No child GroundedJoint is created. Disconnected islands
receive a numerical reference at a member's current placement for that solve only;
the reference is not stored or reported as a grounded child. Native equations still
solve the island's internal relationships. Before publishing placements, evaluate
both active and removed redundant native equations (residual tolerance 1e-7), reject
inconsistent/malformed constraints, and check stationary geometry. Consistent redundant
equations remain allowed. Recompute reports failed Plus solves. These changes are
guarded by the native solver's verified Plus owner; Classic solving is unchanged.

Presolve and joint markers use component-rooted placements when given the Plus solver,
without pulling a containing occurrence/file transform into the local calculation.
The established coordinate graphics are unchanged. Each nested part solves its own
constraints; changing the navigation root never resets any persisted placement.

The native editor retains its controls, selection observer and connector calculation.
The adapter supplies the explicit solver/view and owns a single native transaction,
context checks and shared TaskStatus errors. Assembly projection inserts a real
collector before child links, only when nonempty; row keys include occurrence routes.
See [native acceptance and delivery](evidence/assembly-constraints-20261125/README.md).

## Add Component child placement — November 24, 2026

November 26 extension: the toolbar entry points and Parts context action resolve
Edit's component, traverse active-assembly definition membership, and offer a
cancel-default assembly-switch prompt when outside it. The prompt rechecks the
captured Edit token and assembly before changing only transient assembly context.
Parts actions revalidate captured rows, then pass their definitions into the shared
instance task. The task also rejects a changed active assembly during creation.
Low-level hierarchy APIs retain their noninteractive behavior.

Placement display copies the native component view-provider graph, retaining its
draw-mode switches, true edges, source colors and internal placements. Only copied
ShapeMaterial nodes receive a transparency floor of 0.5. The overlay is unpickable;
draw-style QAction signals schedule a refresh after native mode updates and are
disconnected on task cleanup. Source materials and document objects are untouched.
Native Hidden line renderer artifacts remain outside this correction. No schema
or serialization changes are required.

`component_add` owns the always-open Plus toolbar menu and separate existing/new
pickers. Its acceptance token captures host document UID, native view, edited
definition identity and occurrence route. Acceptance rechecks the live context,
pending native tasks/transactions and chosen object identity. Assembly navigation
is never used as placement ownership. Standalone `hierarchy.new_part` is unchanged.

`hierarchy.add_child` preflights labels, definition membership and nesting, then
creates one native App::Link at identity local placement. New-definition creation
or required saved-catalog registration shares that same defining-file transaction.
Its low-level creation/placement helpers are also used by existing definition and
clipboard services. `external.prepare_import` extracts the existing read-only
saved-file/UID/file-DAG preflight; catalog-only Import retains its own transaction.
Rejected operations create no objects/Undo entry; native transaction abort removes
all partial definitions, origins, links and import metadata on failure.

Both component and file cycles are blocked. Component checks traverse every link,
including hidden, Reference and Excluded branches. The picker disables invalid
choices with a reason and repeats validation at acceptance. External Add targets
the edited component's defining file; loaded but unimported sources require saved
`.cadprt` files and are never silently saved. No schema/native binary changes.
The global native New Assembly/Insert commands remain available to Classic;
the Plus ribbon removes New Assembly and substitutes the approved Add menu.
See [native checks and screenshots](evidence/add-component-20261124/README.md).

## Active assembly navigation — November 24, 2026

`freecad_plus.assembly` resolves loaded Plus catalogs, counts nested instances and
stores the last explicit choice in local FreeCAD workspace preferences, keyed by
document UID and source UID/object name/native ID. This is not a portable document
default or a schema migration. Per-view panel state keeps the current assembly
separate from the edited definition/occurrence. Initial state recalls a valid
choice or uses the initially edited part. Deleted/closed roots clear the tree.

Assembly projects one selected definition and its existing App::Link descendants;
the native file container and catalog remain unchanged. A placed root retains its
real native route. An unplaced root uses definition-relative selection paths and
validated anchor identities. Editing its child uses explicit detached definition
isolation, even if that definition also has unrelated placements. Existing strict
unused-model callers retain their default placement guard. Open in new window
supports the same detached context. Edit routing from Parts searches the complete
file graph, not only the currently projected assembly subtree.

Loaded-file selection does not import or place anything. Editing a selected part
from a loaded but unimported file activates that source file's native tab; imported
definitions retain their existing host-file editing behavior. Assembly selection
is navigation state; viewport display remains governed by existing Edit/isolation
rules. There is no geometry, visibility, membership, transaction or native binary
change when selecting an assembly. Counts include all nested instance occurrences,
skipping Reference/Excluded branches irrespective of Shown/Hidden state.

See [owner specification](ui-ux-specs/COMPONENT_PANEL.md#active-assembly--november-24-2026)
and [native validation and known baseline failures](evidence/active-assembly-20261124/README.md).

Status: G1.6b domestic/external unused-model editing validated in the native development build, October 10, 2026.
The native service module and panel foundation are opt-in; the complete panel, broader conversion and later Group 1
behavior below remain target design until their roadmap stages are completed.
Engineering choices below implement confirmed behavior; they do not approve
DOCX candidates or restore archived Plus code. The [component specification](ui-ux-specs/COMPONENT_PANEL.md)
owns UI requirements; [the roadmap](DEVELOPMENT_ROADMAP.md#group-1--component-panel-and-document-structure)
owns implementation order and acceptance status.

## Sketch Pattern — November 24, 2026

The existing `Sketcher_Translate` command opens `DrawSketchHandlerPattern`, which
owns the native tool lifecycle, selection callbacks, temporary geometry drawing
and document undo/redo connections. A widget-owned action bridge hosts
`freecad_plus.sketch_pattern_task`; there is no global pattern observer or polling
timer. Queued Done callbacks are guarded by the widget and cleared on tool teardown.
The ordinary sketch panels share Mirror's exact visibility save/restore path.

`freecad_plus.sketch_pattern` evaluates independent extents and arbitrary local
directions, composes rigid rotations/translations, and writes native geometry and
transferable constraints inside a document transaction. Optional relative
dimensions use native point offsets, construction radii, equality and angular
constraints, retaining source degrees of freedom. Internal aligned geometry supplies
ellipse/spline anchors. Redundant newly derived equations may be omitted; source
constraints are never removed. The earlier compatible-symmetry solver correction
continues to handle genuine symmetry redundancy and preserve real conflict errors.

There is no custom persistent pattern object or new file schema. Input references
are evaluated at Apply; native sketch output, construction helpers and dimensions
remain editable with existing Sketcher tools. See [acceptance and delivery](evidence/sketch-pattern-20261124/README.md).

## Unified Loft — November 23, 2026

`freecad_plus.loft` evaluates ordered section snapshots with native PartDesign Loft
for solids and native Part Loft for uncapped sheets. Profiles may have corresponding
multiple wires, including solid holes; vertex endpoints retain native geometry rules.
Preview uses temporary documents/shapes and never writes feature objects. Booleans
consume the explicit current target; non-intersection/no material change retains the
tool for invalid-color display. No Classic active Body is consulted.

New saved `PartDesign::FeatureAddSubPython` objects carry `PlusLoftVersion=1`, ordered
`ProfileReferences`, `Target`, hidden `Loft_*` settings and `LoftError`. Shared
`extrusion.save_feature` preserves identity, transactions and Body-local transforms;
all consumed sketches are hidden without moving their ownership/history position.
Recompute validates saved ownership independently of the currently edited view.
Topology names include all ordered source IDs. Existing native Lofts retain native
identities, properties and editors; no automatic conversion occurs.

`loft_task.LoftTask` reuses target presentation, admission, History/eye controls,
preview and creation/edit lifecycle from `ExtrudeTask`, adding an ordered collector
and Loft options. Native Additive/Subtractive Loft commands dispatch to Add/Subtract
for component documents. `FreeCADPlus_Loft` starts New and serves the combined Plus
task entry/ribbon action. Native legacy documents bypass the new dispatch. Single,
multiple-sketch and binder task watchers retain Classic entries and choose combined
Loft labels in Plus mode. The selection-list font/style resize callback is now
bound to its Qt owner so closing a task cancels pending resize work.
See [native acceptance](evidence/loft-20261123/README.md).

## Component routing authority — November 23, 2026

The edited Component and explicit inputs/targets define Plus operation ownership.
Native `pdbody` is never a user prerequisite or implicit target for migrated commands.
Shell resolves its Body from the selected feature before the shared admission check,
and leaves native active-Body state unchanged. Empty selection in Plus receives
explicit selection guidance. Extrude/Revolve dispatch always opens the shared task
in Plus documents, including older Body-owned sketches; legacy documents bypass that
bridge. New Sketch, Plane, datum Line/Point and Thicken already resolve the component
through their shared services. Native editor adapters may derive a Body from an
explicitly resolved feature, but must not use ambient Body state as routing authority.
See [repair acceptance](evidence/shell-routing-20261123/README.md).

## Thicken and Shell integration — November 23, 2026

`freecad_plus.thicken` evaluates native filled offsets and shares `extrusion.save_feature`
and the `Extrude` proxy's Body-local output conversion. `PlusThickenVersion=1`,
`ProfileReferences`, `Target` and hidden `Thicken_*` settings preserve native links and
identity. `Thicken.evaluated` checks recorded owned inputs independently of active
view; interactive `validate` retains canonical occurrence admission and strict History.
`thicken_task.ThickenTask` specializes the common collector/task lifecycle and keeps
its geometry-specific controls separate. `Plus_Thicken` registers at GUI startup.

The native Shell command keeps `PartDesign_Thickness` and `PartDesign::Thickness`.
It rejects non-solids before opening a transaction, and checks actual edit-provider
entry before retaining a newly created feature. Initial entry exceptions/declines
abort only its own operation; existing pending operations are rejected. Native task
semantics and existing feature labels/properties remain. See [acceptance](evidence/thicken-20261123/README.md).

## Shared task error feedback — November 23, 2026

`freecad_plus.task_status.TaskStatus` owns the approved inline-error presentation.
Plane/Sketch placement and Extrude/Revolve call `setError` on selection, validation,
preview/result and acceptance failures. Ordinary status messages use `setText`,
which clears the error treatment. The widget uses the existing target-field amber
palette, padding, semibold plain text and wrapping; object labels never become HTML.

A newly raised/changed error schedules a focus-preserving scroll into view. One
bounded follow-up accounts for the native task group's second layout pass. The same
error text does not continually scroll after the user moves the viewport. Successful
recovery or widget destruction cancels pending work safely. If the message exceeds
the viewport height, reveal its beginning for downward reading. This is transient
widget state and never changes geometry, references, History, visibility, stored
document properties or Undo. New inline task errors reuse this widget; modal native
errors keep their existing presentation. See [implementation evidence](evidence/task-errors-20261123/README.md).

## Target guidance and protected native frames — November 23, 2026

ExtrudeTask owns target candidate enumeration, saved-target validation, operation-entry
autoselection and inline guidance; RevolveTask uses the same methods. Candidates are
eligible current Tips of Bodies directly owned by the edited component, subject to
source eligibility, solid validity and strict predecessor checks. Editing retains its
valid saved target even when that result is no longer the Body Tip. Only operation
entry autoselects; numeric/preview updates cannot undo a deliberate Clear. Profile and
region intake require a target for Add/Subtract; New Solid does not. Existing target
presentation supplies hidden-target selection display without changing native eyes.
Deleting an active input closes the task through the existing deferred cleanup path.

App::Document::_removeObject rejects independent removal of an owned App::Origin or
its DatumElement children in a Plus component document before opening a transaction
or breaking references. The existing native ViewProvider deletion veto remains the
GUI entry-point protection. The document guard also covers Python/API removal and
existing saved files. It exempts Undo/rollback and native owner-removal cascades;
custom datum geometry, orphan frames and ordinary legacy documents keep their native
behavior. No new schema, protection property, recreated frame or altered identity is
introduced. The file frame and internal Body frames share the protection.

## Unified Revolve and shared selection lists — November 22, 2026

ExtrudeTask now has an engine/title/icon contract and a form-configuration hook.
RevolveTask reuses its collection, selection, preview, visibility, acceptance and
cleanup methods, supplying axis/angular controls and settings. Both use SelectionList,
whose height reserves five font-dependent rows plus any horizontal scrollbar. The
shared active-task slot keeps panel eyes and tab scopes on the existing lifecycle.

Revolution/Groove command dispatch enters the shared task for Plus component profiles;
body-owned native sketches and Classic mode retain native routing. History editing and
ViewRevolve open the same populated task. The feature remains one FeatureAddSubPython
with PlusRevolveVersion=1, native global profile/axis/target/start/end references and
Revolve_* parameters. Extrude's schema and class identities remain unchanged.
Shared save_feature and the inherited execute path preserve native transactions,
Body routing, source ownership, placement conversion and feature identity.

The Revolve evaluator uses a hidden scratch document and native PartDesign::Revolution
to construct the exact independent tool. It resolves sketch/component/picked axes in
the component frame, then signed start rotation and angular plane limits. Native
Angle/TwoAngles/Midplane construct the sweep; Through all resolves to 360°. Native
To first/To last are incomplete upstream and are disabled. Reference starts and limits
must be planes through the axis; other surfaces are rejected explicitly. The final
Boolean, single-solid/no-change validation and InvalidResult tool retention follow
Extrude. Tool element names have the PlusRevolve1 namespace; existing Extrude names
are unchanged. No archived Plus code is imported or copied.

## Extrude selected-target display and invalid tools — November 22, 2026

ExtrudeTask supplements a selected target whose native ownership route is hidden
with a separate unpickable Coin representation. It uses planes.shape in the owner
frame and the existing occurrence world transform. History Visibility is untouched.
Already-visible targets retain their native representation and face/edge picking,
with the existing temporary selected material. Target refresh is independent of
tool evaluation/Show preview and follows focus, target replacement/removal, mode and
eye changes. Native Result display still shows the valid result rather than covering
its removed material with the original target. Clear/cancel/accept/context teardown
remove the target node; existing presentation restore owns persistent materials.

The shared native evaluator raises InvalidResult (a ValueError) carrying its already
constructed tool when Boolean/refine/final-result validation fails. It still raises
for one-solid/no-change failures, and save/execute never treat that tool as a valid
result. Earlier input/tool-construction failures carry no tool. Render clears stale
result/tool state first, then displays this exact failed operation's tool in yellow
for Add or pink for Subtract. Valid Add/Subtract use green/red. Their shaded tool
nodes use SoAnnotation and 15% transparency, keeping target transparency from tinting
the validity color. New Solid keeps blue and its prior tool transparency. Invalid
Result display falls back to the tool; missing/unconstructible geometry shows no
volume. OK and the error message still follow native validation. With automatic
recompute off, old evaluated shapes remain cached but the stale displayed volume is
removed; Update preview and acceptance retain native evaluation semantics.

No schema, saved identity, geometry kernel rule, preference override or C++ change
implements this behavior. Source-owned eye transactions and save-time appearance
restoration remain in the existing shared presentation service.

## Sketch exit camera fit — November 22, 2026

ComponentPanel queues one native activeView.fitAll after slotResetEdit restores
the sketch coordinate mask and ends the feature-task scope. Deferring until native
resetEdit returns lets Sketcher restore its camera, close the task, and finish its
transaction first. The queued token carries the original document/view, resolved
component context and identity-checked sketch reference. A new feature task,
document deletion, view teardown or panel disposal invalidates pending work; the
callback also checks active view/context, absence of another task/editor, ownership,
nonempty geometry and a non-null shape. Native fitting preserves orientation and
selection and edits no document property. It also includes other visible model
geometry. Classic document editing retains its native behavior.

## Coordinate display during sketch drawing — November 22, 2026

ComponentPanel creates a sketch_visibility.Drawing scope on native sketch entry
for the resolved Plus component, including sketches inside native Bodies or an
external source. Placement selection retains its separate Planes scope. Drawing
masks the component origin and its children (and enclosing Body origins) through
their native Coin SwitchNode, without changing Visibility properties. This keeps
the automatic mask outside file serialization and Sketcher's open transactions;
NoModify alone would still record property changes in an already open transaction.

History computes effective eye state through that mask. An explicit eye restores
render switches, changes native Visibility through the existing shared transaction
helper, and removes the affected routes from the mask. Accept, abort and Undo/Redo
therefore retain native property semantics. Refresh reapplies the remaining mask
after native display updates. Sketch exit, component/view changes, document closure
and panel disposal restore the remaining render nodes. Saved hidden flags are never
revealed on exit. Other geometry and Sketcher's drawing axes are unaffected. Classic
documents retain their native behavior. No schema, preference or C++ change is needed.

## Sketch input and feature-task tabs — November 22, 2026

QuantitySpinBox drains pending programmatic notifications while signals are blocked,
even when focused. Previously its deferred-focus policy kept a notification from
EditableDatumLabel's cursor-driven setValue alive beyond the QSignalBlocker. On
focus loss it marked the label user-set and created an unsolicited dimension.
Normal typed values still defer; explicit steps publish immediately. No constraint
deletion, solver changes or persistent preference overrides implement this fix.

While an on-view spin box has focus and a typed draft, EditableDatumLabel
updates the label position without overwriting its numeric input. The existing
commit filter publishes that value on Tab or Enter. An untouched field still
tracks pointer movement and Sketcher owns locking and constraint creation.

ComponentPanel owns a temporary (document/view, previous tab, active tokens) scope.
Custom Plane/Sketch/Extrude tasks register their instance; native feature editors
register through Gui slotInEdit/slotResetEdit. Only first entry selects History;
standalone Part/PartDesign dialogs also use TaskView's native taskUpdate signal
and their typed content widgets, inspected after Control updates its dialog pointer.
This includes Part primitive creation without an in-edit feature object, without
polling or treating unrelated preference/movement dialogs as feature editors.
Refreshes preserve manual browsing. Sketch placement retains its token until the
deferred native drawing entry succeeds or fails, preserving the original tab across
both stages. Last exit restores it. Context/view/document teardown and panel disposal
clear the scope, so late callbacks cannot overwrite another task's tab. Scope changes
do not edit document properties or transactions. Part Type/selection ownership rules
and existing component Edit navigation remain unchanged.

## Extrude task visibility and face references — November 22, 2026

`task_visibility.ExtrudeDisplay` separates the saved source visibility/materials
from initial task display and explicit History eye choices. Create entry filters
unusable leaves without revealing hidden inputs. Edit entry reveals saved sketch
profiles and the target, while the task overlays only a referenced face for face
profiles. Body containers are included in the reveal route. Temporary Visibility
writes mark both App and Gui properties NoModify, including the dependent groups'
and links' internal touch notifications for the duration of the setter. Their
original property statuses are restored immediately. Temporary ShapeAppearance and
Transparency writes likewise opt out of modification; the native geometry view
provider honors NoModify before its TouchOnColorChange notification, preventing
linked display changes from falsely dirtying source documents.

History eye actions restore persistent values before recording changes, then apply
the remaining task display. Target-field focus changes temporary materials only;
native picks remain routed to that field while interacting with the viewport/tree.
Eye refresh updates highlight/hide overlays without evaluating a manually held
preview. Accept restores materials before native feature creation can inherit them.
Save callbacks serialize persistent display and reapply task display afterward.
Cancel, document close and context loss restore automatic changes.

`document.visibility_transaction` joins an existing native operation for narrow
display-only changes. Other modeling transactions retain the original refusal to
consume a caller's transaction. Panel guards still validate row identity, edited
component and source ownership; Part Type changes remain blocked during tasks.

Extrude profile links additionally admit one planar face on a real solid or sheet.
Body picks resolve their mapped face on the Body before linking the corresponding
Tip face, avoiding incompatible topology prefixes and Body dependency cycles. Native
global subelement links persist the association. Face normals/placement are computed
in component coordinates and reuse the existing native Pad evaluator. Face donors
remain intact when creating a separate result. Nonplanar profiles and standalone
non-sketch edges/datums remain explicit validation errors.

## Coordinate System History — November 22, 2026

History projects the existing App::Origin's seven native OriginFeatures. Its
App::Point is Origin; Axes and Planes are virtual UI groups, not document objects.
Group targets are revalidated against the current owning definition and occurrence.
Group eye state aggregates effective child visibility; each click changes native
Visibility properties in one defining-document transaction. Revealing a child
reveals required native containers without showing catalog definitions or siblings.
Native Sketcher joins its existing transaction. Sketch placement batches a group
through Planes.toggle_many so temporary reveal does not become saved visibility;
explicit overrides survive cancellation. Creation alone calls
show_new_component_frame; open/import/copy/conversion do not reset saved states.
No schema, geometry, ownership or reference identity changes are introduced.

## Design toolbar layout — November 22, 2026

The Plus ribbon retains shared native QActions/QMenus and native widget factories.
`style_feature_split` reserves a separate arrow segment on feature buttons; it does
not replace native action-group bookkeeping. Explicit Plus groups retain their
stable-command preference and disabled-main/enabled-alternative behavior.
The ribbon host supplies borders and palette-based interaction states. Classic
widgets and special selection-menu semantics remain owned by their original code.

`Ribbon._group` partitions controls stably within native logical subgroups and
starts a new column when button type changes. The standard three Sketcher
Constraints menus are intentionally collected together across their native
separators. Section dividers are inserted only between groups. Natural-width
grids, one-pixel internal separators and content-sized large captions prevent
surplus horizontal spacing; complete labels still determine minimum section width.
Large icons are centered over their captions. Realized buttons keep their natural
width on narrow pages, preserving arrow space while the ribbon scrolls.
This is presentation-only: command
identity, geometry, document ownership and operation tasks are unchanged.

## Extrude rendering and native sketch visibility correction — November 22, 2026

Extrude's transient indexed mesh declares counterclockwise winding and SOLID only
for solid shapes, enabling back-face culling. A branch-local sorted-triangle blend
policy prevents transparent rear triangles from contaminating front-face shading.
Open reference faces remain two-sided. The through-model tool overlay, colors,
opacity, profile highlight, unpickability and all BRep operations are unchanged.

Native Sketcher previously called TempoVis to hide dependents and show support/
external geometry. In a component occurrence this could disable the definition's
`LinkVisibility` while every feature's saved `Visibility` and History eye remained
shown. Tests of object visibility alone did not detect the missing viewport geometry.
`ViewProviderSketch::setEdit` now skips those three automatic actions in component
modeling documents. It does not change saved HideDependent/ShowSupport/ShowLinks
properties or preferences. Camera, workbench, section-view choice and the native
edited-sketch overlay remain under TempoVis. Ordinary documents keep their existing
native automation. Both new-sketch and existing History/native entry paths share
this native hook, including source definitions edited from another document.

Acceptance compares persisted Visibility and rendered LinkVisibility on containers
and features, plus actual native screenshots. Explicit History eye changes join the
sketch transaction and remain after normal editor completion; Undo retains native
transaction behavior. No schema or geometry changes are introduced.

## Sketch visibility, Design actions and numeric commits — November 22, 2026

`sketch_visibility.Planes` snapshots the edited definition's Origin/children,
reveals XY/XZ/YZ and preserves effective axis visibility. Temporary view changes
use the existing NoModify flag and occur outside the feature transaction. Restore
runs before creating/editing the sketch and on Cancel, context change or deletion.
An explicit eye change first restores saved values, makes a source-owned visibility
transaction only if persistent values change, then reapplies remaining automatic
visibility. This avoids empty active transactions and prevents temporary reveal
from entering Undo history. Explicit choices update the saved baseline.

History validates exact component/occurrence identity during placement. During
native Sketcher editing it changes native visibility inside Sketcher's current
transaction; it never commits or replaces that transaction. Projection remains
available during drawing but does not override Sketcher's display state. Eye
refresh blocks tree signals; the legacy file-origin checkbox handler ignores the
eye column and component History. Other operation/context guards remain enforced.

The native Design empty-selection watcher delegates component eligibility to
`idle_tasks.py`: Plus task presentation, active editable component and no task or
pending transaction. It offers the existing Sketch/Plane commands and registered
Line/Point commands. These create native PartDesign datum features directly in the
source definition, use `_enter_editor` for occurrence context and reuse native
attachment tasks on edit. TaskDatumParameters resets the native editing document
after accept/reject for component files, including external-source edit contexts.
Ordinary documents retain their original lifecycle and idle watcher.

Shared ordinary spin boxes use Qt keyboard tracking off, which defers typing but
emits explicit steps. `DeferredNumber.stepBy` emits its commit signal on a changed
value. Extrude consumes that sender while focused, without consuming another
focused edit buffer. Native QuantitySpinBox's step path explicitly permits cached
notification while focused; typed/expression parsing remains deferred. Manual
preview flags and native validation/units/limits are preserved. No schema changes.

## Associative native sketch placement — November 21, 2026

The approved offset extension adds hidden `App::PropertyDistance`
`SketchPlaneOffset` to the existing version-1 sketch placement inputs. Missing
properties evaluate as zero; opening/recomputing/Cancel does not add them. Creation
or accepted placement editing adds the property in the existing native transaction.
The solver applies signed offset along the support's unflipped normal after origin
projection, before sketch normal reversal. Plane-frame inheritance and projected
part-origin/X defaults remain associative, including after internal Body transfer.
Nonfinite offsets are rejected before mutation. Task acceptance reads the current
numeric buffer even with automatic preview off; typed preview updates still wait for blur; arrow steps update immediately.

The shared Plane/Sketch local preview frame uses orange 5-pixel strokes, 20-point
bold labels, 12.6-unit arms and labels at 14 units from the unchanged origin. Local
frame branches bypass depth testing so they remain visible over coincident geometry.
Only the transient unpickable Coin overlay changes; document/fundamental/global
axis properties and placements are untouched. Scope and appearance follow the
[approved proposal](ui-ux-specs/TASK_PANEL.md#sketch-offset-and-local-axes-proposal--november-21-2026).

`sketch_placement.py` stores version-1 placement inputs on the original native
`Sketcher::SketchObject`: `PlusSketchPlacementVersion`, `PlaneReferences`,
`OriginPoint`, `AxisReferences`, `DefinedAxis` and `FlipNormal`. Reference properties
use native `PropertyLinkSubListGlobal` and mapped topology identities. Inputs are
hidden from the property editor and edited through the shared task. Existing
sketches are not migrated implicitly, and the document schema is unchanged.

An opt-in hook in `SketchObject::execute` evaluates these references before the
native sketch solve and shape build. Native links supply dependency ordering,
persistence and Undo; no auxiliary plane/controller object or Body is created.
Plane supports supply their complete saved frame. Faces use the component-local
origin and X projected onto the face; a vanishing X projection requires an explicit
direction. After extrusion transfers a sketch into its internal Body, the solver
converts the component-space result into that Body's coordinates. Recompute errors
become native execution errors. Ordinary sketches retain native attachment behavior.

`sketch_task.py` reuses the approved New Plane controls and selection/overlay
machinery. Both New Sketch commands open it for component documents. OK creates
the native sketch and defers entry into native drawing until the retiring task's
OK callback has unwound; the native drawing transaction owns completion. Cancel
before OK is mutation-free. Reorient Sketch, Attach Sketch, the attachment context
menu/property editor, Placement property and Python attachment entry reopen this same task for managed
sketches. Placement edits preserve sketch identity, geometry and constraints, and
commit in the defining file. Normal drawing/constraint editing stays native.

Intake canonicalizes eligible owned references and rejects self/downstream
dependencies. Transient task context guards remain shared with New Plane. The
UI contract lives in [TASK_PANEL](ui-ux-specs/TASK_PANEL.md#new-sketch-placement-workflow--november-21-2026);
installed/native evidence lives in [WORK_STATE](WORK_STATE.md#new-sketch-placement-implementation--november-21-2026).

## Component construction planes and numeric commits — November 21, 2026

The approved archive-guided refinement is implemented in the current modules,
without copying archived code. `IncompletePlane` distinguishes partial references
from invalid geometry. Straight-line support evaluates parameter zero to avoid
infinite datum endpoints; its preview highlight uses a finite segment when the
underlying edge is unbounded. Numbered amber point/line markers are unpickable,
view-local Coin nodes removed on hide, Cancel, acceptance and document close.
Plane picking observes original occurrence paths, validates ownership before
canonicalization, and consumes native selection for repeat-pick toggling. Removal
notifications generated during selection callbacks are queued by FreeCAD; their
identities are tracked so they cannot accidentally clear a newly selected origin.

`ReverseAxis` is an additive Boolean on version-1 planes. Missing properties read
as false during recompute and task loading; opening/Cancel does not migrate them.
Acceptance adds it within the same source-owned transaction. It reverses both
in-plane axes, preserving origin, normal, offset and finite displayed footprint.
Native properties provide Undo/Redo and save/reopen persistence. The Sketch task
opts out of these independently approved plane controls/collector changes; sketches
supported by a plane still inherit its changed frame associatively.

`planes.py` creates a component-owned `Part::FeaturePython` with a versioned,
stateless Python proxy and native `PropertyLinkSubListGlobal` references. Global
link scope permits references into the component's internal Bodies; intake still
validates original occurrence eligibility and reduces only owned references to
canonical source links. Native subname parsing preserves mapped topology names.
The property-editor admission table also covers these plane reference properties.
No document schema or existing feature identity is changed.

The solver uses native Part shapes and FreeCAD vectors/placements. It supports
planar faces/planes, three noncollinear points, line-plus-point and two coplanar
lines. It projects the source file's universal origin (expressed in the definition
frame), or a selected point, onto the offset plane. Approved November 23: new line
plus point inputs instead place the origin at that point (plus offset along the
line) and the plane normal along the line. Hidden `NormalToLine` records this
construction on both datum planes and Plus sketches. Absence/false preserves the
historical containing-plane construction; ordinary open/recompute/cancel never
migrates saved geometry. Unchanged legacy edits preserve that choice; changing the
defining references opts into the new construction. Shared `planes.collect` keeps
supported complete/incomplete combinations, replacing a geometric conflict with
the newest reference only. Both tasks admit the reference and check predecessors
before collecting it, so unsupported/foreign/later picks preserve the old set.
Planes/flat faces, lines/straight edges and points/vertices use one classifier.
An explicit X/Y direction is
projected in-plane; the other direction is derived as a right-handed frame. Flip
normal preserves the selected direction, geometric plane and displayed rectangle.
Infinite fundamental faces are sampled at finite UV coordinates for stability.
Degenerate, curved-direction and skew-line inputs are refused. Recompute replaces
the plane face and Placement from persistent references; broken inputs clear the
shape and record an error. Existing native attached sketches can consume Face1.

`plane_task.py` stages reference/parameter edits in memory and draws an unpickable
Coin overlay in the originating view. Only OK creates/updates the feature in one
defining-document transaction. Cancel discards staging/overlay, and selection,
context and document observers are removed at completion or document close.
History double-click reopens the same task. Classic documents retain the original
native datum command. UI layout follows the approved candidate; it is not a claim
that the separate selected-History-plane New Sketch entry has been integrated.

`numeric_fields.py` defers ordinary Qt integer/decimal editor value notifications
until focus leave and treats Enter as leaving the field; explicit spin steps notify
immediately. Native QuantitySpinBox defers focused typed values but emits steps.
Native InputField parses locally while focused, defers value notifications and
bound-expression writes, and commits on focus leave. Move/Rotate no longer rebuild
previews from textChanged or focused parse errors. New Plane retains a committed
offset separate from its edit buffer; automatic updates off retains the old preview
until refresh, while OK always validates current input. Installed evidence and
known pre-existing regression failures are recorded in WORK_STATE.

## System boundaries

Reuse FreeCAD documents, native feature/property identities, geometry, solvers,
transactions and links. Introduce component ownership and presentation around
these services. Keep the original workbench inventory and geometry algorithms.
Current services cover domestic/external catalogs, component hierarchies and shared
native instances. Further legacy conversion and the full panel remain separate stages.

The Plus/Legacy interface preference and redesigned modeling dialogs are outside
this stage. Component storage must not depend on the chosen toolbar presentation.
The archived fork is reference material, not a source of implicit requirements.

## Components and data flow

### Grouped component History and visibility — November 21, 2026

The component panel projects the native definition Origin with six axis/plane
children before the existing feature-only `document.history` sequence. No extra
document objects, copies, schema fields or managed Body rows are introduced.
Selection routes retain the defining object and full occurrence path. Origin
labels are presentation-only; native names/identities remain intact.

Part History uses a fixed left eye column independent of the name column's tree
indentation. Successful component Edit switches to History; single-click selection
does not. Native file History keeps its existing controls. Eyes show effective
visibility through internal ownership ancestors, excluding the component's stored
catalog visibility and occurrence display settings. Showing an item reveals its
internal Origin/Body containers; hiding leaves native child flags intact. Changes
are one transaction in the defining document. FreeCAD retains its normal Undo
forwarding entry in an active assembly when the source is external.

Eye and Space actions validate the exact current component/occurrence route and
reject stale rows and unrelated active tasks/editors or pending operations before
mutation. The November 22 sketch placement/drawing exceptions and their transaction
rules are specified above. They preserve selection and do not open editors. The approved appearance/workflow
is owned by [the component specification](ui-ux-specs/COMPONENT_PANEL.md#history-and-legacy-files).

### Feature-centered Add/Subtract targets — November 21, 2026

The existing Pad/Pocket commands now route standalone component sketches to an
owned result feature. Sketch-only Pad retains New Solid behavior; selecting a
sketch and a current result routes Pad to Add. Pocket uses an explicitly selected
result, or the sole eligible result in the edited component. Multiple possible
targets require explicit selection before mutation. The active Body never chooses
the result. Target-only selection retains the target while the existing native
profile picker selects among standalone sketches. No controls, forms or layouts
were added or changed.

`modeling.extrude(doc, sketch, length, operation='new', target=None)` provides the
atomic API; `add` and `subtract` require an explicit target. A target must be the
current valid single-solid PartDesign result of a Body directly owned by the
edited component. Earlier features, Boolean-owned tool Bodies, foreign components
and ineligible Reference/Excluded occurrences are rejected. Original occurrence
selection is checked before resolving to definition objects. Imported arbitrary
Part solids and reuse of consumed profiles remain outside this increment.

The native picker retains a weak target reference and an explicit edit-context
token, then revalidates both before starting the operation. Add/Subtract append
native Pad/Pocket features to the target's internal Body. Free sketches retain
their global placement when moved into a transformed Body; attached sketches
retain native support. Result appearance is inherited from the target. The native
task's active Body is set to the selected result's Body for reference collectors.
Existing AllowCompound settings and native geometry semantics are preserved.

Profile reparenting, feature creation, Tip changes and placement are one defining-
file transaction. Cancel preserves the exact original profile/target visibility;
Undo/Redo restores ownership and geometry. External component operations remain
source-owned. Existing Body-owned profiles and native face workflows retain their
compatibility route. Native save/reopen/recompute and installed-app checks are
recorded in [WORK_STATE](WORK_STATE.md#feature-centered-addsubtract-targets--november-21-2026).

### Feature-centered command integration — November 21, 2026

The existing ribbon's `Sketcher_NewSketch` and new-solid `PartDesign_Pad` entry
points now call the feature-centered services in component documents. The native
orientation/attachment dialogs, profile picker, Sketcher editor and Pad task remain
in use. No command labels, icons, forms, field lists, toolbar layout or task-panel
layout were changed. Ordinary FreeCAD documents bypass the component hooks.

Sketch creation preflights the original selection and explicit component Edit
context before opening the existing dialog. After its choices are accepted,
`modeling.begin_sketch` creates the sketch directly in the defining component and
enters the native editor using the occurrence or unused-definition route. The
native editor owns transaction completion. Canceling orientation creates nothing.
An attached sketch keeps its native attachment support without acquiring a Body.

For Pad, selected standalone component sketches or the existing profile picker
feed `modeling.begin_extrusion`. The picker can now return the original component
profile without requiring a Body or performing native cross-Body reference/copy
conversion. This is an internal routing option; existing body-centered callers
retain the default conversion behavior. Preselected native subelements are retained
in `Profile`, so a selected closed curve does not become a whole-sketch extrusion.

`begin_extrusion` uses the same mutation helper as `extrude_new_solid`, inside an
application command transaction held by the native task. Its Body, profile move
and Pad are committed together on OK and removed/restored together on Cancel.
The Body requires a single solid. Invalid geometry remains in the native task for
correction or cancellation. Native cancellation now checks weak Body ownership
before reading a rolled-back Body, and retains transaction-restored source-sketch
visibility when the provisional Body has also been removed.

External unused-component Sketcher selection uses the edit parent's defining
document, not the assembly document hosting its view. This preserves source-owned
geometry and correct selection when the sketch editor closes. Placed occurrence
parents continue to use their own assembly document.

Scope of this initial increment: the ribbon's New Sketch and Extrude new-solid
path. Add/Subtract routing is now covered above. Existing Body-owned profile chains
and the separate `PartDesign_NewSketch` workflow retain native body-centered
compatibility. Already-consumed sketch reuse, deletion cleanup and changes to
idle New Body prompts remain separate work. Any UI changes require a preview and
owner approval first.

### Feature-centered modeling foundation — November 21, 2026

The owner names the original method **body-centered modeling** and the Plus
method **feature-centered modeling**. Bodies remain native implementation objects;
they are no longer a prerequisite of sketch creation in the new service.

The initial `freecad_plus.modeling` increment was a backend API with no command,
toolbar, panel or task registration; native command integration is described above.
`new_sketch(doc)` resolves the explicitly edited component and creates
a native Sketcher sketch directly in its definition. `extrude_new_solid(doc, sketch,
length)` consumes a direct, unconsumed sketch and returns a native PartDesign Pad.
The positive finite length is in millimeters. This entry point creates one new
solid; it does not infer Add/Subtract targets from the currently active Body.

The native Pad profile must share its Body scope. Therefore extrusion creates a
Body, removes the sketch from its direct definition membership, inserts that same
sketch into the Body, creates the Pad and validates its solid in one defining-file
transaction. No sketch copy, extra identity or schema property is introduced.
Failure/Undo removes the generated Body and feature and restores the sketch's
original membership, placement and visibility; Redo restores the result. Native
Profile links, constraints, Tip semantics, recompute and serialization remain in use.
Context/ownership, geometry eligibility and pending-operation checks run before
mutation. Separate sketches can produce independent Bodies in the same component.

Placed and unused Edit contexts use the existing routing services. An external
unused definition owns its sketch, feature and Undo in its source file, while the
assembly view's Edit context is preserved. No automatic conversion of existing
body-centered chains is performed. Existing `editing.new_sketch`/`editing.pad`
adapters and native commands retain their compatibility behavior.

Native ribbon command/transaction integration and explicit feature-result targets
for additive/subtractive operations are covered above. Reusing consumed sketches, deleting a
feature while retaining its source sketch, and migration of existing chains remain
separate work. Any visible workflow changes require a preview and owner approval.

### Native component ownership

| Responsibility | Target ownership / native service |
| --- | --- |
| File | One native `App::Document`; one marked file-root container represents its global frame and top-level placements |
| Definition catalog | File-owned definitions, including unused ones; nested native imported-file catalogs |
| Component definition | Native `App::Part`, proven by the pilot, owns modeling content and child placements and can serve as part and assembly simultaneously |
| Placed instance | Native `App::Link` targets a definition; root instances belong to the file, child instances to their parent definition |
| Modeling content | Existing sketches, Part/PartDesign operations, geometry and required backend Bodies retain their native types and relationships |
| Component panel | Models, Part Tree and History are projections of the document model; tree rows do not own or duplicate geometry |
| Edit context | Per-view/tab selection of defining component and occurrence path, separate from ordinary selection and saved model identity |
| Persistence adapter | Native FreeCAD document serialization plus explicitly versioned component metadata; validated `.cadprt` open/save entry points |

The tests prove the `App::Part`/`App::Link` mapping for nested domestic definitions
and repeated parents. Stored definitions are hidden; placed links render the
instances without additional visible definition geometry. Broader command integration remains deferred. Backend grouping must not
introduce dependency cycles or silently change placement transforms.

## Data model and lifecycle

### Ownership and identity

- The file root owns the fixed global Origin/planes and root placements. It is not
  a component definition, and cannot own sketches or modeling features.
- A definition belongs to exactly one defining file. Modeling objects belong to
  exactly one component at the logical ownership level; their native Body/group
  relationships remain intact. More than one backend Body is allowed where needed.
- A child placement is owned by its parent definition. Its local transform is
  shared by all occurrences of that parent; it is not duplicated per visible row.
  World transforms are composed along the selected occurrence path.
- Use persistent, file-qualified identities independent of displayed labels.
  Reuse native document/object identity where it is stable; add persistent IDs
  only where the pilot demonstrates a missing identity. Store native links for
  native dependencies, not label-based lookups or a parallel geometry graph.
- Renaming changes presentation, not identity. Independent definition copies get
  independent identities; adding another placement retains the target definition.
  Repeated nested occurrences require a full placement path, not just a definition ID.
- Keep the definition catalog distinct from the instance hierarchy. Native
  container membership alone must not make a stored definition another placement.
  Retain unused definitions. Detailed destructive-action menus remain deferred.

### Creation, editing and history

New component-document creation is a transaction: establish the file root,
create domestic Part001, place it once and enter Edit for that occurrence.
An empty component document remains valid. Retrofitting an existing document
must not run this new-file initializer or insert an extra Part001.

A modeling command resolves its target from explicit Edit context. When the file
is edited, selecting a component once cannot silently supply that target. Feature
adapters preserve existing geometry semantics and native editors while assigning
content to the edited component. New combined operation workflows are separate work.

History presents the active component's sketches, producing operations and other
geometry in dependency-compatible sequence. Body containers remain backend items.
Owner-approved November 22, 2026: this is strictly sequential across Body boundaries.
`document.history` orders the visible ownership projection by native `OutList`
dependencies, including expressions and indirect native inputs; a referenced Body
resolves to its Tip. Saved preferred ranks, then creation IDs, break ties between independent objects. Coordinate
frames are implicit predecessors and component occurrences retain separate histories.
Cycles are reported rather than presented in a misleading order. The projection
does not mutate ownership, identities, visibility, native links or saved schema.

`document.require_predecessors` checks an existing consumer's current corrected
position before input mutation. Later/self inputs are refused. It is shared by native
geometry admission, Extrude/Revolve validation and picking, sketch placement, and
plane save/preview. The Attach Sketch command (`Sketcher_MapSketch`) checks the chosen
existing sketch against the unresolved support selection before offering attachment
modes, and again before mutation. Otherwise native support assignment would change
the dependency graph before History could reject the forward input. Sketch support
properties also participate in `DlgPropertyLink`'s pre-commit guard through
`geometry.is_component_input_property`; this is separate from Part-only ownership
restrictions. Rejections instruct the user to reorder History and retry. Classic
FreeCAD documents retain native behavior. Command-start admission passing a component/Body is creation,
not an edit to a container, and permits inputs for the appended feature. Native
recompute and arbitrary Python assignments are not global admission hooks; existing
legacy dependencies are displayed in valid topological order. Temporary suppression
workflows remain separate. The November 23 approved `reorder_history` command clamps
each move between all transitive predecessors and consumers. Hidden component
`PlusHistoryOrder` string identities (`Name:ID`) rank independent features without
adding native dependency links; new or reused identities append. No property is added
until an actual order change. A source-document transaction provides Undo/Redo;
native FreeCAD also creates a coordinated Undo marker in an active external host,
without changing host properties. The panel validates component/view/path and the
original identity sequence again at drop time, disallows active tasks/transactions,
keeps Coordinate System fixed first, and posts correction popups after refreshing.
See [implementation evidence](evidence/plane-history-20261123/README.md).
Temporary unused-model occurrences and contextual fading are view state; saving
must not turn them into permanent placements or authored visibility changes.

### Panel foundation (G1.6a)

[panel.py](../src/Mod/FreeCADPlus/freecad_plus/panel.py) provides the explicit
`show_panel()` opt-in. One Components dock contains Models, Part Tree and History.
This is a developer entry point, not an owner-build delivery, startup replacement,
or authorization to remove the native tree/workbenches or create new toolbar groups.
G1.6c retains the remaining confirmed panel actions.

Models projects domestic definitions and nested imported-file groups using qualified
external names. Part Tree projects full native occurrence paths beneath one file
row bearing the file name/FreeCAD icon. History projects owned sketches/features and
geometry without Body rows; File Edit shows its Origin and three planes with native
visibility controls in an undoable transaction. Plane visibility and its parent
Origin visibility are separate native states; showing a plane enables its Origin.

Single-click/native selection never changes Edit. Double-click or context-menu Edit
resolves a placed component in the current tab; Models uses its last edited occurrence
in that view, otherwise the first occurrence. All occurrences and the model row use
bold/configured native TreeActiveColor fill. A separate outline marks the edited
occurrence; ordinary selection remains distinct. The full native Part/Body context
continues to drive the existing feature adapters. Native feature editors prevent
switching Edit until they finish. No new modeling or task-dialog semantics are added.

Rows carry immutable native document UUID/object Name/ID and complete link identities,
not labels or pointers into a rebuilt tree. Actions recheck the active document/view,
current graph and occurrence target before using a row. Double-click verifies that
its first press referred to the same view/item. Native document/GUI/selection events
coalesce into a single queued refresh; existing QTreeWidgetItems are reconciled in
place, preserving expansion and avoiding repeated row reconstruction. There is no
idle refresh timer. Pending native transactions defer projection until commit/abort.
The panel's close path unregisters all observers/context callbacks and stops updates.

### Component file tabs (G1.6c1)

`editing.open_component_view` creates an ordinary native MDI view of the current
catalog document. A placed component retains its full assembly occurrence path;
an unused definition uses the existing independent per-view isolation. No file,
definition or placement is cloned, and no presentation state is serialized. The
owning document and native source-file save/Undo behavior are unchanged. Native
coordinated transactions may create forwarding Undo entries in dependent documents;
opening a view itself creates none. Contextual fading/Part Type remain G1.7.

The Models/Part Tree Open in new window action resolves identities and the preferred
occurrence before creating the view, preserving the originating tab's context and
camera. Ordinary Edit still stays in its current tab. New tabs have component labels
and a transient Qt marker so the opt-in panel can resume title tracking when reopened.
The panel coalesces existing notifications; no polling or persistent UI property is
added. Child Edit continues through the same full occurrence-path service.

Opening is refused during any native feature editor or pending transaction. The
menu captures its originating document/view to reject a tab switch while it is open.
If entry fails after native view creation, the new view/isolation is removed and the
original view reactivated. Closed views are removed from panel state. When dock layout changes temporarily
clear the active subwindow, state resolves the subwindow owning the native view;
it does not assume that activeSubWindow is always available. Source loss
uses the existing validated isolation/context teardown. File close/save prompts and
view ownership remain native. Linked Copy/Paste is a structural panel action.
Move Components and independent storage-copy dialogs are operation workflows;
menu routing belongs to the panel, but the dialogs do not become Group 1 work.

### Linked-instance clipboard (G1.6c2)

The Part Tree clipboard is panel-owned transient data, distinct from native document
Copy/Paste and from independent storage copying. Copy snapshots definition identities
(document name/UUID, object Name/ID), local LinkPlacement, LinkTransform and visibility.
It creates no objects or Undo entries. Selected descendants are omitted when a copied
ancestor already includes them. The same underlying child under different selected
parent occurrences remains two distinct copied occurrences.

Paste uses the explicitly selected file/placed-component row as its parent and retains
copied placements relative to that parent; this is the announced implementation
convention while an optional owner preference remains unanswered, not a recovered
owner requirement. No world-frame conversion or movement command is implied. The
parent definition owns new child links, so they appear under all its occurrences.
This is not the deferred Add Component dialog or independent external/domestic copy.

`hierarchy.add_instances` is the shared batch placement service; single-instance
creation delegates to it. It preflights the whole batch against the destination's
own catalog and circular nesting before mutation, then uses one native transaction.
External-parent Paste modifies its defining document; native coordinated Undo can
add forwarding records in dependent files. Existing imported definitions are reused;
no file import or same-label substitution is performed implicitly. Late failure
aborts every added link. Save/reopen uses native persistence; schema 5 additionally preserves copied display choices.

The opt-in panel scopes menu actions and keyboard interception to Part Tree. It
never replaces the operating-system clipboard or global FreeCAD shortcuts. Paste
selects the new instances without changing Edit. Missing identities, invalid source
catalogs, changed tabs/rows, active feature editors and pending transactions are
rejected. File/unused/model/history rows cannot be copied as placed instances; Paste
requires a file or placed parent. Closing the panel discards the clipboard. No new
persistent UI/model metadata is introduced.

### Move Components — active-assembly workflow (November 25, 2026)

`movement.py` now captures the active assembly and its optional file occurrence,
normalizes selected rows to assembly-relative paths, and validates every sibling
before accepting the group. It never changes Edit or active assembly. The chosen
assembly root is fixed. Nested and external parents own LinkPlacement updates in
their own document; repeated occurrences of a parent share those child placements.
The immutable panel identities and native occurrence resolution detect stale paths.

`movement_math.py` supplies rigid translation, located rotation, closest-axis
coincidence/minimal alignment and right-handed frame composition. Reference picks
snapshot eligible native geometry in the immediate parent's frame. No associative
objects are added. Raw Reference/Excluded geometry remains unavailable. Existing
placement expressions, read-only flags and native joint references block movement.

`movement_ui.py` builds the approved Type/Method controls and clickable collectors.
`movement_handles.py` uses native Coin Translate1/Translate2/RotateDisc draggers
and native view callbacks. Arrows, plane patches and individually pickable rings
change pending task state only. Numeric and drag increments share parent axes;
Escape restores the pre-gesture state. Preview shapes/guides are unpickable scene
nodes. Apply validates again and writes all sibling placements in one transaction;
Cancel drops pending state, preserving earlier Apply transactions. Finish removes
selection/document observers, handles, callbacks and scene overlays.

No schema/native C++ change is required. Existing .cadprt geometry, native links,
solver ownership and identities remain unchanged. See
[implementation and validation](evidence/move-components-20261125/README.md).
The following G1.6c3/G1.6c4 sections describe earlier checkpoints; their old file-root
routing and automatic Edit activation are superseded by this contract.

### Move Components foundation and Translate (G1.6c3)

Scope correction: Move Components is an operation reached through the panel's menu,
not part of panel implementation. Historical IDs are retained for evidence links;
unimplemented movement methods do not block Group 1 acceptance.

`freecad_plus/movement.py` owns the native Tasks dialog and its transient controller.
Part Tree Move Components accepts whole occurrence rows. The first eligible row
establishes its immediate parent occurrence as Edit; all supplied rows must be
siblings under that same exact path. Mixed parent/child selections are refused as
a whole. The file container owns root placements. A shared definition owns nested
placements in its own document, including external definitions; moving a child
therefore changes that child in all occurrences of its parent. Existing links,
LinkTransform, orientations, descendants, definitions and schema identities remain.

Translate is one normalized parent-frame vector, nonnegative native length input
and Reverse. Parent X/Y/Z are explicit choices. Native `Part.getShape` resolves a
picked visible straight edge/line/axis through its occurrence transform, then the
parent rotation converts the direction (never its position). The result is a
snapshot, with no persistent reference or expression. Invalid geometry/length,
read-only/driven/constrained links and stale context are refused before mutation.
Scaled frames are explicitly unsupported in this bounded increment; they must not
silently produce incorrect movement.

Preview adds an unpickable Coin wire outline to the originating view. It includes
corresponding children under every visible parent occurrence; existing geometry
remains available for reference selection. No document placement, visibility,
geometry, object or transaction is changed by preview. Apply preflights all links,
adds the same translation to each native LinkPlacement and commits one transaction
in the defining file. Late failure aborts the entire group. No-op Apply creates no
Undo entry. Inputs reset after Apply; Persistent Selection defaults on and retains
component rows/highlights, while off clears both. Cancel removes pending preview
but leaves earlier committed moves; OK commits only a pending nonzero movement.

The workflow list preserves the six confirmed entries in order. Translate and Rotate are
implemented; selecting an unfinished method clears pending inputs, retains siblings
and parent, and explains that the method awaits implementation. This is a staged
boundary, not removal of the other confirmed workflows. Native Tasks owns the form;
closing the task, panel, source/view, changing Edit or switching file/workbench
releases the overlay and event subscriptions. Camera interaction remains native.
The original workbenches and owner settings are unchanged. Acceptance is recorded
in WORK_STATE; subsequent Move methods and complete owner delivery remain separate.

### Rotate (G1.6c4)

Rotate extends the same `movement.MoveTask`, not a separate dialog or document
feature. The shared motion contract is now an `App.Placement`: a rigid transform
left-multiplied onto each selected sibling's existing LinkPlacement. Translate is
a translation-only instance of this contract. Rotate computes a common rotation
about its resolved parent-frame axis/pivot, changing both position and orientation.
Native LinkTransform, shared definitions, nested descendants, geometry and IDs remain.

Axis choices are parent X/Y/Z through the parent origin, a visible straight edge,
line or native infinite axis with its location, or two distinct picked points.
An optional point relocates a parallel axis without changing direction. Point picks
accept vertices/native points, origins/coordinate systems and circular-edge centers.
Native shape extraction includes the picked occurrence transform; the chosen parent
frame's inverse transforms positions, while its inverse rotation transforms vectors.
All reference values are snapshots. They do not introduce persistent dependencies,
joints or changing placement inputs as the preview moves.

The native angle field accepts nonnegative angular magnitude. Positive follows the
shown axis arrow by the right-hand rule; Reverse negates the angle. Invalid units,
angles, incomplete axes and coincident points cannot commit movement. A full-turn
identity transform is a no-op. The resolved axis direction and pivot are labeled
in parent coordinates using native length units. An unpickable axis arrow and pivot
marker accompany the pending geometry in the originating view.

Preview uses `parent_world * motion * parent_world.inverse()` against freshly
extracted original geometry for each visible parent occurrence. It never updates
LinkPlacement or accumulates successive preview transforms. Apply retains the
existing source-owned atomic transaction, resets all axis/point/pivot/angle/Reverse
inputs and follows Persistent Selection. Method changes discard pending inputs;
Cancel and OK retain their existing semantics. The remaining four Move methods,
scaled-frame support and full owner delivery are separate work. WORK_STATE owns
build, native regression, persistence, visual and publication evidence.

### Unused definitions (G1.6b)

`editing.edit_unused(doc, definition)` isolates a domestic or imported definition in
the current view, retaining the defining-file qualifier for external models. The panel adds one temporary last child beneath the pinned file row, labeled
`Component name (unused model)`, with active fill/bold text and no drag flag. Existing
file/occurrence rows are gray but selectable and still support Edit. History routes
to the definition's native sketches/features; native Bodies stay out of the panel.
The Sketch/Pad adapters use the same owning-document transactions as placed edits.

[isolation.py](../src/Mod/FreeCADPlus/freecad_plus/isolation.py) owns transient view
sessions. A transient separator borrows the definition's live native display
children, bypassing only its top-level visibility switch. Native child identities,
picking metadata, transforms and editor preview updates remain live. Detached deep
copies are unsuitable because they lose native pick-path identity. Isolation wraps
native ObjectGroup,
GroupOnTop and RootDimensions in hidden scene switches. Keeping the original groups
alive preserves native add/remove behavior. Native EditingRoot remains available for
the Sketch editor. No App objects, instance links, Visibility properties, schema
fields or Undo entries are created by isolation. Save therefore persists definition
edits without persisting a temporary occurrence or hidden assembly state.

Relevant native observer bursts reconcile the display wrapper once per queued update;
there is no idle polling. Commit/abort defers incomplete graphs. Each session belongs
to one native view and resolves the definition by document UUID/object Name/ID.
Changing Edit, closing the panel/view/document, losing the definition/import, or
placing the previously unused model removes the preview and restores native groups.
Cleanup clears the unused Part/Body context. Undo of removal restores data without
reopening isolation. Native feature editing must finish before switching contexts.
The implementation is checked against 1.1.4's scene-group layout and refuses an
unrecognized definition display before replacing an existing context.

### Explicit native document contexts (G1.6b integration)

The native development build passed the bounded G1.6b acceptance. The opt-in panel
binds a view to its native file-root catalog with
`view.setDocumentContext(catalog, editRoot=None)`. The catalog must belong to that
view's document; an optional editing root must be an attached catalog dependency.
These are silent, transient ActiveObjectList entries, excluded from generic active
Body/Part discovery. They create no document objects, saved properties, highlighting
side effects or preference changes. Ordinary views without a context retain native
selection and editing behavior.

Tree selection stays in the active view only for objects reachable from its explicit
catalog context. Unrelated objects retain ordinary view synchronization. An unused
external definition additionally supplies the explicit editing root; native setEdit
accepts that parent only in the active owning view and while it remains reachable.
Other external-parent calls retain the original refusal. The existing native editor
still edits the source feature and source document; no temporary native link is
inserted into the assembly. History double-click uses `editing.edit_feature` to
resolve the current component and open its native editor through the correct path.
It starts the native active command transaction, matching a native feature double
click; the dialog owns commit/cancel. Existing transactions are not consumed, and
failed editor entry aborts only the new transaction. Source-owned Pad Undo/Redo is
verified after accepting a real parameter edit.

Native picking first retains ordinary document-map lookup. If it finds no provider,
Document resolves live foreign nodes only when the pick path contains the matching
view's scene root, that view has an explicit external editing root still reachable
from its catalog, and the provider belongs to that root's dependency graph. This
supports both mouse selection and native pick APIs without global foreign-object
selection or a temporary document object.

Changing component Edit clears the external editing root while retaining panel
selection context. Closing the panel clears its visited views' contexts. Native
object/document deletion clears references across views before freeing external
objects; existing native source-deletion handling closes an active feature editor.
Imported catalog membership is rechecked before native editing. Per-view contexts
are neither implicitly cloned into a new view nor serialized. G1.6c1 explicitly
initializes each new component view; other context actions remain G1.6c and
Part Type/fading remains G1.7.

The original official 1.1.4 binary lacks this API. With that runtime, domestic
unused editing remains supported but external unused Edit reports the required
native document-context build; it does not start a partial isolation session.

### Saved Part Type and visibility state (G1.7a)

`display.py` owns the schema-5 state contract. Optional native properties on a
component definition store its self Part Type/Shown choice; optional properties on
its owned child links store the parent's direct-child choices. Self and child
properties have distinct names to avoid native Link property forwarding. Defaults
are Full Component/Shown for self and Bodies Only/Shown for children. Reading old
files, panel refresh and entering Edit do not add properties or upgrade a file.
Changing a setting upgrades only its defining file, in the same Undo transaction.
Schema 1–4 remain readable; schema 5 prevents old readers silently accepting new
semantics. Missing optional choices have defaults; partial/wrongly typed metadata
is rejected. Native identities, geometry, placements and Visibility are unchanged.

Part Tree/active model menus resolve the active component's self or direct child
through exact occurrence paths, rechecking view, context and identity before write.
Native editors/pending tasks guard mutations. Choices are source-owned for external
parents and shared across their occurrences. Excluded cannot be made Shown; its
saved visibility is retained separately. Nested Reference resolves as Excluded
without erasing the saved Reference choice. No reference geometry becomes usable
for modeling through this state API. Linked Copy/Paste snapshots these choices;
independent copies reuse native property copying and upgrade their destination.

This increment exposes saved choices through checked menus and contextual tree
tooltips. It does **not** apply viewport filtering, fading, reference eligibility or
export rules. G1.7b1 below applies explicit hiding; remaining content, fading and
eligibility gates remain open. This opt-in development panel is not a delivered owner
UI. WORK_STATE owns actual acceptance evidence.

### View-local explicit hiding (G1.7b1)

`display.hidden_paths` resolves Hidden/Excluded and nested Reference to whole native
occurrence paths. The active occurrence uses its definition's self choice; entering
Edit traverses its ancestors even when a parent had excluded that occurrence.
Direct Reference is visible in the exact active parent occurrence; its corresponding
child beneath another occurrence is treated as nested, without rewriting saved state.
These are explicit resolver conventions, not new owner-approved requirements.

`view.setComponentHiddenPaths(root, paths)` adds one scene-owned selection root around
that view's native ObjectGroup. The unique outer root keys secondary Hide entries on
existing view-provider paths. Geometry, object identities, placements and saved native
Visibility remain unchanged; hidden paths also disappear from native ray picking.
An empty path list/no-argument call restores the original ObjectGroup. Native wrapper
teardown clears its secondary entries while child nodes are still available. Invalid
whole-object names are refused before disturbing existing filters. A temporarily
unavailable native scene path clears the temporary hide entries and reports failure.

The opt-in panel reapplies paths through its existing coalesced native events, including
recompute and Undo; there is no idle polling. Each visited view resolves its own Edit
and unused-isolation context. Missing/deleted Edit contexts use the same file projection
as the tree, without creating an Edit state. Entering unused isolation first restores
ObjectGroup; returning reapplies the placed view's saved choices. Panel disposal clears
every tracked view. No shared ViewProvider partial-render or Visibility writes are used.

This increment does not implement fading, Bodies Only content filtering, Reference
modeling eligibility, export policy, or saved display filtering inside an unused-model
preview. Bodies Only traversal follows the owner-example interpretation in
[Component Panel](ui-ux-specs/COMPONENT_PANEL.md#part-type-and-visibility). Those limits
must not be treated as completion of G1.7b or as approval for a new operation dialog.

### Contextual fading (G1.7b2)

Validated in the native development payload; WORK_STATE owns bounded acceptance
and remaining Group 1 limits.

`view.setComponentFade(root, activePath)` resolves the actual native occurrence path
and stores it on that view's existing `SoBoxSelectionRenderAction`. The no-argument
form clears it. The traversal callback compares full node/index paths within ObjectGroup,
so a repeated definition is opaque only at its edited occurrence and descendants.
Viewport furniture outside ObjectGroup retains its native appearance.

Immediately before native shape rendering, the traversal callback clamps each current
material transparency to at least 0.75, retaining larger authored values and native
colors/material bindings. A Coin stack element retains the authored array and restores
it before the next node; separator exit discards both temporary states together.
No document/view-provider property writes, geometry copies, additional objects or Undo
records are used. The callback always continues native drawing, including delayed
transparent passes; it never prunes siblings or substitutes its own geometry draw.
Temporary arrays use a private, changing Coin node identity: lazy material/color
packing caches are keyed by the supplying node ID, not the array contents. Reusing
a shared shape's ID risks aliasing faded and authored material arrays. Active per-face
arrays are re-published unchanged. Native geometry buffers and renderer preferences
remain unchanged. Sorted transparent faces use Coin primitive caches, whose generated
per-face colors must depend on the current material. SoBrepFaceSet::generatePrimitives
sends only diffuse material while a GL primitive cache is being constructed, registering
that dependency. Without it, shared occurrences can reuse faded vertex colors even
when the incoming material state and occurrence classification are correct. Faded draws invalidate
open render caches; context changes touch existing shapes once to discard prior opaque
caches. Equal paths do not repeat that invalidation. This is render-state behavior,
not a saved preference or a Part Type change.

The panel applies the context separately in every visited view. File Edit, missing
Edit context, unused isolation and panel disposal clear it; the native action releases
its retained path on view destruction. Hidden/Excluded filtering remains independent.
An invalid requested occurrence is rejected before changing the prior fading context.
A valid context whose native linked snapshot is not yet available returns false and
clears fading without clearing panel rows. The panel retries once after a viewport
paint per model/context invalidation; subsequent paints do not poll or rebuild it.
Bodies Only traversal, Reference modeling eligibility and operation dialogs remain
outside this increment. WORK_STATE records actual validation and remaining limits.

### Saved display in unused previews (G1.7b3a)

`display.unused_hidden_paths` shares the placed-occurrence resolver, rooted at the
unused definition. Its direct Reference children are visible, nested Reference and
explicit Hidden/Excluded children are omitted. The preview's own private SoSwitch
applies its saved self visibility/type; native definition/child switches are unchanged.

`view.setComponentPreviewHiddenPaths(definition, paths)` reuses the native hiding
implementation with a separate PlusUnusedVisibilityContext around PlusUnusedPreview.
The preview borrows native child nodes, so resolution starts at the first child
provider and continues through its native detail path. This works for domestic and
external definitions without requiring them to be a provider in the assembly's document.
Names are validated before existing filters are disturbed. Empty/no arguments restore
the original preview. The context destructor clears secondary entries from borrowed nodes.

Isolation refresh clears its native wrapper before replacing the preview and reapplies
saved choices afterward. Close restores the preview before removing it and returning
the original assembly nodes. These are transient per-view contexts, not new document
objects, saved native Visibility, material changes, geometry copies or Undo operations.
Native linked-document transactions may mirror source-owned edits in an assembly undo
list; the actual saved display properties remain on the defining source's objects.
Bodies Only filtering is implemented by G1.7b3b below. Reference-use eligibility remains unfinished.

### Bodies Only content filtering (G1.7b3b)

`display._hidden_paths` resolves the saved effective type at each occurrence,
including the active-self override and the route into Edit. For Bodies Only,
`_construction_paths` adds visible origin/non-Tip Body history and standalone
non-face-bearing objects to the existing native whole-object hide paths. Body Tips
remain the native result; standalone solids, shells and faces remain represented by
their original feature. Mixed compounds with faces are retained whole, not split or
rewritten. This is a display classification, not new persisted modeling semantics.

Nested links are traversed with their own saved choices. A Bodies Only parent does
not discard ordinary descendants or erase an explicit nested Full Component choice.
Reference/Excluded context continues through the existing resolver. Unused previews
apply their definition's saved self type and use the same child traversal. Native
Visibility is honored, not set; filtering never reveals an authored hidden result.

Placed and unused paths share `display.apply_hidden`. Native LinkInfo child
snapshots are rebuilt by delayed Coin sensors; on the specific native temporary-path
error, drain that queue once and retry once. Other errors and persistent failures
propagate. No recurring retry, Qt event-loop wait, native C++ patch, schema upgrade,
proxy geometry or independent identity registry is introduced.

TestComponentBodiesOnly covers native ray picking, Body history, curve/solid/sheet
content, nested overrides, shared views, source-owned external unused filtering,
Undo/recompute, native Sketch editing, cleanup and independent save/reopen. Actual
results and visual acceptance are in WORK_STATE. Reference-use eligibility and
separate operation workflows remain outside this completed increment.

### Geometry eligibility (G1.7b3c)

`geometry.require_access(doc, obj, sub, active=..., active_path=...)` is the shared
read-only boundary for consumers of component geometry. Call it before reading a
native shape, using the originating view's Edit context. It validates catalog and
occurrence ownership and delegates mapped topology/object paths to FreeCAD's native
parser. Native origin axes use object-identity lookup, not shape availability.

Each crossed component link applies its effective saved Part Type. Active Edit
uses its self setting and overrides ancestor restrictions only on the editing route.
Reference and Excluded geometry are rejected. Shared source definitions do not erase
occurrence distinctions; bare foreign members must supply an occurrence path.
Domestic/external unused definitions use their source-owned state. Hidden alone is
not an eligibility restriction; consumers retain their separate visibility checks.
A selected component aggregate is refused if any descendant is forbidden; no partial
replacement shape is constructed. An owned derived feature is checked at its own
identity without following outgoing source links. This supports the U069 ownership
rule but does not implement the separate promotion operation.

Existing Move Components reference reads use this boundary for directions, axes,
axis points and pivots. Their accepted references remain one-time placement snapshots.
Panel tooltips explain the restriction while selection and Edit remain available.
Do not install a global SelectionGate or override Part.getShape: navigation and
native command-specific selection gates have separate responsibilities. Remaining
native modeling/export consumers still need explicit integration; this service alone
does not establish universal enforcement or intercept direct Python shape reads.

TestComponentEligibility covers shared/aggregate rejection, editing overrides,
external unused ownership, no foreign-member bypass, owned source-linked features,
Undo/Redo, exact identity/visibility persistence and actual consumer rejection before
shape reads. WORK_STATE records runtime evidence and scope limits.

### Native export eligibility (G1.7b3d)

`Gui::Application::exportTo` adds a preflight only for documents carrying PlusFormat.
It calls geometry.export_objects to construct and validate the native export payload
before importing the exporter or invoking its options/writer. That adapter calls
geometry.require_export with the originating document. Legacy documents keep their
original dispatch. The recorded export command includes the same check.

The adapter checks unresolved native selection paths with the shared eligibility
service, then verifies that every actual payload object was approved. This preserves
shared-occurrence distinctions that the resolved export list otherwise loses.
Source-owned unused editing uses the originating assembly view. Std_Export falls
back to that view's ExternalEditContext source selection only when its ordinary
active-document selection is empty; legacy selection routing remains unchanged.
Whole-file export
uses saved restrictions without the active branch's temporary Edit override. With no
matching selection, refuse the native fallback that would export all document objects,
including unused catalog entries. Save/Save As and native archive persistence do not
pass through this geometry-export boundary and continue retaining Reference sources.

This increment refuses a selected aggregate containing forbidden geometry; it does
not silently strip child objects or create a replacement compound. Bare catalog or
foreign members still need an unambiguous editing/occurrence context. Direct calls to
individual exporter modules (including Python calls), view-image/PDF export paths and
native modeling commands remain separate integration work. This is not universal
Reference enforcement or a new export UI. TestComponentExport drives Std_Export,
its actual dialogs and a writer probe backed by native BREP export; WORK_STATE owns
build/runtime results and limitations.

#### Placed external export context (G1.7b3m)

Native selection can resolve an external member into its defining document while
its unresolved occurrence remains selected in the assembly view. export_objects
first checks selection in the export document; if absent, it uses the current
component view only when its resolved selection includes an object from that export
document. Native resolved selection supplies the actual deduplicated object payload;
require_export checks every originating unresolved occurrence before options/writing.
An allowed duplicate cannot mask a rejected Reference/Excluded occurrence.

The adapter never substitutes the defining file's whole catalog when its own
selection is empty. Source-owned unused Edit continues using its source selection
and the existing isolation context. Bare foreign members still need an occurrence;
no arbitrary source-link traversal, visibility change or new export geometry is
introduced. File names/options and native writer semantics remain upstream behavior.
Direct writer APIs and view-output paths remain outside this dispatch integration.

### Native modeling intake eligibility (G1.7b3e)

`Gui::componentGeometryError` in ComponentGeometry.h is the shared native-to-Python
bridge for two concrete consumers. It calls `geometry.require_modeling_inputs` only
for a consumer in a component document; ordinary FreeCAD documents retain their
native workflow. The adapter resolves the current view's placed/unused Edit context,
requires the consumer to belong to that component, and applies the existing
occurrence policy to every input. It does not traverse existing feature dependencies.

PartDesign's shared prepareProfileBased path checks unresolved selection before
creating a feature or opening a transaction. Its later native profile-picker callback
rechecks the actual candidate before creation, so a delayed picker cannot rely only
on an earlier selection. Native profile/body/geometry validity checks still apply.
Sketcher's Projection/Intersection external-geometry handler follows pOriginalMsg to
the original occurrence before addExternal and before opening an undo command. A
rejection reports its reason and clears the attempted selection without aborting the
surrounding sketch edit. The existing tool-specific selection gate stays in place;
no global selection gate, shape-reader override or recompute hook is introduced.

This is input admission, not universal reference enforcement. Existing references
and raw Python property/method writes are not reclassified during recompute. Other
attachment, task-dialog reference and non-profile commands still require integration.
No new Add Reference Feature, Sketcher or PartDesign operation workflow is defined.
TestComponentModeling owns focused native intake acceptance; WORK_STATE records
build/runtime evidence separately from the source contract.

### Attachment and shared task reference intake (G1.7b3f)

The native Part TaskAttacher checks the complete unresolved initial-selection batch
before converting occurrence paths or setting any AttachmentSupport entry. The same
boundary checks individual picked references. Typed nonempty references are checked
before changing Support or the line's RefName metadata; removing a reference remains
possible. Rejection uses the existing inline attachment message and leaves the
current support, placement and editor transaction intact.

PartDesign's getReferencedSelection checks the original selection message through
ComponentGeometry.h before resolving it into a shared definition or offering the
native external-reference/copy dialog. The output remains null on rejection, so its
existing callers retain their references. This covers picked Extrude direction,
Revolution/Groove and Helix axes, Draft neutral plane/pull direction, Mirrored plane
and Pattern direction/axis through that shared collector. Ordinary legacy documents
still bypass the component policy; native validity and reference behavior remain.

This does not cover every reference editor. The separate Python AttachmentEditor,
other task collectors (including Extrude up-to-face/shape and Loft/Pipe sections),
combo-box stored references, property-editor/direct Python writes and existing
reference reclassification remain outside this increment. No new promotion/copy
workflow is authorized. TestComponentReferences owns focused native acceptance;
WORK_STATE owns the actual build, runtime and publication evidence.

### Python attachment and Extrude face/shape intake (G1.7b3g)

The separate Part AttachmentEditor applies the same component policy before adding
an attachment extension or opening a transaction when taking initial selection.
Picked references are checked before shortening their original occurrence paths.
Parsed text references are checked as a complete batch before replacing the attach
engine's references or calculating a preview. Apply and OK recheck component input
text, so forbidden text cannot commit an earlier valid preview; rejection preserves
the open task/transaction. Component-task Cancel explicitly closes the application
transaction before display restoration, including the lazy empty transaction left
by Apply, so cleanup cannot create an extra Undo entry. Ordinary legacy files do not
import the Plus policy and retain their existing confirmation/transaction behavior.

TaskExtrudeParameters checks original occurrences for up-to-face, up-to-shape and
selected shape-face inputs on either side before mutation, selection clearing or
picker-mode changes. Typed up-to-face object ownership is checked before the native
setUpToFace helper, which itself writes and recomputes the feature. Rejection leaves
the prior property/field metadata and preview in place and uses existing notifications.
Native face parsing, geometry validation and Pad/Pocket semantics remain unchanged.

Remaining work includes Loft/Pipe section collectors, other feature inputs, stored
combo references, property-editor/raw Python writes, direct exporter/view-output
routes and existing-dependency reclassification. This is not universal enforcement
or a new attachment/Extrude workflow. TestComponentInputEditors owns the focused
acceptance; WORK_STATE records runtime coverage separately from this contract.

### Loft/Pipe profile, section and path intake (G1.7b3h)

`TaskLoftParameters` and the three `TaskPipeParameters` task boxes use the shared
component eligibility bridge before assigning a picked profile, adding a section,
or replacing/extending a main or auxiliary path. Checks follow `pOriginalMsg` to
the original occurrence before native reference normalization. A rejected pick
preserves the prior properties, section/edge lists, preview geometry and transaction;
existing native picker exit/reset behavior remains. Ordinary legacy documents bypass
the Plus policy. Existing C10/U069 rules govern; no new operation workflow is added.

Removing a Loft/Pipe section is cleanup and remains available even if that occurrence
is now ineligible. Pipe edge-removal picks also assign the selected source object in
the native implementation, so those picks need the same admission check; list Delete
continues to remove from the stored reference without introducing another source.
Native geometry, reference-copy dialogs and section ordering remain unchanged.

This is picked-input admission, not a recompute hook or retrospective validation of
stored dependencies. It does not cover raw property/Python writes, other operation
collectors or deferred Add Reference Feature design. Tests and bounded acceptance
are recorded in WORK_STATE; this is not full Group 1 acceptance or owner delivery.

### Shared dress-up and transformed-feature intake (G1.7b3i)

`TaskDressUpParameters` checks the original picked occurrence before appending an
edge/face to the stored Base reference. Toggling an existing entry off and list
Delete remain cleanup, without admitting new geometry. Its shared check also guards
Add All Edges before reading geometry or opening a transaction. Fillet/Chamfer Use
All Edges checks the stored base before enabling; rejection restores the checkbox
without changing the property, picker/list state or preview. Disabling remains
available. A stored-base action has no picked occurrence; it checks the current
component Edit context and the stored source ownership through the shared policy.

`TaskTransformedParameters` checks a newly picked Original against that policy
before list/property mutation or transaction creation, retaining the original
occurrence path. The top transformation is the consumer when a nested transformation
task is involved. Existing-entry removal remains available. Ordinary legacy files
bypass these Plus checks; native geometry, dialogs and operation choices remain.

This integrates C10/U069 eligibility, not new operation workflows. Command-start
preselection is covered by the following G1.7b3j boundary; other collectors, raw
property/Python writes and retrospective reclassification remain separate. Tests use
native Fillet/Chamfer controls and a Linear Pattern; this does not certify every
geometry variant served by the shared classes. WORK_STATE owns runtime acceptance.

### Dress-up and transformation command admission (G1.7b3j)

`Command.cpp` checks the active backend Body and the unresolved complete selection
through `componentGeometryError` before dress-up selection clearing/edge expansion,
transformation Feature filtering, transaction creation or feature/Tip mutation.
The same check precedes the separate conversion of an existing transformation into
Multi-Transform. An empty selection still requires explicit component Edit and
consumer ownership; native whole-shape/no-selection behavior then remains available.
Legacy documents bypass the Plus policy before its Python import. Chamfer clears
preselection only after shared preparation succeeds; rejection retains the selection.

The Pattern task routes Add/Remove Original selections only to the Original
collector. Rejected or duplicate Originals no longer fall through to direction/axis
parsing, and a rejected addition leaves the picker available for another selection.
This adds no operation workflow, new geometry semantics or saved schema. Native
active-Body resolution remains upstream behavior; the guard runs once a Body is
available. Other command families, raw writes and existing dependency reclassification
remain separate coverage boundaries. WORK_STATE records build and runtime evidence.

### Native Boolean ownership within a component (G1.7b3k)

Native PartDesign Boolean `Group` is an ownership group, not merely a list of
source dependencies: adding a tool removes it from its former GeoFeatureGroup.
`document.owned_children` recognizes that native ownership alongside Part/Body and
Origin ownership. Document validation and `document.owned_path` share that contract;
geometry eligibility reuses the same path traversal. Arbitrary property links,
BaseFeature dependencies and component-linked definitions are never traversed as
ownership. Orphans, cycles and multiply owned contents still fail validation.

History projects a Boolean's owned tool features before the Boolean and recursively
hides backend Body containers. Panel selection and feature Edit use the full native
ownership path, retaining nested tool feature editing without changing identities,
geometry algorithms or serialized native data. No schema migration is introduced.
This fixes same-component Boolean results previously appearing to contain orphaned
tools and thus failing component save validation.

Cross-component Boolean intake is unresolved: native grouping can transfer a tool
out of a different shared definition, altering all its instances. The reviewed C06,
C09 and C10/current owner instructions settle preservation, hidden backend Bodies
and mandatory promotion of Reference geometry, but do not specify Boolean tools
from another Full Component. An owner question is pending: require an owned linked
reference first (recommended), create one automatically, or intentionally move the
source tool. Do not infer a decision from native behavior. This increment implements
only the independent ownership prerequisite; Boolean command/picker eligibility
checks and cross-component behavior remain unfinished. WORK_STATE owns acceptance.

### Persistence contract

Use **Save As** with **FreeCAD Plus assembly bundle (.cadassy)** to
package the top-level document and its defining files into a single ZIP
archive. The bundle has a versioned manifest and a portable native
`.cadprt` graph. Native object and component identities, feature history,
occurrences and placements are preserved. FreeCAD Plus unpacks into an
isolated working directory and validates every file link before opening.

Creating a bundle from a saved assembly leaves the source files and
their open tabs in place. Save the assembly and its changed external
components first. When the bundle itself is open, **Save** publishes
edits to its private documents back to one archive. **Save As** can
move that bundle session to a new archive. The original defining files
and PLM revisions retain separate ownership. Collection attachments are
workspace organization and are not resolved from inside a bundle.

`.cadprt` retains the native FreeCAD archive and object/property serialization,
with component metadata that explicitly identifies the format and schema revision.
It is not a renamed legacy file with an assumed component structure. No historical
`.cadprt` schema is adopted implicitly. No owner files have been converted.

The schema owner is [freecad_plus/document.py](../src/Mod/FreeCADPlus/freecad_plus/document.py).
New files and conversions use schema 5; optional saved display choices extend schema 4. Schemas 1 and 2 remain readable/savable
with their original single-definition/single-instance bounds (schema 1 is Body-only).
Hierarchy operations require the explicit, undoable `hierarchy.upgrade(doc)` on an
older file; it validates the existing graph before changing only the schema marker.
External imports require `external.upgrade(doc)` to schema 4, adding native import
metadata in an undoable transaction. Schema 3 remains readable/savable without
automatically enabling external catalogs:

| Stored item | Native representation |
| --- | --- |
| Marker | File-root `PlusFormat = FreeCADPlus.ComponentDocument` |
| Revision | File-root integer `PlusSchema`: 1, 2, 3 or 4 |
| Definition catalog | File-root native `Definitions` PropertyLinkList |
| Imported catalogs | Schema-4 file-root `Imports` PropertyXLinkList targeting external file roots, with ordered source document UUIDs in `ImportIdentities` |
| Placements | File-root or parent-definition Group containing App::Link; copy-on-change disabled, no array elements or scale |
| Definition content | Native App::Part Group containing backend Bodies/geometry; schemas 3/4 additionally own child App::Links |
| Identity | Native Document.Uid and object Name; native object IDs also survive tested reopen |
| World frame | File-root Placement fixed at identity; native Origin/planes reused |
| Definition frame | Schema 3 preserves native definition Placement, including legacy Part frames; native LinkTransform controls how occurrence placement composes with it |

Ownership validation follows native groups and Origins, not arbitrary dependency
links. Orphaned objects, multiple roots and invalid targets are rejected. Schema 4 permits
native external catalog and instance links; arbitrary cross-file modeling dependencies
remain refused. Empty files and unused definitions are valid. Further content
migrations remain explicit; these service bounds are not final product restrictions.

[editing.py](../src/Mod/FreeCADPlus/freecad_plus/editing.py) uses the native per-view
`PlusEdit` active-object slot with a file-root-relative occurrence path, plus native
`part`/`pdbody` slots carrying the same full occurrence path. Selection never updates this context. A fresh reopen starts
in File Edit. Sketch creation supplies a Body automatically; the Pad adapter creates
the native PartDesign feature. History includes owned sketches/features/geometry
while excluding Body containers and child-instance links.
Native Sketch and Pad editors are retained and tested.

[hierarchy.py](../src/Mod/FreeCADPlus/freecad_plus/hierarchy.py) owns definition
creation, placement, movement and occurrence resolution across defining files. Definitions have one catalog
entry regardless of how many times they are placed. A child link belongs to its
parent definition, so its local placement is shared by every occurrence of that
parent. A full path of links selects one occurrence; a bare nested link is ambiguous
and is rejected. Native getSubObject composes world placement, including rotations
and LinkTransform. New hierarchy links use LinkTransform=true to include an existing
definition frame; legacy link transform modes and authored placements are preserved.

Add-instance checks reachability before creating a native link or transaction.
Validation checks all definitions, including unused ones, for cycles and checks
structural ownership separately from dependencies. Transaction validation now runs
before recompute as well as afterward, preventing invalid component graphs from
being traversed by recompute. Shared DAG branches are not mistaken for cycles.
Removing/undoing an occurrence invalidates its Edit path rather than selecting
another occurrence. Per-view contexts remain independent.

These are opt-in Python entry points, not replacements for File > New or arbitrary
workbench commands. Their ownership/Edit guards apply at these entry points. The
complete component panel and broader command routing remain later work; the stock
tree is still present alongside the explicit panel opt-in. No new toolbar placement or interface preference is implied.

The importer checks archive metadata before restoration and validates the restored
native graph. Unknown/future versions and renamed legacy archives are refused.
The save adapter assigns the exact FileName and invokes native save(), preserving
CheckExtension and native backup settings. It requires native safe-save BackupPolicy
rather than disabling safeguards. Pending transactions and partial loads are refused;
failed saves restore the previous filename/root label and retain GUI dirty state.
Only successful native save and archive verification clear that state.

Persist the file root, definition catalog, instance targets/local placements,
component ownership, import references and necessary history associations. Later
stages add confirmed parent-owned Part Type settings. Native objects retain
features, expressions, attachment references, geometry and appearance data.
Do not serialize transient edit-isolation rows or their temporary display changes.

Validate the marker, supported schema, identity uniqueness, ownership and native
references on load. A repeated open/save must not add roots, definitions or links.
A newer unsupported schema must be refused without rewriting the source. Older
schema upgrades must have an explicit versioned migration and recovery behavior.

Use native save/restore and transaction services. A failed save must leave the
previous valid file recoverable and must not claim success or clear dirty state.
Retain native backups and verify the actual final filename and a fresh-process
reopen. `.cadprt` extension handling needs explicit integration: stock
`Document::saveAs`/`saveCopy` append `.FCStd` for an unfamiliar extension when
`CheckExtension` is enabled. Do not disable that preference globally or silently
produce `name.cadprt.FCStd`.

### External files and conversion boundary

An external definition remains owned by its defining file; importing catalogs
and placing selected definitions are distinct actions. Cross-file references must
identify the actual file and definition, never substitute a same-named domestic
item. Validate file-import and component-nesting cycles before committing mutations.
The implemented [external service](../src/Mod/FreeCADPlus/freecad_plus/external.py)
uses native `PropertyXLinkList` for imported file roots and ordinary `App::Link` for
placed definitions. `import_file(doc, source_doc)` requires both files already saved
as `.cadprt`, matching the native XLink prerequisite. It imports the complete catalog
without creating an occurrence. `catalog(doc)` projects domestic definitions first,
then nested imported-file groups; `qualified_label` qualifies external names by file.
Labels never resolve identity. A shared imported file in two branches is valid;
file cycles and component cycles are refused before mutation/recompute.

Occurrence resolution changes defining document at each link in the full path.
The native per-view Part/Body contexts stay rooted in the assembly tab. Sketch/Pad
adapters transact against `definition.Document`; `save_definition(definition)` saves
only that defining file. Native cross-document dependency updates can add Undo
entries to importing files as well. This is native transaction behavior, not a
multi-file atomic disk save. Saving the assembly does not save dirty source geometry.
Save new external definitions and changed intermediate import catalogs before an
assembly that references them; otherwise preflight refuses to replace its archive.
A defining file with open dependents cannot change location through this Save API.

Before native restore, `archive_graph` reads every declared dependency's native
XLink path, format/schema, document UUID, root and definition names. Missing files,
wrong identities, unknown schemas, undeclared targets and import cycles fail before
opening any documents. Open-document identity conflicts are refused; a later native
restore/validation failure closes only newly opened documents. There is no same-name
fallback. Recovery at this stage is restoring the original file/path/identity and
retrying, which is tested. Relocation/search dialogs and path rewriting remain
unimplemented. Concurrent external replacement between preflight and native I/O is
not an atomic filesystem guarantee; retain native backups and check save failures.

`copy_definition(source, destination, label, placements_to_replace=..., child_labels=...)`
creates an independent native recursive graph in either storage direction. Nested
shared targets are copied once and remapped by the native copy service. It refuses
any surviving source dependency and rolls back unsupported graphs. Destination
names must be unique; callers provide conflicting child names explicitly. Replacement
placements must be explicitly supplied (an empty tuple retains all); only selected,
destination-owned links targeting the source are retargeted, preserving placement.
Copies and replacements are one undoable destination transaction. The original
external definition remains usable. The owner-facing placement checklist and storage
selection dialogs are still future UI work, not implicit defaults approved here.

Legacy conversion means `.FCStd` -> a separately saved `.cadprt`, preserving the
original source file. Inventory objects, native links, expressions, attachments
and placements before conversion. Keep editable native features where possible;
preserve recoverable final solid/curve geometry as explicitly identified
nonparametric content where conversion is unsupported. Report any loss of
parametric editing or unresolved dependency. Do not silently discard content.

Reparenting must preserve world placement and valid subelement references; it
cannot be considered successful merely because the final shape looks similar.
Validate conversion by editing, recomputing, saving, closing and reopening.
The initial converter is [conversion.convert_file](../src/Mod/FreeCADPlus/freecad_plus/conversion.py).
Its supported fixtures include domestic native Part trees/shared Part links, empty
files, a single native Body and its owned features, a single Part Box, and standalone
static Part features (including curves).
It creates only the required file root, definition wrapper and linked occurrence;
it never calls the new-file Part001 initializer. Names, labels, native object IDs,
authored placements, expressions and dependencies are checked before publication.
Native restore must account for every archived object. External references, scaled
or array/copy-on-change links, scripted Body graphs, mixed unowned content and other
unsupported graphs remain deferred, with no output written on rejection.

[legacy_hierarchy.py](../src/Mod/FreeCADPlus/freecad_plus/legacy_hierarchy.py) reuses
existing App::Parts as definitions, including their original Placement, Origin,
names, labels and IDs. Direct nested Part membership is replaced by an identity
App::Link with LinkTransform=true; original child links keep their targets and
transform settings. Former top-level Parts receive corresponding root occurrences;
top-level existing links remain instances. Original placement visibility is copied
to new occurrences before stored definitions are hidden. ConversionReport records
part_instances and replaced_group_edges. Only those intentional structural edge
replacements are excluded from the native dependency-preservation comparison;
other native references, expressions and authored placements remain checked.
Supported Parts can own geometry/Bodies and child instances at the same time.

#### Legacy Boolean tool ownership (G1.7b3l)

Both standalone Body and Part-hierarchy conversion use legacy_hierarchy.body_objects
with document.owned_children. A standalone supported graph has one outer Body;
Boolean-owned tool Bodies are nested content rather than independent roots. Native
Boolean Group, nested Body/Origin/features, expressions and dependencies stay intact.
The converter wraps only the outer Body or reuses the existing Part definition.
General dependencies and link targets never establish structural ownership.

Preflight rejects circular/multiple ownership, scripted features at any owned depth,
Parts inside Body graphs, independent root Bodies and unowned content. Existing
isolated restore, identity checks, explicit fallback and exclusive publication rules
remain. This preserves already-authored legacy graphs; it does not decide how new
Boolean commands may consume tools from another component. Acceptance uses one
nested tool Body in a Fuse, standalone and within a shared Part hierarchy. Other
Boolean modes and deeper graphs are not certified by this increment.

Conversion reads the on-disk FCStd into a separate native document, even when the
source is open with unsaved changes. The source is never saved or mutated. The
converted file gets a distinct native document UUID; its source UUID and original
object inventory are retained in the file-root ConversionReport JSON. This makes
the two retained files distinct while preserving native object identity within the
converted graph. FreeCAD itself regenerates duplicate document UUIDs on concurrent
restore; conversion deliberately assigns a new one consistently, regardless of
whether the source is open. This is not an external-reference migration.

Unknown standalone valid Part-derived shapes can be recovered only with explicit
`allow_geometry_fallback=True`. The new copy becomes a static Part::Feature,
retaining its name, label, shape and placement; source type is stored on the result.
ConversionReport records lost parameters/expressions and replacement object ID.
Body graphs are not silently flattened. Ordinary supported static geometry is kept
as its existing native type. No owner files have been converted during validation.

The destination must be new. Native safe-save runs in a temporary directory beside
it; an exclusive atomic hard link publishes the completed archive, then staging is
removed. Filesystems without hard-link support fail without replacing a source or
destination. Failed restore, conversion, validation or save closes only the working
copy and restores the prior active document. ConversionReport and the return value
make fallback warnings inspectable without inventing a conversion dialog.

Older fork `.cadprt` files need their own identified migration fixtures; do not
interpret them using the new schema merely because their extensions match.
Export back to `.FCStd` and direct `.cadprt` opening in stock FreeCAD are not
promised by this contract. They require separate compatibility decisions.

## Key invariants

1. One file root per component document; new-file Part001 creation occurs once.
2. Definitions, placements and visible occurrence paths have distinct roles.
3. Shared edits do not create independent definition copies accidentally.
4. File Edit cannot create file-owned modeling geometry.
5. Native geometry, expressions, dependencies and undo behavior remain authoritative.
6. Display state cannot bypass Excluded or make unpromoted Reference geometry a
   modeling input. Detailed Add Reference Feature interaction remains undefined.
7. Rename, save/reopen and conversion do not silently alter object identities,
   placements, reference targets or original workbench access.

## Failure and recovery behavior

Preflight ownership, reference and cycle checks before mutations. Group a logical
component mutation into a native transaction; abort failures without leaving a
partial definition, extra instance or stale Edit target. Treat view refresh as
presentation, not as an opportunity to recreate document objects.

Preserve unknown/unsupported native content where safely possible; report the
limitation rather than pretending it is a fully migrated editable feature.
Ambiguous external targets and missing definitions must not resolve by matching
labels. Do not overwrite a legacy source or silently downgrade a newer schema.
Native transactions are not a multi-file atomic-save guarantee. G1.5 checks missing,
replaced and unsupported dependencies, missing definition targets, unsaved catalog/
definition ordering, failed defining-file saves, retry and source-only persistence.

No owner clarification is required to begin the single-component pilot. Before
later dependent stages, resolve the deferred Add Component/Add Reference Feature
interactions, unconfirmed destructive/history/relationship controls, and whether
reverse `.FCStd` export is wanted. The pilot must report its limits explicitly.

## Source references

The native source establishes reused mechanisms; the pilot tests establish the bounded behavior above:

- [Document](../src/App/Document.h) and [serialization/save implementation](../src/App/Document.cpp):
  native Uid, ZIP/Document.xml serialization, save/restore and filename handling.
- [Part](../src/App/Part.h) and [origin groups](../src/App/OriginGroupExtension.h):
  native geometric grouping and Origin ownership.
- [Link](../src/App/Link.h): shared target, LinkPlacement, LinkTransform and copy-on-change.
  Schema 3 retains native transform behavior and keeps ordinary instances shared.
- [PartDesign Body](../src/Mod/PartDesign/App/Body.h): native feature grouping and Tip semantics.
- [Confirmed component behavior](ui-ux-specs/COMPONENT_PANEL.md#confirmed-requirements),
  [movement ownership](ui-ux-specs/TASK_PANEL.md#move-components),
  [edit display](ui-ux-specs/MODEL_VIEW_WINDOW.md#component-editing-display), and
  [owner evidence](ui-ux-specs/EVIDENCE_AND_DECISIONS.md): authoritative intent.

- [Pilot acceptance suite](../src/Mod/FreeCADPlus/TestComponentPilot.py): native ownership,
  context isolation, geometry, rollback/Undo/Redo, persistence and legacy controls.

- [Legacy conversion tests](../src/Mod/FreeCADPlus/TestLegacyConversion.py): native feature
  preservation, explicit fallback, source protection and fresh-process editing.

- [Hierarchy acceptance](../src/Mod/FreeCADPlus/TestComponentHierarchy.py): shared edits,
  native occurrence contexts, placement, cycles, schema upgrade and legacy Part/link conversion.

- [External-definition acceptance](../src/Mod/FreeCADPlus/TestExternalDefinitions.py):
  nested catalogs, external Edit/save ownership, independent copies, source protection,
  cycle rejection, failed save/recovery and fresh-process shared updates.

- [Panel interaction acceptance](../src/Mod/FreeCADPlus/TestComponentPanel.py): actual
  Qt single/double clicks, native occurrence selection, tab/stale-row guards, external
  Edit, origin visibility Undo/save/reopen and observer cleanup/idle behavior.

- [Native view context](../src/Gui/MDIView.cpp),
  [Python entry point](../src/Gui/MDIViewPy.cpp),
  [active-object lifetime](../src/Gui/ActiveObjectList.cpp),
  [native editor routing](../src/Gui/Document.cpp) and
  [tree view synchronization](../src/Gui/Tree.cpp): explicit, transient catalog routing.
- [Unused-model acceptance](../src/Mod/FreeCADPlus/TestUnusedModels.py): domestic and
  external selection/editing, source ownership/save, isolation, view and deletion lifecycle.

### Definition rename (G1.6c5)

hierarchy.rename_definition changes only the native definition Label in a single
transaction owned by the defining document. Names must be nonempty and unique
among that file's domestic definitions; equal labels in separate files remain
valid. Native names/IDs, shared links, placement and geometry are retained. Cancel,
unchanged names and preflight refusal do not add an Undo entry. Read-only Label
properties are refused; if the native assignment alters the requested name, the
transaction rolls back rather than silently substituting another name.

The Component Panel offers Rename for Models, placed occurrences, the temporary
unused row and the active component heading in History. Renaming an occurrence
renames its shared definition and all displayed uses; it is not a per-instance
alias. The prompt makes that scope explicit. Menu
placement is a routine implementation choice for the owner's C09 rename permission,
not a recovered exact menu layout. File rows and History features are outside this
action. History's heading is a presentation-only row with the active definition
and exact occurrence path; it spans the eye/name columns at the far left, has no
eye or drag action and is excluded from geometry selection. History feature drop
positions count only feature rows, excluding both heading and coordinate rows.
Its Rename menu uses the same service and additionally rechecks active component
and occurrence context before accepting. The dialog rechecks tab, identity, catalog
membership, current name and native task/transaction state before committing.
Native observers update labels and
component window titles without polling or replacing stable rows. External names
remain qualified by defining file, and saving uses that source's existing service.

### Models file import (G1.6c6)

The Models menu, including its blank background and imported-file group rows,
exposes Import Models from File. The chooser names the defining file of the active
Edit component; file Edit targets that file itself. The action rechecks the tab,
active definition and native task/transaction state on acceptance. C09's October 9
14:03 and 19:00 UTC owner messages establish source-owned nested catalogs and the
separation of import from placement; the menu label/location is an implementation
choice. Add Component placement remains deferred.

external.import_path uses the existing archive/identity preflight and import_file
transaction. document.open_document(hidden=True) uses native hidden loading and
restores the previously active document without creating a source view or changing
Edit. Existing open source documents remain open. Failure closes only documents
opened during this attempt; expected archive/XML/file errors become panel feedback.
Successful imports remain open as native cross-file dependencies. Destination and
source must already be saved; the action does not silently save either file.

Only the owning file's Imports and ImportIdentities change in one native Undo step.
Repeated direct imports are no-ops; file cycles are rejected. Models projects nested
catalogs through the existing observer path. No definition/object identity, native
placement or Part Tree instance is created or rewritten. Cancel and refused actions
create no Undo step. Persistence uses the existing defining-file save service.
TestComponentImport covers the native menus/chooser, closed nested sources, external
Edit ownership, cancellation/duplicate/cycle/error guards and independent reopen.

### Boolean input admission (G1.7b3n)

PartDesign_Boolean calls the existing componentInputsAllowed helper before opening
its transaction, creating the Boolean or handing a normalized selection to native
addObjects. The complete unresolved selection is checked; a mixed selection is
rejected as one command before any tool can change ownership.

TaskBooleanParameters checks the original selection event through
Gui::componentGeometryError before adding a tool. It follows pOriginalMsg back to
the assembly occurrence so shared/external definitions cannot lose their contextual
Reference/Excluded restriction during native selection resolution. Refusal reports
the existing component-policy error, leaves the current list/model/transaction
unchanged and retains Add mode. Removal remains cleanup and bypasses admission.
Ordinary non-component FreeCAD documents bypass the Plus policy.

This integrates the October 11 Reference prerequisite with existing native Boolean
intake. It neither implements Add Reference Feature nor defines cross-component
Full Component tool transfer/copy behavior. Native same-component ownership,
operation types, recompute and existing dependencies are unchanged. Existing saved
features are not rewritten on recompute. TestComponentBooleanInputs covers refusal,
context checks, native picker continuation/removal and legacy bypass; the affected
Boolean ownership tests cover accepted creation, Undo/Cancel and persistence.

### Part Boolean eligibility and ownership (G1.7b3o)

Cut, Common and Fuse check the full unresolved selection before native shape checks
or transactions. DlgBooleanOperation checks its actual two list inputs before Apply
can create geometry. A Part-local bridge calls geometry.require_part_boolean_inputs,
which reuses the shared occurrence policy and requires an edited component. The
currently supported destination is that component's defining document; inputs must
be owned by the edited definition. The dialog's bare catalog objects cannot infer a
foreign occurrence, so such inputs are refused rather than acquiring permission
from an unrelated current selection. Reference geometry still requires the explicit
Add Reference Feature prerequisite.

BOPFeatures preflights component inputs before creating the native result. For this
component path, its existing move_input_objects service hides inputs but preserves
their original containers and returns the edited definition as result owner. Native
Base/Tool/Shapes dependencies are references, not ownership edges. Keeping source
features owned preserves History, document validation, Undo and save/reopen. Native
legacy files retain the upstream remove-from-parent behavior. This covers the six
existing BOPFeatures creation methods; it does not replace native shape algorithms.

This bounded integration does not define cross-component tool transfer/copy or
source-file routing through an importing assembly. Unsupported destinations/inputs
are refused before mutation. Direct Section, compound/split/join commands and other
geometry consumers remain separate. TestPartBooleanInputs covers command refusal,
accepted Cut/Common/Fuse ownership and Undo, dialog refusal/Apply, legacy bypass,
and independent persistence/source-edit recompute. WORK_STATE owns acceptance.

### Direct Part Section integration (G1.7b3p)

Part_Section checks unresolved component selections through the existing Part
Boolean preflight before transaction creation. Component files then reuse
BOPFeatures.make_section: inputs keep their original ownership, the native
Part::Section result belongs to the edited definition, and History includes its
sources before the result. The command retains the upstream line material inherited
from the base shape. Ordinary legacy files execute their original command body,
including unchanged parenting and appearance. The shared component-document probe
is factored out of the existing Part Boolean bridge without changing its policy.

The same local-input/defining-document support boundary as G1.7b3o applies. No new
Section algorithm, task workflow or cross-component transfer policy is introduced.
Four focused cases in TestPartBooleanInputs cover command refusal, accepted
ownership/Undo/save, the existing dialog's Section Apply/Undo, and legacy parenting/
policy bypass. A separate-process fixture checks persisted identity, dependencies
and source-driven section recompute. WORK_STATE owns the results and limitations.


### Part Compound integration (G1.7b3q)

Part_Compound checks the complete unresolved selection through the existing Part
preflight before native normalization or transaction creation. Its component path
creates the native Part::Compound in the edited definition; original input owners
remain unchanged. The original ordered, duplicate-free Links assignment and native
shape algorithm are retained. Links are dependencies, not ownership edges. Native
ViewProviderCompound still hides the sources and propagates their face appearance.
History includes the owned inputs before the compound. Legacy documents use the
original command creation path and bypass the component policy.

The same local-input/defining-document support limit as G1.7b3o applies, including
unused-model editing. The helper retains its existing require_part_boolean_inputs
name; its support/error wording now covers both Boolean and Compound consumers.
No cross-component transfer policy or Add Reference Feature workflow is inferred.
Compound link editing/drag-and-drop and other geometry consumers remain separate
intake paths; this milestone covers creation through Part_Compound only.
TestPartBooleanInputs adds four focused Compound cases and a separate-process
identity/dependency/source-edit probe. WORK_STATE owns build and runtime results.


### Compound link-edit admission (G1.7b3r)

ViewProviderCompound preflights new inputs at native drop eligibility, full-context
drop, bare drop and replacement hooks. Occurrence-qualified drops retain their
owner/subname until the shared component policy checks Reference/Excluded state.
Tree replacement also queries the Compound parent's full-context drop preflight
before its later identity-only replaceObject call and before any model mutation.
The target compound must belong to the edited component. The currently supported
inputs belong to that same definition, edited from its defining file, matching the
creation support boundary. Component compounds explicitly force drop-only behavior,
overriding the native extension's transfer permission to preserve original owners.
Legacy transfer permission is unchanged; Links remain dependencies. Removal through dragObject retains its native cleanup
behavior without an admission check.

DlgPropertyLink checks additions to Part::Compound.Links before accepting and keeps
the dialog open on refusal. PropertyLinkItem repeats the same preflight for every
selected target before its first write, protecting multi-object property edits.
The validator compares stable document/object/subpath identity, ignoring the cached
labels that native SubObjectT equality also compares, so removal/reordering
without additions remains available. Other object types/properties and ordinary
legacy documents retain their native behavior. This is a GUI consumer boundary:
scripting, file restore and recompute do not acquire a global property hook.

No new task workflow, reference promotion or foreign component transfer policy is
introduced. TestPartBooleanInputs owns focused native drop/replacement/property
editor checks and independent persistence; WORK_STATE owns actual acceptance and
remaining coverage limits.

### Split/join creation integration (G1.7b3s)

Native Boolean Fragments, Slice to Compound, Slice Apart, XOR, Connect, Embed and
Cutout preflight the full unresolved GUI selection before opening a transaction.
The shared component policy rejects unpromoted Reference, Excluded, missing Edit
and unsupported foreign inputs. Accepted inputs belong to the edited definition,
in its defining document. Native input links, algorithms and error dialogs remain.
This applies component rules to existing operations; no new operation workflow or
cross-component transfer policy is established.

New native feature results join the edited definition within the same transaction.
Slice Apart uses the native explode helper's ungrouped option and owns its Slice
and each native filter directly in component History. A separate document group is
not introduced into the component schema. Insertion is sequential because upstream
GeoFeatureGroup batch insertion expands shared coordinate-system dependencies
against the old membership and can duplicate related filters. Each sequential call
sees updated membership. Inputs retain their original ownership; native Abort rolls
back result creation and ownership together. Ordinary legacy documents retain
native parenting, including the Slice Apart group.

This boundary covers command creation, not later link/property editing, raw Python
assignment, file restoration or recompute. Those editing consumers are next.
TestPartBooleanInputs owns the focused command/ownership/Undo/persistence cases;
WORK_STATE records actual acceptance and limits. Add Reference Feature is separate.

### Split/join property-editor admission (G1.7b3t)

The existing DlgPropertyLink and PropertyLinkItem preflight now recognizes the
specific upstream Python proxy types for Boolean Fragments, XOR and Connect
(Objects), Slice (Base/Tools), Embed and Cutout (Base/Tool), and CompoundFilter
(Base/Stencil). The explicit proxy/property mapping lives in geometry.py. Matching
a generic Base or Objects property name alone does not opt another Python feature
into this policy. Ordinary legacy documents bypass the policy import.

Only newly admitted links are checked. The shared modeling validator requires the
consumer and new inputs to belong to the edited definition in its defining file,
and checks Reference/Excluded access before mutation. Removal/reordering remains
available without admitting new geometry. Rejected dialog acceptance leaves the
dialog open; the existing property item preflights every selected target before
writing any of a multi-feature edit. Native algorithms, property types, dependency
links, Undo and restore/recompute services remain unchanged.

This increment covers the property editor only. Split/join tree drop and replacement
are separate consumers and remain next; direct Python assignment is not intercepted.
No new workflow, automatic Add Reference Feature or foreign ownership policy is
inferred. WORK_STATE owns build/runtime evidence and the stopping boundary.

### Independent UI presentations (G1.6d)

General/Application owns three independent integer preferences: ModelPanelUIMode,
ToolbarUIMode and TaskPanelUIMode. Zero (and an absent key) selects Plus; one selects
Classic. The first three Application rows are the corresponding PrefComboBoxes.
Apply persists each choice and invokes the shared presentation controller. Cancel
does not apply draft choices. Native preference reset restores the Plus defaults.

FreeCADPlus/InitGui.py installs ui_modes at ordinary startup. A single-shot timer
coalesces startup/workbench events, without idle polling. Plus shows the Components
dock and hides the native tree while retaining the native property editor. Classic
hides Components and restores the native Model tree. Independent tree/property dock
layouts are also respected. On Plus startup/entry or replacement of the native
property dock, the controller stacks Components above Properties in the left dock
area. Ordinary workbench refreshes preserve the dock sizes. Components is
discoverable through the native Panels
menu. Closing/hiding the managed dock retains backend observers and Edit/view
contexts; changing UI mode never changes geometry eligibility or document schema.
The component panel can still be constructed explicitly by developer tests.

Toolbar and task modes initially use the same native presentation definitions and
commands. This is the owner's requested Classic-copy starting point; no new toolbar
layout or consolidated task workflow is claimed. Keeping command identities avoids
duplicated callbacks, features and Undo. Future Plus presentations must bind to the
same updated component/operation services as Classic adapters. In particular, native
Pad and Pocket already share PartDesign::FeatureExtrude::buildExtrusion, with fusion
and subtraction options supplied by their adapters. Both use the existing component
input protections independently of UI choice. This does not claim completion of the
planned consolidated Plus Extrude interface or every legacy adapter.

UI selection is presentation state, not a feature flag for using an old backend.
Native object/property identities and existing-file restore/recompute stay intact.
The native property editor and active native tasks remain available while mode
changes. Remaining normal component command/legacy-conversion integration and
unimplemented operation workflows retain their separate scope. TestUIModes (inside
TestComponentPanel.py) owns bounded acceptance with an isolated settings profile;
WORK_STATE owns results and delivery evidence.

## Native New File and definition-only New Part

Std_New calls document.new_document in both UI presentations: it creates the file
root, ordinary Part001 definition and its initial linked occurrence, then enters
Edit on Part001 and selects Components > History. Low-level App.newDocument remains unchanged for
upstream callers, macros and legacy fixtures.

Std_Part calls hierarchy.new_part for component documents or genuinely empty
native documents. It adds one unique PartNNN definition to the current defining
file's catalog, without creating links or moving selected objects. Creation activates
the new definition and selects History through `panel.show_created_component`.
Editing an external model targets that model's defining file and Undo stack while
navigation remains in the initiating view. The empty
native-document case initializes only the file frame and one unused definition in
one transaction, then activates the new component. Existing nonempty legacy documents retain
the native Part path; this command does not silently convert loaded legacy content.

After creation navigation, `show_created_component` clears native selection and
synchronizes the panel trees. Component activation is separate from selection:
the new component stays editable, History has no selected row, and native empty-
selection watchers can display Create Geometry. There is no queued selection clear.

The native command is shared across Classic/Plus presentations; the full storage
chooser and separate instance-placement workflow remain deferred. Acceptance is
owned by TestNativeComponentCreation and WORK_STATE.

Generic definition factories, import and copy do not invoke creation navigation.
Classic model-panel presentation remains hidden while its shared component context
and stored History tab follow creation. Subsequent feature tasks restore History
when it was the tab selected before entry.

The native PartDesign single-sketch task watcher has separate Plus and Classic
command lists, selected dynamically by TaskPanelUIMode. Plus aliases in `idle_tasks`
reuse native command activation/enabled state; Classic retains native labels/icons.
Component Extrude/Revolve dispatch is independent of task presentation mode.
The Start Part/New Body watcher is removed in both modes. Other contextual actions,
native legacy documents and backend result Bodies retain their existing behavior.

## Independent Plus toolbar presentation (TB.1 / TB.2a / TB.2a1 / TB.2b)

Ribbon.mode_workbench identifies the mode by its registered native workbench name;
Ribbon.mode is display text only. Design tabs share PartDesignWorkbench as their
mode owner, while every additional workbench owns its own route. Mode selection,
selector refresh, tab construction and Design selection-policy scope use that
identity. Duplicate, translated or renamed display labels cannot select another
workbench's row or give an added workbench the Design layout/policy. No workbench
identifier, visible label, command, toolbar definition or saved preference changes.

`freecad_plus/toolbar_layout.py` owns Plus modes, tab routing and Modeling groups.
`freecad_plus/toolbars.py` owns a separate Qt toolbar/ribbon widget tree, installed
through `ui_modes`. Classic toolbar widgets retain their parents, actions and native
layout. Plus shares native QActions/QMenus rather than command callbacks or feature
implementations. Native grouped commands therefore own their remembered choice;
Plus-only combined groups save their selected command under
`BaseApp/Preferences/FreeCADPlus/Toolbars`, resolving a selection by its native
command data rather than Python QAction wrapper identity. Shared actions retain native enablement,
checked state, shortcuts, tooltips, icons and transactions. Native commands remain
available through the copied Home/All Tools groups and the original workbench menus.

For Plus-only combined groups, SplitButton enables the control whenever a visible
menu choice is enabled. QToolButton's default behavior would disable the arrow
along with an unavailable remembered action. Native QAction states are never
changed: clicking an unavailable default dispatches nothing, while its enabled
alternatives remain accessible through the menu. When every choice is unavailable,
the control disables. Native action events/signals update this aggregate state
without polling or page rebuilds. The remembered command changes only on selection,
and Qt continues to own the appearance, popup, keyboard and dispatch behavior.
Native Classic groups and their existing availability logic are unchanged (TB.2a2).

Plus owns caption layout: complete plain text, at most two balanced lines, with
natural minimum widths for long words. The scroll area's minimum height includes
page content and its horizontal scrollbar. Unavailable controls use the native
forbidden icon while keeping full accessible names/tooltips and disabled state;
this preserves the medium/small icon-only hierarchy without inventing operations.

Tab/mode navigation activates the corresponding available workbench, so its native
command lifecycle remains authoritative. An active task/editor prevents a ribbon
switch to a different workbench. View is presentation-only. Missing workbenches are
disabled; other registered workbenches remain selectable. There is no idle polling.
All Tools uses the complete ordered `Workbench.getToolbarItems()` inventory, which
includes workbench and global custom toolbars plus workbench manipulators. Every
separator and expanded command-group child is retained. The mode selector refreshes
its registry when opened, so later-added workbenches acquire routes without polling.
Closing the native Customize dialog queues one refresh. Plain QToolBars created by
that dialog are included when their names belong to the current native inventory;
Plus never observes/rebuilds pages on ordinary idle or toolbar paint/layout events.

The opt-in `Gui.Command.get(name).addToToolbar(toolbar)` API calls the existing
native `Command::addTo` factory on a separately owned Plus QToolBar. It validates the
PySide QToolBar argument and leaves native callbacks and action lifetime authoritative.
This creates separate specialized widgets (including the native workbench selector)
and complete expanded groups, without stealing Classic's single-widget actions.
Ordinary split buttons still share their native action/menu. Status-bar controls
created outside the normal toolbar inventory retain their native location/lifecycle.
The Plus native-toolbar scan recognizes QStatusBar descendants even when their
class is Gui::ToolBar (as in BIM). A transient FreeCADPlusStatusControl marker
preserves that ownership if upstream layout restoration reparents the widget.
These controls do not acquire Plus visibility bookkeeping or suppression; their
native owner continues to show/hide them when workbenches change.
Spreadsheet appends two QtColorPicker widgets outside the command inventory.
Plus discovers those untagged QWidgetActions in the realized toolbar and uses the
opt-in SpreadsheetGui.copyColorPicker(source, toolbar) factory. It creates and
attaches the same native picker class/palette to the separately owned QToolBar,
returns None, forwards colorSet to the original picker, and
mirrors native color changes with signals blocked. Existing Spreadsheet handlers,
selection and Undo remain authoritative; originals retain their parents/names.
Transient nested Plus toolbars are excluded from the Classic manager's widget scan.

While Plus hides Classic widgets, `FreeCADPlusClassicVisible` and
`FreeCADPlusClassicAvailable` preserve their logical native state. The small scoped
`ClassicToolbarStateGuard` in ToolBarManager exposes that state only during existing
setup/save/restore/context operations, then captures the native result and hides the
widgets again before returning to Qt. Nested guards skip already-managed operations;
unmarked toolbars follow unchanged native logic. This prevents Sketcher's explicit
enter/leave SaveState calls from persisting Plus suppression as user visibility.
Returning to Classic removes these transient properties and restores the native
contextual state. No document/property identities or geometry services change.

The separate primitive menu shares original native actions and adds the disabled
owner-requested Tab entry without modifying Classic's menu. Missing Plus operations
remain disabled; no command is substituted for Add Reference Object. Consolidated
operation tasks and complete ribbon placement remain separate from this adapter.
WORK_STATE owns build, native interaction and persistence evidence.

## Plus Design directional selection (TB.2c1)

`freecad_plus/selection_toolbar.py` owns the Design-only top-row control. It saves
`Directional` (default true) under `BaseApp/Preferences/FreeCADPlus/Selection`.
The active Plus Design presentation exposes that value as the transient main-window
property `FreeCADPlusDirectionalSelection`; Classic and other modes remove it.
No document properties, object identities, occurrence paths or geometry are changed.

`Gui/Selection/PlusSelection.h` reads this policy for native consumers. An absent
property leaves Classic semantics intact. Standard Box Selection/Box Element
Selection use native intersection for right-to-left when enabled, otherwise full
enclosure for rectangles in Plus. Classic retains its native center test and crossing
behavior; polygon selection retains its native policy. Nested object traversal,
transforms, subelement extraction and final command gate admission remain native.
The standard selection callback marks its viewer only for that tool's lifetime;
rectangle styling uses this marker so Box Zoom and feature-specific pickers retain
native visuals. Sketcher uses the same policy for its existing enclosure/touch tests
and themed solid/dashed feedback. Existing command selection gates are never replaced.
Design Layers are described above. Curve intent is implemented by the adapter below. Runtime evidence belongs in WORK_STATE.

## Plus Design curve intent (TB.2c2a)

`freecad_plus/curve_selection.py` expands edge picks from native viewport left-button
events in Plus Design. The Selection toolbar owns a separate icon/arrow split
button with Single Curve, Connected Curves and Tangent Curves. Its selected action
is saved as `CurveIntent` under the existing Plus Selection preference group; the
default is Single Curve. Rebuilding the ribbon retains this choice. Classic and
other modes disable the observer's expansion; programmatic command/collector and
tree selections are not expanded. The adapter never replaces native selection gates.

The November 23 Fillet repair defers expansion until the seed's native notification
queue drains. Each additional pick then runs synchronously under the controller's
guard; consuming tasks can clear selection without recursively expanding queued
picks forever. Pending canonical edge keys deduplicate overlapping picks, including
mapped names of the seed. Deferred work checks the document/editor/task context and
is discarded after task exit. Fillet in Plus documents resolves an explicit or sole
component target and opens whole-solid inputs with an empty edge list; native legacy
document behavior and the explicit Use all edges checkbox remain unchanged.

Native `resolveSubElement` and `Part.splitSubname` resolve mapped geometry names and
preserve the original occurrence prefix. Traversal uses only the selected owner's
geometry, never spatial proximity to other document objects or occurrences. During
Sketcher edit it uses native Geometry indices, including construction curves; outside
edit it uses displayed Shape edge indices. Solid-edge joins require shared native
vertices, so overlapping independent solids do not become connected. Drawing edges
use native endpoint positions/tolerances, floored at OCCT linear confusion (1e-7 mm).
Closed single edges remain single items. Tangent traversal requires an unbranched
junction and parallel native normalized endpoint tangents (cross magnitude at most
1e-7); undefined tangents stop traversal. These are implementation tolerances, not
new owner-specified UI values.

A spatial endpoint index builds the adjacency graph; it is reused only within one
input event and discarded at the next event-loop turn. No graph or geometry snapshot
survives later edits. Expanded entries enter `Gui.Selection.addSelection` with their
original root/path, so current native command filters still apply. No geometry,
Undo entries, document properties or persistent identities are created by selection.
WORK_STATE owns native interaction, coverage and restart evidence.

## Plus Design selection categories (TB.2c2b)

`freecad_plus/category_selection.py` owns the eight checked categories in the
Design Selection row: Planes, Bodies, Surfaces, Faces, Edges, Curves, Points and
Vertices. Values live under the Plus Selection `Categories` preference group;
absent values are true to preserve existing selection access. This checkbox menu
has no default command. Existing command split buttons retain their icon/arrow
and last-used behavior.

Classification resolves native mapped subelement names and linked occurrence
owners. Datum planes map to Planes; origins/datum points to Points. Sketch edges
are Curves, including construction geometry; sketch vertices are Points. Solid
owners supply Bodies/Faces/Edges/Vertices. Sheets without solids are Surfaces;
standalone edges and points supply Curves/Points. Native constraint/axis editing
and workbench objects outside this geometry taxonomy retain their native admission.
No document properties, topology, identities, ownership or Undo state change.

The native Selection singleton owns a separate Python-backed Plus gate. Its
`setPlusSelectionGate` entry point does not replace `ActiveGate`, and removing a
command gate does not remove the Plus gate. The gate reference is released under
the Python GIL during singleton destruction. The new private member is appended
to the class, preserving existing member offsets for native consumers.

A viewport mouse event temporarily sets `FreeCADPlusCategoryPicking` on the main
window. During that event, native preselection and single/batch selection must
pass category admission and any active command gate. Previously ungated batch
paths check the command gate only in this Plus scope; Classic and programmatic
batch behavior remain unchanged. Non-viewport tree/script selections are outside
the scope. The property and classification cache clear at the next Qt turn or
presentation change. Mode changes unregister only the Plus gate. Checkbox changes
clear stale preselection but do not remove an existing selection. Curve-intent
expansion enters the same admission path. WORK_STATE owns runtime evidence.

## Plus Sketcher click selection (TB.2c2c)

The existing Design-only `PlusSelectionPolicy.enabled` presence flag also scopes
Sketcher click semantics; the Directional value itself does not govern clicks.
In `ViewProviderSketch::mouseButtonPressed`, only a completed plain left click on
a point, edge, axis or constraint clears the preceding selection before native
admission, retaining the current hover metadata needed to commit the pick.
Repeating a plain click retains the clicked item. Clearing happens at
release, after native drag/click classification, so drag initiation, box selection
and right-click picks retain native handling. Ctrl/Shift clicks keep native toggle
behavior. Native mapped names, occurrence paths, command/category gates and Curve
Intent expansion remain authoritative for the replacement selection.

An ordinary empty click clears selection. Plus Ctrl/Shift empty clicks preserve it;
Classic retains its existing modifier policy. An idle Escape press with a selection
clears it and uses the native unmatched-release guard to consume the release without
closing the sketch. Active drawing handlers, geometry/constraint drags and empty
Escape handling remain native. No persistent preference, geometry change, command
wrapper or operation-completion policy is introduced. Operation persistence and its
toolbar toggle remain separate work. WORK_STATE owns acceptance evidence.

## Plus operation selection retention: Equal / Construction (TB.2c2d)

The Design Selection row owns the `Persistent` boolean (default true) in the
existing Plus Selection preference group. It publishes the transient
`FreeCADPlusPersistentSelection` main-window property alongside Directional;
Classic and other modes remove it. `PlusSelectionPolicy.persistent` requires the
Design presence flag as well as the checked value. The icon-only control uses a
native icon and explicitly describes the currently integrated command scope.

Native Sketcher Equal and Toggle Construction consult this policy only at their
successful completion cleanup. They keep the existing native selection instead of
clearing and reconstructing it from names or shape indices. Equal does not replace
input geometry; Construction changes its geometry mode without changing its
Sketcher identity. The same selected construction edges can therefore feed another
native command even though construction geometry is excluded from the public Shape.
Native transactions, solver diagnostics, command filters and failure paths remain
in charge. Rejected Equal inputs stay selected with either toggle value.

The change does not intercept generic clearSelection, wrap QActions, replay stale
subelement names, or change drawing-handler, deletion, Undo, Escape, empty-click or
editor-exit cleanup. Classic retains its original post-command clearing. This is
the confirmed Equal-to-Construction retention increment; TB.2c2e below extends it
to basic preselected constraints. Geometry-changing commands, asynchronous modeling
tasks, the contextual palette and Move Components' task-local retention choice
are not integrated by this hook.
Broader retention must establish surviving-entity identity and operation completion
at each owning service before sharing this preference. WORK_STATE owns validation.

## Basic preselected constraint retention (TB.2c2e)

The existing Persistent Selection policy also covers the native Horizontal/Vertical
(and automatic HorVer), Parallel, Block, Coincident/concentric, Point on Object and
all three Symmetric input forms. The native legacy coincidence commands share the
same implementation as Unified Coincident; no command identities or menu dispatch
are replaced. Equal uses the same completion helper. TB.2c2f below extends preselected dimensions;
TB.2c2g below extends direct Tangent/Perpendicular. Other unlisted operations remain separate work.

CommandConstraints.cpp owns finishConstraintSelection(applied). It retains native
selection only in Plus Design with an idle edited Sketcher view and either a
successful operation with persistence on, or a rejected operation. All other cases
use native clearing. No global clearSelection interception or selection replay is
introduced. Constraint creation preserves input geometry identities; the selection
therefore continues to refer to native points/edges after the solver changes their
coordinates. The native solver, transaction boundaries, warnings and Undo remain
unchanged, including Block's existing per-edge transactions.

Coincident/Point-on-Object can replace existing tangency constraints. Their shared
substitution cleanup uses the same helper: these callers select geometry, not the
constraint indices being removed/replaced. The helper checks STATUS_NONE, so active
continuous constraint handlers retain their own clearing/reset behavior. Coincident
passes whether any constraint was applied after its commit/abort decision. Block's
rejected point/external input path similarly keeps Plus inputs with either toggle
value; Classic retains its previous rejection cleanup. Native deletion, sketch exit,
ordinary empty click and Escape are not redirected by this integration. WORK_STATE
owns build, interaction, inventory and restart acceptance.

## Preselected dimension retention (TB.2c2f)

The existing native finishDatumConstraint path now delegates selection cleanup to
finishConstraintSelection(applied). For a driving dimension with a value dialog,
applied comes from EditDatumDialog::isSuccess(), not merely the dialog's Accepted
result: the native accepted handler can abort on invalid data. Both constructors
initialize that success flag to false. Native accepted/rejected handlers retain
transaction, expression, solver and recompute ownership. Without a dialog, the
native command commits before selection cleanup as before.

Successful preselected dimensions retain their original input geometry in Plus
Design when Persistent is on; off and Classic clear. Cancel/failed completion keeps
usable Plus input selection with either toggle value. No geometry/selection snapshot
is replayed. Radius, Diameter and Radiam no longer clear a second time after this
shared completion. Their continuous applyConstraint handlers still clear normally,
as does every active continuous handler through the existing STATUS_NONE guard.

The integration covers the shared named distance, angle and circular dimension
completion path, including native batch radius/equality constraints and reference
or preference-suppressed dialogs. TB.2c2i below extends the separate contextual
Sketcher_Dimension handler while preserving native continuous picking. These
integrations do not add dimension conversion actions, implement the contextual
palette or certify every specialized weight/external-geometry combination.
TB.2c2h covers Refraction; WORK_STATE owns measured acceptance.

CurveIntentButton retains QToolButton's native painting and popup behavior. Its
size hint reserves at least a square icon area plus the current style's menu-arrow
width. Some styles otherwise assign most of the icon-only button to the arrow,
causing apparent icon clicks to open the menu. No fixed pixel dimensions or custom
arrow/icon painting are introduced. Tests check the native arrow boundary, direct
main-action dispatch, dropdown choice and retained default.

## Direct Tangent/Perpendicular retention (TB.2c2g)

Native preselected Tangent and Perpendicular completion now uses the same
finishConstraintSelection policy for edge pairs, endpoint pairs, endpoint-to-curve,
and two-curves-plus-point forms. Constraint substitutions preserve the selected
geometry while the native command replaces coincidence or Point-on-Object constraints.
The STATUS_NONE guard preserves cleanup when substitutions run in continuous handlers.
No command, solver, geometry index, menu or transaction owner is replaced.

The four native conic tangency helpers still own their original commit/abort and
recompute. They now return whether they committed. Preselected callers pass that
outcome to selection completion; existing drawing/autoconstraint/continuous callers
may ignore it and retain their native behavior. Helper points append geometry without
renumbering the selected inputs. Perpendicular's inline helper-point branch already
returns directly on abort and applies retention only after commit. Unsupported direct
B-spline tangency preserves usable Plus inputs even with persistence off; Classic
keeps its existing rejection clearing. WORK_STATE records tested geometry families
and does not imply exhaustive conic, spline or external-geometry acceptance.

## Selected constraint states and Refraction (TB.2c2h)

Native Toggle Driving/Reference and Toggle Active now pass their actual mutation
outcome to finishConstraintSelection. A separate flag records successful native
constraint calls without changing the native transaction success counter. Selected
constraint identities and any additional geometry inputs survive successful commands
when Plus persistence is on. Rejected/no-op Plus inputs remain selected even with
persistence off. Classic keeps its existing cleanup. Geometry-only/no-selection
Driving/Reference still changes native constraint creation mode and command icons;
that branch does not enter operation-completion cleanup.

Refraction retains its native menu-only placement, ratio dialog, validation,
addConstraintSafely, solver and transaction owner. Only successful preselected
completion enters the same retention policy. Cancel/rejection returns with the
original selection and no committed operation. Invalid object/empty selection now
returns after the native warning, before accessing the first selection object.
The Plus ribbon uses the same native toggle group actions, including that group's
special non-remembering configuration. Ordinary remembered split groups are unchanged.

## Preselected contextual Dimension retention (TB.2c2i)

The native contextual Dimension handler records whether its current sequence began
with preselection. After native datum completion or a geometric/no-dialog commit,
Plus returns that preselected operation to ordinary sketch picking. It retains the
current inputs when Persistent Selection is on or no operation committed (Cancel/
no-op), and clears them after a successful operation with persistence off. The
handler records actual EditDatumDialog success; if a native multi-datum sequence
commits before a later cancellation, it remains an applied operation. Constraint
creation, M-key alternatives, solver and transaction ownership remain native.

Native ActivateHandler clears selection before activating a new tool. The Plus
preselected Dimension branch instead uses the same view-provider purge/activate
services with selection clearing disabled, so initial inputs remain part of the
actual selection throughout preview and are updated by the native picker.

ViewProviderSketch::purgeHandler takes an optional clearSelection argument, default
true. The new caller can preserve inputs through native handler deletion, focus and
viewer cleanup without clearing/reselecting or accessing a deleted handler. All
existing callers retain their original cleanup. Native Classic behavior and tools
started without preselection still follow ContinuousCreationMode. resetTool clears
the preselection flag, so Escape/Undo reset does not turn later continuous picks into
preselected operations. Explicit Escape continues to clear the cancelled sequence.


## B-spline degree elevation retention (TB.2c2j)

Sketcher_BSplineIncreaseDegree uses the existing Plus Selection policy only when
an edited sketch is idle. Native increaseBSplineDegree copies the geometry identity
into the elevated curve at the same index; exposeInternalGeometry appends missing
helper geometry. Keeping the current selection therefore does not require name
replay or remapping. Native curve modification, helper constraints, warnings,
recompute and transaction ownership are unchanged.

Completion detects actual degree or helper-geometry changes. In Plus Design,
Persistent Selection on retains the selection; off clears it after a change.
A no-op retains usable inputs with either toggle setting. Classic and commands
invoked during an interactive handler keep their original cleanup. This contract
does not cover degree reduction, knot modification or conversion: those operations
have different identity and completion behavior and retain their native handling.


## Delete All Constraints selection cleanup (TB.2c2k)

The native menu-only Sketcher_DeleteAllConstraints command uses the Plus policy
only for an idle edited sketch. Cancel retains the native early return. After Yes,
Plus keeps geometry selected while the existing deleteAllConstraints transaction
runs. That service empties Constraints without replacing or renumbering Geometry.
Actual constraint-count reduction controls completion cleanup: persistence off
clears selection, while on removes only selected constraints belonging to the
edited sketch. An unchanged/aborted operation keeps usable Plus inputs.

Before deletion, the command collects owned App::SubObjectT references from native
raw selection, filters by the resolved sketch and identifies Constraint elements
through getOldElementName. After deletion it removes those exact original paths;
resolving mapped names after their constraints disappear would be unreliable.
Surviving geometry is never cleared/replayed. Classic and active interactive
handlers retain native pre-operation cleanup. Native confirmation, solver/recompute,
Undo/Redo and menu placement are unchanged.


During idle Plus constraint-list refresh, native row removal blocks the widget's
signals. Without this guard, deleting a selected row emits itemSelectionChanged
and clears the whole viewport selection before the command can prune its deleted
constraints. The guard ends immediately after row removal; ordinary list clicks,
Classic mode and active interactive handlers retain their native synchronization.

## Feature-centered Extrude — November 22, 2026

`freecad_plus/extrusion.py` and `extrude_task.py` implement the approved shared
creation/edit task. The Pad/Pocket command bridge dispatches component tasks in both presentation modes
before native compatibility routing. History Edit and the Python view provider
open the same task for managed results.

An accepted operation is `PartDesign::FeatureAddSubPython`, marked by
`PlusExtrudeVersion=1`, inside an automatically supplied native Body. Its sketch
stays component-owned. ProfileReferences, Target, StartReference, EndReference,
SecondEndReference and DirectionReference are native global link/subelement lists;
`Extrude_*` properties save settings. These task-owned properties are hidden.
Existing native Pad/Pocket chains are not migrated. Creation, rerouting and edits
use a defining-document transaction and native linked Undo, with existing
occurrence-aware eligibility. Native pattern consumers use the saved operation
polarity through `FeatureAddSub::getAddSubType`.

Preview and execute share a native evaluator in a hidden temporary document with
Undo disabled. Native Pad supplies length, directional, tapered and until-face
tool geometry; the Boolean target is explicit. Scratch snapshots shed source
name tables. Published tool names exclude temporary IDs and include profile
selection and topology layout; native Boolean history propagates these and the
target names. Incompatible profile/topology layouts invalidate affected references.
This is not a universal topology-migration guarantee. Rigid coordinate conversion
uses exact copied OCC transforms; AddSubShape is feature-local for native patterns.

The task stages inputs, uses Coin overlays and registers transient hiding with
`display.task_hidden`. Isolation/display refreshes compose those paths; Result
preview writes no saved Visibility or materials. New Add/Subtract results inherit
target appearance. Selection, scene callbacks and overrides are released on task
or document exit. Region picking intersects a viewport ray with the selected
sketch and stores native boundary-edge links, retaining immediate nested holes.

See the [approved UI and geometry boundaries](ui-ux-specs/TASK_PANEL.md#extrude-implementation--november-22-2026)
and [acceptance record](WORK_STATE.md#extrude-implementation--november-22-2026).

## Sketcher symmetry task - November 23, 2026

Sketcher_Symmetry keeps its command identity and native Sketcher handler lifecycle.
DrawSketchHandlerSymmetry stages native sketch geometry IDs and a geometry/point
reference in its task widget; hover/click collection never commits geometry.
Apply uses SketchObject::getSymmetric for preview and addSymmetric for the native
transaction, preserving construction geometry, existing copied constraints and
the optional native symmetry constraints. Conic/spline internal alignment inputs
are included as in the former command. No geometry engine or persistence schema
is duplicated. Delete originals remaps surviving references; Undo/Redo drops
pending references to avoid stale IDs.

TaskDlgEditSketch scopes visibility changes to DSH_Symmetry, storing and restoring
the previous hidden state of its normal sections. The native handler owns callbacks,
the task owns its widget, and handler destruction detaches callbacks. Native
Cancel/Escape and Done purge the handler without closing sketch edit or applying
pending input. The native inline error label matches TaskStatus styling; the
C++ widget cannot directly instantiate the Python TaskStatus subclass.

See the [owner workflow](ui-ux-specs/TASK_PANEL.md#sketcher-symmetric-geometry-task---november-23-2026)
and [acceptance evidence](evidence/sketch-symmetry-20261123/README.md).

## Component instance quantities and patterns — November 25, 2026

instance_patterns.py creates shared native App::Links in the edited destination
App::Part. Quantity creates only independent links. Linear/Grid/Circular additionally
create parent-owned App::FeaturePython metadata marked FreeCADPlus.InstancePattern.1,
with JSON Configuration, native Members/Seeds links and native LinkSubList References.
Schema 7 permits this metadata and omits it from geometry History. Existing files
upgrade in the first pattern transaction; Undo restores the old schema. Older Plus
versions reject schema 7 instead of dropping metadata. No geometry/history is copied.

The restored Pattern proxy computes parent-local placements on recompute, including
native direction-reference changes. No observer stores an alternate assembly graph.
Count edits retain each definition cohort's prefix links; new links use the same
definition. Removal checks direct dependencies, resolved indirect LinkSub paths and
live edited occurrences before mutation. Pattern-member Move and constraint inputs
are blocked so competing placement owners cannot silently overwrite one another.

instance_task.py owns the native form, identity/context checks, scene-only preview,
reference picking and cleanup. Creation/editing is one transaction in the destination
file. External-parent updates use native linked-document recomputation; its matching
host Undo entry is expected, while host objects/placements and active/Edit contexts
remain unchanged. Shared parent occurrences all see the same children. Native export
remaps metadata references and remains editable. See
[native acceptance and installed hashes](evidence/instance-quantity-20261125/README.md).

## Remove individual component instances — November 25, 2026

instance_remove.py resolves a panel Row to the exact native App::Link and owning
App::Part, including anchored unused assemblies and external owning documents.
The plan captures identities, owning/host files, sibling membership, all live
Edit/active-assembly routes, and dependency details. Acceptance rebuilds and compares
the plan, so stale selections cannot become another removal. Shared-parent use is
derived through native links/ancestors and loaded file imports. No new schema or
persistent removal metadata is introduced.

Dependency analysis combines native InList with hidden links, native LinkSub paths
through ancestors and reachable expression references. Only the owning part's listed
joints can be explicitly included. Other dependencies, including dependents of those
joints, block removal. Pattern-managed members defer to the pattern editor. The scan
covers loaded documents; it does not search unrelated unopened files on disk.

One native transaction deletes included joints and then the link, never the shared
definition. Normal recomputation runs with native Assembly SolveOnRecompute temporarily
disabled and restored exactly, including absence of the preference. This suppresses
solver-driven motion during removal and rollback; all other loaded link placements
are checked before committing. Native Undo/Redo restores IDs and references.
An empty solver backend is retained; its empty collector is omitted by projection.
Imports/catalogs remain intact, including after their last placed instance is removed.

instance_remove_ui.py implements the prepared review with Cancel default, constraint
and shared-impact opt-ins and prominent TaskStatus errors. Assembly context menu and
Delete share this entry point; Delete on groups, roots or multiple selection is
consumed safely. Other panel tabs retain their existing behavior. Selection routes
outside the removed link are restored after commit. See
[native acceptance and installed hashes](evidence/instance-removal-20261125/README.md).

## Mesh defaults and saved active-part metadata — November 27, 2026

Mesh recipes remain on `MeshSettings`; user defaults are separate JSON under
`BaseApp/Preferences/FreeCADPlus/Meshing/Defaults`. Native control names/types/ranges
are validated before restore. Gmsh executable selection remains a local preference,
never a trusted saved document command. Mixed source normalization preserves exact
topology and removes duplicate coverage, with active ownership and predecessor checks.

`FreeCADPlus.ActivePart` in document Meta stores versioned definition identity,
exact occurrence route and placed/isolated context. References use existing document
UID/object name/object ID triples. Restore only resolves already-loaded registered
definitions; stale or malformed identities fall back safely. Save captures the saved
document's own GUI view, including background files, without geometry links/Undo.
Hidden imports do not apply the opening context and ordinary refresh does not reapply it.
See [native validation](evidence/mesh-settings-delivery-20261127/README.md).

## Shared dimension formulas — November 28, 2026

`dimension_formula.Editor` retains the original quantity widget as the operation's
numeric/units interface and uses `variable_ui.Formula` for the inline draft. Native
expression evaluation validates dimensions/ranges; stable VarSet paths remain the
dependency authority. `dimension_actions` attaches it to model task/dialog inputs.
`Gui::InlineDimension` adapts native quantity expression actions and Properties;
the delegate unwraps the original control for native value transfer, expands the
row and keeps commit/cancel handling separate from internal focus changes.

`@reference:<field>` accepts the existing single-source reference or a canonical
`expression` plus document UID and optional context object. Existing references
remain readable and retain their representation until edited as formulas. Native
properties receive `setExpression`; recipe fields continue using typed hidden
`PlusQuantity*` inputs. Pending variable/measurement payloads materialize in the
owning transaction. `App.getActiveTransaction()` is checked as well as the document's
pending flag because native transactions can be lazy. No document identity or unit
storage convention changes. Editing the new expression-reference variant requires
this updated reader; existing native geometry/expressions remain authoritative.

Properties keeps Python editors alive until native widget destruction and handles
Enter/Escape, multiline input, expression-to-literal conversion and helper popups.
Immediate Move consumes an evaluated value and materializes pending popup data in
its existing transaction; it does not become a new parametric transformation.
See [delivery and verification](evidence/dimension-formulas-20261128/README.md).

## Pattern materials and occurrence placement — November 28, 2026

`transforms.evaluate(..., with_copies=True)` retains the transformed input shapes
before union/refinement, in input order within each occurrence. Existing callers
still receive only result shapes. `pattern_appearance` initializes newly created
results from native materials. Separate copies retain source face enumeration;
merged faces map by overlapping area in the component frame, with a uniform-style
fast path and bounding-box rejection. Largest overlap wins; input order breaks
ties. The mapping does not modify the Boolean geometry or add seams.

Material values are cloned rather than shared. Existing result appearance is
retained on edits. If recompute changes face count, old overlapping faces provide
authored materials and newly exposed faces fall back to transformed source
materials; a uniform authored result remains uniform. This uses existing native
view properties, with no document-schema or identity migration.

Native Body features synchronize their Placement with their base feature. Pattern
execution therefore bakes the occurrence and owner-to-Body rigid frames into
analytic geometry, then assigns the native base Placement. This fixes separate
linear/polar copies collapsing to the source position without converting analytic
planes/cylinders to splines. Sheet results retain their explicit Placement.
See [native checks and installed delivery](evidence/pattern-appearance-20261128/README.md).
