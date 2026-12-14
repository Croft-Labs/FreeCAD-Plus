# Phase 5 • Collection membership

The starting commit was `a0a8ad8a2052c1211afec40eca5a7f5a36ee57ab`.
This phase implements the [membership backend](../../PARTS_COLLECTIONS.md#collection-membership)
on the migration branch. The Parts panel remains unchanged.

## Checks

The isolated runtime used the verified phase 1 ZIP, the phase 4 native
Save integration rebuilt separately with the retained MSVC Release objects,
and the migration Python modules. Each run used synthetic files and a
private profile. No owner CAD file was opened or converted.

| Check | Result |
| --- | --- |
| [Native process transcript](checks.txt) | 61 tests passed. These included 11 file-based collection tests, 10 native attachment tests, 18 split storage tests, 11 single-tab tests and 11 existing file workflows. |
| Python outside the GUI | All 11 collection store tests and 15 contract tests passed under both the development Python and FreeCAD's bundled Python. |
| Fresh process | The four phase 1 fixtures passed their original checks. A copy of the split Hardware example reopened from a different directory with two M5 occurrences at 0 and 25 mm and the original 1,200 mm³ solid. Only the assembly and its physical child opened. |
| Offline collection | Renaming Hardware in the copy left its reference and an empty unavailable group. Spares still resolved the same M5. The two placements and Undo history survived. The source files retained their hashes. |
| Working installation | All 29,965 entries matched the phase 1 SHA-256 manifest. |

The nested fixture exposed an incorrect comparison in the test. Metric
stores `../M5.cadprt` while Spares stores `M5.cadprt`. Both must resolve to
the same path and part/document identities. The test now checks both
original locators and the common verified binding. A same-ID copy in a
different file remains distinct.

## Repeat and recover

Run `python -B src/Mod/FreeCADPlus/TestCollectionStore.py -v` and
`python -B src/Mod/FreeCADPlus/TestFileContract.py -v` from the repository.
Use an empty isolated GUI profile with a private `PLUS_TEST_DIR` for
`TestCollectionLinks` and the existing native tests named in the transcript.
The stale Edit context test deliberately rejects a save.

A new collection cannot overwrite an existing path. An update stages a
complete file beside its destination and checks the previously read bytes
before replacement. This detects stale edits in the single-user workflow.
It does not provide concurrent writer locking or cloud reconciliation.
Collection files have their own save boundary. Undo of an attachment
affects only the owning document. Preserve separate backups of edited
collections when reverting the migration branch.

For source rollback use a separate checkout at the starting commit. The
[phase 1 checkpoint](../parts-collections-phase1/README.md) covers the
original installed application. No default format switch, deployment,
legacy migration or full phase 9 regression pass occurred.
