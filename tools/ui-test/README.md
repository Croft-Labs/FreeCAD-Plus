# FreeCAD Plus UI checks

Run the harness with Python 3 and the GUI executable you want to verify. On
Windows, the working copy includes a Python executable beside FreeCAD Plus.

```powershell
& "./bin/python.exe" "./tools/ui-test/run.py" "./bin/FreeCADPlus.exe" --smoke
```

Each run launches a separate GUI process with fresh preferences, a temporary
profile, and disposable CAD documents. Qt sends mouse and keyboard events
inside that process and leaves the system pointer available. The process exits
after the checks. Start with `--smoke`, which opens the native File menu and
dismisses it with Escape. Omit `--smoke` to run the save checks.

Pass `--components-batch` to run the File menu smoke check and exercise batch
visibility and deletion in the Assembly and History tabs. The run checks
mixed visibility, retained selection, cancellation, and confirmed deletion
using disposable components. It captures both confirmation dialogs.

Pass `--reference-crop` to exercise all four viewport crop handles, pixel
margins, automatic trim, Cancel, Undo, Redo, and Reset after reopening a
disposable part. The check compares the original and retained pixels in model
coordinates, including on a flipped attachment.

For the P-51 modeling check, pass the current `P51D-72-OML - Wingspan Reference.cadprt`
checkout to `--p51-copy-of`. The harness copies it before opening FreeCAD, displays
its own pointer, and targets a construction line in the fuselage side-contour sketch.
Pass the working profile's `user.cfg` to `--appearance-from` to use its theme in the
disposable session. The import copies the theme and Qt styles, theme accents,
view background colors and modes, and sketch and line colors so geometry
remains visible against the background. FreeCAD uses the view background for
selected tabs. The harness applies those settings after project setup, leaving
the disposable catalog configuration and navigation settings in place.

Use `--p51-copy-of <OML.cadprt> --p51-point-roundtrip` with the 76-constraint
P-51 fuselage side contours fixture. The harness frames Edge 28 and edits its
existing middle point from Straight to Smooth via the viewport menu. It checks
the anchors, handle symmetry and constraint records, saves with File > Save,
closes, reopens from disk and checks the point menu and panel again. Only the
disposable copy is written. No constraints are removed or spline geometry seeded.

Add `--p51-splines` to verify single-click selection, explicit editing,
tangent handles, straight spans and their joins. The
harness seeds an editable spline and clears pre-existing redundant constraints
in that copy before sending GUI input. Use `--plm-startup configured --fixture
<cadprt>` to create a disposable catalog and exercise launch, the document-tab
plus button, and latest-only ordering by Last Edited in Recent Files. The
`--plm-startup unconfigured` and `--plm-startup unavailable` runs check the
Start fallback without a live catalog.

Add `--p51-first-project` to a configured PLM run with the saved P-51
`.cadprt` as its fixture. The harness copies the file, checks in a disposable
assembly containing it, and starts with an empty Projects list. It cancels
the first New Project dialog, then creates the project through the dialog
and verifies the pinned assembly and model, the Last Edited columns, and
the Recent Files ordering after reopening the model. It also runs the File
menu smoke check.

Run `--hidden --plm-startup configured --plm-project-actions --fixture <assembly.cadprt>`
with a saved assembly and its single relative child. The disposable catalog
starts with a V00-B project assignment, a V00-C root and a superseded child.
The run checks **Latest at all levels**, **As saved**, a historical revision,
the component list and the BOM. Add `--latest-child <later-child.cadprt>`
to supply a different archive of the same part. The test models V01-E
and V01-F and compares the opened files against their expected hashes.
It checks out the child and cancels and retries Check In. With a distinct
later child, it renames and saves the disposable child before check-in so
the assembly encounters a changed link timestamp. It opens the resulting
draft twice under Latest. An untouched read-only assembly must close silently.
An intentional parent rename must still prompt before discard. The check
verifies the original pins before continuing to release the new draft and
cancel the next revision dialog. It then checks out and checks
in the root, verifying both the new and original pins. All changes use
disposable copies.

To verify how the saved P-51 assembly opens, pass its top-level `.cadprt`
and retain the linked airframe at its saved relative path. The harness
copies both archives into its disposable catalog, opens the top-level
component from Projects, checks that it stays out of recovery and that the
native viewport frames the airframe, then closes the read-only tab. The
run directory includes the full window (`plm-p51-open.png`), FreeCAD's native
frame (`p51-viewport.png`) and `p51-view-diagnostics.json`. The check compares
the saved PNG's viewport pixels with that frame and verifies the framebuffer
was unchanged by capture. The diagnostics give the physical pixel rectangle
as x, y, width, height, the display scale and the scene dimensions.
For a light-mode regression run, add `--appearance-from <light-user.cfg>`.
The P-51 check records selected tab rectangles and the darkest and lightest
grayscale values in each label area in `selected-tabs.json`. A solid label
area fails the check. Inspect the full window PNG for text and contrast.

Use `ui.screenshot()` for main-window evidence. It reads the active 3D view
through FreeCAD's viewer and renders the surrounding controls separately.
Grabbing the whole window or the OpenGL widget directly through Qt can
introduce stripes before FreeCAD's queued redraw. Standalone dialogs and
individual controls without a 3D view can still use `grab()`.

For the sketch restore regression, use an assembly with the V01-F airframe.
The harness checks that the sketch intersections resolve through native
external geometry and fails on a Sketcher `cannot find subname` diagnostic.
`sketch-restore.json` records the loaded module and resolved links.

On Windows, pass `--hidden` to run FreeCAD on a private desktop. The
supervisor attaches the process to a Windows job before resuming it. The
job caps the process tree at eight processes, 3 GiB of committed memory and
25 percent of host CPU. The watchdog checks time, progress and available
host memory. For a source-overlay check, pass
`--module-path src/Mod/FreeCADPlus` to copy the module into the disposable
profile. The PLM workflow verifies that FreeCAD loaded it.

Use `--p51-plm-profile <user.cfg>` to open the current P-51 draft through
Croft PLM using a temporary copy of the configured catalog. Add
`--repair-p51-inlet` to rehearse the lower nose inlet edit on a disposable
checkout, including the save and measurements. For the authorized live
check-in, `--check-in-p51-inlet <revision UUID>` additionally verifies the
current base and the selected component before submitting a single draft.
Use `--smooth-p51-upper` with the same profile to rehearse the upper
fuselage and tail edits. The run checks the embedded gear-up reference
and measures the cusp at station J. `--check-in-p51-upper <revision UUID>`
checks in the verified edit against that live base.

Use `--p51-section-plan <sections.json>` with `--p51-plm-profile` to
attach the P-51 cross-section references and create mirrored native sketches
on a disposable checkout. The JSON maps each station letter to its image
filename, image width, thrust waterline, and ordered half-profile points in
BL/WL coordinates. Crop and orient each reference for its datum plane before
use. The harness verifies image placement, constrains both spline endpoints to
BL 0, and measures reflection and seam closure. A partial plan can be rehearsed.
`--check-in-p51-sections <revision UUID>` requires every labeled station
A through L on the drawing, which skips I, before checking in a live draft.

Use `--property-editor` to edit and cancel inline dimensions on a disposable box.
The check compares the dimensions with the recomputed shape and exercises
editor deletion during focus loss and recomputation.

Use `--spline-toolbar` to verify that the Sketch ribbon shows one enabled
**Create B-spline** button and opens a blank spline task in a disposable sketch.
Use `--p51-attach --p51-copy-of <OML.cadprt>` with the Station A fixture.
The harness links the copied OML under a disposable assembly and edits the
child in context. It verifies the existing support, cancellation, both pick
orders, Apply and Done, saving and reopening each changed attachment.
Both saved files must be under the run folder.

Use `--external-intersection` to check **External Intersection** (G, I).
The harness stays normal to the sketch plane. It picks actual vertices on
lines, an arc and cubic B-splines, including the far end of an end-on line and
the second edge of a Through points sketch. It also picks crossing edges,
checks the shared-vertex prompt and rejects a line 0.001 mm short of the plane.
In the disposable part it verifies the linked points after reopening, rotating
the fixture, translating its sources and editing individual line and spline
endpoints. The run folder includes the sketch and preview captures.

Use `--plane-methods` to exercise the nine New Plane choices with disposable
reference geometry. Covers both parallel-plane pick orders, invalid inputs,
preview, creation, save/reopen, editing, recomputation and sketch placement.

Use `--hidden --nearby-selection` for the mixed geometric/dimensional
sketch and right-click menu, including radius, ordering, hover, selection
and cancellation. Add `--image-label` or run it separately to exercise a
disposable reference image, Properties label synchronization, native Undo
and Redo, Result name edits and save/reopen. Both use isolated documents.

Use `--hidden --sketch-guide-priority` to check normal and construction
edges over the axes, a line and a point over the origin, and exposed guides.
The harness records the clicked subelements in `picks.txt` and captures
the overlapping sketch in `overlap.png` in its disposable run directory.

Use `--spline-creation` to place, drag, and delete draft entries in both modes,
verify the finished geometry, and cancel a draft. The snap fixture checks
the Through points default, endpoint and last-row deletion, the two-point
minimum, and list drags and buttons with live attachments. It checks the
Y-axis endpoint after reopening and then moves it into the interior,
saves and reopens again to check the alignment and the point order. Coin scene counts check that
draft markers appear during editing and disappear on finish, Apply and Cancel.
The normal view must retain the curve endpoints without control circles or
knot helpers. The check moves a through point before File > Save, then moves
it again before Ctrl+S. It checks the stored knots and poles after each reopen.
The same run checks custom point and handle colors, snaps to a line endpoint,
a line interior and a circle, then saves and reopens the sketch. It moves and
rotates the lines to verify coincidence, point-on-object, tangency and both
sides of an interior perpendicular join.

Use `--plm-startup configured --fixture <cadprt> --plm-checkout-readonly`
to open the disposable draft read-only and verify both responses to the
checkout prompt. Confirming opens the same revision as a writable checkout.

Use `--plm-startup configured --fixture <cadprt> --plm-save-snapshot` to
open a disposable assembly read-only, edit the child, and verify Cancel,
Check Out & Save, and Check Out, Save & Check In. The check verifies the
child's saved content, the revision created by check-in, and the assembly's
original pins.

Use `--plm-startup configured --fixture <cadprt> --plm-child-sketch` to
exercise a checked-out child inside a disposable saved assembly. The fixture
seeds the isolated catalog. The harness creates a five-point Through Points
spline, opens the child through the assembly, edits and saves it, and checks
the stored curve after reopening without check-in. At the default depth,
close with an unsaved child edit and choose Save on the child prompt. Repeat
with toolbar Save before leaving Sketcher. Compare the working bytes before
closing, and compare every spline pole after reopening. A view-only visit must
close silently. A real parent rename must survive child Save and prompt exactly
once. The test discards only that fixture rename and rechecks the child,
checkout, project pins and catalog revisions.

For nested assemblies, set `PLUS_NESTED_DEPTH` to `2` or `3` with the same
`--plm-child-sketch` command. Use `PLUS_NESTED_CLOSE=tab` for the document tab
or `PLUS_NESTED_CLOSE=all` for File > Close All. Allow `--timeout 175` per run
with the usual watchdog and resource limits. The four runs exercise 28 cases.
Each depth covers sketch open/exit, child-only Save and every nonempty subset
of assembly renames. The harness compares each named prompt with those edits,
discards only disposable edits, and reopens the project to compare the child
curve, checkout, assembly revisions and placement pins.

Use `--task-footer` to open Extrude in a short window. It checks that Done,
Apply, and Cancel stay visible during scrolling and sit below the fields when
the sections fit. It closes the task with Cancel.

The save checks cover File → Save, the toolbar Save button, Ctrl+S, and
File → Save As. They look up controls by Qt object name or action ID,
check visibility and enabled state, and send input at the target's current
position. Save As uses FreeCAD's Qt file chooser with native dialogs disabled
in the disposable profile. The checks read the resulting CAD archives and
verify that Save As preserves the original.

The launcher prints the local artifact directory and the central report path.
The P-51 harness writes one JSON Lines report per run under
`__Apps/_temp builds/ui-harness-reports/freecad-plus`. For a checkout outside
that layout, set `--report-root` to the central reports folder on that host.
The report contains action names, outcomes, the measured Windows memory
figures when available, and launcher heartbeats. The report uses fixed action
labels and exception types. Detailed local artifacts remain in the run directory.

To validate cancellation, run `--controlled-stall` in place of `--smoke`. It
idles the disposable application's event loop for up to 30 seconds with no CAD
document open. Once its report shows `controlled-stall` as an `action_started`
event, use the run ID printed in the report path from a separate terminal.

```powershell
& "./bin/python.exe" "./tools/ui-test/run.py" --stop "<run-id>"
```

Use the same `--report-root` on both commands if overriding it. The launcher
also stops on stalled progress (`--step-timeout`), the total deadline (`--timeout`),
or low available memory on Windows. It runs at below-normal priority on Windows
and checks that the process group it owns has closed. Exit codes are `0` for a pass,
`2` for cancellation, and `1` for other failures. A stopped run retains its disposable
artifacts for inspection.

Open `results.json` for the FreeCAD version, per-route timings, and failures.
Each save route also records its last step
in `steps.log` and captures `failure.png` on an assertion failure.
`blocked.png` shows a dialog or popup that timed out. Use `freecad.log` and
`freecad-native.log` to diagnose startup failures. The directory retains the
disposable profile and archives for inspection.

To add a workflow, use the `Ui` input helpers in `ui_events.py` and assert
the result after the user-facing action. APIs are useful for setting up
fixtures and reading results.
