# Workflow selection audit — December 4, 2026

Status: audit and native presentation proposal complete; functional fixes are
**not implemented or installed**. Source reviewed: `9287ddfa31d6d01707ddfdc852508394a24ad076`.
Owner clarified that eligible preselected inputs populate the task and stay
highlighted until Apply. Ineligible inputs must immediately deselect. Successful
Apply clears inputs and highlights irrespective of Sketcher's Persistent Selection.

## Confirmed installed behavior

Isolated native FreeCAD sessions with synthetic documents reproduced these issues:

1. **Linear pattern:** a selected solid enters the input list but loses native
   highlighting; the rejected sketch remains selected. Apply empties the list and
   commits the pattern, but that rejected sketch remains selected. Persistent
   Selection was explicitly ON. [Recorded states](current-result.json).
2. **Mesh from Shape:** with an invalid sketch first and eligible solid second,
   only the solid enters the list. The invalid sketch remains selected both on
   opening and after successful Apply. [Native audit](native-audit.json).
3. **Loft:** a rejected solid followed by an eligible section leaves the section
   list empty. A batch-wide exception stops intake before the valid later input.
4. **External Projection and Intersection:** real toolbar commands activate a
   native handler that clears preselection before the Python panel can collect it.
   Both panels open with empty lists. The projection source and intersection
   source were checked with the existing validators; the intersection source was
   also evaluated successfully before invoking the command.

`ok: true` in audit evidence means the audit completed; it does **not** mean these
behaviors pass the requested contract. No owner document or settings were used.

## Source audit coverage

The [inventory](source-inventory.json) covers all 27 Python modules that open Plus
task dialogs or embed Sketcher workflow panels, including their shared bases.
Native entry/exit adapters and deferred selection expansion were also inspected.
Only the cases above were reproduced in the GUI this turn; the table's other
findings are source findings or required follow-up checks, not runtime pass claims.

| Workflow group | Entry/intake finding | Apply/completion finding and required correction |
| --- | --- | --- |
| Extrude, Revolve | Shared Extrude intake can throw before cleanup on mixed/foreign inputs. It clears native selection after intake and renders its own profile/target highlights. | Existing OK closes rather than offering Apply. Normalize successful completion cleanup; preserve task-owned eligible highlights and existing operation controls. |
| Loft, Sweep, Helix | Use Loft-style batch intake, with one exception surrounding the batch; a bad early item can skip later eligible items. | Shared Extrude completion; process eligibility per item and preserve saved edit inputs. |
| Boolean Union/Subtract/Intersection | Per-item validation already filters inputs; shared constructor clears raw selection; task renders role-specific inputs. | Verify both target and tool highlights disappear after acceptance, including invalid picks made later. |
| Fillet/Chamfer | Per-item intake, one-solid rule and shared initial clear already exist. | Verify transient face/edge highlights, targets and later invalid picks at completion. |
| Shell; Thicken | Shell validates items individually and clears initial native selection. Thicken stops its initial batch on an invalid item. | Preserve intended source-solid/face display; unify final cleanup without changing kernel/ownership behavior. |
| New/Edit Plane; Sketch placement | Initial canonicalization/collection and release share one try block. Mixed failure can leave initial selection behind. | Existing OK/Cancel cleanup removes custom overlays but has no uniform native selection/preselection boundary. Keep coordinate graphics unchanged. |
| Clone / Extract geometry | Initial list intake rejects individual items, but only accepted picks are removed from native selection. | OK closes; no common final native clear. Preserve occurrence identities and face-only extraction highlights. |
| Mesh from Shape | Accepted picks are consumed; rejected picks remain native-selected. Confirmed in GUI. | List resets, but no unconditional native clear. Confirmed after actual Apply. |
| Linear/Polar pattern, Mirror, Multi-transform | Same accepted-only removal issue; common TransformTask. Linear pattern confirmed in GUI. | Lists/reference fields/previews reset, but global selection can persist. Need source highlight ownership and queue invalidation. |
| Trim & Slice | Accepted-only removal; target/tools have separate collector roles. | Clears target, tools and plane reference, but lacks unconditional native clear. Preserve both result bodies and preview colors. |
| Appearance | Filters initial items into targets without clearing raw initial selection. Face highlight controller and pending-pick queue already exist. | Apply already clears native selection and target list. Keep that behavior; normalize entry and explicit preselection/overlay cleanup. |
| Move Components | Rows populate components; activating the collector clears native selection. Does not use Persistent Selection for Apply. | Reset clears paths/refs/previews and calls `change_type` → `collect`, which clears native selection. Preserve this existing success path; verify eligible-input highlighting, rejected picks, preselection and queued callbacks. |
| Add component / Instance pattern | Definitions arrive from the part picker; reference fields collect later selections. Ambient geometry is not an eligible automatic source. | Native selection is cleared when starting a reference pick, not as a uniform entry/accept boundary. Preserve picker-selected definitions. |
| Assembly constraints | Plus initial handler collects at most two distinct eligible references. More than two currently discards the batch. | Native `deactivate()` clears native selection. Verify invalid/mixed initial references and highlighting, without changing solver or pair cardinality. |
| Measurement | Collects initial geometry; invalid entries are reported without uniform deselection. | Apply already resets inputs and clears native selection. Preserve dimension-popup parent inputs and measurement references. |
| Reference image | Uses file/plane controls and viewer calibration; ambient geometry is not consumed as an input list. | Apply resets image, calibration points, fields and preview, but not global selection. Deselect unrelated geometry on entry and successful completion. |
| Variables | Uses saved variable rows, not a geometry collector. | Apply clears table row selection/notes while retaining variables; native geometry remains. Clear ambient geometry, never delete saved rows. |
| Missing-file search/recovery | Search results are file choices, not geometry inputs. | Preserve recovery results/actions; remove unrelated model selection on actual task entry/exit. Do not change file identity resolution. |
| Named immediate native operations (compound, section, slice, etc.) | OperationTask snapshots/revalidates native selection and shows a sources list. Whole-batch admission can prevent opening on mixed inputs. | It reselects inputs to execute the native command. Explicitly clean up only after successful completion; preserve command requirements and rollback. |
| External Projection; Intersection | Native `DrawSketchHandlerExternal::activated()` clears selection before Python intake. Projection has no initial snapshot; Intersection snapshots too late. Both confirmed in GUI. | Python Apply resets refs/list but lacks common native/preselection clear. Capture before native activation, validate individually, manage highlights, clear after commit. |
| Sketch Pattern; Sketch Symmetry | Native handlers pass original geometry into their collectors. These are task workflows, not persistent quick constraints. | Both already clear input geometry/native selection after successful Apply. Verify references, custom highlights and deferred picks also clear; keep this behavior. |
| Plus-adapted native Draft / primitives / other native feature editors | Source inspected in TaskDressUpParameters, TaskDraftParameters and TaskPrimitiveParameters; existing native reference collectors have their own highlight state. | Dress-up clears its reference highlights; assembly/native editor cleanup differs by path. Verify entry/accept while scoped to Plus, rather than changing all Classic workbenches globally. |

The actual Persistent Selection consumers are Sketcher quick geometry/constraint
commands. It is not the cause of the confirmed Mesh/Transform leftovers. Disabling
that preference globally would hide the boundary problem and change unrelated
Sketcher behavior, so the proposed repair owns selection per task instead.

## Proposed contract and implementation scope

1. Snapshot preselection **before** any native activation clears it. Validate
   each item with the operation's existing ownership, history, type and cardinality
   checks. Keep order, normalize duplicates and preserve occurrence/subelement
   identities. Route accepted items to the correct list or single-reference field.
2. Remove native stale/rejected picks. Give the task ownership of accepted-input
   highlighting using existing configured selection colors. Do not bypass native
   selection gates or introduce cross-component admission. Reopening an existing
   feature uses its saved inputs, not unrelated ambient selections.
3. On successful Apply, clear geometry input lists, selected rows, reference picks,
   native selection/preselection and task-owned source highlights. Cancel pending
   pick/chain callbacks using a task generation token so a queued callback cannot
   refill the list. Existing result preview/reset behavior stays unchanged.
4. Done/OK performs the same successful cleanup when it closes. Failed Apply keeps
   valid draft inputs/highlights for correction. Cancel removes temporary state
   without undoing earlier Apply operations. Do not reselect newly created results.
5. No-input workflows clear unrelated geometry. Variable/search/catalog rows are
   persistent data, not input selections to delete. Nested dimension measurement
   and variable popups must preserve the parent task's stored inputs.
6. Ordinary Sketcher quick constraints/dimensions retain their existing persistent
   selection policy. Task-based Pattern/Symmetry/Projection/Intersection use the
   workflow rule even while Sketcher is editing.

Expected implementation files: a shared selection-lifecycle helper and tests;
`selection_list`, `selection_scope`, `curve_selection`, `panel` and the audited
task entry/apply/close methods; native Sketcher projection/intersection activation
in `CommandCreateGeo.cpp` / `DrawSketchHandlerExternal.h`; narrowly scoped native
Plus editor adapters where verification finds gaps. Use existing validators and
highlight controllers. Do not change geometry algorithms, feature dependencies,
UI layout, buttons, names, values, coordinate/plane graphics, visibility bookmarks,
Undo or Classic-only editor behavior.

Required implementation checks: mixed valid/invalid inputs in both orders,
all-invalid/empty input, loaded-feature editing, whole object/face/edge/vertex,
foreign component and linked occurrence paths, hidden input visibility, selection
preference ON and OFF, successful and failed Apply, Cancel/Done, queued connected/
tangent picks, multiple Applies, native and task-owned highlight removal, and
ordinary Sketcher persistent selection preservation. Native gates and view-state
checks must accompany list-count assertions; empty rows alone are insufficient.

## Direct screenshots for review

These are native FreeCAD/Qt presentation composites from synthetic geometry.
The candidate adjusts only isolated display state; it does not implement the
shared production workflow fix. The baseline executes the existing installed
operation to show the failure. The same native operation runs in the candidate,
followed by display-only selection cleanup for illustration.

Current opening / lingering rejected selection:

![Current opening](current-opening.png)

Proposed opening / eligible input highlighted and listed:

![Proposed opening](proposed-opening.png)

Proposed successful Apply / empty input list and no stale selection highlighting:

![Proposed Apply](proposed-applied.png)

Current Apply comparison: [screenshot](current-applied.png).

Companion session `10275f8c5d1b`, fingerprint
`0ff7546e1a2f4ede4048c9889fc7f6e1a2a03415df662dbd62f52d9e3ad84634`.
The [reference](preview-reference.json) records baseline/candidate hashes and exact
`selection_preview.py` allowlist. Inspection reports a fresh preview, no scope
violations and no approval. Direct screenshot approval remains pending; no
approval state was set on the owner's behalf.
