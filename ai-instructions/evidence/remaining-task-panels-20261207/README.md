# Remaining Plus task-panel migration — December 7, 2026

Implemented the owner-selected remaining-workflow table using the shared library.
Primitives and Loft guide curves are deliberately excluded. This continues the
owner-authorized migration; it does not authorize new solver behavior or unrelated
visual changes. Existing owner documents and the running application session were
not used as test fixtures, closed, or restarted.

## Scope and native preservation

| Workflow | Shared integration | Native behavior retained |
|---|---|---|
| Shell | Footer, sections/errors, formula thickness, face collector, fuchsia preview and persistent input edges | Thickness evaluator/save, Body routing, thickness handle, native options |
| Clone / Extract | Source collector, result names, lifecycle, blue faces/contrasting edges, overlay/final selector | Ownership, associative sources, joined/disconnected-surface validation and save |
| Sketch Symmetry | Shared geometry picker, footer, section errors, purple preview, persistent inputs, sketch workflow lifetime | Native C++ geometry generation, axis/point picking, constraints, deletion, apply and Undo |
| Create/edit instances | Sections, formula fields, footer, purple copied preview trees with real edges, final selector | Quantity/linear/grid/circular placements, shared definitions, edit identities and saved patterns |
| Move Components | Collector, formula fields, footer and purple faces/edges preview | Native movement methods, reference rules, Coin arrows/planes/rings and numeric transforms |
| Assembly constraints/joints | Collector, name, formula tools, footer and Apply/new-draft lifecycle | Native solver, bound properties, rollback, type-dependent visibility/enabling, user-entered names |
| Mesh From Shape | Source collector, sections/errors, authoritative compact dimension fields and footer | Tessellation engine, advanced settings, persistence and cancellation |
| Measurements | Source collector, errors, footer and dimension-popup integration | Native annotations, units, existing-measurement reuse and links; popup retains **Use measurement** |
| Reference Image | Sections/errors, formula tools and footer; expanded dimension rows fit the dock | Texture, attachment, anchor/calibration, placement, transparency, embedded image persistence |
| Appearance / face colors | Collector, sections/errors and footer | Existing face highlight, appearance preview, source-owned Undo and saved materials |
| Variables | Sections/errors and footer; explicit delegate flush | Existing expression/variable engine, pending drafts, rename and persistence |
| Missing-file search/recovery | Sections/errors and shared completion controls | Search/Stop, identity verification, explicit Use, folder persistence and recovery callbacks |
| Native Part naming/confirmation | Collector, naming, section errors, repeated Apply/Done/Cancel | Original Part command, transaction, result validation and history identities |

Specialized utility workflows retain their meaningful native actions. Recovery
has explicit verified-file Use; a dimension popup has Use measurement. Neither
invented a geometry preview or an unrelated Apply action. Existing counts remain
discrete controls. Instance expression metadata is restricted to the active
arrangement; its placement calculation is unchanged.

`NativePanel` is a composition adapter. It keeps original widgets, native bindings
and native execution callbacks. `geometry_picker` reuses native row data and native
eligibility/remove/clear handlers. `joint_panel`, `symmetry_panel` and `remaining`
contain the small operation-specific mappings. Preview styling affects temporary
nodes only. The Sketcher C++ change hands its already-computed symmetry geometries
to the Python presentation adapter; it does not replace the native symmetry math.

## Validation and installation

The native SketcherGui target builds successfully. Scoped Python compilation and
Git whitespace checks pass. The installed application uses the existing executable
and launcher with the candidate Sketcher module and scoped Python files.

**219 distinct regression checks pass across installed isolated runs.** Coverage
includes create/edit, invalid inputs, shared footer/picker behavior, formulas,
measurements/variables, failed-preview retention, native result topology,
Apply/Done/Cancel, Undo/Redo, saved/reopened features, assembly identities,
real viewport drag/point picks, and native Sketch Symmetry previews/picking.

Validation is split by workflow into fresh GUI processes and temporary profiles.
A combined early run exposed camera/UI-state-sensitive viewport tests and stale
full-height expectations for a scrollable parent panel. Camera animation was
removed from the drag fixture and the measurement test now checks the live shared
popup and preserved parent task. One Variables annotation-hit test still depends
on prior tests' UI state within its class; it passes in a fresh installed process.
The raw grouped result and its isolated rerun are retained, rather than reporting
a completely clean monolithic test run. No rendering/backend change was made to
mask that test-order limitation.

The final native-visibility/picker patch receives separate installed host/joint
and Sketch Symmetry regression runs. Actual installed captures exercise all 14
panel variants below. The test logs include expected deliberate-invalid-geometry
messages and native teardown diagnostics; passing assertions are not a claim of
zero diagnostic output.

Installation replaces **24 scoped files** (Python modules/tests plus SketcherGui).
The receipt verifies **136 other Python modules/executable** and the launcher and
desktop shortcut retain their hashes. A separate source ledger confirms 25
calculation/persistence and unselected workflow modules match the pre-migration
commit. Original replaced files are retained in the local validation rollback
folder. The owner process (23560) remains running; restart FreeCAD Plus to load the
complete update in that session.

- [Installed file and preservation hashes](install.json)
- [Preserved calculation and unselected-workflow sources](preserved-source.json)
- [Grouped installed results](installed-results.json)
- [Final installed adapter, viewport and capture checks](installed-final-results.json)
- [Unique installed test results](tests.json)

## Actual installed screenshots

Each image combines the native application viewport with the complete Qt task
form captured in the same running application. These are actual working panels,
not mockups. The views use disposable fixtures; no owner file is modified.

| Workflow | Screenshot |
|---|---|
| Shell | [Open](shell.png) |
| Clone | [Open](clone.png) |
| Extract | [Open](extract.png) |
| Instances | [Open](instances.png) |
| Move Components | [Open](move.png) |
| Assembly joint | [Open](joint.png) |
| Sketch Symmetry | [Open](sketch-symmetry.png) |
| Mesh From Shape | [Open](mesh.png) |
| Measurement | [Open](measurement.png) |
| Reference Image | [Open](reference-image.png) |
| Appearance | [Open](appearance.png) |
| Variables | [Open](variables.png) |
| Missing-file recovery | [Open](file-recovery.png) |
| Native Part / Compound | [Open](compound.png) |

## Future edits

The standing [shared-library contract](../../SHARED_TASK_PANEL.md) applies to every
future feature edit. New Plus conversions adopt all applicable shared components
at implementation. Existing operations migrate only within owner-authorized scope.
Preserve calculations, identities, persistence, camera/navigation and all rendering
that the owner has not explicitly asked to change.
