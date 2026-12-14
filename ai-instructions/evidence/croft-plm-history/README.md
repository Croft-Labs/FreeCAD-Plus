# Croft PLM Step 8 · Assembly reports and historical reconstruction

## Native walkthrough

The [BOM](bom.png) shows the direct wing assembly and its nested parts.
The [Where used view](used.png) starts at the obsolete V01 pin and
follows both links back to the V01 assemblies. The V02 assemblies use
another pin revision.

[Compare](compare.png) shows three revised components and one unchanged
shim. The root CAD bytes are identical. [Changes only](filtered.png)
hides the shim. FreeCAD opened the [original](oldview.png) and
[revised](newview.png) configurations from the saved revisions.
These are real FreeCAD Plus screenshots from the staged development
runtime and synthetic CAD data.

The [sample inventory](example-package.json) records the root file,
relative paths, quantities, exact revision labels and file hashes. The
exported V01 package was copied to a different folder and opened with PLM
disabled in the installed application. All five files resolved inside the
copy. The assembly volume matched the historical viewer.

## Checks

Both the staged runtime and local FreeCAD Plus 2.0.0 development
installation passed [114 tests](installed.txt) in isolated profiles.

| Suite | Passed |
| --- | ---: |
| PLM controls | 29 |
| Catalog engine | 36 |
| CAD adapter | 6 |
| Part identity | 7 |
| Collections | 7 |
| Single-tab storage | 11 |
| Independent files | 18 |

The 36 catalog checks also passed under ordinary Python. Coverage includes
shared paths in both directions, added and removed components, duplicate
names, quantity and link differences, exact historical navigation, date
gaps, offline originals, damaged blobs, export collisions and cleanup of
failed exports. The comparison reports identities, files, dependencies and
quantities. It does not calculate geometric differences.

A separate 20-level test exercised 15,594 nested occurrences of 19
distinct component revisions. Independent counts matched every forward
and reverse report, including direct and indirect contributions.

A synthetic catalog created by the previous engine at `e2a380ad4e` was
opened by the installed engine. A dated reconstruction retained an older
pin after its replacement became effective. The previous engine reopened
the catalog and verified both configurations. Schema 4 remains unchanged.
Owner profiles, personal files and cloud synchronization were outside the
test scope.

## Installation and recovery

The [SHA-256 manifest](installation.json) covers eight Python files.
The source, staged and installed copies match. The previous versions are
stored in `../rollback/pre-plm-history-e2a380a` relative to the repository.
With FreeCAD closed, verify hashes and preserve later work before restoring
the original scripts. Keep the live database, vault and working files.
The desktop launcher remains unchanged.

[Workflow guide](../../CROFT_PLM.md)
