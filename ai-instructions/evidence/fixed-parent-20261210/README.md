# Fixed to parent (Ground) — December 10, 2026

## Owner authorization and preview

Owner requested a new assembly constraint and a single Assembly toolbar button:
**Fixed to parent (Ground)**. It applies immediately, with no options/task panel,
and permits any number of grounded components. The parent is always the direct
parent, independent of the active assembly. Current position and orientation must
be captured, not aligned to the parent origin.

The owner approved the direct native toolbar screenshot with **“approved,
implement”** in this chat. Companion session `c0b76b58847c` remains fresh with no
scope violations; fingerprint
`29b498eb04b31d1d9652ee0e604df0c7e4124dbe5f67067de7fae078b2454e32`.
Chat approval is authoritative under the owner's direct-screenshot preference;
no companion approval state was changed by the agent. The isolated snapshot was
`aec08f0073c24d22fb4fb91bf4c7fb4f63d522a2`, copied from production
`ec379d1212eaff6a2295045b123c80f935d9edca`. Only three toolbar lines changed in
the UI prototype, inserting the new command immediately before native Fixed.
[Baseline](before.png), [approved proposal](approved.png).

## Implementation contract

`fixed_parent` resolves the deepest selected App::Link occurrence and its actual
owning component. Native selections from Assembly, viewport geometry and nested
paths are supported. Multiple selections across parents/documents share a native
application transaction; invalid inputs are checked before mutation and failures
abort the entire batch. Duplicate paths collapse to one occurrence. Repeated
clicks preserve an existing Ground constraint instead of toggling it off.

Each constraint is a native Fixed joint with detached connectors: the parent
connector captures the child's local placement and the child connector is the
identity. `PlusConstraintType=FixedToParent` and a read-only `ConstraintType`
distinguish it from ordinary two-reference Fixed joints. Native Fixed equations,
reference ownership, solver module and all other joint types remain unchanged.
The small persisted `GroundJoint` adapter avoids the interactive initialization
undo/presolve; the view provider supplies the ground icon without editable JCS
markers. Collectors list the new constraint under its direct parent. Ground has
Delete, but no Edit task; double-click does not open a workflow.

Creation preserves all current placements and does not run conflict resolution.
Normal subsequent solving applies the native fixed equations. Multiple locks are
allowed. Existing Reference/Excluded/pattern-controlled component restrictions
remain. Shared subassembly definitions retain their usual shared constraints;
selecting the same nested child through repeated parent instances creates one
definition-owned constraint. A file-container root is not a child component.

## Verification and delivery

`TestFixedToParent` exercises one-click command and actual toolbar dispatch,
captured translation/rotation, movement with the parent, restoring a modified
child pose through solve, nested/direct-parent selection, repeated parents,
geometry selection, multiple children/documents, atomic failure rollback,
idempotence, Undo/Redo/delete and saved-file reopening. Existing assembly tests
cover all 13 original joint types and their shared task lifecycle.

All 12 new Ground checks and 51 existing assembly/shared-joint checks pass with
both source and installed payloads (63 each). The copied relay assembly passes
one-click Ground on the reported child, no task, unchanged pose, native solve,
save/reopen and fresh-process reopening. The first real-file probe reached the
panel before its document binding settled; waiting for native tab binding and
refreshing the dock corrected the probe setup, with no production change needed.

[Native results](results.json), [Ground tests](installed-tests.txt),
[assembly regressions](installed-regressions-tests.txt),
[installation receipt](installation.json), [installed toolbar](installed-toolbar.png).
The installed toolbar retains the approved command placement/icon and ordinary
button dispatch. Its enabled colors reflect a selected synthetic component.
Eight Python files installed, five replaced files retained under the build's
`rollback/fixed-parent-20261210` directory. All 352 protected native/Python app,
launcher, shortcut and settings files remain unchanged. All five original CAD
files were hash-verified unchanged after real-file tests. Restart Plus to load
the update. The unrelated untracked preview project file remains untouched.

Private models and their hash manifest are never committed. Generated validation
fixtures were removed after recording these results. Validation uses the existing host build directory;
the older GAMING-PC paths in AGENTS.md are unavailable. No native rebuild or
hosted CI is needed for this Python-only extension. December CI rationing applies.
