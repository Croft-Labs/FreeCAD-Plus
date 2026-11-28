# Measurement workflow — November 28, 2026

The owner explicitly approved implementation of the complete measurement workflow:
units, viewer selection, variables, and History grouping. The approved native Qt
proposal is companion session `e68669a6fe0c`, fingerprint
`49c406996a3ecf42894cf3eeb11f19f0195dd0f96798510ef2144265247bee15`.
Chat approval is authoritative; companion approval state was not impersonated.

## Behavior and implementation

Plus Measure uses Done / Apply / Cancel below the selection and result controls.
Apply saves and resets; Cancel retains previous Apply results. Compatible units
are stored on each native measurement and used by annotations and History labels.
Measurements belong to the active component. Multiple rows form a collapsible
virtual History group without changing native object identities or dependencies.
History provides edit, visibility and guarded deletion.

Length and angle task controls have measurement and `{}` actions. The modeless
measurement utility intercepts viewer clicks, including native saved annotation
hits, without delivering them to the parent task. Use can copy a quantity or keep
an explicit native expression. The variable picker filters existing VarSet fields
by physical dimension. Manual input clears the reference. Native bound controls
and Plus recipe adapters preserve expression links and presentation units.

Pending saved measurements share the owning operation's transaction. Cancelling
the parent creates no orphan; Undo removes both. Detached native calculation
reuses Measure geometry handlers without opening a temporary document, preserving
the parent's active transaction. Native types cover distance, free picked-point
distance, length, angle, radius, area, position and center of mass; exact solid
volume uses the native generic measurement view with an OCCT volume proxy.
Classic task presentation remains available through the existing UI mode setting.

Component schema 10 admits native measurements and VarSets into component History.
Schemas 1–9 remain readable; existing IDs, mm/degree storage, imported-file identity,
and original geometry kernels are retained. Recipe links use typed hidden native
input properties so the native dependency graph orders recomputes. Missing sources,
incompatible units, invalid results, range violations and cycles block acceptance.

## Validation

The native Measure, MeasureGui, FreeCADGui and FreeCADPlusScripts targets build.
Integration checks cover each calculation type, saved/reopened units, real native
annotation clicks, parent selection and transaction preservation, Apply/reset,
History grouping/collapse, cancellation, linked variables, pattern/mesh/sketch
recompute, native bound fields, and atomic pending measurement save/Undo.

The initial broad 140-test invocation repeated imported fixture classes, producing
three file-identity/export collisions. Explicit class selection eliminates those
harness collisions. The missing-source error found in an early run is fixed. The
subsequent broad 87-case run passes 84, with three viewport tests depending on prior
window/layout state. A sketch drag failure also reproduced on the unchanged app.
The shared action scanner was narrowed to feature dimensions, preserving native
display/grid controls. Hit tests now wait for their task layout and screenshot
viewport restoration before generating clicks, retaining all original assertions.

The final focused staged run passes all 22 measurement and mesh checks. The installed
app passes all 38 measurement, unit, mesh, image-recipe and instance-recipe checks.
Each of the three native viewport cases then passes in its own clean installed
profile: image anchor, sketch source drag, and linked-pattern group icon. Thus all
41 distinct installed checks pass; the long combined GUI run remains order-sensitive
and is retained as bounded evidence, not reported as an all-green suite.
All 14 measurement checks pass again after the final themed panel background
correction; see `installed-final-measurement-result.json`. The screenshots below
are from that final installed run.

Actual installed screenshots: [Measure](measurement-task.png),
[Apply reset](measurement-reset.png), [History](history-measurements.png),
[dimension buttons](dimension-buttons.png), [viewer reuse](viewer-measurement.png),
and [variables](variables.png). These run real geometry and persistence, unlike the
earlier [approved proposal](preview-approved.png).

## Delivery

Forty-one payload files were installed. See the installation manifest for exact payload hashes, rollback location and
protected owner-profile/shortcut hashes. The test launcher uses isolated profiles;
it does not open or save owner documents. Existing external runtime/build locations
under `dgium/Documents/__Apps/_temp builds/FreeCAD-Plus` are retained. This is an
update to the existing local development app, not a release or packaging claim.

`run_tests.py` launches the existing build by default; set `PLUS_RUNTIME=app` and
`PLUS_TEST_EXACT=1` to run the installed modules without source-path overrides.
Pass explicit unittest class or method names to avoid importing fixture classes twice.
`install.py` performs guarded, hash-checked installation and records rollback files;
it requires the application to be closed. The companion's chat approval is recorded
in `owner-approval.json`, independently of its tool approval state.
