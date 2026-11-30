# Variable names in native properties and completion — November 29, 2026

Owner requested implementation of the remaining variable-name preview after the
pending-feature audit. Preview 9ecc652f14e2 remained fresh with no scope violations;
fingerprint 2dcbeaf2240037002b35186229e3a61bbd2d59ec128d316a223c7c274f122e4f.
Chat approval authorizes implementation; the tool approval field was not modified.
The earlier f6e1ce1ecae8 session was already superseded after a bytecode artifact
invalidated its baseline, as recorded in the original preview handoff.

## Implementation

- `variables.property_name` resolves exact native paths against their owning
  variable registry or sketch binding. Generated-name patterns are never stripped
  heuristically. Ordinary constraints and unregistered properties retain native labels.
- Native Properties rows resolve their display names at paint/read time, adding
  `[Variable]`. Object names, property paths, value delegation, read-only status
  and expression bindings are unchanged. Public renames and Undo refresh existing
  rows without creating a new binding or renaming the solver constraint.
- Properties tooltips and expression summaries use the same public names. Local
  sketch measured references and local VarSet properties resolve in owner context.
  Native quantity/expression field formula-icon tooltips also use those aliases.
- Native autocomplete displays and searches public variable names. Its EditRole
  and UserRole stay canonical; `pathFromIndex` still inserts the native expression
  path. Selecting a suggestion preserves parser/evaluation semantics. Both driven
  measured and directly bound driving sketch constraints receive their public name.
- Classic task presentation preserves canonical labels, and ordinary properties
  and completion entries retain their existing display behavior. No stored paths,
  UUIDs, geometry, constraint names, quantities or units are renamed.

## Verification

The focused native tests live in `TestVariables.TestVariableSurfaces`. They cover
Properties labels and tooltips, actual value editing and downstream recompute,
read-only measured values, renames and Undo on existing rows, native keyboard
completion and canonical insertion, open completion rename/Undo, two-document
identity scope, Classic fallback, ordinary names and save/reopen. The second-process
scene reopens the saved fixture and repeats Properties/completion checks.

- Final staged run: 78 tests, **77 passed**, no assertion failures and one
  pre-existing test error. The same three suites on the pre-change installed runtime
  run 70 tests, 69 passed with the identical error. The eight added native tests pass.
- The existing error is
  `TestDimensionFormula.test_compact_arithmetic_and_fx_are_one_persisted_expression`:
  it reuses a field pinned to a closed document after reopening, and the current
  document-identity guard raises “The dimension document is no longer available.”
  It is recorded in both logs and is not counted as a pass.
- An initial broader run also missed a measurement viewport click after the new
  tests resized the main window. Restoring test window geometry and disposing
  temporary editors fixes that interaction; the complete rerun passes this check.
- Four staged fresh-process checks pass, reopening the saved fixture and checking
  native Properties, formula tooltip and completion identity behavior.
- Five payloads are installed: variables.py, TestVariables.py, FreeCADGui.dll and
  its rebuilt FreeCADApp/FreeCADBase dependencies. Build/stage/installed hashes
  match. Owner profile and desktop shortcut hashes are unchanged; rollback copies
  are retained. Running sessions need a restart. No owner models were changed.

- Installed run: **77 passed out of 78**, zero assertion failures, with the same
  independently reproduced stale-document test error. All eight new native cases
  pass, including ordinary-name and Classic fallback checks.
- All four installed fresh-process checks pass. Post-test hashes still match all
  five installed payloads and protected settings/shortcut files.
- The preserved desktop shortcut was reopened and inspected: it targets the existing
  `Launch FreeCAD Plus.bat`, with empty arguments and the existing external runtime
  working directory. The launcher still starts `app/bin/FreeCAD.exe` with owner-test
  settings. Save and restart the app to load the update.

## Installed native UI

![Properties constraint names](properties-sketch.png)

![Variable property names](properties-variables.png)

![Native formula completion](completion.png)

## Capture and runner notes

All model fixtures are synthetic. Native Properties widgets have transparent row
backgrounds; screenshot captures composite their Qt grabs onto the test profile's
white background. Completion is a native popup, not a substitute model. Captures
are readable native UI evidence, distinct from the earlier Qt preview prototype.

The included local runner uses external `validation/variablesurfaces29` directories,
an isolated FreeCAD Light profile and bounded process deadlines. `scene.FCMacro`
loads the synthetic .FCStd produced by the s4 regression run. No owner files or
settings are changed by the checks.
