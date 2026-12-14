# Independent files and collections • December 14, 2026

The owner approved the layout and menus in chat. The following are captures
of the working FreeCAD Plus 2.0.0 development app with a synthetic assembly
and temporary profile.

[Parts](grouped.png) · [Shared screw](shared.png) · [Offline folder](offline.png) ·
[Offline nested folder](partial.png) · [Without collections](plain.png) ·
[Assembly](assembly.png) · [File commands](commands.png)

## Verification

- All 149 [installed checks](final.txt) passed. The suite exercises independent creation and copying,
  identity, storage, file commands, conversion, membership, relinking,
  geometry access, recovery, Undo and Save. It includes the seven
  [panel tests](../../../src/Mod/FreeCADPlus/TestCollectionPanel.py).
  A new sketch and extrusion in an unplaced member produced the expected
  volume. Closing the host recovered a modified member in its own tab.
- A [fresh installed process](reopen.txt) opened a relocated assembly with
  Hardware absent, verified its four placements, restored the folder,
  refreshed, double-clicked a collection-only part and exercised native
  Undo, Redo and Save. Only the edited part file changed.
- The [broader comparison](regressions.txt) recorded identical outcomes
  against the pre-change branch and the updated runtime for 241 distinct
  cases. 224 passed on both. The same 12 assertion failures and four errors
  appeared in assembly visibility, modeling, legacy import, component panels,
  instance removal, export naming and unused models. One case required a
  preceding process and ran separately in the installed suite. These older
  failures remain open. The comparison preceded the last change to restore
  modeling context for an unplaced part.
- Two comparison runs stopped at the same legacy modal notice. The Parts
  files and remaining suites ran in fresh temporary profiles with the
  assembly activation notice suppressed. The comparison uses only completed
  results. It excludes repeated tests imported into other test modules.
- The old version import test expected duplicate labels to fail. It now
  verifies that changing the name alone cannot authorize a duplicate
  permanent identity. The test explicitly forks the definition before
  checking import paths for files sharing a document UUID.

For a repeat, run the modules in the installed transcript inside a new GUI
process with an empty document list and disposable profile. Set
`PLUS_TEST_DIR` to a temporary folder, `PLUS_BASELINE` to the
[legacy fixtures](../parts-collections-phase1/baseline), and
`PLUS_COMPONENTS_REOPEN` to the preceding TestPartsFiles run directory.
The native validation build used the phase 1 runtime and a private MSVC
Release relink of Application, View3DInventor, MDIView and MDIViewPy.

## Recovery

The source starting point is `6efd454ae100593fcb5253a3fc3ae25a96420126`.
The private sibling directory `../rollback/pre-independent-6efd45`, relative
to the repository root, contains the [manifest](installation.json) and
the 22 files that were replaced. The other 17 were new. With FreeCAD Plus
closed, verify current files against the after hashes and backups against
the before hashes. Preserve any subsequent changes. Restore the prior
files and remove only new files that still match the after hashes. The
launcher, executable and shortcut are unchanged.

Ordinary New stays on schema 10. Keep the original documents and the
conversion map. The older app cannot open schema 11. Returning to the
old app does not transfer edits from converted copies back to originals.
