# Sketch operation header — native UI preview, December 6, 2026

Owner request: sketch operations without a full task-panel workflow show the
operation name at the top with **Done**, replacing the former **Cancel** label.
**Exit Sketch is hidden during every active operation**, and appears only when
no operation is active. Full workflows retain their own completion controls.

Status: the owner explicitly approved this preview with “implement.” The native
header and embedded-workflow lifecycle integration are implemented and installed.
Ten candidate and ten installed checks pass. See
[implementation and verification](implementation.md). The original preview is
retained below as historical evidence. Review ID `076e5deb23f3`, fingerprint
`7b52a1e0cbb6e1224a93626e0284d51662da674a995a19e17438c6bac1a2a0fb`.
No approval state was written on the owner's behalf.

## Direct screenshots

- [Current installed Rectangle panel](before.png)
- [Proposed Rectangle panel](proposed.png)
- [Proposed four-state overview](states.png)
- [Horizontal constraint, readable operation name](constraint.png)
- [Full Linear Pattern workflow](full-workflow.png)
- [Idle sketch](idle.png)

These use the actual installed Plus application and native Qt sketch task widgets
in disposable documents/profiles. The fixture activates real Rectangle,
Horizontal Constraint and Linear Pattern tools; the proposed presentation adapter
is driven by explicit fixture-supplied state and labels. It is **not evidence of
automatic handler/lifecycle integration**. Labels in the overview are outside the
captured app interface. No owner documents, settings or application files changed.

Baseline and candidate each exercised four states and preserved completed sketch
geometry/constraint counts and sketch edit mode. Candidate assertions verified
Exit Sketch only in idle, Done only for active simple tools, and no duplicate top
Done for a full workflow. [Baseline receipt](baseline.json),
[candidate receipt](candidate.json).

## Implementation boundary after review

Use the native sketch edit task's handler lifecycle for operation state and titles.
Do not infer idle from an absent settings widget: constraints can have an active
handler without a tool widget. Embedded Plus workflows must also participate;
Intersection is one example that can be active outside a native drawing handler.
Completion of full workflows must restore the idle state correctly.

Preserve the existing tool cancellation/stop semantics, completed geometry,
constraints, Undo, native Escape behavior, solver/backend code, viewport rendering,
numeric fields and unrelated task sections. Done is a UI rename of the former
Cancel control here; the prototype does not change its native callback. Verify
unfinished drawing steps, constraint tools, rapid tool switching, full workflows,
operation completion/cancellation, document close and idle Exit Sketch before
installation. Source entry points include native `TaskDlgEditSketch`/
`TaskSketcherTool` and embedded Plus task lifecycle registration.

The initial render session was invalidated by embedded Python generating
`__pycache__` in preview worktrees. The retained renderer explicitly disables
bytecode, and the fresh review passed exact-file scope and freshness checks.
The prototype and renderer live in
`C:/Users/dgium/Documents/__Apps/FreeCAD/sketch-operation-header-preview`.
At the preview stage, the production repository was untouched except for this
review record and index. The subsequent implementation is recorded separately.
