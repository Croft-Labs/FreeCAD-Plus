# STEP import and History recovery — delivered December 7, 2026

The owner authorized implementation after the [import design](../../IMPORT_REWORK_PLAN.md).
This increment implements staged native CAD import and a read-only recovery view
for the ownership error that previously blanked Parts, Assembly and History.
The separately requested [Sew surfaces utility](../sew-surfaces-preview-20261207/README.md)
is a proposal only; no sewing engine or new toolbar command is installed.

## Delivered behavior

- File Import/Open for STEP/STP, IGES/IGS and BREP/BRP uses native readers in an
  isolated temporary document. A review shows source, destination, representation,
  reader-interpreted units and proposed names before destination mutation.
- Default parts/assembly mode creates Plus definitions and occurrences, preserving
  hierarchy, repeated definitions, placement, supported materials and visibility.
  Flat input can instead become geometry in the active part. Native active Body
  is not required. An external edited component receives content in its defining file.
- Accepted content commits as one transaction; cancel, native reader failure,
  commit failure and changed source/destination are checked. Apply retains accepted
  work when Cancel closes a later empty draft. Open cancellation closes its new tab.
- Geometry is stored as native BReps with minimal provenance. Source files remain
  unchanged and are not required for reopening. Original CAD feature history is
  not reconstructed. History labels identify the imported format.
- Strict validation is preserved. An invalid ownership graph shows recognizable
  parts, active History and an object inventory marked inspection-only, with
  Inspect import and Retry. Recovery rows cannot edit, rename, reorder or toggle
  model visibility. Existing invalid owner documents are not repaired automatically.
  There is no guessed Undo-last-import action: the responsible transaction cannot
  safely be identified from old files/logs.

## Actual installed screenshots

- [Import review](import-review.png)
- [Imported STEP in History after a fresh-process reopen](imported-history.png)
- [Ownership error with retained History and inspectable object](history-recovery.png)

These are native application captures from disposable documents, not mockups.
Recovery is read-only until the document is corrected; Retry then restores normal
projection. The reopen harness restores the edit context after removing its
temporary orphan before capturing the normal History.

## Scope and remaining format work

Shared `module_io` dispatch and direct `Import.insert`, `ImportGui.insert` and
`Part.insert` calls into Plus use this boundary. Classic destinations retain their
native path. Existing mesh and native document import workflows remain in place.
Unqualified shared-dispatch readers are rejected before target mutation with a
separate Classic document recommendation; dedicated Plus reference-image intake
remains unchanged.

This is not certification of every importer or STEP encoding. Scaled/array links,
external source links and per-element instance appearance overrides are rejected
before commit. Supported ordinary per-face materials are copied. Flat compounds
remain evaluated shapes; assembly inputs are not silently flattened. Source
fixture coverage includes actual STEP assembly reader options and IGES/BREP sheets,
but not a broad third-party CAD/AP242/large-assembly corpus. Legacy feature-creating
commands (`Part_ImportStep`, `Import_Iges`, `Import_ReadBREP`) need the separate
command audit; this delivery does not claim to guard arbitrary add-on mutation.
The [remaining format batches and exit gates](../../IMPORT_REWORK_PLAN.md#5-all-other-import-types-staged-qualification-plan)
remain open.

## Verification and installation

| Check | Result |
| --- | --- |
| Final source suite | 63 passed; [receipt](source-result.json), [test log](source-tests.txt) |
| Final installed suite | 63 passed; [receipt](installed-result.json), [test log](installed-tests.txt) |
| Independent installed process | Saved STEP geometry valid, volume 24 mm³, source removed; recovery and restored STEP History asserted; [receipt](reopen-result.json) |
| Script build | Existing CMake `FreeCADPlusScripts` target passed; [log](build.log) |
| Scoped installation | 10 script copies match build/source; 291 unrelated script/executable/launcher files preserved; [manifest and rollback path](installation.json) |

The suite combines 18 new CAD import/recovery cases with the existing mesh and
file-workflow regressions. It covers actual File Import dialog/review, Plus Open,
failure/abort/cancel, Undo/Redo, save/reopen without source, repeated/nested links,
LinkGroups, defining-file ownership, geometry placement/downstream cut, material
retention, scaled-link rejection and unsupported-reader protection.

The packaged Windows app has both `Ext/freecad/module_io.py` and
`bin/Lib/site-packages/freecad/module_io.py`. Initial installed verification caught
the latter's stale dispatcher (one failed test). Both copies are now synchronized;
the final installed run passed all 63. No production changes followed that pass.

An exploratory broad run encountered old panel tests and then an unattended legacy
creation dialog. The same six panel tests on the pre-install baseline reproduced
three failures and one error relating to assembly/tab/name expectations; these are
not claimed as passing or fixed. Retained [baseline log](legacy-panel-baseline-tests.txt)
and [initial broad log](initial-broad-tests.txt) distinguish them from final acceptance.
One intermediate run reused fixture paths and hit overwrite dialogs; `run.py` now
creates a unique profile/output directory each time. A material test was corrected
to use the installed version's `ShapeAppearance` API before final acceptance.

Runtime: `C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/app`.
Only Python script packaging was needed; no native executable rebuild. Existing
owner session, settings and documents were left open and untouched. Restart Plus
to load the installed scripts. The installer backs up replaced files before atomic
copy and verifies unrelated files. Final run directories under that runtime's
`validation`: source `import-fix-source/run-a41e2f97f1`, installed
`import-fix-installed/run-b3143efe9e`, reopen `import-fix-installed/run-a2af556f58`.

Reproduction: run `run.py regressions`, then `install.py`, then
`run.py installed regressions` and `run.py installed reopen`. The runner uses the
existing native app with disposable profiles and a hidden process, never the owner
session. Pass `reopen-from=<suite directory>` for a repeated reopen capture.
