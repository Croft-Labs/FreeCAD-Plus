# FreeCAD Plus UI and UX specification index

## Sketch operation completion header — December 6, 2026

Owner approved the native preview for implementation: simple active sketch tools
show their operation name and **Done** at the top of Tasks. Done replaces the
former Cancel label and retains exactly its native Escape behavior, including
resetting an unfinished drawing step when that is the tool's existing behavior.
Full workflows retain their own completion controls without a duplicate top Done.
**Exit Sketch is visible only when no operation is active**, including embedded
Projection/Intersection workflows. This supersedes earlier sketch Cancel/Exit
visibility descriptions; it does not authorize geometry, solver or rendering changes.

## Dimension handle corrections — December 6, 2026

The owner authorized the corrections identified in the
[modified-operation handle audit](evidence/handle-audit-20261206/README.md).
Keep one red handle for a single dimension when appropriate, with separate
controls for independent dimensions. The arrow indicates increasing the value,
including reversed and second-side operations. Dress-up placement follows the
selected curve and adjoining faces; all-edge mode still has a dimension handle.
Restore Chamfer's independent distance/angle, Extrude's applicable taper controls,
and Shell thickness control. Keep controls legible and pickable over the solid
while zooming. Preserve the existing operation calculations, source appearance,
preview colors and unrelated workflow behavior.

## Limited change scope — December 6, 2026

The owner clarified that Plus changes must be limited to the explicitly requested
workflow and controls. Preserve Classic FreeCAD's rendering, document display and
all other behavior unless the owner specifically requests a change. Moving a
workflow into a Plus task panel does not authorize changing transparency, edge
visibility, materials or preview presentation. Use existing native services and
appearance; retain previously approved behavior outside the requested scope.
This rule applies to all future FreeCAD Plus work, not only Fillet/Chamfer.

The subsequent [overlay versus Show result clarification](ui-ux-specs/TASK_PANEL.md#overlay-and-show-result-previews--december-6-2026-owner-clarification)
specifies the permitted shared preview colors, persistent input highlights,
visible contrasting edges, yellow Add targets and red dimension handles.

The owner confirmed the selection-driven collinear fillet geometry works, but
rejected the Plus task's display behavior. The requested correction is recorded
in [Task panel](ui-ux-specs/TASK_PANEL.md#fillet-preview-and-completion-controls--december-6-2026-correction).

The owner replaced the former DOCX and detailed UI_UX_SPEC with this collection on **October 10, 2026**. These files define intended behavior. Newer explicit owner instructions take precedence; current code/UI, old Markdown and assistant completion reports do not establish approval. **Needs owner confirmation** material is retained for review, not authorized for implementation.

| Specification | Owns |
| --- | --- |
| [TOOLBARS_AND_BUTTONS.md](ui-ux-specs/TOOLBARS_AND_BUTTONS.md) | Section 1: Plus modes, tabs, groups, sizes and dropdowns. Section 2: original FreeCAD toolbars and intended Plus mappings. Section 3: combined button catalog by original workbench. |
| [COMPONENT_PANEL.md](ui-ux-specs/COMPONENT_PANEL.md) | Models, Part Tree, History, formatting, context actions, files, definitions, instances, component editing and background Bodies. |
| [TASK_PANEL.md](ui-ux-specs/TASK_PANEL.md) | Idle actions, common task controls, selection lists, sections, previews and operation workflows. |
| [DEFAULT_SETTINGS.md](ui-ux-specs/DEFAULT_SETTINGS.md) | Defaults, customization and unconfirmed preset values. |
| [MODEL_VIEW_WINDOW.md](ui-ux-specs/MODEL_VIEW_WINDOW.md) | Startup, viewport display, selection, contextual fading, palette and movement feedback. |

[Unverified implemented changes](ui-ux-specs/UNVERIFIED_IMPLEMENTED_CHANGES.md) separately inventories implemented additions and details without established owner approval. It is a review register, not an approved specification.

[Evidence and decisions](ui-ux-specs/EVIDENCE_AND_DECISIONS.md) records source coverage, conflicts, confirmation questions and archive fingerprints. The disconnected old drive and unavailable older messages leave explicit evidence gaps. Original FreeCAD workbench coverage is retained; missing Plus placement is not permission to remove functionality.

The [original source documents](ui-ux-specs/archive/2026-10-10/README.md) are historical evidence only. Read them to trace a requirement, not as a parallel specification or task queue. Technical contracts remain under architecture; implementation, build, GUI validation and publication remain separately recorded in the roadmap and WORK_STATE.

Baseline note: the active source is stock FreeCAD 1.1.4. These specifications describe intended Plus behavior, not features already implemented in this clean checkout. Older technical/implementation documents are segregated under archive/pre-restart-docs.
