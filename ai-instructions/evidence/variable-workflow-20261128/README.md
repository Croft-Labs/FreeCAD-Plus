# Variable workflow — installed November 28, 2026

Owner approved the full variable workflow and explicitly instructed removal of the
constraint-name field. The approval record identifies the original native Qt
prototype and the subsequent capture with that authorized removal. Chat approval
is authoritative; companion approval state was not changed on the owner's behalf.

## Implemented behavior

Home > Variables and the variable-set History editor open the active component's
two-column task. Notes belong to the selected row. Apply saves and clears editing
selection; Cancel discards pending edits. The full dimension popup has editable
Variable / Value / Notes columns. Pending edits are shared across dimension fields
in one task, then committed with the owning operation. Parent Cancel and Undo
leave no orphan variable. Typed units and precise existing values are preserved.

The sketch datum dialog has no constraint-name field. Reference sits opposite
fx, measurement and variables beneath the input. Optional Variable name and Notes
create a variable and native dimension expression in the same transaction.
New driving values truncate to preference decimals; manually entered precision and
existing exact geometry remain intact. Inline formulas grow from three lines and
display a rounded evaluated result. Caret suggestions support click/arrows/Tab.
Popup renames preserve the formula cursor and insert at the intended location.
Saved measurement annotations remain selectable in the viewer while editing a
sketch dimension; the parent dialog regains its modal state afterward.

Actual installed screenshots: [Variables task](native-variable-task.png),
[full popup](native-variable-popup.png), [sketch dimension](native-sketch-dimension.png),
and [inline formula](native-inline-formula.png). These are working implementation
captures. The [baseline](preview-before.png), [approved editors](preview-variable-editors.png)
and [approved dimension layout](preview-sketch-dimensions.png) are earlier UI fixtures.

## Identity and compatibility

`variables.py` owns the registry/draft contract. Each native VarSet property has
an immutable UUID; newly managed properties use stable opaque `V_…` names. Hidden
`PlusVariableRegistry` metadata stores the display name, notes, entered text/unit
and row order. Existing properties retain their actual native names, values and
expressions; adoption records a stable identity without recreation. Display aliases
translate at editor boundaries; the native expression engine owns calculation,
dependencies, recompute, Undo and persistence. No Python evaluation is used.

`variable_task.py` supplies the task and deferred popup; `variable_ui.py` supplies
the shared grid and formula editor. `sketch_dimension.py` adapts the native datum
dialog while C++ retains transaction, solve, autoscale and presentation-unit saving.
Classic UI dispatch remains available. Existing hidden constraint names remain
unchanged. Quantity metadata adapters carry deferred variable edits into patterns,
images, instances and other existing quantity workflows. Schema 10 ownership is
retained; no native document/property identity is renamed for a display rename.

Validation rejects duplicate/reserved names, incompatible dimensions, circular
dependencies, referenced deletion, fractional values for existing integer fields,
and stale drafts. Legacy precise values are not reassigned merely to edit notes or
names. Native VarSet dependencies and linked geometry update through recompute.

## Verification and delivery

FreeCADGui, SketcherGui and FreeCADPlusScripts build successfully in the existing
external development build. All **51 staged and 51 installed tests pass**:
21 variable checks, 14 measurement checks, five body-pattern unit checks, six
cross-workflow unit checks and five saved-unit checks. Tests include actual native
new/edit dimension commands, multiline formula submission, Return-key acceptance,
Cancel, save/reopen, Undo,
legacy adoption, angular formulas, popup caret rename, multiple pending variables,
History routing and actual saved-measurement annotation clicks during sketch edit.

Early failures exposed a mixed installed/source test setup, native expression API
assumptions and formula-caret reset; they were corrected. A misspelled suite name
was fixed. The variable fixture now restores precision preferences, removing an
order-dependent decimal-format assertion in the older mesh test. Final review also
corrected escaping of literal line breaks passed to the native sketch command;
the new native multiline submission test passes in both runtimes. One intermediate
native GUI run exited during measurement viewer setup with an access violation and
OpenGL-context error; subsequent complete staged and installed runs both pass. The
intermittent native graphics event is recorded, not claimed as a fixed driver issue.

Twenty-two payloads were installed with rollback copies. `install-manifest.json`
records exact source/build/app hashes and protected owner-profile/shortcut hashes;
`post-test-preservation.json` verifies them again after installed tests. Test runs
use isolated profiles and temporary documents, never owner files. This updates the
existing local development app; it is not a release or packaging claim.
`initial-install-manifest.json` retains the original rollback location; the final
manifest records the subsequent native multiline-formula correction as well.

Reproduce with `run_tests.py` and explicit class names from the result logs. Set
`PLUS_RUNTIME=app` and `PLUS_TEST_EXACT=1` for installed validation; use `build`
for the staged runtime. `build.cmd` uses the existing external CMake tree.
`install.py` refuses replacement while FreeCAD is running, backs up the exact
changed payload and verifies settings/shortcut preservation. It operates before
commit, using only the scoped Python changes plus the rebuilt native binaries.
