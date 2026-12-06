# Extrude shared-panel migration — December 6, 2026

## Scope and authority

Owner requested: finish the Extrude migration, test and install it, preserve the
existing calculations and leave other workflows unchanged. Preview-first was
explicitly suspended for this migration only. Earlier review `4384377ec737` was
a visual prototype, not installed functionality or authority for other changes.

`extrude_task.show()` now constructs `ExtrudePanel`. The old `ExtrudeTask` class
remains the base for eight sibling tasks. Its only supporting extension is an
overridable presentation factory whose default is the original `ExtrudeDisplay`.
No sibling workflow is converted. `extrusion.py`, native geometry code, saved
feature/proxy identities, expressions, reference resolution and transaction/save
implementation are unchanged.

## Implementation

- Shared ordered geometry collectors, canonical formula editors/units registry,
  existing result names, collapsible sections and section-local yellow errors.
- Shared lifecycle controller with bottom Done/Apply/Cancel. Apply saves through
  the existing atomic backend, then clears references, queued picks and names.
  Failed validation/geometry retains drafts; Cancel never undoes successful Apply.
  Edit preserves feature identity. Visibility sessions rebase at committed state.
- Shared preview cache/debounce; presentation/focus changes do not reevaluate.
  Formula typing stays a draft until blur/confirmation. Manual mode clears stale
  geometry; Update preview explicitly evaluates. Final-result mode has no tool fallback.
- Native Part Inventor geometry and BRep boundary edges, independent persistent
  input overlay, blue/green/red operation palette and yellow/dark-yellow Add target.
  Source appearance properties are not rewritten. A real Coin Translate1Dragger
  drives the same dimension field through `DimensionHandle`, including reverse,
  symmetric/two-sided scaling and expression/measurement lock guards.
- Shared context/resource guards; observer, preview and handle cleanup, including
  document-close teardown without reapplying display paths to a dying view.

## Validation and installation

- [48 installed migration/library checks](installed-tests.txt): 15 native Extrude
  integration tests plus 33 shared-library checks; zero failures/errors/skips.
  Includes geometry equivalence, selected-input persistence, focus/cache/manual/off
  modes, failure without final fallback, actual viewport mouse dragging, formula/unit errors,
  repeated Apply/Done/Cancel, names, Undo/Redo, in-place edit, save/reopen,
  appearance/cleanup, document close and sibling-class isolation.
- [56 installed existing Extrude checks](legacy-installed-tests.txt): solid/sheet
  geometry, taper, reference ends, variables/property-measurement links, native
  commands, downstream references, external ownership, names/identity and persistence.
  Zero failures/errors/skips in the selected suite. One previously documented
  unchanged-baseline visibility test is excluded:
  `TestSheetExtrude.test_curve_visibility_and_revolve_scope`; see
  [prior baseline evidence](../taper-reversal-20261202/baseline-visibility-failure.txt).
- Existing UI tests now wait for the shared debounce, check errors in their owning
  section, and exercise the eagerly constructed shared formula editor. The draft
  typing check exposed and corrected premature preview updates before delivery.
- CMake script packaging/build/install passes. [Installation manifest](install-manifest.json)
  records source/staged/installed matching hashes for 13 scoped Python/test files.
  Backups remain under `FreeCAD/extrude-library-preview/installation-backup`.
- Installed runtime: `__Apps/_temp builds/FreeCAD-Plus/app`. The desktop
  `FreeCAD Plus 2.0.0.lnk` still targets its original launcher with unchanged
  arguments and working directory. No native binary rebuild was needed.
- [Preservation hashes](preservation.json) confirm 17 backend and sibling files
  match both the pre-migration commit and installed files (normalized line endings).
  Part and PartDesign native source have no changes.
- Actual installed viewport captures: [New solid](new-view.png), [Add](add-view.png),
  [Subtract](subtract-view.png), [Final result](result-view.png), [Sheet](sheet-view.png),
  [Failure](failure-view.png), and [native application](add-app.png). All six viewport
  captures are pixel-identical before/after moving focus away from the collector.
  The final native draw correction uses separate face/edge export and a constant
  depth bias so sloped target surfaces cannot cover their dark boundary curves.
  These are working installed GUI captures, not the earlier prototype.

The combined library/GUI run also logs a deferred `variable_ui.Formula.grow`
callback after a test widget has been deleted. It does not fail the suite or occur
in the separate capture-only process; that shared source file was not changed.

The owner process was not restarted or hot-patched. Save work and restart Plus to
load the installed modules. No owner project/settings or other workflow files
were modified. Hosted CI was not launched; these are local native GUI checks.
