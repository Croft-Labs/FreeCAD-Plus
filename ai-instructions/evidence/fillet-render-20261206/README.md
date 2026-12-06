# Fillet display correction — preview, December 6, 2026

Pending direct screenshot approval. No production implementation or installation.
The owner confirmed the installed selection-driven geometry works. The subsequent
request limits the correction to preview appearance and bottom completion controls.
See [owner behavior and scope](../../ui-ux-specs/TASK_PANEL.md#fillet-preview-and-completion-controls--december-6-2026-correction).

## Direct screenshots

- [Current task after focus leaves Edges / faces](baseline.png).
- [Proposed task after focus moves to Radius](proposed.png).
- [Proposed failed-fillet state](failure.png).

These are native viewport and Qt task captures composed with labels above the UI,
using an isolated 50 x 40 x 30 mm sample block, an 8 mm valid fillet and a 100 mm
failed fillet. No owner file was opened or saved. Completion buttons are stubbed;
these images do not establish commit/Apply/Cancel behavior or installed delivery.

## Cause and prototype checks

The task inherits ExtrudeDisplay.update_style, which sets source transparency to
65%. DressUpTask.render additionally uses a full-result face-only mesh and hides
the source while focus is outside the reference collector. Together these cause
the fading and missing boundary edges reported by the owner.

The candidate keeps the source solid unchanged and uses the existing native
SoPreviewShape node in an annotation layer for its local fillet face/boundaries.
An isolated scratch object supplies native tessellation; the sample block's
cylindrical face is a fixture-specific generated-face filter. Production geometry
history, placement, saved-feature editing, face/edge highlighting and scratch
lifecycle handling remain to be implemented and tested after approval. No solver
changes are proposed. Other tasks and Classic's editor remain outside this fix.

[Prototype checks](prototype-checks.json) confirm the source remains visible in
Flat Lines with transparency 0 and unchanged volume 60000 mm³ for selection,
focus change and failure; input highlight nodes remain in all three states.
The error disables Done/Apply and retains Cancel. The baseline source transparency
is 65%; the baseline screenshot reproduces the disappearing original edge lines.

## Provenance and remaining gate

Minimal clean review snapshot 4e89f740a30a227f8865d6bb6984b2e9f34df55f contains
the current dressup_task.py from application commit 14d4246f. The main checkout's
unrelated untracked project.previewfirst.json was preserved.

Companion session: `627718c4c99f`. Exact candidate scope: dressup_task.py and
classic_preview.py. Inspected fresh, no scope violations. Fingerprint:
`5f15da9400374288ed21419302ac242ee1fc6aa27bdb699011ff3737aa673927`.
No approval state was changed on the owner's behalf. Production implementation,
geometry regression checks, commit lifecycle tests and installation await approval.

Harness: `C:/Users/dgium/Documents/__Apps/FreeCAD/fillet-render-preview`.
Disposable outputs use the previously documented accessible validation root:
`C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/validation/fillet-render-20261206`.
The older GAMING-PC root remains inaccessible. GPU widget framebuffer capture was
unreliable in the isolated process; delivered images use native view.saveImage
and native Tasks dock grabs. Failed experiments and debug logs are not evidence
of successful production behavior.
