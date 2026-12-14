# Phase 7 • Independent file and collection operations

Starting commit `f9bb1fdf19748d76a951e1887e294acf2ca15d4d` on
`codex/parts-collections`. The [opt-in services](../../PARTS_COLLECTIONS.md#independent-file-operations)
work independently of the pending phase 6 Parts panel preview.

## Verification

The isolated runtime used the phase 1 recovery ZIP and current migration
Python modules. MSVC Release compilation replaced the two GUI objects
for `Application.cpp` and `View3DInventor.cpp` during a private relink.
The tested FreeCADGui.dll SHA-256 was
`BD7C627A0723A1A31905603A146E8BBD9286BB0409D60C23A5E01B0C3C76207D`.
All CAD inputs and profiles were synthetic. No deployment occurred.

| Check | Result |
| --- | --- |
| [FreeCAD process](checks.txt) | 82 passed, no skips. The suite included 17 independent file tests, 15 collection store tests, 10 attachment tests, 18 split storage tests, 11 single-tab tests and 11 existing file workflows. |
| Independent edits | A copied solid retained unsaved geometry while the source stayed modified and undoable. A dimension followed the copied variable. The forked mesh updated from 12 to 18 mm, survived reopen and left the original at 12 mm. |
| Failed writes | An injected copy failure, altered attachment metadata on private reopen and a late destination collision all prevented publication. Existing files survived. |
| Fresh process | Opening the original and fork together yielded two assemblies, four placements, one shared M5 and three native documents. A different M5 and Hardware index with matching filenames in the destination were ignored. An explicit relink to the wrong M5 failed. All five original files retained their hashes. |
| Standalone Python | All 15 collection and 15 contract tests passed under both development Python and the bundled Python. |
| Working installation | All 29,965 entries matched the phase 1 SHA-256 manifest. |

The first combined run exposed a deferred close that could delete an
unrelated document after reuse of the name Frame. A focused test reproduced
it even with the identical M5 file closed and reopened in the same event
loop. The patched GUI checks the original load session, current views and
modified state. Reopened, visible and modified owners survived. Clean
unreferenced hidden owners still closed. The original placement removal
and Undo check passed after the fix. The stale Edit test intentionally
reports a rejected save.

## Repeat and recover

Run `python -B src/Mod/FreeCADPlus/TestCollectionStore.py -v` and
`python -B src/Mod/FreeCADPlus/TestFileContract.py -v`. Use a private
FreeCAD GUI profile with an empty document list and isolated `PLUS_TEST_DIR`
for the named tests in the transcript. Reopen the Bracket, Frame and
Hardware files from the cross-folder assembly test in another process.
Check the original and copied occurrences against the same M5 owner.

For source rollback, use the starting commit in a separate checkout.
The [phase 1 checkpoint](../parts-collections-phase1/README.md) retains
the original app. Copy operations leave the originals intact. Keep
backups of any separately edited collections. Single-user stale checks
do not provide database locking or cloud conflict resolution. No owner
files were converted, and no panel, shell association or default document
format changed.
