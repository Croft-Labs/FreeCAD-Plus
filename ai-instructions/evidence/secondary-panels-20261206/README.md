# Secondary modeling shared panels — December 6, 2026

Owner requested migration, testing and installation of Fillet, Chamfer, Thicken,
Boolean, Trim & Slice, Mirror and Pattern, preserving calculation code and all
unrequested behavior. Pattern includes linear, polar and multi-transform. The
owner subsequently corrected modification preview color to **fuchsia**.

## Implementation boundaries

- Five command-entry functions now construct narrow adapters. Legacy task classes
  remain available; saved feature proxies, recipes and evaluation/save modules
  have not moved or changed.
- Fillet/Chamfer, Thicken and Boolean reuse `task_panel.modeling`. Trim and the
  transformation forms use the new `task_panel.standalone` composition adapter.
- Shared bottom Done/Apply/Cancel, result names, geometry collectors, physical
  dimension formulas, section errors, cached native previews and red dimension
  handles replace their duplicate UI plumbing. Counts keep their existing
  discrete controls; Boolean tolerance has no invented geometric handle.
- Apply commits once and stays open; Done after Apply closes without another
  result. Cancel preserves earlier Applies. Save and reset are separate so a
  reset failure cannot cause a second commit. Document notifications cannot
  redraw intermediate geometry during a save.
- Selection highlights remain independent of focus, preview visibility and
  solver success. Overlays retain the source presentation and show real BRep
  boundary curves. Final-result mode shows actual results, including Boolean
  kept tools and both retained Trim halves where applicable.
- Secondary adapters omit already-hidden container descendants from temporary
  native visibility masks. Their references stay selected and the final BRep
  still renders; hidden parent Bodies do not cause an unavailable display-path
  error when switching preview modes. The main-tool mask path is unchanged.
- Fillet/Chamfer overlays use changed material computed only for presentation;
  the accepted collinear continuation evaluator is unchanged. Their adapter
  temporarily disconnects the task's edit-scene observers during native scratch
  document evaluation. Nested failure recovery suspends them only once and
  restores each observer once. Existing explicit visibility-transaction hooks
  still save and rebase the accepted scene.
- Modification overlays are fuchsia with dark fuchsia edges. Mirror/Pattern
  copies remain purple. New/Add/Subtract remain blue/green/red; Add targets are
  yellow with dark yellow edges. Camera, navigation and stored source appearance
  are not changed.

## Verification and delivery

Validation uses synthetic owned bodies/sheets in isolated native FreeCAD
processes and isolated preferences. No owner CAD file is edited. Captures combine
the actual native viewport and the complete actual Qt task form, not a mockup.

`preservation.json` compares 33 calculation/support/unselected-workflow files
against the prior Git revision and installed runtime, normalizing CRLF only.
Scoped installation records exact source/stage/installed hashes and retains
rollback copies outside the repository. The desktop shortcut and native binary
are unchanged.

[143 installed checks](installed-tests.txt) pass with zero failures, errors or
skips: 13 secondary-panel acceptance tests, 34 shared-library tests and 96
existing operation regressions. The [focused source run](source-tests.txt)
passed 35 tests. Coverage includes native geometry parity, collinear fillets,
formulas/units, source appearance, final/overlay/off/manual previews, selection
failure recovery, all-edges after Apply, nested observer recovery, saved edit
visibility, repeated Apply/Done/Cancel, Undo/Redo, save/reopen, external ownership,
material inheritance, dynamic pattern steps and document-close cleanup.
The [28 existing main-panel checks](main-tests.txt) also pass, including actual
mouse dragging of Extrude, Revolve and Helix handles: **171 installed checks total**.
Both installed test processes exit with code 0.

CMake module packaging and staging passed. The [17-file manifest](install-manifest.json)
records exact source/stage/installed hashes and rollback copies are retained under
`FreeCAD/secondary-panel-validation/installation-backup`. The existing native
executable, owner preferences, documents and [desktop shortcut](shortcut.json)
are unchanged. Save work and restart Plus to load the installed Python modules.
No hosted CI or new native application build was launched.

Installed native captures: [Fillet](Fillet.png), [Chamfer](Chamfer.png),
[Thicken](Thicken.png), [Boolean](Boolean.png), [Trim & Slice](Trim-Slice.png),
[Mirror](Mirror.png), [Linear pattern](Linear-pattern.png),
[Polar pattern](Polar-pattern.png), [Multi-transform](Multi-transform.png).
Final-result captures accompany each panel. [Fillet failure](Fillet-failed.png)
retains its selected edge. Full-solid Boolean selection outlines use the role's
dark yellow/green/red boundary color during a valid overlay, so highlighting does
not paint over those prescribed edges; final/off/failed previews retain the
usual independent input highlight.
All nine overlay captures are pixel-identical after moving focus from geometry
selection to result naming; see [capture results](capture-result.json).
The owner withdrew the construction/sketch batch before any edits; those tasks
and all other unselected operation implementations remain unchanged.

## Pre-existing diagnostic limits

The [unchanged installed baseline](baseline-main-result.json) reproduces native
visibility-observer access-violation reports while testing Extrude/Revolve with
hidden scratch documents ([trace](baseline-main-fault.txt)). These exceptions
are handled by the native host: the baseline test and the completed acceptance
runs exit normally. The same main-tool probe is part of the existing Thicken
suite. Those calculation/observer modules remain unchanged in this secondary-only
migration. Old deferred formula-resize callbacks can also report that their Qt
widget was already deleted after closing a task; the underlying formula widget
is unchanged. These are not presented as newly fixed app-wide issues.

Exploratory diagnostic runs included aborts before the Fillet observer recovery
fix. Final acceptance uses isolated fresh processes and passive fault logging;
the focused 35-test secondary source run has an empty native fault log. The
separate main-tool baseline warning above remains explicitly documented.
