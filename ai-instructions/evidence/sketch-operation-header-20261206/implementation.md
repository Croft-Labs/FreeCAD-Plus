# Sketch operation header implementation — December 6, 2026

The owner's “implement” reply explicitly approved the reviewed native layout.
The companion approval state was not changed on the owner's behalf.

Simple active sketch operations show the native operation title and **Done** at
the top of Tasks. Constraints without settings widgets are included. Done uses
the former Cancel callback: one native Escape press/release pair. Completed
geometry is retained; an unfinished drawing step resets according to the native
handler's existing behavior. **Exit Sketch appears only when idle.** Full
Projection, Intersection, Pattern and Symmetry workflows keep their own
completion controls and hide the native top button row.

Native `TaskDlgEditSketch` uses the existing handler lifecycle and readable tool
titles. Qt rebuilds `QDialogButtonBox` layouts when buttons change visibility;
the header restores and shows its label after that rebuild. The shared
`task_panel.session.register_sketch_workflow` helper registers embedded full
workflows using independent lifetime tokens. Delayed destruction of an old
panel cannot clear a newer panel's state; document destruction is safe in either
order. Projection and Intersection opt into that helper through their existing
shared adapter. No polling or global command interception was introduced.

## Scope and validation

Geometry creation, constraint application, solvers, native Escape behavior,
LeaveSketchWithEscape, transactions, dimensions, rendering and other operation
workflows are unchanged. Handler additions only supply presentation text.

The native Release `SketcherGui` target builds successfully. Ten candidate GUI
tests pass with no failures, errors or skips, including 25 simple geometry and
constraint command cases, full native/embedded workflows, rapid switches,
overlapping registration cleanup, idle Exit Sketch, editor/document close,
unfinished Rectangle Done/Escape parity, and existing Projection/Intersection
calculation/apply/edit/cancel checks. The existing sketch-button regression tests
now enforce the approved visibility contract in both task-panel modes and verify
both LeaveSketchWithEscape preference settings. Tests use disposable documents and profiles.
The first candidate run exposed the Qt relayout issue; it was corrected before
installation. The test also corrected an obsolete Ellipse command identifier.

The same ten checks pass against the installed application with no failures,
errors or skips. The receipt confirms loading `app/lib/SketcherGui.pyd`, not the
candidate build module. [Candidate receipt](implementation-candidate.json),
[installed receipt](implementation-installed.json), [installed test log](implementation-tests.txt),
[installation hashes](implementation-install.json).

Actual installed task-panel captures (automatic native lifecycle, not a prototype):

- [Rectangle: operation title and Done](installed-rectangle.png)
- [Constraint without a settings widget](installed-constraint.png)
- [Full Pattern workflow](installed-pattern.png)
- [Embedded Intersection workflow](installed-intersection.png)
- [Idle: Exit Sketch visible](installed-idle.png)

## Installation

Five files were installed: `lib/SketcherGui.pyd`, shared `task_panel/session.py`,
`sketch_reference_panels.py`, `TestSketchOperationHeader.py`, and the updated
`TestDesignInteractions.py`. All 144 other
installed Python modules plus `FreeCAD.exe` retain their pre-install hashes.
The launcher and desktop shortcut are also unchanged. The running owner session
was not terminated: Windows allowed its locked old module to be renamed beside
the replacement, so it continues using the loaded old copy. Restart FreeCAD Plus
to load the installed update. The old binary and Python files are backed up in
`C:/Users/dgium/Documents/__Apps/FreeCAD/sketch-header-validation/rollback`.

Build/test/install scripts and disposable outputs are under
`C:/Users/dgium/Documents/__Apps/FreeCAD/sketch-header-validation` and the adjacent
`sketch-header-build.cmd`/logs. Only the scoped module was installed, not the
other dependency binaries rebuilt by CMake. The separate unchanged FreeCAD
installation was not modified.
