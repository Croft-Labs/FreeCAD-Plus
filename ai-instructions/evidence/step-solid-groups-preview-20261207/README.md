# Individual solid organization — proposed December 7, 2026

**Superseded status:** the owner approved these screens and implementation.
See [the implementation record](../step-solid-groups-20261207/README.md), including
the separately approved importer option to create child parts for solids.

Owner clarification: stage 2 must organize all 56 individual solids in the STEP
compound, including group/hide/isolate/move/copy, while preserving the STEP
structure. Only sewing should be skipped. This supersedes the prior assumption
that solid-only data makes stage 2 inapplicable. Implementation is requested;
the expanded concrete UI is awaiting preview approval.

## Direct preview delivery

These are standalone Qt screenshot mockups with synthetic names/data and
unconnected actions, not installed FreeCAD functionality or the owner's geometry.

- [Proposed structure intake](proposed-structure.png)
- [Stage 2: individual solid members and group controls](solid-groups.png)
- [Stage 3: existing solids skipped, organization still available](solid-only-sewing.png)
- [Stage 3: mixed groups sew only their loose surfaces](mixed-sewing.png)
- [Current installed solid-only limitation](../step-handoff-20261207/stage-2.png)

Companion `c4e82735f9ba`, allowlist `preview.py` only. Baseline is the retained
previously approved three-tier Qt design, commit
`a0f328020d3fae9fa68487ceb9e4e5f4ffa8c9a6`, not a claim of current native behavior.
Candidate fingerprint:
`24bb26232f57589b25f69d370beda06cf53094903b468d0157eeecf7294a51c6`.
The initial capture was corrected so the mixed example accurately reports six
loose surfaces in the header. Only the final renders above are proposed.
No tool approval state was set. No production/backend or installed files changed.

## Workflow and preservation contract

1. Import retains native product/assembly definitions, compound geometry, links,
   placements, per-face colors, native units and source file. Import and organize
   geometry opens stage 2 for solid-only as well as surface-containing parts.
2. Stage 2 inventories each complete `SolidN` as one atomic member, plus loose
   faces outside solids. `Solid001` is a display identifier, not a newly invented
   STEP product. The original compound and its source hierarchy stay intact.
3. Groups can contain solids, loose surfaces or both. Groups expand/collapse;
   group/member checkboxes and Show/Hide selected control visibility. Show only
   selected isolates explicit members; Show only this group isolates a group.
   Restore view removes temporary isolation. Apply retains accepted display state;
   Cancel restores the accepted baseline. Done can finish solid organization.
4. Move selected transfers memberships to the chosen destination. Copy selected
   adds memberships referencing the same original geometry, retaining the origin.
   Neither translates geometry nor creates source parts. Duplicate membership
   within one group is prevented; repeated visible memberships must not produce
   misleading overdraw. Visibility is evaluated through visible memberships.
5. Find groups keeps each known solid atomic and independent; proximity never
   fuses solids or converts their faces into sewing inputs. Existing conservative
   aligned-edge logic remains for loose surfaces. Adjacent-object search accepts
   both member types and keeps its tolerance separate from sewing tolerance.
6. Stage 3 skips existing solids explicitly. For mixed groups, only confirmed
   loose-face memberships feed preview and the existing native sewing evaluator.
   Existing solids survive group/result display changes. All-solid files finish
   after organization; stage 3 explains the skip and remains navigable.

Groups remain scoped to one source definition, as in the existing workflow.
They do not reparent STEP products or change individual assembly occurrences.
Copy is an organization membership operation; creating translated independent
geometry is not part of this request. Preserve all unrelated rendering, viewport
axes, task workflows, native libraries, ownership and document identity.

## Implementation preparation

Source inspection found face assumptions across inventory, reference validation,
fingerprints, per-face materials, selection/picking, visibility, persistence and
sewing. Merely removing the `Shape.Solids` filter would unsew known solids and is
not a valid implementation.

| Boundary | Required change |
| --- | --- |
| `shape_import_task.py` | Distinguish solid and loose-face counts; enable geometry organization for both; retain current scoped import handoff and cursor fix |
| `surface_groups.py` | Typed `SolidN` / `FaceN` references, native shape resolution in owner coordinates, type-aware identity guards, solid-plus-residual-face inventory, atomic transfer/load/save and sewing-face projection |
| Group persistence | Retain existing property/link identities and read old face-only groups. Add typed-member and member-visibility metadata with explicit versioning; migrate on accepted edit, not on read. Never reinterpret `SolidN` as a face index |
| Native group presentation | Preserve each solid's face materials and source placement; display members individually without modifying source BReps; preserve residual unsupported geometry when its compound's normal display is hidden |
| `surface_group_task.py` | Neutral member labels/counts, individual visibility and isolation, whole-solid picking, typed adjacency, member transfer, atomic solid auto-groups and mixed-group sewing eligibility |
| Sewing/results | Validate and pass only loose faces. Update saved result recompute as well as task preview; never flatten mixed group solids through `group.Shape.Faces` |
| Shared panel | Retain PanelUI, TaskController, scoped errors/resources, quantities, preview controls, keyboard completion, Apply/Done/Cancel and History editing |

Versioning must keep existing face-only files readable and preserve stable link
slots, guards and old saved sewing results. A failed/missing/replaced solid
reference must request explicit membership review rather than silently selecting
another subsolid. New mixed data must not be misinterpreted by the face-only
reader. The installed native kernel needs no planned solver change.

## Acceptance before delivery

- Native menu import of the owner's file exposes 56 distinct solid members while
  keeping its one product/compound and all 1,779 faces, geometry and colors intact.
  The source hash stays unchanged; private data stays outside the repository.
- Synthetic multi-solid, touching bearing/recess, repeated-instance and mixed
  solid/loose-surface fixtures verify source hierarchy and placement preservation.
- Move/copy, group/member hide/show, isolation/restore, adjacency, auto-groups and
  viewport selection operate on whole solids. Toggling one solid does not hide
  unrelated solids or residual surfaces from the same source compound.
- Mixed-group sewing excludes solids at preview, Apply and saved-file recompute;
  verify the new result and the unchanged existing solids. All-solid groups must
  never call the sewing evaluator.
- Verify transaction rollback, Undo/Redo, Apply followed by Cancel, History edit,
  save/reopen without the STEP source, per-face colors, missing/reordered source
  handling and compatibility with old face-only groups and sewing results.
- Repeat relevant import-routing/cursor and surface-group suites; test installed
  startup separately. Deliver only scoped script copies with rollback and a hash
  manifest protecting unrelated runtime files. Commit/push checked implementation
  under standing authorization after the preview gate is satisfied.
