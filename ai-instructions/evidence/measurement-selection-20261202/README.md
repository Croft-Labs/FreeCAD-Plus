# Measurement picking inside feature workflows — December 2, 2026

## Reproduction and correction

The owner reported an empty measurement geometry list when selecting an offset
plane and XY during Extrude. The unchanged installed app reproduced an empty
popup list for the shared selection-notification path: picks reached the parent
Extrude instead. Its popup listened only to Coin viewer events, and an earlier
parent sketch-region callback could consume those before the popup. History label
picks did not enter that viewer callback at all. See [baseline probe](baseline-probe.json).

The same reproduction exposed a second failure: native distance calculation for
the origin XY plane returned `Could not get shape`. Part's geometry handlers were
not registered for the App module that owns origin planes. The origin plane's
unbounded face also produced a meaningless area centroid for a default pick point.

The correction retains the existing approved measurement form and controls:

- The modeless dimension utility captures left-button viewer events before the
  parent's Coin callbacks, retaining native hit testing, occurrence paths and
  component-access checks. Its filter is removed when the utility closes.
- History label picks route directly to the open measurement utility. They do
  not clear or replace the parent's global selection or change its input list.
  Ordinary History behavior resumes after closing the utility.
- Repeated picks retain a reference once; Shift-click removes a matching input
  and does not add absent inputs. Remove/Clear remain available.
- Part supplies native distance/angle handlers for App origin geometry. Saved
  measurements keep native source links and recompute through the existing native
  dependency graph. Default origin-plane points use a finite point on the plane.

This restores the existing measurement workflow, using its November 28 approval
and the owner's established selection gestures. No new UI design or mockup is
introduced. Layout, icons, terminology, units, coordinate graphics, feature
geometry kernels, ownership and saved object identities remain unchanged.
See the [owning measurement specification](../../ui-ux-specs/TASK_PANEL.md#measurement-workflow--owner-approved-november-28-2026).
The separate pending feature-selection highlight preview is not implemented here.

## Native verification

Four new regression cases exercise real geometry and Qt clicks:

1. Origin XY/offset-plane distance, XY/XZ angle, finite annotation positions,
   no evaluation mutations, saved native links, source changes, Undo/Redo and reopen.
2. Actual History label clicks during Extrude and Plane creation, duplicate and
   Shift picks, Remove/Clear, copied measured length, unchanged parent inputs and
   global selection, and unchanged Cancel.
3. Actual viewport picks of both planes while Extrude is open, proof that its
   region picker receives no measurement clicks, Shift removal and restored parent
   picking after popup closure.
4. A pending saved/linked measurement committed with Extrude, live 10-to-14 mm
   source-plane movement, saved feature editing, popup/parent Cancel and reopen.

The source measurement suite passed 17 tests, followed by the fourth new case
passing separately. Early fixture corrections selected the History label column
instead of its left-hand visibility column and avoided reading a deleted task
widget after successful acceptance. Final installed validation passes **64 tests**
across TestMeasurements, TestExtrudeWorkflow and TestDimensionErrors, with zero
failures, zero errors and no exclusions. See [results](installed-result.json) and
[test log](installed-tests.txt). The earlier Sheet visibility test is outside this
selected suite; no claim is made that this unrelated known failure was corrected.

A separate installed process reopened the linked Extrude saved by these checks.
The measurement and extrusion both changed from 14 to 18 mm when the offset plane
moved, retained the origin XY link, and survived unchanged Cancel. See
[fresh-process result](reopen-result.json).

[Installed screenshot](installed-plane-measurement.png) shows the actual popup
collecting Plane and XY-plane001 with a 10 mm result while Extrude is active.
This is running functionality, not a prototype. Existing document-close visibility
observer diagnostics occur in both baseline and corrected runs; the assertions
above pass and this correction does not change that separate observer.

## Build, installation and reproduction

The existing native `Part` and `FreeCADPlusScripts` targets complete successfully.
Installed payload: Part.pyd, four shared Python modules and TestMeasurements.py.
All installed hashes match the build; Python sources also match. Rollback copies
are retained. Owner settings, launcher and desktop shortcut were hashed before
and after installation and remained unchanged. See [manifest](install-manifest.json)
and [build target log](build.txt). Restart FreeCAD Plus to load the native update.

The historical AGENTS validation path names a missing Windows user. These bounded
checks use the current installation's established external validation root at
`_temp builds/FreeCAD-Plus/validation/measurement-selection-20261202`, with synthetic
documents and isolated profiles. Owner documents and the owner's live session were
not opened, saved or closed. Generated runs are removed after evidence archival;
rollback files remain.

Included harnesses locate this repository from their own path. Build the targets,
then set `MEASURE_RUNTIME=build` and run `run.py tests` for source checks. Clear that
variable and run `run.py installed` for installed checks. Additional comma-separated
test names may be passed as the next argument. `run.py reopen <test-run-directory>`
checks the saved linked Extrude in a fresh process. `probe` records the original
diagnostic sequence (its old failures naturally differ after the fix). The direct
programmatic Gui.Selection notification in that probe is diagnostic, not the
user's routed History/viewer picker. The final chat records the verified pushed
commit. Unrelated `project.previewfirst.json` remains untouched.
