# Component panel restore timing — December 4, 2026

The owner requested troubleshooting of an assembly that reported an imported-file
identity mismatch and a `NoneType.getActiveObject` exception while opening.
Read-only inspection confirmed that the assembly and four dependencies have valid
saved identities. The same graph validates after native loading, and full
recompute/shape checks report no invalid features or non-null shapes.

## Cause and correction

Native document restoration pumps GUI events before XLinks are resolved. The
Components panel's scheduled refresh validated that incomplete graph, producing a
false import-identity error. Hidden dependency documents briefly became active
without a 3D view; the panel then tried to read their editing context from `None`.

The panel now defers refresh until native restoration finishes and retries with
its existing single-shot timer. It preserves the displayed context during loading.
Its current-context lookup accepts only a ready document with a usable 3D view.
Actual graph validation is unchanged; mismatched or missing saved imports still
raise errors once a document is ready. This is an internal readiness correction,
without a new UI, changed workflow or document migration.

## Verification and delivery

- The owner-file baseline reproduced the identity error while `doc.Restoring`
  was true, followed by the missing-view exception. The restored five-file graph
  passed validation before and after forced recomputation. No file was saved.
- Regression tests exercise refresh during actual native restoration, an active
  hidden document, and genuine identity corruption after loading. Against the
  previous installed panel, both timing tests fail and the corruption check passes.
- All 12 native opening/context tests pass in the staged and installed app,
  including saved context, hidden imports, multiple definitions, new component
  windows, recovery, geometry/visibility preservation and the new regressions.
- The installed owner-file check opens all five files without either reported
  error. Feature-state and non-null-shape checks pass before and after forced
  recompute. SHA-256 checks confirm all five project files remain unchanged.
- Two Python payloads match source/build/installed hashes. Owner profile,
  launcher and desktop shortcut hashes are unchanged. Rollback is retained under
  `validation/rid-relay-20261204/rollback` in the established runtime root.

See [validation summary](validation-summary.json),
[baseline regression results](baseline-tests.txt),
[staged tests](staged-tests.txt), [installed tests](installed-tests.txt) and
[installation manifest](install-manifest.json).

The private assembly, geometry, dependency identities, filenames and diagnostic
tracebacks are not published in this repository. The public reproduction uses
synthetic documents in `TestSinglePartOpen`; private audit results remain local.
Generated runtime checks use isolated profiles under the existing dgium runtime
because the historical GAMING-PC paths in AGENTS.md are unavailable. Processes
have a 90-second inactivity timeout and a 240-second hard deadline.

`FreeCADPlusScripts` copies the two Python files; no native compilation is needed.
Restart FreeCAD Plus to load the corrected panel. Publication is the focused
implementation commit on `codex/freecad-1.1.4-baseline`, verified on `origin`.
