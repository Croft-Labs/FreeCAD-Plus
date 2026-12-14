# Phase 8 • Legacy conversion

The starting commit was `c443072bdfd6b874f55ae68243789cadc28fab75`
on `codex/parts-collections`. This phase adds [copy-only conversion](../../PARTS_COLLECTIONS.md#legacy-conversion)
as a Python service. No changes were made to default New, Open, the Parts
panel, the installed application or owner CAD files.

## Verified behavior

| Check | Result |
| --- | --- |
| [Isolated FreeCAD transcript](checks.txt) | 98 passed without skips. This included 16 conversion tests and the 82 tests from phase 7. |
| Frozen inputs | Four legacy files produced seven independent parts, four collections and a conversion map. Shared plates and pins retained both placements and one owner each. The unused spacer remained available through Gear. |
| Independent restore | Moved the output and removed access to the inputs by renaming their test folder. Aircraft loaded the six physical documents. Opening the unused spacer through Gear loaded the seventh. The plate volume was 1,080 mm³. The fixed joint retained its reference and solved successfully. |
| Modeling | Editing the converted pin through Aircraft changed its pad and linked mesh from 10 to 12 mm. Undo returned both to 10 mm and Redo restored 12 mm. A local clone became a linked child reference and followed a change to 2,400 mm³. A local variable drove the new owner. |
| Root layouts | Preserved a single transformed display link, produced a real assembly for multiple placements and retained a library with no placements and a catalog-only import. Two paths sharing a document UUID remained independent. |
| Failure handling | Missing or substituted inputs, unsupported cross-part expressions, unexpected geometry changes, wrong IDs, source changes and tampering after verification all stopped publication. Destination collisions preserved existing content. An unrelated open editor retained its Undo history. |
| Fresh process | The original phase 1 verification passed. A separate copy of the relocated package passed all 11 output hashes, native identity, dependency, collection and joint checks. After a pin edit and Save, only its file hash changed. Both placements reopened against the saved 12 mm pad and mesh. |
| Other checks | The 15 contract and 15 collection tests passed separately under both Python runtimes. All 29,965 working installation entries matched the phase 1 SHA-256 manifest. |

## Repeat and recover

Use an isolated Windows GUI profile with an empty document list. Set
`PLUS_TEST_DIR` to a disposable directory and `PLUS_BASELINE` to the
[phase 1 fixture directory](../parts-collections-phase1/baseline/).
Run `TestLegacySplit` and the tests listed in the transcript. The test
runtime used the verified phase 1 ZIP, migration Python files and a private
MSVC Release relink of `Application.cpp` and `View3DInventor.cpp`.
The tested FreeCADGui.dll SHA-256 was
`D7167D7F93069FCA4B39FC716E4F4B3AF33E6F291A1288E4C7B8B704A16CB1B0`.

Each conversion creates a new destination, preserving the original files.
The report maps both native and engineering identities. Retain it with the
converted folder. Reopen the original documents to return to the earlier
layout. Subsequent edits to converted parts do not propagate back. Use a
separate checkout of the starting commit for source rollback. The
[phase 1 checkpoint](../parts-collections-phase1/README.md) covers the
original installation.

These checks used synthetic documents. The geometry comparison checks
validity, topology counts, measures and bounds. It cannot prove equivalence
for every possible model. Large private libraries, concurrent writers,
cloud synchronization, panel approval and the full phase 9 regression
suite remain outside this check.
