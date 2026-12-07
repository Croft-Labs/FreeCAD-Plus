# Import design review — December 7, 2026

**Design only.** The [implementation plan](../../IMPORT_REWORK_PLAN.md) owns the
diagnosis, proposed workflow, import-format matrix and acceptance criteria.
No production FreeCAD code or installed files changed in this task.

## Proposed STEP review — standalone Qt mockup

![Proposed STEP import review](step-import-proposal.png)

This is a native Qt widget fixture with fictional contents, not a native FreeCAD
task or a working importer. Done/Apply/Cancel and all other actions are disconnected.
The source-file reader, geometry, destination validation and transaction lifecycle
are not implemented. The first delivery would use the existing shared task library.

## Proposed History recovery — standalone Qt mockup

![Proposed inspectable History with an import issue](history-recovery-proposal.png)

Normal feature rows remain inspectable; outside-ownership content has a separate
diagnostic group. The example assumes the last operation is an identified import,
so Undo last import can be offered. That action must be disabled/absent otherwise.
The simplified tree omits normal feature icons/eyes and other interaction details;
those are preserved by the plan, not proposed for removal. This is not proof that
the actual panel can yet render a corrupt document.

## Current failure — source-informed reconstruction

![Reconstructed current empty History after an ownership error](history-before-reconstruction.png)

Reconstructs the `panel.refresh` exception branch and its logged message using
native Qt controls. It is not a screenshot from the owner's running session or
a new STEP reproduction. The real session log independently recorded the same
ownership error immediately after Import, twice on December 7 at 10:29 Eastern.
No private document names, raw diagnostic logs or source geometry are committed.

## Capture and verification

- Inspected source: `96af07def7c2af9766debe00ccb327b58d232c25`.
- Isolated review fixture baseline: `0cf4304bb6a3c90c0fc04169dc4193f9d82435f9`.
- Companion session: `b3bff8a7263b`; candidate allowlist: `preview.py` only.
- Fingerprint: `1ac3ad2faa86ba1043d741344da7cea848d0b1e48897839e612d4802b656197c`.
- Scope inspection: only the allowed fixture changed; no violations; preview fresh;
  human approval absent. No tool approval state was modified.
- Render: installed Qt Python, Fusion style, offscreen platform with Windows fonts.
  This used Qt only, not the installed FreeCAD modeling application.
- Visually inspected all three final images. Initial offscreen captures lacked font
  glyphs; the renderer font directory was corrected and both sides recaptured.
- `preview.py` is the proposed fixture; `baseline.py` retains the initial fixture;
  `render.py` records the command-image runner. STEP review is a second image
  emitted by the same candidate run; only History has a before/after comparison.
- Static importer inventory is in `registered-importers.json`. It records literal
  source registrations including conditional registrations; it is not installed
  capability detection. Native document and dynamic Qt image entries are described
  separately in the plan.
- Local checks: 46 registration calls extracted by AST inspection from 63 module
  initialization sources; all three preview Python files parse; all eight local
  links in the plan/evidence resolve. Documentation whitespace checked with Git.

No CAD regression suite, full-app native screenshot, native build, private-file
repair or installed behavior verification is claimed. The next implementation
gate is a current approved workflow plus explicit implementation authorization.
