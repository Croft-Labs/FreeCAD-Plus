# Shared task-panel foundation — December 6, 2026

Owner authorized creating the library and migration plan, with no existing
operation migration yet. Subsequent clarification requires all applicable shared
components in every new Plus conversion at implementation, while existing
operations migrate individually. See [the contract and plan](../../SHARED_TASK_PANEL.md).

## Source scope

Added seven files under `freecad_plus/task_panel`, `TestTaskPanelLibrary.py`,
CMake source/install registration and the owning instructions/specification/plan.
No existing operation, geometry module, global renderer, startup hook, native
workbench, saved-feature class or installed file was changed. The pre-existing
untracked `project.previewfirst.json` remains outside this delivery.

The core package has no FreeCAD/Qt import or global registration. GUI controls
are explicitly imported and constructed by future operation adapters. No new
dialogs or controls appear in current workflows. Native rendering and gizmo
integration is a mandatory part of each later operation migration.

## Checks

- **33/33 tests pass**, no failures, errors or skips in an isolated installed
  FreeCAD Plus GUI process loading the new source package. The process exits 0.
- Core tests cover atomic collector replacement, stable order and Shift removal,
  single references, Apply/Done/Cancel, failure retention, context changes,
  duplicate-commit prevention after reset failure, resource cleanup, intentional
  display changes, handle expression locks, overlay/result separation, persistent
  inputs through solver/renderer failures, manual updates and geometry caching.
- Eight GUI tests exercise the reused Qt controls: section error placement and
  reveal, completion row, reference pickers, result-name draft preservation,
  formula/measure/variable tools and units, preview debounce/cancellation,
  multi-field section error aggregation and independent button validation.
- The initial harness's abrupt process-exit path reported a native abnormal
  termination after passing tests. Normal Qt shutdown resolves that harness
  issue; the final full suite finishes with a clean process exit.
- Standalone CMake configuration uses the real FreeCAD source-copy macros and
  module CMakeLists. Installation goes only into a disposable validation staging
  directory; package files are compared with source. This is a Python package
  registration check, not a full native application rebuild or installed update.
- `git diff --check` and a source-scope check accompany the final commit.

## Reproduction

With `src/Mod/FreeCADPlus` on `PYTHONPATH`, run
`python -m unittest TestTaskPanelLibrary -v` for the 25 non-GUI tests; the eight
GUI cases are skipped in that mode. For the full suite, start a disposable
FreeCAD GUI process with isolated user/data settings, put the source package on
its import path and set `FREECADPLUS_TASK_PANEL_GUI_TESTS=1` before loading the
test module. Tests create and close only their own synthetic documents.

The development checkout's adjacent `task-panel-library-validation` directory
contains the isolated runner, native result/log and CMake staging project.

## Limits

This establishes reusable library behavior, not operation-level acceptance.
No owner document, current operation UI or installed app was updated. Real
operation rendering, native handle placement, exact palette review, geometry,
Undo/Redo, saved expressions and save/reopen must be verified during each
operation migration against its approved preservation contract.
