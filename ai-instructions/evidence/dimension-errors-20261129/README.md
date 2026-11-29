# Dimension error timing — November 29, 2026

Owner requested that dimension error messages wait until the field is exited.
This corrects feedback timing in existing Plus dimension editors; controls,
navigation, error wording/style and validation semantics are retained.

## Delivered behavior

- Task and Properties dimension editors, including native quantity adapters, and
  the sketch dimension dialog retain validation while hiding focused draft errors.
- Leaving the field reveals a remaining error. Enter/OK/Apply are explicit
  validation attempts and report invalid input without accepting it.
- Refocusing hides the old message while editing resumes. A valid correction
  clears pending feedback, so a stale error cannot appear after later focus changes.
- Completion popups belong to the editing session. Queued blur checks inspect
  current focus; destroyed editors are safe. Hidden errors cannot scroll a task.
- Invalid drafts still disable acceptance and cannot change a document. Units,
  precision, formulas, variable identity, Cancel, Undo and persistence are preserved.
  Unrelated task errors retain their ordinary timing.

The helper `task_status.DimensionError` is scoped to the two dimension editors;
it does not globally suppress task errors or defer the validators themselves.
No saved properties, preferences or native binaries changed.

## Verification and installation

- The focused reproduction fails on the unchanged installed baseline because the
  error appears while the field still has focus: [result](baseline-result.json),
  [test](baseline-tests.txt).
- FreeCADPlusScripts build passed: [build](build.txt).
- **33 focused staged checks passed**: [result](staged-result.json),
  [tests](staged-tests.txt). **Eight additional native/shared-status checks passed**:
  [result](staged-native-result.json), [tests](staged-native-tests.txt).
- **All 41 installed checks passed**, with zero failures/errors:
  [result](installed-result.json), [tests](installed-tests.txt).
- Coverage includes draft syntax/unit errors, blur, refocus, confirmation,
  autocomplete, background validation, property-cell Cancel, native bound fields,
  sketch dialog behavior, formulas and variables, precise units, expression
  save/reopen, native sketch commands, Undo and shared error reveal/scrolling.
- The [actual installed native dialog check](installed-ui.json) opens
  `Sketcher_ChangeDimensionConstraint` and verifies quiet typing, focus-out error,
  quiet re-entry, correction and unchanged dimension after Cancel.
  Screenshots are real installed UI:
  [typing](typing.png), [after leaving the field](after-exit.png),
  [corrected](corrected.png). They are not prototype simulations.
- All five source/build/staged/installed payload hashes match:
  [stage manifest](stage-manifest.json), [install manifest](install-manifest.json).
  Owner profile and shortcut hashes are unchanged. Rollback/loaded originals
  remain in `validation/dimensionerrors29` under the existing runtime.
- The verified `FreeCAD Plus 2.0.0.lnk` still targets `Launch FreeCAD Plus.bat`
  in `C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus`, with empty
  arguments and that directory as working directory. Restart FreeCAD Plus to load
  the Python update. No owner process or document was closed or modified.

The bounded [harness](harness/run.py) uses isolated profiles and software OpenGL;
owner graphics settings are not changed. This is a focused validation result,
not a claim about the full application regression backlog.

## Publication

Committed and pushed to the configured Croft-Labs origin on
`codex/freecad-1.1.4-baseline`; the final chat records the verified commit.
The unrelated `project.previewfirst.json` remains excluded.
