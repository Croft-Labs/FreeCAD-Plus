# Collinear fillets and failed-preview highlights

Approved, implemented and installed December 6, 2026. The owner explicitly
approved implementation/testing/installation after reviewing the three selection
cases and persistent error highlights. The owning [task specification](../../ui-ux-specs/TASK_PANEL.md#selection-driven-collinear-fillets--approved-december-6-2026)
records the workflow and exact preview identity. No approval state was written
on the owner's behalf.

## Implementation

- `fillet_continuation.py` recognizes straight convex ridges between planar
  supports and their unique collinear continuation across a step. Selecting the
  shallower ridge carries its exact circular cross-section through the adjoining
  segment. Selecting both has the same effect regardless of order. Selecting
  only the upper segment retains the native local blend. No edge/face identifiers,
  fixture lengths, coordinates or radii are hardcoded in the production detector.
- The profile is an analytic tangent circular arc extruded along the chain and
  subtracted from the source. Support-face footprint checks reject excessive
  radii; the final result must remain one valid solid and pass BOP checks.
  Unaffected explicitly selected edges can use the native fillet afterward.
  Conflicting chains or adjoining selections changed by the cut report errors.
- Native faces/all-edge selection, Chamfer, concave/unsupported ridges and ordinary
  fillets retain their evaluator. No perpendicular edge is silently added.
- New features store hidden `DressUp_continuation = CollinearProfile1`.
  Existing features without that property evaluate as `Native`; editing/Cancel
  cannot silently upgrade their geometry. A committed legacy edit records its
  Native recipe inside the existing transaction. References, formulas, owner
  frames and shared geometry naming remain on the established feature pipeline.
- `DressUpTask.show_input_highlight` draws collected edges independently of
  successful evaluation and while automatic recompute is off. List refocusing
  retains these highlights. Clear/removal/Cancel clean them up; failed evaluation
  cannot accept a stale result. Existing style, visibility rules, axes and other
  controls are preserved.
- CMake source/install inventories include the helper and regression module.
  This is a Python-only delivery; no native binary rebuild was needed.

## Verification

- **32/32 installed regression tests passed**: 12 continuation/persistence/UI
  tests, 15 existing combined dress-up tests, and five existing selection tests
  including a real viewport pick, connected/tangent selection and queued Cancel.
  See [test log](installed-tests.txt) and [summary](verification.json).
- Source testing initially exposed two test-fixture mistakes (Compound mass
  access and an omitted explicit target for Use all edges). Both were corrected;
  the final installed grouped run is clean. No application failure is excluded
  from that count.
- **18/18 private-model cases passed** in both source and installed execution:
  lower only, both pick orders, upper only, opposite side, and both sides, each
  at 0.10, 0.50 and 1.00 mm. Results pass solid validity and BOP checks. The three
  continuation selections have identical volumes at each radius.
- Actual installed task screenshots verify all three selections and persistent
  orange input highlights after an actual excessive-radius failure. These use
  the production evaluator, not the preview fixture or injected errors. Visual
  inspection matches the approved task arrangement and selection treatment.
- Fresh-process reopening of a privately saved validation copy passes explicit
  recompute, BOP validation, shared editor opening, persisted recipe and unchanged
  Cancel. The original owner file's SHA-256 remains unchanged.
- Source, build-directory and installed hashes match for all four payload files;
  owner profiles, launcher and desktop shortcut hashes are unchanged. Rollback
  copies are retained. See [payload hashes](install-hashes.json).

The private CAD fixture and its screenshots remain in the installed runtime's
`validation/fillet-continuation06` directory; they are not published in Git.
`i1` contains installed tests, `i2` actual model/UI verification, and `r1`
fresh-process reopening. The original model and the running owner process were
never edited or reloaded. Restart FreeCAD Plus after saving work to load the
installed Python modules.

This validates the supported planar, straight, unambiguous continuation and
the scoped regression suite. It does not claim arbitrary curved-support blending
or a clean full-application suite. Old saved dress-ups intentionally retain native
behavior; recreate a feature to opt into the new selection-driven recipe.
