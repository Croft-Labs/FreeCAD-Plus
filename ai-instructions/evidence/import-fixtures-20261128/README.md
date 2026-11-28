# External modeling import fixtures — November 28, 2026

Owner requested repair of the three import-fixture errors identified during feature
result naming. Baseline: `a0971d8ccb`.

## Cause and repair

The Extrude, Revolve and Loft source fixtures each included a default component
called `Part001`, which collided with the host's default component. Catalog import
correctly refused them before the intended external modeling assertions could run.
Extrude's separately created unused definition had a unique label, but its catalog
still included the conflicting default component.

Give each source's default component an explicit distinct label before saving and
importing. Preserve the existing ownership, recompute, identity, Undo, persistence
and geometry assertions. No application naming rules or import implementation change.
Only the three test modules are updated in source, staged build and installed app.

## Verification

- Before repair: all three selected tests reproduce the duplicate-name error.
- After repair: all three pass against the native runtime.
- Broader affected classes plus component-name checks: 62 of 63 pass, with no errors.
  All 12 component-name tests pass, including atomic collision rejection, nested
  imports and reverse-importer name validation.
- One separate test, `test_shared_task_prefill_blur_manual_and_cancel`, fails its
  keyboard-focus/revision assertion (`2 != 1`). It also fails using the unchanged
  installed test module, with the test window explicitly activated. This is a
  reproducible baseline limitation outside the three requested import fixtures.
  The subsequent approved [preview-focus repair](../preview-focus-20261128/README.md)
  resolves it without weakening or skipping its assertion.
- Final installed checks: all three repaired tests plus fresh-process reopening
  of persisted local/downstream and external extrusion fixtures pass (4/4).
- All three source/build/app test-module hashes match. Owner settings and desktop
  shortcuts remain unchanged. No native rebuild or application logic change needed.

The logs retain separate baseline, source and installed results. The harness uses
isolated profiles and generated documents in the established external validation
directory. Generated fixtures are removed after evidence is archived; rollback
copies of the replaced test modules are retained separately. Harness scripts expect
to run from the workspace's `import-fixtures-validation` directory.
