# STEP entry-point routing repair — December 7, 2026

The owner reported that **File > Import > STEP with colors** did not enter the
delivered workflow and requested routing of all STEP import buttons and links.
This corrects access to the already approved import review; it does not introduce
a new panel or redesign the three-tier structure/groups/sewing workflow.

## Findings and repair

The prior dispatcher collected native `ImportGui.importOptions` before deciding
whether to use Plus. Its insert boundary required an already-Plus document, while
direct native `open()` aliases were not guarded. Thus a Plus presentation alone
did not ensure Plus intake into an ordinary document. Native command transaction
guards also deferred creation commits during File Open, causing the staged review
to report an unfinished operation. The owner log did not record the file import
or a corresponding error; these are source and fixture reproductions, not a claim
that the private file's exact route was recovered. The owner's file was not opened.

The shared dispatcher now recognizes `.step`, `.stp` and `.stpz` case-insensitively
**before** asking a reader for native options. It calls one `route_step` boundary.
Direct `open` and `insert` calls are guarded too, preserving their native keyword
and positional signatures. Native import preferences are not rewritten; the
existing local structure-preserving options govern staged STEP intake.

| Entry point | Route and evidence |
| --- | --- |
| File > Import > STEP with colors; import toolbar/shortcut | Native `Std_Import` → shared dispatcher → Plus review; exercised through the real file picker |
| Part > Import CAD File, plain STEP and STEP with colors | Native `Part_Import` → guarded Part/ImportGui insert → same review; both filters exercised |
| File > Open / Open toolbar | Native `Std_Open` → shared dispatcher → new Plus document review; actual Apply/Cancel tested |
| Recent file links | `RecentFilesAction` → `ModuleIO::openFile` → native application Open → shared dispatcher |
| File URL drops / pasted file links | `MainWindow::loadUrls` → `ModuleIO::importFiles` → shared dispatcher; missing destination names create reviewed new Plus intake |
| Direct Import, ImportGui, Part open/insert | Both names guarded; native keyword and positional options tested |
| Gui.open / Gui.insert | STEP-specific guards; unrelated GUI file types continue to their original implementation |
| Compressed STEP / stepZ open/insert | Unique temporary payload, same canonical native reader, same review; gzip and ZIP fixtures tested |
| Review's Choose another file | STEP and compressed STEP feed the same Plan; file filter includes `.stpz` |
| Historical Part_ImportStep identifier | Not registered in this native build; no active menu/toolbar route uses it |

Existing Plus documents import into the active component/file context, including
the defining file for an externally edited part. With an ordinary document or no
document in Plus mode, the review owns a **new unsaved Plus document**; it never
silently converts or reparents the original document's geometry. Explicit Classic
presentation with an ordinary document retains native behavior. A Plus document
still requires the reviewed ownership-safe path regardless of presentation.
The review's explicit Open Classic choice calls the original reader and does not
reenter the wrapper.

## Transactions, archives and preservation

Before review, `prepare_transactions` checks all open documents and refuses pending
edits/native tasks. The public persistent-transaction API opts out of the enclosing
native command guard and closes its empty wrapper, allowing the review to commit
each Apply immediately. Apply followed by Cancel retains the accepted import,
including when the native menu command has not returned yet. Pending user edits
remain pending with their objects and shapes intact.

Compressed STEP uses a unique temporary directory and streams a payload into a
fixed staging filename; archive paths are never extracted into the filesystem.
ZIP must contain exactly one `.step`/`.stp` entry (other non-STEP entries are ignored);
ambiguous archives fail without destination mutations. Gzip is supported. The
archive's original filename/digest remain provenance; decompressed staging files
are removed after the native read, including on failure. No source file is changed.

Geometry, units, colors, hierarchy preservation, auto-grouping and sewing retain
their existing evaluators and persistence. This does not qualify unrelated import
formats or implement arbitrary add-on reader behavior. It covers the bundled STEP
entry points above and the shared dispatcher used by registered STEP selections.

## Verification and delivery

| Check | Evidence |
| --- | --- |
| Source suite | **106 passed**, zero failures/errors: [receipt](source-result.json), [log](source-tests.txt) |
| Installed suite | **106 passed**, zero failures/errors in 74.170 seconds: [receipt](installed-result.json), [log](installed-tests.txt) |
| Actual native entry points | File Import, File Open, recent-file action and empty-workspace file drop all reviewed, applied, committed and enabled the organizer: [receipt](capture-result.json) |
| File > Import > STEP with colors | [Actual review screenshot](menu-import-review.png) |
| File > Open | [Actual review screenshot](menu-open-review.png) |
| Recent-file link | [Actual review screenshot](recent-file-review.png) |
| Drop with no active document | [Actual review screenshot](empty-workspace-drop-review.png) |
| Script packaging and delivery | [Build log](script-build.log), [hashes, protected files and rollback](installation.json) |

Screenshots show the real installed review before Apply, with native imported
hierarchy. The receipt separately verifies that Apply enabled the organizer.

The source suite passes **106 checks**, zero failures/errors, in 74.874 seconds.
It includes the prior 96 checks plus ten routing, color, archive and transaction
cases. Real native menu tests operate the Qt file picker and actual Plus review;
they fail if the native STEP options dialog appears or review is skipped.

During development, tests established that `Part_ImportStep` is unregistered and
that Gui.open/insert did not natively support STEP. An exploratory ImportGui
command change was removed, and its installed module was restored byte-for-byte:
[restoration receipt](native-restored.json). The final source has **no C++ change**.
Native Open initially failed because the command guard deferred its bootstrap
transaction; the explicit transaction ownership correction resolved it. These
intermediate runs are not reported as passing acceptance.
The first capture completed all four actions but waited at shutdown on its unsaved
fixture documents. Only that uniquely identified isolated process was stopped.
The capture now explicitly closes its own fixtures and the final run exits cleanly.

Delivery uses **five script copies**: shape_import, shape_import_task,
TestShapeImport, and both packaged module_io locations. The installer verifies
source/build/runtime hashes and protects **303 other runtime files**, including
the executable, core libraries, native Part/PartGui/ImportGui modules and launcher.
The owner session/settings and documents are not reloaded or modified.
Restart the existing FreeCAD Plus app to load the routing update.

Runtime: `C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/app`.
`run.py regressions` checks source; `install.py` packages and installs only the
listed scripts with rollback; `run.py installed regressions` checks normal startup;
`run.py installed capture` exercises and captures actual native entry points.
All runs use unique disposable documents and isolated profiles. Hosted coverage
is skipped under the December minutes policy; publication uses `[skip ci]`.
Final validation directories beneath `validation` are
`step-routing-source/run-2a4624bd89`,
`step-routing-installed/run-5da3d820bc`, and
`step-routing-installed/run-1054317de2`. Retained build logs have trailing whitespace
trimmed; diagnostics are unchanged. The exploratory native build log is historical
audit evidence, not a delivered native change.
