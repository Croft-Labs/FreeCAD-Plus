# Assembly constraint crash repair and type audit — December 10, 2026

## Reported Fix crash

The owner reported a crash applying Fixed to a selected child of the active
assembly and requested testing every assembly constraint. The supplied assembly
and its four linked documents were copied into an isolated fixture. Original
document hashes were recorded before opening the copies. No original was saved.

The installed baseline reproduced the access violation at
`task_selection.Session.draw -> coin.SoDB.readAll`, while constructing the
selected-component highlight. `SoInput.setBuffer(shape.writeInventor())` supplied
a temporary Python string to a native API that borrows its memory. The complex
assembly exposed the dangling buffer; simple geometry tests had missed it.
The repair retains that string until `readAll` finishes. Geometry, highlight
style, constraint solver behavior and the task interface are unchanged.

Fixed retains the native two-reference workflow. Selecting only the child and
pressing Apply reports incomplete references without crashing. Adding the
assembly origin as the second reference creates a solvable Fixed constraint.
This repair does not introduce a separate one-click grounding operation.

## All constraint types

The audit covers Fixed, Revolute, Cylindrical, Slider, Ball, Distance, Parallel,
Perpendicular, Angle, RackPinion, Screw, Gears and Belt. Each is exercised through
the actual command, incomplete Apply, successful Apply, fresh-draft Cancel,
in-place editing, edit Cancel, Undo/Redo, deletion/Undo and save/reopen. Mechanical
fixtures include their required slider/revolute supports and separate axle frames.
Assertions check native solve results, connector relationships where applicable,
geometry preservation, object identities and permitted remaining motion.

The broader audit also reproduced native faults for coincident-axis Gears/Belt
inputs. A Plus-only guard in `AssemblyObject::makeMbdJoint` now rejects singular
orbit-angle frames and nonpositive/nonfinite radii before entering Ondsel. It
uses the existing malformed-constraint result and task error handling. Valid
joint construction, numerical evaluation, Classic behavior and unrelated source
are preserved. No third-party solver code or submodule is changed.

## Verification

- The 19 new native tests pass with staged and installed code, covering all 13 type lifecycles,
  400-solid selection highlights across every type, invalid Gears/Belt inputs,
  point-to-point distance, and expected remaining motion.
- The 32 existing assembly/shared-joint tests pass. Ten additional selection
  regressions pass. Three other selection tests fail identically on the unchanged
  installed baseline, staged code and final installed code: `test_cancel_removes_overlay_and_leaves_geometry_unchanged`,
  `test_native_projection_and_intersection_preserve_preselection`, and
  `test_transform_failure_retains_inputs_success_clears`. Each expects an input
  overlay node which is absent on both versions. These are recorded as existing
  non-assembly failures; the whole 45-test regression run is not claimed green.
- The first installed regression run overlapped the real-file GUI probe and also
  failed parent/child preselection. Running the same regression suite alone passed
  all 32 assembly/shared-joint checks, leaving only the three baseline failures.
  Both results are retained in [test-results.json](test-results.json).
- On the real copied assembly, all 13 commands open/highlight safely; incomplete
  Apply and Cancel preserve object identities and placements. The reported Fixed
  workflow then applies successfully and solves after reopening a separate saved
  copy. Private models, paths, hashes and screenshots are not published.
- The Assembly native target builds successfully. The change has no new visual
  design or workflow and needs no UI mockup approval; the owner authorized the
  crash repair and audit. Shared task-panel controls and native calculations remain.

## Delivery

Installation and final installed test receipts are recorded beside this file:
[installation](installation.json), [real-file checks](real-file-result.json),
[type tests](installed-types-tests.txt), [regressions](installed-regressions-tests.txt),
and [unchanged baseline selection checks](baseline-selection-tests.txt).
The existing app receives only the Assembly native module, shared selection
module, new regression test and test registration, with rollback copies for
replaced files. Restart FreeCAD Plus to load both native and Python changes.
All five original model files and 353 protected app/launcher/settings files were
verified unchanged. Final installed verification has 61 passes and the three
documented baseline failures. Generated private fixtures were removed after
retaining these sanitized results; rollback payloads remain available.
Hosted CI is not run under December Actions rationing; applicable push workflows
target main/releases rather than this development branch.

Validation uses the existing build's local validation directory because the
older GAMING-PC paths in AGENTS.md are unavailable on this host. Reusable fixture
copying, native probing, per-process test supervision and installation scripts
are retained here. Only sanitized durable results are committed.
