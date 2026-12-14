# Croft PLM controls · December 14, 2026

## Installed verification

All 55 tests passed in a staged copy and again in the installed FreeCAD
Plus 2.0.0 development application. See the [installed transcript](installed.txt).
The native GUI used private profiles, an empty local vault and synthetic
independent parts. No owner files or real cloud service were used.

| Checks | Passed |
| --- | ---: |
| FreeCAD PLM controls, selection, notes, scoped editing, replacement and historical geometry | 6 |
| SQLite engine, project assignments, dated release, schema upgrade and recovery | 18 |
| Saved-file adapter | 6 |
| Part identities and sorting | 7 |
| Collections | 7 |
| Single-tab storage | 11 |

The 18 standalone engine tests also passed in ordinary Python. The
upgrade test restored the schema 1 layout in a test catalog, checked
the version 1 backup and verified that existing revision IDs survived.
The GUI tests checked both 12 mm and 20 mm stock at two placements.
Inspecting a repinned draft, abandoning it and inspecting the original
release produced the expected volumes and left no temporary document
in the session.

## Native captures

A separate walkthrough selected the module in FreeCAD Preferences,
opened the [ribbon](ribbon.png) and clicked Browser. It used a plate,
two locating pins and a separate washer. The [check-in](checkin.png)
recorded one change set. [Release](release.png) promoted the assembly
and pins while keeping the washer in work. The [browser BOM](bom.png)
shows the two physical placements. See [revisions](history.png),
[change sets](changes.png), [revision options](revise.png) and the
[actual read-only 3D rendering](view.png). The Overview image depends
on the archive thumbnail and can be blank. The full viewer uses
reconstructed faces. No geometry is written back to the vault.

## Installation and rollback

This Python-only update replaced seven existing scripts and added six.
The installed scripts match the staged and repository bytes. The desktop
shortcut still uses the existing launcher, working directory and private
profile. No executable rebuild, packaging or installer publication was
required. See the [hash manifest](installation.json).

With FreeCAD closed, verify installed hashes before restoring originals
from the private sibling directory `../rollback/pre-plm-ui-f1a00d` and
removing only unchanged additions marked with a null previous hash.
Preserve subsequent edits and all databases and vaults. Source baseline
`f1a00dca6d4603f9d063b12fb642d1754d1df524` understands schema 1.
Keep the newer engine for schema 2 data. A pre-upgrade backup contains
only changes recorded before the upgrade. Never replace a newer catalog
with an older backup in place.

[Workflow and recovery guide](../../CROFT_PLM.md)
