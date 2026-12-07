# Shared task-panel keyboard controls — December 7, 2026

Owner requested Tab navigation and Enter equivalent to Done, then approved the
native preview with **“implement”**, including implementation, testing and installation.
Preview session: `82b4168eb51b`; source fingerprint:
`c48451625f3e0cce13f391b9d4697e79bf629f5e2fa3e721472f78963ebcb25e`.
Approval was supplied directly in chat; the agent did not alter companion approval state.

## Delivered behavior

`CompletionButtons` supplies the keyboard behavior to every shared task panel:
Tab/Shift+Tab traverse visible enabled controls in displayed order, wrap inside
the panel and scroll the next control into view. Enter/keypad Enter invokes the
existing Done button, including specialized completion adapters. Popup choices
retain their keys, Shift+Enter retains multiline editing, and Space still
activates the focused button. Invalid fields and failed operations retain drafts.
Unrelated windows and native property editors keep their existing keyboard behavior.

The form-scoped event filter is owned by the completion widget and is removed by
Qt when that widget is destroyed. It handles the focused receiver only, avoiding
propagated popup events accidentally invoking Done. It validates formula drafts
without prematurely emitting editingFinished: native Done performs the existing
flush, validation and save once. Repeated keydown and reentrant events are guarded.

## Scope and preservation

Only `freecad_plus/task_panel/controls.py` changes runtime behavior. Five existing
test modules add regressions. No geometry evaluators, persistence, native binaries,
form layout, colors, preview drawing, selections or other keyboard shortcuts change.
The original application session and owner documents were not used for validation.

The installed update contains that one runtime module and five test modules.
Rollback copies are retained in the task validation directory. `install.json`
records source/payload SHA-256 equality and preservation of 275 other installed
Python modules/tests, executable/native module, launcher and desktop shortcut.
Restart FreeCAD Plus to load the update in an existing session.

## Validation

- Final source run: **47 tests passed**, zero failures/errors/skips.
- Final installed run: **47 tests passed**, zero failures/errors/skips. Native
  keyboard captures also verify the resulting solid. See `installed-result.json`
  and `installed-tests.txt` for the recorded result.
- Eight focused shared keyboard checks cover traversal, wrap, dynamic/hidden/
  disabled/collapsed fields, scrolling, Enter/keypad Enter, disabled/invalid input,
  held-key suppression, native popup choice, multiline editing, unrelated windows,
  formula validation and the existing completion lifecycle.
- Actual keyboard commits exercise Extrude, all nine secondary modeling variants
  (Fillet, Chamfer, Thicken, Boolean, Trim & Slice, Mirror, Linear/Polar patterns,
  Multi-transform), Plane and an actively edited Variables grid cell.
- Extrude accepts the new 12 mm draft in one Enter, produces the expected
  3360 mm³ solid and creates one Undo entry. Invalid input retains its references.
- The broader source operation run executed 53 cases. Existing geometry,
  appearance, preview, Apply/Cancel, editing, save/reopen and Undo cases passed.
  Initial new keyboard cases lacked an active test window; those fixtures were
  corrected and rerun in the final source/installed checks. The initial log is
  retained as `source-operations-initial.txt`, not represented as a green suite.
- Existing deferred Formula-widget deletion and native geometry diagnostics
  appeared in the broad isolated run; this change does not claim to resolve them.

Actual installed task-widget/native-viewport captures (disposable fixture,
isolated settings; the OpenGL viewport is captured separately from Qt widgets):

- [Formula field focused](installed-field.png)
- [Tab advanced to the formula button](installed-tab.png)
- [Resulting solid after Enter completed and closed the task](installed-done.png)

These are native app screenshots. Keyboard assertions and resulting geometry,
not the screenshots alone, establish the interaction behavior.
