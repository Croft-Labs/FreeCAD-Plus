# Coordinate rendering and split-import cleanup — December 7, 2026

The owner authorized implementing the two diagnosed coordinate faults, restarting
the installed app, and removing redundant source compounds after solid separation.
The earlier requirement to retain a hidden source compound is superseded. Existing
screens and controls are preserved; importer explanatory text describes the new
authorized result. No geometry algorithms or saved appearance rules are changed.

## Confirmed causes and fixes

Nested editing previously forced every ancestor to Full Component, exposing an
ancestor coordinate system even when its occurrence was Bodies Only. Ancestors
now retain Bodies Only construction filtering; the active definition still uses
its own display mode. Explicit Full Component ancestor choices remain respected.

The contextual fade renderer applied material transparency to SoImage subclasses,
including native SoFrameLabel axis glyphs. This corrupted their pixel alpha and
produced solid colored blocks. Image annotations now retain their native pixel
alpha; surrounding inactive geometry still receives the 75% transparency floor.

Make each solid its own part now removes the imported source feature after making
independent child shapes and retaining any loose geometry. Product definitions,
instances, placements, face materials and provenance strings remain. The import
transaction still owns cancellation, failure rollback and Undo/Redo. Existing
documents are not silently migrated or stripped of referenced source geometry.

## Verification

- Native GUI build succeeds. [Build output](build.log).
- The focused run executes 56 tests: 52 pass and four old failures remain.
  [Results](staged-result.json), [test details](staged-tests.txt).
- All four failures reproduce identically on the unchanged installed app: two
  dock-close lifecycle expectations, a geometry-ray test intersecting an active
  coordinate axis, and an old pending-fade expectation. They are not claimed fixed.
- All three new regressions fail on the unchanged installed app and pass with
  the fixes: ancestor filtering, native image-alpha framebuffer sampling, and
  compound replacement with colors/placements/loose geometry/Undo/save-reopen.
  [Baseline comparison](baseline-tests.txt).
- Five additional geometry-to-component selection tests pass, including split
  STEP children mapping to their own Parts and Assembly rows.
  [Selection results](selection-result.json), [details](selection-tests.txt).
- A fresh import of the owner's STEP creates 56 single-solid parts and no source
  compound, then saves/reopens successfully without changing the STEP file.
  [Sanitized real-file result](real-file.json).

## Installation and owner document

Eight tested payloads were installed with rollback copies; 287 other tracked
runtime and launcher files are unchanged. [Installation receipt](installation.json).
The owner document was saved and independently backed up before removing its
redundant, unreferenced source compound. It was reopened in the updated owner app.
All 56 part names, feature names, geometry, placements, group membership, source
identities, per-face colors/transparency and visibility choices were verified.
The hidden ancestor frame is now filtered, and native screen captures verify
readable axis labels during a temporary visibility check followed by restoration.

The owner app and document remain open. Private CAD data, file paths, backups and
screenshots stay outside the repository. Hosted CI was not run under the December
Actions rationing policy.
