# Extrude taper reversal — December 2, 2026

## Delivered behavior

Reverse taper beside each Extrude taper field negates that signed value or entered
expression. It preserves the other side, extrusion direction, unit/precision,
variable/property links, feature identity and existing task lifecycle. Zero stays
zero; invalid drafts are reported without being discarded. Side 2 is visible only
in Two sides mode. Other subclasses of the shared task receive no new buttons.
No geometry evaluator, persisted schema, native binary or ordinary selection changed.

The [owning UI specification](../../ui-ux-specs/TASK_PANEL.md#extrude-taper-reversal--approved-december-2-2026)
records the exact preview and chat approval. [Proposed](proposed.png) and
[baseline](baseline.png) are UI prototypes; [installed-taper.png](installed-taper.png)
shows actual installed controls, a real Qt mouse click, and saved native results.

## Verification

- Source build target `FreeCADPlusScripts` completed. It also refreshed previously
  stale script copies in the build tree; only the two task-owned payloads below
  were installed. No native modules were rebuilt or replaced.
- Seven new regression cases cover signed native geometry, independent sides,
  manual preview, zero/repeated clicks, invalid drafts/recovery, units/precision,
  arithmetic, live variables and property measurements, creation/edit, Cancel,
  Undo/Redo, save/reopen, and unchanged Revolve controls.
- Initial source run: 49 tests; two test-fixture errors corrected (unsupported
  synthetic object type and reading a deleted success-status widget). Both then
  passed. One unrelated visibility assertion failed and reproduced independently
  in the unchanged installed runtime: `TestSheetExtrude.test_curve_visibility_and_revolve_scope`
  expects an unrelated curve to become hidden when opening Extrude. This remains
  existing backlog, not a taper regression or a passing check.
- Final installed run: **48 tests pass**, zero failures/errors, with only that
  independently reproduced visibility case explicitly excluded. See
  [installed results](installed-result.json) and [test log](installed-tests.txt).
- The real native Pad command opens the updated Extrude task; clicking the first
  Reverse taper changes 5° to −5°, retains side 2 at 3°, leaves extrusion direction
  unchanged, produces a valid solid and accepts the same feature. A fresh process
  reopens the saved −5° result and verifies reversal followed by unchanged Cancel.
  See [native delivery](delivery-result.json) and [fresh reopening](reopen-result.json).
- Source, build and installed hashes match for `freecad_plus/extrude_task.py` and
  `TestExtrudeWorkflow.py`. Rollback copies are retained in the external validation
  folder. Owner settings, launcher and shortcut hashes are unchanged; see
  [installation manifest](install-manifest.json).
- Desktop `FreeCAD Plus 2.0.0.lnk` was reread: it still targets the existing
  `Launch FreeCAD Plus.bat`, has empty arguments and the external runtime root as
  its working directory. That launcher uses `app/bin/FreeCAD.exe` and the unchanged
  owner-test settings. Restart FreeCAD Plus to load the Python update.

## Reported angle-entry error

The error was investigated separately, without claiming a speculative repair.
Native circle/rectangle/ring profiles at 0°, 1°, 5° and −5°, in Solid and Sheet,
produce 24 valid shapes. The real angle editor accepts 1, 5, −5 and 5 deg, commits
on actual focus exit, and hides parse feedback for incomplete focused drafts.
An open Solid profile is rejected at every angle; an open Sheet profile succeeds
at zero and rejects nonzero taper with the explicit closed-profile requirement.
The evaluator also requires Length end conditions when taper is nonzero.
See [diagnostic results](investigation.json). The owner's exact message, mode,
profile and end condition are still needed to identify the reported failure.

## Reproduction and publication

Tests live in `src/Mod/FreeCADPlus/TestExtrudeWorkflow.py`. The included harness
runs bounded native processes with synthetic documents and isolated profiles.
Generated files use the current external runtime validation folder: historical
AGENTS references to the missing GAMING-PC user directory are unavailable here.
The harness does not close owner sessions or load owner CAD documents.
Run `harness/run.py installed` with the bundled Python for installed checks, or
`harness/run.py tests` for source-overlay checks. By default the suite includes
the known visibility failure; `TAPER_EXCLUDE_TESTS` accepts its full dotted test
ID to reproduce the 48-case passing selection recorded above. `delivery` creates
the native screenshot and synthetic saved file; `reopen` takes that delivery run
directory as its next argument. `investigate` runs the original diagnostic.

The earlier selection-highlight proposal remains pending separately. The only
production source changes in this delivery are the Extrude task and its tests.
Commit/push follows standing authorization to the configured Croft-Labs origin;
the final chat records the remotely verified commit. Unrelated untracked
`project.previewfirst.json` is preserved and excluded.
