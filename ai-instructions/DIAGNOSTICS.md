# FreeCAD Plus error logs

Owner request, December 4, 2026: persist enough context that reporting a problem
can be as simple as “look at the error log.” Detailed reporting belongs in Plus
workflows; untouched native workbenches receive basic reporting only.

## Finding the current session

The installed **FreeCAD Plus 2.0.0** shortcut uses this directory:

`C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/logs/diagnostics/`

Read `latest.json` for the most recently started session's JSONL path. Each line
in `errors-<UTC time>-<process>-<session>.jsonl` is one structured event. Inspect
that session and its `.1`/`.2` rotated files; for a problem before the last restart,
inspect the previous session files too. Multiple running instances have separate
files. The existing `../owner-launch.log` remains available as raw native output,
but the launcher replaces that raw log on restart.

For other launchers, diagnostics use a `diagnostics` subdirectory beside the
configured `--log-file`. Without a native log, they use
`App.getUserAppDataDir()/FreeCADPlus/logs`. The GUI Python console can read the exact
current path without changing the model:

```python
from freecad_plus import diagnostics
print(diagnostics._service.path if diagnostics._service else diagnostics.last_failure)
```

After an application update, restart FreeCAD Plus once to load the recorder.
Do not reload edited modules into an owner session with an open feature task.

## What is recorded

Surface patches report `PatchError` with the owning document and feature.
An incomplete direction in a rectangular sketch pattern is pending input.
A solved direction can still be drawn. Failed submissions and invalid
dimensions remain reportable. For cross-file topology warnings, test a
saved, reopened child with at least four nested patterns. Exercise both
the task selection outline and the Clone preview, then save and reopen.

The shared panel reports a validation issue once while it stays active.
Its section and the overall task status can both display the message.
Correcting the field and triggering the same issue again creates a new
record. The same issue on a different task also has its own record.

A missing Extrude target or an incomplete sketch pattern direction or
center during preview produces an informational `plus_task_input` event.
The input still blocks completion. An invalid pick or a failed submission
produces `plus_task_error`. For a controller submission, check
`context.action` for Apply, Done or Cancel and `context.section` and
`context.field` for the available input location. Each failed attempt is
retained. Native status adapters preserve caught exceptions as causes.

For a collection that failed to appear, check `collection_publish_failed`
and the warning dialog. A temporary lock followed by a successful save
records `collection_publish_recovered`. Both include the revision count,
attempt count and Windows error code when available. A code alone does
not identify the process holding a file.

Croft PLM workspace errors record the displayed error text, current page
and action name where available. The traceback distinguishes a snapshot
filename collision from a check-in validation failure.

- UTC timestamp, process/session identity, application version at startup.
- Affected document's full filename, internal name and label; unsaved documents
  explicitly have no filename. The active document is recorded separately.
- Identified feature's name, label, type, state, owner and up to 20 direct inputs.
- Plus task error, transaction/Apply operation, originating source location,
  Python exception/traceback when available, and the last 15 operation breadcrumbs.
- Known Plus error properties for Extrude, Revolve, Loft, Sweep, Helix, Boolean,
  Dress-up, Thicken, Plane, Measurement and derived/mesh/trim/transform geometry.
- Requested source filename for failed opens, imports and conversions, including
  failures before there is a document to identify.
- Native warnings/errors from the existing raw log and native invalid recompute
  states. Without a raw log, the Report View supplies new visible report output;
  its Python interface does not expose severity, so entries say `report` explicitly.
- Warning/critical message boxes and uncaught Python/main-thread/worker exceptions;
  preexisting exception hooks still run.

For `attribution: feature` or `document`, the identity is known. For
`active-context-only`, the current document is capture context, **not a claim that
it caused the error**. Native console messages cannot always identify an object.
Worker exceptions use the last GUI-thread snapshot instead of reading CAD objects
from a background thread. Recent operations are context, not proof of causation.

## Bounds and behavior

Logs are local; nothing is uploaded. No CAD geometry, document copies, frame-local
dumps or environment variables are collected. Error text and full file paths may
contain project information, so review logs before sharing them publicly.

Each session uses a 5 MiB rotating file with two backups. Startup prunes the
diagnostic directory to the 20 most recent matching files; a running session can
add two rotations. Concurrent active files may remain while Windows holds them
open. Records, tracebacks, pending console text and in-memory history are bounded.
For events outside the shared panel's validation path, the recorder suppresses
identical event and context pairs within 30 seconds. A later occurrence includes
the suppression count. Each written record flushes immediately.

Reporting failures are contained and exposed in `diagnostics.last_failure`; they
do not replace the modeling exception, change rollback or recompute geometry.
Startup failure emits one native warning. The recorder only inspects native object
error states after recompute; it does not run expensive shape validation, add
dependencies or modify documents. Existing Plus validation still controls acceptance.

This records reported errors, not every silently swallowed failure. It is not a
native crash dump or hang detector; a hard crash can omit the final messages, and
a blocked GUI cannot poll its native log. Absence of `session_end` indicates an
unclean or incomplete session, not a diagnosis of its cause.

## Cached sketch intersections

On restore and recompute the recorder reads PlusIntersectionSources for
native missing-element markers. A missing source raises a console warning
and a missing_intersection record naming the section and source sketch.
The warning repeats after repair if another deletion breaks the link.
This check reads link metadata and leaves the solver and cached points alone.

## Maintenance

Keep Plus tasks on `TaskStatus.setError` and shared transactions/Apply handling.
Add any new saved error-property name to `diagnostics.ERROR_PROPERTIES`. Use
`diagnostics.report(..., obj=feature, doc=document, operation=..., context=...)`
when the caller has better causal context than the shared hooks. Avoid logging
ordinary status hints as errors. Test with an isolated GUI profile and
`TestDiagnostics`; preserve owner files, settings and existing native error behavior.
