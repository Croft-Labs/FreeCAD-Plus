# Assembly visibility — November 28, 2026

The owner explicitly authorized implementation of the proposed assembly tab
visibility. Companion session `27b30ea87ebf`, fingerprint
`2c645a58ba928820833e5ad1e1caf43a2911add8ee6ffdfd362cc9c59da9dbb6`,
passed freshness/scope checks before production changes. The chat approval is the
authority; no companion approval state was changed. See the
[proposed screenshot](proposal.png) and [checks](proposal-checks.json).

## Delivered behavior

- The active assembly root has a visibility eye in its former collapse-arrow
  gutter and stays expanded after clicks, keyboard input, refresh and collapse-all.
  Nested expansion arrows and the four existing right-side controls remain intact.
- A hidden parent gates the whole descendant branch. Child visibility choices are
  never overwritten or copied into a temporary snapshot: three of eight shown
  becomes zero, then returns to exactly the same three when the parent is shown.
- Inherited-hidden descendants display dimmed crossed eyes. Their eyes and
  Visibility menu actions are disabled with a tooltip naming the hidden parent.
  A hidden branch stays hidden even if a descendant is in Edit or selected as the
  displayed assembly. Existing condensed-group behavior is retained.
- Explicit hiding is supported for the active root, including isolated unused and
  imported assemblies. The active root still cannot be Excluded. Imported root
  settings belong to their source definition; native cross-document transactions
  may also create a coordinated host undo record without changing host settings.
- Geometry, native Visibility flags, IDs, placements, selection and Edit context
  are preserved. The implementation uses existing saved display properties and
  view filtering, with native palette rendering for the root eye.

## Verification and installed delivery

- FreeCADPlusScripts build passed: [log](build.txt). Python-only update; no native
  executable, package or shortcut replacement was built.
- **36 staged checks passed**, zero failures/errors: [result](staged-result.json),
  [tests](staged-tests.txt). **36 installed checks passed**, zero failures/errors:
  [result](installed-result.json) and [tests](installed-tests.txt).
- The focused checks cover actual eye clicks and native ray picking, root/nested
  hide/show, unchanged child flags, Undo/Redo, imported source ownership, repeated
  occurrences, unused isolation, inherited-disabled menus, keyboard behavior,
  root controls, condensed groups, native editing, display persistence and fading.
- [Installed UI](installed-ui.json) verifies three/zero/three geometry, retained
  choices/context, permanent root expansion and resize/scroll hit testing.
  Actual screenshots: [shown](shown.png), [hidden](hidden.png),
  [restored](restored.png). These are the real installed UI, not a simulation.
- [Fresh process](fresh-process.json) reopens the saved hidden root, checks all
  IDs/native Visibility and the exact three-of-eight child flags, then shows the
  root and verifies exactly three native geometry hits.
- All nine source/build/staged/installed hashes match:
  [manifest](install-manifest.json). Owner profile and shortcut hashes are unchanged.
  The verified `FreeCAD Plus 2.0.0.lnk` still targets `Launch FreeCAD Plus.bat` under
  `C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus`, with empty arguments
  and that directory as working directory. Restart the owner app to load Python
  updates. No owner document was edited or owner process restarted.
- Runtime rollback/loaded files are retained under
  `validation/assemblyvisibility28`. The bounded isolated [harness](harness/run.py)
  records exact app paths and uses separate profiles.

## Findings and limits

The initial fixture reached FreeCAD's undo-count cap; clearing setup history made
the assertion meaningful. Imported source changes can cause a coordinated native
host undo record, so the ownership check now verifies actual authored host flags
remain unchanged and source Undo/Redo restores geometry. Initial logs are retained:
[undo cap](initial-undo-test.txt), [imported transaction](initial-imported-undo-test.txt).

The expanded staged run passed 34 of 40 tests: [log](expanded-tests.txt). Four
failures reproduce at the same assertions in the unchanged installed baseline:
Bodies Only close/cleanup and shared-history picking, plus fading independent-view
pixels and unavailable-draw-path rows. Two visibility tests now reach old assertions
that opening a hidden branch in another view should reveal it; those expectations
conflict with the newly approved inherited hiding. The unchanged baseline fails
those cases earlier because it forcibly reveals the selected root. Therefore all
six are not claimed to be identical baseline failures. See
[baseline result](baseline-display-result.json) and [log](baseline-display-tests.txt).
These broader regression cases remain recorded for migration/follow-up; this is
not a claim that the full application suite is clean.

The first installed run, concurrent with the screenshot process, passed 34 checks
and hit two missing-active-MDI-window errors in existing isolation tests:
[result](initial-installed-result.json), [log](initial-installed-tests.txt).
The screenshot assertions passed, but its process reached the bounded cleanup
timeout afterward. A process inventory confirmed no FreeCAD process remained
before sequential reruns. Final installed and fresh-process results above are
from sequential runs. No production change was made to mask these initial errors.

The first fresh-process check invoked the assembly selector before the newly
opened file had bound to the panel: [initial result](initial-fresh-process.json).
The verifier now drains queued GUI events and refreshes before invoking that
guarded action. Only this fresh-process helper changed after the 36-case runs;
the script build and nine-file hash checks were refreshed, and the installed
helper then passed. Production modules and the 36 test methods were unchanged.

## Publication

Delivery is committed on `codex/freecad-1.1.4-baseline` and pushed to the configured
Croft-Labs origin. The final chat records the verified commit. The unrelated local
`project.previewfirst.json` is excluded.
