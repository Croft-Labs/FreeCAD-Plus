# Trim & Slice button restoration

The owner asked to restore Modeling access to the previously developed trimming
and two-body slicing workflow. The implementation and command registration were
still present in source and the installed app. `toolbar_layout.MODELING` listed
the button, but `Controller._build_page` replaced that group's entries with
`_part_boolean_entries()`. Once the native Part inventory was available, it omitted
the Plus-only command.

The native inventory is now copied and `Plus_TrimBody` appended if absent. Existing
native commands, layout sizing, icon and workflow remain unchanged. This repairs
the already-approved button rather than introducing a new workflow.

Validation: 15 staged GUI/regression tests passed (button plus TestTrimSlice).
The new button test checks a single enabled/visible button before and after Part
activation, clicks it, verifies both side choices, switches to Keep both sides,
and cancels. The installed app passed the same native button test. The slicing
suite verifies separate bodies, recompute, edit, Undo, cancellation and persistence.

Two Python files were installed with matching source/staged/installed hashes,
retaining rollback copies. Owner settings and shortcut hashes are unchanged. No
native compilation was needed. The running owner application was not closed;
restart FreeCAD Plus to load the correction.

`modeling-ribbon.png` and `trim-slice-task.png` are actual native widget captures
from a synthetic isolated session. The ribbon is disabled in the capture because
the opened Trim & Slice task owns editing. Labels are not composited into images.
Runtime evidence: `_temp builds/FreeCAD-Plus/validation/trimbutton03`.
