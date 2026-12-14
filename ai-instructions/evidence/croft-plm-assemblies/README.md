# Croft PLM Step 7 · Revision-controlled assemblies

## Native walkthrough

A synthetic top assembly contained a wing assembly, two locating pins
and one washer. The [update selector](together.png) offered each newer
component and a coordinated change. [Change Sets](history.png) recorded
two assembly drafts in CS-000005. The [top draft](parent.png) references
the new wing draft. Compare the [V01 children](prior.png) with the
[revised children](new.png). Quantity and placement identity stayed fixed.
[Release](release.png) included both assembly drafts together.

These screenshots came directly from a staged FreeCAD Plus 2.0.0 session.
FreeCAD opened both exact configurations after release and produced
different solid volumes. The separate native regression fixture checked
the expected volumes of 3100 and 5000 cubic millimeters. FreeCAD can report
link timestamp changes when loading a newer child under the unchanged
assembly archive. No existing CAD file was resaved by the update.

## Verification

The staged runtime and the local development installation each passed
[104 tests](installed.txt) with separate disposable profiles.

| Suite | Passed |
| --- | ---: |
| PLM controls | 24 |
| Catalog engine | 31 |
| CAD adapter | 6 |
| Part identity | 7 |
| Collections | 7 |
| Single-tab storage | 11 |
| Independent files | 18 |

All 31 engine tests also passed under ordinary Python. Coverage includes
repeated and shared components, historical replacements, effectivity,
stale assembly heads, active checkouts, incompatible document IDs,
cancellation, native validation failure and damaged content. An early
test run found a missing fixture import. The corrected five new GUI
tests passed separately before the complete rerun.

In an additional run of the installed application, two instances of
one subassembly and a second branch shared five occurrences of a pin.
A single change created three assembly drafts. Releasing the group and
reopening both configurations returned the expected 6000 and 10500
cubic millimeters, with five pins in each.

The previous engine from `246c52f17b` created a synthetic schema 4 catalog.
The installed engine published a two-level change. The previous engine
reopened that catalog, verified it and materialized both the original
and updated files with the correct bytes. No schema upgrade is required.
Owner CAD files, Google Drive sync and the owner profile were outside
the test scope.

## Installation and recovery

The [SHA-256 manifest](installation.json) records all six Python files.
The source, staged and installed files match. Original scripts are kept
in `../rollback/pre-plm-assemblies-246c52f` relative to the repository.
With FreeCAD closed, check the manifest and preserve subsequent edits
before restoring the originals. Keep the live catalog, vault and working
files intact. The existing development shortcut and launcher are unchanged.

[Workflow guide](../../CROFT_PLM.md)
