# Sketch dependent updates — November 29, 2026

The owner reported dependent Extrude and other feature errors while editing an
open sketch profile and asked that all dependent items wait until sketch exit.
This is a native recompute-lifecycle correction, with no added UI controls or
layout/navigation changes. The user's request authorizes this backend correction;
no invented UI preview or additional approval gate is needed.

## Delivered behavior

- Plus sketch entry activates a transient gate on downstream recomputation.
  Edited sketch geometry/constraints/solver and unrelated objects continue to
  update. Dependent features retain their last computed shapes and pending flags.
- Full, partial, forced and direct feature recomputes obey the gate. The dependency
  closure is rebuilt for each request and includes new links and other open files.
- Native sketch exit releases the gate, recomputes the source, and refreshes open
  dependent documents. A profile still invalid at exit produces normal errors;
  repair/re-entry restores ordinary recomputation. This does not hide final errors.
- No saved properties, frozen-object flags, read-only settings or preferences are
  changed. Weak references and native view-provider cleanup prevent a deleted or
  closed sketch from leaving a stale gate. Manual document freeze is respected.
- Classic documents retain native live updates. Native Undo/Redo and the existing
  separate sketch-exit/recompute transaction remain intact.

See the [native header](../../../src/App/DependentRecompute.h), `Document.cpp`,
`ViewProviderSketch.cpp`, and
[regression tests](../../../src/Mod/FreeCADPlus/TestSketchDeferredUpdates.py).

## Verification and delivery

- The corrected reproduction fails on the unchanged installed baseline because
  Extrude and the downstream mirror execute during sketch editing:
  [result](baseline-reproduction.json), [log](baseline-reproduction.txt).
- Native build passed: [native build](native-build.txt),
  [final script refresh](script-build.txt). Only the requested FreeCADApp and
  SketcherGui native modules, Init registration and new test module are installed.
- **34 staged checks passed**, zero failures/errors:
  [result](staged-result.json), [log](staged-tests.txt).
- **34 installed checks passed**, zero failures/errors:
  [result](installed-result.json), [log](installed-tests.txt).
- Ten new native tests cover temporarily open profiles, valid/invalid exit and
  recovery, forced/direct calls, native Pad and Python Extrude, downstream mirror,
  linked dependent files, unchanged unrelated execution, solver updates, Undo/Redo,
  manual freeze, save during editing and closing a document in the editor.
  Existing placement, sheet extrusion, native sketch entry and sketch-pattern checks
  provide 24 additional regressions.
- [Fresh process](fresh-process.json) opens files saved during editing and after
  exit, verifies correct recomputed geometry and persistent object IDs, then edits
  and recomputes again to prove no deferral survived serialization.
- All four build/staged/installed file hashes match:
  [stage manifest](stage-manifest.json), [install manifest](install-manifest.json).
  Python files also match source. Settings and shortcut hashes are preserved.
- `FreeCAD Plus 2.0.0.lnk` was rechecked: it targets `Launch FreeCAD Plus.bat` under
  `C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus`, with empty arguments
  and that directory as working directory. Restart the owner app for the native
  update. Owner processes and documents were not closed or modified.
- Rollback and loaded-original files remain in `validation/sketchdeferred29` in
  the existing runtime. The [bounded harness](harness/run.py) uses isolated profiles.

## Findings and limits

Initial test fixtures needed native component ownership, both files saved before
creating external links, the Python State API, and allowance for Sketcher's
separate exit transaction. Logs are retained in [initial fixtures](initial-fixtures.txt)
and [native fixture corrections](initial-native-fixtures.txt).

The first installed process stopped during the save case, after seven tests passed,
with an access violation and OpenGL context errors; no final result was produced.
See [partial test log](initial-installed-tests.txt) and
[diagnostics](initial-installed-stderr.txt). Final staged, installed and reopen
checks use software OpenGL only in their isolated process environment. Owner
graphics preferences were not changed. The final fixture also references each
Body from the downstream mirror, respecting native link scope. This validation
does not establish a hardware graphics-driver diagnosis.

The linked-file check exposed a real exit-path gap: native exit updates only the
active document. The fix now updates the source and open dependent files, verified
by the same final test. See [initial linked exit](initial-linked-exit.txt).

The expanded run passed 33 of 35 cases and found two old placement-test failures:
an imported component naming collision and an outdated expectation that the offset
widget is visible. Both fail identically on the unchanged installed baseline:
[expanded result](expanded-result.json), [expanded log](expanded-tests.txt),
[baseline result](baseline-placement-result.json), [baseline log](baseline-placement-tests.txt).
They remain separate backlog. The final 34-case suite includes the 33 passing
cases plus the correctly addressed pattern/extrusion test; the harness now also
reports invalid requested test names rather than filtering loader errors out.
This is not a claim that the full application regression suite is clean.

## Publication

Committed and pushed to the configured Croft-Labs origin on
`codex/freecad-1.1.4-baseline`; the final chat gives the verified commit. Unrelated
`project.previewfirst.json` remains excluded.
