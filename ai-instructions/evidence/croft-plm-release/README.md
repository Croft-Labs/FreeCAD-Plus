# Croft PLM Step 6 · Release and effectivity

## Native walkthrough

The [Release dialog](scheduled.png) proposes V02 for the assembly and its
two instances of the same pin. The washer stays unchecked. The two checked
components appear under one [scheduled change set](future.png).
[Revisions](dates.png) shows V01 effective today and V02 scheduled.
The [earlier assembly](old.png) keeps its V01 pin and original CAD bytes.

These are direct FreeCAD Plus screenshots from the staged installation
using synthetic parts. The eight updated scripts match the installed
copies byte for byte.

## Verification

The staged runtime and the FreeCAD Plus 2.0.0 development installation
each passed [94 tests](installed.txt) using separate temporary profiles.

| Suite | Passed |
| --- | ---: |
| PLM controls | 19 |
| Catalog engine | 26 |
| CAD adapter | 6 |
| Part identity | 7 |
| Collections | 7 |
| Single-tab storage | 11 |
| Independent files | 18 |

The 26 catalog tests also passed under ordinary Python. Tests cover
promotion from V03-B to V04, stale checkout detection, future starts,
exclusive ends, rollback after corrupt file detection, retiring a release
before its planned end and revising an obsolete child. The original
assembly retained the same child revision, quantity and volume.

A separate installed-engine exercise generated 50 releases and checked
271 calendar days against the expected release or gap. A second check
created a catalog using the previous engine at `48b8998178`. Opening it
with schema 4 produced a schema 3 backup. The project, permanent identity,
revision label, numbered history and open checkout survived. An earlier
end preserved the original expiry. Closing and reopening retained the
active checkout until explicitly ended.

Ordinary startup kept PLM disabled. The desktop shortcut still points to
the development launcher and its original working directory. Checks used
local fixtures only. Cloud synchronization and owner files were outside
the test scope.

## Recovery

The [SHA-256 manifest](installation.json) identifies the eight installed
Python scripts and their previous copies. The private originals are in
`../rollback/pre-plm-release-48b8998` relative to the repository.
With FreeCAD closed, verify the manifest and preserve any later edits
before restoring code. Keep a schema 4 catalog with a compatible engine.
For the earlier engine, use a separate recovery copy of the pre-upgrade
database and matching vault. That backup excludes subsequent changes.
Never replace a live catalog or delete working files during rollback.

[Workflow guide](../../CROFT_PLM.md)
