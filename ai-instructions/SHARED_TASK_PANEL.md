# Shared task-panel library and migration plan

## Materials and surface tasks · December 16, 2026

`engineering_task.py` uses NativePanel, the retained picker, PreviewScheduler,
shared status and completion, and the existing result-name control on surfaces.
End the overlay and selection observers on cancellation or document close.
The geometry browser supplies references to the existing Clone and Copy /
Extract task. Final admission and dependency checks stay with the evaluators.
Placement copies preserve their palette through the placement-only scene
style option. Other preview paths keep their own style.

## Image Trace — December 13, 2026

Image Trace adopts PanelUI, scoped errors, active dimension filtering,
formula fields, the shared anchor picker and plane projection, selection
cleanup, scheduler, preview layers and completion controller. The temporary
source texture belongs to the task scene. Switching views uses cached wires.
A file export uses the same validation and completion path with a save
dialog and no document transaction. Profile creation or editing owns one
transaction. [Workflow evidence](evidence/image-trace-20261213/README.md).

## Text and shared placement — December 13, 2026

Text adopts PanelUI, the single-reference collector, formula fields, section
errors, preview scheduler and layers, linear height handle, resource cleanup,
task selection, edit visibility and standard completion keys. The shared
`task_panel.placement` module provides the nine-point grid, preset/custom
choice, percentage readout, offset summary and perspective-aware plane pick.
Text and Reference Image retain their own coordinate transforms and storage.
Bind delayed formula layout to the editor's lifetime so closing a task cancels
pending work. Extrude keeps its existing modeling panel and native evaluator.
[Implementation and checks](evidence/text-profile-20261213/README.md).

## Three-tier STEP surface workflow — December 7, 2026

Later owner-approved solid support extends the same PanelUI task to typed
solid/face memberships, individual visibility and isolation, and surface-only
sewing projection. The importer retains its shared transaction/completion/cursor
adapter and adds an approved optional child-part-per-solid choice. No native
solver changes. [Scope and checks](evidence/step-solid-groups-20261207/README.md).

The approved surface organizer adopts PanelUI, TaskController, shared sections,
unit/formula fields, native PreviewController, completion/keyboard behavior and
resource cleanup. Structure, Groups and Sew / Solid are separate task tabs.
Draft group display/picking is scoped to the task; Cancel restores the baseline,
including accepted Apply results. Grouping must be applied before sewing.
Native sewing retains its evaluator; the Part Python binding now passes the
requested tolerance instead of ignoring it. History edits use the same task.
[Implementation, shared adoption and native checks](evidence/step-workflow-20261207/README.md).

## Guided Loft integration — December 7, 2026

The owner's later implementation request supersedes the earlier guide-curve
exclusion below. `loft_guide_panel.LoftGuides` adds a shared `GeometryField` /
`ReferenceCollector` to the existing modeling panel, retaining profile lists,
scoped errors, input highlighting, preview cache, Apply/Done/Cancel and keyboard
behavior. `loft_guides` is an optional evaluator; no-guide Loft still calls its
original native solid/sheet solver. [Scope and native evidence](evidence/loft-guides-implementation-20261207/README.md).

## Authority and scope

Owner direction, December 6, 2026: create the library now; update existing
operations (Extrude, Revolve, Fillet, etc.) **one operation at a time** afterward.
Every **new conversion to a Plus workflow must adopt the complete applicable
shared standard at implementation**, not defer parts to a later migration.
The [owner UI contract](ui-ux-specs/TASK_PANEL.md#shared-task-panel-library--december-6-2026)
owns behavior; this document owns library boundaries and migration procedure.

The foundation delivery added an unconnected library. It did not change operation forms,
commands, solvers, installed modules or owner documents. Importing its core
registers no callbacks, constructs no widgets and imports neither Qt nor FreeCAD.
No operation is migrated merely because this library exists. Extrude is the first
explicitly authorized migration; see [implementation and installed checks](evidence/extrude-panel-20261206/README.md).

## Remaining Plus task panels — December 7, 2026

The owner selected the remaining-workflow table as the next migration batch:
Shell; Clone/Extract; Sketch Symmetry; create/edit instances; Move Components;
assembly constraints/joints; Mesh From Shape; measurements and dimension-linked
measurement popups; Reference Image; Appearance/face colors; Variables;
missing-file search/recovery; and native Part naming/confirmation tasks.
Primitives and Loft guide curves remain excluded.

`task_panel.native_panel.NativePanel` composes the established shared sections,
geometry controls, formula tools, scoped errors and completion lifecycle around
native forms. `remaining`, `joint_panel` and `symmetry_panel` are narrow adapters.
`scene_style` styles only temporary preview trees and retains true boundary
edges. Native Part's `NormalRoot` is Flat Lines; `FlatRoot` is shaded-only.
Keep existing field objects, native bindings, unit metadata, transactions and
calculations. Do not replace a specialized image, annotation or joint preview
with a generic BRep. Recovery retains Search/Stop/verified Use; a dimension
measurement popup retains Use measurement. Neither invents an unrelated Apply.

Variables flush the active grid delegate only on explicit confirmation. Passive
button updates never steal focus or end an edit. Native joint Apply commits once
and starts a fresh draft; canceling that draft cannot undo the accepted joint.
Native Part commands retain their own command/calculation path. Instance formula
metadata includes only the active arrangement's fields; the native placement
calculation and saved numeric values remain unchanged. Sketch Symmetry receives
its preview geometries directly from the native handler and retains native apply.

**Critical for every future feature edit:** consult this contract, adopt every
applicable shared component in a new Plus conversion, and preserve calculations,
identities, persistence and unrequested rendering. A workflow migration does not
authorize a solver rewrite or migration of an unselected sibling.

[Implementation, validation and installed screenshots](evidence/remaining-task-panels-20261207/README.md).

## Library organization

The December 7 owner-approved **3D Curve** task uses `task_panel.session.PanelUI`
for all three methods. `curve3d_task` owns only method inputs/picking, curve
evaluation and atomic save; shared controls own expressions, preview layers,
completion/keyboard behavior, and cleanup. `curve3d` supplies the new associative
curve feature without changing Draft's existing B-Spline command or Loft.
See [implementation and acceptance](evidence/curve3d-implementation-20261207/README.md).

Embedded full sketch workflows also register their lifetime with
`task_panel.session.register_sketch_workflow(form)` and add its returned cleanup
to their resource scope. This coordinates the native sketch header: no duplicate
top Done and no Exit Sketch while the embedded operation is active. Independent
tokens and the form-destruction fallback prevent stale cleanup from exposing Exit
Sketch during a newer operation. Native handler workflows use their existing
handler lifecycle. See the [approved header implementation](evidence/sketch-operation-header-20261206/implementation.md).

Package: `src/Mod/FreeCADPlus/freecad_plus/task_panel/`.

| Module | Shared responsibility | Operation adapter responsibility |
| --- | --- | --- |
| `lifecycle.py` | Validation issues; Apply/Done/Cancel; busy guard; failure retention; prevent duplicate commit after reset failure | Flush drafts; validate geometry; perform one atomic native transaction; reset draft; discard only pending work; close task |
| `references.py` | Ordered multi/single collectors; duplicate suppression; Shift removal; atomic replacement | Canonical occurrence/subelement references; eligibility and history checks; stable keys |
| `preview.py` | Overlay/result separation; palette and contrasting edges; yellow Add target; persistent input-layer contract; explicit-key geometry cache | Native rendering and BRep boundaries; selected-input presentation; world placement; source visibility; geometry evaluation |
| `resources.py` | Context guard; explicit state snapshot/restore; retain deliberate changes; callback/timer cleanup | Stable document/component/occurrence/view identity; properties the task owns; restore/rebase after commit |
| `handles.py` | Red dimension-handle binding; finite values; expression-lock guard; cleanup | Native gizmo and geometry-specific placement; internal-unit conversion; write the existing field draft |
| `controls.py` | Completion row; reference pickers; section errors; collapsible sections; formula/naming composition; debounced updates | Approved layout; error-to-field mapping; action-state synchronization; native pick routing |
| `native_preview.py` | Opt-in Part Inventor export with true boundary curves; native one-axis red dragger bound to `DimensionHandle` | Result/target/input layers, placement, end-plane position and dimension scale; never change document appearance |
| `modeling.py` | Shared lifecycle, quantity registry, selection layers and cached native previews for existing Extrude-derived forms | Retain operation fields, eligibility, evaluator/save calls, localized overlays and meaningful handle placement |
| `standalone.py` | Compose independent existing forms with the same sections, controls, lifecycle and native preview backend | Retain recipes/options; supply operation-specific evaluation, atomic save, and a separate idempotent draft reset |

Reuse, do not fork: `SelectionList`, `TaskStatus`, `result_names.Names`,
`QuantityNumber`, `dimension_formula.Editor` and `plane_task.Section`.
Existing paths remain intact. Do not mechanically move saved feature proxy
classes or rename document identities. Reference resolution continues through
`planes`, `document`, `hierarchy` and `editing`.

The package supplies functional controllers and Qt composition, not a second
geometry engine or universal renderer. `PreviewBackend` and `OperationAdapter`
are explicit contracts. Native scene/gizmo connections are implemented and
verified with each operation migration. Test adapters are not evidence of native
rendering fidelity, Undo, saved-feature compatibility or solver correctness.

## Integration rules

### Preserve the calculation backend by default

Owner clarification, December 6, 2026: a substantially different task-panel
workflow does **not** imply a different calculation backend. Keep the existing
geometry evaluators, solvers, driving properties, expression dependencies,
transactions and persistence code unchanged unless an explicit workflow or
behavior requirement demonstrably needs a backend change. Prefer a narrow adapter
that supplies existing inputs and invokes the existing operation. Do not rewrite
or relocate calculation code merely to make it resemble the shared UI library.

Verify this per operation; it is a preservation default, not an assumption that
every backend is already sufficient. Before changing backend code, identify the
specific requested behavior, reproduce the mismatch using the existing path,
and explain why UI/input adaptation alone cannot satisfy it. Keep any necessary
change minimal and separately identifiable, with geometry, expression, history,
Undo and persistence checks. If it expands the authorized behavior, obtain that
scope decision rather than treating a UI migration as authorization.

Fillet illustrates the distinction, not a blanket conclusion: ordinary fillets
currently call the native `PartDesign::Fillet` evaluator through `dressup._native`.
The separately requested collinear profile continuation adds an analytic geometry
path for eligible ridges. That was a requested geometry behavior, independent of
rearranging the task panel. Preserve its accepted behavior in the UI migration;
do not infer from the existing implementation that every historical backend
change was necessary, or that no simpler native solution could have existed.

### Shared UI and operation adapter boundaries

- Construct one lifecycle controller per task. Wire the bottom completion row
  once and suppress the old duplicate task-button row.
- Supply all accepted references explicitly. Highlights do not depend on focus,
  list-row selection, solver success or preview visibility. Preserve occurrence
  semantics and use existing canonicalization; never infer an active Body.
- Preview keys include all geometry inputs, source revisions and placements.
  Focus, color and display mode do not change the geometry key. Presentation
  changes redraw cached geometry. Source changes invalidate it.
- Debounce geometry changes with `PreviewScheduler`. Avoid duplicate evaluations
  in task and save code, but always revalidate document state before commit.
  Cached previews are not commit authority. Manual mode does not label stale
  geometry current. Return a valid tool without a final result using
  `GeometryPreview(overlay=tool)`; operation validation controls commit availability.
- Reuse native rendering facilities. Overlay methods must draw true boundary
  edges with the shared contrasting style. Preserve camera, navigation, lighting
  and unrequested appearance. Final-result mode never falls back to a tool volume.
- Pin formula context to the correct document/component. Restore/export existing
  expression, measurement, variable and unit metadata. FreeCAD keeps mm/degree
  storage. Route dimension errors to their owning section while retaining draft
  and blur-validation behavior; do not implement another expression parser.
  `DimensionFields` owns that registry, context pinning and error routing. Its
  `FormulaEditor` adapter retains the canonical editor while reporting validity
  instead of globally enabling buttons; the task controller owns action state.
- `SectionErrors` routes section errors and task-wide failures. Register fields
  for focus on explicit failed confirmation, not every keystroke. Combine all
  field/operation errors when setting button availability; do not let the last
  field event override another field's invalid state.
- Apply resets accepted inputs, queued picks and names only after success.
  Failures retain drafts/highlights. Cancel never undoes successful Applies.
  An empty task after Apply can close with Done. Owner update December 7, 2026:
  Tab/Shift+Tab traverse the active panel's visible enabled controls in displayed
  order; Enter/keypad Enter invokes its existing Done button after field validation.
  Failed validation retains the task and its inputs. Popup choices retain Enter/Tab,
  Shift+Enter retains multiline editing, and unrelated windows keep their shortcuts.
  `CompletionButtons` owns this scoped behavior for every shared panel; do not add
  competing per-operation shortcuts or bypass native Done/Use measurement adapters.
- Own every observer, callback, timer, highlight and handle. Release them through
  `ResourceScope`; attempt all cleanup even when an object has been deleted.
  Preserve existing `feature_visibility` persistence and deliberate eye choices.
  Rebase temporary state after Apply; never restore a pre-commit model snapshot.
  Retire superseded highlight/visibility paths for the migrated task so two
  systems do not compete for the same display.
- Keep save and reset separate: a reset failure after a successful transaction
  must never cause a second save on retry. Preserve each legacy task's busy guard
  while saving so document notifications cannot render an intermediate model.
- Owner color correction December 6: modification previews use fuchsia with dark
  fuchsia edges (`Operation.MODIFY`); Mirror/Pattern copies remain purple
  (`Operation.TRANSFORM`). New/Add/Subtract remain blue/green/red, with a yellow
  Add target. Apply this classification to future conversions as well.

## Secondary modeling migration — December 6, 2026

Owner selected Fillet/Chamfer, Thicken, Boolean, Trim & Slice, Mirror and Pattern
for migration, testing and installation. `secondary_panels` adapts the three
Extrude-derived tasks; `secondary_shape_panels` adapts Trim and all four transform
variants through `standalone`. Existing calculation and persistence modules stay
in place. Shell and other unselected workflows remain on their current paths.
Counts remain discrete controls; physical lengths/angles use the shared formula
editor. Boolean tolerance has no artificial geometry handle.

## Migration plan

### Authorized construction/sketch batch — December 6, 2026

The owner's later request explicitly includes Plane creation/editing, Sketch
placement, Projection, Intersection and Sketch Linear/Circular Patterns. This
supersedes the earlier secondary-only stop for this batch; it does not authorize
other tools. `task_panel.session.PanelUI` composes existing shared controls,
lifecycle, preview caching, resources and handles for these native hosts.
`construction_panels`, `sketch_reference_panels` and `sketch_pattern_panel` retain
the existing placement, projection/intersection and pattern services. Only the
five selected command entry points opt in. Source selection persists through
focus/native deselection; Remove, Clear and Shift-pick are explicit removal.
Names apply to Plane/Sketch History features; sketch-internal groups retain their
existing native identity and do not invent new History objects. New Sketch Done
retains the native drawing handoff. Pattern's native handler retains picking and
group editing while shared view-local layers supply its preview and highlights.
[Scope and delivery evidence](evidence/construction-panels-20261206/README.md)
records native checks, baseline limitations and installation separately.

### 1. Library foundation — current scope

Create opt-in contracts/controllers and reuse existing controls. Register build
packaging. Test failure retention, selection lifetime, mode separation, caching,
formulas, names and cleanup. Record the critical future-conversion rule. Existing
operation code and installed application remain unchanged.

### 2. Select one existing operation with the owner

The owner chooses the next operation. This plan does not authorize a bulk rollout.
The inventory includes Extrude, Revolve, Fillet/Chamfer, Loft, Sweep, Helix, Shell,
Thicken, Boolean, Transform, Trim, Clone/Extract, Plane/Sketch placement,
projection/intersection, instances/assembly movement, Mesh, Measurement,
Reference Image and Appearance. For each chosen operation adopt the complete
applicable contract. A workflow without dimensions or a geometry preview marks
that capability not applicable instead of inventing meaningless controls.

### 3. Freeze that operation's preservation contract

Record entry/preselection; create/edit forms; parameters/defaults; formulas;
reference semantics; result naming; geometry/history/dependencies; Undo/Redo;
save/reopen; errors; keyboard/focus behavior; document appearance and cleanup.
Capture the current installed operation and unchanged stock FreeCAD where useful.
The existing 53-pair audit is reference evidence, not approval of every difference.
List only authorized changes; preserve everything else, including axes, planes,
camera, visibility choices and navigation.

### 4. Migrate the complete applicable standard for that operation

Prepare an isolated native preview covering the shared palette, selected inputs,
result edges, Add target, handles, sections, naming, formula tools and completion
and error behavior. Deliver direct screenshots for visual review. Retain the
solver and saved-feature schema. Replace operation-specific plumbing with shared
components and narrow native adapters. Remove only that operation's superseded
code. Do not activate changes in sibling tasks through a broad Extrude base-class
or global-renderer edit.

For a **new Plus conversion**, this complete applicable integration is mandatory
in its first implementation; it is not an optional later migration.

### 5. Verify and deliver before the next operation

Test preselection/Shift/remove/clear, hidden/stale inputs, create/edit, formulas,
measurement/variable links, overlay/result/off, edges/highlights during failure
and focus changes, handles, manual preview, names, repeated Apply/Done/Cancel,
context changes, document close, Undo/Redo, save/reopen and downstream references.
Compare against the approved narrow visual change and verify sibling operations
remain unchanged. Install only the completed authorized operation. Record source,
native verification, packaging, installation and owner acceptance separately.

## Validation

### Dimension handles — audited correction contract, December 6, 2026

The owner authorized all corrections in the handle audit. A single control is
acceptable for a single dimension; independently editable dimensions retain
separate controls. Face-aware dress-up controls originate on actual curves and
track the dimension, including non-right-angle setbacks and the controlling
ridge of an existing collinear fillet continuation. Use-all-edges resolves a
representative eligible edge without changing saved selection.

The arrow must indicate increasing the controlled value even when the adapter
uses a negative drag scale. Camera-dependent sizing and native on-top picking
belong to the shared handle graphic; they must not rescale numeric dragging,
change camera preferences, hide source geometry or change BRep preview colors.
Taper and Shell thickness controls use the established evaluator conventions.
Formula/measurement locks, draft-only writes and explicit callback/timer cleanup
apply to every handle. The read-only `handle_geometry` helper must never modify
solver inputs. Regression coverage lives in `TestOperationHandles.py`.

`TestTaskPanelLibrary.py` runs core contract tests with standard Python and
`src/Mod/FreeCADPlus` on `PYTHONPATH`. GUI cases require a disposable FreeCAD GUI
host and `FREECADPLUS_TASK_PANEL_GUI_TESTS=1`; they use real Qt and existing
formula/naming services. No test requires an owner project file. CMake lists the
package for future builds/installations; registering it is not installing it.

Extrude, Revolve, Loft, Sweep/Pipe and Helix integrate the renderer and controllers
through `task_panel.modeling.ModelingPanel` and narrow operation adapters.
Legacy task classes remain isolated for secondary-tool inheritance. Other
operations remain subsequent work. A library test
pass alone does not establish an operation's migration or installed acceptance.

Foundation verification: [test and packaging evidence](evidence/task-panel-library-20261206/README.md).


## Main modeling adapters — December 6, 2026

The owner's subsequently approved Loft two-list workflow uses `LoftProfiles`
in `loft_panel.py` for its operation-specific ordered groups and curve checkboxes.
It retains shared Sections, SectionErrors, SelectionList, preview/cache/lifecycle,
result naming and completion controls. `loft_profiles.py` supplies grouped native
LinkSub references and contour admission. `loft.py` passes the resulting wires to
its existing kernels; no shared renderer or other operation is changed.
Unmodified legacy whole-profile recipes retain their original evaluation path.

The owner authorized this batch and waived preview approvals. `ModelingPanel`
provides lifecycle, collectors, formula registration, section errors, cache,
resource/context ownership and native layers. Extrude supplies only layout and
length/taper-handle positioning. `modeling_panels` supplies Revolve layout/axis guide/
angular handles, Loft ordered sections/vertex inputs, Sweep ordered path and
auxiliary collectors, and Helix dimension-handle positioning. No evaluator,
feature proxy/schema or backend transaction implementation changes.

A valid tool may accompany `GeometryPreview.error` for an invalid Boolean result.
Overlay may show that tool; final-result mode never substitutes it for a solid.
Every mode retains selected inputs. Handles retain formula/measurement locks.
Test harnesses disable animation in disposable views for deterministic picking;
production camera/navigation remain unchanged.

[Checks and installed captures](evidence/main-modeling-panels-20261206/README.md).
