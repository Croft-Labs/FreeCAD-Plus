# Trim & Slice — November 28, 2026

## Approval and scope

Owner requested renaming Trim Body to Trim & Slice, top radio choices Keep one
side / Keep both sides, and two separate bodies when retaining both sides.
The owner approved the direct screenshots with “approved, implement it”.

Companion session `f93671cf5801` used an isolated snapshot of `trim_ui.py`
(Git blob `e51ff6b7d7b74b55fae0587836a0231d734f8517`, project baseline
`dd83cfca28aa7adcd6e62ec85cae6c8898fc26cc`). Preview fingerprint
`306b6ac7ce19c261fc62fba831be28b774d44b02b16b8313f10327f95eaa2127`
remained valid, with only the allowed UI file changed. Approval was given in
chat; no companion approval record was changed by the agent.

[Baseline panel](baseline.png), [approved native Qt prototype](approved.png),
and [installed working task](installed.png). The prototype used stubbed actions;
the installed capture is from the functional task with saved two-body geometry.

## Behavior

Keep one side remains the default, including legacy trims without `keep_both`.
Keep both sides creates two separately named Body containers in the active
component, retaining the original coordinates and appearance. Reverse is disabled
and ignored for both-side geometry. Both outputs use the same target, plane or
surface boundary, offset, and quantity expressions. Either History result opens
the shared task. Recompute and edits retain identities. Cancel discards drafts;
creation/editing/removal is one transaction with Undo/Redo.

Changing to one side removes the second Body only when its feature, Body and
coordinate frame have no outside consumers and no later owned features. Otherwise
the task blocks the change with actionable feedback. Failed cuts create neither
result; a failed source recompute clears both feature shapes. Tool extent rules,
unit entry, appearance, picking and unrelated commands/coordinate graphics remain.
The internal `Plus_TrimBody` command ID and legacy properties stay compatible.

## Verification

- 20 source checks pass: 14 new `TestTrimSlice` cases plus six existing trim,
  naming and quantity regressions. Earlier failures identified native Body-removal
  ordering and skipped-dependent stale geometry; both were repaired and retested.
- The exact installed scripts pass all 20 checks with zero failures/errors.
- Fresh source and installed processes reopen the saved pair, edit through the
  second output, update both volumes, and save the edited document.
- Installed ribbon check clicks the actual `Plus_TrimBody` button, verifies the
  displayed Trim & Slice action and default Keep one side task. Its first fixture
  queried command enablement before Qt settled; the settled check passes.
- Plane, finite surface, joined sheets, curved sheet, placed component, shared
  quantity expression, volume conservation/non-overlap, independent ownership,
  Undo/Redo, Cancel, in-place editing, mode changes, protected consumers, appearance,
  invalid names, rollback, legacy reverse and invalid recompute/recovery are covered.
- `FreeCADPlusScripts` builds successfully. Eight source/build/installed payload
  hashes match. No native compilation is needed for this change.
- Owner profile configuration and `FreeCAD Plus 2.0.0.lnk` hashes are unchanged.
  Reopened shortcut targets the existing `Launch FreeCAD Plus.bat`; the launcher
  starts the verified `app/bin/FreeCAD.exe` with the existing isolated owner profile.
- Installed screenshot inspected against the approved layout. Plane controls replace
  the surface collector as before; radio positions, names and disabled Reverse match.

Raw isolated runs and rollback copies are under the existing machine validation
root `__Apps/_temp builds/FreeCAD-Plus/validation/trim-slice28`: `s2` (18 checks),
`s3` (two additional checks), `s4` (fresh source), `i1` (20 installed checks),
`i3` (fresh installed and actual ribbon). Tests were run in disposable profiles,
not the owner's open documents. The unrelated `project.previewfirst.json` is excluded.

No release was published. An already running FreeCAD process needs reopening to
load the installed Python changes.
