# Preview focus preservation — November 28, 2026

Owner approval: “approved, implement the preview-focus fix”. Source baseline:
`660172f996`. This restores the existing deferred-input behavior; no layout redesign.
Native focus-event traces and interaction tests verify the behavior directly.

## Cause and fix

Two independent background operations could commit a draft while typing:

- Dimension-action setup moved the focused quantity field into the formula editor.
  Qt reparenting delivered a Tab-focus-out event, moved focus to Reverse and emitted
  the field's commit signal. Defer wrapping while the field or its child editor has
  focus. Queue another scan after genuine focus-out, so controls still get attached.
- A delayed document-activation watcher update could execute after a task opened.
  It temporarily focused TaskView, triggering a commit even if the field stayed
  visible. Skip watcher updates with an active task; outside tasks, relocate focus
  only when the watcher containing it is actually being hidden. Preserve the existing
  protection against switching MDI views when a focused watcher disappears.

The traces show both paths independently: [dimension setup](dimension-setup-trace.json)
and [native watcher](watcher-trace.json). Fixing either path alone left the other
reproducible. The final change addresses both without suppressing real focus-out,
weakening the original test or delaying user input with an arbitrary longer sleep.

The regression explicitly scans while a field has an uncommitted draft. It checks
focus, text, parent, commit count, preview count and deferred action attachment.
Genuine focus-out commits once; manual mode waits for Update preview; Cancel leaves
the document unchanged. The original failing test remains intact.

## Verification

The native GUI and scripts build successfully. The 82-check staged regression covers
Extrude, Revolve, Loft, component naming, inline formulas, Properties and task entry.
81 passed initially; one navigation fixture still expected the menu before Reference
image was added. Both stale exact-list expectations now include that already-existing
action, and the complete navigation case passes on rerun. All 82 covered checks pass
across these runs, with no outstanding product failure.

All 20 final installed checks pass: both focus tests, all inline-formula tests and all
task-entry tests. See [installed results](installed-result.json) and [test log](installed-tests.txt).
The native GUI library and three Python/test files match the checked build. Owner
profiles and desktop shortcuts are unchanged; rollback copies are retained outside
the repository. Existing installed-app files were replaced only with no owner
FreeCAD session running. No release packaging or separate app clone was created.

The established external build/validation location is used because the historical
GAMING-PC paths are unavailable. Generated profiles and fixtures are removed after
archiving. Harness scripts expect the workspace's `preview-focus-validation` folder.
