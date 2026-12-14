# Phase 4 • Single-tab component editing

The starting commit was `6512501dc4c9828eb4b95dff8a9242f06658278b`.
This phase applies to explicitly created split files on the migration branch.
See the [command rules](../../PARTS_COLLECTIONS.md#single-tab-editing).

## Native checks

The isolated runtime came from the phase 1 recovery ZIP. The retained MSVC
Release build supplied the compile and link settings and unchanged objects.
Only View3DInventor.cpp was recompiled. The new object, library and DLL
were written separately. Each test process used a private profile and
synthetic files. The installed app and owner CAD documents were left alone.

| Check | Result |
| --- | --- |
| [Single-tab, split storage and file operations](storage-and-files.txt) | 11 new tests, 18 split storage checks and 11 file workflows passed. |
| [Regression tests](regressions.txt) | 42 tests passed across naming, external links, transfer, removal, rollback, bookmarks and component windows. |
| Source contracts | All 15 tests passed in each of the two Python environments. |
| Fresh process | The [phase 1 checker](../parts-collections-phase1/verify_baseline.py) passed on copies of the four original fixtures. A second graph with identical saved timestamps restored a 21 mm part, a 21 mm mesh extent and a 2,100 mm³ parent clone. All three files kept their hashes, with no pending recompute, modified flag or Undo entry. |
| Working installation | All 29,965 SHA-256 entries matched the rollback manifest. |

## What the tests caught

- With the previous version, the visible assembly already grouped Undo and
  Redo in order. However, parent documents still needed recomputation, and
  accepting the native dependency prompt on Save wrote all three files.
  The same edit now saves just the nested pin. A removed occurrence stops
  Save even when a second instance still refers to that pin.
- Native link stamps have second precision. The parent retained its
  1,800 mm³ cached clone after the source reached 2,100 mm³ in that same
  second. Restore now refreshes external clones after validating the graph.
  The regression test fixes the fixture timestamp to exercise this case
  independent of test speed. Native link timestamp warnings can still
  appear when a source is newer than an unchanged parent.
- An older window test also failed at the starting commit because closing
  a managed panel hides it. The test now checks continued editing while
  hidden and session cleanup on disposal. A temporary formula editor in
  a file test is explicitly disposed before Qt tears down its event filters.

## Repeat and recover

Use an isolated GUI runtime with the matching native and Python changes.
Start with an empty profile and an empty `PLUS_TEST_DIR` outside the source
tree. Run `TestSingleTabStorage` through the FreeCAD Python unittest runner.
The stale-path test deliberately logs a rejected Save. Run the other test
names in the transcripts in fresh profiles as needed.

For source rollback use a separate checkout at the starting commit with its
matching GUI and Python files. Keep newer CAD files separate. The
[phase 1 checkpoint](../parts-collections-phase1/README.md) covers full
pre-migration recovery. No installer, default format change, conversion,
collection loader or full phase 9 regression pass is included.
