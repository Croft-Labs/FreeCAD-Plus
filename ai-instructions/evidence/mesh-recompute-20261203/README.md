# Mesh recompute independent of active component — December 3, 2026

## Cause and correction

`Meshed.execute` called the same `compute`/`normalize`/`source` path as interactive
selection. Both canonical-reference checks required the GUI's active component.
The private owner-supplied fixture reproduced two invalid meshes with “Edit a
component before using modeling geometry” on full recompute; activating each
owning component made its mesh valid.

The saved-feature execute path now passes `stored=True` through all mesh reference
validation, reusing `planes.canonical`'s established saved-reference contract.
It also passes the actual mesh as the consumer for History validation. Owner and
source links come from the feature. Geometry validity, owned-path and predecessor
checks remain. Interactive callers keep the default `stored=False`, so arbitrary
foreign picks are not admitted. No active component or document is switched during
recompute. Settings, source links, placement conventions, colors, executable
selection protections, feature identities and task controls remain unchanged.

This is a backend correction to the existing associative mesh behavior. No native
binary, schema, dialog, toolbar or preview workflow changed.

## Verification

Five new `TestMeshRecompute` cases exercise actual native meshes:

- Automatic source edits with another component active, file-level context, and no
  active document; active-document state stays unchanged.
- Meshes in two components updating together with a different document active,
  including a placed component and correct local mesh coordinates.
- Face and sheet sources, changed area, facet colors and unchanged saved recipes.
- Save/reopen, forced recompute outside component editing, source-edit Undo/Redo
  and stable mesh identity.
- Interactive foreign-source rejection, stored foreign-source rejection, invalid
  source error/mesh clearing and valid source recovery without activating its owner.

The [focused staged run](focused-result.json) passes all five tests; see
[test details](focused-tests.txt). The [broader staged run](staged-result.json)
passed 16 of 17 tests. The sole failure is the pre-existing
`TestMeshSettings.test_defaults_cancel_apply_and_new_task`: a programmatic rawValue
edit expects 0.025 but the existing control commits 0.08. It fails identically on
the unchanged installed evaluator ([baseline](baseline-defaults-result.json),
[trace](baseline-defaults-tests.txt)). It is not claimed as passing and was excluded
from final installed acceptance; no unrelated defaults behavior was changed.

The installed application passes **16 applicable tests**, zero failures/errors:
[result](installed-result.json), [log](installed-tests.txt). This includes the five
new cases, existing settings/advanced/history/picker tests, mesh colors and atomic
failure behavior, and both mesh-unit persistence tests.

A separate fresh installed session inspected a temporary copy of the owner's
fixture. Both saved meshes recomputed successfully with no component selected,
another component selected, and another file active. Facet counts were 1044 and
44 in each case; saved recipes/identities and the original file's SHA-256 were
unchanged. See [sanitized fixture result](installed-private-fixture-result.json).
The private CAD file, its geometry and inspection scripts are not committed.
The previously identified unrelated Sketch004 scope warning remains outside this
mesh correction.

## Build and installation

`FreeCADPlusScripts` completed ([build log](build.log)). Only
`freecad_plus/mesh_shape.py` and `TestMeshSettings.py` were installed, with rollback
copies retained. Source/staged/installed hashes match, and owner settings and
shortcuts were unchanged ([manifest](install-manifest.json)). No owner process was
terminated. Restart FreeCAD Plus to load the updated Python module; existing saved
meshes use it on recompute without a document migration.
