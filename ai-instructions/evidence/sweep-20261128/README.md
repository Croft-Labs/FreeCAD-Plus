# Combined Sweep delivery — November 28, 2026

The owner requested combined Plus Sweep, solid/sheet verification and a preview,
then approved the direct screenshots in chat: **“approved, implement it”**.
Companion session `a262a6b85744`, candidate fingerprint
`dc2c5ee661c32f6a9526cd9773e39b9a326de4b7fd23e2a09d96a6902a2e04b3`, was rechecked
fresh/in scope before implementation. Tool approval state was not changed.
The approved [Solid/Sheet](approved-solid-sheet.png), [advanced](approved-advanced.png)
and [Binormal](approved-binormal.png) screenshots are UI prototypes; the screenshots
below show the installed functional task. Native capability probing passed 27
positive fixtures and rejected open-profile solid construction; see
[kernel evidence](native-capabilities.json).

## Delivered behavior

- One Plus Sweep entry beside Loft; shared creation/edit task with Solid/Sheet,
  New/Add/Subtract, explicit/sole eligible target selection and result naming.
- Constant or ordered Multisection profiles, separate main/auxiliary path collectors,
  all five native orientations, three corner transitions, unitless Binormal XYZ,
  Refine, automatic/manual previews and read-only Cancel.
- Solid profiles support holes. Open/closed sheet profiles produce uncapped surfaces
  without thickness. Sheet locks New and clears the target while preserving inputs.
- Associative native references, atomic save/edit, stable identity, source recompute,
  Undo/Redo, external-component ownership, transformed Bodies and downstream faces.
  Body-edge paths resolve to the predecessor feature before Add/Subtract changes Tip.
- Native Additive/Subtractive Pipe commands enter the combined task only in Plus
  documents. Existing native Pipe features and ordinary documents retain native editors.
  Plus task cards show one Sweep; Classic keeps its original entries.

The [task specification](../../ui-ux-specs/TASK_PANEL.md#unified-sweep--approved-november-28-2026)
owns the interface contract; [architecture](../../ARCHITECTURE.md#combined-sweep--november-28-2026)
owns persistence, kernel evaluation and routing.

## Verification and installation

- Native PartDesignGui and script builds passed. The broad initial build and final
  incremental native build are retained in `initial-build.txt` and `build.txt`.
- Focused staged regression: **57 tests passed**. Final Sweep suite after the
  Body-edge dependency regression was added: **19 tests passed**.
- Installed regression: **58 tests passed**, zero failures/errors. Covers Sweep,
  Loft, sheet Extrude/Revolve, and original native Loft/Pipe editing and admission.
  See [test log](installed-tests.txt) and [result](installed-result.json).
- [Installed UI check](installed-ui.json): actual ribbon button, Solid/Sheet and
  Binormal panels, accepting a sheet, and saving native path links passed.
- [Fresh process](fresh-process.json): saved feature ID **3366**, sheet area
  **682.6070177364793 mm²**, path links, recompute and shared editor retained.
- All **10** source/build/staged/installed payload hashes match. Only the scoped
  scripts and `PartDesignGui.pyd` were installed. Settings and desktop shortcut hashes
  stayed unchanged; [shortcut target/working directory](shortcut.json) were reread.
  [Manifest](install-manifest.json) records exact payloads. Rollback and loaded-image
  copies are retained under the installed build's `validation/sweep28` directory.

Earlier checks caught a collector initialization error, a sketch fixture using an
unavailable API, and a degenerate right-angle sheet fixture. These were resolved;
the degenerate construction is now an explicit atomic-rejection test. Valid elbow
fixtures pass all three corner modes. Native kernel limitations still apply to
self-intersecting or degenerate sweeps; invalid results remain editable errors.

An initial module-level regression run unintentionally collected imported older
test classes and was stopped. It is not counted as a passing suite. Focused classes
replaced it. Two older numeric-focus tests fail identically on the unchanged
installed baseline and staged payload (`8 != 12.5`, `360 != 90`); comparison logs
are retained as `baseline-numeric-tests.txt` and `staged-numeric-tests.txt`.
The background-focus test passes in both isolated comparisons. No unrelated
numeric-editor changes were made for this delivery.

## Direct screenshots — installed functionality

- [Solid task panel](solid-panel.png) and [solid geometry](solid-geometry.png).
- [Sheet task panel](sheet-panel.png) and [uncapped sheet geometry](sheet-geometry.png).
- [Binormal task controls](binormal-panel.png).

The task dock and native view captures were visually inspected. Native `saveImage`
was used for geometry because generic whole-window Qt grabs do not reliably capture
the OpenGL viewport. Screenshots are synthetic test documents, not owner documents.
The harness is retained under [harness](harness). Test profiles were isolated from
the owner profile. Concurrent pattern-union work and the unrelated untracked
`project.previewfirst.json` are excluded from this delivery.
