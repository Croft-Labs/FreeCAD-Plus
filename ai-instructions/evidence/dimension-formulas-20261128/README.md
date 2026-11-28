# Shared inline dimension formulas — November 28, 2026

Owner instruction: “approved. implement the inline formula editor and variable
autocomplete in all dimension fields, including Properties”. The approved native
Qt preview is companion session `4050ac55c7d0`, candidate fingerprint
`c89e1653a61c44a19a71300a2532003a95b1bec41d8c56199d452a5a7cfcb802`.
Chat approval is authoritative; tool approval state was not modified.

## Implementation and preservation

Shared length/angle controls provide multiline inline formulas, rounded results,
caret completion and fx/measurement/variables below the field. Native Properties
uses an expanding row with Enter/Escape and native Undo. Bound fields and existing
parametric recipes save native expressions with stable variable references and
entered units. Pending popup data stays in the parent operation's transaction.
Immediate Move remains an immediate placement edit. Counts, ratios, read-only
results, owner documents, settings, shortcut and unrelated work are preserved.

## Verification

The native `FreeCADGui` and script targets built successfully; `Stylesheets_data`
stages the theme-aware background. The initial broad staged suite passed 61 checks.
The final staged suite passes 15 checks, including all 14 new shared-editor tests
and native movement regression. All 66 final installed checks pass. The installed
results and verification of all 17 payload hashes are recorded alongside this
document. Tests use isolated settings and generated
documents; no owner model is opened or saved.

Coverage includes formulas in native-bound tasks, unbound native dialogs in empty
documents, Properties length/placement angle, actual native fx activation, row
growth, Enter/Escape, literal conversion, unit display, variable creation/rename,
pending sibling fields, save/reopen, recompute, Cancel/Undo/reset, modal viewer
measurement access and immediate Move. Existing sketch, measurement, pattern,
mesh, image, instance and sketch-plane unit regressions are retained.

Early checks caught and corrected lazy-transaction ownership, single-reference
preservation, wrapper lifetime and reset feedback. An exploratory 113-test run
also loaded imported test classes repeatedly; its unrelated reference-image mouse
anchor assertion was sensitive to the accumulated GUI layout. Final validation
uses explicitly named classes. Early source-overlay runs mixed startup-loaded
modules with edited source; final checks load the exact staged/installed payload.

## Actual interface

![Installed Properties formula](property-editor.png)

![Installed pattern task](task-inline-formula.png)

These are native working widgets. The prototype screenshots are separate from
the implementation captures. The installation manifest records rollback locations,
17 payload checksums, and protected settings/shortcut hashes. This is an update to
the existing development app, not a separately published release.
