# Persistent diagnostics — December 4, 2026

## Owner authorization and result

The owner requested integrated local error reporting with affected file identity,
detailed coverage for developed Plus workflows, and basic high-level native
coverage. The existing launcher had a raw `owner-launch.log`, replaced on each
launch, with no dependable document/feature attribution. The new recorder keeps
structured session logs alongside that raw log. No new visible workflow or
approval dialog was added.

See [DIAGNOSTICS.md](../../DIAGNOSTICS.md) for the installed log directory,
attribution rules, retention bounds and limitations.

## Implementation

- `InitGui` installs `diagnostics` before other Plus GUI initialization.
- Shared `TaskStatus`, transaction, Apply and Components-panel exception handling
  supply Plus messages, operation context and tracebacks without changing errors,
  rollback, delayed field validation or geometry.
- The observer records known Plus error-string properties with owning objects;
  recompute checks inspect native invalid states without shape validation.
- Failed file opens/import selection/conversion explicitly record source paths,
  including failures before a document exists.
- A timer reads bounded chunks of native warning/error output. Without a native
  log, Report View output supplies basic fallback reporting. Warning/critical
  dialogs and uncaught Python exceptions are recorded; prior hooks are chained.
- Records include owning and active documents separately, feature metadata,
  limited direct inputs and recent operation breadcrumbs. Worker errors use a
  cached GUI-thread document snapshot.
- Unique per-process/session JSONL files rotate, retain prior sessions and flush
  each write. Repeated messages are suppressed. Logging errors cannot replace
  a modeling exception. Startup logging failure reports through the native console.

## Verification

The final staged and installed suites each pass **50 tests**, zero failures/errors:
[staged results](staged-result.json), [staged tests](staged-tests.txt),
[installed results](installed-result.json), [installed tests](installed-tests.txt).

The 11 new diagnostic cases cover real task error/traceback capture, Unicode
filename/label attribution with another file active, actual failed Plus and native
recomputes, transaction rollback, multiline/unterminated/truncated native logs,
real Report View output, rotation, repetition suppression, retention, simulated
disk failure, exception-hook chaining/background capture, startup idempotence,
warning dialogs and invalid file opens before document creation.

Existing shared TaskStatus, dimension error timing, feature visibility, mesh
recompute and assembly activation suites pass in both runtimes. These exercise
Cancel, Undo, saved/reopened state and activation notices with recording enabled.

Separate fresh-process runs verify startup logging, real native console capture,
clean session closure, retained affected-file errors after restart, unique session
paths and the new `latest.json` pointer:
[staged write](staged-restart-write.json), [staged read](staged-restart-read.json),
[installed write](installed-restart-write.json), [installed read](installed-restart-read.json).

During validation, native Windows CRLF needed normalization in multiline messages,
and the optional GUI-context lookup initially suppressed the startup event before
any workbench existed. Both are fixed and covered by the final tests. A restart
fixture incorrectly assumed `App.saveAs` retained `.cadprt`; native save uses
`.FCStd` here, so the assertion now checks the actual `Document.FileName`.

Tests use isolated profiles and synthetic documents. No owner CAD document was
opened or changed, and no live owner process was closed or reloaded.

## Build and installation

`FreeCADPlusScripts` builds successfully; CMake lists the new module and test for
build and installation. This is a Python script update, with no native kernel
rebuild. Eight payload files have matching source/staged/build/installed hashes:
[source hashes](source-hashes.json), [installation manifest](install-manifest.json).
The installer gates on passing staged checks and preserves rollback copies.

Owner profile settings and desktop shortcuts are hash-identical before/after.
The existing `FreeCAD Plus 2.0.0.lnk` still targets `Launch FreeCAD Plus.bat` in the
same runtime directory; its launcher still configures the owner profile and raw
native log. Restart the owner application once to load the new recorder.

Source, regression tests, operational guidance and evidence are committed to the
configured origin branch; publication verification is recorded in the task chat.
