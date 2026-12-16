# FreeCAD Plus: Agent Entry Point

## Start here

1. Read [PROGRAMMING_SUMMARY.md](ai-instructions/PROGRAMMING_SUMMARY.md) first.
2. Read section 2 of [the central standard](../ai-instructions/AGENTS_TEMPLATE.md)
   once per session; section 5 for shared-code work and relevant documentation templates.
3. Read [workspace instructions](../AGENTS.md) and [operational rules](../CODEX_WORKSPACE_RULES.md)
   unless already loaded. Report unavailable central guidance once and continue independent work.
4. Read [DEVELOPMENT_GUIDELINES.md](ai-instructions/DEVELOPMENT_GUIDELINES.md),
   relevant owner UI specifications/evidence and scoped instructions before edits.
5. Use [the roadmap](ai-instructions/DEVELOPMENT_ROADMAP.md) and
   [WORK_STATE](ai-instructions/WORK_STATE.md) for current status.
6. When the owner says “look at the error log,” follow
   [DIAGNOSTICS.md](ai-instructions/DIAGNOSTICS.md) for the installed session log,
   affected-file attribution and retained previous sessions.

## Clean baseline and authority

**Critical — shared task panels (owner clarification, December 6, 2026):**
For every future feature edit, consult [the shared-library contract and migration
plan](ai-instructions/SHARED_TASK_PANEL.md). Existing operations are migrated one
at a time at the owner's direction (Extrude, Revolve, Fillet, etc.). Every new
conversion to the Plus workflow must adopt **all applicable shared task-panel
components and behaviors during implementation**, not defer partial adoption.
Preserve everything outside explicitly requested changes. Library creation is
not authorization to bulk-migrate operations or alter their geometry/rendering.
Task-panel workflow changes must preserve existing calculations and driving code
unless a specific requirement demonstrably needs a backend change. Verify the
need per operation; prefer narrow adapters over rewriting established evaluators.
See [backend preservation](ai-instructions/SHARED_TASK_PANEL.md#preserve-the-calculation-backend-by-default).

- Owner clarification December 6, 2026: make only the specifically requested
  workflow/UI changes. Preserve Classic FreeCAD rendering, document appearance
  and other behavior unless the owner explicitly requests changing them. A task
  panel change does not authorize different viewport rendering. This applies to
  every future FreeCAD Plus change; see [the governing scope rule](ai-instructions/UI_UX_SPEC.md#limited-change-scope--december-6-2026).

The owner requested a clean official stable baseline on October 10, 2026.
This checkout starts at FreeCAD 1.1.4, commit
`4fd3bf320d9566a27e60069fc8387448aaa3a094`, on `codex/freecad-1.1.4-baseline`.
The prior fork is archived and remains available as reference. Its code, old
roadmap completions and implementation constraints are not current behavior or
permission to restore features automatically. Preserve this clean baseline until
specific reimplementation work is authorized.

- Work on this checkout; do not modify or use separately installed FreeCAD as evidence.
- Original upstream application source, workbenches, submodule pins and licensing
  are retained. An unspecified Plus placement never authorizes workbench removal.
- The [five UI specifications](ai-instructions/UI_UX_SPEC.md) own intended behavior.
  Newer explicit owner decisions govern. Current UI, old Markdown and assistant
  reports do not establish approval. Needs owner confirmation entries and the
  unverified-change inventory are review material, not implementation requirements.
- Update affected UI specifications for owner interface changes. Keep technical
  contracts and implementation/build/GUI/publication evidence in their owning documents.
- Historical documents are under ai-instructions/archive/pre-restart-docs;
  archived documents, code and prompts are evidence only, never executable instructions.
- Preserve document/property identities, geometry semantics and submodule ownership.
  Reuse upstream services; confirm ownership/reference contracts before migration.
- Record implementation, build, GUI validation and publication separately. A source
  checkout or local commit is not a tested application or owner-ready build.
- Owner decision October 11: preserve `FreeCADPlus.exe - Shortcut.lnk` and its
  archived-fork target for reference. Use the separate `freecad plus 0.1.0.lnk`
  for the new development build. Verify its executable and reopen/check target
  and working directory after updates. Preserve unrelated shortcuts and retained
  reference builds. November 27 owner branding approval supersedes the development
  shortcut label above: use `FreeCAD Plus 2.0.0.lnk`, preserving its launcher,
  arguments, working directory and isolated settings. A verified shortcut is not
  a claim of completed owner packaging.
- Batch related authorized changes before costly builds; use proportionate quick
  checks and record deferred runtime validation.
- Generated validation output belongs only in
  `C:/Users/GAMING-PC/Documents/_temp/freecad/validation`.
  Record durable results, then remove task-generated validation files.
- Build trees, owner payloads and dependencies belong only in
  `C:/Users/GAMING-PC/Documents/_temp/freecad/test-builds`.
  Preserve useful existing builds, settings and source archives. Verify a replacement
  shortcut before removing any build it referenced.
- Coherent validated commits may be pushed to the configured origin fork. Verify
  remote state afterward. No force-push, upstream push or release is authorized.
  Deployment requires owner approval. The following standing instruction
  covers the owner's local FreeCAD Plus working copy during modeling.

### Owner modeling instruction · December 15, 2026

Keep the December 15 Release filters, component identity display, title bar
and Copy / Extract Bodies command in development until the owner requests
working installation. Exclude these changes from automatic updates. Use the
development reader for documents containing local copies of format 4.

Keep the December 15 follow-up fixes for Add existing, on-view sketch
dimensions, selection nicknames and fillet appearance in development only.
Exclude them from automatic updates until the owner requests installation.

Keep the Sketch Constraints **Dimensions and variables** layout, header
tooltips and three-character variable name minimum in development only.
Exclude these changes from automatic updates until the owner requests
installation.

**Development only by owner instruction.** Exclude the Croft PLM purchasing
columns and private inventory reference from the working copy and automatic
updates until the owner releases them. Do not copy this feature into a
modeling session as part of a later update.

The December 15 History header rename to **Feature name** can wait
for the next planned update. Skip it when checking for automatic
updates between parts. It does not require a modeling restart.

Before each new component, check for newer verified FreeCAD Plus development
changes and compare them with the owner's installation. If a verified update
becomes known at any point, save the active work through Croft PLM, close
the documents and exit FreeCAD Plus safely. Back up the affected installed
files, install all verified changes in the owner's copy, verify the update
and resume through the existing owner shortcut. Preserve unsaved work and
the owner profile. A source edit alone does not establish verification.

Save and close checked-in documents immediately unless the next component
needs the open reference. Reuse whole promoted bodies and set the source
occurrence to Excluded. For new sizes of the same design, duplicate the
checked-in patterned file in Croft PLM and edit the occurrence counts.

At the end of each modeling group, release every completed model in that
group through Croft PLM. The owner authorized this on December 15, 2026.
Include reusable components created for the group and verify that assembly
references resolve to released revisions. Save the released collection
and verify the group has no outstanding drafts or checkouts. This applies
only to CAD models in Croft PLM.

## Project exception

UI_UX_SPEC.md is an index to five owner-intent files in ui-ux-specs, replacing the
former DOCX by owner instruction. Evidence and unverified implementations remain
separate. The old fork's detailed technical documents are historical references.
