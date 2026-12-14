# Phase 3 • Independent native part storage

The migration branch started this phase at `3a68d08c311ebc642407481f5af2fe90a213abd9`.
The [file contract](../../PARTS_COLLECTIONS.md) lists the explicit backend
entry points. Ordinary New continues to create schema 10 documents. Split
creation is opt-in from Python in the migration source. The installed
application has no new commands or file format support.

## Native verification

The verified phase 1 ZIP was extracted separately. The isolated application
loaded the changed Python modules from that extraction. Every run used a
fresh user profile and synthetic data. No owner documents were opened.

| Run | Result |
| --- | --- |
| [Split storage and existing file operations](storage-and-files.txt) | 18 new tests and 11 file workflow tests passed |
| [Existing regression checks](regressions.txt) | 31 tests passed for naming, imports, linked edits, export, removal and rollback |
| New process with the four phase 1 fixtures | The saved joint solved and changing a radius updated both the expression-driven pad and linked mesh. Undo and Redo restored the expected lengths. |
| New process with the split Aircraft fixture | Three independent documents reopened. Four occurrence IDs survived. The direct and nested placements resolved to one shared M5 definition with its updated 13 mm solid. |
| Working installation | All 29,965 SHA-256 entries matched the phase 1 manifest. |

The first native run exposed a label collision and a cross-directory Save
Copy issue. The file root now has a distinct label. Absolute native XLinks
are projected into owner-relative paths for validation. Both cases passed
on rerun. Reopening a parent after saving only its child can produce native
timestamp warnings. The parent archive remained byte-identical and the
updated geometry loaded correctly.

To repeat the split checks, use an isolated GUI runtime containing the
migration sources, set `PLUS_TEST_DIR` to an empty temporary directory and
run `TestSplitStorage.TestSplitStorage` with the native Python unittest runner.
The nested test leaves an Aircraft.cadprt fixture under that directory
for independent reopen. Run the [phase 1 checker](../parts-collections-phase1/README.md)
in another clean session.

## Boundaries

The tests exercise the Plus document services and the native save hook.
No full rebuild, installer, hosted CI run, live rollout or bulk conversion
was performed. Collection text is carried unchanged. Its loading and Parts
panel presentation remain future work. Schema 11 files require the updated
modules. Preserve original documents for rollback to the previous reader.
