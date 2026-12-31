## 2026-12-30 · PLM draft recovery

The approved Save conflict dialog uses local recovery archives under
Recovery beside Working. Only an explicit next-draft choice enters the
guarded checkout save and normal check-in. The open component tracks the
resulting revision while its assembly keeps its exact published references.

Guarded PLM snapshot checks used a disposable assembly, profile, vault and
catalog. Overlay dab25596 and installed 827f8c96 covered ordinary Save,
cancel, recovery-only save, mismatched actor, separate open file, stale head,
checkout changes during review, failed check-in with byte-exact restoration,
successful draft with note and follow-up editing in the original tab. The
backup is backups/draft-conflict-20261230-202759. All three installed modules
matched the tested files. No production checkout was used in this validation.

## 2026-12-30 · History group preferences

The History tree records explicit disclosure signals under the part's local
HistoryExpansion preference. Legacy components use document UID and definition
name. Feature folders follow the first member's native name, as in the tree.
Rebuilding the tree and revealing a viewport pick block preference writes.

Guarded components-batch runs 9e584184 (overlay) and 28d82888 (installed)
passed. The installed run checked fresh collapsed groups, component switches,
close/reopen, folded parent with expanded axes, temporary viewport reveal,
clean document and unchanged Undo count. The disposable profile retained
the settings on disk. The original panel is in backups/history-expansion-20261230-201214.

## 2026-12-30 · Feature switching and visibility after Sketcher

The guarded image-label route reproduced a global Hide transaction with no
document Undo record after sketch exit (e2688591). Visibility now closes its
own remaining ID and preserves a live parent. History and viewport share the
approved switch prompt. Staged 9ce116ae and installed ea23f49b passed Stay,
keep, discard, viewport sketch picking, sketch exit, nested visibility,
refused and successful task cancellation, and save/reopen. The four installed
Python files were verified against the staged overlay with original files in
backups/feature-switch-20261230-195858. Existing sessions load fixes on restart.

## 2026-12-30 · Reference Image teardown and Edit Plane switching

The guarded desktop harness reproduced an orphaned image editor after native
dialog teardown (e0b1f910) and a method-change exception on a saved Angle
plane (9bc17806). The editor now releases observers, preview and child plane
resources even when the host bypasses Cancel. Saved plane edits keep compatible
references and request missing inputs when switching methods.

Staged run 04a12f0f passed all nine plane methods, save/reopen, edit and cancel,
child tasks and rollback. Installed run 8226f978 verified pending refresh,
native dismissal during plane editing, image reopening, plane switch, completion
and persistence in disposable documents. Four files checked against the backup
manifest in image-plane-repair-20261230-115813. Launcher verified.

## 2026-12-30 · Selection focus after Clear and Remove

Measure, Fillet and Chamfer lost focus when Clear disabled itself. Fillet and
Chamfer also lost focus after removing the last row. The shared and native fields
now return keyboard input to the list. All edges restores focus after the manual
list becomes enabled again.

The guarded --picker-focus route passed 15 disposable workflows on the staged
modules (177e95a0) and the working installation (54121220). The installed Extrude
limit checks passed on both sides, including save and reopen (805dcead).
Verified six installed files, the launcher and the backup shared-picker-focus-20261230-103736.

## 2026-12-30 · Plane promotion verified

Disposable guarded plane-methods run 19f451ca passed all workflows. Installed smoke c61702d8 verified locked sharing, separate private replacement, naming, and cancellation. Four files backed up in private-planes-20261230-092055 and verified.

## History row and support ordering | December 29, 2026

Reproduced the same-name private support conflict on a disposable copy (cb0134f4).
The full isolated component suite 35e26ce3 verified ordinary, grouped and private
supports, Undo and dependencies through an offset. Installed replay 0719433f moved
the image immediately before the first visible station, saved and reopened the copy,
and checked the image placement, supporting plane, other row order and groups.
Installed history-support-20261229-221052 with all six backup/installed hashes verified.
The original working document hash matched the pretest snapshot.
The model, cropped History screenshot and identifying test details remain local.

## History attachment reorder | December 29, 2026

Baseline a7df5397 reported placement even when order and Undo count were unchanged.
Expanded isolated run 5d45898d, targeted run 5e9e786f and installed suite 5a0e833b
checked image-before-plane, plane-after-image, nearest valid placement past an
independent sketch, and unchanged Undo count on blocked adjacent drops. Preserved
other installed differences in document.py and panel.py. Backup history-order-20261229-220108.
See evidence/history-order-20261229/reference-image-order.png.

## Hidden sketch and image selection | December 29, 2026

Reproduced zero selection-color pixels in 2b87b1dd despite the selected hidden
sketch route. The staged suite 3c2ce5a8 and installed suite 89dd072d passed in
the isolated desktop with disposable components and job/watchdog limits. Checked
sketch and image tint, alpha bounds, multi-selection, tab changes, explicit eye
changes, deselection and stable Undo count. Verified launcher, installed hashes
and backup history-preview-20261229-215213. Local panel retained its other installed differences.
See evidence/history-selection-20261229 for the selected and cleared viewports.

## Repeat extrusion check | December 29, 2026

The staged run f44d3a0b and installed run 56ab6f52 passed the two-Apply checks on
disposable geometry. Verified the second result has positive volume with no old
start or end links. Verified the installed harness and backup extrude-repeat-20261229-205246.
The installed capture is evidence/extrude-limits-20261229/profile-repick.png.

## Repeated Extrude Apply | December 29, 2026

Disposable tests f44d3a0b and 56ab6f52 passed before and after deploying the
expanded regression. Verified new feature volume, independent inputs, and profile
activation after both Apply actions. Backup extrude-repeat-20261229-205246.
See evidence/extrude-limits-20261229/profile-repick.png.

## Extrude profile reactivation | December 29, 2026

Disposable check 3c7ee7fe showed the limit collector still active after Apply.
The installed run 00659572 verified clearing and repicking, switching limit types,
reopening a collapsed profile and picking a new profile face in the viewport.
The completed feature kept its second end reference after Cancel. Installation and
backup extrude-profile-20261229-204955 verified. See evidence/extrude-limits-20261229/after-apply.png.

## Extrude limit picker | December 29, 2026

Installed extrude_panel.py and plane_checks.py with backup extrude-limits-20261229-204150.
The full isolated suite passed (3632fb39). The installed focused run (cb7ce7be)
picked actual faces and History shapes. It checked independent support drafts,
local and shared child planes, invalid edges, cancel and save/reopen. The two-sided
test verified the three persisted links and recomputed volume of 800π mm³.
Images are under evidence/extrude-limits-20261229. Installed files, backups,
launcher and unchanged live document hashes verified.

## Axis selection corrections | December 29, 2026

Reproduced stale pattern references (956bdb57). The complete isolated suite passed
(285e2456). Installed regression checks passed (c9ae27f6) on disposable inputs.
Backup axis-selection-20261229-202829 and installation hashes verified.

## Shared axis picker | December 29, 2026

Full isolated Plane suite passed (20ed3b49). Installed checks (a6e32660) cover
viewport vertex clicks, edge restoration, pattern editing, invalid references,
saved Revolve recompute, and field height. Captures in evidence/shared-axis-20261229.
Backups shared-axis-20261229-201955 and axis-layout-20261229-202233. Applied only the relevant
hunks to the installed modeling_panels.py and extrusion.py to preserve local versions.

## Reference Image click tolerance | December 29, 2026

Reproduced a missed plane pick with one pixel of travel (8a6958f0). Use the
system drag distance on the preview body and resolve clicks at the press point.
Verified a stationary pick, a 24-pixel move with no attachment, and a one-pixel
pick in disposable tasks. Full Plane suite acb8a0d8 and installed check 97f8ae84 passed.
Backup image-drag-20261229-200755.

## Reference Image plane selection | December 29, 2026

A stationary click over the active image preview now resolves the underlying plane
in Existing Plane mode. Reproduced the empty picker on a disposable image (72f8b4c9).
The isolated Plane suite passed with the preview enabled (480a4767). Installed
reference_image_task.py and plane_checks.py with backup image-pick-20261229-200337.
The installed reference-crop suite passed (1a82329a).

## Plane source picker | December 29, 2026

Installed six modules and plane_checks.py. Backup plane-picker-20261229-194744.
The hidden plane-methods runs passed on disposable documents with the staged
modules (660ada6a) and installed modules (adce5f27). Verified hashes, desktop
launcher and unchanged vault and working OML. Installed Reference Image captures
from 8ba99292 are in evidence/plane-source-20261229.

## One-level plane creation and editing | December 29, 2026

The five feature tasks reuse the complete Plane panel without closing the
parent. The calling collector owns the result. An associative support
is a hidden native dependency marked PlusLocalPlane. Its separate row is
omitted from component History. Promotion keeps the same object and links.
One native transaction covers pending child changes and the parent operation,
including the handoff to Sketcher on Done. Cancel a visit to retain previous
inputs or cancel the parent to roll back its uncommitted changes.

The isolated --plane-methods route checks all five parent commits, independent limits,
shared-plane rollback, private support promotion, save/reopen, History projection
and the original nine definitions. Overlay 7f14e327 passed in 105.75 seconds.
Installed 3b8bd275 completed --plane-methods in 105.67 seconds. A separate
installed run a71f9cad verified image calibration, checked both button centers
and captured [the editor and its return](evidence/plane-return-20261229/README.md).
The 304-pixel Reference Image form previously stretched the first action so
the second one fell outside the dock. Keep both actions at the leading edge.
The narrow-layout check uses the topmost widget at each button center.
Trial 1a998b15 followed a plane into native sketch drawing, exited and undid
both objects. Separate two-side test f5523699 computed 1,178.097245 mm³.

Working backups under FreeCAD-Plus/backups are plane-return-20261229-191104
and plane-actions-20261229-191733. Verified the chained previous and installed
hashes of 15 files and the existing launcher. Staged only this task's changes
to document.py and panel.py to preserve unrelated working-copy differences.
The linked source revision and draft digests matched the initial read-only checks.

## Cached sketch intersections | December 29, 2026

A deleted source can leave an apparently healthy section with a cached point.
Installed harness 8968481d reported the damaged FS A source once across load
and two recomputes. Overlay f1d9c03f passed 18 TestDiagnostics checks including
source deletion, repair and recurrence. Recovery 538d4840 produced no missing
intersection warnings. Full recompute a8fd6464 kept 11 linked station planes,
one solid, the same volume, and a fully constrained FS A. Verified installed
diagnostics.py against source. Backup intersection-warning-20261229-182309.

## Persisted sketch identities and OML recovery | December 29, 2026

The working backup already pointed every Revolve pick at g258. Harness
dab6d44b verified the saved same-edge diagnostic. Native deletion now consults
mapped names because shape edge numbers skip construction geometry. Ninja
rebuilt SketcherGui. Development 1edf980e and installed 68261d9d checked
Revolve on editor edges 5, 8 and 9, Station A on 10, FS A Section on 11
and Station B on 12. Unreferenced construction deletion remained available.
Working backup sketch-identity-20261229-181918 covers both verified files.

Installed 3ed49d4f split the replacement spline at the first station on a
disposable working draft, restored the affected constraints, linked the forward
portion to FS A Section and rebuilt the nose profile about its baseline.
Save, reopen and forced recompute returned one valid solid and five section
constraints. The standalone recovery is outside PLM. Draft and vault hashes
matched the initial values.

## Sketch references | December 29, 2026

Session 6c4a9d reported missing sketch links after geometry deletion. The saved
working copy had three missing Revolve profile picks, a missing axis and a
missing FS A Section intersection source. The earlier open-wire report
predated deletion. No geometry was reassigned.

SketcherGui built with Ninja. Private desktop feda4efe reproduced unguarded
deletion. Development 35f077ed verified cancellation and unrelated deletion,
c336c168 verified confirmation. Installed fb369f96 checked several linked edges
and preserved 29 elements and 76 constraints on cancellation. Installed c3e0c60f
recomputed a disposable affected draft and identified both missing inputs.
Both installed files matched verified hashes. Backup sketch-dependencies-20261229-181159.
The working draft and vault hashes matched their initial values. The desktop
shortcut still resolves to the working launcher.

## Reference image transparency | December 29, 2026

Reference image changes now update the current preview material. The rotation
grip skips native projection when either coordinate exceeds the signed 16-bit
range. New tasks explicitly use zero. Edit restores saved transparency.
Owner traces in ImageTask.refresh pointed to grips and getPoint. The isolated
31df4e90 fixture reproduced the failure at a projected height of 54,008 px.
Overlay 09bf5c4f and installed e2f32c46 passed the private desktop crop and
transparency suite, including real slider drags, numeric input, Apply, reopen,
Done, Undo and Redo. Both installed hashes match. The installation backup is
image-transparency-20261229-180123.

## Sketch selection on press | December 29, 2026

A press on Line 7 after hovering Block 4 picked the stale constraint when no
mouse move preceded the press. Hidden desktop fc45253d reproduced it. Idle
Plus sketches now resolve the press against the current pointer. Regression
fixtures cover both directions and empty canvas. Development 84347693 and
installed 40add9f8 passed nearby selection. Backup symbol-press-20261229-174906.
Installed disposable overlap check 44f3baa6 passed with Line 23 and both Block IDs
in Select at the symbol, three zoom levels, and 225% display scaling.

## Constraint symbol picking | December 29, 2026

Sketch editing tests the displayed symbol in screen space before resolving
point and curve hits. The symbol's own layout separates stacked constraint
types. A shared glyph offers a single direct pick and keeps every member in
Select. Developer desktop 6648f404 verified Block over a crossing line and
underlying line selection. The protected V01-F overlap harness reproduced
the earlier Line 23 and empty-space picks on disposable data. Development
d630b25f and installation 9f15557a picked Block 75 and PointOnObject 72 at
both zooms, restored the curve colors and retained the unchanged document hash.
The installed menu picked both 75 and 76 by ID. Installed run 9931b005
also passed the crossing-line fixture and nearby-selection suite.
Backup symbol-priority-20261229-174148.

## Constraint hover and selection | December 29, 2026

The Plus constraint preview ends when the constraint is selected, including
while the mouse remains over a symbol. The normal geometry pass preserves
independent vertex and curve selections. Row hover sends native preselection.
The hidden nearby-selection suite checks direct Block clicks, menu picks and
a Vertical row. It compares the original and restored framebuffer, repeating
occluded probes with annotation visibility off in the disposable fixture.
Development run 9b4638c1 and installed run bb2bfc8f passed the exact-color
checks. Both direct Block picks restored the original geometry color with the
pointer still over the icon. Installation backup constraint-hover-20261229-160435.

## Sketch constraint coverage | December 29, 2026

Select follows spline control-circle weights back to the visible spline and
includes Internal Alignment with its subtype. Point references preview their
endpoints. Snell's law previews both rays and the interface. The protected
nearby-selection harness now checks the 15 additional native types for
specific hover and selection IDs, changes at target locations and a stable
unrelated line. Development run 0632e687 and installed run 19005db6 passed
on disposable fixtures. Working backup constraint-coverage-20261229-155341.

## Sketch constraint selection | December 29, 2026

Coincident vertices share highlight state across linked endpoints. Selection
still addresses the individual vertex or constraint. Select collects attached
constraints as well as icon hits. Block uses the line midpoint or the first
spline point with a normal offset. Native hidden desktop tests e968b069
(development) and 9a62ef12 (installed) checked click and hover colors,
constraint identities, direct icon clicks and menu picks on disposable data.
Installed guide priority passed 2f5d2260. Backup constraint-picks-20261229-154528.

## Sketch spline editing | December 29, 2026

Open sketch B-splines now retain their editor mode on the geometry.
Each through point is an ordered cubic anchor. Apply records the mode even
when the user changes only the representation. Legacy curves retain the
existing structural fallback. The guarded spline suite exercised both save
routes, anchor and pole coordinates, reopened Elements editing, a mode-only
two-point conversion, snapping and point reordering in disposable documents.
Development run e19584d5 and working installation run cdce7a90. Backup
spline-mode-20261229-150132 covers SketcherGui and the harness check.

## Nearby selection and labels · December 29, 2026

Native SketcherGui uses all nearby picks from the active sketch, including
the guide order installed in 14168a0fb5. Local variables owns dimension
rows when its table is present. History edits the native Label. Task result
fields preserve typed spaces. New features use the existing generated
defaults. Existing stored overrides are left available for recovery.
The native part numbering contract is separate.

Under the guarded hidden desktop harness, 327bc502 passed the development
sketch and disposable reference image tests. Run 1f141355 passed 24 History
and result name cases. The prior installation and test overlay both reproduced
two outdated Boolean expectations and a stalled Part_Fuse test terminated
by the watchdog. The tests now follow the combined Boolean task on Cut,
Fuse, Common and Part_Boolean, and check its geometry and custom labels.
Working installation runs bc4f74bd and dc65192f passed all 24 checks,
including native result dialogs and multiple results.

Backed up the native module and five Python files under
`rollback/nearby-history-20261229-144557`, replaced them and verified hashes.
The installed History panel received only the measurement eligibility edit to preserve
its installed component workflows. Verified the existing desktop launcher.
Installed runs without overlays passed mixed Constraints and Local variables,
a table edit to 8 cm, radius checks at 8 and 13 px, hover, click and dismissal,
image Rename, label edits, Undo/Redo and save/reopen (56aeeb9f), eight exposed
and overlapping guide picks (a2105749), and the History group workflow
(ba5948c1). Backed up and synchronized the five affected harness files.
Final installed launcher and harness run 9bd7ffe9 passed the File menu,
nearby selection and image-label routes. Disposable fixtures, separate
profile, job limits and watchdog.

## Sketch geometry over guides · December 29, 2026

In Plus sketch editing, render the axes and origin above the reference
image, then draw curves and vertices in that order. Use the depth between
the axes and the lowest line layer for the origin so exposed guides can
still be picked. The owner requested immediate implementation.

The bounded hidden harness with an independent watchdog caught an exposed
origin tying with the horizontal axis in e383620c. The corrected development
build passed File menu and all eight click checks in 46277da4. Run
`--hidden --sketch-guide-priority` to reproduce this on a disposable sketch.
Installed SketcherGui.pyd with verified backup under
`rollback/sketch-guide-priority-20261229-141446`. Restart to load the new
module in an existing session. The installed executable passed the smoke
check and all eight picks in 50b9fec3 with the owner appearance imported.

## Sketch table units · December 29, 2026

The Dimensions and variables table now records the explicit unit on the
native constraint in the value transaction. The table also keeps the unit
on a published dimension and updates the datum dialog's existing unit entry.
No file migration or solver change. A dimension without a recorded unit
needs an explicit value edit to establish one.

The owner approved the behavior shown by Edit Value in comparison run
`5f8e07eb`. The P-51 table test passed with the proposed module (`d554f4a5`).
All 40 current local dimension and reference variable checks passed with
the default theme (`583824e8`). They include equal-length unit changes,
mixed units, invalid input, linked variables, radius and angle constraints,
Undo/Redo, reordering and reopening. The earlier light-profile suite
(`0d5c1c49`) exposed low contrast on read-only ID cells and an older
installed pattern test that checked Apply before the preview ran. Both
reproduced on the unchanged installation (`5c53d7b1`). The current pattern
test waits for the preview. The separate ID color issue remains open.

Backed up the installed module under `rollback/sketch-table-units-20261229-140028`.
Replaced only `freecad_plus/local_dimensions.py` and verified its hash
and the owner shortcut. Kept the running owner session open. Run `953a0c03`
loaded the installed module without an overlay using the owner's light
appearance. It entered 72 in through the table, checked Undo and Redo,
saved and reopened a disposable Wingspan sketch, and verified the native
L3 leader at 72.000 in, L1 at -914.40 mm and the dialog at 72 in.
The sketch remained fully constrained. All UI checks used a hidden desktop,
resource caps and an independent watchdog. The P-51 assembly, OML V01-F
vault objects and owner preferences matched their previous hashes.

## Closing read-only Latest assemblies · December 29, 2026

On first open, a protected project treats a deliberate component update
as its starting state. The PLM controller limits this to assembly owners
identified by the Latest configuration in the new private graph. It skips
resumed edits, pending transactions and undo history. It never clears
changes when a tab is reactivated or closed. The native link timestamp
warnings remain available.

Run `37499959` previously prompted twice for an untouched P-51 V00-C
following a disposable V01-G. With the controller overlay, `12a33c52`
loaded V01-G twice with zero prompts and verified V01-E As saved.
The extended project test initially needed an explicit save for the later
writable checkout. The updated test passed (`86a5b5e5`), as did the
separate child save and resume workflow (`f550b9a3`).

Installed the controller, launch checks and harness guide after backup
in `rollback/plm-latest-close-20261229-121754`. Verified file hashes and
the owner shortcut. Installed tests without overlays passed project actions
(`9d8bce60`) and child saves (`3f637f3f`). Both used disposable catalogs,
the hidden desktop, resource caps and the independent watchdog. The project
test verified the checked-in child bytes, silent close, a prompt after an
actual parent rename and the original pins. Existing panel context and
thumbnail worker diagnostics also appeared in the project test. The live
catalog, owner preferences and original P-51 and OML hashes were unchanged.

## Harness appearance import · December 29, 2026

FreeCAD Light uses View/BackgroundColor for selected tabs. The previous
import omitted it and produced black labels on black tabs. The harness
now merges only the requested appearance values after PLM setup, including
the matching sketch and line colors. The P-51 screenshot check records
the label regions and fails on a solid fill. See the [harness guide](../tools/ui-test/README.md).

The source checks passed with the light profile (`1d43e5ce`) and default
dark theme (`fe0b5cc8`). Updated three bundled harness files with backup
`harness-appearance-20261229-120410`. All 15 bundled files match source.
The installed harness passed project actions (`012946eb`) using disposable
P-51 revisions on a private desktop with resource limits and watchdog.
All four selected labels showed black text on #f7f7f7. The viewport matched
the saved-settings reference pixel for pixel. Import checks covered profile
isolation, catalog preservation, repeated imports, bad input and recovery.
Owner settings, application binary and original OML V01-F hashes stayed
unchanged.

## P-51 viewport screenshots · December 29, 2026

The UI harness now reads FreeCAD's active native framebuffer and renders
the surrounding controls separately. The P-51 check reopens the saved PNG,
compares its viewport with the original frame and checks that capture left
the buffer unchanged. A fractional display size exposed a one-pixel rounding
difference. The check now follows QuarterWidget's truncation at 150% scale.

Updated only the bundled `tools/ui-test` directory after source tests.
Rollback folder `harness-viewport-20261229-114203`. All 15 bundled files
match source. Rechecked the installed PLM modules, Sketcher binary, owner
shortcut, preferences and original OML V01-F hash. No runtime change.

The bundled harness passed first project and reopen (`f9b62b53`) and
project actions (`29de7c02`, `0a18d513`) with disposable catalogs on the
private desktop, resource limits and independent watchdog. No overlay.
Both 1809 × 1059 and 1809 × 1060 captures had zero differing viewport pixels.
The appearance-import run had unreadable selected tabs in light mode, also
present on the PLM page without a viewport. Default-theme labels were legible.

## Sketch reference loading · December 29, 2026

When a dependent restores before its source sketch, registration can
request a mapped edge before the source has a geometry map. Sketcher
now defers the optional geometry lookup during that early registration.
The existing dependency-ordered restore pass still checks the link.
No changes to document storage, sketch constraints or rendering.

The regression check reproduced the warning on the prior installation
(`a1826f7a`). The incremental Sketcher build passed `07df6390` using
the installed Plus Python module as a test overlay. Installed only
`Sketcher.pyd`, verified its hash and the owner shortcut, and retained
the previous module in `rollback/sketch-restore-order-20261229-112919`.

The installed application passed first project and reopen (`480ac488`)
and latest versus saved project actions (`69bee295`) without overlays.
Both hidden runs used the bounded harness, independent watchdog and
disposable catalogs. Both restored the two sketch links without errors.
On a V01-F copy, FS A Section stayed fully constrained and its intersection
with Sketch_01 agreed with the independently computed crossing within
1e-8 mm before and after recompute. The original vault hash was unchanged.

A synthetic forward reference loaded cleanly. A missing geometry ID
still produced the missing-reference diagnostic. The solver suite had
14 passes and one existing secant skip. An isolated run also exercised
the Part Design cases using the legacy test flag for BUILD_PART_DESIGN.

## Latest at all levels · December 29, 2026

Installed and hash-verified five FreeCAD Plus PLM modules. The existing
desktop shortcut and working directory were verified. Local rollback
folder `plm-latest-levels-20261229-111526`. No shared schema change.
Read-only verification of the installed resolver against the local catalog
confirmed P-51 V00-C resolves to OML V01-F and retains V01-E As saved.

All 60 TestCroftPLM and TestPLMPurchasing tests passed, including nested
quantities, renumbering, changed structure, cycles and conflicting paths.
The installed application passed these hidden harness runs with disposable
data, independent watchdog, resource caps and no source overlay. Each
also passed the File menu smoke test.

- `5d227065` verified the opened child hashes in Latest and As saved,
  scene bounds and camera fit, history, lists, BOM, checkout, child check-in
  and release, parent checkout, new parent check-in and preserved old pins.
  The V01-F archive includes a shadowed sketch edge reference that logged
  a subname warning. The hidden desktop viewport capture showed artifacts.
  This test did not validate sketch constraints or visual fidelity.
- `7006ffde` verified first project creation, native opening and framing,
  collections and recent files.
- `cbdb5751` verified child save, resume, separate check-in, parent edit
  preservation and top-level number editing.

## PLM project revisions · December 29, 2026

Installed the approved FreeCAD project resolver, release filter and
workspace actions. Verified the three Python files against source, the
existing launcher shortcut and its working directory. Local rollback
directory `plm-project-actions-20261229-105223`. No catalog migration.

All 57 TestCroftPLM and TestPLMPurchasing cases passed. Hidden native
harness runs on the installation without a source overlay passed the
File menu smoke check and these disposable workflows with resource caps,
watchdog and cleanup verified:

- `5ce5a6bd` checked Latest, history and back, checkout from a superseded
  child, Check In cancellation and retry, release and cancellation of
  the next revision. The saved assembly retained its original child.
- `5ea5ab19` verified project creation, protected assembly opening and
  framing, collection dates and Recent Files with a verified copy of
  the saved assembly. An earlier development fixture had no visible scene.
- `96ecf078` checked save, reopen, resume, separate child check-in and
  top-level number editing through More Actions.

The installed resolver was also checked against the local catalog in
read-only mode. All lifecycle writes for validation used disposable data.
No hosted matrix or release.

## Development | December 28, 2026 | Reference image double-click

Viewport picks on owned Plus reference images now use the existing History
editor. The hidden development harness passed all 19 reference image cases
with limits and a separate watchdog. Native double-clicks in orthographic and
perspective views opened the existing feature and Cancel kept it in place.
Both changed Python files matched the tested build. Development only.

## Development | December 28, 2026 | Direct child Part Types

The direct owner saves each link's Full Component, Bodies Only, Reference
or Empty choice. Ancestors read that choice. The eye is independent.
An Empty activation offers Load as Reference with Cancel as the default.
Split storage validates the source before restoring the selected occurrence.
The single-file format keeps embedded data resident. Lightweight and selected
loading remain deferred. No owner installation.

Hidden, resource-limited development harness with independent watchdog and
disposable files, no source overlay. Run 90ad5e8a passed 93 cases during
development. Further runs reproduced intermittent native ray misses between
tabs. Shared Coin bounds could cull an occurrence shown in only one view.
Disabled bounds caching on filtered assembly roots and affected top-level
links. Final runs 0eef6e21 (7) and f494525d (42) passed with zero skips,
including the two-view checks, Empty prompt, sibling restore, ancestor edit,
and three fresh-process fixture checks. These runs overlap. All 40 changed
Python files matched the development build by SHA-256. Separate baseline
checks reproduced earlier Boolean command and Chamfer editor failures and a
native command input timeout before this change. These remain open.

## Working copy | December 28, 2026 | Reference image placement

Owner authorized this installation. With the application closed, backed up
three image modules and TestReferenceImage.py under
rollback/reference-placement-20261228-165443. Verified each original against
its backup and each replacement against the tested development build and
source 20fbd9c89b. Checked the existing FreeCAD Plus 2.0.0 shortcut target,
working directory and launcher. Owner profile reserved for regular use.

Verification ran on the hidden harness desktop with disposable documents,
a separate watchdog, resource limits and no source overlay. The path log
for 160ffa2a identified app/bin/FreeCADPlus.exe and all four files from
app/Mod/FreeCADPlus. All 18 cases passed with no skips. Both additional
portrait viewport checks passed. a3d826fc passed the dedicated drag, trim,
Undo, embedded-original reopen and flipped attachment workflow. Excluded
the initial build/bin run from installed verification.

## Reference image placement | December 28, 2026

The owner approved the image grips and task panel with alignment, mirrors,
original proportions and Esc. Development copy only. Built FreeCADPlusScripts
in the existing development tree. Hidden UI harness, disposable files,
independent watchdog and job limits throughout.

- 01cc0ace ran the rebuilt development modules with no source overlay. All
  18 TestReferenceImage cases passed, zero skipped. Repeated native picking
  and drag checks in a tall viewport, both passed. A tall-window capture
  had exposed misplaced hits when the camera expanded the view volume.
  Project the grips with native_preview.units_per_pixel so click rays and
  grip positions agree in both projection modes. The new coverage includes
  keyboard commits in U, V, angle and width, viewport move, custom anchor
  resize, rotation, Esc and quantity metadata, alignment with a flipped normal,
  aspect recovery, mirroring and re-editing a cropped image. The History test
  now exercises current menu capitalization, grouping and Delete confirmation.
- cca46f41 passed the separate crop workflow including four edges, transparent
  margins, Undo, reopening the embedded original and a flipped attachment.
- Initial checks reproduced stale position and size previews after entry. The
  shared formula editor blocks valueChanged during commits. Image fields now
  also listen to committed, and Return advances within the open task.
  Mirror settings default to false for earlier files. The displayed raster
  derives from the embedded original, with crop margins in displayed pixels.

## Modeling verification, section angles and strip detail | December 28, 2026

Owner limited work to the development copy and approved the optional Loft
and Sweep Twist tables and long-part thumbnail inset. Built FreeCADPlusScripts
and PlusNetgen only in the existing development tree. No working installation,
shortcut, revision or catalog updates. All UI checks used disposable documents
on the harness's hidden desktop with the independent watchdog and job limits.

Development build, without module overlays, after the final rebuild:

- 6899e31f: 83 passed, zero skipped. Loft, Sweep, Loft guides, airfoil
  taper and section matching, copied part properties and named constraints,
  thumbnail cache and strip inset, Netgen surface mesh, packaged Gmsh and
  atomic error handling. The Twist tests check manual preview, reordering,
  save/edit, cancel, intermediate rotation on straight and curved paths
  and source preservation. OCC may repeat the last simulated section. Exclude
  that duplicate before assigning samples to distances. The strip renderer
  uses a new thumbnail directory and retains the independent 3D mesh cache.
- 267b8631: 72 passed, zero skipped. Move including managed dock cleanup
  for translation and rotation, then assembly preselection, the constraint
  suite, per-view edit isolation and Boolean workflow. The preselection test
  now supplies the viewport's actual occurrence route after changing assembly.
  A bare child reference had merged into the parent selection before command
  dispatch. The move fixture handles the activation confirmation explicitly.
- SMESH Netgen returned zero facets on valid development solids and faces.
  The Windows LibPack fallback uses Netgen's OCC adapter in an isolated
  single-job executable. The tests check closure, area, volume, element
  order and custom sizing. The bundled Gmsh completed a real surface job.
  The material-loss check now tests each input's residual against the final
  union, also when the total volume has increased.

The aligned wing and independent sketch-copy fixtures do not verify the
original owner airframe, sketch or upstream canopy. Keep those source-specific
checks separate. Local screenshots are under the 6899e31f harness run.
The development executable was used throughout. No owner installer ran.

## Plane workflow zoom verification | December 28, 2026

The Zoom Out command dispatches to the focused view. Activate the harness
window and focus the graphics view after choosing the sketch support.
Installed run ac42f726 passed all nine plane methods, the View menu zoom
and guide-scale assertions, and save/reopen with the original checks.

## Active plane draw order and previous position | December 28, 2026

New Plane and Edit Plane draw the frame over the outlined, translucent plane
and scene. Edit Plane can show the previous position on demand. The edit
session restores visibility. Updated the plane tests to exercise the live
shared pickers, numeric editor and preview layers.

Installed three modules after backup (plane-order-20261228-153129).
Watchdog runs with the installed modules passed 23 plane cases (6d721666)
and create/edit visibility, layer and picking checks (83ccd7a0). The nine
creation methods passed with direct camera zoom in the isolated harness.
The menu-driven zoom check for sketch placement still failed to resize
the guides on the private desktop.

## Extrude numeric-entry verification | December 28, 2026

The isolated Qt harness sometimes sent keys before the native Tasks container
showed the formula editor. Even with a visible field the virtual desktop could
leave its window inactive. The original editor then received neither initial
focus nor a real focus-out commit. Both checks now wait for visibility, activate
the Qt window only when needed, and verify focus before typing. Nothing restores
focus during typing, the action scan or the subsequent blur. The same draft,
parent, single commit, revision, manual update, cancel and reopen assertions run.

The private desktop harness ran with a separate watchdog, resource limits and
disposable documents. Both complete solid and sheet runs passed all 56 cases:
6f59a2b0 (source modules) and 67b73931 (installed modules, updated tests
loaded from the checkout). Only test setup changed. No runtime update needed.

## Viewport editing, vertex cues and intersecting sketch profiles | December 28, 2026

Implemented the three owner-approved viewport previews. The isolated desktop
harness ran with resource limits, an independent watchdog and disposable
documents. Source run 966171ea and installed run c2354250 exercised real
double-clicks, marker visibility, measurement vertex clicks, adjacent region
selection, deselection, merged extrusion and editing. The installed run also
checked that double-clicking a planar face inherited by the fillet opened no
editor. Verified all 15 installed modules and 12 originals against the backup
manifest in rollback/region-input-20261228-142442. Launched the existing
FreeCAD Plus shortcut after verifying its target and working directory.

Source run d12354fa passed 54 of 56 Extrude and sheet checks. The new tests
cover Add, Subtract, save/open, invalidated boundaries, holes and a chord through
three circles. The native sketch-exit test now changes a History eye so the
saved visibility record it checks exists. The two older numeric-input tests
failed in the private desktop harness. The numeric focus check also failed
on the original installation. The shared task check passed separately.

## Relationships selection | December 28, 2026

Verified on a private desktop with resource limits, a separate watchdog and
a disposable component. The source overlay passed e1d20b56. The installed
application passed ddc65fbd without an overlay. The harness dragged a header,
checked the edited nickname and automatic name, picked entries through all
three columns, compared native selection with History and captured the 3D
view. It checked the source list across successive picks, hidden inputs,
support changes and switching back to native Data. The installed modules
match their tested source files. The backup is in
`rollback/relationships-20261228-1115`. Resumed through the existing shortcut.

## Properties, B-splines and sketch reference tools | December 28, 2026

Implemented the three approved chat previews. Properties reuses component tab
sizing and the visible History input graph. A disposable sketch on XY, an
extrusion and a compound verified both dependency directions. Moving the
support to XZ refreshed the open tab. The supervised hidden desktop harness
passed Properties with the source overlay on the working runtime (c406720b),
including native inline focus handling. One earlier development run hit the
existing inline focus-out check before reaching the Relationships case.

Built SketcherGui. The resource-limited harness with external watchdog passed
spline creation and editing, previous-curve display, Apply and persistence
(e0041d5d, 194be19f), intersection selection and completion (58075173), and projection
Apply, Cancel, Done and editing from a grouped row (7e4439cc). Tests used
disposable documents. The projection cases ran through a disposable copy of
the supervised harness with the intersection entry wired to TestProjectionGroups.

The added previous-curve checks cover visibility, unchanged solver geometry,
Cancel and reopening with the overlay off. The first extended run missed
the snap-direction menu target (bf7721b1). The unchanged full rerun passed.
Installed the tested files after the owner saved and exited. Verified source,
installed module and rollback hashes in rollback/approved-sketch-properties-20261228.
The Relationships module is new. The backup manifest records its prior absence.

The installed working executable passed Properties (c29fa7d9), spline creation
and editing (6fe00f42), external intersection (3f8d5a5a) and both projection
cases (aad21ab3) without a module overlay. The same watchdog, resource limits
and isolated profiles were used. Verified the FreeCAD Plus 2.0.0 shortcut and
resumed the working application through its existing launcher.

## Sketcher Constraints list deletion | December 28, 2026

With a horizontal constraint highlighted and its edge also selected, Delete
removed the edge on the original installation (5f36ee9b). The list now sends
its own constraint names to the edited sketch for keyboard and menu deletion.
The supervised hidden-desktop harness with resource limits and watchdog passed
the rebuilt SketcherGui module (73094a5a). Checks covered geometry retention,
Undo, multi-row deletion, context-menu deletion, projection release, linked
pattern Undo/Redo and a pattern row without solver constraints.

Installed SketcherGui while closed and verified the backup and replacement
by SHA-256. The installed module passed the same checks (c359a824). Backup
in rollback/constraint-rows-20261228-0943. Resumed via the existing owner
batch launcher because the desktop shortcut was unavailable.

## Spline draft controls and visible opens | December 28, 2026

Implemented in 66b0552dcd. Built SketcherGui in the development tree. The
supervised hidden desktop harness passed spline creation (197f34a0) and plane
methods (558061f8), including a menu change through each interior point type,
custom selection colors, placement zoom and front isometric camera after
reopen. The camera assertion waits for the native animation. The guide color
test caught and verified the fix for early preference initialization.

Installed SketcherGui and the three changed Python modules while closed.
SHA-256 verified originals and replacements in rollback/spline-controls-20261227-212155.
The working installation passed file menu smoke and spline creation (b4b98037)
on disposable geometry with job limits and independent watchdog. Development
plane checks used the same module contents. No personal project was opened.

## Working installation | December 27, 2026 | External Intersection and verified backlog

Installed the verified runtime changes through c0be420ae2 while the owner app
was closed. Verified SHA-256 before and after replacement and again after
testing. Sixteen originals and the matching tested payloads are retained
under rollback/intersection-verified-20261228015147 with installation.json. Individual
file replacement preserved other hard links to the previous runtime.
The working executable and batch launcher remain in place with the isolated
owner profile. Desktop shortcut unavailable for inspection. No shortcut,
user file, checkout or owner configuration edits.

Includes linked endpoint picks, B-spline ordering, endpoint deletion and axis
picks, and nickname-first Attach Sketch headings. The remaining verified
runtime deltas restore assembly bundle paths, Boolean/loft volume guards,
deferred dense-pattern preview, PLM preview cache backfill and release filters.
This local deployment reused the verified native build.

Validation used private desktops, disposable profiles, Windows resource limits
and the independent watchdog. The installed application ran with its regular
modules, without a source overlay. Controlled stall stopped. Initial Attach
Sketch and spline launches hit the startup deadline before a test action. The
cleanup wait expired with access denied. Both test PIDs had exited.
Rechecked host headroom and smoke, then reran with a 48-second step deadline.

- d995dad0 External Intersection passed 12 straight-on vertex picks and two
  crossings. All 14 identities survived reopening and recomputation. Editing
  individual line and Through points endpoints moved the linked points.
- 2d2560c7 Attach Sketch passed on a disposable linked child, including label
  order, Apply, Done, Cancel and reopen. 3e16eb45 passed spline creation and
  editing, saved reorder, endpoint deletion, constraints and reopening.
- 10aebc85 passed all four save paths. 1ba38dad passed configured startup in a
  disposable catalog. 839475b3 passed assembly and History batch and group
  workflows. Earlier focused development checks cover bundle portability,
  volume rejection, dense preview, mesh backfill and release-filter behavior.
  All successful jobs stopped cleanly. Peak app working set stayed below
  755 MiB and available host memory stayed above 10 GiB.

## External Intersection straight-on endpoint picks | December 27, 2026

Owner approved isolated preview 5ef958ed2496 in chat. External Intersection
resolves the vertex to a unique earlier source edge and uses that edge for
preview and native storage. The link follows the source. Keep ownership and
History checks. Never manufacture a point by projecting an off-plane vertex.

Supervised private-desktop harness --external-intersection: before the fix
1a5873aa collected just two edge picks. Development overlay 77199161 and app
binary with source overlay 8f88e6b3 passed. The final run picked 12 vertices
and two crossings without rotating, checked shared-endpoint guidance, saved
and reopened 14 stable links, rotated the fixture onto an offset vertical
plane, moved all sources, and changed only the terminating end of an earlier
line and a multiple-span spline. Peak app working set 662 MiB, no hang.
Disposable component only. See the installed results above.

## External Intersection endpoint coverage | December 27, 2026

Harness-only change. Smoke 31107e64 passed and controlled stall d37c8319
stopped on the watchdog. Hidden app run 5dd6ba5f passed --external-intersection
on a disposable component (peak app working set 659 MiB, no hang). All 14
edges produced one preview vertex and one linked point each, including a
normal line and a multi-span Through points sketch. Checked a 0.001 mm miss,
reopening, an offset vertical work plane, moving each source, and sliding a
crossing along an edge. Pick normal edges in isometric view, since plane view
collapses the edge onto its endpoints. No shipping geometry changes.

## Sketch B-spline point order and axis picks | December 27, 2026

Approved in chat after the isolated task-panel preview. New open curves
start in Through points. List drag and the Move up/down buttons reorder
anchors with their handles and snap choices. Endpoints are removable.
Finish and Apply require a valid curve and at least two points. Project
axis snaps by zeroing only the normal coordinate. Retarget saved links
when the point they reference moves to another knot or endpoint.

Incremental development SketcherGui build passed. Supervised hidden
--spline-creation run a2f8cf10 passed with Windows job limits and external
watchdog. Verified both list drag directions, both buttons, deletion to
zero, blocked Enter, line and circle relationships after changing references,
Y-axis endpoint after save and reopen, and the saved endpoint moved to an
interior join after a second round trip. Applied a replacement endpoint
after reducing the stored curve to one point. Disposable documents only.
Development and working builds verified. See the installation entry above.

## Attach Sketch nickname order | December 27, 2026

Approved Qt preview c52374124387. The sketch heading and support plane
now use nickname (feature name). The supervised hidden source overlay
b555695d verified Station A fuselage section (Sketch_07), Station A
(Plane_01) and Station B (Plane_02) with a disposable linked P-51 copy.
Cancel, both selection orders, Apply, Done and both save/reopen checks
passed. Separate formatter checks covered absent and identical nicknames.
Installed and verified. See the installation entry above.

## Attach Sketch in linked components and underscore identifiers | December 27, 2026

Preview 008234adba73 approved in chat (see COMPONENT_PANEL). A linked
P-51 occurrence reproduced a disabled action because only the assembly was
searched for sketches. Use resolved managed selections in both command entry
points. Technical feature identifiers and result fields use underscores.
Nickname spaces and saved descriptive labels survive placement edits.

Rebuilt SketcherGui incrementally. Bounded hidden harness with independent
watchdog passed development 5601a1c3 on a hash-matched working copy linked
into a disposable parent. Installed check 8539efb0 caught a missing shared
placement panel update. Installed the matching panel and verified all five
files. Installed 3a1c4c6a passed both support changes with cancellation,
Apply/Done, both pick orders, actual placements, adjacent sketch checks,
save, close all, reopen the parent, and verify the OML after each mapping.
Installed 1ccca0f8 passed assembly, History, group and nickname tests,
including typing and pasting identifiers. Original checkout hash unchanged.
Backups in rollback/oml-attachment-20261227-164630 and oml-apply-20261227-164713.
The prior inline History update also reports installed and verified.

## Guided New Plane methods | December 27, 2026

Owner approved dropdown preview 5d184bec3208 (plane.py, e6bf712b,
candidate-e1866a82). New Plane defaults to Parallel through point. Persist the
method, signed distance or angle, and typed geometry links. Existing documents
recompute via their original solver until accepted. Sketch placement retains
its own geometry collector. Inactive dimensions retire their prior expressions
on acceptance to prevent an old distance overriding a defining point.

Python modules only. Resource-limited hidden harness with independent watchdog
passed --plane-methods on source overlay 5b4d1ed8 and owner install 3271ed14.
Includes both pick orders, all nine methods, parallel and intersecting lines,
invalid geometry, dimension preview, origin buttons, clear/reselect, preselection,
sketch smoke, save/reopen/edit, old line/point definitions, reference and formula
changes and switching from linked distance to parallel through point.
Backups under rollback/guided-plane-20261227-142254. Three installed hashes
checked against tested files. Earlier inline History installer reports verified.

## Inline History nickname editing | December 27, 2026

Owner approved Qt workflow preview 79656b084320 (history.svg only,
6e98275d). Native selected-click editing, F2 and Rename share the History
delegate. Double-click opens the item. Keep the guarded nickname transaction.
No native rebuild required. Bounded hidden harness --components-batch passed
f52d3eae with source overlay, including opening a sketch, cancel, undo, reset,
menu rename, grouping and dragging. Verify focus within the editor window
because the hidden desktop can deactivate the window on menu dismissal.
Owner session open. Two Python files staged for idle installation under
rollback/history-inline-20261227-135301. Check status.txt before assuming
deployment. No plane workflow changes.

## Through-point spline attachments | December 27, 2026

Creation now converts accepted snaps to persistent sketch constraints.
Direction choices use construction guides attached to adjacent cubic poles.
Selection and preselection preferences color the draft points and active handles.

Incremental SketcherGui.pyd build passed. Hidden, resource-limited UI harness
with independent watchdog passed --spline-creation on development fc11d64d
and installed e2eeaa12. The disposable sketch survived File > Save and reopen.
Moving and rotating the lines preserved endpoint coincidence, line tangency,
interior point-on-line and perpendicular handles on both sides. The final
point stayed on and tangent to a circle. Custom colors passed scene checks.
An earlier combined run hit a hidden Components tab after closing the new
fixture. The suite now runs that fixture last.

Installed only SketcherGui.pyd (842239D3EC963F8D), verified against build
and checked shortcut paths. Backup rollback/spline-relations-20261227-132731.

## Property editor recompute and focus | December 27, 2026

Backported FreeCAD/FreeCAD 33d332e273 and 84ae7a7c8e. Preserve the Plus
inline dimension finish/cancel checks. Close the persistent cell before the
transaction recompute. Guard the event receiver when returning from Qt.
A combined nested-delete stress case still terminated the backport-only
build (f2e8). For a cell receiving FocusOut, queue deleteLater after Qt
detaches it so a nested DeferredDelete flush inside closeEditor cannot
destroy it mid-dispatch. Other delegates retain their usual deletion path.

Incremental FreeCADGui.dll build succeeded. Disposable baseline a38b found
the property cell still attached during recomputation. The combined bounded
hidden-desktop harness with independent watchdog passed 25cf and 09f0
via --property-editor. It checks repeated Enter/Escape, expression and
unit preservation, invalid input, two actual box dimensions, transaction
closure, recompute with the cell detached, deferred deletion during focus
loss and another accept/cancel after that stress case.

Owner session was open. Verified the shortcut, launcher, working directory
and executable. Staged only FreeCADGui.dll with matching rollback hash in
rollback/property-editor-20261227-124459. Check installation.json for the
one-shot idle installer outcome. Development harness verification preceded
staging. Installed hash verification requires normal session exit.

## Sketcher NURBS constraint preservation | December 27, 2026

Scoped backport of FreeCAD/FreeCAD bff5ddb3ae (#32504). The native
conversion and GUI command skip existing sketch B-splines and internally
aligned helpers. A selected external edge makes an internal copy. Ordinary
eligible edges still convert. Conic conversion and deletion rules are outside
this backport.

The isolated UI harness used disposable sketches, resource limits and
independent watchdogs. Baseline db19 attempted to convert a helper and
stalled with a ValueError. Development 1724 and installed 7a9d passed
the mixed selection, pole alone, external copy, direct guard, named
dimension and alignment signatures, solver check and file round trip.
Both runs exercised Through Points creation, protected conversion, point
editing, delete/Undo, File Save, Ctrl+S and both reopen checks.

Installed only Sketcher.pyd and SketcherGui.pyd after the idle check.
Backup and verified hashes in rollback/nurbs-constraints-20261227-114839.
Verified the owner shortcut target, executable and working directory.

## Hidden documents and linked Sketcher editing | December 26, 2026

Backported FreeCAD/FreeCAD 1aa131dac9 (hidden restore), 15938598ee
(empty edit geometry and solver redraw) and c1c0b50621 (menu parent).
P-51 child double-click alone stayed in the project, but opening its
sketch created a fifth tab. A disposable trace showed TaskDlgEditSketch
requesting the defining file's editing view. Use the assembly's current
view for a linked sketch in its component context. Keep the native
association fallback and explicit separate-window command.

Incremental Windows build completed. Hidden-desktop harness with resource
limits and independent watchdog reproduced hidden reload 8b9b and the
extra view 16e0. Development checks passed hidden/shown reload 0453,
empty sketch 3 entries d340, selected spline popup 631a, linked child
editing c127 and child spline save/reopen 13f5 including toolbar Save
and retaining a genuine parent edit. Only copies and synthetic files used.

Installed FreeCADApp.dll, FreeCADGui.dll and SketcherGui.pyd while idle.
Verified installed and backup hashes in rollback/restore-sketch-edit-20261226-211250.
Checked the existing shortcut, launcher, working folder and executable.
Installed checks passed hidden restore 63e7, empty sketch 59a3, spline
menu b200 and P-51 ad13. Four tabs through OML activation, linked sketch
editing, context menu and exit. Explicit new window added one tab.
Closing it returned to the original window. Checkout bytes unchanged.

## History expansion | December 26, 2026

The Components panel remembers History expansion by row identity within each
open view. Passive selection restoration no longer unfolds a group around
an existing pick. A fresh viewport selection still reveals its feature.
Hidden, resource-limited UI run 56c9 with independent watchdog passed menu,
assembly batch, History batch and History groups including the component
round trip and viewport reveal. Installed only panel.py after idle check
and backup under rollback/history-expansion-20261226-204937.

## Sketch scene and guides | December 26, 2026

Plus aligns linked sketch cameras immediately and measures the axes in the
editing view. Draw guides over references, use a black idle origin and
start with zero draft markers. Saved sketch contexts hide later sketches
and image planes until shown. Preserve ordinary modeling visibility.

Hidden desktop with limits and independent watchdog: P-51 copy f478
showed nonzero spans on both axes across three entries including reopen.
Empty sketch 5219 passed History and native entry, reference image only,
a later visible guide, close/save/reopen, black origin and no draft marker.
Save during a pending PLM transaction still requires finishing the operation.
Verified idle installation with backup under rollback/sketch-guides-20261226-204628.

## Verified build | December 26, 2026 | Spline helper visibility

The Plus spline task draws draft markers, but the native edit scene also
rendered the saved control circles and knot geometry independently. In
the Plus workflow omit those helpers from the edit render and picking
maps, preserving vertex numbering. Suppress their display constraints and
the duplicate control polygon, knot annotations and weight overlays.
Keep the actual geometry and constraints in the solver and file.

Native UI checks used disposable files on isolated desktops with resource
limits and an independent watchdog. The old control-pole fixture showed
eight point entries and 204 internal curve coordinates after Finish. The
updated fixture showed just its two endpoints and no internal curves.
Development runs 8d39 and f89c passed spline creation, re-edit, deletion,
Undo, both Save routes and reopen. In 5ae8, Fuselage side contours from
the P-51 checkout copy had 27 normal sketch vertices and zero internal
circle coordinates. Editing showed 11 poles, Apply left zero draft markers,
and all spline pole coordinates matched. The test discarded the disposable
edit transaction. The user checkout was never opened for editing.

The owner's installation was in use. The verified SketcherGui.pyd and
original backup were staged in rollback/spline-markers-20261226-202317.
The one-shot installer waits up to 24 hours for normal process exit and
released document locks. It checks the old and new hashes, replaces only
app/lib/SketcherGui.pyd, and records the result in installation.json.
Confirm that manifest before assuming the running application has updated.

## Working installation | December 26, 2026 | OML child edits and project tab close

A linked sketch can leave its child with an Inventor view but no separate
project tab. Closing the revision then skipped that child's prompt and
destroyed the private document. The tab now tracks its private graph and
checks linked members regardless of their edit views. Save during sketch
editing also propagated _LinkTouched and _GroupTouched while saving the
checkout copy. The snapshot observer ignores only these internal object
refreshes, still tracking the unchanged Comment touch and protecting genuine
owner edits.

P-51 harness: copies of the pinned project, OML revision and existing working
checkout matched their source hashes before and after testing. The isolated
catalog used its own revision and checkout IDs. Edited the Fuselage side
contours B-spline in assembly context by dragging a control pole. On the
installed copy 7198 prompted just for the child and saved it. 70d9 clicked
Home toolbar Save after leaving Sketcher. 6ba8 clicked toolbar Save during
sketch edit. Both updated the working file before close and closed silently.
All three reopened with zero control-pole error and unchanged checkout,
revision and placement pins. An explicit assembly rename still prompted
exactly once in the development control 30a3. Installed generic child-sketch
regression d280 passed, including close-save and toolbar-save-reopen.

Verified the owner's idle installation, backed up the GUI DLL, PLM controller
and work module in rollback/oml-save-20261226-195512, and verified hashes.
All UI checks used private, resource-limited desktops with independent watchdogs.

## Working installation | December 26, 2026 | Nested assembly close prompts

A saved PLM tab now asks about edited viewless dependencies before releasing
its private documents. File > Close All and the tab both save the component
named in the prompt. A cancelled checkout stops closure. Nested link/group
recompute refreshes and transient Sketcher setup no longer trigger saves.
No parent modified flag is reset to suppress a prompt.

All 28 disposable harness cases passed in the development runtime. Tab
657f/177a and Close All 2366/fc38 covered depths two and three, view only,
child save only and every combination of parent renames. Exactly 32 prompts
matched 32 named edits. No assembly file changed on child Save. The curve,
checkout ID, placement pins and revision heads survived all reopen checks.
In 9764 and abf3 we chose Discard on one prompt, cancelled the next and
verified all three names and dirty flags survived. Cancelling checkout also
preserved all three. Saving each prompted assembly wrote all three distinct
names to their checkout archives and restored them on a fresh project open.

Installed FreeCADGui.dll and feature_visibility.py with the session idle.
Hashes and backups: rollback/nested-close-20261226-185337/installation.json.
Verified the shortcut, batch launcher and working folder. The checked-in
nested harness ran in the working installation with Close All at depth two
(9aae) and the document tab at depth three (a9a5). Runs used hidden desktops,
isolated PLM catalogs, resource limits and independent watchdogs.

## Working installation | December 26, 2026 | Save prompt after child sketch edits

Reproduced the prompt before dragging a point and after saving a checked-out
child in a read-only project. The parent's instance emitted _LinkTouched on
entry. On exit, recomputing the source touched the instance and the file group
before the parent recomputed (7cd4a5be, 5c67b33a). The view still refreshes.
Component documents now distinguish these non-persistent notifications and
recompute touches from property edits. The fix never resets a dirty flag.

Incremental FreeCADGui build linked. Native isolated --plm-child-sketch passed
in the build tree (d6e3e8b6) and working app (f1be496a). Moving the center point,
applying and saving with Ctrl+S closed silently. Reopening the component and
exiting its sketch without edits also closed silently. A parent rename followed
by a child edit and File > Save left the parent dirty, with one prompt naming
it. After discarding the fixture rename, a fresh reopen retained the edited
spline and closed cleanly. Both reopen checks compared all poles and knots.
The checkout ID, catalog heads and parent pins stayed fixed. The separate
installed --plm-save-snapshot check passed checkout, check-in, parent prompt
and top-level part-number editing (e62b6fd1).

Only app/bin/FreeCADGui.dll was replaced. The backup and SHA-256 record are
in rollback/child-sketch-refresh-20261226-130926/installation.json. The owner
shortcut, launcher, executable and working directory were checked. All test
catalogs and documents were disposable. No owner session was active.

## Development build | December 26, 2026 | Save after Through Points

The previous development Save failure is resolved. Native File > Save and
Ctrl+S reproduced the access violation on disposable edited curves (ebc63004,
70911221). The first-chance stack (4c6ed56d) reached PyObject_GetAttrString
via Py::Object::callMemberFunction before the document save signal. A targeted
native build had left freecad_plus.assembly_bundle absent. The native probe
used the null import as a module. FreeCADGui now depends on FreeCADPlusScripts.
The install list also includes the bundle and file workflow modules.

With the guard built and the module still absent, Save reported the missing
import, retained the pending edit and preserved the previous file byte for byte
(8d407f15). Building FreeCADGui.dll staged the missing scripts automatically.
The isolated, resource-limited native harness passed File > Save and Ctrl+S
after moving and applying an interior through point, closing and reopening the
file, and checking its geometry (cf35085f). The committed --spline-creation
regression passed in the development tree (c8165979) and working runtime
(7c03fd91). The working runtime already contained the module. This repair
rebuilt the development tree only.

## Working installation | December 26, 2026 | Explicit spline editing

A single pick selects a spline. Double-click and the Edit context action on
the curve or Elements row open Tasks. Apply and Cancel exit the draft. Elements
deletes the whole curve through the sketch view's native undo transaction.
Through-point cubics use round-trip precision in replay, recompute on finish
and recognize uniform weights after restore. Exposed control poles retain
their editing mode. Re-curving a restored straight span restores movable handles.

The incremental Sketcher build linked. The build-tree executable hit an
access violation during Save in a disposable sketch. Its cause remains
unresolved. The working installation reproduced the original 13-pole issue
with the old modules (92f06775). With both updated modules the isolated native
harness saved and reopened the same five-point draft, verified the knots and
multiplicities, and measured a maximum pole difference of 5.56e-17 or less
(747c31a7, Ctrl+S and 67c03560, File > Save). Both right-click Edit routes,
curved span restoration and two straight spans meeting at a corner passed
(98f031cf). The stock spline-creation route passed explicit editing, Elements
deletion and Undo (acc19c1b). Disposable checks covered point edits, handles,
line joins, modes, cancellation, Undo/Redo and both entry menus. No owner
model was used. Module backups and hashes are in
rollback/spline-explicit-edit-20261226-01/installation.json.

## Working installation | December 26, 2026 | PLM child save prompt

Saving a checkout copy now discounts the XLink timestamp touch on previously
clean parents. Recompute runs before this check. Actual parent edits remain
pending. The disposable PLM snapshot harness reproduced the parent prompt
before the fix (e9994c1a). The source overlay (fef03427) and updated install
(f44909a4) closed silently after child-only saves and prompted once for the
renamed parent after child check-in. Assembly revision pins stayed intact.

Only the snapshot copy change was applied to the installed plm_work.py,
preserving its separate revision inspection code. Verified hashes and backup
are in rollback/plm-child-save-20261226-112543/. The desktop shortcut still
targets the working launcher and its directory.

## Working installation | December 26, 2026 | History columns and PLM badges

History shows Nickname beside the icon, followed by Feature name. The active
row shows the component name and current PLM badge on the left and the part
number and revision on the right. The owner approved preview `95d3929b9d1c`.

The isolated native harness passed with the source overlay and again using
the installed panel. Checks covered nickname editing, F2, Undo, opening
features from either the icon or automatic name, visibility, selection,
group moves and both header cells retaining the active document. A disposable
PLM assembly verified the icon, caption and checkout information against
Assembly for Draft, Released and Checked out components.

The previous panel and the installed source passed SHA-256 verification.
The backup is in `rollback/history-nickname-status-20261226-105639/installation.json`.
The update loads on launch. The running modeling session was left open.

## Working installation | December 25, 2026 | Reference image crop

The Reference Image task has four viewport handles, pixel margins, automatic
transparent-margin trim, and reset from the embedded original. Saving stores the
cropped raster at its original pixel scale and model position. The private
desktop harness passed on the source overlay and the working installation. It
checked all four handles, invalid margins, Cancel, Undo, Redo, reopening, and the
retained corners of a flipped plane attachment. The five runtime modules and
backup copies passed the hash check. The backup is in
`rollback/reference-image-crop-20261225-153008/installation.json`.

## Working installation | December 25, 2026 | Reference image outlines

History and viewport selection outline the alpha bounds of embedded reference
images. Selection and hover use the General Selection preferences. The
installed-app harness checked padded PNG bounds, custom colors, viewport
and History picks, and disabling the selection highlight. The three runtime
modules and backup copies passed the hash check. The module backup is in
`rollback/reference-image-outlines-20261225-151930/installation.json`.

The two station images in the owner's active checkout were saved at their
source pixel proportions using their entered widths. A disposable native
open verified the repaired dimensions and placements before the saved
checkout was replaced. The exact original file is backed up locally under
`rollback/reference-station-images-20261225-151806/`.

## Working installation | December 25, 2026 | Drag multiple History groups

Ctrl-click selects several History group headers. Dragging a selected header
moves the groups together in their existing order. The installed-app harness
verified selection toggling, a move of nonadjacent expanded and collapsed
groups, dependency rejection and single-step Undo. Both modules and rollback
copies passed the hash check. The backup is in
`rollback/history-multi-group-drag-20261225-150712/installation.json`.

## Working installation | December 25, 2026 | Drag whole History groups

A History group header moves its complete feature block to a top-level
insertion line. The native order is stored as one undoable edit. The isolated
installed-app harness verified expanded and collapsed groups, unchanged
membership and visibility, dependency rejection for multi-item and one-item
groups, and single-step Undo. Both modules and rollback copies passed the
hash check. The backup is in
`rollback/history-group-header-drag-20261225-150204/installation.json`.

## Working installation | December 25, 2026 | Drag History group members

History drops can move selected features into or out of an existing group.
The native feature order, group membership and visibility are committed as one
undoable change. A blocked drop keeps the model intact and shows the reason.
The installed-app harness verified dependency rejection, multi-item drops,
hidden-group visibility, removal of an empty group and single-step Undo.
The three updated modules and their rollback copies passed the hash check.
The backup is in `rollback/history-group-drag-20261225-144911/installation.json`.

## Working installation | December 25, 2026 | History group editor and menus

Edit Group reuses the Tasks picker to rename a group and change its members.
History context menus share the existing edit, appearance, visibility and
deletion commands. The hidden installed-app harness checked the row-specific
menus, Shift+F10, save and cancel, blocked additions, archived membership,
and visibility restoration after adding to a hidden group. The six installed
modules and rollback copies passed the hash check. The backup is in
`rollback/history-group-editor-and-menus-20261225-143401/installation.json`.

## Working installation | December 25, 2026 | History group visibility

Hiding a History group records its visible members in the component file.
Showing the group restores that set, including after reopening the file.
The installed-app harness checked two different visibility sets and restored
the last set after save and reopen. All three updated modules and their
rollback copies passed the hash check. The backup is in
`rollback/history-group-visibility-20261225-141803/installation.json`.

## Working installation | December 25, 2026 | History picker and batch reorder

Group History Items collects only picked features, supports single-item groups,
and reuses the shared Delete, Remove and Clear picker actions. The list fits
within the Tasks dock and scrolls internally. Multiple ungrouped features move
together in History. A dependency-blocked drop leaves their order unchanged.

The isolated installed-app harness checked History and viewport picking,
removing entries, a long list with visible completion buttons, saving a
single-item group, and allowed and blocked batch drags. The six runtime
modules and their rollback copies passed the hash check. The backup is in
`rollback/history-picker-and-reorder-20261225-134857/installation.json`.

## Working installation | December 25, 2026 | Components tab focus

The isolated PLM harness reproduced an unintended switch to Croft PLM after
clicking the active component's History header and moving to Assembly.
The Components tab focus guard now covers all three tabs. The regression
check passed for clicks on both the part number and part name, followed by
the ordinary PLM checkout and check-in workflow in the installed application.
The installed module matches `cd86be84f5`. The backup and SHA-256 record are in
`rollback/components-tab-focus-20261225-113836/installation.json`.

## Working installation | December 25, 2026 | History groups and PLM status badges

The Components panel has a shared Group History Items task with red dependency
blockers. The document stores groups in feature order and saves them in the
component archive. Viewport selection reveals the corresponding History feature.
Selecting an image from either surface outlines it in orange.

Assembly and Parts badge the exact attached PLM revision. The default left dock
allocates two-thirds of its height to Components and one-third to Properties.
The hidden harness checked the grouping task, saved group metadata, focus and
scrolling, the native image outline, and PLM revision states on disposable
fixtures in the working installation. All eight installed modules match
`df972c39ac`. The backup and SHA-256 record are in
`rollback/history-groups-20261225-112937/installation.json`.

## Working installation | December 25, 2026 | PLM project actions and saved child edits

The Projects list opens the assembly and exposes top-level file actions.
Open Project resumes matching owned checkouts in the private assembly copy.
Parts displays checkout ownership and the document tab follows the edit context.

The hidden UI harness passed the checkout and save workflow on the source
overlay, the installation-specific overlay and the working installation in
disposable profiles. It checked repeated Save, close and reopen, another Save,
separate Check In, direct checkout/save/check-in, unchanged assembly pins,
the active child tab, Parts focus, and renumbering the top-level working copy.
The four installed Python files preserve local differences outside these changes.
The backup and SHA-256 record are in
`rollback/plm-project-actions-20261225-101415/installation.json`.
The catalog suite passed twice after assigning distinct fixture times to the
recent-file ordering test. No native rebuild was required.

## Working installation · December 22, 2026 · Save a child from a read-only PLM assembly

The Save command opens the checkout dialog for the changed child in the
active assembly. The rebuilt FreeCAD GUI and source modules passed Cancel,
Check Out & Save, and Check Out, Save & Check In in an isolated catalog.
The test checked the working archive, successive draft contents and change
notes, the unchanged source archive, and the original assembly pins.
Ordinary File menu Save, toolbar Save, Ctrl+S, and Save As also passed.
The working installation received the verified GUI library and five Python
modules. The previous files and installed SHA-256 hashes are recorded in
`rollback/plm-save-tab-close-20261222-152612/installation.json`.

The native document area now keeps tabs closable when a checkout opens a
working document. The harness opened P51D-72-OML read-only, checked out the
same revision, and clicked the restored close button on the working tab.

## Working installation · December 21, 2026 · Read-only checkout and spline checks

The installed PLM controller now offers to close an unmodified read-only
revision that blocks Check Out. The private desktop harness declined the
prompt and confirmed the tab stayed open with no checkout. Accepting it
closed that tab and opened a writable checkout of the same revision.
Both responses passed on the candidate and installed modules.
The three previous files and their manifest are under
`rollback/plm-checkout-readonly-0dda5f1683`.

The installed Sketcher passed B-spline creation in Control poles and Through
points modes in a disposable sketch. The harness placed five entries,
dragged one, deleted an interior entry, checked the finished geometry
against the four remaining positions, and confirmed Escape canceled a draft.
No Sketcher files were changed.

## Development verification · December 21, 2026 · Task panel completion buttons

The shared Plus task layouts place Done, Apply, and Cancel below their
scrollable fields. The isolated Windows UI harness loaded the source overlay
and verified the File menu smoke check and Extrude footer. It scrolled the
overflowing fields, collapsed the sections to check the compact layout, and
closed Extrude with Cancel.

The working installation now has the six task-panel modules from `cf225de7e1`.
The previous files and SHA-256 manifest are in `rollback/task-panel-footer-cf225de7e1`.
The private desktop harness passed the File menu and Extrude footer checks
against the installed application without a source overlay.

## Live repair · December 21, 2026 · P-51 project opening

The installed FreeCAD Plus reproduced the P-51 top-level project's
display recovery error on the private Windows desktop. The original
assembly was saved without native view data, and its sketch-based
airframe occurrence used Bodies Only. The repaired assembly saves the
native visibility for the two occurrences and uses Full Component for
the airframe. The live project now pins assembly V00-B, with its
original V01-E airframe pin. The catalog backup and assembly V00-A
provide rollback. The hidden harness opened the corrected archive
through Projects and verified the read-only view framed the airframe.

## Development verification · December 21, 2026 · PLM lists and first P-51 project

The private Windows desktop harness passed the File menu smoke check and
PLM launch and navigation with the candidate source overlay. It canceled
an empty catalog's first project dialog, then created **P-51** with a
disposable assembly pinning the checked-in P-51 airframe. It verified the
project and model in the UI, the three Last Edited columns, and latest-only
Recent Files order before and after opening the file. The source model's
file hash matched before and after the test. All 46 catalog tests passed.
The controlled stall tripped the watchdog and released the test process.
The final UI report is `ba110fff-a185-42f1-ad72-c2bed34b6baf` in the
shared FreeCAD Plus harness reports. The run used the development source
overlay and a disposable catalog.

## Working installation · December 20, 2026 · UI test harness

The [UI test harness](../tools/ui-test/README.md) launches a separate FreeCAD
Plus process with disposable preferences and CAD files. Qt input passed the
File menu Save, toolbar Save, Ctrl+S, and Save As checks against the working
installation. The checks verified the edited data in the saved archives
and preserved the original during Save As.

The P-51 harness now writes a central JSON Lines report for each run. A short
run against the working installation opened and dismissed the native File menu
and recorded a pass. A controlled stall recorded watchdog heartbeats and
responded to the documented stop command in under one second. The disposable
FreeCAD process exited after both runs. An earlier toolbar Save smoke attempt
timed out and the launcher cleaned up its process. The P-51 model and the full
save suite were outside this reporting check.

The first P-51 modeling check used a disposable copy of the active Wingspan
Reference checkout in FreeCAD Light. The harness opened the model through the
File menu, edited the fuselage side-contour sketch, and selected the construction
line through Sketcher Elements when the viewport hit was unavailable. It applied
and saved a 140.04 mm driving horizontal dimension on `Sketch003` `Edge83`.
The saved archive and central report verified the constraint. The watchdog
recorded heartbeats through the run and cleaned up the disposable app. Hashes of
the working checkout and the owner's preferences matched before and after the run.

## Working installation · December 20, 2026 · Sketcher B-spline creation

The Plus Sketch ribbon opens a single B-spline creation panel with control
poles and through points. In a disposable sketch using the working
installation, both modes passed point insertion, drag reordering, endpoint
protection, Delete, Finish, and Undo. Escape discarded the draft and left
Sketcher in edit mode.

## Development verification · December 20, 2026 · .cadassy assembly bundles

The FreeCAD Plus GUI target rebuilt successfully. Seven focused tests
passed on the rebuilt native application with the candidate Python
modules. They cover portability, private component edits and cleanup,
PLM revision pins, archive validation, and native Open, Save, Save As
and Save All. This verification used an isolated profile.

## Development verification · December 20, 2026 · Quick Preview backfill

The background worker fills missing preview meshes on catalog connection
and prepares them for Check In and Release even when a JPEG already exists.
In a disposable profile, the native worker prepared historical and newly
published revisions. After restarting, a 60-instance assembly opened
through the Quick Preview route in 83 ms and a newly promoted part in
35 ms. Both checks blocked CAD archive loading. The normal installation
was not updated during verification.

## Development verification · December 20, 2026 · Error log follow-up

Check Out and Open in FreeCAD offer to close only the protected snapshot
tabs whose files would block the action. Changed views and ordinary
documents remain protected. Workspace diagnostics record the action and
displayed cause. The Components dock reconnects to the live document
area after Qt replaces it.

Eight targeted native tests passed in a disposable profile, including
the previously failing combined BOM save-and-reopen workflow. The
per-view Edit-context regression still reproduces on the installed
baseline. These fixes were verified with a source overlay.

## Working installation · December 20, 2026 · Background PLM thumbnails

Check In and Release queue revision JPEGs outside the browsing process.
A disposable native fixture generated a fresh check-in image and reused
the same JPEG at release. The live check-in populated both Thumbnail List
and Grid automatically. The corrected airframe remains a draft. Rollback
modules are in `rollback/plm-thumbnail-worker-20261220-000712`.

## Working installation · December 19, 2026 · Croft PLM JPEG browsing

Thumbnail List paints visible rows from saved images. Grid reuses the
catalog rows and their status text when switching views. Both prefer
JPEG and retain PNG support. Browsing no longer renders CAD for missing
images. PLM Actions offers Generate Thumbnail for that revision.

Verified 841 JPEGs in the normal owner profile after two nominal-fit
releases. With 405 components and identical cached images, a native Qt
benchmark measured the list transition at 42 ms versus 5.34 s and the
grid transition at 172 ms versus 5.38 s. The benchmark blocked all CAD
rendering. Mouse checks also covered both live thumbnail views,
read-only open, and the first Check In action appearing immediately
when returning from CAD. The disposable serial-range BOM retained
V01 × 2 and V02 × 3. All 44 Croft PLM tests passed.

Rollback modules and hashes are in `rollback/plm-jpeg-thumbnails-20261219-234236`.

## Working installation · December 18, 2026 · Croft PLM column order

Catalog lists start with Type, Component, and Part number. Mouse testing
in the disposable catalog moved Part number and the first column, and
confirmed the custom order survived switching to Thumbnail List.
All 44 Croft PLM tests passed. Rollback modules are in
`rollback/plm-column-order-20261218-185830`.

## Working installation · December 18, 2026 · Croft PLM thumbnail cache

PLM Actions, Thumbnail List, and Grid display cached PNGs before
queuing uncached revisions for rendering. After restarting FreeCAD Plus
with the disposable catalog, the Header V02 image was present at the
first UI observation, about half a second including mouse automation.
The Header PNG retained its original timestamp, and opening Grid
created a PNG for the previously uncached Controller carrier V02.
All 44 Croft PLM tests passed. The live catalog was untouched.
Rollback modules are in `rollback/plm-thumbnail-cache-20261218-184940`.

## Working installation · December 18, 2026 · Croft PLM serial effectivity

Projects can save named serial ranges pinned to released top-level
revisions. The saved configuration controls the pinned revisions and
counts across the project views. Date effectivity remains independent.
Mouse testing in a disposable catalog verified that switching the BOM
from serials 001–009 to 010+ changed Header V01 × 2 to Header V02 × 3.
All 44 Croft PLM tests passed. The live catalog was untouched.
Rollback modules and hashes are in `rollback/plm-serial-20261218-183701`.

## Working installation · December 18, 2026 · Croft PLM project BOM

The top Croft PLM button opens the workspace. The PLM ribbon page
and its quick Check In button were removed. Projects use Component
Structure, printable Component List, and Bill of Materials. A saved
root revision selects the configuration. The date reads the existing
catalog effectivity windows and keeps the exact pins visible. Serial
range rules from the sample preview are outside the installed catalog
model.

Mouse verification in the disposable catalog opened all three views
and native print preview. Two occurrences of Pin V01 rolled up to
one line of quantity two while V03 was shown as effective. Setting
Wing to Purchased kept its pins visible as included in the structure.
After the final module refresh, Windows input lost its foreground
target. The focused rollup check verified purchased root and nested
kits, separately sourced headers, and separate pinned revision lines.
The live catalog was untouched. Rollback modules and hashes are in
`rollback/plm-component-bom-20261218-182323`.

## Working installation · December 18, 2026 · Croft PLM native part tabs

Installed expandable Projects and nested Collections navigation,
purchasing columns in collection lists, native read-only `.cadprt`
tabs, and a persistent local isometric thumbnail cache. Mouse
verification in the disposable catalog opened the project-pinned
Pin V01 and the current Pin V03 from Collections and All Components.
The native tab closed with its close control. The staged file was marked
read-only. The test also expanded a three-level folder and displayed all
four purchasing columns in List and Thumbnail List.

The GUI created the cached Pin image. Windows input lost its foreground
target after relaunch, so cache reuse was verified in a separate Qt
process using the installed loader and the mouse-generated PNG. That
loader returned the saved render without opening a CAD model. The live
catalog was untouched. Original modules and installed hashes are in
`rollback/plm-native-tabs-20261218-153814`.

## Working installation · December 18, 2026 · Croft PLM read-only 3D

The saved-revision page renders pinned geometry in an antialiased
OpenGL viewport inside the PLM tab. It uses saved face colors and
assembly placements. Thumbnail List, Grid and the inspector use
supersampled renders. Mouse verification in the disposable catalog
covered the Wing assembly thumbnail and viewer, rotate, pan, wheel
zoom and Fit, and opening the released Pin from Thumbnail List.
The live catalog was untouched. Original installed modules and
replacement hashes are in `rollback/plm-3d-render-20261218-092346`.

## Working installation · December 17, 2026 · Croft PLM browser views

Installed the closable browser tab, draggable list columns, thumbnail
list, grid, selected revision images, and tabbed PLM Actions. Mouse and
keyboard verification in a disposable catalog covered tab close and
reopen with the selected grid card preserved, list resizing, catalog
search, saved Pin and Wing thumbnails, inspector tabs, and the switch
between PLM and modeling docks. The PLM Actions workflow checked out
Pin V02 for revision, checked in V02-A, and released V03. The live
catalog was left untouched. Originals and hashes are in
`rollback/plm-browser-views-20261217-192037` beside the app.

## Working installation · December 17, 2026 · Read-only Croft PLM BOM

Verified with a second GUI process holding the writer lease on a
disposable vault. The read-only copies opened the project and subassembly
BOMs, preserved Wing's two pinned V01 Pins, and opened the saved assembly.
Released, draft, and checked-out revisions offered inspection without
lifecycle write actions. The fixed ribbon disables write commands in
place, and procurement reports remain available with read-only details.
After reconnecting, the live catalog displayed 404 components and
restored the writable controls. The previous modules and replacement
hashes are in `rollback/plm-read-only-20261217-181252` beside the app.

## Working installation · December 17, 2026 · In-browser Croft PLM BOM

The ribbon BOM command opens the Croft PLM document. Manual testing in
a disposable catalog verified the Projects fallback, Wing's rolled-up
quantity of two pinned V01 Pins, the Landing gear subassembly BOM and
saved preview, Back, and saving a one-component snapshot from a filtered
list. The ribbon and document positions held across a CAD tab switch.

The released Pin offered Revise. The Washer draft offered checkout and
release. Checkout exposed Check In, Open Working Copy, and End Checkout.
Check In recorded V00-B and cleared the checkout actions in the saved
viewer. The geometry-free Washer now shows a readable preview status.
The live catalog was restored and showed 404 components. Four original
modules and replacement hashes are in
`rollback/plm-bom-browser-20261217-175648` beside the application.

## Working installation · December 17, 2026 · Croft PLM exchange and recovery

Verified native CAD and STL import, 3MF attachment, legacy conversion
import, assembly package export and reopen, and native collection
snapshot export and import through the working GUI with a disposable
catalog. The reopened Wing V01 package resolved both Pin placements.
The legacy import rejected changed conversion output and accepted
all seven components from an intact conversion.

Manual backup and restore preserved the checked-in components, managed
files, projects and collections. Restore refused an existing database
path. Switching to a recovered copy now releases the previous
controller's writer lease after validating the destination catalog.
The GUI activated the recovered copy without restarting and wrote a
test collection. The original live connection was restored and showed
404 components. The previous module and replacement hash are in
`rollback/plm-restore-handoff-20261217-173217` beside the app.

## Working installation · December 17, 2026 · Croft PLM dialog verification

Accepted PLM forms retain their field widgets until the caller reads
them. Mouse and keyboard testing in the working application reproduced
the Add to Collection failure before the repair. After installation,
New Project saved Wing V01 as its root, Add to Collection saved a
component in a nested folder, and Move Collection preserved membership.
The previous module and replacement hash are in
`rollback/plm-form-fields-20261217-171812` beside the app.

The disposable catalog also covered the project Part Tree and rolled-up
BOM, Revise and Check Out, Check In and Release, and New Component with a
first check-in that did not require a project. The original live vault
and local catalog connection were restored. The working app showed the
404 live components and no test records.

## Working installation · December 17, 2026 · Croft PLM light theme

The PLM dock backgrounds now follow FreeCAD's selected theme. The
Actions scroll area and its contents let that background show through.
Verified in the owner's FreeCAD Light profile with the released AAA
holder selected. The earlier module and replacement hash are in
`rollback/plm-light-theme-20261217-171106` beside the app.

## Working installation · December 17, 2026 · Fixed Croft PLM panels

Updated the working FreeCAD Plus installation. In a disposable profile,
replaying the saved dock layout at a window width of 2560 pixels kept the
left panel at 311 pixels and the right panel at 524 by 1105 pixels.
The document tab rectangles and central area stayed fixed across both
views. Three installed GUI tests passed, covering the dock swap,
project BOM and saved-part Open and Back, and nested collections.
The previous installed modules and replacement hashes are in
`rollback/plm-fixed-docks-20261217-164916` beside the app.

## Working installation · December 17, 2026 · Legacy grouping cleanup

Installed the FreeCAD reader changes from `877380c4ee`. The catalog
reorganization was rehearsed on a standalone backup before the
approved live transaction. Verified exact agreement of the protected
catalog tables and artifact hashes, and checked the installed Projects
and Collections views against a read-only copy of the resulting backup.
The original project assignments remain available as history.

## Working installation · December 17, 2026 · Croft PLM workspace

Installed all eight Croft PLM modules from `9a18c4b1a2` in the
FreeCAD Plus 2.0.0 application used by the existing desktop shortcut.
The first installation reproduced a native tree teardown crash during
Back and was rolled back. The follow-up explicitly detaches the old rows
while rebuilding the list and verifies repeated Open and Back.

All nine targeted GUI checks passed using the installed executable and
the eight installed module paths and hashes. The tests used a disposable
profile and catalog. The desktop shortcut, launcher, executable and
owner catalog retained their existing configuration. The deployment
manifest, earlier files and verification receipt are in
`rollback/croft-plm-20261217-110305-9a18c4b1a2` beside the app.

## Croft PLM document workspace · Development verification · December 17, 2026

The [single-document workflow](CROFT_PLM.md#croft-plm-document-workspace--december-17-2026)
uses the existing FreeCAD Plus executable with the development Python
modules. Nine targeted GUI checks and 67 catalog, purchasing and
collection tests passed with disposable catalogs and profiles.
The GUI cases covered an embedded saved revision, Back and tab counts,
matched-size comparison images, purchasing edits, legacy conversion,
collection nesting and project-free check-in.

Delivery to the working installation and organization of the owner's
live catalog are separate from this development verification.

## Working installation · December 17, 2026 · Approved sections 1–3

Installed `ad73d02452` from `codex/parts-collections` in the owner's local
FreeCAD Plus 2.0.0 application. See [verified repairs](MODELING_ISSUES.md),
[engineering controls](ui-ux-specs/TASK_PANEL.md) and [PLM links](CROFT_PLM.md).
Stock allocation and the withdrawn draft copy remain outside this update.

- The final private-desktop runs in development passed 25, 40 and 50 checks,
  with 107 distinct cases including a task panel capture. All 32 installed
  checks passed with 162 loaded module paths verified against the app.
  Tests used scratch documents, isolated profiles and disposable catalogs.
- Reproduced an inserted sketch draft that lost a confirmation, a missing
  source after exclusion and the cross-file hasher warning on nested patterns.
  Rechecked mapped names, rotated occurrence placement, selection outlines,
  preview, save and reopen. Mixed materials retained 5.5 g across both
  exclusions. Exercised tree destruction and editing inherited URLs. The
  final logs showed no recurrence of the reported warnings, stale tree
  exceptions or unhandled Python errors. Partial directions logged as info.
  Deliberate invalid geometry and solver failures exercised diagnostics.
- Checked tip angle and position, curved and planar setbacks, a joined
  three-face shell, an intentional fold and zero curvature gap on matching
  planar G2 supports. Tested native material persistence, CAM stock, FEM
  references, ambiguity, existing assignments and restoration.
- The modeling conversation finished the part, saved through Croft and
  exited. Backups and SHA-256 records are in
  `rollback/sections-20261217-01a27b03` beside the app. All 13 updated
  Python files matched development and source byte for byte. The comparison
  of 220 production files agreed after normalizing line endings. No owner
  documents, profile, binary or live catalog were replaced. Sent restart
  confirmation to the modeling conversation.

## Working installation · December 16, 2026 · Materials and modeling

The owner authorized the approved list except group 5. Development and the
local working application now include procurement, Materials, mass properties,
History source selection, surface tools and the [five repairs](MODELING_ISSUES.md).
Stock allocation, cut optimization, machining allowances, kerf and remnants
are deferred. The withdrawn draft-copy workflow stays withdrawn.

Validation used disposable profiles on private desktops. The original
visibility and placement subset reproduced eight failures in nine checks.
History fixtures now follow the approved hidden plane defaults, names,
group actions and edit masks. The interaction checks exercise the visible
shared formula fields, completion controls and cancel behavior. Numeric
spinbox arrows remain separately covered. Placement now retains color
and at least half transparency. The wider development run passed 125 tests.

Final targeted runs passed 74 checks in development and the same 74 plus
a panel capture in the working application. Both confirmed 166 loaded
module paths under the target runtime. Cases included a 1,024-row picker,
source release and physical BOM, native card persistence, CAM and FEM
save/reopen, copy and pattern mass, assembly CG, retained paint, out-of-order
cap edges, excess tip detection, edge continuity options and all five
modeling fixes. Expected errors came from intentional conflict, missing
source and disconnected solid cases. A read-only comparison sampled 95
stations from the original wing and the installed solver. Corrected chord
decreased on both sides and corresponding extents agreed within 0.2 mm.
Existing aircraft geometry still needs explicit review before release.

The working process was closed. Backups and SHA-256 records are under
`rollback/engineering-20261216-01a27b03` beside the installed app. All 33
updated runtime files match source and development byte for byte. All 220
compared runtime paths match after normalizing line endings. Final newline
cleanup preserved the parsed Python syntax trees. The existing FreeCAD Plus
2.0.0 shortcut still points to the original launcher and profile. No binary,
owner CAD file, live catalog or launch setting was replaced. The modeling
conversation received the handoff with computer control left released.

## Shared excluded pins · December 16, 2026

The [Mega shield failure](MODELING_ISSUES.md#check-in-rejected-a-shared-excluded-pin-in-two-header-sizes)
reproduced in the working copy and in a read-only inspection of the saved
assembly. The PLM adapter now checks every copy of a shared excluded leaf.
The vault retains both paths for the same pinned leaf revision. Native
open still checks all live filenames. No CAD files or catalog records
require migration.

Verified the four Python modules in development and in the backed-up
working installation. Each passed 43 disposable catalog tests and one
isolated adapter test. Read-only inspection checked nine paths, eight
review rows and seven placements. After restart through the owner
shortcut, Resume New recovered the saved shield. Check In published
only the parent draft. Its read-only revision reopened and closed
normally. No checkout remained. No binary changes.

## Development verification · Task diagnostics and sketch patterns · December 15, 2026

The development build contains this follow-up. The installed application
remains at the [previous delivery](#working-installation--december-15-2026).

- [Diagnostics](DIAGNOSTICS.md#what-is-recorded) now distinguish missing
  preview input from failed submissions. With the original code, presenting
  one unchanged section problem 100 times called the recorder 200 times.
  The same check now calls it once. Two failed Apply attempts followed by
  a failed Done produce three separate events. Native status failures retain
  their original cause. The controls still show the same validation messages.
- Five sketch-pattern checks also failed on the original runtime. They assumed
  synchronous preview, the old preview accessor, a fixed 20 mm default, or the
  previous controls and error locations. Updated tests exercise the shared
  panel, including retention of the last valid direction on a rejected pick.
  Exercising the visible formula editor exposed a separate Apply failure.
  Constraint-based sketch patterns tried to concatenate a missing property
  name for a typed expression. Numeric pitches now stay editable. The full
  formula drives other pitches, with grouping before division for total spans.
  A 2.54 mm pitch survived reopening and a change from four to five positions.
  A two-direction grid followed a variable change after reopening. The guard
  against discarding independent constraint expressions still passed.
- Circle activation follows native Sketcher behavior. Before pointer movement
  or a construction-mode change, focus stays in the view. In 15 disposable
  trials, normal pointer movement or changing modes initialized entry. One
  trial used a restart for comparison. All produced a single fully constrained
  circle with the expected center and size. No Circle change was needed.
- No native hasher warning or reference damage reproduced. A rotated,
  translated Clone of a bored solid retained its finish and extracted
  cylindrical face through exclusion, offline reopen, reconnection and a
  radius edit. The face center, area and parent volume followed the expected
  geometry. No geometry transfer code or native warning was changed.

Validation ran on private Windows desktops with isolated profiles and
disposable files. All 177 final checks passed with zero skips. These covered
84 diagnostics, shared panel, status and Extrude checks, 41 pattern checks,
and 52 geometry, placement, Croft PLM and sketch-entry checks. The 15 Circle
trials above ran separately. All 14 changed Python files compiled and matched
the staged development files by SHA-256. The ten corresponding installed
modules still matched the earlier source after line-ending normalization.
No installation, working-session restart or hosted CI run was performed.

## Working installation · December 15, 2026

The owner authorized all pending development changes through `9a9bcca0be`.
After the current part and exit, installed 31 Python modules and
`bin/FreeCADGui.dll` in the existing FreeCAD Plus 2.0.0 working copy.
This includes the previously deferred purchasing fields and private
inventory support, sketch layout and naming rules, History header and
four modeling repairs, along with the three new features below.

The local rollback folder `rollback/all-updates-20261215-9a9bcca0be`
beside the application contains 27 prior files, all 32 installed files
and a SHA-256 manifest. Five modules are new. The earlier installation
does not support documents containing format 4 copies or extracts.
No owner documents, catalog, profile, inventory records or launcher were
replaced. The existing purchasing import remains in place.

Verified the installed application on private desktops with isolated
profiles, disposable models and synthetic catalogs. All 74 native test
executions passed (72 distinct checks). All 54 headless catalog, workspace
and purchasing checks passed. Test fixtures came from the development
checkout. Runtime imports came from the installed application. All 32
installed hashes and all backups matched after testing. The working and
development Plus runtime Python sources agree after line-ending normalization.
The modeling session received the handoff to resume.

## Approved development changes · December 15, 2026

The owner subsequently requested installation of this tested batch.
Both copies now include the format 4 reader.

- [Release selection](CROFT_PLM.md#release-selection) searches by number,
  name or change set and filters on project membership and type. Checked
  revisions hidden by a filter block publication, including direct submit.
- [History](ui-ux-specs/COMPONENT_PANEL.md) and [tabs](ui-ux-specs/MODEL_VIEW_WINDOW.md)
  use the definition's part number. The native title uses the built application
  name and version. Document labels, part names and file paths are unchanged.
- [Copy / Extract Bodies](ui-ux-specs/TASK_PANEL.md#copy--extract-bodies)
  pins body picks to the selected feature. Source-independent results store
  a shape with no source links. A linked result can inherit new finishes
  and keep local overrides. The reader supports existing Clone and Extract
  formats. Editing a legacy extract through this panel writes the new format.

Rebuilt FreeCADGui in the retained development tree. The 22 changed Python
modules and test files matched the staged runtime by SHA-256. Native checks
used non-visible private Windows desktops, disposable settings and synthetic
catalogs. The final runs passed all 101 checks with no skips.

- 53 covered geometry, Clone compatibility, exact History and viewport
  selection, sheet extraction, contact errors, appearances, independent
  placements and expressions, Apply, Cancel, editing, Undo, Redo and reopen.
- 48 covered PLM, renaming, part identity and three native panel captures.
  The conversion test used the source-only TestFileContract fixture.

Early runs exposed stale tests for the former face-only default, legacy
format on edit, deleted widgets after Done and different native color
representations. Checks now verify the selected mode, saved links, closed
dialog results and each object's own initial finish. Native captures led
to a narrower initial History column and higher contrast in dark mode.
Validations for missing sources, separated solids, disconnected faces and
duplicate numbers intentionally exercised the error paths. Local verification
only. Hosted CI skipped for the coordinated development push.

## Modeling follow-up · December 15, 2026

These four fixes have since been installed. See the reproductions in
[the modeling log](MODELING_ISSUES.md).

- Add existing keeps the backend quantity controls out of the Tab sequence
  and reserves space for the Ready message so a delayed preview cannot
  move Done during the click. A failed click previously left zero links.
- The native on-view label still follows pointer movement while protecting
  the focused draft. Rebuilt FreeCADGui in the retained development tree.
  A pointer move could erase pending text before the existing confirmation
  handler ran. The exact timing of the original report remains unconfirmed.
- Shared selection fields and Appearance read explicit History nicknames
  without renaming the model or changing references. Clearing a nickname
  resolves the automatic name in the owning part's current History.
- Newly created features that inherit a uniform finish use one material
  across topology changes. The check compares all six supported material
  fields. It leaves mixed finishes intact and does not rewrite old files.

The first broad check found eight failures that also occurred with the
previous development Python modules. Four tests read a connected-edge
preview before its queued update. The other four expected removal below
Loft's two-profile minimum, an older part menu or the pre-November 29
Extrude entry visibility. Tests now drain a pending preview, exercise
removal from three profiles, check the two-profile limit and include
the current menu and visibility rules. All eight passed on rerun.

All 79 distinct native checks passed on private desktops with disposable
settings, documents and PLM catalogs. The first group covered 31 placement
and sketch cases. Another 45 covered Fillet, Appearance and Extrude.
Three additional panel checks initially skipped for lack of the isolated
GUI flag and passed with it enabled. Verified the development runtime
against all 17 changed Python sources and the native rebuild.

## Croft PLM New Part · December 15, 2026

The owner approved the single dialog for development and the working copy.
The gray suggestion uses the same private identity as the new definition.
An empty name follows the effective number. The dialog checks current and
historical PLM reservations, pending files and the local number ledger.
It repeats the check on confirmation and preserves typed values on a conflict.
No catalog migration or automatic check-in is involved.

On private desktops with disposable profiles and catalogs, 32 development
checks and 31 working checks passed. All 42 standalone catalog tests passed.
The first installed run used a suite missing the resume test and expecting a
hidden History header. The rerun loaded the current resume checks and the
matching Technical name header checks from revision 42e1f5a37c as temporary
tests. New Part cases used the installed application and dialog tests.

Backups and hashes are in the local rollback folder
`new-part-20261215-01a27b03`. Only the New Part changes were transferred.
The purchasing, sketch and History updates were deferred at this checkpoint.

## Variable naming rules · December 15, 2026

New or renamed variables require at least three characters
and must begin with a letter or underscore. Sketch formulas, completion and
variable validation now share the same rule reserving one letter followed
only by digits of any length. Existing short names keep their saved bindings
when editing values or notes.

All 51 native checks passed on a private desktop. The checks covered
`X1X` in formulas, digit-first names, a reserved name with 100 digits,
legacy measured notes and recalculation after reopening an older part.
A measured pattern test also failed on the prior code because it checked
Apply before the scheduled preview. The test now runs that pending preview
before the same assertions. Pattern behavior is unchanged.

## Sketch dimension table · December 15, 2026

The approved layout has a compact
ID column, a 40/60 split for the two editable columns and hover help on all
three headers. Read-only cells use a darker background with light text.
Numbering, expressions and variable naming rules are unchanged.

All 29 focused native sketch, variable and validation tests passed on a
private desktop. A sketch with 105 lengths reopened and assigned `L106`
to the next length. The table showed `L100` in full alongside `HolePitch`.
Changing it to 18 mm recalculated `L100 / 2` as 9 mm. A separate check
verified the name rules, duplicate rejection and a cross-sketch formula.
The light-theme offscreen rendering matched the approved preview, including
the tooltips. The native dark-theme capture confirmed readable IDs.

## History column label · December 15, 2026

The development copy now shows **Feature name** beside **Nickname**.
Only the header text changed. The owner requested direct implementation
and deferred the working update. All 14 native History and header sorting
tests passed on an isolated desktop. The panel capture confirmed the label.

## Save Collection · December 15, 2026

The working session reported three denials on the final directory
rename. The [issue record](MODELING_ISSUES.md#intermittent-access-denial-during-save-collection)
describes reproduction on Windows. Only the last rename is retried for
Windows errors 5, 32 and 33. Six waits total 3.15 seconds. Existing names
and other errors stop publication. New local diagnostics distinguish
recovery from failure. The interface, PLM database and collection format
are unchanged.

Tested with disposable profiles on a private Windows desktop. With a
temporary open member in each package, collections of 31 draft and 46
released revisions both encountered four real Windows access denials
and published on attempt five. All 77 member hashes and both collection
indexes matched. No staging directories remained. Separate tests checked
the browser selection, persistent errors, competing names, retry limits
and recovery without reconstructing the snapshot.

All 54 headless catalog, workspace and purchasing checks passed. Two
conversion tests initially lacked the source-only TestFileContract
fixture. Both passed with that fixture and the complete 68-test native
UI and adapter suite then passed in one run. The separate 31/46 member
test passed again alongside all four focused tests on the installed
executable in isolation. Recovery diagnostics recorded the error code,
revision count and five attempts for each size.

After the current part was checked in and the owner session exited,
only `freecad_plus/plm_work.py` was installed. Source, development and
working module SHA-256 values matched. The previous module, update and
manifest are under `rollback/collection-save-20261215-01a27b03` beside
the working application. The owner shortcut still targets the original
launcher. No purchasing modules or release dialog changes were deployed.

## Croft PLM purchasing · December 15, 2026

Initial approval covered the development copy. The owner later
authorized the working installation.

The owner subsequently requested a one-time local catalog import.
The development parser recognizes explicit piece counts with the
Personal Inventory listing label. All 54 catalog, workspace and purchasing
tests passed after this change. The private Supabase source view was
verified before use. Source checksums matched the selected local records.
The import was rehearsed on a disposable copy, then applied after a
verified backup. A separate reopen confirmed new purchasing values
and profile associations. All original catalog tables matched the
pre-import backup. The later installation did not repeat the import.

### Initial development validation

Implemented [purchasing details and private setup](CROFT_PLM.md#purchasing-details)
in the development build. The staged copies of `plm_purchase_columns.py`,
`plm_purchasing.py`, `plm_inventory.py`, `plm_browser.py`, `plm_controller.py`
and both changed test modules matched their source files by SHA-256.
No working installation update or modeling restart was requested.

All 118 tests passed. The 53 catalog, workspace and purchasing tests covered
pricing, exact item lookup, edits, backups and recovery. The 65 native PLM UI and
adapter tests used the development executable on an isolated desktop with
disposable profiles. Link opening and clipboard access were simulated.
An additional one-time import used fictional records in a disposable
database built from both Personal Inventory SQL schemas. The $8.49 pack
of 100 displayed $0.0849 per item in both browsers. Assembly quantity
remained two. The private number stayed out of the catalog, backup,
exported package and views. This initial test used only synthetic records.

## Viewport defaults · December 15, 2026

The owner authorized installation between parts on a clean test run.
The modeling session received the request to finish the current part,
save through Croft PLM and exit. The update waited for the working
process to close. The working copy received only six verified modules
under `Mod/FreeCADPlus/freecad_plus`. The previous five files and the
SHA-256 manifest are in `rollback/viewport-defaults-20261215-01a27b03`
beside the working app. The sixth file, `viewport_defaults.py`, is new.

The [approved starting distances](ui-ux-specs/TASK_PANEL.md#viewport-defaults-for-extrude-and-linear-patterns--december-15-2026)
come from one camera reading per new task. Use one significant digit
when it stays within 5% of the target, otherwise two. Pitch retains up
to three significant digits after division by the number of gaps. For a
100 mm view and five occurrences this gives 25 mm overall and 6.25 mm
between centers. The existing field ranges still apply. The previous
fixed defaults remain available if the camera cannot supply a scale.

A 4 mm view exposed a selection conflict when the 1 mm Extrude handle
projected onto its profile. The sketch region picker consumed a hit
that Coin identified as the arrow. The picker now yields that hit to
the active Extrude dragger. Other region picks follow the existing path.

The six Python modules and four regression files matched the development
runtime by SHA-256. The helper is in both CMake file lists. No native
rebuild, geometry evaluator, file schema, saved expression or Classic
workflow change was needed. Tests used private Windows desktops,
disposable FreeCAD profiles and temporary documents. All 75 development
tests passed. The 28 Extrude checks cover profile selection, the actual
handle drag, camera shapes, projection, fallback values and editing.
The 47 remaining checks cover whole-shape transforms, linear and grid
instances, sketch creation and editing, handles, units, formulas, Undo
and persistence.

All seven focused tests passed again with the installed executable on a
private desktop. The test process verified the loaded locations of
`viewport_defaults.py`, `extrude_task.py`, `transform_task.py`,
`transform_ui.py`, `sketch_pattern_task.py` and `instance_task.py`.
All six installed hashes matched after the checks. The modeling session
received confirmation to reopen using the existing owner shortcut and
continue. No profile or launcher changes were needed.

## Clone · Unite bodies in development · December 15, 2026

The owner approved the native preview with the warning directly under
**Unite bodies**. Commit `0d7510f56b` implements the [panel](ui-ux-specs/TASK_PANEL.md#clone--unite-bodies--approved-december-15-2026)
and [source contract](PARTS_COLLECTIONS.md#united-clones). The shared
Sources error widget moves under the checkbox only in Clone. Preview and
acceptance both validate the original solid geometry and its occurrence.
A successful unrefined union makes one editable local Body and one Clone
in History. The existing per-face Boolean mapping preserves visible source
materials and the boundary between differently finished coplanar faces.

The development executable ran on private Windows desktops with isolated
profiles, disposable models and a temporary Croft catalog. All 68 geometry,
appearance, picking, History, extraction and related checks passed. All
49 split storage, external definition and removal checks passed. The runs
covered 109 distinct cases, including eight new tests. No owner model,
installed file, profile or shortcut was modified by this development work.

- Real panel captures confirmed the unchecked, mixed, invalid and valid
  selections. Gaps and edge or point contact blocked acceptance. The
  shared warning also appeared in diagnostics as `plus_task_error`.
  The intersecting example kept eleven exterior faces and two finishes.
  Its volume changed from 525 to 543 mm³ after editing the second source.
  Reopening preserved the volume and both transparencies.
- Checked one-step Undo and Redo, Apply, Cancel, changing the source count,
  splitting a result in History, repeated occurrences, face overrides,
  independent parent finishes, disconnection and recovery, patterning,
  offline exclusion and restoration. Replacing a missing secondary body
  from another file in the History editor retained the existing result.
  Separately verified the removal review and Undo for a secondary occurrence.

Only these eight Python files under `Mod/FreeCADPlus/freecad_plus` are
needed together. SHA-256 values refer to staged bytes. All baselines were
checked against `54d1ce9aa5`. No native rebuild was needed. Use an updated
reader for files containing united Clones. Installation and restart belong
to the modeling conversation after a verified part save.

| Module | Previous SHA-256 | Verified development SHA-256 |
| --- | --- | --- |
| `clone_ui.py` | `2f04c19789efb3d485660499c0d6fae3dd7c692ac7c9a647583347a44cabcce8` | `1287e79d8f33763ef17fe2930193bd49b0f9e6133b882a36d951396b2faa0a8b` |
| `clone_task.py` | `5056fa437f36adc303da4a60cfd9a5af1937a050eb2058cf9052c81013f974a4` | `62843814bbb1ddb2e9aab959a4c555f420b9f0d4eb371c71e932f243dc5e03ea` |
| `clone_appearance.py` | `2c0264cfdd0f013891d0bf7926566dad235bd4e8af71ec961b61062e8cfea61e` | `1f3351e9289e7230b59605835c7baaf1dfe539cb9a10428eb7643479bb50b8bc` |
| `derived_geometry.py` | `60197ba3d1eafa8777f98af2b4a7cce0c6918b71407adbe424ac21f7b42db98a` | `7d4c4ddbca4b28b70a3bebcfdc69fc568b0aec6f49167d3e29c54dc2395242ac` |
| `excluded.py` | `69d94017b181d35110e715eeaadf26cc317fbfe85f99f4fc4cb89620916d184c` | `e10b06438a19272c93052160e0e367116a91c2c0742aee1efeefe400fc86a662` |
| `document.py` | `3dbdb01f93e9740928ac6aea7a7e9a6361b84710bbae9718ad1335a00f49cea9` | `3d3586050f4e62fe0e5dc8d6391545f812aedcdf3665bc70aca117d1e6808816` |
| `external.py` | `cdd2bf84acc4fff0f23c876140eda0df226c0c1209445a0c29c834936b12c4dc` | `1f4bb05b209c0754e524bd8c9d526278ca9421e427678671b2ecad9673b818f4` |
| `instance_remove.py` | `ba290e1db2d24353ce41af747a27b5782e8e485613b94cdb22564e5c25101301` | `9585fac82873a800eb09cefb89cafe0ae9df2dca2001bb96a1e6c55bd679315d` |

## Bill of Materials and component ownership · December 15, 2026

Commit `3bee7953f8` addresses the [modeling report](MODELING_ISSUES.md).
The second launch started a new global transaction before the task dialog
could reject it. That committed the first sheet. Cancel removed just the
second sheet. The cause of the extra invocation in the owner session is
unknown. The repair prevents recurrence and never removes existing objects.

- `Assembly_CreateBom` checks for an open task and pending edits before
  starting. A failed setup or dialog launch rolls back only the matching
  transaction and leaves a competing task alone. Classic create, edit and
  Cancel still use the native spreadsheet.
- Component files have no supported owner for a native BOM spreadsheet.
  The task holds new settings in memory. An attempt to keep the sheet
  records the reason in the native console and diagnostics. Use Export,
  then Cancel, or view the saved BOM in Croft PLM. No schema changes.
- Export runs the native generator in a hidden document and closes it
  even on failure. Saved roots link to the live model. Unsaved roots
  require a deep copy because FreeCAD cannot link to an unsaved file.
  Native copying may log a PropertyXLink warning about an unsaved document.
  The CSV tests confirmed blank filenames for unsaved roots and the actual
  source path for saved roots. All other exported bytes matched.

Private desktop tests used the development executable, isolated profiles
and disposable models. All seven final focused checks passed, including
the real competing-dialog error, a failed export with Redo available,
read-only placement, component refresh, promotion, save, check-in and
reopen. The reference hash and placement were unchanged. Registered
command retries and real CSV save and Cancel also passed. Before export
isolation the broader run passed 82 of 83 checks. The final placement and
quantity rerun passed 27 of 28. Both reproduced only the existing 50%
transparency assertion described below. No rendering code changed.

Only `Mod/Assembly/CommandCreateBom.py` is needed at runtime. Development
SHA-256 is `97089899301d06c521eb57a6a4236527407a76d3d7d865481ec3cfa329a0ca1c`.
The modeling session reported installing the earlier guard with SHA-256
`0f3077a99997336e357bb3f8f6d6cd90e0e625d248b2aabe1f0b34e72f73bd66`
at a saved part boundary. The final file supersedes it. Installation,
restart and owner-session verification remain with that conversation.

## Remaining five modeling repairs in development · December 15, 2026

Commit `6b3b394216` covers the remaining four medium-priority reports and the
isometric shortcut in [the issue log](MODELING_ISSUES.md). The separate
copy-into-an-existing-draft workflow remains a future test. The development
runtime ran with disposable profiles on private Windows desktops. No owner
model, live catalog, installed runtime or shortcut was changed here.

- [Resume New](CROFT_PLM.md) reads saved display values from identity-checked
  archives. A missing or unverifiable header keeps the recovery entry and
  logs `plus_pending_label_unavailable`. Opening still validates both IDs.
  Toolbar Check In now distinguishes the active workspace from a background tab.
- [History Delete](ui-ux-specs/COMPONENT_PANEL.md) uses the existing review
  and dependency checks for a solid transformation and its own native Body.
  Check the `Remove transformation` breadcrumb. No sweep of old files runs.
- Standard Views remembered Isometric by registering its shortcut twice.
  The native group now keeps its own binding and shows the child tooltip.
  The two enabled actions sharing 0 were reproduced. The intermittent Qt
  warning itself did not appear in the private test session.
- Unchanged mesh, datum scale, sketch visibility and color controls no longer
  overwrite view properties when another page is applied. The fix compares
  restored control values and leaves document modification flags alone.

The 11 focused tests passed. The broader run passed 54 Croft tests, 13 History
naming and operation tests, nine pattern appearance tests and four shape
transform tests. The Croft suite included a previously missing digest import
in the saved-collection test. One of eight additional TestHistoryVisibility
tests passed. The same seven failures reproduced with the original
`fd5bb1c08b` History handlers on the same native runtime. They cover origin
and group visibility, activation, a sketch tooltip and a task guard. Those
behaviors and tests were left unchanged. No tests were skipped.

A second test process resumed a saved two-row part with its new name, number,
both identities, file path and distinct finishes intact. Three presses of 0
from top view reached isometric. Save wrote a thumbnail. Toolbar Check In
preselected the component and stored matching bytes. In a duplicate, removing
both patterns left only two differently colored source solids after reopening.
Checking in the duplicate preserved the original revision hash. Separately,
three saved models stayed clean after an on-view tool preference change,
including two checked-in drafts. The preference-only change and unchanged
reapplication each caused zero view-property writes. An intentional display
edit still propagated and a real unsaved change remained undoable.

The development build linked successfully. The six required runtime files
for this follow-up have the following SHA-256 values. Python sources and
the two updated test modules matched the staged development copy.

| Runtime path | SHA-256 |
| --- | --- |
| `bin/FreeCADGui.dll` | `bf061daa0ed1a5bd8e2deb933b64113cdfce7b3fbcc6a786b7fe54d09be63110` |
| `Mod/Part/PartGui.pyd` | `40f9669b1dfbe992ef6d29fc9918590e8784778cb48d5f1b05ec9210b03e53d7` |
| `Mod/Sketcher/SketcherGui.pyd` | `a8e6e1c00b8fac6d284ec7cb9cb0a8c09228c3b64cefe5d730ff60aef6f5bfd4` |
| `Mod/FreeCADPlus/freecad_plus/panel.py` | `96f3be079d30205e8ece175f06960e063f6f02efeff56d4bb8c3c07db383d3ee` |
| `Mod/FreeCADPlus/freecad_plus/plm_controller.py` | `76cbe7e68ef3d437e5a42b74a65d39ab10c2c33e4144906b3acfdd9836ba3524` |
| `Mod/FreeCADPlus/freecad_plus/plm_work.py` | `8ce3c7653befca6a5c9debabe892d03796a8353e58d0dfe1657f3a625f1bdfec` |

These versions supersede the three overlapping runtime files in the earlier
checkpoint. An installed application must receive the verified files while
closed before restarting. Installation and owner-session checks remain with
the modeling conversation.

## Four modeling repairs in development · December 15, 2026

Commit `42e1f5a37c` addresses the four prioritized [modeling issues](MODELING_ISSUES.md).
The development build and disposable Windows profiles ran on a private
desktop. No owner model, catalog, installed application or shortcut was used.
The existing picker, property editor, Clone and Extrude tasks retain their
controls. See [component behavior](ui-ux-specs/COMPONENT_PANEL.md),
[Extrude Add](ui-ux-specs/TASK_PANEL.md) and [Croft placement](CROFT_PLM.md).

Before the change a reserved number left Edit part number active and
Apply followed by OK left Placement active, both with no document
transaction. Number validation now runs before opening the edit. Look
for `plus_part_number_rejected` in the diagnostic log. The native Plus
Link Placement task tracks its transaction ID through Apply and cleanup.
It leaves a different active ID alone. Keep the transaction guards.

The focused native run passed all six tests. These covered rejection,
immediate retry and Undo, placement with Clone and Cancel, the bridged
pattern and a short web, a sole hidden target, promotion from a preview
with a pinned child and nested assembly cancellation, retry and stale
view rejection. The sole-target test now checks the shared preview
backend and the Add target layer instead of the unused legacy field.

The final broader run passed 58 of 59 with no skips. TestPartIdentity,
TestTargetCoordinateWorkflow, ExtrudePanelTests, ten TestPLMUI cases and
all other TestPlacementWorkflow cases passed. The remaining assertion in
`test_all_native_styles_refresh_translucent_copy_without_source_writes`
expects every material to have at least 50% transparency. The same assertion
failed with the original Python modules and tests from `065acb2837` on the
development runtime. The existing shared preview assigns 30% to shape
materials. No rendering changes or hosted runs were made.

The local FreeCADGui target linked successfully. The development
`bin/FreeCADGui.dll` SHA-256 is
`eac542bb41676475acd81afadc1a774abe168d5427cd7bf367d2292b9e6f89da`.
The seven runtime modules in `Mod/FreeCADPlus/freecad_plus` are
`part_identity.py`, `component_add.py`, `extrude_task.py`, `extrusion.py`,
`modeling.py`, `plm_controller.py` and `plm_work.py`. All seven and the
four updated tests matched the development source by SHA-256. A restart
alone cannot deploy the native and Python changes. Owner installation
and verification are separate from this development checkpoint.

## Union face materials and History names · December 15, 2026

Installed `5e3e0686c1` and `51371224ed` after a managed save and a clean
exit. Verified the base, backup and destination hashes for five modules
and relaunched from the unchanged owner shortcut. All eleven focused
TestBooleanFinish and TestHistoryNames checks passed in both development
and installed modules with an isolated profile. No native rebuild.

In the maximized owner application resumed the saved terminal section
through Croft. Double-clicking the technical name reopened Boolean with
the original target, two tools and one body. Accepting restored the
source finishes. See [modeling issues](MODELING_ISSUES.md). History
showed separate automatic names, operation suffixes and existing
descriptions. Double-clicked the nickname, changed it, and verified
Undo and Redo. The saved override preserved the original feature label.
Croft confirmed the checked-in in-work draft and two-color thumbnail.

## Modeling checks for duplicate assemblies · December 15, 2026

Verified two narrow repairs in the development sources and in the owner's
installed Plus 2.0.0. Each deployment followed a normal exit, a base-file
check and a rollback backup. Verified target hashes and launcher and used
the same desktop shortcut. The combined installed run passed all seven
TestBooleanFinish and TestPendingFolders tests. Temporary path markers and
mock opening calls isolated the folder tests from the owner's catalog.

- `92b50c68a9` keeps uniform Boolean finishes synchronized with face count
  while leaving mixed face overrides alone. The owner UI produced one
  natural-white solid with 76 materials for 76 faces after resizing a
  duplicate with two patterns. No manual color correction was needed.
- `a4ab4ce6eb` preserves nested Croft duplicate paths in Resume New. The
  installed app recovered the original, previously inaccessible pending
  draft after restart. Verified the same saved name, number, fully
  constrained shoulder sketch, promoted body, two patterns and final
  union. Check-in recorded just the new draft and one pinned child.
  Closed the file and confirmed no checkouts. See [modeling issues](MODELING_ISSUES.md).

## Owner installation and modeling verification · December 15, 2026

Installed the 18 runtime modules from `fdcdabd304` in the owner's Plus 2.0.0
after saving the pending Croft model and closing the application. Verified
the 17 prior files against the base commit, backed them up with a SHA-256
manifest and verified all destination hashes including the new excluded.py.
The desktop launcher and profile are unchanged. All twelve focused tests
listed below passed against the installed modules in isolated runs of
eight, two and two. Reopened through the owner shortcut.

In the owner UI, placed a managed child, promoted both whole bodies,
excluded the child, closed the source and created four editable patterns.
The reopened parent retained one carrier and 80 contact solids with no
native child file links. Croft checked in the parent with one pinned source.
The original checkout matched the source revision byte for byte and ended
without creating a new revision. Both documents were closed.

## Independent child loading, repair and removal · December 15, 2026

Owner approved the four Part Type tooltips, true unloading and the Remove
instance warning with explicit deletion of the listed features. See the
[file contract](PARTS_COLLECTIONS.md#excluding-an-independent-child--december-15-2026)
and [component panel](ui-ux-specs/COMPONENT_PANEL.md). Changing revision
retains the existing Clone. Removing a child can delete named clones and
dependent linear or polar patterns, with separate confirmation.

Verified the development modules against the Plus 2.0.0 runtime in isolated
profiles with disposable native documents and a temporary Croft catalog.
The Qt renders from source matched the approved Part Type and Remove instance
images byte for byte. No owner model or vault was used in these tests.

- TestSplitStorage exercised the Parts and grouped Assembly actions, mixed
  placement Undo and Redo, an open editor with pending changes, mismatched
  identity, an offline child and an editable pattern. Both missing-body cases
  used the existing History editor to repair the same feature. The downstream
  pattern volume changed from 2400 to 2700 cubic millimeters and retained its
  native identity after reopening.
- TestPLMAdapter and TestIndependentFiles covered check-in, two pinned
  occurrences, checkout, restoration, and rebasing a copied parent without
  loading its source. TestInstanceRemoval covered confirmation, Cancel,
  changed names, unexpected consumers, unaffected sibling clones and Undo.
  A separate unloaded-child case removed a two-stage pattern and restored
  the entire chain without opening the child file.
- Some combined offscreen Qt runs terminated after OpenGL context errors.
  Used separate test processes and hidden Windows Qt windows for the native
  popup, keyboard, selection and rollback checks. The Part Type and Remove
  instance keyboard tests both passed. The revision fixtures intentionally
  emit a missing-source diagnostic before the repair.

The initial tests covered source only. The subsequent owner installation
is recorded above. No executable rebuild, bulk migration or PLM release.

## Owner installation and modeling checkpoint · December 15, 2026

The modeling session saved its working copy through Sketch 04 and closed
FreeCAD Plus. After confirming the installation was idle, installed the
15 changed Python runtime modules and the native SketcherGui.pyd from
the development tree through `550ce90348`, including `f3f96a7088` and
`a5c4e725dd`. Verified all 16 installed and original SHA-256 hashes.
Rollback files and the manifest are under
`rollback/20261215-modeling-550ce90348` relative to the local FreeCAD
Plus build root. Restore the original files to the same app-relative
paths only with the app closed. Check the manifest before restoring.
The desktop shortcut still points to the existing launcher and directory.

The installed FreeCADPlus.exe passed 24 targeted Windows checks without
skips. Two additional installed tests repeated the reported holder width
edit and Croft renumber, title, resume and check-in workflow. All used
isolated profiles, temporary data and verified installed module paths.
No live library migration or hosted build. Modeling resumed from the
saved insert. Record follow-up issues in the
[modeling log](MODELING_ISSUES.md).

## Component modeling follow-up · December 15, 2026

Used the existing development FreeCADPlus.exe and isolated Windows desktops
with disposable profiles, synthetic geometry and a test Croft vault. No
owner deployment or live model changes in this pass. The 12 edited Python
modules and tests matched the development copies by SHA-256.

Reproduced three failures before editing. Clicking the Length caption
sent focus to a scroll area, a slot through a PCB broke Text, and a
linked pattern could not grow with a mirror on its unchanged first body.

- Bound dimension and Result name captions select the visible editor.
  Rapid keyboard entry produced Optical windows at 1.28 mm. Separately,
  16 alternating Ctrl+V pastes passed in the shared Qt fields on a
  private clipboard. A full offscreen viewport showed graphics errors,
  so the 3D checks used the Windows platform. The original desktop
  automation timing remains unconfirmed.
- Text stores an optional source-local frame with its existing recipe.
  A unique interior anchor can recover a planar fragment, including a
  reused face number. Checked preview, accept, reopening, a legacy
  placement, ambiguous anchors and a removed face. If recovery fails,
  edit Text and choose the intended support explicitly.
- Linked patterns and completed sketch edits can keep a mirror, compound
  or Text dependency on a retained output at the same ordinal and solid
  volume in component coordinates. Moving or dropping a referenced output
  still blocks the change. Checked rollback and unchanged links.
- The combined suite exposed an additional projection failure after
  refinement and a length edit. Preserve flat placement history only
  when every stored Extrude name and index agree. Tests verify a fresh
  attached sketch, rejection of a partial match, and the projected edge's
  actual position after two length changes, save and reopen.

Final Windows groups passed 32, 38 and 24 checks with no skips, covering
83 distinct tests. This included Sketcher constraints and deferred updates,
native editing, document titles, PLM resume and check-in. Intentional
negative tests include missing Text support and unsafe output removal.
Local targeted verification only. No hosted matrix or owner release.

## Extrude face references on dimension edits · December 14, 2026

A width edit of a rectangular extrusion left an attached sketch with
`?Face6` and a missing plane diagnostic. The affected sketch was repaired
in the UI by attaching to XY with its original height offset. Reassigning
an unchanged ElementMap can flatten native child maps. Extrude now writes
the map only when refinement adds aliases. Existing broken references
still require repair.

The map-only regression failed on the previous code and passed on the
fix, including alias addition and rejection of an unrelated name. Both
Python files compiled. After backing up the installed extrusion.py under
`rollback/20261214-extrude-face-map`, replaced just that module and
restarted the owner installation via its shortcut. A new sketch attached
to a cut face retained its support through depth edits from 11.7 to 11.6
mm and back. Saved history recomputed cleanly. This exercised a cut in
the UI. The full native suite was not run.

## Six modeling issues · December 14, 2026

Development only. Used the separate FreeCADPlus.exe under the development
build with its SketcherGui and Plus modules. Final tests ran on isolated
Windows desktops with temporary configuration, synthetic documents and a
test-only Croft vault. No owner installation, migration or release edits.

- Clicking the live dimension value selects the expression. A pending
  target request cannot take focus from a newer edit. Verified keyboard
  input and a Qt MIME paste with Optical windows and 1.28 mm. The original
  automation timing was not established.
- Split owners use the part display name in the document title and tab.
  Verified Undo, Redo, Document.xml, reopen and managed check-in. Paths
  and identities stay stable. The legacy multi-definition title is independent.
- Text accepts a unique matching oriented plane on the original feature
  after reference loss. A missing or ambiguous match requires a new pick.
  Saving the repaired Text updates its native link.
- Finished sketch edits and standalone linked patterns preflight disjoint
  Extrude outputs before recompute. Checked growth, shrinkage, saved visibility,
  Undo, Redo, reopening, and refusal to remove referenced outputs.
- The native naming bridge skips file occurrences and checks local History.
  Verified both accept and cancel on an actual native fillet.
- Sketcher tests competing snaps incrementally when batch diagnostics fail.
  Verified concentric circles with entered dimensions, normal mouse drawing
  and separate on-view entries.

Built FreeCADMain, FreeCADPlusScripts and SketcherGui. All 17 changed
Python files matched the staged development modules. Two final GUI runs
passed 28 and 35 tests with zero skips. Coverage included the full Text,
deferred sketch update and sketch creation/task tab classes. The PLM
tests caught a false dirty flag during title restoration. After correction,
resume and check-in passed, unsaved changes still blocked publication,
and a modified child stayed dirty when its parent opened. Negative tests
intentionally exercise an ambiguous face, open profile, duplicate number
and failed task entry. This was targeted regression testing.

## Pattern preview redraws · December 14, 2026

The installed Linear Pattern task kept rebuilding its overlay and draggers
on a stationary preview. A sampled stack repeatedly reached the scheduled
preview callback. Skip redundant scheduled presentations for standalone
panels, while preserving explicit refresh and changed inputs. Saved the
previous installed module under rollback/20261214-preview-standalone.

Retested in the owner's maximized FreeCAD Plus from a resumed PLM part.
Changed X to Y, entered count 7 and pitch 2.54 mm, accepted, reopened,
undid and saved a two-source pattern. Confirmed the saved source list and
recipe. Added a GUI regression case and checked Python syntax. Did not
run the separate isolated GUI suite.

## On-view sketch entry · December 14, 2026

Typing two measurements separated by Tab could append the second to the first.
Transient 3D view quantity editors now publish pending numeric input before
Sketcher handles Tab and Enter. Ordinary form fields keep their existing behavior.
Tested the owner's maximized application after restarting through the desktop
shortcut and resuming a PLM working file. The rectangle solver showed fully
constrained, with separate 17.8 and 21 mm dimensions. A read-only check of
the saved sketch confirmed both extents and the centered origin. Retained
the previous installed module in rollback/20261214-on-view-commit.
Added regression coverage and checked Python syntax. The isolated GUI suite
was not run.

## Text attachment display · December 14, 2026

Preselecting a PCB face exposed an internal mapped name in Text. Use the
same native subelement parser as Plane for display only. Restarted the
owner shortcut, resumed the saved draft through PLM, confirmed the same
selection displays Face10 and completed an attached label and extrusion.
The owner rollback copy is in `rollback/20261214-text-attachment`.
Syntax checked the implementation and test for plane, plain and mapped face
names. The isolated GUI test suite was not run.

One Bottom-view shortcut warning appeared after Appearance and Save.
Repeated direct view changes and Save followed by Bottom and Fit All
worked without a second warning. Shortcut bindings remain unchanged.

## Removing shared results in History · December 14, 2026

Recursive removal of a compound could leave unowned features in an otherwise
editable component. The History Delete key now checks ownership and dependencies
before confirmation and again before mutation. The transaction validates the
result and rolls back on failure. Diagnostics record the operation and report
panel errors. The owner installation has a rollback copy in
`rollback/20261214-history-delete`.

On an independent PLM draft in the owner's FreeCAD Plus, tested No, Yes, Undo
and Redo on a two-member compound and a 22-body text extrusion. Verified the
source objects remained editable, removed the unused inputs and checked in
the revised part. Syntax and installation hashes checked. No alternate profile.

## Member colors and small lettering · December 14, 2026

Tested the Appearance controls through the owner's maximized FreeCAD Plus
shortcut on a PLM draft. Verified distinct pin and housing materials, shaded
white text, and persistence through Resume New. Reapply a uniform body color
if the number of faces changed, or use member colors on a compound. The options
are explicit and leave the default rendering unchanged. Syntax checked
the modules and extended GUI test. The separate profile suite was not run.

## Native collection snapshots and model editing · December 14, 2026

In Croft PLM Search, Save Collection exports the listed saved revisions into
a new folder under collections in the selected vault. Saved collections in
the sidebar retain the original revision IDs. The project view continues to
show current revisions. Checked nine exported file hashes and verified that
the list persisted after reopening the owner installation.

Verified live Text offset changes and collapsed summaries in History.
Expanding a four-character legend to 22 glyph solids preserved a uniform
finish. A sketch driven by the Plus attachment solver now shows its computed
Placement as read-only. Edit dimensions in the sketch or change its support.
Rebuilt SketcherGui and verified that Lock Position warns on a selected
dimension and preserves the fully constrained sketch.

Added GUI regression cases. Syntax checked the Python changes and tested
the workflows through the installed UI. The isolated-profile suite was
not run during this owner-installation session.

## Compound, Appearance and PLM working files · December 14, 2026

In the owner installation, selecting a patterned multi-output Extrude used
to affect only the first body. Reproduced with four contacts. Verified the
new selection counts for four and twelve outputs, material preservation,
header hide and restore and clean History after reopening. The native
compound now uses current Body links for tips within the component.

New working parts are indexed separately from published revisions in the
catalog-specific profile. Verified Check Out, Duplicate, close, Resume New
and first check-in through the installed UI. Also registered the preferences
icon. Syntax checks passed. Added regression cases for compound membership
and resuming unsubmitted parts. The disposable-profile suite was not run.

## First-time vault setup · December 14, 2026

Reproduced a failure in Preferences when entering a new vault directory. Explicit
first-time setup now lets the catalog create the final folder under an existing
parent. Reconnection still requires the catalog and the vault. Verified on the
owner installation through Preferences, the Connected indicator, persisted paths,
vault marker and local catalog. Added a GUI regression case for initial setup
and missing storage. The disposable-profile GUI suite was not run.

## Windows GUI identity · December 14, 2026

Windows UI Automation associated the running Plus window with stock FreeCAD.
The owner approved renaming the existing GUI executable in place to FreeCADPlus.exe.
The desktop shortcut still points to the same launcher. The launcher and the existing
Plus document open command now target the renamed binary with the same profile.
The binary hash matched before and after the rename. Verified the maximized Plus
window, Open document and History using the owner's installation. The Windows
output name and packaging references have been updated for future builds.
No binary rebuild or installer run was performed.

## Managed slicing · December 14, 2026

The optional [Croft PLM workspace](CROFT_WORKSPACE.md) now shares schema 6. Both clients read project setups and archived output summaries. PrusaSlicerPlus owns plate capture, protected drafts, local FFF slicing and verified file export. Physical print records stay separate.

Updated the shared package and native module lists with rollback copies of the previous development files. The isolated native FreeCAD run passed 91 tests across catalog, workspace, adapter and GUI. The separate cross-package test opens the same published CAD pin and verifies the restored setup and output.

## Croft PLM native backup and recovery · December 14, 2026

Subsequent [shared workspace](CROFT_WORKSPACE.md) work adds schema 5 and a document tab.
Direct chat approval covered the shared workspace in both applications. Updated the
development runtime after preserving the prior module files. All 91 catalog, adapter
and native UI checks passed with isolated fixtures. Repeated the live workspace check
after adjusting the inspector and verified selection recall. A second client read
the published mesh and wrote a print record using a separate disposable database.
[Native workspace](evidence/croft-plm-workspace/components.png).

The installed development runtime offers **Backups & Recovery…** in
Croft PLM Preferences. [Verification and rollback](evidence/croft-plm-native-recovery/README.md)
cover the staged and installed application. The existing vault, owner
profile and personal documents were outside the test scope.

## Croft PLM Step 9 · December 14, 2026

All nine FreeCAD steps are complete in the development runtime. Import
accepts a verified conversion map. Catalog upgrades and recovery validate
historical links and stored files. [Checks and rollback](evidence/croft-plm-recovery/README.md)
cover isolated profiles, four schema versions and a simulated crash.
Owner documents, live vault, database and preferences were left alone.

## Croft PLM Step 8 · December 14, 2026

Installed multilevel BOM and where-used totals, revision comparison and
validated historical reconstruction. [Native evidence and rollback](evidence/croft-plm-history/README.md).
Schema 4 is unchanged. Tests used isolated profiles and synthetic files.
Step 9 covers migration, recovery and regression testing.

## Croft PLM Step 7 · December 14, 2026

Installed nested assembly revision updates, coordinated replacements,
exact historical selection and native validation before commit.
[Verification and recovery](evidence/croft-plm-assemblies/README.md).
Schema 4 is unchanged. Owner files and preferences were untouched.
Step 8 covers BOM, where-used, comparison and historical reconstruction.

## Croft PLM Step 6 · December 14, 2026

Installed release validation, scheduled replacements, early retirement
and effective-date history in the FreeCAD Plus development runtime.
[Verification and recovery](evidence/croft-plm-release/README.md).
No owner profile or data was changed. Step 7 covers revision-controlled
assemblies and dependency management.

## Croft PLM Step 5 · December 14, 2026

Installed checkout persistence, selective check-in across separate
working files, numbered change sets and distinct end-checkout and
abandon-draft actions. [Verification and rollback](evidence/croft-plm-checkin/README.md).
No owner vault or profile was configured. Step 6 is the next scoped review.

## Croft PLM browser · December 14, 2026

The nine-step owner plan supersedes the earlier three-item checklist.
[Step 1 follow-up](evidence/portable-assembly-copy/README.md) fixes
assembly relocation. [Step 4](evidence/croft-plm-browser/README.md)
covers creation, reviewed import, browser navigation, opening exact
revisions, duplication and package export. The next scoped review is
Step 5. No owner data was configured or migrated.

## Croft PLM controls — December 14, 2026

Installed [Step 3](CROFT_PLM.md) in the FreeCAD Plus 2.0.0 development
app. It remains off by default. Enable it under Edit → Preferences →
Croft PLM. No owner profile, CAD file, database or Drive folder was
configured. [Native validation and local rollback](evidence/croft-plm-ui/README.md)
cover this Python module update. Packaging and cloud sync are separate.

## Croft PLM database and revision engine — December 14, 2026

Installed the optional [step 2 engine](CROFT_PLM.md) with a saved-archive
adapter. The development app leaves PLM off at startup. No owner catalog or
Drive folder was created. The engine supports check-ins, draft promotion,
abandonment, date effectivity, pinned assemblies, comparison, recovery
and historical checkout. User-facing controls remain a separate step.
[Checks](evidence/croft-plm-engine/README.md)

## Independent files and collections — December 14, 2026

Installed the approved Parts controls in the FreeCAD Plus 2.0.0 development
app. Use **Files & collections** for independent parts, collection indexes
and copy-only legacy conversion. Ordinary New still creates a schema 10 file.
No owner documents were opened or converted. PLM revision control is separate.
[Workflow](PARTS_COLLECTIONS.md#using-independent-files-and-collections) ·
[Checks, remaining failures and rollback](evidence/parts-collections-phase9/README.md)

## Part numbers and component columns — December 14, 2026

Installed the two sortable columns in FreeCAD Plus 2.0.0 while keeping
the installed schema 10 storage and the separate branch storage contract.
Seven installed checks passed and an independent process reopened the
assembly and verified stored identities. Three older panel checks also
fail on the unchanged source. [Evidence and rollback](evidence/part-identity-20261214/README.md).
The broader PLM lifecycle and the collection panel remain separate work.

## Design Layers — December 14, 2026

Layers is installed in the existing FreeCAD Plus 2.0.0 development app.
The Design toolbar opens a compact dock. History separates an object's
visibility from its layer's visibility using neutral eyes. The eleven
Layers tests passed, including in the installed runtime. A separate process
reopened a saved fixture successfully. Nine older component checks failed
and each failure also occurred without Layers across the comparison runs.
The installed app retains the pre-conversion storage version. The isolated
branch check also covered the new part format. See [screenshots, test
comparison and rollback](evidence/design-layers-20261214/README.md).

## Parts and collections — phase 8 conversion

Explicit conversion of legacy Plus documents now produces separate
parts, collections and an identity map. The isolated build passed 98
tests and a fresh-process edit and reopen of the relocated aircraft.
Only synthetic copies were converted. The installation still matches
the original manifest. [Evidence and rollback](evidence/parts-collections-phase8/README.md).

Phase 6 panel approval and the full phase 9 regression suite remain open.

## Parts and collections — phase 7 backend, December 14, 2026

Independent file creation, lazy collection opens, verified copies and
explicit relinking are available on the migration branch. A delayed
native close now checks the document session before releasing a hidden
dependency. The isolated build passed 82 tests and a fresh process
reopened two assemblies with four placements of one shared M5. The
working app still matches the phase 1 manifest.
[Evidence and rollback](evidence/parts-collections-phase7/README.md).

Phase 6 remains open for approval of the Parts panel screenshots.
Phase 8 conversion has not started. No installation or owner file changed.

## Parts and collections — phase 5 only, December 14, 2026

The migration branch supports ordered membership, nesting, shared groups,
cycle checks and optional attachments. Writes check for stale collection
snapshots. Damaged attachment metadata survives without replacement.
The isolated runtime passed 21 new tests and 40 existing tests plus a
fresh-process reopen of a copied folder. The working app matches the
phase 1 manifest. [Evidence and limits](evidence/parts-collections-phase5/README.md).

Phase 6 will use the resolved member data to organize the Parts panel.
No interface, default document format, owner CAD files or installer changed.

## Parts and collections — phase 4 only, December 14, 2026

Save follows the explicit Edit context in split assemblies. Undo and Redo
use native transaction order. The assembly refreshes linked results after
edits and on restore, including same-second source saves. In an isolated
runtime 11 new and 71 existing native tests passed. All 15 file-contract
checks passed under both Python runtimes. [Evidence and rollback](evidence/parts-collections-phase4/README.md).

The working installation still matches the phase 1 manifest. Ordinary New
remains schema 10. No conversion or owner document changes. Phase 5 covers
collection membership, nesting and cycle checks.

## Parts and collections — phase 3 only, December 13, 2026

Explicit split creation now supports independent native parts and assemblies
in the migration source. An isolated FreeCAD Plus runtime passed 18 new
storage checks, 42 existing regressions and fresh-process reopening of
both layouts. The owner installation remains unchanged. Ordinary New still
creates multi-part files. No conversion, collection browser, default switch
or installer changes were made. [Evidence and scope](evidence/parts-collections-phase3/README.md).

## Parts and collections — phase 2 only, December 13, 2026

The [file contract](PARTS_COLLECTIONS.md) and source-only validation module
are based on phase 1 commit `77dc4ef06ccad40d3251587b01b0806210fe2803`.
All 15 checks passed on Python 3.12.14 and the app's bundled Python 3.12.10.
The four frozen CAD archives matched their SHA-256 values. The checks
include repeated placements, missing and mismatched references, distinct
paths sharing IDs, collection encoding, invalid payloads and cycles.

No build, installation, native GUI run, file conversion, hosted CI matrix
or PLM integration occurred. Keep schema 10 active. Phase 3 will need to
connect the split metadata to native save and restore and verify compatibility.

## Parts and collections — phase 1 only, December 13, 2026

Work continues on `codex/parts-collections` from the annotated source tag
`rollback/pre-collections-959fa965a3`. The prior development branch remains
at its original commit. The local app recovery archive is outside the
checkout. The restored executable opened the four synthetic baseline files
and passed the linked edit, recompute, Undo/Redo and reference checks.
No application code, file formats or owner documents changed.
[Recovery procedure and evidence](evidence/parts-collections-phase1/README.md).

## Image Trace curve fitting — December 13, 2026

Installed the refined fitter. The sharp and blurred gasket examples each
dropped from 44 edges to 19. All 32 installed Image Trace checks and 29
related regressions passed. Existing profiles keep their original fit until
the next accepted task edit. Restart Plus to load the changes.
[Measurements and checks](evidence/trace-fit-20261213/README.md).

## Image Trace — December 13, 2026

Installed **View → Reference → Image Trace**. All 24 installed checks,
28 noisy and blurred gasket variants, four DXF round trips and a fresh
document reopen passed. Two broader 137-test runs each missed two
different GUI interactions. All four passed on isolated reruns. Restart
Plus to load the feature. [Delivery and checks](evidence/image-trace-20261213/README.md).

## Text, placement and multi-body Extrude — December 13, 2026

Installed the approved Text task, shared Reference Image anchors and separate
New bodies. All 73 installed workflow checks passed. Of 40 additional Extrude
regressions, 39 passed and one loose-curve visibility failure was reproduced
before installation. All 1,345 supported font samples passed. A fresh process
reopened seven result bodies. Restart Plus to load the update.
[Delivery and limitations](evidence/text-profile-20261213/README.md).

## Fixed to parent (Ground) — delivered December 10, 2026

Approved single Assembly toolbar button immediately captures each selected
component's pose relative to its direct parent, with no task panel. Multiple
children/parents, Undo/Redo, deletion and persistence pass. All 63 source and
63 installed assembly checks pass, plus copied relay and fresh-process reopen.
Eight Python files installed, 352 protected files and five original CAD files
unchanged. Restart Plus. [Delivery](evidence/fixed-parent-20261210/README.md).

## Assembly constraint crash repair — delivered December 10, 2026

Fixed the complex-selection Coin buffer lifetime crash and guarded singular
Plus Gears/Belt inputs. All 13 constraint lifecycles pass in the installed app;
61 checks pass overall, with three unchanged baseline non-assembly failures.
The copied owner assembly passes all 13 command entry/cancel checks and Fixed
apply/solve/save/reopen. Five original CAD files and 353 protected app files
are unchanged. Four payloads installed with rollback; restart Plus.
[Validation and delivery](evidence/assembly-constraints-20261210/README.md).

## Saved-model backup cleanup — delivered December 10, 2026

Automatic cleanup after successful save and committed close is installed, covering
model tabs and application exit. Native failure/discard/cancel paths retain backups.
17 source and 17 installed checks pass; four Python files installed and 298 protected
files unchanged. Restart Plus. [Evidence](evidence/backup-cleanup-20261210/README.md).

## Parts deletion repair — December 8, 2026

Owner approved and implemented: Parts Delete reviews the definition and local
instances, removes their owned content in one transaction, and preserves other
parts. Reference/context guards prevent corrupting dependencies. Real-file Qt
Delete/Cancel, Undo/Redo and saved-copy reopen pass with original files unchanged.
Five scripts installed, 293 protected files unchanged; restart Plus to load them.
[Checks, approval and installation](evidence/part-delete-20261208/README.md).

## Coordinate display and split-import cleanup — delivered December 7, 2026

Ancestor construction filtering and image-label alpha are corrected. Split solid
imports no longer retain a duplicate source compound. Eight payloads installed;
287 protected files unchanged. The owner's backed-up 56-part document is saved
and reopened with geometry, organization, appearance and visibility preserved.
57 focused checks pass; four pre-existing failures reproduce on the old app.
[Delivery and evidence](evidence/coordinate-import-20261207/README.md).

## Actual STEP focus follow-up — delivered December 7, 2026

The 56-solid owner file exposed a nested linked-cache path truncation missed by
the earlier checks. Native correction is built and installed with rollback.
All 56 installed real-file activation/fade/mouse-pick checks pass, along with
ten focused staged regressions. Source STEP, materials, visibility, identities
and Undo remain unchanged. Two payloads delivered; 296 protected files unchanged.
Owner session remains open; restart Plus. Private screenshots stay local.
[Root cause, receipts and delivery](evidence/component-focus-file-20261207/README.md).

## Active-part fade and viewport component selection — December 7, 2026

Owner approved the direct preview. Installed: native view-local fade now includes
isolated assembly descendants; geometry picks project to Parts and exact Assembly
occurrences without changing active context or native face/edge selection.
Five focused staged cases and actual mouse-click capture pass. 122 targeted
installed checks pass; two old fading checks reproduce unchanged baseline failures
and are excluded, along with previously documented obsolete Components assertions.
Five delivered files have rollback copies; 293 protected runtime/settings/launcher
files remain unchanged. Restart Plus. [Scope and evidence](evidence/component-focus-20261207/README.md).

## STEP solids and optional child parts — delivered December 7, 2026

Both previews were explicitly approved and implemented. Stage 2 exposes all
individual solids for grouping, visibility, isolation and move/copy membership;
Stage 3 sews only loose surfaces. Optional **Make each solid its own part** creates
child parts within the preserved source hierarchy and retains hidden originals.
Typed guards tolerate native numerical roundoff and avoid display-meshing bounds;
version-1 face groups remain readable without automatic migration.
123 source and 123 installed checks pass. Actual STEP-with-colors import of the
owner's file preserves all 56 solids through organization and reopening. Optional
child parts each match their original solid's volume, center and colors exactly.
Source file is unchanged. Six script copies delivered with rollback; 302 other
runtime files and the owner's session/settings remain unchanged. Restart Plus.
[Contract, installation and direct screenshots](evidence/step-solid-groups-20261207/README.md).

## STEP review handoff and cursor correction — December 7, 2026

Visible stage navigation and direct import-to-surface-review now match the
approved workflow. Solid-only sources explain why no sewing is required.
The reported spinning cursor reproduced as an idle review with a native cursor
override; normal pointer and actual mouse response are verified after repair.
111 source/installed checks pass; two scripts delivered with 306 other runtime
files preserved. Restart Plus. [Evidence](evidence/step-handoff-20261207/README.md).

## STEP menu/reader routing repair — December 7, 2026

The reported File Import > STEP with colors bypass now routes ahead of native
options. Open, Part import filters, direct open/insert aliases and compressed STEP
share the reviewed intake; recent/drop paths use the same dispatcher. Five script
copies are delivered with rollback and 303 unrelated runtime files protected.
No final native library changes; restart Plus to load the scripts.
106 source/installed checks pass. Actual installed menu Import/Open, recent-file
activation and empty-workspace drop each review and apply successfully, with no
pending transaction and the organizer available afterward.
[Entry-point matrix and verification](evidence/step-routing-20261207/README.md).

## Automatic surface grouping strengthened — December 7, 2026

Find groups now uses aligned full boundaries, retained shell identity and native
sewing checks. Coincident contact faces and competing edge matches remain for
review instead of silently merging touching parts. The two-file update preserves
the existing approved controls and requires a restart of the same Plus app.
96 source and 96 installed checks pass; installed native bearing/wheel captures
verify both loose-face ambiguity and retained-shell grouping. 302 other runtime
files remain unchanged; source geometry and the owner session are preserved.
[Tests, examples, installation and boundaries](evidence/step-auto-group-20261207/README.md).

## Three-tier STEP workflow delivered — December 7, 2026

Approved implementation is installed: preserve STEP products/instances, organize
surface groups, then preview/sew confirmed groups into surfaces or solid bodies.
Groups support expansion, visibility, isolation, adjacency, move/copy and History
editing. Use Organize imported surfaces after import Apply, or Modeling > Other >
Surface groups in the relevant part. Existing owner session/files remain intact;
restart Plus to load the updated Part binding and nine scripts.

86 source and 86 installed checks pass; independent saved-file reopening retains
twelve groups, 70 source faces and eight valid solids. 295 unrelated runtime files
and the core executable/library/launcher hashes were preserved.
[Delivery, direct screenshots, rollback and limits](evidence/step-workflow-20261207/README.md).
This supersedes the following historical proposal-only entries. Broader format
qualification remains open in the import plan.

## Two-tier STEP workflow prepared — historical, December 7, 2026

Later owner clarification expands sewing into structure-preserving import plus
surface-group management. [Two direct previews and implementation gates](evidence/step-organization-preview-20261207/README.md)
cover declared versus inferred membership, many groups, partial readiness and
independent body/part choices. Only documentation and standalone mockup code changed;
no additional production implementation or installation. Earlier sewing preview
is retained as historical material. Existing import delivery remains as below.

## STEP import fix delivered; sewing utility proposed — December 7, 2026

Owner authorized implementation. Staged native CAD intake and inspection-only
History recovery are installed, with 63 source/63 installed checks and a separate
saved STEP reopen passing. Existing owner documents were not repaired or modified.
Restart the existing Plus app to load the ten delivered script copies.
[Delivery, screenshots, rollback and qualification limits](evidence/import-fix-20261207/README.md).
Other format qualification remains tracked in the import plan. The requested
[Sew surfaces utility preview](evidence/sew-surfaces-preview-20261207/README.md)
offers surface/solid output and open-edge feedback; it is not implemented.

## Guided Loft implementation — December 7, 2026

The owner authorized implementation after the guided-Loft preview. Optional
sketch and 3D Curve guides now use the shared Loft panel and an exact-boundary
rational patch evaluator. Legacy/empty-guide lofts preserve their previous path.
The five-file update is installed with rollback; the owner's open session is
preserved and needs a restart. [Verification, screenshots and input boundaries](evidence/loft-guides-implementation-20261207/README.md).
This supersedes the earlier pending/deferred guide status below.

## Unified 3D Curve and 001 naming — December 7, 2026

Implemented and installed the approved shared panel with Through Points, From
Two Sketches, and Sketch + Depth radio methods; Straight/Smooth output; linked
references; quantity/formula tools; edit/Apply/Done/Cancel; and native previews.
27 focused installed tests pass, plus independent reopen of all three methods.
Six native output states were captured and inspected. Native Sketcher and
PartDesign command checks both produce Sketch001 as the first sketch.
Other types and existing saved names retain their behavior. CMake native GUI
targets and script packaging passed; 14 scoped installed files match source/build,
with 270 unrelated Python modules/executable/launcher files preserved. Guided
Loft remains separate and unimplemented. Input limits, the unrelated exploratory
Boolean test failure, rollback location and direct screenshots are in the
[implementation record](evidence/curve3d-implementation-20261207/README.md).

## Shared panel keyboard controls — December 7, 2026

Approved keyboard update is implemented and installed: Tab/Shift+Tab traverse
shared task-panel controls; Enter/keypad Enter uses existing Done validation/save.
47 source and 47 installed checks pass. One runtime module and five test modules
were installed; 275 unrelated installed files/entry points retain their hashes.
The owner's session was preserved; restart Plus to load the update.
[Evidence](evidence/task-panel-keyboard-20261207/README.md).

## Guided Loft preview and feasibility — December 7, 2026

The owner requested preview plus backend assessment. Both are complete in
[the evidence record](evidence/loft-guides-preview-20261207/README.md), including
native before/after screenshots and actual guided geometry experiments. Automatic
network fitting did not meet the strict 0.0001 mm sampled check; this remains an
explicit integration issue. UI approval and production implementation are pending.
No guide support has been installed. Preserve the pre-existing untracked preview
configuration and unrelated active work.

## Loft profile/curve workflow — December 6, 2026

## Remaining Plus workflow migration — December 7, 2026

Completed and installed the owner-selected remaining table: Shell; Clone/Extract;
Sketch Symmetry; instances; Move Components; assembly constraints/joints; Mesh From
Shape; measurements and measurement popups; Reference Image; Appearance; Variables;
missing-file recovery; and native Part naming/confirmation tasks. Shared native
adapters retain the original calculations and specialized previews. Primitives
and Loft guide curves remain deferred.

219 distinct installed regression checks pass across isolated GUI runs. The final
adapter patch passes 45 host/joint and 16 Sketch Symmetry checks, plus two checks
and 14 actual installed panel captures. One Variables annotation test requires a
fresh GUI process; the grouped failure and successful isolated rerun are retained.
24 installed files match source/candidate hashes; 136 other Python modules/executable
and the launcher/shortcut are preserved, with 25 calculation/unselected source
files also verified unchanged. The original owner session remains open; restart
Plus to load the complete update. [Evidence and direct screenshots](evidence/remaining-task-panels-20261207/README.md).


Owner approved implementing, testing and installing the reviewed two-listbox
workflow. Ordered Profiles retain at least two rows; Profile curves keeps each
row's selected connected contour. Solids require closure; sheets permit open
contours. Native solid/sheet calculations, shared rendering and other workflows
are preserved. Grouped linked inputs are the necessary persistence adaptation;
existing whole-profile Lofts retain their original interpretation. Guide curves
remain deferred. [Validation and installed screenshots](evidence/loft-profiles-20261206/README.md).
All 38 installed Loft/main-modeling checks pass. Seven scoped Python files are
installed; 144 other Python modules and the native binaries/launcher/shortcut
retain their hashes. Restart Plus to load the change; the owner session is preserved.

## Sketch operation header — December 6, 2026

The owner approved implementation of the native header/Done and idle-only Exit
Sketch preview. Implemented and installed the native module and narrow embedded
workflow registration. Ten candidate and ten installed tests pass. Five scoped
files are installed; 144 other Python modules, executable, launcher and shortcut
retain their previous hashes. Restart Plus to load the update; owner session preserved.
[Implementation record](evidence/sketch-operation-header-20261206/implementation.md).

## Handle audit — December 6, 2026

Completed the owner's requested behavior audit using the installed Plus package
and separate unchanged FreeCAD 1.1.4. Confirmed defects and preservation evidence
are in the [handle audit](evidence/handle-audit-20261206/README.md). The owner's later
implementation request authorizes the corrections now installed: face-aware
dimension placement, independent controls, signed arrows, native on-top picking
and camera sizing. [Delivery evidence](evidence/handle-fixes-20261206/README.md).
Eight installed files match source; 24 calculation/support modules and the
executable/launcher/shortcut are unchanged. Restart Plus to load this update.
The separate sketch-header change is recorded above.

## Construction and sketch shared panels — December 6, 2026

The owner's later request explicitly resumes Plane creation/editing, Sketch
placement, Projection, Intersection and Sketch Linear/Circular Patterns. All six
workflows now use the applicable shared library through five narrow entry adapters.
Existing calculation/save code, native sketch editing and other workflows are
preserved; 41 baseline/source/installed file hashes verify that boundary.
Installed: ten Python files, 144 scoped source checks, eight final source checks
and 17 installed checks passed. The legacy broad-suite exceptions are explicit in
the [delivery record and native screenshots](evidence/construction-panels-20261206/README.md).
The executable/launcher/shortcut and owner session are unchanged. Restart Plus to
load the installed modules. Future conversions still adopt the complete applicable
shared contract; this batch does not authorize unselected tools.

## Secondary modeling shared-panel migration — December 6, 2026

Earlier owner correction for that batch: **finish secondary modeling tools only**.
Construction/sketch work was held then. The later explicit request above
supersedes that stop for its named tools.

Fillet/Chamfer, Thicken, Boolean, Trim & Slice, Mirror and Pattern (linear, polar,
multi-transform) now use the applicable shared task-panel library. Existing
calculation/save modules and unselected workflow implementations are unchanged.
Modification overlays are fuchsia; Mirror/Pattern copies remain purple.
Installed: all 143 secondary/library/operation checks pass; 17 installed files,
33 preserved calculation/support/workflow files and the launcher are verified.
The owner's running session and documents are untouched. Save work and restart
Plus to load the update. Main-tool preservation checks, native captures and the
pre-existing main-tool visibility-observer warning are recorded in the
[delivery evidence](evidence/secondary-panels-20261206/README.md).

## Main modeling shared-panel migration — December 6, 2026

Owner selected Revolve, Loft, Sweep/Pipe and Helix and explicitly waived approvals
for this migration batch. These four panels use the applicable shared library.
Pipe commands continue to enter Sweep. Secondary tools remain unchanged.
Calculations, persistence and reference semantics retain their original backends.
`task_panel/modeling.py` owns the common plumbing previously in Extrude's adapter;
narrow operation adapters retain their fields and selection rules.
Installed: all 133 checks pass (zero failures/errors/skips); 16 installed file
hashes and 35 unchanged backend/secondary files are verified. Save work and restart
Plus to load the update. Owner documents, settings and launcher remain untouched.
[Implementation and delivery evidence](evidence/main-modeling-panels-20261206/README.md).

## Extrude shared-panel migration — installed December 6, 2026

Owner explicitly authorized finishing/testing/installing Extrude and suspended
preview-first for this migration only. Extrude alone now uses the shared library;
the evaluator, save path and sibling workflow implementations are unchanged.
Installed verification: 48 migration/library tests and 56 existing Extrude tests
pass (zero failures/errors/skips in both selected suites). Packaging and all 13
installed file hashes are verified; rollback copies are retained. The owner's
running process, settings, projects and launcher remain untouched. Restart Plus
to load the update. [Evidence](evidence/extrude-panel-20261206/README.md).

Next: migrate another existing operation only at the owner's direction.
Preview-first remains in force outside this one migration.

## Shared task-panel library foundation — December 6, 2026

Owner requested the library first, with existing operations migrated one at a
time afterward. Every new Plus conversion must adopt all applicable shared
components immediately. The opt-in `freecad_plus/task_panel` package is created;
33 controller/native Qt tests passed at foundation delivery; operation code and
installed modules were unchanged at that stage. [Plan and adapters](SHARED_TASK_PANEL.md) ·
[Evidence and limits](evidence/task-panel-library-20261206/README.md).

Extrude was subsequently selected and migrated above. The earlier fillet
candidate below is historical proposal evidence, not approval of a shared-library
migration or a reason to start it without the owner's next operation choice.

## Fillet display correction — preview pending December 6, 2026

Owner confirms the installed collinear geometry works, and requests Classic
preview rendering plus bottom Done/Apply/Cancel. Reproduced inherited 65% source
transparency and focus-dependent face-only result overlay. Isolated candidate
`627718c4c99f` is pending direct screenshot approval; no production or installed
code changed. [Scope and requested behavior](ui-ux-specs/TASK_PANEL.md#fillet-preview-and-completion-controls--december-6-2026-correction).

## Collinear fillets — installed December 6, 2026

Implementation and installed verification are complete. The running owner
process was preserved; restart after saving work to load the Python update.
[Behavior, compatibility and checks](evidence/fillet-continuation-20261206/README.md).

## Assembly opening readiness — December 4, 2026

Troubleshooting reproduced false import-identity errors during native restoration
and a missing-view exception for hidden dependencies. The Components panel now
waits until loading completes and requires a usable view. Saved-file validation
is unchanged. Installed verification: 12/12 opening/context checks; the private
five-file assembly opens without either error and passes recompute/shape checks.
All project files and owner settings remain unchanged. Restart to load the fix.
See [cause, regression checks and delivery](evidence/assembly-restore-20261204/README.md).

## Sketch-local dimensions — December 4, 2026

Approved, implemented and installed: stable L/D/R/A dimension IDs, complete
`L3 = 15 mm` leaders, local formulas and independent Carbon Copy. The sketch's
three-column table separates automatic IDs, optional shared names and values /
expressions. Single-letter-plus-digits names are reserved for local dimensions;
legacy bindings are preserved. Units settings offer horizontal or aligned text.
All 62 installed acceptance checks pass across grouped and isolated runs; the
existing grouped measurement-viewer failure is documented. Saved-part reopening,
copy choices and Preferences Apply/Cancel also pass. Restart FreeCAD Plus to load
the installed native modules. See [checks, screenshots and compatibility notes](evidence/local-dimensions-20261204/README.md).

## Workflow selection lifetime — December 4, 2026

Approved, implemented and installed: eligible preselection populates task inputs
and stays highlighted; rejected picks deselect. Successful Apply clears geometry
inputs, native selection/preselection and queued picks. Failed Apply retains the
draft. Projection/Intersection capture preselection before native activation;
ordinary Sketcher quick-operation persistence is unchanged. Final acceptance:
28/28 staged and all 28 installed checks (one viewer test on isolated rerun).
Owner settings/launcher are preserved; restart
to load the updated modules. See [implementation, checks and baseline limitations](evidence/workflow-selection-20261204/README.md).

## Persistent error reporting — December 4, 2026

Implemented and installed local rotating JSONL diagnostics with affected-file and
feature identity, Plus transaction/task failures and available tracebacks. Native
features use existing console output, warning dialogs and basic recompute status.
Logging preserves previous sessions and never changes modeling or Undo behavior.
See [log locations and usage](DIAGNOSTICS.md) and
[50-check native verification](evidence/diagnostics-20261204/README.md).

## Assembly-aware Parts activation — December 4, 2026

Approved and installed: double-click and context-menu activation retain the active
assembly for its own/nested members; outsiders become the active part and assembly.
The notice names both parts and defaults Don't show me this again to checked.
Suppression persists per user; cancellation/failure never changes the preference.
See [verification and baseline limitations](evidence/assembly-activation-20261204/README.md).

## Trim & Slice moved to Other — December 3, 2026

The approved Plus Trim & Slice button is installed in Modeling > Other with its
own split-solid/cutting-plane SVG, also used in History. The old Boolean inventory
injection is removed; Classic tools remain intact. Source, staged, built and
installed resources match. See [approval and checks](evidence/trim-other-20261203/README.md).

## Remaining drafted Extrude face seams — December 3, 2026

The rounded owner model exposed planar bilinear patches missed by the first fix,
and conical patches unsupported by the legacy face refiner. Exact planar control-net
checking plus opt-in same-domain unification now reduces the saved Extrude from
12 to 6 faces without changing its volume. Stored boundary aliases and nonzero
placements are retained. Installed validation passes; a separate private repaired
copy retargets one removed-seam projection to its identical source sketch edge.
The original file is untouched. See [checks and delivery](evidence/extrude-continuity-20261203/README.md).

## Mesh recompute independent of active component — December 3, 2026

Saved Mesh from Shape features now validate their stored owner and source links
without interactive selection admission. Ownership, valid geometry and History
checks remain; creation/edit picks still require the correct active component.
Source edits update meshes with another component/file active or no active document.
Installed checks and the private owner-file reproduction pass. See
[verification and delivery](evidence/mesh-recompute-20261203/README.md).

## Extrude coplanar face correction — December 3, 2026

Native drafted extrusion now normalizes genuinely planar spline surfaces before
refinement. Plus two-sided sheets sew their matching boundaries before refinement,
so continuous faces merge across the sketch plane. Real creases, curved faces,
holes, disconnected sheets and the Refine result option remain intact. The native
Part kernel and Python evaluator are installed. See
[diagnosis, regression checks and delivery](evidence/extrude-faces-20261203/README.md).

## Trim & Slice Modeling button restored — December 3, 2026

The native Part Boolean Tools inventory replaced the Plus layout and omitted
`Plus_TrimBody`. The ribbon now preserves its dedicated Trim & Slice button after
Part initializes, without duplicating it. The existing keep-one/keep-both workflow
remains intact. See [installed checks](evidence/trim-button-20261203/README.md).

## Measurement selection correction — December 2, 2026

Offset-plane/XY measurement now collects History and viewer picks while a parent
feature stays open. Native origin-plane distance/angle handling is restored and
linked measured dimensions recompute. Installed suite: 64 passes, no exclusions.
See [delivery evidence](evidence/measurement-selection-20261202/README.md).
Earlier feature-selection highlight preview remains pending separately.

## Tapered reference-end correction — December 2, 2026

The owner identified the prior error as the Length-only taper guard. The geometry
correction supports Up to face/shape with a parallel stopping plane, including XY,
while keeping the reference associative. See [delivery evidence](evidence/taper-reference-ends-20261202/README.md)
for current checks and supported boundaries. This supersedes the unreproduced-error
status below. Earlier selection-highlight preview remains pending separately.

## Extrude taper reversal installed — December 2, 2026

Approved buttons are installed and verified; restart FreeCAD Plus to load the
Python update. [Evidence](evidence/taper-reversal-20261202/README.md) records native
tests, screenshot, payload hashes and the unchanged existing visibility failure.
The taper-entry error was subsequently identified and corrected as recorded above.
Feature-selection highlight preview
`629961ef95bd` remains separate, pending approval and implementation.

## Saved feature editing visibility — November 29, 2026

Features remember the scene chosen during creation or the last accepted edit.
Reopening restores it independently of geometry inputs; Cancel and exit restore
the normal document view. Context survives file reopening and copied parts rebase
its identities. Legacy features learn their context on the next accepted edit.
See [implementation and installed checks](evidence/feature-visibility-20261129/README.md).

# Remaining variable-name preview installed — November 29, 2026

Properties constraints/variables, related tooltips and native formula completion
show public variable names. Stored references and value-edit targets are unchanged.
The previously pending variable-name surfaces are now delivered. Save and restart
FreeCAD Plus to load the native update. See the
[verification record and native captures](evidence/variable-surfaces-20261129/README.md).

# External projection workflow installed — November 29, 2026

The approved source-list task and all three grouped projection surfaces are
implemented and installed. Source links, edit/cancel, deletion, release, visibility
and Undo/Redo are checked in native GUI tests. Save work and restart FreeCAD Plus
to load the native update. Two existing inch-pattern regression failures reproduce
on the pre-change installation and remain separately recorded. See the
[delivery evidence](evidence/projection-groups-20261129/README.md).

# Versioned files open concurrently — November 29, 2026

Installed the owner-requested filename/part-name rules. Copies of v02/v03 open
together through the toolbar and Start. Same filenames are rejected; importing
conflicting part names is still blocked. 135 installed regressions plus six final routing checks passed,
1 fixture-dependent skip. One legacy native-editor test fails identically
on the pre-change baseline. Restart required. See [verification record](evidence/versioned-files-20261129/README.md).

# Document tabs and Start navigation installed — November 29, 2026

All four approved changes are installed. The 23 native navigation checks and
file regressions complete with 38 passed, one fixture-dependent skip and no errors. Owner settings and shortcut
are preserved. Save and restart FreeCAD Plus. See
[delivery evidence and screenshots](evidence/start-tabs-20261129/README.md).

# Constraint variable list installed — November 29, 2026

The list shows variable names plus `[Variable]`, with driving/driven status intact.
All 47 installed checks pass. Save and restart FreeCAD Plus. Other property/completion
name surfaces were subsequently delivered; see the native variable-name entry above. Start navigation is also delivered. See
[delivery evidence](evidence/constraint-variables-20261129/README.md).

# Copy part correction installed — November 29, 2026

Inactive-component Extrude/Revolve copying and recomputation are corrected. The
approved dialog identifies the source part. Restart before retrying Copy part.
Owner files are untouched. [Validation and baseline limitations](evidence/part-copy-fix-20261129/README.md).
The separate variable-name surface preview was subsequently approved and installed; see the current entry above.

# Pattern projection and measured-input fixes installed — November 29, 2026

Pattern edits preserve dependent projection identities. Published reference
variables such as `tine_span` can drive same-sketch pattern dimensions. Save work,
restart the installed runtime, then reopen/recompute affected documents. Original
model files are untouched. See [checks and recovery evidence](evidence/pattern-projections-20261129/README.md).

# Variable dimension labels installed — November 29, 2026

Sketch dimension leaders display the user variable name while preserving native
constraint identities and expression links. Existing variables open with their
section expanded; new/unbound dimensions remain collapsed. Named constraint paths
are recognized when reopening. All 63 staged and 63 installed checks pass, including
rename, Undo/Redo, save/reopen, formulas and reference variables. Four payload hashes
match and settings/shortcut are preserved. Restart required. See
[implementation and native screenshots](evidence/variable-labels-20261129/README.md).

# Named dimension formula acceptance fixed — November 29, 2026

The valid sketch formula `1.4 mm * 0.7` now saves as the named variable
`between_tines` with value 0.98 mm. Unit detection no longer mistakes scalar
arithmetic for a unit suffix. Exact native acceptance, Cancel, save/reopen and
ordinary/reference-variable regressions pass: 62 staged and 62 installed checks.
Two Python payloads match build/staged/installed; settings and shortcut unchanged.
Restart required. See [diagnosis and evidence](evidence/dimension-formula-fix-20261129/README.md).

# Reference dimension variables installed — November 29, 2026

Reference dimensions can publish live measured variables through the approved
collapsed variable section. Their values stay read-only and can drive independent
geometry within the same sketch, later sketches and downstream features. Native
phased solving orders measurements and consumers; feedback cycles are rejected.
All 100 installed checks passed, including normal variables/formulas, linked
patterns, sketch error timing, deferred recomputation, rename, Undo/Redo and
save/reopen. Twelve installed files match build/staged hashes. Owner settings and
the verified desktop shortcut are unchanged; restart required.
See [implementation and native evidence](evidence/reference-variables-20261129/README.md).

# Sketch visibility and pattern deletion installed — November 29, 2026

The approved History eye stays on while editing a sketch and native visibility
restores on exit. Elements Delete removes a complete pattern; deleting the
viewport/Constraints relationship releases its curves and lists them individually.
Linked, legacy and free-copy patterns retain original input constraints, stable
identities and Undo/Redo. All 58 staged and installed checks passed. Nine payload
hashes match; owner settings and shortcut are preserved. Restart required.
See [native validation and screenshots](evidence/sketch-pattern-delete-20261129/README.md).

# November 29: Approved dimension display updates installed

Plain sketch leaders remove expression-only color and formula suffix. The
variable-saving section starts collapsed and grows/shrinks on toggle while
retaining its draft. All 60 staged and installed checks pass; native screenshots
match the approved previews. Four payload hashes match and owner settings and
shortcut are preserved. Restart required. See
[delivery evidence](evidence/dimension-display-20261129/README.md).

# November 29: Mesh History edit lock fixed

Imported mesh History edits now stop before entering native mode 0, which opens
no dialog and previously left other edits blocked. Plus-generated mesh editors
remain available. All 13 staged and installed checks pass; two Python payloads
match source/build/staged/installed and owner settings/shortcut are preserved.
Restart required. See [evidence](evidence/mesh-history-edit-20261129/README.md).

# November 29: Dimension error timing installed

Plus dimension draft errors stay hidden while the field has focus. Blur reveals
remaining errors; correcting the value clears them. Explicit Enter/OK/Apply still
validates, and invalid drafts cannot be applied. Shared task/property fields,
native quantity adapters and sketch dimension dialogs use the same timing.

All 41 staged and installed checks pass, including formulas, units/precision,
properties, native sketch commands, Cancel, Undo and save/reopen. The actual native
dialog verifies quiet typing, blur, re-entry, correction and unchanged Cancel.
Five source/build/staged/installed hashes match; settings and shortcuts are
preserved. Restart FreeCAD Plus for the Python update. See
[delivery evidence and screenshots](evidence/dimension-errors-20261129/README.md).

# November 29: Deferred sketch dependencies installed

Dependent feature recomputation is deferred while a Plus sketch is being edited.
The solver stays live; exiting updates the sketch source and open dependent files.
Invalid profiles report normal feature errors after exit. Native Classic documents
and manual recompute-freeze settings retain their existing behavior.

All 34 focused staged and installed checks passed, including the ten new lifecycle
checks. Fresh-process reopening of files saved during and after editing passed.
Four installed payload hashes match the staged/build outputs; owner settings and
shortcuts are unchanged. Restart FreeCAD Plus to load the updated native modules.
Two existing placement-test failures reproduce on the unchanged baseline; see
[delivery evidence](evidence/sketch-deferred-20261129/README.md).

# November 28: Assembly visibility installed

The approved active assembly root now stays expanded and uses a visibility eye
in place of its collapse arrow. Hiding a parent gates all descendants while keeping
their individual visibility choices; showing it restores exactly those choices.
Inherited-hidden eyes and Visibility actions are disabled with a parent-naming
tooltip. Nested arrows and the four root controls remain intact.

The installed native UI verifies three visible children to zero and back to the
same three, including resize/scroll hit testing. Undo/Redo, imported source ownership,
repeated occurrences, unused isolation and fresh-process saved-state restoration
are covered. Nine source/build/staged/installed payload hashes match; owner settings
and shortcuts remain unchanged. Restart FreeCAD Plus to load the Python update.
See [delivery evidence and screenshots](evidence/assembly-visibility-20261128/README.md) for exact test results, broader regression limitations and screenshots.

# November 28: Naming-only Copy part installed

Owner requested preserving the proposed right-click menu and simplifying the popup
to naming only, then implementation. Independent editable copying is installed;
no source/destination summaries, dependency list or isolation checkbox remain.
All 27 staged and 27 installed focused checks pass. Actual menu/dialog and fresh
saved-copy verification pass. Seven source/build/staged/installed hashes match;
settings and shortcut hashes are unchanged. Restart FreeCAD Plus to load modules.
See [delivery evidence](evidence/part-copy-20261128/README.md), including four
expanded clipboard failures reproduced on the unchanged baseline. The assembly visibility proposal is now delivered; see the entry above.

# November 28: Combined Boolean installed

Union, Intersection and Subtract use one solid-only Plus task. Existing native
graphs retain native editors and non-solid Part selections retain native tools.
The owner approved implementation of the existing preview and separately deferred
Section to a future modeling/curve workflow. Native builds, 44 staged regression
checks plus the final selection-color check, and all 45 installed checks pass.
Actual panel/ribbon and fresh-process saved Boolean, multiple-output, legacy and
Section checks pass. All 13 installed payload hashes match; owner settings and
shortcuts are preserved. Restart FreeCAD Plus to load the update. See
[screenshots and delivery evidence](evidence/boolean-20261128/README.md).
Assembly root visibility and Copy Part remain separate pending proposals.

# November 28: Combined Fillet & Chamfer installed

Owner approved implementation with default dimensions following Settings decimals
and support for extra entered precision. The shared task, all chamfer modes,
reference collector, native geometry and persistent edit/switch lifecycle are
installed. All 57 focused staged and 17 installed checks pass; actual ribbon and
fresh-process precision/recompute/Cancel checks pass. Nine payload hashes match
source/build/staged/installed; owner settings and shortcuts remain unchanged.
Restart FreeCAD for the new native routing. See
[direct screenshots and delivery evidence](evidence/fillet-chamfer-20261128/README.md).
Two pattern-editor failures reproduce on the unchanged baseline. Boolean and
Copy Part previews remain separate pending work.

# November 28: Combined Helix and preferred decimals installed

Owner approved the combined Helix workflow with default dimension display following
Settings decimals while allowing more precision. Solid/Sheet, New/Add/Subtract and
all four native modes are installed, with shared formula/unit/history behavior.
All 77 focused staged checks, 16 installed Helix checks, the actual ribbon entry
and fresh-process precision/recompute/Cancel verification pass. Thirteen payload
hashes match source/build/staged/installed; owner settings and shortcuts are
unchanged. Restart the owner app for the new native modules. See
[delivery evidence and direct screenshots](evidence/helix-20261128/README.md).
The four expanded-discovery failures reproduce on the unchanged baseline and are
not Helix regressions. Other unimplemented modeling previews remain pending.

# November 28: Pattern appearance and placement work complete

Owner approved the preview and clarified “Finish the pattern work only”. New
Linear/Polar/Mirror/Multi-transform results inherit body and face materials;
merged face-count edits preserve authored faces and color new faces. Separate
solid occurrences retain their placements. All 58 focused installed checks and
independent fresh-process reopen/Cancel checks pass. Six app/staged hashes match
source, owner settings/shortcut hashes are unchanged, and rollback copies remain.
See [delivery and actual installed screenshot](evidence/pattern-appearance-20261128/README.md).
No original model was modified; unrelated full-suite findings remain outside scope.

# November 28: Full Plus regression audit complete

All 95 Plus test modules were attempted. First pass: 1,005 of 1,127 cases passed;
70 assertion failures, 46 errors, five timeouts and one fixture-dependent skip.
The 43 separate reopen verifiers yielded 29 passes, four failures and ten blocked
checks. The suite is not clean; see the
[audit and isolated follow-up results](evidence/full-regression-20261128/README.md).
The Extrude preview-focus fixture was updated for the visible expression editor
(34 checks pass); stale toolbar datum expectations now fail with a bounded
timeout. Application behavior is unchanged by those two test-only corrections.
The report identifies concurrent runtime updates and retains all initial failures.

# November 28: Combined Sweep installed

The approved combined Sweep workflow is implemented and installed: Solid/Sheet,
New/Add/Subtract, Constant/Multisection sections, separate path collectors and native
orientation/corner options. Sheet is uncapped and New-only. Native Pipe features
retain their editors. All 58 installed checks pass, including source edits, Undo,
save/reopen, Body-edge paths, downstream faces and native command routing. Fresh
process editing and the actual ribbon button pass. Ten installed payload hashes,
owner settings and shortcut preservation are verified. See
[approval, screenshots and delivery evidence](evidence/sweep-20261128/README.md).

# November 28: Cloned pattern union seam correction installed

Rigid clone transforms preserve planes/cylinders instead of converting them to
splines. Merged patterns now remove redundant coplanar seams. All 37 focused
installed checks pass; the reported model passes recompute/save/reopen with
identities preserved, and the original remains unchanged. See
[evidence](evidence/pattern-union-20261128/README.md). The separate full regression
audit above records remaining failures.

# November 28: Immutable variable rename correction installed

Renaming now refreshes every shared formula editor and native Properties display
while retaining immutable variable references and calculated values. Name reuse,
swaps, pending drafts, save/reopen and Undo/Redo are verified. All 79 installed
checks pass; 11 payload files match and owner settings/shortcut are unchanged.
See [delivery evidence](evidence/variable-identity-20261128/README.md).
The unrelated untracked preview configuration remains excluded.

# November 28: Single dimension expression field installed

Owner-approved unified expression entry is implemented and installed across Plus
dimension tasks, sketches and native Properties. fx only controls expansion;
authored arithmetic persists and bare results use the field's current units.
All 73 installed regression checks pass. The 17 checked payload files and unchanged
owner settings/shortcut are verified. See
[delivery evidence](evidence/single-expression-20261128/README.md).

# November 28: Trim & Slice installed

Owner-approved radio choices and two separate bodies are implemented and installed.
All 20 installed checks pass, including legacy trimming and quantities. Fresh-process
paired editing and the actual renamed ribbon button pass. Eight payload hashes,
owner profile and shortcut preservation are verified. See
[delivery evidence](evidence/trim-slice-20261128/README.md).

# November 28: Shared dimension formulas installed

Owner-approved inline formulas and variable autocomplete are installed across
model dimension fields, including native Properties. The final staged suite passes
15 checks and the installed regression suite passes 66. All 17 installed payload
hashes match; owner settings and shortcut remain unchanged. See
[delivery evidence](evidence/dimension-formulas-20261128/README.md).
The unrelated untracked preview configuration remains outside this delivery.

# November 28: Variable workflow installed

The owner-approved full variable workflow is implemented and installed, including
the explicit removal of the constraint-name field. Home/History task editing,
full editable dimension popup, immutable identity, rename propagation and inline
sketch formulas are verified. All 51 staged and 51 installed checks pass. Exact
payload hashes, owner-setting preservation, screenshots and bounded intermediate
validation issues are recorded in
[delivery evidence](evidence/variable-workflow-20261128/README.md).
The unrelated untracked preview configuration remains outside this delivery.

# November 28: Measurement workflow installed

Approved units, viewer-picked saved measurements, dimension-field measurement/variable
actions, Done/Apply/Cancel and History grouping are installed. Saved units, references,
recompute, edit/Cancel and atomic Undo pass. All 41 distinct installed checks pass;
combined GUI-suite ordering limitations and exact installation hashes are recorded in
[measurement evidence](evidence/measurement-workflow-20261128/README.md).
Owner settings and shortcut are unchanged. The unrelated preview configuration remains
untracked and outside this delivery.

# November 28: Preview focus repaired

Both confirmed focus-loss paths are fixed: wrapping an active dimension field and
delayed native watcher refresh. The original failure and the new immediate-editing
regression pass. Modeling, formula and task-navigation coverage is recorded in
[delivery evidence](evidence/preview-focus-20261128/README.md).

# November 28: Three import fixtures repaired

All three external modeling import tests now pass with valid unique source-component
names. Installed verification also passes fresh-process persistence checks (4/4).
The broader run passes 62/63; its separate preview-focus assertion also fails on the
unchanged installed baseline. See [evidence](evidence/import-fixtures-20261128/README.md).

# November 28: Feature result names installed

The approved Preview name fields cover component History feature workflows, with
existing automatic defaults and `<Part_Name>_Mesh001` mesh defaults. Native create,
edit, immediate-operation review and multi-output workflows are integrated. All 58
executed installed checks pass. Source/build/app hashes match; settings and shortcuts
are preserved. The pending committed unit-persistence update is also installed.
See [delivery evidence](evidence/result-names-20261128/README.md).

# November 28: Body-pattern inch entry fixed

## Entered-unit persistence — November 28, 2026

Mesh settings, reference images, component-instance patterns and sketch-plane offsets
now save and restore entered units when edited. Physical values stay unchanged.
All 59 source checks plus 10 final mesh checks pass. See
[unit persistence evidence](evidence/unit-persistence-20261128/README.md).

## Linear units across workflows — verified November 28, 2026

Audited Plus length fields and repaired the remaining fixed-mm Trim Body offset.
Inch entry, saved units and geometry pass all 24 installed checks; other audited
length controls already support inches. See
[workflow units evidence](evidence/workflow-units-20261128/README.md).

Length fields now accept inches and preserve the entered unit when editing saved
patterns. Ten installed checks pass; source/build/app hashes match. See
[unit-entry repair evidence](evidence/body-pattern-units-20261128/README.md).

# November 28: Linked sketch patterns installed

The approved linked sketch pattern workflow is implemented and installed. Advanced
options and Make independent are side by side. New patterns generate exact copies
of solved source geometry without per-copy constraints or independent solver
unknowns; legacy mode remains in Advanced and existing files retain their behavior.

All 35 final staged and 35 installed checks pass, plus the earlier 60-check
geometry/legacy regression run. Seven source/build/app payload hashes match; owner
settings and desktop shortcut are preserved. See
[delivery evidence](evidence/linked-sketch-pattern-delivery-20261128/README.md).

# November 27: Revised mesh workflow and saved active part installed

The approved revised Mesh From Shape workflow is implemented and installed: mixed
exact solids/sheets/faces, no picker modes, Standard deviations, Advanced mesher
radio buttons/defaults, dynamic main controls and Apply/reset. Saved recipes reopen
through History; Mesh/Transform/Trim edit routing is explicit. Last-active-part
metadata restores exact occurrences/isolation with safe legacy fallbacks.

All 48 exact staged and 48 installed checks pass, including the earlier intersections,
whole-body patterns, actual Modeling ribbon buttons, clone appearance and Trim Body.
Eleven source/build/app hashes match; owner settings and shortcut are preserved.
The existing native Netgen failure and unverified successful Gmsh run remain bounded
limitations. See [delivery evidence](evidence/mesh-settings-delivery-20261127/README.md).

# November 27: Approved workflows installed

The owner's “Implement all” approved all seven fresh previews. All native Mirror,
Linear Pattern, Polar/Circular Pattern and Multi-transform buttons now open the new
whole-shape task directly. Unified linked sketch intersections, component-owned Mesh
from Shape, Trim Body, clone appearance inheritance, top document tabs and temporary
fundamental-plane visibility are implemented and installed.

The exact staged runtime passed 36 checks; all 20 focused batch checks passed after
scope corrections and in the installed application. The final native Sketcher scope
update passed all eight native checks in both runtimes. All 39 payload hashes match;
owner settings, documents and shortcut are preserved. Standard/Mefisto mesh engines
passed; the existing native Netgen failure is handled atomically. Successful Gmsh
execution remains unverified. See [delivery evidence](evidence/approved-workflows-20261127/README.md).
Saved active-part restoration is delivered in the mesh/defaults batch above.

# November 27: Part camera transitions corrected and installed

Opening/activating parts no longer triggers competing camera restoration and fit
transitions. Screen-sized origins are excluded from fit bounds without hiding
their graphics; fits animate to one exact target and saved Plus-file cameras are
preserved. All 33 focused installed checks pass. Five broader legacy-suite failures
reproduce unchanged on baseline; see [evidence](evidence/camera-transitions-20261127/README.md).
Only FreeCADGui.dll and the new camera tests were installed, with settings/shortcut
hashes preserved. The later approved workflow batch above supersedes the pending previews recorded here.

# November 27: History operation colors and labels installed

The approved palette correction is installed: yellow New/Add and red Subtract,
with display-only `(new body)`, `(new surface)`, `(add)` and `(subtract)` suffixes.
Saved names, native source/toolbar icons and History reference identities remain
unchanged. All 20 source and 20 installed checks pass; three payload hashes match,
owner settings/shortcut are unchanged. See [evidence](evidence/history-operations-20261127/README.md).
Transformation and plane visibility delivery is recorded in the later approved batch above.

# November 27: Assembly visibility, Clone picking and Appearance edges installed

All three approved previews are implemented and installed. Assembly child eyes
follow tree indentation, with no eye/hide action for the active root. Anchored
assembly children use normal text. Clone accepts face/edge clicks as whole-source
picks without Browse, preserving direct-child occurrence identity. Appearance
selection/preselection retains its preference fill with contrasting true edges.
All 63 installed checks pass; 14 source/build/app payload hashes match and owner
settings/shortcut are unchanged. See [evidence](evidence/assembly-selection-20261127/README.md).

# November 27: Single-part opening correction installed

One-part files now activate their part and populate History when opened. The bug
was unconditional file-level Edit, despite the separate sole-part active-assembly
default. Normal opening, recovered files and sub-file windows share the correction.
All 17 installed checks pass; source/build/installed payload hashes match. Owner
settings and shortcut are unchanged. See [evidence](evidence/single-part-open-20261127/README.md).
Saved active-part restoration is delivered in the mesh/defaults batch above.

# November 27: Reference image View button installed

The approved View > Reference > Reference image button is installed. Native click,
Cancel/document preservation and no-component eligibility checks pass. Source,
build and installed hashes match; owner settings and shortcut are unchanged.
See [delivery evidence](evidence/view-image-button-20261127/README.md).

# November 27: Reference image workflow installed

The approved task is implemented and installed, with the owner's final simple
fundamental/created-plane attachment and offset correction. Native image storage,
attachment recompute, all anchors, 0.01-degree rotations, calibration/transparency,
History editing/visibility/deletion and Apply/reset are verified. All 45 installed
checks pass; nine Python payloads and PartDesignGui match, with protected settings
and shortcut unchanged. See [evidence](evidence/reference-image-20261127/README.md).
Three broader legacy plane-test failures reproduce in the untouched baseline.

# November 27: Design toolbar changes installed

The approved Home/common/Assembly/Modeling changes are installed, including Part's
exact Boolean group, functional Appearance and Clone's sheep icon. All 12 final
installed regressions pass; seven payloads match with preserved settings/shortcut.
See [delivery evidence](evidence/design-toolbar-20261127/README.md).
The later approved reference-image workflow is delivered above.

# November 27: History Appearance and face highlighting installed

Approved History menu and face-selection corrections are implemented, script-built
and installed. All 22 installed regressions pass; seven payload hashes match and
owner settings/shortcut are preserved. See [delivery evidence](evidence/history-appearance-20261127/README.md).
The single-part opening fallback is now delivered above. The separately previewed
Saved active-part restoration is delivered in the mesh/defaults batch above.

# November 27: Joined surface extraction installed

Modeling > Other > Extract geometry now defaults Join surfaces on, creating one
connected surface/shell History feature. Turning it off creates one entry per face.
Disconnected, point-only, overlapping and invalid shell inputs are rejected before
a transaction. Saved multi-face references, native recompute, History editing,
split-in-place, missing-source recovery, Cancel and Undo are implemented. Native
script build and 32 source/32 installed regressions pass; final button-state checks
are recorded in [delivery evidence](evidence/joined-extraction-20261127/README.md).
Five Python payloads are installed with rollback copies; settings and shortcut are
unchanged. Restart FreeCAD Plus to load the workflow in an already-running window.

# November 27: All six pending workflow groups installed

Implemented the approved assembly edit modes, single-local-part default assembly,
Sketcher Symmetry defaults/on-axis constraints, responsive toolbar tabs, Plus task
Apply/reset/footer behavior and preference-based face highlights, and contextual
surface selection. Native build and focused source checks pass. The installed run
passed 89/91; both viewport misses passed in a fresh isolated rerun, alongside
the surface gesture check. Six older isolation assertions also fail on the
unchanged baseline and remain a recorded limitation. All 31 installed payloads
match source/build hashes; owner settings and shortcut are unchanged. Rollback
copies are retained. The owner saved and closed the app before installation;
FreeCAD Plus can now be reopened. See
[delivery evidence](evidence/pending-workflows-20261127/README.md).

# November 27: Corrected Assembly instance views installed

Arrow-free condensed groups stay folded; explicit per-group/global expansion
restores numbered native occurrences. Real assembly disclosure, exact selection,
menu parity and model/Undo state are preserved. Final installed checks pass 26/26;
three payload hashes match, with rollback and unchanged settings/shortcut.
See [delivery evidence](evidence/instance-views-20261127/README.md).
Edit-mode menus, single-part default assembly and Sketcher Symmetry were subsequently installed above.

# November 27: Approved Components panel changes installed

All three approved previews are implemented: retained navigation/saved assembly,
compact Assembly controls and full group menus, and Parts file creation/copy/search/
recovery. Source integration passes 102/102, final focused/fresh checks 7/7, and
38 installed cases pass. Seventeen payload hashes match; rollback copies retained;
owner settings and shortcut are unchanged. Restart required. See
[Components delivery evidence](evidence/components-20261127/README.md).

# November 27: Appearance installed

Approved Appearance task and Parts menu grouping are installed. Native source
regressions pass 43/43 and installed checks 11/11; renderer confirms whole-Body
and selected-face colors. Eight payload hashes match with rollback copies.
Owner CFG/shortcut preserved. Restart required. See
[delivery evidence](evidence/appearance-20261127/README.md).
Navigation/tab retention and saved active assembly were subsequently implemented above.

# November 26: Save All and Hidden line installed

Both reviewed changes are installed after chat approval. The native renderer
removes internal triangle lines while retaining CAD edges, silhouettes, selection
and placement style behavior. Save All sits between Save and Save As and saves
all open/imported documents. Native build, 49 staged checks, 14 installed checks
and separate installed render/save exercises pass. Three hashes verified; restart
required. See [delivery evidence](evidence/save-hidden-20261126/README.md).

# November 26: Mesh import repair installed

Native File and Mesh import now preserve component ownership and mesh History.
Native build and source/installed focused checks pass 26/26; fresh reopening and
original STL import pass. The repaired copy preserves mesh/sketch bytes and all
identities; original owner file unchanged. Six payload hashes verified; restart
required. See [evidence and baseline comparison](evidence/mesh-import-20261126/README.md).
Save All and Hidden line were subsequently approved and installed; see above.

# November 26: Placement display and active-component additions installed

Approved native style-following/translucent placement and Parts/Assembly destination
workflow are installed. All 66 installed regressions, ten existing-shortcut checks
and fresh-process saved pattern/edit/Undo checks pass. Five installed Python hashes
match; owner CFG settings remain unchanged. Restart required. The previously
disclosed native Hidden line artifact remains. See
[delivery evidence](evidence/placement-workflow-20261126/README.md).

# November 26: Recent Files thumbnails and icon outline installed

Both owner-approved changes are installed. Native build passes; focused 6/6,
file/icon regressions 30/30 and existing-shortcut 10/10 pass. All four owner
embedded previews load without document/settings changes; one saved PNG is blank.
Nine installed hashes match, with rollback copies retained. Restart FreeCAD Plus.
See [implementation and limits](evidence/thumbnails-outline-20261126/README.md).

# November 25: file chooser and cursor correction installed

## FreeCAD Plus icon B - installed November 25, 2026

The approved lower-right green plus now identifies the application, desktop shortcut
and .cadprt files. Transparent ICO frames cover 16-256 px; original Classic assets
and .FCStd association remain intact. Native build/resources pass, all 27 file
workflow checks pass, focused icon checks pass 3/3 and existing-shortcut checks pass
3/3. Ten installed payload hashes match. Current-user association uses a separate
FreeCADPlus.Document ProgID with a rollback snapshot. Restart the app to see its
updated window icon. See [evidence](evidence/plus-icon-20261125/README.md).


Combined `.cadprt`/`.FCStd` Open/Import defaults and idle conversion pointer are
implemented. Native build passes; source 27/27, installed 27/27, shortcut 5/5.
Five installed payload hashes match; rollback copies retained. Restart required.
See [evidence](evidence/file-dialog-fix-20261125/README.md).

# FreeCAD Plus: Current work state

## FreeCAD Plus 2.0.0 branding — installed November 27, 2026

Name, version, About/splash and remaining product logos are updated. Native
Windows caption and both executable property versions are verified. Desktop
shortcut renamed with launcher/profile preserved. Build, 32 staged and 32
installed regressions pass; final GUI correction passes branding and 5 navigation
checks. See [evidence](evidence/branding-20261127/README.md). Restart an older
running instance. Component edit modes were subsequently installed above.

## Clone and Extract geometry - installed November 25, 2026

Modeling > Other now offers Clone and Extract geometry. Whole objects from direct
children become parent-owned associative dumb geometry; selected parent-owned faces
become extracted surfaces. History uses the same edit form. Child history remains
intact; native features/Booleans can consume the results. Atomic Undo, scene-only
preview, exact occurrence/source identities and schema-8 persistence are implemented.
Source tests pass 13/13. Installed regression checked 87 cases: two old duplicate-name
fixtures were corrected and pass in the final focused 15/15 run. Final profile-routing
checks pass 7/7, fresh-process reopen checks pass, and existing-shortcut checks pass 3/3.
Nineteen Python files installed with matching hashes and rollback copies. No native
rebuild required. Restart FreeCAD Plus. See [evidence](evidence/clone-extract-20261125/README.md).

## Assembly-wide component names — installed November 25, 2026

Complete imported catalogs now enforce unique definition names across local and
external files; repeated instances are allowed. Existing source-qualified tree
labels remain. Imports, renames, creation/copies and native saves share the guard.
Older conflicts can be repaired without losing document access. Installed 81/81,
source focused 15/15, fresh reopen and existing shortcut 5/5 pass. Sixteen installed
hashes verified; restart the app. See [evidence](evidence/component-names-20261125/README.md).
Quantity/patterns and individual instance removal are now installed.

## Remove individual instances — installed November 25, 2026

Assembly occurrence context menu > Remove instance and Assembly Delete now open the
same native review. One link and explicitly included dependent constraints are removed
in one owning-file transaction; definitions, other links, imports and geometry survive.
Shared-parent changes require acknowledgement. References, pattern-controlled members,
Edit ancestry, active roots and stale reviews are protected. No solver-driven movement
of survivors occurs during removal. Installed regressions pass 41/41, focused removal
12/12, final review checks 4/4, fresh reopening and shortcut 3/3. Five Python files
installed with verified hashes and rollback copies. Restart required. See
[implementation and evidence](evidence/instance-removal-20261125/README.md).

## Instance quantity and patterns — installed November 25, 2026

Add Component > Add existing/new > Next opens Quantity, Linear, Grid or Circular.
Counts apply per selected definition; Add new creates one definition. Patterns
remain editable through a member's Edit instance pattern menu. Shared native links,
parent-local placements, scene-only preview, atomic Undo and dependency guards are
implemented. Schema 7 persists parent-owned pattern metadata; schemas 1–6 remain
readable. Installed regressions pass 54/54; final shortcut checks 3/3 and fresh-process
reopen/reference/export checks pass. Thirteen Python files installed with verified
hashes and rollback copies. Restart required. See
[implementation and evidence](evidence/instance-quantity-20261125/README.md).

## Condensed/expanded instances — installed November 25, 2026

Owner's renewed implementation instruction authorizes the prepared layout.
Assembly > Instances now switches numbered occurrences and collapsed identity
groups, preserving individual actions, selection and model/Undo/Edit state.
Preference, imports and identity pass fresh-process reopening. Final focused 9/9
and desktop-shortcut 3/3 checks pass; three Python files installed and hash verified.
Restart required. Broad checks retain baseline clipboard/name-fixture failures and
an order-sensitive viewport ring check (passes alone on baseline and final code).
See [full evidence](evidence/instance-display-20261125/README.md).

## Move Components — installed November 25, 2026

The approved Move/Rotate/Align workflow is installed in the existing owner payload.
Use the Assembly move button or a child occurrence's Move Components context menu.
Distance/vector, point-to-point, axis/angle, axes/frames and native drag handles
preserve the fixed active assembly, parent-relative/shared ownership and Edit context.
Preview, snapping, Apply/OK/Cancel and atomic Undo are implemented. All 22 affected
movement/reference/numeric checks pass; fresh reopening, six native method captures
and four existing-shortcut checks pass. The broader run passes 60/61, with one
order-dependent constraint-preselection check still unresolved (it passes alone).
See [exact evidence and limitation](evidence/move-components-20261125/README.md).
Eleven Python files were installed with hash verification and rollback copies;
no native rebuild. Restart FreeCAD Plus.

## Native file formats and Classic conversion — installed November 25, 2026

Owner instruction "implement file extensions and conversions" approved the
previously rendered workflow. Native App/GUI format handling and explicit Classic
conversion are installed in the existing owner payload, with retained rollback
files and all eleven installed hashes verified. Format is content-based: Plus
`.cadprt`, Classic `.FCStd`. Native Open/Save/Save As/Save Copy/Save All/close and
component import/add/export follow that distinction. Repair preserves originals;
unsupported Classic structures remain explicit conversion errors.

The App/GUI build succeeds. Final installed acceptance passes 61/61, including
22 new native/GUI workflow cases and existing conversion, import/export and
external-definition coverage. Source regression passes 60/60 and the final
transaction safeguard passes all 22 workflow cases. Six outputs reopen in a fresh installed
process with geometry editing/Undo and original Classic content preserved.
Four existing-shortcut checks also pass. The owning
[evidence record](evidence/file-formats-20261125/README.md) records the
reviewed screenshots, source/runtime provenance and bounded
conversion limitations. Restart running sessions for the native update.

## Responsive component tabs — installed November 25, 2026

Approved sizing is installed: equal tabs shrink to a common text-fit minimum and
retain their previous padded maximum. Native source, installed and existing-shortcut
checks pass; all tabs remain readable/clickable at minimum. Only panel.py changed
in the runtime; its hash is verified and a rollback copy is retained. Restart the app.
See [evidence](evidence/responsive-tabs-20261125/README.md).

## Part-file transfer — installed November 25, 2026

The owner renewed the external-file/export request and approved both native dialogs.
Batch Add existing and independent selected-part `.cadprt` export are implemented
and installed. Shared children and native constraints survive copying; no source-file
dependency remains in an export. Cancel, transactional rollback, recursive/file-cycle
guards and exclusive new-file publication are verified. All 80 installed affected
checks, source/installed fresh reopening and five existing-shortcut checks pass.
The Python-only update retains rollback files; all nine installed hashes match.
Restart running sessions. See [evidence](evidence/part-transfer-20261125/README.md).

## Assembly constraints and component tabs — installed

November 25: the owner-approved native joint integration, recursive collectors and
equal padded left-aligned tabs are installed. Active assembly and Edit remain separate;
parent-local frames replace mandatory child grounding. Schema 6 and one native Assembly
module were delivered with rollback copies and matching hashes for all 11 payload files.
All 30 new cases pass; source/installed affected runs both pass 81/82. The sole error is
the older pilot test deleting protected coordinates, reproduced on the prior installed
runtime. Source/installed saved reopening and all six existing-shortcut checks pass.
See [evidence and screenshots](evidence/assembly-constraints-20261125/README.md).
Restart existing sessions. The separate file import/export request was cancelled;
no new transfer workflow was implemented. The older unrelated failures below remain open.

## Add Component — installed

November 24: approved always-open dropdown and separate existing/new child dialogs
are installed with rollback copies. All 55 affected native checks pass, including
13 new workflow cases, hierarchy/import regressions, standalone New Component,
active assembly, History rename and toolbar behavior. Domestic/external saved
children reopen with native IDs, geometry and linked ownership intact; add/Undo
also works after reopening. All six existing-shortcut checks pass. No native rebuild or schema migration was needed.
See [evidence](evidence/add-component-20261124/README.md). Restart running sessions.
The older unused-display/cleanup issues recorded below remain a separate scope.

## Active assembly selection — installed

November 24: owner-approved Parts/Assembly/History tabs, selected-part assembly
root, Parts context action and counted selector are installed with rollback copies.
All nine new assembly cases pass; the final source assembly/creation run passes
13 checks. Installed affected run: 68/75 pass, seven pre-existing unused-part
display/cleanup assertions fail on both old and new runtime. These remain open,
not skipped or represented as passing. Fresh-process reopening preserves the
local choice, native IDs and geometry; all 14 existing-shortcut checks pass. See
[approval, direct screenshots and validation](evidence/active-assembly-20261124/README.md).
Restart existing sessions. No native rebuild or document migration was needed.

## History component heading — installed

November 24: approved far-left active component row and right-click Rename are
installed. Source/installed 44-case suites, fresh-process save/reopen checks and
five existing-shortcut checks pass. Restart running sessions. See
[evidence and screenshots](evidence/history-component-20261124/README.md).

## Single Pattern item in Elements — installed

November 24, 2026. Owner directed completion of the existing preview. Native
Elements now represents generated curves and spacing helpers with one actual
non-expandable Pattern row. Source/unrelated geometry stays separate; selection,
visibility, member filtering and the existing editor are integrated. Free-copy
patterns retain operation identity without acquiring constraints. Deleting an
operation removes its recipe with the geometry in the same Undo transaction.
All 102 affected regression checks pass, followed by six focused checks on the
final installation, four saved-file edit/reopen cases and the existing shortcut.
12-by-12 and 20-by-20 grids retain chains, Equal sizes and one Elements operation
row. Restart FreeCAD Plus to load the native update. See
[implementation and results](evidence/pattern-elements-20261124/README.md).

## Persistent pattern memory error — reproduced, corrected and installed

November 24, 2026. The owner's saved sketch reproduces the allocation error at
20 by 20 with verified 0.100 in pitches. Generated constraint labels were rendered
before Pattern grouping, creating oversized intermediate images. Newly inserted
constraints now remain hidden until final grouping sets their intended visibility.
The installed exact-file Apply passes in 16.86 seconds, retaining spacing chains,
Equal relationships, source constraints and units. All 96 installed regression
tests pass, plus fresh-process editing/reopening at 420 instances and the existing
desktop shortcut check. The original desktop file is unchanged. Restart the app.
Earlier GUI reproduction probes accidentally retained 20 mm pitches; the harness
now commits and asserts actual inch values. See
[correction and validation](evidence/pattern-label-allocation-20261124/README.md).
The subsequent Elements-list implementation is tracked above.

## Large circle-pattern memory — installed

November 24, 2026. Owner reported an allocation error after applying a 20-by-20
circle grid. Sparse solver diagnosis now avoids dense Jacobian/factor copies and
reduces only needed dependency columns; factorization memory is reused sequentially.
The installed task completes in 17.43 seconds versus 32.78,
with peak private memory reduced from 1.54 GB to 1.21 GB.
All spacing/Equal relationships, conflict checks, pitch edits, hiding and Undo remain.
The exact original allocation error did not reproduce in the isolated fixture;
these are verified reductions in memory pressure, not a universal OOM guarantee.
91 native tests and 94 build-runtime application checks pass; 75 installed
cases have no failures/errors and one upstream skip. Saved-grid reopening and the
existing shortcut pass too. Restart the app.
See [measurements, implementation and limits](evidence/pattern-memory-20261124/README.md).

## Existing Sketch Pattern editing — installed

November 24, 2026. Owner approved the populated editor and Apply/Done/Cancel
workflow. Double-click either the single Pattern icon or constraint-list entry to
edit original geometry, counts, spacing and directions, including angular/radial
patterns and explicit units. Preview replaces the old instances without changing
the document. Done updates/closes; Apply updates/clears; Cancel discards pending
edits. Persistent native geometry IDs preserve definitions across save/reopen;
surviving copy identities and native spacing/Equal relationships are retained.
Recoverable older grouped patterns open with an equivalent layout; ambiguous or
dependent cases explain the blocker rather than discarding geometry.
All 93 installed application checks and 88 native tests pass, plus four
fresh-process saved-file edits and three existing-shortcut checks. A fixed-length
12-by-12 grid applies in 4.04 seconds and edits in 3.80 seconds locally.
Restart FreeCAD Plus to load the update. See
[implementation, native captures and delivery](evidence/pattern-edit-20261124/README.md).

## Pattern groups and fixed-length grid speed — installed

November 24, 2026. The owner approved one Pattern entry/icon without expandable
children. Fixed-length 12-by-12 line grids now apply in 4.12 seconds through the
installed task (3.81 seconds through the service), versus the previous 57.28 seconds.
Both endpoint spacing chains, 143 Equal copy lengths and two pitch drivers remain;
source length/orientation and pitch edits propagate correctly. Hide spacing chain
also hides all grouped constraint graphics while retaining the Pattern list entry.
Double-click the entry to edit its pitches with the normal unit-aware editor.
All 79 installed application checks and 88 native Sketcher tests pass. Fresh-process
reopening verifies grouped line/circle grids, renumbered constraints and legacy files.
The existing desktop shortcut passed both task/editor checks (4.04-second Apply).
Restart FreeCAD Plus to load the native update. See
[implementation, captures and delivery](evidence/pattern-group-20261124/README.md).

## Pattern batching — prior update (line slowdown resolved above)

November 24, 2026. Owner approved batching and asked to repeat the 12-by-12 test.
The Python service batches copied geometry/constraints and linear/radial-only chain
additions, protects source/accepted Equal constraints during redundancy fallback,
and sends one native visibility update instead of redrawing per helper constraint.
The installed circle grid applies in 1.409 seconds through the service and 1.568
seconds through the task button (1.539 via the existing shortcut). All 72 installed
checks pass, plus fresh-process saved-grid diameter/pitch edits and shortcut acceptance.
Both installed file hashes match the manifest; the previous service is backed up.
Restart FreeCAD Plus to load it. Fixed-length line grids still have expensive native
redundancy checks: the additional 12-by-12 line benchmark took 57.28 seconds. No
claim of universal 1.5-second performance or changed native solver is made. See
[evidence and remaining performance limit](evidence/pattern-batching-20261124/README.md).

## Pattern/task corrections — installed

November 24, 2026. The owner approved the concrete Qt proposal with “Approved. Implement”.
Pattern fields now fit narrow docks; completed directions and visible spacing helpers
preview independently. Original size drivers feed copied Equal relationships while
projected distances preserve source freedom. Pattern and Mirror have Done on the left
(apply then close) and Apply on the right (apply then clear selections/references).
Invalid Done retains inputs; empty Done closes; Cancel discards pending work.
All 68 installed application checks, 88 native tests, five fresh-process saved-file
checks and four existing-shortcut checks pass. Six installed file hashes match the
delivery manifest; original installed files are backed up. Restart FreeCAD Plus.
See [scope, actual native screenshots and verification](evidence/pattern-corrections-20261124/README.md).

## Spacing chains and quantities — installed

November 24, 2026. Owner-approved implementation is installed. All 88 native tests,
144 installed application tests, four fresh-process file checks and two shortcut
checks pass. Saved helper identities survive process changes; hidden chains retain
their driving equations. Restart FreeCAD Plus to load the native update. See
[implementation, metadata contracts and acceptance](evidence/spacing-units-20261124/README.md).

## Sketch Pattern installed - November 24, 2026

Owner requests a dedicated Mirror-style task replacing Move / Array Transform.
Clarified counts include the original; circular spacing supports angular pitch or
total angle. Linear has one/two directions; each direction independently offers
One dimension, Two dimensions (separate forward/backward values), or Symmetric.
Circular has the same extent modes and Angular, Radial, or Angular + radial.

Owner approved the [screenshots and workflow](evidence/sketch-pattern-preview-20261124/README.md)
in chat: "approved. implement". The native tool bridge, Python task/geometry services,
reference selection, live preview, optional relative dimensions and native transactions
are implemented. Counts include the original; symmetric counts are odd, and full-circle
totals do not duplicate the endpoint. Ordinary sketch panels restore on leaving the tool.

Existing native build succeeded; 23 pattern cases and all 53 installed acceptance/
regression cases passed. The unchanged desktop shortcut passed Apply/Undo/Done;
a fresh process reopened the dimensioned native sketch with 4 source degrees of
freedom. Installed files have verified hashes and native rollback copies. See
[acceptance, limitations and screenshots](evidence/sketch-pattern-20261124/README.md).
No release or EAS/Expo build occurred. Unrelated project.previewfirst.json remains untouched.

## Compatible symmetry redundancy installed - November 24, 2026

The solver accepts compatible full/partial symmetry redundancy without removing
saved constraints. Actual conflicts and unrelated redundancy still report errors.
The existing command, appearance and selection workflow are unchanged.

Native Sketcher and dependent PartDesign builds passed, with 88 C++ tests and
39 installed checks passing (one existing upstream skip). The desktop shortcut's
fresh-process native constraint check passed. Three native modules and the new
test script are installed with hash verification and retained rollback copies.
Restart existing processes. See [implementation and evidence](evidence/constraint-symmetry-20261124/README.md).

## Sketcher symmetry workflow installed - November 23, 2026

Approved dedicated task with an enlarged scrollable Geometry list, single-line
symmetry reference and Apply/Done. Mirror opens without preselection. Apply creates
the set and stays open; Done closes only symmetry. Native sketch sections hide
during the tool and restore afterward. Click adds, Shift-click removes, and native
geometry/options/Undo remain. No automatic dimensions are introduced.

All 41 installed regression checks passed, including 12 symmetry cases and 29
related sketch regressions. The existing desktop shortcut also passed a fresh-process
check; owner config hashes are unchanged. Installed native module hash matches the build and its
previous version is retained for rollback. See [acceptance and direct screenshots](evidence/sketch-symmetry-20261123/README.md).

## Feature click/Shift-click selection installed - November 23, 2026

Approved: plain click adds eligible feature inputs once; Shift-click removes them.
Shared Extrude/Revolve, Loft, Thicken, Shell, Fillet/Chamfer/Draft and plane/sketch
placement collectors apply the rule, including History and connected/tangent picks.
Single-reference inputs clear on matching Shift-click; region and whole-sketch
edge removal preserve native mapped references. Existing list controls remain.

All 12 final focused development and 134 installed regression checks passed, plus
the existing desktop shortcut's fresh-process viewport gesture check. Eleven
payloads have verified hashes and retained rollback copies. Owner sessions/settings
and unrelated project.previewfirst.json were preserved. Restart older processes.
See [native acceptance and captures](evidence/feature-pick-20261123/README.md).

## Sketch dimension single Enter installed - November 23, 2026

Approved: one main/keypad Enter applies a valid sketch dimension and closes the
native dialog, including edits, units and arithmetic. Invalid text stays focused
and open. Native validation, Cancel and reference controls are retained.

All seven focused installed regression checks passed, covering dimension types,
Plus/Classic, selection persistence, Undo/Redo, invalid recovery and unrelated
numeric fields. A fresh process through the existing desktop shortcut also passed.
Two Python payloads were installed with hash checks and retained rollback copies;
validation used isolated profiles. No owner settings or unrelated files changed.
See [implementation and native acceptance](evidence/dimension-enter-20261123/README.md).

## Shell and shared list controls installed - November 23, 2026

Approved Shell opens empty or with invalid preselection and collects faces without
a target field or Select/Confirm toggle. Fillet/Radius, Chamfer and Draft use the
same list activation, Delete/Remove and Clear controls. Repeated picks add once;
Clear disables Use all edges. All modified workflows use component-owned inputs,
independent of Classic active Body. Shell retains native Thickness identities.

Twenty focused build checks and all 99 installed regression checks passed, plus
actual viewport picking, final-preview/list switching, fresh-process reopen/edit
and the existing desktop shortcut. Eight payloads were installed with hash checks
and retained rollback copies. Validation used isolated profiles; owner settings
and unrelated project.previewfirst.json were preserved.
See [implementation, native captures and acceptance](evidence/dressup-lists-20261123/README.md).

## Fillet selection freeze repaired and installed — November 23, 2026

Fixed a reproducible selection-notification loop when clearing Fillet edges and
picking again with curve-chain selection. Mapped seed edges are no longer toggled
twice. Plus Fillet opens whole-solid inputs with no automatic all-edge selection
and uses explicit/sole component targets independently of Classic active Body.

Eight focused build checks and all 90 installed checks passed, including actual
viewport picking, Cancel and Undo/Redo. Installed audit, fresh-process reopen/edit
and the existing desktop shortcut passed. Four payload files have rollback copies;
owner sessions/settings remain untouched. Restart older processes to load the fix.
See [repair and direct captures](evidence/fillet-20261123/README.md).


## Unified Loft installed — November 23, 2026

Owner approved the amended Solid/Sheet proposal. Shared Loft creation/editing now
offers New/Add/Subtract, ordered sections and native Loft options. Sheet forces
and locks New. Plus task entries are combined; Classic aliases dispatch to shared
Add/Subtract in component documents, independent of ambient native Body state.
Saved native Lofts retain native editing/identities. All shared target, History,
visibility, validity-color and transaction conventions apply.

Broad build suite 118 checks, expanded build Loft suite 17, installed broad suite
120 and final installed Loft suite 17 passed. Installed UI/color/drag-model audit,
binder entries, fresh-process recompute and existing shortcut verified. Ten payload
files installed with rollback/hash checks; owner sessions/settings and unrelated
project.previewfirst.json preserved. [Acceptance and direct screenshots](evidence/loft-20261123/README.md).

## Component-only routing repair installed — November 23, 2026

Shell now resolves the selected solid's Body regardless of Classic active-Body state;
empty Plus selection asks for a solid instead of silently using that state. Older
Body-owned sketches stay in shared Extrude/Revolve tasks. The owner's rule that
Plus has an active Component and no active Body is recorded for every modified
workflow and future feature migration.

All 31 build and 31 installed checks pass, plus the native multi-solid/migrated-
creation audit, fresh-process reopen and existing shortcut check. Four payload
files have rollback copies; owner sessions/settings were preserved. See
[repair, audit and screenshots](evidence/shell-routing-20261123/README.md).

## Shell, Thicken and Modeling Surface section installed — November 23, 2026

Owner approved the combined preview and requested implementation. Surface's six
native tools and the new Thicken now share a Surface section in Modeling; the Plus
Surface tab is removed. Native Surface/Classic access remains. Thickness is named
Shell in the native command/task; existing identities/properties/labels remain.
Invalid sheets are rejected before Shell creates a feature, and declined/failed
initial task entry rolls back its transaction.

Thicken provides associative New/Add/Subtract from one sheet or connected faces,
total thickness, Along/Opposite normal/Symmetric, and Sharp/Rounded joins. It reuses
target visibility/colors, scrolling selections, History/eyes, deferred typing,
creation/editing and atomic persistence. Saved recompute is independent of active
editing context; interactive input keeps ownership and strict-order admission.

Eleven focused build and eleven final installed checks pass, in addition to the
106-case installed broad regression run (107 distinct cases overall). Installed
native UI capture, separate-process reopen/recompute and the existing shortcut
check passed. Eleven payload files have retained rollback copies. Owner sessions
and settings were preserved; existing processes need restart to load new modules.
See [implementation and direct screenshots](evidence/thicken-20261123/README.md).

## Revolve Solid/Sheet installed — November 23, 2026

Owner approved implementation. Revolve now shares Extrude's Solid/Sheet choices:
Solid defaults on; Sheet selects and locks New and clears the target. Returning
to Solid re-enables New/Add/Subtract. Native curve rotation produces uncapped
sheets; axis, angular offset, angle, reverse, symmetric/two-side and reference
controls remain. Existing saved Revolves default to Solid.

All 96 build and 96 installed regression checks passed, including eight new Sheet
Revolve tests and existing Extrude, Solid Revolve, visibility and history checks.
Native command/mouse/accept/edit, fresh-process reopen/recompute and existing
shortcut verification also passed. Six scripts installed with rollback copies.
Owner sessions/settings were preserved; existing processes need restart to load
the changes. See [evidence and installed images](evidence/revolve-sheet-20261123/README.md).

## Extrude Solid/Sheet installed — November 23, 2026

Owner approved implementation. Extrude now has Solid/Sheet on the left (Solid
default), New/Add/Subtract on the right. Sheet selects and locks New, removes any
target and produces uncapped native sheets from open or closed curves. Solid
re-enables the operations. Existing Extrudes default to Solid; Revolve is unchanged.

Ten focused build checks and all 88 installed regressions pass. Installed command,
mouse selection, double-click edit, separate-process save/reopen/recompute and
existing-shortcut checks passed. Four scripts installed with retained rollback
copies; owner sessions/settings preserved. Existing sessions need restart to load
the changes. Sheet limits currently require forward planar faces; taper requires
closed profiles and Length. See [evidence and installed screenshots](evidence/extrude-sheet-20261123/README.md).

## Selection button appearance/click repair — November 23, 2026

Owner reported the curve-intent control was dark in Light and opened only through
its arrow. It now copies the selected menu item's label/icon without inheriting
its checked state, and uses a full-button popup. Menu checkmarks and saved intent
are retained. Native Light/Dark previews preceded the repair; five build and five
installed checks passed, including icon/label/arrow clicks and native curve picking.
Two scripts installed with rollback copies. See
[evidence and installed images](evidence/selection-button-repair-20261123/README.md).

## Selection toolbar and sketch buttons installed — November 23, 2026

Owner approved both previews. Chain control now shows its current icon/name;
category filter summarizes All/omitted/only, with Select all/reset and transactional
Select 1 category replacement. Outside/Escape dismissal keeps the prior filter;
the last checkbox cannot be cleared, and older empty saved filters recover to All.
Sketch tasks now show Exit Sketch and an adjacent Cancel while an action is active.
Cancel follows one native Escape pair, including partial-step reset, in both modes.

SketcherGui and scripts built successfully. All 16 build and 39 installed regression
checks passed, along with eight installed visual cases, fresh-process persistence
and existing-shortcut verification. Five installed files have retained rollback
copies. Owner sessions/settings were preserved; existing sessions need restart to
load cached code. See [implementation and screenshots](evidence/selection-sketch-controls-20261123/README.md).

## Selection toolbar preview — November 23, 2026

Owner requests named curve-intent controls, category summaries, Select all/reset,
Select 1 category replacement, and a nonempty-filter safeguard. Owner clarified
Select 1 chooses one category. Native Qt UI prototype checks passed for labels,
summaries, singleton replacement, outside/Escape cancellation, reset and final-
category protection. Geometry admission and saved preferences are disconnected.
Subsequently approved and implemented in the increment above. See
[original screenshots and scope](evidence/selection-controls-preview-20261123/README.md).

## Sketch Exit/Cancel control preview — November 23, 2026

Owner requests Exit Sketch instead of Close and an adjacent Cancel while a sketch
action is active, behaving like Escape without leaving sketch edit. Native-widget
prototype covers idle, rectangle and constraint states; Cancel preserves the open
sketch/completed geometry and Exit Sketch closes it. Automatic active-tool detection
was fixture-driven in this prototype. Subsequently approved and implemented above
with native active-handler detection.
See [preview and native implementation scope](evidence/sketch-exit-preview-20261123/README.md).

## Creation selection repair installed — November 23, 2026

Owner reported that new-component navigation left selection active and hid idle
tasks. The creation helper now clears all selection after opening History and
synchronizes tree highlights. The new component remains active; Plus Create Geometry
shows New Sketch and datum actions. No delayed clearing affects subsequent picks.
Eight focused build checks, eight installed regressions and all three installed
creation-path visual checks passed. Python-only installation retains rollback files;
the existing shortcut was verified with isolated settings. Existing owner processes
were preserved and need restart to load cached modules. See [evidence](evidence/creation-selection-20261123/README.md).

## Component creation and modeling task updates installed — November 23, 2026

Owner approved all three pending previews. New File/New Component activate the new
component and select History, including empty files and externally owned definitions;
generic factories/import/copy preserve their existing navigation. No extra instance
is placed. The Start Part/New Body task card is removed across modes. Plus single-
sketch Modeling Tools shows Extrude and Revolve; Classic retains Pad/Pocket and
Revolve/Groove, opening shared component tasks with the matching operation. Other
tools and native legacy compatibility remain intact. Future additive/subtractive
workflow migrations must consolidate Plus task entries too (e.g. Loft), as recorded
in the roadmap and development guidelines.

Eight focused build checks, **113 installed regressions**, five separate startup
checks and installed native visual checks passed. PartDesignGui and dependencies
were built/installed with original and loaded-image rollback backups. Owner sessions
were preserved; existing processes need restart to load updated modules. See
[implementation and delivery evidence](evidence/component-task-updates-20261123/README.md).

## Sketch Modeling Tools preview — November 23, 2026

Plus task mode should consolidate Pad/Pocket to Extrude and Revolve/Groove to
Revolve; Classic keeps its buttons but opens the shared workflows in component
documents. Both native prototype lists and six command-entry routes pass, with
selected-profile prefill and Cancel preservation. Historical preview, subsequently
approved and implemented above.
See [scope, screenshots and routing evidence](evidence/sketch-tools-preview-20261123/README.md).

## Remove New Body task prompts preview — November 23, 2026

Owner requests removal of all New Body Tasks starting prompts. The single Start Part
watcher registration is isolated for removal across panel modes. Native-widget
simulation checks three contexts and preserves Create Geometry. Historical preview,
subsequently approved and implemented above. See [scope and evidence](evidence/no-body-task-preview-20261123/README.md).

## New component navigation preview — November 23, 2026

Owner requests newly created components become active with Components > History
selected. Native UI-only cases for existing and empty files pass activation/tab/
ID/link checks. Historical preview, subsequently approved and implemented above.
See [preview and next implementation scope](evidence/new-component-preview-20261123/README.md).

## Prominent task errors installed — November 23, 2026

The owner approved the native amber-error preview. The shared `TaskStatus` widget is
implemented and installed for Plane/Sketch placement and Extrude/Revolve selection,
validation, preview/result and acceptance errors. It uses the approved target-field
colors, padding, semibold plain text and wrapping. Newly raised errors scroll into
view without changing focus; one bounded follow-up handles native task-group resizing.
Repeating the same error does not keep scrolling. Valid recovery restores ordinary
styling; long messages reveal their beginning. No geometry, reference, History,
visibility, document schema or task acceptance semantics changed.

All three focused native widget checks passed, followed by **122 installed regression
checks**, five separate fresh startup checks and four installed visual/recovery cases.
The tests cover focus, repeated scrolling, wrapping/literal labels, valid recovery,
queued close cleanup and the affected modeling workflows. Source/build/install hashes
match for all five Python files; original rollback files are retained. Only the
FreeCADPlusScripts target was needed. The existing shortcut launches the update with
isolated settings. Open owner sessions remain untouched and need a restart to load
their cached Python modules. The shared style is now required for future inline task
errors in DEVELOPMENT_GUIDELINES. See [implementation evidence](evidence/task-errors-20261123/README.md).

## Prominent task-error preview pending — November 23, 2026

Owner requests amber highlighting for the insufficiently prominent attachment error
and the same treatment for future implemented errors. The native UI candidate uses
the existing Extrude target palette, padding, wrapped semibold text and shared error
classification across Plane/Sketch and Extrude/Revolve. Newly raised offscreen errors
scroll into view with a bounded native-layout follow-up; successful validation clears
the highlight. All four candidate scenarios pass visibility/recovery checks and
preserve references, IDs and saved visibility. No feature task is accepted.

**Historical preview, subsequently approved and implemented above.**
Session `16176df60dd2`, fingerprint
`4f5aa46a46bf63433fa196c22609ad24163c52d38805f2ac1a0544c6c4581511`.
See [screenshots, candidate sources and implementation scope](evidence/task-error-preview-20261123/README.md).
The preview preserves owner sessions and untracked `project.previewfirst.json`.

## Attach Sketch sequential-order repair — November 23, 2026

Owner clarified the failing route is the Attach Sketch button (`Sketcher_MapSketch`).
The native command checked cycles but not History position before support assignment;
the resulting dependency sort could then silently move the sketch after a later plane.
The command now checks the chosen existing sketch against the original selection
before attachment modes and again before changing support. Sketch support-property
picks share the guard. Rejection preserves support, map mode, placement, order and
Undo count and says to reorder History, then try again. Explicitly moving the plane
before the sketch permits retry. Classic documents retain their native behavior.

Native FreeCADGui/SketcherGui and dependencies were rebuilt and installed with
source/build/install hashes and retained original/loaded-image backups. All 67 focused
build checks and 217 installed regressions passed, including the actual native command,
reorder/retry, Undo/Redo, managed sketch task, support-property rejection and classic
document compatibility. Five separate startup checks also passed. The installed
fresh-process warning was captured and inspected.
See [repair evidence](evidence/sketch-attachment-order-20261123/README.md).

The owner's regular-profile process (PID 21716 during installation) was preserved;
its loaded libraries remain backed up. **Save and restart that session to load the
native fix.** Validation and the separate shortcut launch use isolated profiles.
Unrelated `project.previewfirst.json` remains untouched. Installation briefly created
one module at the build-style location; it was hash-verified and moved into backup,
then all twelve final installed outputs were verified at their actual runtime paths.

## Plane/Sketch placement and History reordering installed — November 23, 2026

Owner approved both previews: "implement the plane and sketch placement as well as
the reordering of the history tab". Both are implemented and installed. Compatible
plane picks accumulate; conflicts replace the defining set. Plane/face,
line/straight-edge and point/vertex inputs are interchangeable. New line+point
construction is through the point, normal to the line. Older saved containing-plane
geometry is preserved by an additive construction flag, including on Cancel/open.

History keeps Coordinate System first and fixed. One-feature drags persist a preferred
order while retaining all transitive dependencies. Invalid moves are corrected before
the first consumer (or after the last input), with a popup naming the blocker.
Source-owned transactions support Undo/Redo; native links, ownership and geometry
remain unchanged. Active tasks/transactions and stale drag contexts are refused.

Validation: 62 focused build tests passed. The installed broad suite passed 212 of
213; its remaining external-source fixture was corrected and passed separately,
giving 213/213 covered checks. Five separate fresh startup checks also passed, and
the final installed focused rerun passed 63/63 after a helper-text correction.
Installed Qt drop/popup and native selection fixtures passed, plus fresh-process
save/reopen of order, identities, new construction and legacy geometry. OS-level
mouse drag could not be checked: both computer-control tools failed to attach to
the isolated FreeCAD window with the same window-owner mismatch. This is a tooling
limitation, not a claimed mouse-test pass. See [full evidence](evidence/plane-history-20261123/README.md).

Scripts were installed with source/build/app hash matching and retained rollback
backups. The existing desktop shortcut launched the update with isolated settings.
Unrelated `project.previewfirst.json` remains untouched. No native rebuild was needed.

## History drag-reorder preview — November 23, 2026

The owner requests a fixed first Coordinate System, all defining inputs before their
consumers, and manual drag ordering within those constraints. Dropping an input after
a dependent must put it immediately before its first dependent and show a naming/
explanation popup. The [native UI proposal](evidence/history-reorder-preview-20261123/README.md)
demonstrates a valid independent move, a support plane moved back before its sketch,
and an extrusion kept after its input sketch. Three Qt drop-event cases pass; the
coordinate subtree is non-draggable. Native IDs, visibility, references and model order
remain unchanged. Direct [corrected History](evidence/history-reorder-preview-20261123/corrected-order.png)
and [popup](evidence/history-reorder-preview-20261123/cannot-move-after.png).

**Historical preview, subsequently approved and implemented above.** Session
`661e846aab01`, fingerprint `ae4db163f725c584d967a4f790112838a342f4fe6d8c363df4a8a47528357acf`.
The candidate uses explicit specimen order outcomes. Persistent preferred ordering,
dependency clamps, transaction handling and complete native drag validation remain
implementation work at that preview stage. The owner subsequently approved both.

## Plane selection preview — November 23, 2026

The owner requests matching reference collection for datum planes and sketch planes:
compatible picks accumulate; a conflicting pick replaces the prior defining set.
XY→XZ should leave only XZ. Line+point defines a plane through the point normal to
the line. Planes/planar faces, lines/straight edges and points/vertices are equivalent.
The [native UI proposal](evidence/plane-selection-preview-20261123/README.md) passes
all 16 specimen UI-state checks across both tasks, with unchanged IDs/visibility
after Cancel. Screenshots: [replacement](evidence/plane-selection-preview-20261123/replace-plane.png),
[coplanar lines](evidence/plane-selection-preview-20261123/coplanar-lines.png),
[normal through point](evidence/plane-selection-preview-20261123/normal-through-point.png),
[flat face](evidence/plane-selection-preview-20261123/planar-face.png).

**Historical preview, subsequently approved and implemented above.** Session
`cc6496002256`, fingerprint `3dd056488e4bcc7aa4487ac6d0a28129621057edb87b8311af39e40803862ea5`.
The two UI candidate files use fixture collection/placement callbacks. Production
work must preserve old saved line-plus-point containing-plane geometry when adding
the new normal-through-point semantics. See the evidence's implementation scope.

## Target selection and coordinate-system persistence — November 23, 2026

The owner approved and both changes are implemented and installed. Extrude/Revolve
Add/Subtract select the sole eligible current solid automatically, preserving a valid
existing target. Otherwise Target solid receives the approved amber highlight and
inline guidance, without a popup. Profile/region picking and acceptance require a
target. Deliberate Clear persists through numeric/preview updates. Hidden targets
use the existing selected-solid display while History eyes remain unchanged.

The base native Coordinate System, Origin point, axes and planes now have document-level
deletion protection in Plus files, in addition to their native GUI veto. Existing files
gain protection without migration or replacement objects. Visibility, native identities,
whole-owner deletion, Undo/Redo and cancellation remain intact; custom datums and legacy
documents retain their existing behavior. File and backend Body frames are protected too.

Validation: all 16 focused build checks, 202 installed regression tests and 5 separate
fresh-startup tests passed. Twelve installed UI cases cover zero/one/two targets across
both tools and Add/Subtract. A fresh process reopened the saved file and rejected all
24 frame-object deletion attempts without changing IDs or visibility. The app was
restarted through the existing desktop shortcut using explicitly isolated settings;
rollback copies are retained. No owner-profile process was running during installation.

Direct installed screenshots: [multiple solids](evidence/target-coordinate-20261123/multiple-solids.png),
[sole solid](evidence/target-coordinate-20261123/sole-solid.png),
[no solid](evidence/target-coordinate-20261123/no-solid.png),
[Revolve](evidence/target-coordinate-20261123/revolve-target.png).
See [implementation/build/installed evidence](evidence/target-coordinate-20261123/README.md).

## Target highlighting and sole-solid preview — November 23, 2026

The owner revised the unapproved popup to field highlighting and automatic choice
of the sole body. The native Extrude/Revolve candidate selects one available solid;
multiple candidates get a focused amber Target solid field with inline guidance;
zero candidates get an inline explanation. No modal dialog appears.
All 12 fixture UI cases (zero/one/two candidates, both features and Add/Subtract)
rendered as intended, including unchanged hidden-target eyes and restoration of
native IDs/visibility after Cancel. The renderer supplies candidate lists; actual
eligibility enumeration and full intake/lifecycle guards are pending implementation.
Direct [multiple solids](evidence/target-highlight-preview-20261123/multiple-solids.png),
[sole solid](evidence/target-highlight-preview-20261123/sole-solid.png),
[no solid](evidence/target-highlight-preview-20261123/no-solid.png).
**Subsequently approved and implemented with coordinate-system persistence above.**
See [scope/provenance](evidence/target-highlight-preview-20261123/README.md).

## Target-first Add/Subtract prompt preview — November 22, 2026

The owner requests a missing-target error before selecting profile curves in Add/
Subtract. A native candidate shared by Extrude/Revolve shows the immediate popup
and focuses Target solid after OK. All four mode/feature combinations show it;
preview updates and modes with an existing target do not repeat it. Document IDs
remain unchanged. Direct [Add popup](evidence/target-first-preview-20261122/add-popup.png),
[Subtract popup](evidence/target-first-preview-20261122/subtract-popup.png), and
[target focus](evidence/target-first-preview-20261122/target-focus.png).
**Superseded by the November 23 field-highlight/sole-solid proposal above. Do not implement the popup.**
The candidate is a UI demonstration; direct command startup, intake guards,
cleared/invalid target handling and complete dialog lifecycle are implementation work.
See [preview provenance and scope](evidence/target-first-preview-20261122/README.md).

## Strict sequential History — November 22, 2026

The owner approved strict sequential History and preventing sketches or other inputs
from appearing after their consumers. The production projection now orders native
dependencies across Body boundaries, including expression links and Body result
references, with creation IDs breaking independent ties. Profiles stay before their
Extrude/Revolve operations. Existing saved graphs display in dependency order without
rewriting their geometry, ownership, visibility, identity or schema.

Shared input admission rejects later/self inputs before supported editor mutations.
It covers Extrude/Revolve, sketch placement, planes and the native modeling input
paths. Coordinate layout/eyes and other tabs are retained. No drag-reorder action
was introduced; future ordering actions must obey predecessor constraints.
See [technical contract](ARCHITECTURE.md#creation-editing-and-history) and
[implementation evidence](evidence/sequential-history-20261122/README.md).

All **28 targeted development checks** and **165 unique installed native checks**
passed. Six conversion checks initially encountered existing test destinations;
all nine conversion checks passed in a fresh directory. Five startup/UI-mode checks
ran in a separate fresh process. [Aggregate acceptance](evidence/sequential-history-20261122/acceptance.json)
retains the original run and verifies every failed case has a passing retry.
Separate installed processes confirmed [actual History order and input clicks](evidence/sequential-history-20261122/visual.json)
and [fresh reopen](evidence/sequential-history-20261122/reopen.json), preserving IDs and volumes.
Reviewed [installed screenshot](evidence/sequential-history-20261122/history.png).
The Python payload is installed with rollback copies and matching source/build/app hashes.
The existing shortcut launched and verified a separate isolated updated instance;
disposable fixtures were removed, retaining rollback and the active profile.
The owner's already-open window still contains an unsaved Unnamed document and was
left untouched; that older process needs a restart after the owner saves it.
Unrelated project.previewfirst.json remains untouched.

## History coordinate icons and collapsed defaults — November 22, 2026

The owner approved the direct native preview with **"implement"**. Axes/Planes now
use their children's native icons. Coordinate System and descendants start collapsed;
ordinary refreshes preserve manual expansion choices. Source and installed payload
match the approved candidate. All **14 existing native panel/History checks passed**,
including eyes, task-time clicks, selection, Undo, source ownership and saved visibility.
A separate installed process confirmed defaults, identical icon images, preserved
manual expansion and unchanged geometry visibility. Reviewed installed screenshots:
[default](evidence/history-icons-20261122/default.png),
[root opened](evidence/history-icons-20261122/groups.png),
[child icon comparison](evidence/history-icons-20261122/children.png).
See [implementation evidence](evidence/history-icons-20261122/README.md) and
[preview provenance](evidence/history-icons-preview-20261122/README.md).
The Python payload was refreshed and installed with rollback retained. The existing
desktop shortcut was restarted and verified with isolated user/system/data paths;
the app remains open. Disposable validation fixtures and inactive profiles were removed.
The owner profile and unrelated project.previewfirst.json were untouched.

## Unified Revolve implementation — November 22, 2026

The owner approved: **"implement the expanded selection list and revolves"**.
The shared Extrude/Revolve profile list now reserves at least five complete native
rows and scrolls through every selection, including long labels and larger fonts.
Revolution and Groove commands share the feature-centered Revolve task with New Solid,
Add and Subtract, axis selection/guide, degree-based start/end offsets and rotation
angles, symmetric/two-sided sweeps, shared target visibility/colors and History scope.
History editing uses the same populated task and retains feature identity.

Source, native build and installation are complete, with rollback retained:
[manifest](evidence/revolve-implementation-20261122/install-manifest.json).
All **11 focused development-build checks** and **188 installed native tests** passed:
[focused](evidence/revolve-implementation-20261122/build-regression.txt),
[installed](evidence/revolve-implementation-20261122/regression.txt).
Separate installed processes passed five native operation/validity visual cases,
actual History target clicks, both expanded lists, atomic invalid rejection and
fresh saved-file reopening with identities and prefilled angular parameters intact:
[visual](evidence/revolve-implementation-20261122/visual.json),
[reopen](evidence/revolve-implementation-20261122/reopen.json).
Reviewed live screenshots: [Revolve list/axis](evidence/revolve-implementation-20261122/overview.png),
[angular controls](evidence/revolve-implementation-20261122/add-valid.png),
[Extrude list](evidence/revolve-implementation-20261122/extrude-selections.png).
See [evidence](evidence/revolve-implementation-20261122/README.md).
The existing desktop shortcut was restarted and verified with isolated user/system/
data paths: [launch](evidence/revolve-implementation-20261122/shortcut.json). The app
remains open. Disposable test files and inactive profiles were removed after acceptance;
rollback copies and the active shortcut profile are retained. The owner profile was
never used, and unrelated project.previewfirst.json remains untouched.
The native limitation is explicit: To first/To last remain disabled; angular reference
starts/limits require a plane through the axis. Legacy native editors are preserved.

## Unified Revolve preview — November 22, 2026

The owner requested Extrude's workflow for New Solid/new body, Add and Subtract
Revolve, combining Revolution/Groove and replacing linear offset/distance with
angular offset/rotation about an identified axis. The native staged proposal is
ready: [profile list and axis](evidence/revolve-workflow-preview-20261122/overview.png),
[angular controls and Add](evidence/revolve-workflow-preview-20261122/add-valid.png),
[Subtract](evidence/revolve-workflow-preview-20261122/subtract-valid.png).
It includes the still-pending larger selection list from the preceding request.
All five native BRep fixture cases (New Solid, Add valid/invalid, Subtract valid/invalid)
passed the preview's geometry/visibility assertions; invalid cases disable OK.
These are native staged screenshots, not an implemented Revolve task or regression
coverage for persistence/selection/editing. The baseline is installed Extrude as the
shared-layout reference. **Subsequently approved; see implementation status above.**
At preview capture, production source and installed files were unchanged. See the
[preview record](evidence/revolve-workflow-preview-20261122/README.md) for provenance,
limitations and the subsequent implementation/validation scope.

## Shared display rule and selected-curves preview — November 22, 2026

The owner's instruction to carry selected-target visibility and additive/subtractive
validity colors into future similar feature workflows is now recorded in
[Task panel](ui-ux-specs/TASK_PANEL.md#shared-selected-target-and-validity-display--november-22-2026)
and the development guidelines. This documents future acceptance requirements; it
does not retrofit unrelated workflows.

The owner also requested at least five visible selected-curve rows with scrolling
or expansion. A native staged Extrude list preview is ready for chat approval:
[top](evidence/extrude-selection-preview-20261122/proposed-top.png),
[scrolled to the final selection](evidence/extrude-selection-preview-20261122/proposed-scrolled.png).
It shows six complete rows at the current native font, satisfying the five-row
minimum, and scrolls through all eight selected edges. The real Extrude remains valid.
The [preview record](evidence/extrude-selection-preview-20261122/README.md) identifies
the isolated candidate and exact fingerprint. **Subsequently approved with Revolve;
see implementation status above.**

## Extrude selected targets and validity colors — November 22, 2026

The owner [approved the native screenshot preview](evidence/extrude-validity-20261122/approval.json).
Selecting a hidden Add/Subtract target in History now displays it in the configured
selection color without changing its History eye. It is opaque while picking the
target and translucent after leaving that field. Already-visible targets keep native
face/edge picking. The target display remains available with Show preview or automatic
preview updates off, and clears when the target or operation no longer needs it.

Add tools are green when valid and yellow when invalid; Subtract tools are red when
valid and pink when invalid. Invalid final operations retain their actual native tool
for display, report the error and cannot be accepted. Invalid Result display falls
back to that colored tool. Malformed inputs clear stale tool geometry. Saved source
visibility, materials and native transaction behavior remain intact.

Four Python files were built and installed with matching source/build/app hashes
and retained rollback copies: [manifest](evidence/extrude-validity-20261122/install-manifest.json).
All **8 focused build tests** and **177 installed native tests** passed with no
failures/errors: [focused report](evidence/extrude-validity-20261122/build-regression.txt),
[installed report](evidence/extrude-validity-20261122/regression.txt).
Separate installed processes passed actual History-click selection, all four colors,
valid acceptance, invalid atomic rejection and fresh saved-file reopening:
[visual results](evidence/extrude-validity-20261122/visual.json),
[reopen results](evidence/extrude-validity-20261122/reopen.json).
Reviewed installed screenshots: [selected target](evidence/extrude-validity-20261122/installed-target-selected.png),
[valid Add](evidence/extrude-validity-20261122/installed-add-valid.png),
[invalid Add](evidence/extrude-validity-20261122/installed-add-invalid.png),
[valid Subtract](evidence/extrude-validity-20261122/installed-subtract-valid.png),
[invalid Subtract](evidence/extrude-validity-20261122/installed-subtract-invalid.png).

The existing desktop shortcut was restarted and verified against the installed app
with isolated user/system/data paths: [launch check](evidence/extrude-validity-20261122/shortcut.json).
The app remains open. Disposable fixtures and inactive profiles were removed; rollback
copies and the active isolated profile remain under runtime validation/extrude-validity-20261122.
The owner profile was never used.

## View fitting after sketch exit — November 22, 2026

The owner [approved the direct native preview](evidence/sketch-exit-fit-20261122/approval.json).
Leaving a new or existing nonempty sketch now fits the visible model to include the
whole sketch, retaining the normal post-exit camera orientation. Fitting follows
native camera, coordinate visibility and task cleanup. It preserves object visibility,
selection, History restoration, geometry, constraints and native transactions.
Empty/deleted sketches, cancelled placement, replacement editors and closed views
or documents do not cause a stale camera adjustment.

The panel and regression module were built and installed with source/build/app
hash verification and retained rollback copies:
[manifest](evidence/sketch-exit-fit-20261122/install-manifest.json).
Seven focused native build cases passed:
[report](evidence/sketch-exit-fit-20261122/build-regression.txt).
All **169 installed native tests** passed with no failures/errors:
[report](evidence/sketch-exit-fit-20261122/regression.txt).
Separate installed processes passed the actual Close-button/large-sketch visual
check and saved-sketch reopening with axonometric orientation retained:
[visual result](evidence/sketch-exit-fit-20261122/visual.json),
[reopen result](evidence/sketch-exit-fit-20261122/reopen.json).
The reviewed [installed exit screenshot](evidence/sketch-exit-fit-20261122/installed-exited.png)
shows the complete rectangle after fitting, matching the approved native preview.

The existing desktop shortcut was restarted and verified with isolated user/system/
data paths: [launch check](evidence/sketch-exit-fit-20261122/shortcut.json).
The app remains open. Rollback copies and the active isolated profile remain under
runtime validation/sketch-exit-fit-20261122. Disposable test fixtures and inactive
profiles were removed after acceptance; the owner profile was never used.

## Sketch coordinate-system visibility — November 22, 2026

The owner [approved the native preview](evidence/sketch-coordinate-visibility-20261122/approval.json)
for hiding the Coordinate System when opening a sketch. New sketch drawing and
existing sketch editing now hide the component Origin, axes and planes temporarily.
New Sketch plane selection still shows planes; Sketcher's red/green drawing axes
remain visible. Exit restores prior display. History eyes remain usable, and explicit
eye choices retain native accept/abort/Undo semantics. Other geometry stays unchanged.

The implementation masks native render switches rather than Visibility properties,
keeping automatic hiding outside document transactions and saved files. It covers
body-owned sketches, external source components, panel disposal and context/document
closure. No C++ build, schema change or preference override was required.

Three Python files were built and installed with matching source/build/app hashes
and retained rollback copies: [manifest](evidence/sketch-coordinate-visibility-20261122/install-manifest.json).
All **162 development-build tests** passed: [report](evidence/sketch-coordinate-visibility-20261122/build-regression.txt).
The final installed suite also passed **162 tests**, with no failures/errors:
[report](evidence/sketch-coordinate-visibility-20261122/regression.txt).

Separate installed processes passed real rectangle drawing, saved geometry and
constraint identity, coordinate hiding/restoration, History tab restoration, and
reopening an existing sketch: [GUI check](evidence/sketch-coordinate-visibility-20261122/visual.json),
[reopen check](evidence/sketch-coordinate-visibility-20261122/reopen.json).
Reviewed native screenshots: [plane selection](evidence/sketch-coordinate-visibility-20261122/installed-placement.png),
[drawing](evidence/sketch-coordinate-visibility-20261122/installed-drawing.png),
[after exit](evidence/sketch-coordinate-visibility-20261122/installed-after.png).

The existing desktop shortcut was restarted and verified against the installed
payload with isolated user/system/data settings, without using the owner profile:
[launch check](evidence/sketch-coordinate-visibility-20261122/shortcut.json).
The restarted app remains open. Rollback copies and its isolated profile are retained
under runtime validation/sketch-coordinate-visibility-20261122; disposable test
fixtures and inactive validation profiles were removed after acceptance.

## Sketch dimensions and feature-task History — November 22, 2026

The owner [approved both changes](evidence/sketch-task-behavior-20261122/approval.json)
after the direct native storyboard. Mouse-only sketch creation no longer adds
unsolicited dimensions. Applicable geometric constraints remain; deliberate typed
sizes and explicit dimension commands still work, and existing dimensions survive
edit entry. The fix drains programmatic QuantitySpinBox notifications while their
signal blocker is active; it does not delete constraints or disable auto-constraints.

Entering feature creation/edit selects Components History and leaving restores the
previous Models/Part Tree/History tab. Sketch placement-to-drawing keeps one saved
tab. Manual browsing during a task remains possible. Custom Sketch/Plane/Extrude,
native feature/datum editors, and standalone Part creation dialogs share the scope.
External-source tasks, context/document teardown and failed native entry clean it up.

The native build passed. Five changed Python modules/tests and FreeCADGui.dll were
installed with source/build/app hash checks and retained rollback copies:
[manifest](evidence/sketch-task-behavior-20261122/install-manifest.json).
Nine focused build cases passed. The final installed suite passed **155 tests** with
no failures/errors: [report](evidence/sketch-task-behavior-20261122/regression.txt).
Coverage includes actual mouse-only Rectangle/Circle/Line/Arc, deliberately typed
on-view dimensions, existing dimensions/Undo/Redo, all prior tabs, manual browsing,
sketch handoff, native Part dialogs, external sources, and existing Extrude, Sketch,
Plane, visibility, numeric commit, Move and Rotate workflows.

Separate installed processes passed real rectangle creation, History transitions,
save/reopen and existing-sketch edit restoration without injected product code:
[GUI check](evidence/sketch-task-behavior-20261122/visual.json),
[reopen check](evidence/sketch-task-behavior-20261122/reopen.json).
Reviewed native captures: [placement](evidence/sketch-task-behavior-20261122/installed-placement.png),
[drawing](evidence/sketch-task-behavior-20261122/installed-drawing.png),
[previous tab restored](evidence/sketch-task-behavior-20261122/installed-after.png).

The existing desktop shortcut was restarted and verified against the installed
payload using explicit isolated user/system/data paths; no owner profile was used:
[shortcut check](evidence/sketch-task-behavior-20261122/shortcut.json).
The restarted app remains open. Rollback backups and its isolated profile remain
under the development runtime's validation/sketch-task-behavior-20261122 directory.

## Extrude visibility and shared tree controls — November 22, 2026

The owner [approved the direct native storyboard](evidence/extrude-visibility-20261122/approval.json)
and requested implementation. History eyes and Part Tree visibility remain usable
through shared feature workflows, including native editors, without accepting or
replacing their active transactions. Extrude entry hides unusable geometry without
revealing hidden eligible inputs. Edit entry shows only profile and target geometry.
Visible solids become translucent, opaque while choosing a target, and use the
configured selection color for the target. Leaving the target field restores its
translucency while keeping that color. Automatic display/material changes restore
on exit/save; explicit eye choices remain undoable. Planar solid/sheet face profiles
are associative; nonplanar faces report the native planar-profile limitation.

The native build passed and 14 changed modules/tests plus the Gui library (15 files
total) were installed with verified hashes and retained rollback copies:
[manifest](evidence/extrude-visibility-20261122/install-manifest.json).
Temporary appearance changes honor NoModify in the native geometry provider;
transient visibility also guards group/link notification properties. No false dirty
flag or temporary material survives opening/cancelling the task or saving during it.

The focused build suite passed 25 cases. The final installed suite passed **134 tests**
with no failures/errors, covering Extrude, Sketch, Plane/datum tasks, shared tree
visibility, external sources, component visibility, Move and Rotate:
[report](evidence/extrude-visibility-20261122/regression.txt).
Fixture corrections account for managed-dock disposal, visible origin defaults and
native focus settling; these do not change those workflows' product behavior.

Separate installed processes passed actual viewport target picking and History eye
clicks, display/material restoration, planar face previews, and saved face/downstream/
external-source reopening and recompute:
[GUI results](evidence/extrude-visibility-20261122/visual.json),
[reopen results](evidence/extrude-visibility-20261122/reopen.json).
Reviewed native captures: [new](evidence/extrude-visibility-20261122/installed-new.png),
[target](evidence/extrude-visibility-20261122/installed-target.png),
[leaving target](evidence/extrude-visibility-20261122/installed-leave-target.png),
[edit](evidence/extrude-visibility-20261122/installed-edit.png).

All checks use isolated settings. The app was restarted through the existing
`freecad plus 0.1.0.lnk`, verifying its launcher, working directory, installed modules
and explicit isolated config/data paths; the restarted app remains open:
[shortcut check](evidence/extrude-visibility-20261122/shortcut.json).
Rollback backups and the active isolated shortcut profile remain in the development
runtime's validation/extrude-visibility-20261122 directory.

## Coordinate System History — November 22, 2026

The owner approved the [direct native preview](evidence/coordinate-history-20261122/approved.png)
and requested implementation in [chat](evidence/coordinate-history-20261122/approval.json).
History now contains Coordinate System → Origin, Axes → X/Y/Z Axis, and Planes →
XY/XZ/YZ Plane. All rows keep far-left eyes, including each individual datum.
Group eyes hide all visible members or show all hidden/mixed members, using a
mixed-state eye. Origin is the existing native App::Point at local (0,0,0).
New-component creation enables all seven native frame objects. Existing saved
visibility, native identities, geometry and file-level History remain intact.

The native build passed. Six changed Python modules/tests were installed into the
existing development payload with rollback backups and matching source/build/app
hashes: [manifest](evidence/coordinate-history-20261122/install-manifest.json).
Validation uses disposable profiles, never the owner profile. The existing desktop
shortcut still targets the development launcher and working directory.

The final native suite passed **63 tests**, covering History projection, real group
and individual clicks, mixed states, one-step Undo/Redo, external source ownership,
creation defaults, saved visibility, sketch placement/cancellation/drawing,
component hierarchy, native creation and existing feature workflows.
See [report](evidence/coordinate-history-20261122/coordinate_history_regression.txt).
Initial broader-suite failures exposed test assumptions: managed docks hide rather
than dispose on close, replacement fixtures must retain managed status, numeric
focus must settle before typing, and conversion fixtures require fresh destinations.
Those test setup issues were corrected without changing product behavior.

A separate installed process checked saved hidden groups, external source visibility,
and real group/individual clicks, and captured the shipped UI without code injection:
[checks](evidence/coordinate-history-20261122/coordinate_history_installed.json),
[shown](evidence/coordinate-history-20261122/installed-shown.png),
[planes hidden](evidence/coordinate-history-20261122/installed-planes-hidden.png),
[individual plane](evidence/coordinate-history-20261122/installed-one-plane.png).
Task-generated disposable files are removed after preserving evidence; installation
rollback copies remain in validation/coordinate-history-20261122/install-backup.

## Design toolbar layout — November 22, 2026

The owner approved the nine native Design-tab previews and explicitly requested
removing unnecessary right-hand space in those renders before implementation.
This was a preview correction, not a reported spacing defect in the installed app.
See [chat approval](evidence/toolbar-layout-20261122/approval.json) and the
[UI contract](ui-ux-specs/TOOLBARS_AND_BUTTONS.md#bordered-controls-and-separate-dropdown-columns--november-22-2026).
The finalized isolated candidate was captured again in both themes before delivery;
no Companion approval state was written on the owner's behalf.

`toolbars.py` now draws an outer icon border, reserves a distinct right arrow area,
and partitions buttons stably within existing logical subgroups. Standard Constraints
dropdowns occupy one column. One-pixel section dividers appear between groups.
The spacing correction removes forced 82-pixel large-caption widths, stops grid
columns stretching into spare label space, centers large icons over captions and
keeps internal separators narrow. Natural button widths are retained when the page
scrolls, preventing icon/arrow compression. Native actions, menus, Classic widgets,
selection semantics and feature tasks remain in their existing owners.

The [native build](evidence/toolbar-layout-20261122/native-build.log) passed; a final
FreeCADPlusScripts build copied the two Python files. Source/build/payload hashes
match in the [install manifest](evidence/toolbar-layout-20261122/install-manifest.json).
Only `toolbars.py` and `TestPlusToolbars.py` were installed into the current owner
payload. Rollback copies remain under its validation/toolbar-layout-20261122/
install-backup directory. The existing
[desktop shortcut](evidence/toolbar-layout-20261122/shortcut.json) still targets the
same development launcher and working directory; the owner profile was not used.

All **13 installed native regression cases passed** with zero failures/errors:
[report](evidence/toolbar-layout-20261122/toolbar_layout_regression.txt),
[result](evidence/toolbar-layout-20261122/toolbar_layout_regression.json).
Coverage includes all nine tabs in Light/Dark at 1300/1000 logical pixels, arrow
space, compact columns, Constraints grouping, complete captions at increased font
size, real mouse menu/main clicks, last choice across rebuild, disabled-main/enabled-
alternative behavior, theme backgrounds, dynamic/custom toolbars, Classic restore,
Spreadsheet widgets and BIM status ownership. Initial new assertions incorrectly
treated generic Qt style subcontrol/hit-test results as QToolButton's click routing;
the final check uses its reserved menu rectangle, with real clicks verified by the
existing interaction cases. The narrow-page check also caught actual split-button
compression, corrected by retaining natural button widths before installation.

The [final preview checks](evidence/toolbar-layout-20261122/spacing-preview-checks.json)
record all 18 tab/theme captures and zero mixed button-type columns. Geometry,
document behavior and unrelated feature workflows were not changed by this task.

Independent installed-app [restart verification](evidence/toolbar-layout-20261122/toolbar_persist_verify.json)
passed after a separate process saved the isolated profile. Saved Plus choices,
selection preferences and Classic visibility survived. A further fresh installed
process, without candidate-code injection, passed actual Circle/Ellipse menu and
main-icon clicks and captured all nine tabs in both themes:
[checks](evidence/toolbar-layout-20261122/installed.png.json).
All nine installed screenshot sheets are byte-identical to the final candidate
[comparison](evidence/toolbar-layout-20261122/installed-preview-comparison.json).
Direct installed captures:
[Home](evidence/toolbar-layout-20261122/installed-home.png),
[Modeling](evidence/toolbar-layout-20261122/installed-modeling.png),
[Sketch](evidence/toolbar-layout-20261122/installed-sketch.png),
[Surface](evidence/toolbar-layout-20261122/installed-surface.png),
[Assembly](evidence/toolbar-layout-20261122/installed-assembly.png),
[Mesh](evidence/toolbar-layout-20261122/installed-mesh.png),
[View](evidence/toolbar-layout-20261122/installed-view.png),
[Part](evidence/toolbar-layout-20261122/installed-part.png),
[All Tools](evidence/toolbar-layout-20261122/installed-all-tools.png).

## Extrude rendering and sketch visibility correction — November 22, 2026

The owner reported triangular side shading in a rectangle extrusion preview and
existing geometry disappearing on entering a subsequent sketch. Both reproduced
in an isolated native fixture. After reviewing the two direct screenshots, the
owner explicitly replied "Approve both corrections"; see
[approval](evidence/render-visibility-fix-20261122/approval.json) and the
[UI contract](ui-ux-specs/TASK_PANEL.md#extrude-rendering-and-sketch-visibility-correction--november-22-2026).

Extrude now declares solid face winding/culling and uses sorted-triangle transparency
for its preview. The diagonal rear-face artifacts are removed while geometry,
controls, colors, material opacity and tool-overlay behavior remain unchanged.

Native component sketch entry no longer automatically hides dependents or reveals
supports/external geometry. The failure was in the definition's rendered
LinkVisibility, despite unchanged feature Visibility flags and open History eyes.
Both new and existing component sketches now preserve those states. No saved
visibility-automation properties or preferences are rewritten. Ordinary documents
retain native automation; native camera/editor behavior and History eye changes
remain functional.

The [native build](evidence/render-visibility-fix-20261122/native-build.log) and
[final incremental build](evidence/render-visibility-fix-20261122/final-build.log)
succeeded. The focused 12 cases passed, followed by all **107 installed regression
checks**, zero failures/errors:
[report](evidence/render-visibility-fix-20261122/render_fix_regression.txt).
New coverage compares both saved and rendered visibility on features/containers,
new/existing sketches, hidden support/external geometry, external source/host
contexts, History changes, Undo and unchanged ordinary-document automation.

The [installed GUI check](evidence/render-visibility-fix-20261122/render_fix_visual.json)
verified the rectangle's unchanged volume/preview Undo and the prior visible sketch,
visible solid and hidden reference through native drawing. Inspected captures:
[corrected Extrude](evidence/render-visibility-fix-20261122/installed-extrude.png),
[preserved sketch visibility](evidence/render-visibility-fix-20261122/installed-sketch.png).
The [fresh-process check](evidence/render-visibility-fix-20261122/render_fix_reopen.json)
passed for re-entered sketch visibility, persisted IDs, local/external extrusion
geometry and dependents, History visibility and datum editing.

Three payload files were backed up and installed with verified hashes:
[manifest](evidence/render-visibility-fix-20261122/installation.json).
The existing desktop shortcut still targets this app; owner profile/documents and
the unrelated untracked `project.previewfirst.json` remain untouched. Restart the
app to load the updated native Sketcher library.

## Design interaction implementation — November 22, 2026

The owner approved all three direct previews together: automatic sketch planes
and History visibility, four Design task actions, and immediate numeric arrow
updates. These changes are implemented in the installed development app.

New Sketch temporarily reveals the edited component's XY/XZ/YZ planes. Automatic
changes restore on completion, Cancel, context change and document close without
creating objects, Undo records or a dirty document. Explicit History choices persist
and remain undoable. History eyes work during placement and native sketch drawing;
drawing changes join the existing sketch transaction without ending the editor.
Source-owned visibility and the original occurrence context are preserved.

With an editable component and no selection/operation, Design offers New Sketch,
Datum Plane, Datum Line and Datum Point. Line/Point use their native attachment
creation/editing tasks and belong directly to the component; no Body is introduced.
Their native editors now close cleanly after acceptance or cancellation in component
documents. Classic/native document watchers retain their existing behavior.

Typing numeric values still waits for field leave. Ordinary Qt spin editors,
shared Plane/Sketch/Extrude numeric controls and native QuantitySpinBox publish
explicit arrow steps immediately while focused. A later blur does not repeat the
same update. Automatic preview off remains manual; InputField expression handling
is unchanged.

The native rebuild succeeded. All **103 installed regression checks passed**:
[report](evidence/design-interactions-20261122/design_regression.txt),
[result](evidence/design-interactions-20261122/design_regression.json).
Coverage includes geometry/targets, sketch preselection/placement, native drawing,
local/external source ownership, datum create/edit/Cancel, visibility Undo/Redo,
document cleanup, typed-versus-stepped values and manual preview.
The [fresh-process check](evidence/design-interactions-20261122/design_reopen.json)
passed for extrusion identity/dependents, external geometry, saved History visibility
and component datum reopen/edit/Cancel.

The [installed UI exercise](evidence/design-interactions-20261122/design_visual.json)
verified the exact four idle links and selection guard, command-opened sketch planes,
real History clicks and focused numeric steps. Inspected screenshots show
[Design idle](evidence/design-interactions-20261122/installed-design-idle.png),
[automatic planes](evidence/design-interactions-20261122/installed-sketch-planes.png),
[History hiding](evidence/design-interactions-20261122/installed-sketch-history-hidden.png),
[typed value](evidence/design-interactions-20261122/installed-numeric-typing.png), and
[arrow-up preview](evidence/design-interactions-20261122/installed-numeric-arrow.png).
These are working installed functionality, separate from the approved simulations.

Eleven payload files were backed up, installed and hash-verified:
[manifest](evidence/design-interactions-20261122/installation.json).
The unchanged [desktop shortcut](evidence/design-interactions-20261122/shortcut.json)
points to this payload. The user's owner profile and documents were not used by the
isolated tests. Restart FreeCAD Plus to load the updated native libraries.
The unrelated untracked `project.previewfirst.json` is preserved and excluded.

## Numeric arrow-step preview — November 22, 2026

Historical preview record; subsequently approved and implemented above.

The owner refined numerical preview timing across Extrude and other features:
typing remains deferred until field leave, while spin-button Up/Down updates
immediately. The [native proposal](ui-ux-specs/TASK_PANEL.md#typed-values-versus-arrow-steps--november-22-2026)
demonstrates actual arrow clicks while editing Extrude. Prototype checks passed
for typed-versus-stepped values, focus retention, no duplicate blur, manual mode,
unchanged saved feature geometry and Undo. No production/payload changes.

Implementation after approval must address the shared Qt numeric filter,
DeferredNumber step notification, Extrude's focused-field exclusion, and native
QuantitySpinBox emission policy. InputField must preserve deferred typed values
and expression semantics. Verify other feature/task consumers and automatic-off
behavior. This refinement joins the two pending proposals below; approval has
not yet been received for the combined change.

## Design idle actions preview — November 22, 2026

Historical preview record; subsequently approved and implemented above.

The owner extended the pending sketch visibility work with four Design idle actions:
New Sketch, Datum Plane, Datum Line, Datum Point. The native
[proposal](ui-ux-specs/TASK_PANEL.md#design-idle-actions-proposal--november-22-2026)
replaces Start Part/New Body with those four links under Create Geometry while no
selection or operation is active. Stub activation, exact order, selection/task
guards and unchanged model/Undo passed in a disposable native fixture. Both this
preview and the previous sketch visibility preview await direct chat approval;
production source, installed payload and unrelated work remain unchanged.

## Sketch visibility preview — November 22, 2026

Historical preview record; subsequently approved and implemented above.

The owner requested automatically visible fundamental planes during New Sketch and
usable History visibility eyes while creating the sketch. Current History explicitly
blocks eye actions whenever a task is open. An isolated native
[proposal](ui-ux-specs/TASK_PANEL.md#sketch-planes-and-history-visibility-proposal--november-22-2026)
shows XY/XZ/YZ on entry and demonstrates hiding/showing a solid and a plane through
the existing left-margin eyes without closing placement or changing its support.
Native fixture checks passed, restoring visibility and preserving object inventory
and Undo. Direct screenshots await approval under the owner's preview-first rule.
No application source or installed payload was changed. Production transaction,
native drawing-phase visibility, external-source and lifecycle handling remain
implementation work after approval. The unrelated `project.previewfirst.json`
remains untracked and untouched.

## Extrude implementation — November 22, 2026

Owner authorization: “make the operation a radio button option stacked vertically,
new solid, add, subtract. then implement.” The approved archive-guided workflow
is implemented with that amendment. The archive supplied concepts only; no old
implementation was copied. See the [approved task contract](ui-ux-specs/TASK_PANEL.md#extrude-implementation--november-22-2026).

Plus Extrude now has one creation/edit task with preselection, sketch/curve/region
picking, explicit Add/Subtract targets, start offsets/references, length and
reference-based ends, one/symmetric/independent sides, direction, taper and
tool/result preview. Numerical fields recompute after focus leaves. Preview and
Cancel preserve model inventory, saved visibility and Undo. Accepted operations
retain native identity across edits, with native linked references and internal
Bodies supplied by feature operations. Classic and legacy native editors remain.

The [native rebuild](evidence/extrude-20261122/final-build.log) succeeded. All 90
installed Extrude, Plane/numeric, feature-centered modeling and Sketch-placement
checks [passed](evidence/extrude-20261122/extrude_check.txt). These include geometry,
holes, explicit targets, operation changes, rotated Body coordinates, native
pattern polarity, invalid-input atomicity, deferred/manual updates and document
cleanup. The earlier development run also [passed](evidence/extrude-20261122/build-check.txt).
Installed validation corrected a payload path (native modules belong in app/lib),
an exact-BRep snapshot cast, and test-window activation. The final harness keeps
docked tasks active without stealing focus from standalone numeric test windows;
no Plane/Sketch production changes were needed.

[Fresh-process checks](evidence/extrude-20261122/extrude_reopen.json) verified local
and external-source persistence, shared task prefill, stable feature IDs,
downstream native features and a plane attached to an Extrude face after dimensional
editing. Temporary evaluation IDs are excluded from published tool element names.
This verifies the covered edits, not universal topology migration.

The [installed GUI exercise](evidence/extrude-20261122/extrude_visual.json) verified
real viewport region clicks, target/face picks, read-only preview, native command
dispatch, creation, shared editing and identity through Undo/Redo. Inspected
captures: [New Solid](evidence/extrude-20261122/installed-new-solid.png),
[Add to face](evidence/extrude-20261122/installed-add-face.png),
[Subtract tool](evidence/extrude-20261122/installed-subtract-tool.png),
[Subtract result](evidence/extrude-20261122/installed-subtract-result.png), and
[editing](evidence/extrude-20261122/installed-edit.png).

Eight payload files were backed up and installed with matching hashes:
[manifest](evidence/extrude-20261122/installation.json). The unchanged
[desktop shortcut](evidence/extrude-20261122/shortcut.json) launches this payload.
The final rebuild refreshed Python files and rebuilt the unchanged native semantics
after restoring source line endings; its native payload was checked again by the
fresh-process and GUI exercises. Tests used disposable documents/profiles, leaving
owner documents and settings untouched.

Scope remains closed planar profiles producing one valid solid, and native current
Body results as targets. Start references must parallel the profile; taper needs
Length; whole-shape limits resolve the first intersected forward boundary subject
to native face coverage. Cross-body rerouting after downstream operations is
rejected. Arbitrary imported targets and legacy operation migration remain separate.

## Archive-guided Extrude review and preview — November 21, 2026

Reviewed the archived Extrude task, extent/profile collectors, solver adapter and
tests; [findings](ARCHIVE_REFERENCE.md#extrude-workflow-review--november-21-2026).
A fresh [native prototype](ui-ux-specs/TASK_PANEL.md#archive-guided-extrude-proposal--november-21-2026)
extends the earlier length-only proposal with start/end conditions, independent
sides, conditional reference picking, advanced direction/taper and tool/result
preview modes. Archived code was not ported or executed. Representative fixture
checks passed with unchanged object inventory/Undo and restored visibility.
General geometry, region picking, persistence and shared operation editing were
not implemented by this prototype. The owner subsequently approved implementation
with vertically stacked operation radios; see the November 22 implementation above.

## Sketch offset and orange axes implementation — November 21, 2026

The owner approved the [direct preview](ui-ux-specs/TASK_PANEL.md#sketch-offset-and-local-axes-proposal--november-21-2026).
New Sketch and placement editing now share saved Offset/Reverse offset controls.
Signed offset follows the support's unflipped normal; Flip normal preserves position.
Native drawing handoff remains intact. Older managed sketches use zero offset
without property migration on open/Cancel. The shared Plane/Sketch preview uses
the approved orange, thicker, longer local axes and larger bold labels, leaving
fundamental/global axes unchanged. Numeric preview still commits only on focus leave.

All 61 affected plane/numeric, feature-centered modeling and Sketch-placement
checks passed in both the [development build](evidence/sketch-offset-20261121/build-check.txt)
and [installed app](evidence/sketch-offset-20261121/sketch_offset_check.txt).
This Python-only change required no C++ rebuild. Tests cover signed offsets,
point-origin overrides, normal flips, rotated support/component transforms,
internal Body transfer, native OK/drawing, shared editing, old-property compatibility,
Cancel, Undo/Redo and nonfinite-input rejection before mutation.

[Fresh-process reopen checks](evidence/sketch-offset-20261121/sketch_offset_reopen.json)
verified saved offsets, downstream extrusion updates and identity, and populated
edit tasks in local and external source files. The [installed GUI exercise](evidence/sketch-offset-20261121/sketch_offset_visual.json)
verified deferred updates, automatic-off, Reverse offset, real creation/drawing,
shared editing/Undo, and the common local-axis style in both tasks. Inspected
[Sketch](evidence/sketch-offset-20261121/installed-sketch.png),
[editing](evidence/sketch-offset-20261121/installed-sketch.png.edit.png) and
[Plane](evidence/sketch-offset-20261121/installed-sketch.png.plane.png) captures match
the approved appearance; [coincident axes](evidence/sketch-offset-20261121/installed-sketch.png.axes.png)
were also captured.

Four payload files were backed up and installed with verified source hashes:
[manifest](evidence/sketch-offset-20261121/installation.json). The existing
[desktop shortcut](evidence/sketch-offset-20261121/shortcut.json) still targets the
development payload with its original working directory. Owner documents/profile
were untouched; checks used isolated profiles and disposable documents.

## Sketch offset and orange axes preview — November 21, 2026

The owner reported missing Sketch offset and overlapping local/fundamental axes.
An isolated [native proposal](ui-ux-specs/TASK_PANEL.md#sketch-offset-and-local-axes-proposal--november-21-2026)
adds Offset/Reverse offset and a thicker orange local indicator with larger bold
labels and slightly longer arms. Numeric updates remain focus-leave; Flip normal
does not move the offset plane. Prototype checks passed without model/Undo changes.
The owner subsequently approved this proposal; implementation and installed
acceptance are recorded above. The isolated candidate remains historical preview evidence.

## Plane guidance implementation — November 21, 2026

Owner approval: “implement the concepts, do not copy over the code.” The current
plane task/solver now implement next-pick guidance, readable numbered references,
persistent amber point/line highlights, repeat-pick toggling, Delete removal and
independent Reverse axis. This is fresh implementation in current modules, not
copied archived code. Creation and editing use the same task. Axis reversal is
saved, preserves origin/normal/offset/display footprint, and follows native
Undo/Redo. Older planes default to false and are not modified on open or Cancel.
The approved layout and numeric focus-leave rule remain; Sketch UI opts out of
the plane-specific controls. See [UI approval](ui-ux-specs/TASK_PANEL.md#archive-guided-plane-proposal--november-21-2026)
and [architecture](ARCHITECTURE.md#component-construction-planes-and-numeric-commits--november-21-2026).

All 57 plane/numeric, feature-centered modeling and Sketch-placement checks passed
in both the [development build](evidence/plane-guidance-20261121/build-check.txt)
and [installed app](evidence/plane-guidance-20261121/plane_guidance_check.txt).
The source change is Python-only; no C++ rebuild was required. Checks cover
partial/invalid geometry, preselection and original occurrence paths, repeated
picks/Delete, origin defaults, bounded highlights for infinite datum lines,
cleanup, shared editing, old-plane compatibility, Cancel and Undo/Redo.
The validation harness initially raced a test's expected error-dialog handler;
removing its redundant modal watchdog resolved that harness failure. Final full
runs passed without it; the runner retained its finite process timeout.

A [fresh installed process](evidence/plane-guidance-20261121/plane_guidance_reopen.json)
reopened saved reversal, verified shared edit prefill, changed reversal and checked
downstream managed sketches, and recomputed external source-owned planes.
The [installed GUI exercise](evidence/plane-guidance-20261121/plane_guidance_visual.json)
checked staging without model changes, real creation/edit acceptance and identity
through Undo/Redo. Inspected captures match the approved layout:
[next-pick guidance](evidence/plane-guidance-20261121/installed-plane.png),
[reversed frame](evidence/plane-guidance-20261121/installed-plane.png.frame.png) and
[editing](evidence/plane-guidance-20261121/installed-plane.png.edit.png).

Four payload files were backed up and installed with matching source hashes;
[installation manifest](evidence/plane-guidance-20261121/installation.json).
The existing [desktop shortcut](evidence/plane-guidance-20261121/shortcut.json)
still launches this payload with its original working directory. Owner documents
and profile were untouched; validation used disposable documents and profiles.
Temporary origin-plane visibility and broader planar-curve support remain separate
recommendations; the earlier Extrude preview remains pending approval.

## Archived plane workflow review — November 21, 2026

Reviewed the preserved fork's plane solver, task, reference collector and tests.
The [findings](ARCHIVE_REFERENCE.md#plane-workflow-review--november-21-2026)
separate useful interactions from obsolete UI and conflicting origin/offset rules.
An isolated [native proposal](ui-ux-specs/TASK_PANEL.md#archive-guided-plane-proposal--november-21-2026)
shows next-pick guidance, numbered persistent references, reference toggling/Delete
and independent axis reversal. Prototype checks passed, including focus-leave
numeric updates and unchanged model inventory/Undo count. The owner subsequently
approved fresh implementation, recorded above. The earlier Extrude
proposal remains pending too. Detailed archived Sketch/Extrude review is not yet done.

## Extrude task preview — November 21, 2026

The owner requested a preview of a unified task with New Solid/Add/Subtract and
target selection. An isolated native candidate matches the existing section style
and shows profile preselection, explicit target picking, length/sides/direction
and deferred numeric preview controls. New Solid, Add, Subtract and missing-target
renders are recorded in the [owning UI proposal](ui-ux-specs/TASK_PANEL.md#extrude-task-proposal--november-21-2026).
Prototype interaction checks passed with unchanged model inventory and Undo count.
Only presentation simulation and review documentation are complete; approval,
production task integration and editing/persistence work remain pending. The
installed native Pad/Pocket workflows and feature-centered backend are unchanged.

## New Sketch placement implementation — November 21, 2026

The approved task is implemented and installed in the development payload used by
`freecad plus 0.1.0.lnk`. Both New Sketch commands populate preselected plane/face
references. A plane supplies its origin and orientation; a planar face uses the
projected part-local origin and X. Overrides and Flip normal persist, and clearing
an override restores automatic defaults. OK enters native sketch drawing without
creating a Body. Reorient/Attach Sketch and attachment editing reopen the same
placement task with saved inputs; ordinary sketch drawing remains native.
The [owning task specification](ui-ux-specs/TASK_PANEL.md#new-sketch-placement-workflow--november-21-2026)
records the approved exact preview. The [architecture](ARCHITECTURE.md#associative-native-sketch-placement--november-21-2026)
records persistence and compatibility; existing sketches are not implicitly migrated.

**Build and native acceptance:** Sketcher, SketcherGui, PartGui and PartDesignGui
built successfully. All 11 focused checks passed in both the build and installed
app: real OK-button handoff, saved editing, Cancel, identity-preserving Undo/Redo,
native Placement-property entry, preselection, plane/face defaults, projected-axis rejection/recovery,
point/two-point picking, external source ownership and transformed target Body
placement. [Installed results](evidence/sketch-20261121/sketch_check.txt).
All 39 affected New Plane/numeric and feature-centered Sketch/Extrude/Add/Subtract
regressions passed in the build. [Regression results](evidence/sketch-20261121/sketch_regression.txt).

**Persistence and visuals:** independent installed-app processes reopened local
and external component files, changed support geometry, verified downstream
extrusion placement and preserved identities, and reopened saved placement tasks.
[Reopen evidence](evidence/sketch-20261121/sketch_reopen.json).
The installed [face defaults](evidence/sketch-20261121/installed-face.png),
[plane defaults](evidence/sketch-20261121/installed-plane.png) and
[placement editing](evidence/sketch-20261121/installed-edit.png) were captured; face
and edit renders were inspected against the approved form. The GUI exercise also
created a real sketch, entered drawing and reopened its placement task.
[GUI evidence](evidence/sketch-20261121/sketch_visual.json).

**Delivery:** eleven changed payload files were backed up and installed with matching
source/build hashes. [Manifest](evidence/sketch-20261121/installation.json).
The existing desktop shortcut still targets `Launch FreeCAD Plus.bat` in the
external FreeCAD-Plus build root, which launches `app/bin/FreeCAD.exe`. Owner
documents and profile were untouched; validation used isolated profiles.

## Shared creation and editing tasks — November 21, 2026

The owner requires editing every feature/operation to reopen its creation workflow
in the task panel. The [shared task contract](ui-ux-specs/TASK_PANEL.md#shared-task-patterns)
and development guidelines now make this a standing implementation and acceptance rule.
Existing plane routes already share `PlaneTask`; no production/UI patch was needed.
A focused installed-app regression exercised History Edit and the native-tree
double-click handler with saved plane references, origin point, Y direction, offset
and flipped normal. Both restored all settings in the same task class. Cancel
preserved object inventory and Undo count; acceptance updated the original object
without changing identity, and Undo/Redo restored/reapplied its offset.
[Result](evidence/plane-20261121/plane_edit_check.txt).
The updated test module was copied to the installed payload. Other feature editors
have not all been individually audited by this check.

## New Plane implementation — November 21, 2026

The owner approved the simplified combined section and explicitly requested
implementation. The [task specification](ui-ux-specs/TASK_PANEL.md#new-plane-workflow-revision--november-21-2026)
owns approval, screenshots and exact UI scope. The existing `PartDesign_Plane`
command now opens the approved right-hand task for component documents. The
component owns an associative plane directly; no Body is required or created.
Real geometry selection, origin/axis assignment, normal flip, Cancel, source-owned
Undo/Redo, History editing and persistence are implemented. The separately requested
History-plane-to-New-Sketch entry workflow is now covered by the sketch task above.

**Native acceptance:** final installed `TestComponentPlanes` ran 15 checks with
zero failures/errors. Coverage includes native command entry, actual point/edge
selection, face/three-point/line-based construction, rotated Body/definition
references, external occurrence/source ownership, attached sketch recompute,
degenerate/cyclic rejection, Cancel, Undo/Redo and document-close cleanup.
Shared integer, decimal, unit-aware spin box and InputField checks verify zero
value notifications while typing and one on focus leave; a Move preview check
verifies no redraw while typing. New Plane's automatic-update-off behavior also
passed. [Focused results](evidence/plane-20261121/plane_check.txt).

**Regression limits:** the affected Sketch/Extrude/Add/Subtract and Move/Rotate
run completed 48 tests: 46 passed, two dock-close lifecycle assertions failed.
Both failures were reproduced independently against the unchanged installed
baseline before installation. They concern closing the managed component dock,
not numeric editing or plane creation, and remain unresolved outside this scope.
[Regression results](evidence/plane-20261121/plane_regression.txt),
[baseline comparison](evidence/plane-20261121/plane_baseline.txt).
The final two focused additions test rotated universal-origin projection and task
cleanup and passed in the installed 15-test run; the broader suite predates them.

**Persistence/GUI:** independent installed-app processes reopened domestic and
external saved files, changed a plane offset, and verified downstream sketch/source
recompute. [Reopen evidence](evidence/plane-20261121/plane_reopen.json).
The installed command's [task](evidence/plane-20261121/implemented-task.png),
[normal flip](evidence/plane-20261121/implemented-flip.png) and
[created History plane](evidence/plane-20261121/created-plane.png) were inspected.
The camera harness reports only a known Pivy deprecation warning.

**Installation:** built native GUI/PartDesign modules and Python modules/tests were
installed into the existing `_temp builds/FreeCAD-Plus/app` payload with backups.
[SHA-256 manifest](evidence/plane-20261121/installation.json) records all 11 files.
The existing `freecad plus 0.1.0.lnk` still points through the existing launcher to
that executable and owner profile; no shortcut or owner settings were rewritten.
This certifies the tested shared editor families and affected workflows, not every
third-party custom numeric editor or every native dialog.

## Grouped History and left-margin visibility — November 21, 2026

**Authority/implementation:** the owner approved the direct preview and explicitly
requested implementation. The
[component specification](ui-ux-specs/COMPONENT_PANEL.md#history-and-legacy-files)
records the exact approval, screenshot, session and fingerprint. Component Edit
from Models or Part Tree now switches to History. An expandable native Origin
groups X/Y/Z axes and XY/XZ/YZ planes ahead of sketches/features. Every part History
row has an open/crossed eye in a fixed far-left column, independent of nesting,
expansion or dock width. The name/icon column retains selection and native editing.
No document objects/schema changes or backend Body rows were added. The native
origin's additional point object is not a separate row in the approved grouping.

Eye/Space actions use effective internal ownership visibility and source-owned
transactions. Showing a child reveals necessary native Origin/Body containers;
hiding retains native child flags. Context/occurrence identity, pending-operation
and task/editor guards run before mutation. Eyes do not change selection or open
editors. Existing file History checkboxes and viewport coordinate graphics remain
unchanged. Native cross-file Undo forwarding markers remain available in the
active assembly, while the visibility change belongs to its defining file.

**Validation:** 40 native tests passed in the retained build (58.137 s) and
installed app (58.135 s), zero failures/errors/skips. Five new History cases cover
empty parts, grouping, fixed-column alignment through resize/collapse, real mouse
and keyboard visibility, selection/geometry preservation, hidden parent containers,
Undo/Redo, stale occurrence/pending/task guards and external ownership/save.
Six existing panel tests and the prior 29 modeling/command compatibility cases
also passed. Updated expectations account for the approved frame rows, native
Origin's extra point object, nonempty pending transactions and native Undo
forwarding; implementation behavior was checked directly rather than treating
those initial assertion mismatches as acceptance. Logs:
[build](evidence/history-20261121/build-tests.txt) and
[installed](evidence/history-20261121/installed-tests.txt).

An independent installed process reopened the saved assembly/source pair and
verified source identities, persisted axis/Origin visibility, grouped rows and
eye state. It exited 0 with empty stderr. The native installed UI was rendered
with real eye clicks and inspected against the approved screenshot. The
[installed screenshot](evidence/history-20261121/installed.png) and
[acceptance artifact](evidence/history-20261121/acceptance.json) record runtime
provenance, checks and source/build/app hashes. Suite diagnostics are unchanged
deliberate negative modeling/editor cases, recorded in acceptance.

**Build/delivery:** FreeCADPlusScripts synchronized successfully. Updated panel
and test modules are installed in `__Apps/_temp builds/FreeCAD-Plus/app`; this
increment needs no C++ rebuild. The launcher/desktop shortcut are unchanged.
The owner session/documents/settings were preserved; restart loads the updated
Python panel. Task-generated validation files were removed after retaining
durable evidence. Unrelated `project.previewfirst.json` stays excluded.

## Feature-centered Add/Subtract targets — November 21, 2026

**Implementation:** existing Pad/Pocket commands route standalone component
sketches to owned current PartDesign results. Sketch-only Pad remains New Solid;
sketch plus result selects Add. Pocket uses the explicit target or the sole
eligible result. Ambiguity, stale results, foreign ownership and ineligible
occurrences are rejected before mutation. Target and edit context survive the
native profile picker and are rechecked before starting the task. The active Body
does not choose the target. No labels, controls, forms, toolbar or dock layouts
were changed. The [architecture](ARCHITECTURE.md#feature-centered-addsubtract-targets--november-21-2026)
owns API semantics and scope, including the current single-solid PartDesign target
boundary and remaining consumed-profile/imported-target work.

Native Pad/Pocket tasks own the source-file transaction. Free sketch placement is
preserved when entering a transformed target Body, attachment support remains
native, and result appearance follows the target. Cancel restores original
profile and target visibility, including initially hidden objects, without the
legacy show-defaults overriding rollback. Native reference collectors receive the
actual target Body while editing. Existing Body-owned chains retain compatibility.

**Validation:** 29 native tests passed in both the retained build (41.679 s) and
installed app (41.828 s), with zero failures/errors/skips. Eleven target cases
cover Add/Subtract geometry, several independent results, active-Body independence,
transformed and attached profiles, picker retention/context changes, ownership
and original-occurrence guards, hidden-state Cancel, source-owned external edits,
Undo/Redo and saves. The preceding 18 backend/command/compatibility cases also
passed. See [build results](evidence/feature-centered-targets-20261121/build-tests.txt)
and [installed results](evidence/feature-centered-targets-20261121/installed-tests.txt).
Initial test assertions were corrected for floating-point recompute noise and
the existing Reference/Excluded diagnostic; the final runs above passed.

Separate build and installed processes reopened the saved domestic/external
models, checked identities, Profile/BaseFeature/Tip relationships, and recomputed
geometry after changing lengths. Both exited 0; the final installed reopen had
empty stderr. Expected suite diagnostics are the deliberately disconnected Add,
two open wires, an excluded-geometry refusal and the existing external-editor
guard called without its required context. The
[acceptance artifact](evidence/feature-centered-targets-20261121/acceptance.json)
records results, diagnostics and source/build/app hashes.

**Build/delivery:** the native build succeeded; the updated PartDesignGui and
Python modules are installed in `__Apps/_temp builds/FreeCAD-Plus/app`. The desktop
shortcut still targets the retained launcher with its original working directory.
`PartDesignGui.before-feature-targets-20261121.pyd` and earlier native backups are
retained for the owner's open session. No owner document/settings were changed.
Restart is required to load this native update. Temporary validation output was
removed after preserving evidence. Unrelated `project.previewfirst.json` remains
excluded from the commit. Routine publication targets the configured origin fork.

## Feature-centered command integration — November 21, 2026

**Implementation:** the existing ribbon New Sketch (`Sketcher_NewSketch`) and
new-solid Extrude (`PartDesign_Pad`) commands now reach the feature-centered backend
in component documents. Native orientation/attachment choices, profile picking,
Sketcher editing and Pad parameters remain unchanged. The command transaction
contains the provisional Body, original-profile ownership move and feature, so
native Cancel/Undo removes the Body and restores the sketch. Preselected curves,
initial sketch visibility and external defining-file ownership are preserved.
The native picker gained an internal component-profile route without its prior
Body prerequisite. Cancellation uses weak Body references to avoid accessing a
Body removed by rollback. External Sketcher selection restoration now names the
edit parent's source document instead of its hosting assembly view.

The [architecture](ARCHITECTURE.md#feature-centered-command-integration--november-21-2026)
owns the routing and compatibility boundary. No labels, icons, dialogs/forms,
field lists, toolbar layout or dock layout were changed. Existing Body-owned Pad
chains, Pocket and the separate PartDesign New Sketch workflow remain native
compatibility paths. Add/Subtract result targeting, source-profile reuse, deletion
cleanup and removal of idle New Body prompts remain separate work requiring a
preview before any UI changes.

**Validation:** all 18 native tests passed in both the retained build (27.975 s)
and installed app (27.955 s), with zero failures/errors/skips. The six new command
cases exercise actual orientation accept/cancel, attached sketches, native editor
completion, multiple-profile picker accept/cancel, preselected curves, invalid
task OK followed by Cancel, visible/hidden profile rollback, one-step Undo/Redo
and external source-file operations/reselection. Six backend cases and six native
compatibility/input/editor cases also passed. The earlier external `Object not
found` selection diagnostic is resolved. Remaining diagnostics are deliberate
negative cases: two open-wire failures, excluded-geometry refusal and an existing
external-editor guard test that intentionally calls setEdit without its required
context. Logs are retained with the
[build results](evidence/feature-centered-commands-20261121/build-tests.txt) and
[installed results](evidence/feature-centered-commands-20261121/installed-tests.txt).

An independent process using the final installed app reopened backend-created and
native-command-created domestic/external files, checked persistent identities,
Profile/Tip ownership and recomputed geometry after changing feature lengths. It
exited 0 with empty stderr. See the
[acceptance artifact](evidence/feature-centered-commands-20261121/acceptance.json).

**Build/delivery:** SketcherGui, PartDesignGui and FreeCADPlusScripts built
successfully using the retained current-machine compiler/build configuration.
The installed native modules match the build hashes; Python source/build/app copies
match as recorded in acceptance. The owner payload remains under
`__Apps/_temp builds/FreeCAD-Plus/app`. Its launcher/desktop shortcut are unchanged.
Previous native binaries are retained as `*.before-feature-commands-20261121.pyd`
because the owner session may still have them loaded. Open documents/settings
were preserved; restart is required to load the new native commands. Temporary
validation profiles were removed after retaining durable evidence. Unrelated
`project.previewfirst.json` remains excluded from the commit.

## Feature-centered modeling foundation — November 21, 2026

**Authority/scope:** the owner named original FreeCAD's method body-centered
modeling and FreeCAD Plus's method feature-centered modeling, authorized continued
backend work and required previews before any UI changes. This increment changes
no UI source or command routing. No UI preview was necessary for the backend API.

**Implementation:** `modeling.new_sketch` creates a standalone component-owned
Sketcher sketch. `modeling.extrude_new_solid` creates its native Body and Pad in one
source-owned transaction, moving the original sketch into the native profile scope.
The result must be one valid solid. Failure and Undo restore the prior sketch and
remove generated objects; Redo, constraints and native downstream recompute work.
The [architecture](ARCHITECTURE.md#feature-centered-modeling-foundation--november-21-2026)
owns the API contract and remaining integration boundaries.

**Native validation:** eight tests passed against the installed app (4.282 seconds,
zero failures/errors/skips): six new feature-centered cases and two existing
component History/native Pad-Pocket regressions. Coverage includes body-free
sketch creation/Undo, atomic extrusion/Undo/Redo, stable sketch identity/placement,
constraint-driven recompute, independent solids, wrong component/File Edit,
pending caller transaction preservation, invalid lengths/open-profile rollback,
and external unused-definition source ownership/Undo. The deliberately open wire
produced the expected native `Pad: Wire is not closed.` diagnostic; no unexpected
errors or profile-scope warnings occurred. An independent process reopened sketch-only,
extruded and external-component files, verified identities/Profile/Tip, and changed
parameters to validate downstream geometry. It exited 0 with empty stderr.
Durable results: [acceptance](evidence/feature-centered-20261121/acceptance.json)
and [native test log](evidence/feature-centered-20261121/tests.txt).

**Build/delivery:** CMake regeneration and FreeCADPlusScripts passed in the retained
`__Apps/_temp builds/FreeCAD-Plus/build` tree. New backend/test modules and test
registration are installed in the existing app payload, with matching source/build/app
hashes recorded in the acceptance artifact. The owner's open session and documents
were preserved. The ordinary New Sketch/Extrude commands still use the existing
body-centered path; no end-user workflow switch or completed conversion is claimed.
Next work is command transaction integration, followed by feature-result targeting
and deletion/reuse lifecycle. Unrelated `project.previewfirst.json` remains excluded.

## Right-hand Tasks dock — November 21, 2026

**Implementation:** the approved Tasks dock starts on the right at 320 logical
pixels, beside the viewport. `ui_modes` removes only Tasks from native overlay
membership, preserving other members and their corresponding size entries, then
waits for the native asynchronous reload before docking. A persisted
`FreeCADPlus/Workspace/TasksDockedRight` marker makes this a one-time default for
new and existing profiles. Later mode/workbench changes and restarts preserve the
user's location, size, floating state and visibility. Task contents, native
commands and document ownership are unchanged. The
[task specification](ui-ux-specs/TASK_PANEL.md#right-hand-tasks-dock--november-21-2026)
owns the approval evidence.

**Validation:** two isolated installed-app profiles passed four native tests each:
right-hand startup, subsequent custom layouts, all mixed UI modes/backend
preservation, and real Pad/Pocket operations with presentation changes and Undo/Redo.
One profile started fresh; the other had explicit `Report view,Tasks,` overlay
membership. Migration preserved `Report view,`. Each profile passed two separate
process restarts: the default remained right/docked at width 320; a later hidden,
floating Tasks panel retained its 380-by-460 size. All six processes exited 0,
without failures, errors, skips or stderr. Results are retained in
[acceptance.json](ui-ux-specs/evidence/tasks-dock-20261121/acceptance.json).
Inspected installed native captures while
[idle](ui-ux-specs/evidence/tasks-dock-20261121/native-idle.png) and during
[Pad](ui-ux-specs/evidence/tasks-dock-20261121/native-task.png) match the approved
layout. Captures use QScreen to include the actual OpenGL viewport. The native
New Body idle prompt remains; the component-first workflow is a separate milestone.

**Build/delivery:** FreeCADPlusScripts completed successfully. Source, build and
installed `ui_modes.py` match SHA-256
`2799dce71e2b1e98e32ea7f5f49c442fe78e69bd62a34ebdce8b50c5b945d312`.
The current machine's retained build/payload is under
`__Apps/_temp builds/FreeCAD-Plus`, superseding the old GAMING-PC paths for this run.
The existing desktop shortcut still targets that payload's launcher and working
directory. The owner's running app/documents were preserved; restart is required
to load the updated script. Unrelated `project.previewfirst.json` remains excluded.


## Ribbon theme background — November 21, 2026

**Implementation:** the Plus ribbon scroll viewport and each newly installed
content page no longer fill with the underlying Qt palette. The existing themed
toolbar paints their background. No fixed colors, theme-specific branches,
command/state changes, geometry changes or UI layout changes were introduced.
Production UI code matches the approved candidate, with repository line endings
preserved. The [toolbar specification](ui-ux-specs/TOOLBARS_AND_BUTTONS.md#ribbon-theme-background--november-21-2026)
owns the approval and preview evidence.

**Validation:** the new pixel-based native regression first reproduced the bug
against the old installed module: content `#3c3c3c` versus Light toolbar `#f0f0f0`.
After the fix, all six focused cases passed in the installed app (30.100 seconds,
zero failures/errors/skips): existing/rebuilt ribbon pages during Light/Dark/Light
switching, Classic restoration and independent preferences, modes/tabs/idle,
narrow-window captions, native arc split/last-used behavior, and Spreadsheet
native color controls. The test compares actual rendered backgrounds and confirms
Light differs from Dark and returns to the original Light color. Inspected native
[Light](ui-ux-specs/evidence/ribbon-theme-20261121/native-light.png) and
[Dark](ui-ux-specs/evidence/ribbon-theme-20261121/native-dark.png) widget captures
confirm the corrected content background; viewport rendering is outside this task.
The isolated app exited 0 with empty stderr. Owner settings/documents were untouched.

**Build/delivery:** FreeCADPlusScripts copied both changed Python files successfully;
no C++ rebuild was required. The source, retained build and installed toolbar module
match byte-for-byte (SHA-256
`eda49c1bd46c1f45d96714ef4fd66d45dcbfc0bfb63142f76192a54aabfffe5e`).
The app remains at `__Apps/_temp builds/FreeCAD-Plus/app`; its existing launcher and
shortcut were not changed. The already-running owner session needs a restart to
load the module. Unrelated `project.previewfirst.json` remains untracked/excluded.

## Unified startup component card — November 20, 2026

**Implementation:** the Start page now offers New Component in place of Parametric
Body and Assembly. It runs the existing Std_New component-document initializer,
then opens Design with the initial component active. It adds neither a Body nor a
separate assembly object. Remaining startup actions, settings, native workbench
availability, document schema and geometry services are unchanged. The approved
workflow and isolated Qt preview are recorded in
[Model View Window](ui-ux-specs/MODEL_VIEW_WINDOW.md#startup-and-workspace-stability).

**Build and runtime:** targeted StartGui compilation/linking passed in the current
machine's retained `__Apps/_temp builds/FreeCAD-Plus/build` tree (the older
GAMING-PC paths elsewhere in these instructions do not describe this machine).
All four TestNativeComponentCreation cases passed against the build and the
updated app, with no failures, errors or skips. The new case clicks the actual
native card in both model-panel presentations, verifies the five card labels and
icon, one definition/instance, active component, no eager Body, Design workbench,
and preservation of a pre-existing document. Existing native creation, Undo/Redo,
external ownership and legacy checks also passed. Separate fresh-process checks
passed against both payloads: saved own geometry and a child component survive
reopen, and existing native creation fixture identities remain unchanged.

**Visual and delivery:** inspected the
[native startup-card capture](ui-ux-specs/evidence/startup-component-20261120/native.png)
against the approved mockup. Labels, icon and ordering match; the native capture
uses the app's dark theme and display scaling. This is a Qt widget capture of the
card region, not a viewport geometry/framebuffer claim. The installed
`app/lib/StartGui.pyd` matches the compiled module byte-for-byte (SHA-256
`ed985575ce82dbb9d13c02cdc7f1303a4b63e6e21f676b0d08b9d861a60f4eaf`).
The installed-app tests and independent reopen exited successfully with empty
stderr. The desktop `freecad plus 0.1.0.lnk` still targets the existing launch batch
file and its working directory, whose app executable exists. No shortcut changed.
The owner's running process was preserved; it needs a restart to load the update.
Its loaded previous module remains under `StartGui.previous-20261120.pyd` for
safe rollback. Unrelated `project.previewfirst.json` remains untracked and excluded.
This updates the local development app; it is not a release or deployment.

## Authorized objective and stopping boundary

The owner continued Plus toolbar work after complete Classic coverage. TB.2a,
TB.2a1, TB.2a2, TB.2b, TB.2c1 and TB.2c2a through TB.2c2k below are implemented
and validated in the development payload.
All nineteen Classic workbenches plus None remain included. TB.2 as a whole is not
complete: persistence for other operations, Layers and Plus-only workflows need
their own implementation, while unconfirmed precise tab placements remain review material.
Do not repeat completed checks unless new changes justify them. Group 1 remains
incomplete and is not activated by this toolbar continuation.

## TB.2a2 Split-button availability — October 12, 2026

**Implementation/build:** Plus-only combined command groups keep their menu arrow
usable when the remembered action is unavailable but another visible choice is
enabled. Native QAction availability is unchanged; an unavailable icon does not
execute, available menu choices execute once, and an available default executes
immediately. All-unavailable groups disable. The remembered command survives state
changes and tab rebuilds. A small QToolButton subclass updates aggregate enablement
from native action events/signals without polling, page rebuilding, proxy actions
or custom painting. Native Classic split groups remain unchanged. FreeCADPlusScripts
synchronized into the retained development tree; no C++ rebuild was needed.

**Native acceptance:** the new native Python-command fixture reproduced the blocked
arrow before the fix (3.061 seconds in unittest, 8.218 with setup). Its first fixed
run exposed a stale QAction reference in the test's popup callback and was stopped
using the uniquely identified isolated process's executable/start time. Callback
cleanup now hides the menu in finally and reports errors. A second fixture failure
at the post-rebuild identity assertion (5.152/10.313 seconds) confirmed that retired
wrappers must not be compared; the test reads current menu/native actions and checks
stable command data after rebuilding. No native action lifetime implementation changed.

The final focused case passed (10.314/15.484 seconds), covering three alternating
availability changes, all-disabled states, unavailable-icon clicks, actual menu and
icon dispatch counts, native enabled states, icons, preference memory and tab
rebuilds. The inspected Qt captures show the remembered icon/arrow and native menu
with Choice A disabled and Choice B enabled. Eleven affected regressions passed
(66.443/71.531 seconds): arc split/default memory, Plus group memory, captions,
Classic restoration, native widgets/Spreadsheet colors, added/custom toolbars,
BIM status ownership, mode/idle behavior and duplicate workbench labels. These are
12 distinct cases with no final failures, errors, skips or timeouts; the suite now
has 64 cases. Final focused/regression stderr is empty and processes exited 0.
Unrelated geometry-operation cases were not rerun.

**Preservation/restart:** all nineteen Classic workbenches plus None passed the
native inventory audit: 240 toolbar groups and 1169 per-workbench command entries,
with no unavailable Classic-command placeholders and preserved native ownership/
restoration (58.110 seconds). Audit stderr contains only the known missing external
OpenSCAD executable notice. Separate prepare/restart passed (5.266/0.985 seconds),
with empty stderr and exit 0, preserving saved dropdown/selection preferences and
independent Classic toolbar visibility. All 51 Plus Python files parse and match
the payload byte-for-byte. Edited files preserve CRLF; whitespace checks pass.
Both shortcut targets and working directories were reread and remain unchanged;
the development and archived reference executables exist.

**Delivery/limits:** this is a local development increment, not publication or an
owner-ready package. Classic source, workbench/toolbar definitions, submodule pins
and licensing are unchanged. Owned validation/plus_split_availability output was
removed after recording evidence. Layers, the contextual palette and other Plus
operation integrations remain unfinished.

## TB.2a1 Workbench mode identity — October 12, 2026

**Implementation/build:** Plus routes modes by their native registered workbench
identity instead of display text. An added workbench named Design no longer gets
Design tabs/selection policy, and duplicate labels cannot select another mode's
row. Label changes refresh without changing the route. Existing native identifiers,
labels, actions, toolbar definitions and saved preferences are unchanged. Only the
Plus Python adapter changed; FreeCADPlusScripts synchronized successfully into the
retained development tree. No C++ rebuild was needed.

**Native acceptance:** the new regression first reproduced the wrong selector
owner for a Design-named workbench (2.503 seconds in unittest, 7.656 with setup).
After the fix, the case passed (17.051/22.141 seconds), exercising four added
workbenches: Design, CAM and two identical custom labels. It verifies selector and
native activation, non-Design tabs/policy, actual native command-button dispatch,
complete toolbar inventory/Classic restoration, active-label rename and return to
actual Design. The inspected ribbon capture shows the renamed mode, its own toolbar
and Home/Tools/View/All Tools tabs without Design selection controls.

All 14 affected regressions passed (65.149/70.234 seconds): native arc split/default
memory, Plus grouped-command memory, native widgets and Spreadsheet colors, added
and live custom toolbars, BIM status ownership, Classic independent preferences,
caption sizing, tabs/idle refresh and category/curve/directional/persistent control
scope. Together these are 15 distinct cases with no failures, errors, skips or
timeouts; the suite now contains 63 cases. Unaffected native geometry operations
were not rerun. Focused/regression stderr is empty and every native process exited 0.

**Preservation/restart:** all nineteen baseline workbenches plus None passed the
full native inventory audit: 240 toolbar groups and 1169 per-workbench command
entries, with no unavailable Classic-command placeholders and preserved native
ownership/restoration (57.766 seconds). Audit stderr contains only the known missing
external OpenSCAD executable notice. Separate prepare/restart passed (5.265/0.969
seconds) with empty stderr, preserving selection preferences, remembered Pocket
choice and independent Classic toolbar visibility. All 51 Plus Python files parse
and match the payload byte-for-byte; original CRLF endings and whitespace checks
pass. Both shortcut targets/working directories were reread; development and
archived executables exist and shortcuts remain unchanged.

**Delivery/limits:** this is a local development increment, not publication or an
owner-ready package. No Classic source, submodule pin or license changed. The
native audit certifies toolbar coverage, not every modeling/CAM/FEM operation.
Owned validation/plus_mode_identity output was removed after recording evidence.
Layers, the contextual palette and other Plus operation integrations remain open.

## TB.2c2k Delete All Constraints — October 12, 2026

**Implementation/build:** the native menu-only command now keeps usable Plus idle
inputs through confirmation/completion and prunes deleted constraint references.
Geometry is not cleared/replayed. Persistent off clears after actual deletion;
Cancel/no-op preserves Plus inputs. Native dialogs, transactions, solver/recompute
and Classic cleanup remain unchanged. The native Constraints-list refresh now
blocks programmatic row-removal signals only in idle Plus, preventing the selected
row's removal from clearing surviving viewport geometry. Normal list clicks are
unblocked immediately. SketcherGui and FreeCADPlusScripts rebuilt successfully in
the retained development tree with concurrency 3.

**Focused acceptance:** all three cases passed (54.565 seconds in unittest, 54.984
with runner setup), native exit 0 and empty stderr. This covers mixed edge/vertex/
origin/constraint inputs, constraint-only input, Cancel/no-op, both AutoRecompute
settings, nested Part edit paths, geometry/solver validity, Undo/Redo and real
Constraints-list clicks after Undo. The inspected framebuffer shows the retained
green line, endpoint and origin with constraint symbols removed.

The first run passed Cancel/no-op, then exposed an incorrect test assumption about
raw names: FreeCAD stores the nested edge with its mapped name. Comparing that
actual name exposed the programmatic list-row removal that cleared all selection.
A first exact-text patch missed the file's CRLF endings and led to one unchanged
repeat of that failure; the actual signal fix preserves the original line endings
and passed after rebuilding. Native model geometry/transaction code was not changed.

**Affected regressions:** all 12 core cases passed in 272.745 seconds (273.094 with
setup), covering B-spline elevation, basic/point/concentric constraints, interactive
picking, rejected/no-op inputs, state toggles and tangency substitutions. All 11
UI cases passed in 99.573 seconds (99.922 with setup): contextual/named dimension
Cancel/no-op, Classic restoration, Equal/Construction, native constraint picking,
mode routing, arc split/default memory, native widgets, custom/added-workbench
coverage, live customization and Plus group memory. Together with the focused
cases, 26 distinct cases passed with no failures, errors, skips or timeouts. The
suite now has 62 cases; unrelated completed cases were not rerun. Every final
native process exited 0. Focused/UI stderr is empty; core stderr contains exactly
three expected non-dimensional Driving rejection tracebacks and no other output.

**Preservation/restart:** the native audit passed all nineteen Classic workbenches
plus None: 240 toolbar groups and 1169 per-workbench command entries, with no
unavailable Classic-command placeholders and preserved native ownership/restoration.
Audit took 54.235 seconds; stderr contains only the known external OpenSCAD missing-
executable notice. Separate prepare/restart passed in 0.531/1.031 seconds with empty
stderr, preserving selection preferences, remembered Pocket choice and independent
Classic File/Edit visibility. Native build stderr is empty. All 51 Plus Python files
parse and match the payload byte-for-byte, native non-ASCII text is preserved and
whitespace checks pass.

**Delivery/limits:** both shortcut targets and working directories were reread and
verified; the development executable exists and the archived reference shortcut is
unchanged. Task-owned validation/plus_delete_constraints files were removed after
recording these results. No Classic toolbar/workbench definition, submodule pin or
licensing changed. This is a local development increment, not publication or an
owner-ready package. Cancel/no-op and native Undo/Redo passed; arbitrary native
exception/abort paths were not fault-injected. Other deletion/renumbering operations,
Layers and the contextual palette remain unfinished.

## TB.2c2j B-spline degree elevation — October 12, 2026

**Implementation:** native Increase B-spline Degree now honors Persistent Selection
for idle Plus Design sketches. On retains the actual selected entities; off clears
after a degree/helper-geometry change. A no-op retains usable Plus inputs. Native
curve identity, helper creation, warnings, recompute, transactions and Classic
cleanup remain unchanged. No selection replay, Classic toolbar/workbench definition,
submodule pin or licensing change was introduced. Degree reduction, knot changes
and conversion retain their separate native paths.

**Build:** SketcherGui and FreeCADPlusScripts built successfully in the retained
freecad_1.1.4_context development tree with concurrency 3 and empty build stderr.
All 51 Plus Python files parse and match the synchronized payload byte-for-byte;
native non-ASCII text is preserved and the whitespace check passes.

**Validation:** the first endpoint-only case stopped on its incorrect assumption
that a native no-op adds no Undo entry (12.703 seconds, native exit 0). The original
commit/recompute path records one entry even without a degree change. Corrected
the expectation without changing production transaction code; the final matrix
confirmed the same entry in Plus on/off and Classic.

Both focused native cases then passed (43.521 seconds in unittest; 43.937 including
runner setup). Coverage includes single and mixed line/two-spline inputs, two
successive elevations without reselection when enabled, native degrees and sampled
curve shape, solver/shape validity, selection names, helper counts and Undo/Redo.
Endpoint-only no-op retention passed in all three modes. Native framebuffer capture
was inspected: both splines and the selected line remain green after elevation,
with the native curvature combs, blue helper circles and constraint markers visible.
This does not certify every rational/periodic spline or maximum-degree kernel failure.

Ten affected toolbar regressions passed (52.780 seconds in unittest; 53.140 with
setup): Classic restoration, mode routing, Persistent Selection controls and
Equal/Construction, Curve Intent, native arc split/default memory, native widgets,
added-workbench/custom-toolbar coverage, live customization and Plus group memory.
There were no failures, errors, skips or timeouts in the final focused/regression
runs; both native processes exited 0 with empty stderr. The full suite now contains
59 cases; the unrelated completed cases were not rerun for this scoped change.

**Preservation/restart:** the native audit passed all nineteen Classic workbenches
plus None: 240 toolbar groups and 1169 per-workbench command entries, no unavailable
Classic-command placeholders, preserved action/widget ownership and Classic
restoration. Audit took 62.391 seconds, native exit 0; stderr contains only the known
external OpenSCAD executable-not-found notice. Separate prepare/restart processes
passed (0.594/1.016 seconds), native exit 0, empty stderr, including saved selection
preferences, remembered Pocket choice and independent Classic File/Edit visibility.

**Delivery/remaining:** the development executable and both shortcut targets/working
directories were reread and verified; the archived reference shortcut is unchanged.
Task-generated validation files were removed after recording this evidence. This is
a local development increment, not a release or completed owner package. Layers,
the contextual palette and other operation integrations remain unfinished. Classic
workbench/toolbar inclusion is complete and requires no duplicate implementation.

## TB.2c2i Preselected contextual Dimension — October 12, 2026

**Implementation:** contextual Dimension now preserves Plus preselection through
native view-provider activation and returns a completed preselected operation to
ordinary sketch picking. Persistent on retains inputs; off clears them after a
commit. Cancel/no-op preserves usable Plus inputs. Native M-key alternatives,
datum dialogs, constraint creation and transaction ownership remain unchanged.
The existing purgeHandler service has an optional clearSelection argument with
its original true default for every existing caller. Native Classic and sequences
started without preselection retain continuous creation. Escape/Undo resets the
new preselection flag before subsequent picks. No Classic toolbar/workbench
definition, submodule pin or licensing changed.

**Build:** SketcherGui and FreeCADPlusScripts built successfully in the retained
freecad_1.1.4_context development tree with concurrency 3. The corrected activation
path was rebuilt successfully before rerunning native acceptance.

**Validation corrections:** the initial run exposed that native ActivateHandler
clears selection before activating the handler; merely preserving selection at
completion was insufficient. The Plus preselected command now uses the same native
view-provider purge/activate services with clearing disabled. The generated test
profile also had a missing closing XML element; repaired it and parsed the XML
before launching. Native datum autoscaling survived Undo and moved later placement
clicks outside the viewport, so each contextual fixture now normalizes the top view
and camera extent before dispatch.

The initial runner continued through failed active-preview placement assertions;
later edit reset reported an access violation, followed by repeated native paint/
RTTI diagnostics. Only the precisely identified task-owned validation process was
stopped; no complete result was claimed. The runner now stops on the first failure
to avoid continuing through a failed preview sequence. The next run passed Cancel/
no-op but stopped on an Undo-count assertion after circular completion (47.156 seconds,
native exit 0, no native diagnostics). An independent Classic/Plus comparison showed
both produce the same two native transactions when first-dimension autoscaling is
on: Add radius constraint, then Scale geometries. First Undo restores the unscaled
geometry while leaving its constraint; second removes the constraint. Plus retains
the selected edge while Classic clears it. No transaction behavior was changed.
Ordinary completion fixtures now disable autoscale in isolated preferences, with a
separate native-autoscale Undo/Redo matrix retaining the real default behavior.
The corrected run passed Cancel/no-op, circular/M-key geometric modes and repeated
continuous/Escape behavior, then stopped on the autoscale radius tolerance
(107.031 seconds, native exit 0). Native formatted scaling produced 6.666667 rather
than the exact fraction 20/3; the assertion now uses six decimal places. The three
remaining cases (native autoscale, preselected length, reference/no-dialog) passed
in 87.875 seconds, native exit 0, empty stderr, no failures/errors/skips or watchdog
interventions. The earlier paint/access-violation diagnostics did not recur in the
corrected runs. The inspected native framebuffer shows the retained green line with
its red 22 mm dimension and the other unselected white line.

**Combined native/visual acceptance:** all 57 toolbar cases passed in four
non-overlapping isolated native processes: 14 in 210.985 seconds, 14 in 292.704,
14 in 206.203 and 15 in 265.234 (975.126 total). Recorded IDs exactly match the
source inventory, with no duplicates, failures, errors, skips or popup-watchdog
interventions. All processes exited 0. First/third/fourth stderr are empty; second
contains exactly the three expected native non-dimensional Driving rejection
messages from TB.2c2h and nothing else. The final native framebuffer was inspected:
the 22 mm line remains green, its dimension is red and the other line is white.
The initial paint/access-violation diagnostics did not recur.

Runtime coverage includes line and circular dimensions, M-key geometric alternatives,
Cancel/no-op, reference/no-dialog, native autoscale, repeated continuous picking and
Escape, with native solve/shape checks and Undo/Redo. It does not certify every
contextual geometry combination or multi-datum/external-geometry dialog sequence.
Native transaction/solver behavior is retained rather than replaced.

**Complete inventory/restart:** the separate audit passed all nineteen Classic
workbenches plus None: 240 native toolbar-group instances and 1,169 per-workbench
command occurrences, native exit 0. Its only stderr notice was the known missing
external OpenSCAD executable. Separate prepare/restart processes passed with exit 0
and empty stderr, retaining Persistent/Directional off, Tangent Curves, Faces
unchecked, remembered Pocket choice and hidden File/shown Edit Classic settings.
Both shortcuts were reopened/read: the development executable and working directory
still point to freecad_1.1.4_context/bin; the archived-fork reference target and
working directory remain unchanged and exist.

**Source/publication/cleanup:** all 51 Plus Python files parse and match the
retained development payload. Native non-ASCII text and source whitespace checks
pass. No push, release or owner-ready packaging is claimed. The owned
`C:/Users/GAMING-PC/Documents/_temp/freecad/validation/plus_contextual_dimension`
validation directory was removed after recording these durable results; all native
validation processes exited. Useful builds, settings,
dependencies and reference shortcuts are retained. This increment is prepared as a
focused local commit. Layers, the contextual palette and other operation persistence
remain unfinished; TB.2 and Group 1 remain incomplete.

## TB.2c2h Constraint states and Refraction — October 12, 2026

**Implementation:** native Toggle Driving/Reference and Toggle Active now use the
existing Plus completion policy, retaining selected constraints and any accompanying
geometry when persistence is on. A separate applied flag preserves rejected/no-op
Plus inputs even with persistence off without changing native commit/abort counting.
Creation-mode toggling, command icons, constraint identities and the Classic cleanup
path remain native. Refraction still uses its original menu, ratio dialog, solver,
transaction and helper-constraint creation; successful completion observes Plus
persistence. An invalid-object/empty-selection branch now returns after its native
warning instead of accessing selection[0]. No Classic workbench/toolbar definition,
submodule pin or licensing changed.

**Build:** SketcherGui and FreeCADPlusScripts built successfully in the retained
freecad_1.1.4_context tree, MSVC 19.44 / Qt 6.8.3 / Python 3.12, concurrency 3.
All 51 Plus Python files parse and match the development payload byte for byte.
Native non-ASCII text is preserved.

**Focused validation and corrections:** the first six-case run completed in
100.609 seconds, exit 0. Creation-mode icons, both repeated constraint toggles,
rejected/no-op selection, Refraction acceptance and Undo/Redo passed. The Refraction
rejection fixture incorrectly expected an enabled menu action with empty selection;
native isCreateConstraintActive disables it. Corrected that assertion and added an
enabled mixed-object rejection case for the safety guard. The fixture also deleted
a warning timer already owned by unittest cleanup; removed that duplicate deletion.
The two corrected Refraction cases passed in 34.156 seconds, native exit 0, empty
stderr, no failures/errors/skips or popup-watchdog interventions.

The intentionally rejected non-dimensional Driving toggle emits its native ValueError
and command diagnostic once in each Plus-on, Plus-off and Classic matrix case.
These expected diagnostics are retained; production error handling is unchanged.
The inspected native framebuffer shows green selected reference-dimension symbols
and the additionally selected first edge; the other edge remains unselected.

**Combined native/visual acceptance:** all 51 TestPlusToolbars cases passed in three
non-overlapping isolated native processes: 17 in 273.187 seconds, 17 in 227.407
seconds and 17 in 292.171 seconds (792.765 total). Recorded IDs match the source
inventory exactly, with no duplicates, failures, errors, skips or popup-watchdog
interventions. All three processes exited 0. First/third stderr are empty; second
stderr contains exactly the three expected native rejection diagnostics described
above and no other output. The final native framebuffer was inspected and confirms
retained green constraint symbols and first-edge selection.

**Complete inventory/restart:** the separate audit passed all nineteen Classic
workbenches plus None: 240 native toolbar-group instances and 1,169 per-workbench
command occurrences, native exit 0. Its only stderr notice was the previously known
missing external OpenSCAD executable. Separate prepare/restart processes passed with
exit 0 and empty stderr, retaining Persistent/Directional off, Tangent Curves,
Faces unchecked, remembered Pocket choice and hidden File/shown Edit Classic settings.
Both desktop shortcuts were reopened/read: development targets
freecad_1.1.4_context/bin/FreeCAD.exe with that bin directory as working directory;
the archived-fork reference target/working directory remain unchanged and exist.

**Source/publication/cleanup:** final Python parse/payload parity and whitespace
checks pass. No push, release or owner-ready packaging is claimed. The owned
`C:/Users/GAMING-PC/Documents/_temp/freecad/validation/plus_constraint_states`
validation directory was removed after recording these durable results; all native
validation processes exited. Useful builds, settings, dependencies
and reference shortcuts are retained. This increment is prepared as a focused local
commit. Layers, the contextual palette, contextual Sketcher_Dimension and other
operation persistence remain unfinished. TB.2 and Group 1 remain incomplete.

## TB.2c2g Direct Tangent/Perpendicular retention — October 12, 2026

**Implementation:** native preselected Tangent/Perpendicular cleanup now uses
finishConstraintSelection for edge pairs, endpoint pairs, endpoint-to-curve and
via-point forms, plus native constraint substitutions and helper-point conics.
The four conic tangency helpers return their native commit/abort outcome; transaction,
solver, recompute and geometry ownership remain native. Continuous handlers retain
their original source and STATUS_NONE-guarded substitution cleanup. Unsupported direct
B-spline tangency preserves Plus input selection on rejection even with persistence
off. No Classic workbench/toolbar definition, submodule pin or licensing changed.
**Build:** SketcherGui and dependencies built successfully in the retained development
tree, MSVC 19.44 / Qt 6.8.3 / Python 3.12, concurrency 3.

**Validation corrections:** the first six-case run completed in 143.125 seconds.
Conic helper-point Undo/Redo, continuous picking, preselected forms, B-spline rejection
and native substitutions passed. All six via-point matrix assertions expected two
constraints, but native IsPointAlreadyOnCurve uses geometric membership: a point
already on both curves needs no extra PointOnObject constraints in either Plus or
Classic. Corrected that assertion and added an independent off-curve point fixture.
A transient native DogLeg/degenerate-line diagnostic occurred although final solve/
shape checks passed. Continuous and preselected fixtures now use geometry near their
intended tangent/perpendicular orientation. Production solver behavior is unchanged.
A second run also exposed fixture-document interference in selection setup after
Undo; each completed fixture now closes its document before the next is created.
The corrected three-case rerun passed in 119.835 seconds, no failures/errors/
skips or watchdog interventions, native exit 0 and empty stderr. It covers all
preselected forms, geometrically-on-curve and independent off-curve via-points, plus
repeated continuous picks, valid solves/shapes and Undo.

The temporary runner attempted to serialize unittest subtest objects after failures,
preventing its result write/close. Only the precisely identified task-owned validation
process was stopped. The runner now serializes test names and tracebacks. Source checks preserve native
non-ASCII text and unchanged continuous handler bodies; all 51 Plus Python files
parse and match the development payload byte for byte.

Conic runtime fixtures exercise ellipse/circle tangency and ellipse/line
perpendicularity, including helper-point creation and Undo/Redo. The arc-of-ellipse,
hyperbola and parabola helper outcome changes compile with their native consumers;
this increment does not claim exhaustive runtime coverage of every conic pair,
B-spline endpoint/knot or external-geometry combination. Native diagnostics remain
visible; a committed but unsolved sketch is not relabeled as a successful solve.

**Final native/visual acceptance:** all 45 TestPlusToolbars cases passed in two
non-overlapping isolated processes: 22 in 345.871 seconds and 23 in 338.631 seconds.
The recorded case IDs exactly match the source test inventory, with no duplicates,
failures, errors, skips or popup-watchdog interventions. Both processes exited 0
with empty stderr. This includes all six new constraint cases and all 39 preceding
ribbon, native split-button/default-memory, category/directional, persistent,
dimension, Classic-restore, custom-toolbar and specialized-widget regressions.
The final native framebuffer was inspected: the line and arc remain green after
Tangent, with the native constraint glyph visible. Final runs did not reproduce
the diagnostic from the early unstable fixture.

**Complete inventory/restart:** the separate audit passed all nineteen Classic
workbenches plus None, 240 native toolbar-group instances and 1,169 per-workbench
command occurrences, exit 0. Its only stderr notice was the previously known
missing external OpenSCAD executable. Both independent prepare/restart processes
passed with exit 0 and empty stderr, retaining Persistent/Directional off, Tangent
Curves, Faces unchecked, remembered Pocket choice and hidden File/shown Edit Classic
preferences. The two desktop shortcuts were reopened/read: development still targets
freecad_1.1.4_context/bin/FreeCAD.exe with that bin directory as working directory;
the archived-fork reference target and working directory remain unchanged and exist.

**Source/publication/cleanup:** whitespace and source/payload checks pass. No push,
release or owner-ready packaging is claimed. The owned
`C:/Users/GAMING-PC/Documents/_temp/freecad/validation/plus_tangent_selection`
validation directory was removed after recording results. Native validation processes
exited; useful build payloads, settings, dependencies and reference shortcuts remain.
This increment is prepared as a focused validated local commit. Layers, the contextual palette, contextual
Sketcher_Dimension and other operation persistence remain unfinished; exact unconfirmed
placements remain review material. This completes TB.2c2g only; TB.2 and Group 1
remain incomplete.

## TB.2c2f Preselected dimensions and Curve Intent sizing — October 12, 2026

**Implementation:** the native finishDatumConstraint path now observes the dialog's
actual commit-success flag and uses the existing Plus completion policy. Named
preselected distance, angle and circular dimensions retain native inputs with
Persistent on; off and Classic clear. Cancel keeps usable Plus input selection with
either toggle value. Both native dialog constructors initialize the success flag.
Removed Radius/Diameter/Radiam's redundant post-completion clear; their continuous
handlers keep native cleanup. Transaction, solver, expression, autoscale, command,
geometry identity and icon/menu ownership remain native. No Classic toolbar/workbench
definition, submodule pin or license changed. Architecture owns the scope and contracts.

The combined audit exposed a separate Curve Intent sizing defect in the active Qt
style: its 25-pixel button allocated 17 pixels to the arrow, leaving an 8-pixel main
hit area. The Plus button now reserves a square icon area plus the native arrow
width through sizeHint, preserving native painting and popup behavior. Tests wait
for layout after rebuilding, verify adequate main hit area and click that area.
A temporary popup watchdog recorded the blocked call and failed the diagnostic
instead of allowing an open menu to hang indefinitely. Layout settling alone did
not fix the native style allocation; the production size hint does.

**Build:** SketcherGui and dependencies built successfully in the retained
freecad_1.1.4_context tree with MSVC 19.44, Qt 6.8.3, Python 3.12 and existing libpack,
concurrency 3. Final script synchronization and source checks are recorded below.

**Focused checks:** batch radius/Equal with Undo/Redo, Plus-on/off/Classic Cancel,
circular values and repeated continuous picks passed. Corrected distance/angle and
reference/no-dialog cases passed together in 68.805 seconds, zero failures, errors
or skips, exit 0 and empty stderr. Tests dispatch real native dropdown actions,
quantity-field input and dialog buttons, and require native solve success, valid
geometry, expected values, selection and Undo behavior.

**Validation corrections and limits:** the first harness used the XML namespace
instead of Qt's generated SketcherGui__InsertDatum object name, leaving the dialog
open. Only the identified task-owned process was stopped. A subsequent attempt
reported an access violation and exited -1073740791; Windows Application Error
identified nvoglv64.dll 32.0.15.6094, exception 0xc0000409, as the faulting module.
The exact trigger is unknown. The same traced batch case passed in 9.214 seconds
without a source fix, and later focused runs did not reproduce the crash. No driver
or graphics settings were changed; this does not establish long-session stability.

The next complete focused run exposed test assertions that compared native radians
to degrees and missed the checkbox indicator. Those were corrected, including
native reference-state verification; failed matrix cases now undo their operation
before the next case. No production changes were required for those fixture fixes.
The first dimension capture was too small to accept: native autoscaling changes
camera scale while Undo restores geometry only. The capture fixture now refits the
view and captures the first dimension before repeated camera/label autoscaling;
final visual acceptance is separate from command assertions.

**Final combined/visual/source acceptance:** all 39 TestPlusToolbars cases passed
in 511.119 seconds, zero failures, errors, skips or popup-watchdog interventions,
normal exit 0 and empty stderr. This includes the six dimension cases, Curve Intent
split-area regression, native arc/group memory, categories, directional selection,
Classic restoration, custom toolbars, BIM status ownership and Spreadsheet widgets.
The final focused Curve Intent/dimension pair also passed in 51.277 seconds with
clean diagnostics. Inspected final-code captures show a green retained edge with
its 25 mm dimension and distinct native icon/arrow areas on Curve Intent. All 51
Plus Python files parse and match the synchronized development payload byte for byte;
whitespace checks pass. The early driver fault did not recur in these final runs,
but its precise trigger and long-session stability remain unestablished.

**Inventory/restart acceptance:** the independent audit passed all twenty registered
workbenches (nineteen baseline Classic workbenches plus None), 240 toolbar-group
instances and 1,169 per-workbench command occurrences. No omissions, stolen native
widgets/actions or Classic restoration failures were found. Exit was 0; stderr has
only the existing missing OpenSCAD executable notice. Separate prepare/shutdown and
restart processes passed with exit 0 and empty stderr. Persistent and Directional
off, Tangent Curves, Faces unchecked, Pocket default and hidden File/shown Edit
Classic toolbar preferences survived independent restart.

**Delivery boundary:** the contextual Sketcher_Dimension drawing handler, direct
Tangent/Perpendicular and other operations, Layers and separately owned Plus workflows
remain unfinished. Native specialized weight/refraction/external combinations are
not exhaustively certified. Both retained shortcut targets and working directories
were reverified unchanged. This is a development increment, not owner packaging.
The coherent changes are committed locally; no remote publication or release was
performed. Task-generated validation output is removed after recording these results;
useful builds, both shortcuts and owner settings remain preserved.

## TB.2c2e Basic preselected constraint persistence — October 12, 2026

**Implementation:** extended the Design Persistent Selection setting to native
Horizontal/Vertical/HorVer, Parallel, Block, coincidence/concentric, Point on Object
and all three Symmetric input forms. Equal shares the native completion helper.
These commands retain existing input geometry selection after success with the
setting on; off and Classic retain native clearing. Native coincidence/Point-on-
Object tangency substitutions keep selected geometry while replacing constraints.
Rejected Block point/external inputs and an already-coincident abort retain Plus
inputs even with persistence off. Continuous handlers keep their native reset
sequence through an explicit idle-Sketcher check. No selection replay, native action
replacement, geometry identity change, toolbar definition or submodule-pin change
was introduced. Architecture owns the completion contract and limits.

**Build/source checks:** SketcherGui and dependencies built successfully in the
retained freecad_1.1.4_context tree with MSVC 19.44, Qt 6.8.3, Python 3.12 and the
existing libpack, concurrency 3. Final FreeCADPlusScripts synchronization passed.
All 51 Plus Python files parse and match the development payload byte for byte.

**Focused native acceptance:** six new cases passed in 138.151 seconds, zero
failures, errors or skips and normal exit 0. Tests compare Plus on, Plus off and
Classic, verifying constraint types, geometry counts, one native transaction for
each tested operation, Undo/Redo and selection. They cover edge and point alignment,
concentric curves, every Symmetric input form, rejected inputs without new Undo,
endpoint tangency substitutions, repeated continuous picks and Escape cleanup.
The inspected normal-framebuffer capture shows both selected parallel lines and
native constraint symbols.

**Validation correction:** the first focused run had eleven assertions caused by
a test assumption that Horizontal/Vertical were standalone buttons. The default
Classic layout exposes them through Sketcher_CompHorVer. The test helper now opens
the real arrow and selects the native menu action. All six corrected cases passed;
no production change was needed for this fixture correction.

The 33-case combined suite passed its original assertions in 348.459 seconds,
with no test failures, errors or skips and normal exit 0. Its stderr exposed a
second fixture problem: Vertical alignment of opposing endpoints could collapse a
line in the native solver. A traced follow-up with explicit solve/geometry checks
caught this failure; subsequent subcases then accumulated constraints because that
failed assertion preceded Undo. The fixture now selects corresponding endpoints,
and the matrix requires native solve success and valid geometry. Final affected
acceptance is recorded below; no application code changed for this correction.

**Final affected acceptance:** all six corrected cases passed in 137.866 seconds,
zero failures, errors or skips, normal exit 0 and empty stderr. The final matrix
requires native solve success and valid geometry as well as constraint/selection,
Undo/Redo and mode behavior. All 51 final Python files parse and byte-match the
payload; whitespace checks pass. The 27 unchanged cases already passed in the
combined run above; only test fixtures/assertions changed afterward.

**Inventory/restart acceptance:** the independent audit passed all twenty registered
workbenches (nineteen baseline workbenches plus None), 240 native toolbar-group
instances and 1,169 per-workbench command occurrences. No missing Plus commands,
widget ownership or Classic restoration failures were found. Audit exit was 0;
stderr contains only the existing missing OpenSCAD executable notice, so external
tool availability is not certified. Separate prepare/shutdown and restart processes
passed with exit 0 and empty stderr. Persistent and Directional off, Tangent Curves,
Faces unchecked, Pocket default and hidden File/shown Edit Classic toolbar
preferences survived restart. The native application was unchanged by subsequent
fixture-only corrections.

**Delivery/stopping boundary:** dimensions, direct Tangent/Perpendicular and other
operation integrations, Layers and separately owned Plus workflows remain unfinished.
Both retained desktop shortcut targets and working directories are verified and
unchanged. No remote publication or release was performed. This is development
payload validation, not owner packaging. The coherent increment is committed locally;
task-generated validation output is removed after recording these durable results.
Useful builds, owner settings and both reference/development shortcuts are retained.

## TB.2c2d Equal/Construction persistence and status controls — October 12, 2026

**Implementation:** added the saved, default-on Persistent Selection control to
Plus Design. Native Equal and Toggle Construction retain their existing selected
sketch entities at successful completion when it is on; off and Classic retain
native post-command clearing. This enables the confirmed Equal-to-Construction
sequence without reselection. No stale selection names are replayed. Other native
operations and the contextual palette remain unintegrated, and the tooltip states
the current command scope. Architecture owns the policy and completion contract.

The exposed-window inventory audit also identified that BIM's status widget uses
the same Gui::ToolBar class as ribbon toolbars. Plus now recognizes status-bar
ownership and keeps a transient marker through upstream reparenting. Such controls
never acquire Plus visibility bookkeeping or suppression. Native actions, parent,
location and workbench-driven hide/show remain authoritative. Classic command
behavior and toolbar/workbench definitions are preserved. No submodule pin,
document identity or geometry service changed.

**Build/source checks:** SketcherGui and dependencies built successfully in the
retained freecad_1.1.4_context tree with MSVC 19.44, Qt 6.8.3, Python 3.12 and the
existing libpack, concurrency 3. Final Plus scripts were synchronized afterward.
All 51 Plus Python files parse and match the development payload byte for byte;
whitespace checks pass.

**Native/visual acceptance:** four focused persistence cases passed in 33.901
seconds. The focused BIM status-control case passed in 6.235 seconds. The final
27-case TestPlusToolbars suite passed in 204.516 seconds, zero failures, errors or
skips, normal exit 0 and empty stderr. Tests use native Plus button clicks and viewport picks to
verify Equal followed by Construction, retained construction indices, one Undo
entry per command, Undo/Redo, off/Classic behavior, rejected inputs with no Undo,
plain replacement, Escape, empty click, Delete and sketch-exit cleanup. The saved
toggle's default, rebuild and Design-only scope pass. The BIM case verifies native
parent/actions and visibility through presentation and workbench changes. Existing
categories, Curve Intent, directional boxes, native split defaults, custom toolbars,
Spreadsheet controls, captions and idle behavior also pass.

The inspected final native framebuffer shows both dashed construction lines
selected with native Equal constraint symbols. The earlier focused image was blank
and was not accepted as visual evidence; the combined run produced visible geometry.

**Validation corrections:** the initial operation fixtures picked nothing because
an animated camera retained inconsistent position/clipping while the native window
was unexposed. The sketch fixture now disables animation before camera setup; the
isolated runner explicitly hide/shows and exposes its own Qt window. A diagnostic
then verified native picks and exposure. The first exposed inventory run found the
BIM status-toolbar ownership bug corrected above. The first focused BIM assertion
also assumed a visible status-bar parent; the test now shows that parent and restores
its original state. Neither fixture correction changes application preferences or
production rendering. Final combined acceptance includes the production fixes.

**Inventory/restart acceptance:** the separate audit passed all twenty registered
workbenches (nineteen baseline workbenches plus None), 240 native toolbar-group
instances and 1,169 per-workbench command occurrences. No omissions, stolen native
widgets/actions or Classic restoration failures remain in this audit. Exit was 0;
stderr contains only the existing missing OpenSCAD executable notice, so external
executable availability is not certified. Separate prepare/shutdown and restart
processes both passed with exit 0 and empty stderr. Persistent and Directional off,
Tangent Curves, Faces unchecked, Pocket default and hidden File/shown Edit Classic
toolbar preferences survived independent restart.

**Delivery/stopping boundary:** full Persistent Selection across operations, Layers,
remaining confirmed placements and separately owned Plus operations/tasks are still
unfinished. Both development/reference shortcut targets and working directories
remain verified; neither shortcut was changed. No remote publication or release was
performed. This is a development-payload increment, not owner packaging. Remove only
this task's generated validation output after recording results and committing.

## TB.2c2c Plus Sketcher click selection — October 11–12, 2026

**Implementation:** completed plain point/edge/constraint clicks in Plus Design now
replace the preceding selection; repeated plain clicks retain the clicked item.
Ctrl/Shift retain native multiselection and modified empty clicks preserve the
selection. An ordinary empty click clears it. Escape with an idle selection clears
it without exiting sketch edit. Drawing-handler/drag Escape behavior remains native.
The existing Design presence flag scopes these rules independently of Directional
Selection's checked state. Classic keeps its original click/toggle behavior.

Replacement occurs on release after native click/drag classification and retains
hover metadata needed to commit the native pick. It does not preempt drag starts,
box selection or right-click handling. Native admission, mapped names, occurrence
paths and Curve Intent expansion remain in use. No document identities, geometry,
properties, command wrappers or saved preferences were added. This implements the
confirmed click prerequisite; it does not implement operation retention or expose
a nonfunctional Persistent Selection toggle. Architecture owns the detailed scope.

**Build/source checks:** SketcherGui and its required dependencies built in the
retained `freecad_1.1.4_context` tree with the existing MSVC 19.44, Qt 6.8.3,
Python 3.12/libpack configuration and concurrency 3. Final FreeCADPlusScripts
synchronization passed. All 51 Plus Python files parsed and match the payload byte
for byte; whitespace checks passed. The only production source change is the
scoped ViewProviderSketch integration. Classic toolbar/workbench definitions,
submodule pins and licensing are unchanged.

**Native/visual acceptance:** three focused cases passed in 36.828 seconds. All
22 TestPlusToolbars cases then passed together in 158.107 seconds, zero failures,
errors or skips, normal exit 0 and empty stderr. New native mouse/key tests cover
sequential/repeated point, edge and constraint picks; Ctrl/Shift addition/removal
and empty clicks; plain empty clearing; selected Escape remaining in edit; Classic
toggling; Directional-off independence; Connected Curves replacing prior picks;
and multi-curve box selection followed by a plain replacement. The constraint case
locates the rendered native symbol through bounded hover before clicking it.
Inspected viewport pixels show only the newly clicked third curve highlighted,
with the previously selected connected pair unselected. Existing categories,
directional selection, native split buttons, custom toolbars, Spreadsheet widgets,
caption layout and idle behavior also pass.

The separate audit passed all twenty registered workbenches with exit 0: 240
Classic toolbar-group instances and 1,169 per-workbench command occurrences, no
omissions, preserved native action/widget ownership and restored visibility. Audit
stderr contains only the existing missing OpenSCAD executable notice; this does
not certify external executable availability. Separate prepare/shutdown and restart
processes both exited 0 with empty stderr. Saved category/Curve Intent/Directional,
Pocket default and hidden File/shown Edit Classic toolbar preferences persisted.

**Validation corrections:** source review identified that the ordinary selection
clear also resets hover; replacement now explicitly retains that native metadata.
The first focused run exposed malformed temporary profile XML and the existing
synthetic box-after-click fixture ordering issue. The isolated profile is now
created and parsed with ElementTree, and the established box-before-click sequence
verifies the intended native interaction. Final focused and full results include
these corrections; the point/edge/modifier/Escape and rendered-constraint cases
also passed before the fixture correction.

**Delivery/stopping boundary:** Persistent Selection, Layers, remaining curated
placements and separately owned Plus operation/task workflows remain unfinished.
This is not completion of TB.2 or owner packaging. Both development/reference
shortcuts' targets and working directories remain verified. No remote publication
or release was performed. Remove only task-generated validation output after
recording results, retaining the development build, reference build and settings.

## TB.2c2b Design selection categories — October 11, 2026

**Implementation:** the separate Plus Selection row now includes the confirmed
checkbox menu for Planes, Bodies, Surfaces, Faces, Edges, Curves, Points and
Vertices. All start checked to preserve existing access; changes are saved across
ribbon rebuilds, presentation changes and independent restart. Classification uses
native geometry, mapped element resolution and linked occurrence ownership. Sketch
endpoints remain independently selectable as Points when Curves is off. Objects
outside this geometry taxonomy retain their native admission.

A dedicated native Plus gate intersects command rules for viewport hover and
single/batch selection, including Sketcher's existing box-selection path. It never
replaces the command gate; removing a command gate leaves category filtering
intact. The scope exists only during native viewport input in Plus Design. Classic,
other modes and programmatic/tree selections retain their native behavior. Existing
selection is not retroactively cleared by checkbox changes. No geometry, document
properties, identities, ownership or Undo state change. Architecture owns the gate
lifetime, event scope and classification contract.

**Build/source checks:** FreeCADGui and FreeCADPlusScripts built successfully in
the retained full `freecad_1.1.4_context` tree using the existing MSVC 19.44,
Qt 6.8.3, Python 3.12 and libpack configuration, concurrency 3. The final corrected
scripts were synchronized afterward. All 51 Plus Python files parsed and match the
payload byte for byte; whitespace checks passed. Native changes are confined to
the shared Selection integration. Classic toolbar/workbench definitions, submodule
pins and licensing are unchanged.

**Native/visual acceptance:** four focused category cases passed together in
30.264 seconds. The complete nineteen-case TestPlusToolbars suite then passed in
120.922 seconds, zero failures/errors/skips, normal exit 0 and empty stderr. New
checks cover real checkbox-menu clicks, all eight geometry classifications, linked
paths, native hover and command-gate intersection, standard object/element box
selection, mapped Sketcher clicks, Sketcher batch selection and independent Points/
Curves filtering. Classic/programmatic selection and command-gate ownership are
preserved. Existing split-button defaults, custom toolbars, Spreadsheet widgets,
Curve Intent, Directional Selection, captions and idle behavior also pass. Inspected
native captures confirm all eight checkbox labels/check states, the top Selection
row and the Sketcher enclosure rectangle.

The separate audit passed all twenty registered workbenches with exit 0: 240 native
toolbar-group instances and 1,169 per-workbench command occurrences, no omissions,
preserved action/widget ownership and restored Classic visibility. This verifies
command/control inclusion. Audit stderr contains only the existing missing OpenSCAD
executable notice; external executable availability is not certified. Separate
prepare/shutdown and restart processes both exited 0; Faces
unchecked, Tangent Curves, Directional Selection off, the Pocket default and hidden
File/shown Edit Classic toolbar preferences persisted.

**Validation corrections:** the first run exposed an incorrect preselection-clear
API name; the controller/test now use native `clearPreselection`. The Sketcher
fixture now supplies explicit hover and exercises box selection before its click
assertion so the intended rubber-band input is realized. Its rejection assertion
was corrected to preserve independently enabled endpoint Points; disabling Points
as well produces an empty box selection. Native traces and the inspected rectangle
confirmed actual batch admission. Final focused/full results include these changes;
no production Sketcher source changes were required.

**Delivery/stopping boundary:** Persistent Selection, Layers, remaining curated
placements and separately owned Plus operation/task workflows are unfinished; TB.2
is not complete. The development and retained reference shortcuts' exact targets
and working directories were re-read and verified. This is a development-payload
increment, not a packaged release. No remote publication was performed. Remove only
this task's temporary validation output after recording evidence; preserve both
builds and unrelated settings.

## TB.2c2a Design Curve Intent — October 11, 2026

**Implementation:** the separate Plus Selection row now includes a native-icon
split button for Single Curve, Connected Curves and Tangent Curves. The arrow opens
all choices, selecting one changes the main icon/action, and the saved choice
survives tab rebuilds and presentation changes. Single Curve is the default.
Expansion applies to viewport edge picks in Plus Design only; Classic, other modes
and scripted command/collector selections retain their existing behavior.

Native geometry supplies endpoint topology, tolerances and tangents. Traversal
stays within the selected owner/occurrence, stops at tangent branches or corners,
and keeps closed single curves separate. Solid edges require shared vertices.
Mapped element names use native resolution; edited sketches retain construction
geometry indices while normal views use displayed shape indices. Every expanded
entry goes through native selection admission. A per-input-event adjacency cache
avoids repeated graph construction during box selection and is discarded before
later edits. No document geometry, identities, ownership or Undo state changes.
Architecture owns the detailed contract and implementation tolerances.

**Build/source checks:** CMake generation and FreeCADPlusScripts synchronization
passed in the retained full `freecad_1.1.4_context` development tree. All 50 Plus
Python files parsed and match the payload byte for byte; whitespace checks passed.
This increment changes Plus Python code/tests/manifests only. Native workbench
source, Classic toolbar definitions, submodule pins and licensing are unchanged;
the existing full native build remains applicable.

**Native/visual acceptance:** all fifteen TestPlusToolbars cases passed together in
84.587 seconds, zero failures/errors/skips, normal exit 0 and empty stderr. New
cases cover actual split-menu/icon clicks, default/saved state, mode scope, native
line/arc tangent chains, branches, closed curves, overlapping independent solids,
linked occurrence paths and Sketcher construction indices. Real model box picks
exercise all three intents and native filter rejection; a real Sketcher click
exercises mapped names and connected construction geometry. Programmatic selections
and Classic remain unchanged. Existing directional selection, native arc defaults,
custom toolbars, Spreadsheet widgets, captions and idle behavior also pass.
The inspected native ribbon capture confirms the separate icon/arrow control in
the top Selection row with the original ribbon groups intact.

The separate native audit passed all twenty registered workbenches with exit 0:
240 toolbar-group instances and 1,169 per-workbench command occurrences, no
omissions, preserved Classic action/widget ownership and restored visibility.
The existing OpenSCAD external-executable notice remains; this verifies toolbar
coverage, not external solver availability. Separate prepare/shutdown and restart
processes both exited 0. Tangent Curves, Directional Selection off, the Pocket
default and hidden File/shown Edit Classic toolbar preferences all persisted.

**Validation corrections:** the first Sketcher click fixture overlapped its axis
and needed explicit hover motion. Subsequent native clicks exposed mapped names
that the initial plain-edge parser missed; native element resolution corrected
this. The construction-index case also distinguished edited geometry from normal
Shape edge numbering; the implementation now follows the active native context.
Final focused and full-suite results above include these fixes.

**Delivery/stopping boundary:** Category filtering, Persistent Selection and Layers
remain unfinished, as do separately owned Plus operation/task workflows. This
increment is not completion of TB.2. Both development/reference shortcut targets
and working directories were re-read and verified. No remote publication or release
was performed. Remove task-generated validation output after recording results;
retain the development build, reference payload and unrelated settings.

## TB.2c1 Design Directional Selection — October 11, 2026

**Implementation:** the separate Plus module now provides the confirmed Directional
Selection control beside the common Design tools. It defaults on and saves its
choice. The transient policy is removed in Classic and other modes. Standard native
Box Selection/Box Element Selection and Sketcher's existing selection mechanism
apply full enclosure left-to-right and crossing right-to-left when on; off requires
full enclosure in either direction. Native traversal, geometry extraction and
command selection gates remain authoritative. Classic retains its original center/
crossing behavior. Crossing and enclosure have distinct dashed/solid colored
feedback. The standard-tool marker is cleared on completion/Escape; Box Zoom and
feature-specific pickers retain their own native behavior. No document identities,
properties, geometry or source ownership change. Architecture owns the integration
contract. Curve intent, category filtering, operation persistence and Layers remain
unimplemented; this does not complete TB.2 or the Selection toolbar.

**Build/source checks:** FreeCADGui, SketcherGui and FreeCADPlusScripts built
successfully in the retained `freecad_1.1.4_context` tree with the existing MSVC/
Qt/Python/libpack configuration and concurrency 3. Final script synchronization
passed. All 49 Plus Python files parsed and match the development payload byte for
byte. Diff whitespace checks passed. Original toolbar definitions, workbench
availability, submodule pins and licensing remain intact.

**Native/visual acceptance:** all twelve TestPlusToolbars cases passed together in
60.725 seconds, zero failures/errors/skips, normal application exit 0. New actual
mouse drags validate partial/full enclosure for model objects, subelements and
sketch edges, saved/default toggle state, Design-only scope, Classic restoration,
command gate rejection and Escape/Box Zoom cleanup. Existing split-arrow/icon clicks,
last-used choices, specialized widgets, custom groups and caption checks also pass.
Inspected normal-framebuffer captures show green dashed crossing and solid enclosure
rectangles around the actual model and sketch geometry.

The separate all-workbench audit also passed with normal exit 0: all nineteen
Classic workbenches plus None, 240 toolbar-group instances and 1,169 per-workbench
command occurrences, without omissions. Classic action/widget ownership, visibility
restoration and Plus suppression passed. The OpenSCAD external-executable notice
remains; toolbar coverage does not certify external CAD/CAM/FEM executables.

Independent prepare/normal shutdown and restart processes both exited 0. Directional
Selection remained off after restart, while the saved Pocket choice and hidden File/
shown Edit Classic toolbar preferences also survived. Both shortcut targets and
working directories were re-read and verified; the new development shortcut still
points to the retained development executable and the archived reference shortcut
remains intact.

**Validation corrections:** ordinary Qt viewport grabs returned black images. The
existing Windows normal-framebuffer reader was extended to capture an active drag
without changing selection/mouse position and to restore the prior OpenGL context.
Initially releasing that context caused a native release-event exception and left
the standard box tool active; the isolated case and final full suite pass after
the helper correction, with empty final stderr. An isolated capture was blank;
final suite captures were inspected for actual geometry and rectangle feedback.
A legacy Windows PowerShell wrapper lost the completed audit's process exit code;
its inventory assertions passed, and the final audit passed with exit 0 using the
established PowerShell runtime. These were harness corrections, not additional product behavior.

**Delivery/stopping boundary:** this is a validated development increment. No remote
publication or release was performed. Preserve the complete Classic inventory and
continue remaining confirmed Selection/Layers work separately. Remove this task's
generated validation output after the durable record; retain the useful build and
all unrelated profiles/reference payloads.

## TB.2b Complete captions and icon-only unavailable controls — October 11, 2026

**Implementation:** the separate Plus ribbon now keeps unavailable medium/small
controls icon-only, using the existing native forbidden icon with their complete
accessible names and explanatory tooltips. They remain disabled. Available commands
retain their original icons, shared actions and split menus. Large-button and group
captions use literal text with at most two balanced lines; long words retain their
natural width. The ribbon reserves enough height for its content and horizontal
scrollbar, so bottom captions remain visible. This implements the existing confirmed
presentation rules; no new pixel-size specification, operation or geometry behavior
is introduced.

**Build/source checks:** FreeCADPlusScripts synchronization passed in the retained
complete `freecad_1.1.4_context` development tree. All 48 Plus Python files parsed
and match that payload byte for byte. Diff whitespace checks passed. This change
is Python presentation/test code only; the prior full native build remains applicable.

**Native/visual acceptance:** all nine TestPlusToolbars cases passed together in
31.014 seconds, zero failures/errors/skips and normal application exit 0. The new
case requests a 1000 by 760 logical-pixel window and checks the normal font and a
1.5-times font. Actual FEM captions retain their complete text in at most two lines,
fit their rendered width/height and remain above the scrollbar; overflow still
scrolls to the final groups. Modeling placeholders have native icons, disabled state,
tooltips and accessible names. Inspected final narrow/enlarged FEM and Modeling
captures confirm these behaviors. Existing actual arc clicks, remembered choices,
Classic restoration, custom groups, specialized widgets and no-idle-rebuild tests
also passed.

A separate native audit passed all twenty registered workbenches after the shared
layout changes: the same 240 toolbar-group instances and 1,169 per-workbench command
occurrences as TB.2a, no missing commands or widget controls, and preserved Classic
parents/actions/visibility. These repeated common groups are not unique command totals.
An OpenSCAD external-executable-not-found notice was recorded; it did not affect
workbench/toolbar inclusion and this audit does not certify external CAD/CAM solvers.
Independent preference restart was already validated in TB.2a and was not repeated
for this presentation-only change.

**Validation corrections:** the first generated test profile had malformed XML;
it was corrected and parsed before the final fresh-profile run. The first caption
assertion incorrectly measured a multiline string as one line; the final check
measures each rendered line and its combined height. Programmatic workbench switches
now explicitly refresh presentation before captures, matching native queued UI refresh.
These were harness corrections; they do not establish pre-existing application faults.

**Delivery:** both shortcut targets and working directories were re-read and verified.
Use `freecad plus 0.1.0.lnk` for the updated development payload. The archived shortcut,
reference build, original workbench source, native toolbar definitions and submodules
remain untouched. No remote publication or release was performed. Task-generated
validation output is removed after this durable record; useful builds are retained.

## TB.2a Complete Classic workbench/toolbar inclusion — October 11, 2026

**Implementation:** All Tools copies the complete ordered native toolbar inventory
into Plus-owned groups, including common/global groups, workbench/global custom
bars, separators, expanded command groups and specialized controls. All registered
workbenches retain mode/tab routes; opening the selector discovers later registrations.
Closing Customize refreshes live changes. Native command/widget factories create
separate workbench selectors and Spreadsheet color pickers without moving Classic
widgets. Icons, native split menus, command state and dispatch remain shared.
Plus combined groups remember stable command IDs across native wrapper recreation.
Original workbench source, baseline build flags, submodule pins, licensing and
Classic toolbar ownership remain unchanged.

**Build:** retained `freecad_1.1.4_context` under the mandated test-builds root;
`cmake --build ... --target src/all data/all --parallel 3` finished all 4,225 steps
with exit 0. This uses the existing MSVC 19.44, Qt 6.8.3/Python 3.12 libpack 3.1.1.3
configuration. The final SpreadsheetGui adapter rebuild and FreeCADPlusScripts
synchronization also passed. No official Python 3.11 binaries were mixed into this
payload. All 48 Plus Python files parsed and match the deployed scripts byte for byte.

**Native acceptance:** eight TestPlusToolbars cases passed together in 24.110 seconds,
zero failures/errors/skips, normal application exit 0. Coverage includes actual
Sketcher dropdown-arrow/menu/icon clicks, last-used icons, editor navigation guards,
Home/tab navigation, independent preferences, Classic contextual restoration,
separate native controls, expanded groups, later-added workbenches, global and live
custom toolbars, and no idle rebuild. Spreadsheet foreground/background selections
changed actual A1 cell colors, each through one native handler dispatch and one
Undo entry; Undo restored state and the originals kept their parents.

A separate native process audited every registered workbench (nineteen plus None).
All passed: no missing commands, missing widget copies, substitute placeholders for
registered commands, or omitted workbench routes. Native action identity, separate
widget class/ownership, original toolbar parents/actions, restored visibility and
Plus suppression were checked. Counts below are per workbench; common groups and
commands recur across rows (240 group instances, 1,169 command occurrences total).

| Workbench | Native/Plus groups | Commands |
| --- | ---: | ---: |
| Assembly | 11 | 53 |
| BIM | 18 | 142 |
| CAM | 13 | 55 |
| Draft | 14 | 96 |
| Fem | 19 | 99 |
| Inspection | 9 | 34 |
| Material | 10 | 35 |
| Mesh | 15 | 66 |
| None | 0 | 0 |
| OpenSCAD | 11 | 47 |
| PartDesign | 13 | 62 |
| Part | 12 | 68 |
| Points | 10 | 40 |
| ReverseEngineering | 10 | 35 |
| Robot | 10 | 44 |
| Sketcher | 16 | 86 |
| Spreadsheet | 10 | 49 |
| Surface | 10 | 40 |
| TechDraw | 19 | 80 |
| Test | 10 | 38 |

**Restart and visual acceptance:** prepare/normal shutdown and a separate restart
both exited 0. The saved Pocket default reappeared in Plus; Classic restored hidden
File and shown Edit toolbars. Inspected Modeling, CAM, Assembly, Draft, FEM, Drawing
and Spreadsheet ribbon captures: original icons and split arrows, named groups,
separate native workbench selector/color widgets and reachable overflow groups.
FEM and Drawing end positions visibly expose the rightmost groups through horizontal
scrolling. These are Qt ribbon captures, not 3D-rendering or every-operation evidence.

**Failures resolved during validation:** a dynamic workbench exposed a stale
QStandardItem wrapper, so the selector now owns plain mode data in a QAbstractListModel.
The combined test then reproduced an invalid captured QAction wrapper with the same
native pointer as the live menu action; remembering native command data fixes selection
persistence without changing shared Qt wrapper infrastructure. The live custom-bar
fixture now explicitly shows its initial native bar before testing visibility restore.
Spreadsheet's legacy test selection API requires integer flags; passing a Qt 6 enum
caused native failures. Using `.value` fixes the test; native editor code is unchanged.
The copied picker is attached/owned directly by its separate native QToolBar.
Final combined, audit and independent-restart runs passed after these corrections.

**Development delivery and limits:** `freecad plus 0.1.0.lnk` still targets this
build's `bin/FreeCAD.exe` with its `bin` working directory, and the target exists.
The archived `FreeCADPlus.exe - Shortcut.lnk` and reference payload remain unchanged.
Restart using the development shortcut to load the complete workbench build.
This closes Classic inventory coverage, not every underlying CAD/CAM/FEM operation,
remaining curated Plus layouts, Selection/Layers, or unfinished Plus-only commands.
No release, deployment or remote publication was performed. Task-generated validation
files are removed after this durable record; the complete build and unrelated saved
profiles/reference builds remain available.

## TB.1 Separate Plus toolbar foundation — October 11, 2026

Historical acceptance below used the earlier partial payload. TB.2a above supersedes
its workbench/widget coverage limits; its original evidence remains recorded.

**Implementation:** Plus owns its layout and widget tree in toolbar_layout.py and
toolbars.py. It copies ordinary native toolbar actions/menus without moving Classic
widgets, duplicating command callbacks or adding shortcut copies. Design has the
six-group Modeling arrangement plus Home/Sketch/Surface/Assembly/Mesh/View and
retained Part/More access. Other registered modes use copied native groups with
Home/Tools/View. File/Edit/Clipboard remain above the ribbon. Mode/tab navigation
uses native workbench activation and protects active tasks/editors. Missing
workbenches are disabled, while all registered workbenches remain selectable.

Native group menus retain Classic right-arrow/main-icon behavior and last-used
choice. Separate Plus combined groups persist their selected command. Primitives
keeps the unimplemented Tab option disabled without changing Classic's menu.
Unimplemented Add Reference Object is disabled. The toolbar preference remains
independent of model and task preferences. A narrowly scoped native guard preserves
Classic logical visibility during existing native workbench setup/save/restore and
Sketcher context operations; ARCHITECTURE owns this contract.

**Build:** FreeCADGui and FreeCADPlusScripts passed in the retained
`test-builds/freecad_1.1.4_context` tree (exit 0; 33 native build steps). Final script
synchronization passed. This required no new dependency or submodule changes.

**Native validation:** final four-case run passed, zero failures/errors/skips,
12.288 seconds, normal process exit 0. Covered real mouse clicks on the native arc
arrow, child menu choice and main icon; exactly one invocation, remembered icon,
unchanged menu contents, Classic/Plus switching inside a live sketch and correct
native contextual toolbars after leaving edit; widget/action ownership; independent
preferences; mode/tab navigation and active-task guard; disabled unavailable
workbenches; preserved native primitive menu with Plus-only disabled Tab; saved
combined-group selection and no idle page rebuilds. Modeling, Sketch and View Qt
widget captures were inspected. This does not claim viewport/framebuffer acceptance.

**Independent restart:** normal close preparation and a second native process both
passed (exit 0). Plus reopened, Pocket remained the selected Extrude-group action,
and switching to Classic restored the saved hidden File and shown Edit toolbars.
No geometry/persistence suites were repeated for this presentation-only change.

**Corrections and limits:** the first event-filter implementation caused a native
access violation on workbench change; it was replaced by a narrow visibility signal
handler and the failed arc case then passed. A later assertion incorrectly expected
Sketcher's context-only Geometries toolbar outside editing. Inspection also exposed
native SaveState persistence under Plus suppression; the opt-in native guard fixes
that path while retaining the native policy branches. The final suite includes both
in-edit and out-of-edit restoration. Logs retain the known missing Std_Measure notices
in this partial development payload; the corresponding ribbon control is disabled.
CAM, Draft/Drawing, FEM, Surface, Assembly and Mesh runtime coverage is not claimed:
this payload registers None, Material, Part, PartDesign and Sketcher only. Full
workbench build coverage, precise remaining tab layouts/sizing, single-widget custom
toolbar controls, Selection/Layers and unfinished Plus operations remain TB.2/separate
operation work. Native menus retain access to original commands.

**Development delivery:** the existing `freecad plus 0.1.0.lnk` was reopened and
verified to target this tree's `bin/FreeCAD.exe`, with its `bin` working directory
and executable present. The archived `FreeCADPlus.exe - Shortcut.lnk` and its
`freecad_plus_2026-10-10_part_types_payload/FreeCADPlus.exe` target were preserved.
Restart through the development shortcut to load the rebuilt native library and
scripts. No release packaging or remote publication was performed. Task-generated
validation output is removed after this durable record; the useful build/profile
outside this task's validation directory is retained.

## Native New Part catalog correction - October 11, 2026

**Owner decision:** New Part creates a Models definition only; Part Tree placement
is a different action. See the evidence ledger and Component Panel specification.

**Reproduction:** native Std_New + Std_Part created an ordinary App::Part without
PlusFormat, leaving both Models and Part Tree empty. Calling the established
component document initializer populated both tabs. The defect was missing native
command integration, not a missing panel refresh.

**Implementation:** Std_New uses the existing component initializer in both UI
presentations, preserving the separately confirmed Part001/initial-instance/Edit
contract. Std_Part uses hierarchy.new_part in component/empty documents, creating
one uniquely named definition only. It preserves current Edit/selection and creates
no occurrence or temporary unused-edit row. External editing targets the defining
file's catalog and Undo stack. Empty native files initialize a frame plus unused
definition atomically. Nonempty legacy files retain native ownership; implicit
migration is not part of this correction. The full storage chooser and separate
placement task remain unfinished. ARCHITECTURE owns the technical boundary.

**Build:** FreeCADGui and FreeCADPlusScripts passed, exit 0, retained
`test-builds/freecad_1.1.4_context`. Native build log ended at 144.848 seconds.
A command quoting error was corrected before compilation; no application defect.
The completed test script was then deployed with FreeCADPlusScripts only.

**Acceptance:** three focused native cases passed on the first test run in 3.095
seconds (process exit 0, 8.23 seconds). Covered actual Std_New/Std_Part entry points,
Plus and Classic, automatic Part001, repeated unique definitions, Models refresh,
unchanged instance count/Edit/object identities, one-step Undo/Redo, empty native
initialization, external source-owned creation and Undo, and existing legacy
ownership preservation. Independent reopen passed in 5.14 seconds, exit 0: exact
object identities, three Models definitions, and only the original Part Tree
instance. Logs contain the already-known Std_Measure notices. No unrelated geometry
or operation suites were repeated. All scoped acceptance checks are complete.

**Development delivery:** modified Python sources parse and match the retained
payload; native source line endings and whitespace were checked. The reopened
`freecad plus 0.1.0.lnk` targets that build's bin/FreeCAD.exe with bin working
directory; the old shortcut remains unchanged. Restart using the current shortcut
and create a new document to use this corrected path. Existing nonempty legacy
files still require their separately scoped conversion flow. No release package
was created. Task-owned `g1_component_creation` artifacts are removed after this
record. Stop; next implementation is the separately scoped placement workflow or
remaining normal component-document integration, only when requested.

## Components above Properties follow-up - October 11, 2026

**Authority and implementation:** the owner explicitly places Components at the
left top with Properties below. The presentation controller establishes a vertical
left dock split on Plus startup, return from Classic, or a changed native property
dock. Routine workbench refreshes do not repeat docking or resize the split.
Both combined and independent native property layouts use their existing editor.

**Build and bounded check:** FreeCADPlusScripts deployment passed (exit 0).
One isolated native process passed all four placement checks in 7.50 seconds,
exit 0: combined startup, PartDesign workbench switch, Classic-to-Plus return,
and independent Property view. Both docks were visible, in the left dock area,
aligned at the same width and vertically separated rather than tabbed. At startup
Components occupied y=124..397 and Properties y=402..818; workbench activation
retained the exact geometry. No unrelated geometry suites were repeated.

**Delivery:** source syntax and payload byte equality checked; the existing
`freecad plus 0.1.0.lnk` still targets this retained development build and bin working
directory. The archived shortcut remains unchanged. Restart the application from
the current shortcut to load the correction. This is development build delivery,
not a separate release. Validation artifacts in `g1_components_dock_order` are
removed after recording these results. All scoped checks passed; stop here.

## G1.6d Independent Classic/Plus UI sections - October 11, 2026

**Authority:** direct owner instruction, recorded in the [evidence ledger](ui-ux-specs/EVIDENCE_AND_DECISIONS.md#independent-classic-and-plus-ui-sections---october-11-2026).
Three independent dropdowns lead General/Application: model/components, toolbars,
and task-panel workflows. All default to Plus. This supersedes the developer-only
startup boundary. Both presentations share the updated backend; toolbar/task Plus
presentations start from Classic definitions and are redesigned later.

**Implementation:** native General preferences persist the three choices. InitGui
installs an event-driven presentation controller. Plus shows Components and keeps
the native property editor; Classic restores the native tree. Both combined and
independent native tree/property layouts are handled. Components has a normal
Panels-menu toggle. Hiding or switching its managed dock retains backend observers,
Edit context and active tasks. Workbench changes restore its menu availability;
there is no idle polling. Toolbar/task options share the existing native command
and task definitions initially, avoiding a second callback/modeling engine.

Pad and Pocket already route to the same native FeatureExtrude engine with their
additive/subtractive options. Existing component admission rules remain independent
of presentation. This increment preserves that route; it does not claim a completed
consolidated Plus Extrude task or all future Classic adapters. The [technical
contract](ARCHITECTURE.md#independent-ui-presentations-g16d) records the boundary.

**Build:** FreeCADGui + FreeCADPlusScripts passed, exit 0, 207.42 seconds, in the
retained `test-builds/freecad_1.1.4_context` tree. Original native source line endings
were retained. Later changes needed only script deployment; no native corrective
build was required.

**Bounded validation and corrections:** the first harness looked for Preferences
before it was ready and left its modal call waiting. Only that recorded test PID
was stopped after 55.39 seconds; this is not an application crash. Dialog discovery
now uses top-level widgets and a finite readiness retry. The four-case run then took
8.399 seconds (native exit 0, 13.09 seconds overall): startup/defaults/Cancel, all
eight combinations and Apply/persistence passed; the task test used a direct Length
assignment that the native dialog replaced on acceptance. It now sets the actual
length field. The affected task case and persistence fixture passed in 4.816 seconds
(native exit 0, 9.52 seconds). No production correction was needed for those failures.

Source review identified the existing independent tree/property layout as a second
native tree presentation. The controller now also hides/restores that standalone
tree without hiding Properties. Its one focused case passed in 2.800 seconds
(native exit 0, 7.44 seconds). All five acceptance groups have passed; completed
unrelated geometry suites were not repeated.

Covered normal Plus startup, actual Preferences row order/text/defaults, Cancel,
Apply, mixed settings, all eight combinations, unchanged object IDs/Undo/Edit and
toolbar command identities, menu close/reopen, workbench changes, both native tree
layouts, and live native Pad/Pocket tasks across mode switches. The cylinder and
pocket volumes were 20*pi and 19.5*pi; Pocket Undo/Redo and Reference refusal in both
presentations passed. The actual Application-group capture was visually inspected:
three aligned dropdowns precede Theme and existing settings; no clipping. The capture
shows the cancelled Classic draft; default Plus values were separately asserted.

Independent restart passed, native exit 0, 5.45 seconds: Classic/Plus/Classic choices
persisted, saved object identities and feature links survived, and increasing the
pocket depth to 3 recomputed the valid model to 19.25*pi. Final logs retain known
Std_Measure notices. No long-session jitter or complete Group 1 acceptance is claimed.

**Development delivery:** reopened both desktop shortcuts. `freecad plus 0.1.0.lnk`
points to the rebuilt `freecad_1.1.4_context/bin/FreeCAD.exe`, with that bin directory
as its working directory. The old `FreeCADPlus.exe - Shortcut.lnk` still points to
`freecad_plus_2026-10-10_part_types_payload/FreeCADPlus.exe`. Both targets exist;
no shortcut or owner settings were changed during validation. The new shortcut now
loads automatic UI-mode integration on its next launch. No separate release package
was created. Earlier manual-activation-only delivery notes below are historical.

**Final checks:** all 45 Plus Python scripts parse and match the retained payload;
UI XML parses; original native LF/CRLF choices are retained and whitespace passes.
Test mode acceptance skips outside an explicitly isolated PLUS_TEST_DIR. The final
test guard/docstring-only edits were deployed and syntax checked; runtime work is
complete. Task artifacts `g1_ui_modes` are removed after recording durable results.


**Publication:** source/acceptance checkpoint
`8cbfa2cad86b8c0f4f00e7c156e71a65d7c5a023` pushed to
origin/codex/freecad-1.1.4-baseline; exact remote revision verified. Development
shortcut delivery is verified above; no separate release package. This publication
record is a separate documentation commit.


## Separate development shortcut - October 11, 2026

At the owner's explicit request, created desktop `freecad plus 0.1.0.lnk` targeting
`C:/Users/GAMING-PC/Documents/_temp/freecad/test-builds/freecad_1.1.4_context/bin/FreeCAD.exe`,
with the same `bin` directory as its working directory. Reopened the saved shortcut
and verified both paths and executable existence. The original desktop
`FreeCADPlus.exe - Shortcut.lnk` still targets the archived fork; its SHA256 was
identical before and after creation. Preserve that link/build for future reference.

This is access to the latest development executable and deployed G1.7b3t
implementation, not a new package or Group 1 completion. No executable rebuild or
additional runtime test was performed for this shortcut-only request. The component
panel remains explicitly enabled; this direct executable shortcut adds no startup
macro or automatic activation. Current shortcut instructions now preserve both links.


## G1.7b3t Split/join property-editor admission - October 11, 2026

**Authority and scope:** applies the owner's Reference prerequisite and existing
edited-component ownership contract to native property input editing. No new design
choice or operation workflow was needed. Tree drop/replacement is a separate entry
point and remains next. See the [technical contract](ARCHITECTURE.md#splitjoin-property-editor-admission-g17b3t).

**Implementation:** the existing native link-dialog/property-item preflight uses an
explicit mapping of seven upstream Python proxy types and eleven input properties:
Fragments/XOR/Connect Objects, Slice Base/Tools, Embed/Cutout Base/Tool and generated
CompoundFilter Base/Stencil. It checks additions before mutation, keeps the dialog
open on refusal, permits removal, and checks every selected target before any
multi-feature write. Only local inputs in the edited definition's defining file
are supported. Legacy documents bypass the Plus import; unrelated Python feature
properties retain native behavior. Native algorithms and dependency links remain.

**Build:** FreeCADGui + FreeCADPlusScripts passed, exit 0, 153.62 seconds, using the
retained `test-builds/freecad_1.1.4_context` tree. No production corrections or
additional native builds were needed after this build.

**Harness corrections and bounded runs:** the initial six cases ran in 25.089
seconds (native exit 0, 30.09 seconds overall): four passed, two stopped on harness
issues. An accepted dialog may already be destroyed, so its lifetime check was
corrected. The replacement fixture now preserves the replaced box's offset, avoiding
an unintended empty XOR. A two-case rerun took 9.662 seconds (native 14.55 seconds)
and exposed missing property-click transaction setup and an unopened Base editor.
The new tests now click the actual property cell and explicitly finish its native
transaction before Undo; their unrelated-feature fixture uses an ordinary local
input rather than a nested Body feature. Four affected new cases then took 24.257
seconds (native 28.91 seconds): two passed, while the two Base-editor cases exposed
a category/property naming collision. Source inspection confirmed the default
category is also called Base. The helper now selects only an editable property row.
This was test-harness work, not repeated unrelated regression or a product redesign.

**Final acceptance:** all six planned cases have passed: two original Compound
regressions from the initial run, two context/refusal cases from the corrected
four-case run, and the final two cases after the Base-row fix. That last run had
zero failures/errors/skips, 42.339 seconds (native exit 0, 46.95 seconds overall).
The complete eleven-property case tests refusal without state mutation, continued
acceptance in the same dialog, valid geometry, retained ownership, Undo/Redo and
save. Other cases cover Excluded and unsupported Full Component input; file/wrong
Edit refusal; removal outside component Edit; atomic multi-feature rejection;
legacy list/single/filter properties; and unrelated Python feature bypass. The
existing Compound dialog and legacy checks passed without production changes.

Independent fresh-process reopen/source-edit passed, native exit 0, 6.58 seconds.
All saved object identities, edited input links and owners survived. Increasing
local box heights from 4 to 6 recomputed all eleven valid results to 1.5 times their
saved volumes with unchanged solid counts. Runtime checks stop here. Final logs
retain the known Std_Measure notices. Earlier harness runs also produced editor
activation notices and one scoped-link warning from the superseded Body fixture.
No warning-free claim is made.

**Limits:** these are actual native Qt property dialogs, with API-driven selection
and new-case property-cell mouse activation. No tree drag/replacement coverage,
raw Python assignment interception, new Add Reference Feature workflow, owner
package or shortcut delivery is claimed. Group 1 remains incomplete.

**Final checks:** all 43 Plus Python scripts parse and match the development
payload byte-for-byte. All 126 local links in changed Markdown resolve; whitespace
checks pass. The native edited file retains its original Git LF line endings.
Task artifacts `g1_7b3t_split_properties` are removed after recording these results.
Useful builds remain; no additional runtime work.


**Publication:** source/acceptance checkpoint
`3d6e6ddfdfa73ca2866bc8108ed2333f0ed59bac` pushed to
origin/codex/freecad-1.1.4-baseline; exact remote revision verified. No release,
owner package or shortcut delivery. This publication record is a separate docs commit.


## G1.7b3s Split/join creation integration - October 11, 2026

**Authority:** applies the owner's explicit Reference prerequisite and existing
component feature/History ownership contract. No new design choice was required.
See the [technical contract](ARCHITECTURE.md#splitjoin-creation-integration-g17b3s).

**Implementation:** Boolean Fragments, Slice to Compound, Slice Apart, XOR, Connect,
Embed and Cutout check unresolved occurrence context before a transaction. Accepted
local native results belong to the edited definition; inputs stay owned there.
Slice Apart owns its intermediate Slice and individual native filters directly.
Legacy behavior, native geometry algorithms and Abort/Continue dialogs remain.

**Build and correction:** PartScripts + FreeCADPlusScripts deployment passed in the
retained `test-builds/freecad_1.1.4_context` tree, exit 0, 8.08 seconds. No native
compilation was needed. The initial five native cases took 19.022 seconds (process
exit 0, 23.67 seconds overall): four passed and Slice Apart failed validation.
A targeted diagnostic took 2.106 seconds (process 6.70 seconds) and established
that the generated pieces had the intended owner but duplicate entries within its
Group. Source inspection identified native batch insertion expanding overlapping
coordinate-system links before membership was updated. Sequential native insertion
corrected this; an explicit unique-membership assertion remains. Script deployment
passed after correction. Temporary console-variable cleanup also tolerates an empty
result list; that cleanup-only adjustment was inspected and redeployed.

**Final validation:** all five focused cases have passed: two unaffected initial
cases plus the three ownership/Abort cases rerun after correction, zero failures,
errors or skips, 9.427 seconds (native exit 0, 14.00 seconds overall). Covered all
seven commands' Reference/Excluded/unsupported foreign and file-Edit refusal before
mutation; accepted occurrence-qualified inputs; valid expected volumes and solid
counts; source/result ownership and History; source hiding; Undo/Redo; forced native
Abort rollback including nested Slice Apart; and ordinary legacy policy bypass and
Slice Apart grouping. Earlier Boolean/Compound tests were not repeated.

Independent fresh-process reopen/source-edit passed, native exit 0, 6.19 seconds.
Exact saved object identities, links and owners survived. Raising both input box
heights from 4 to 6 recomputed all six core results to 1.5 times their original
volumes with unchanged solid counts. Slice Apart filters remained valid and their
combined volume changed from 64 to 96. Final logs contain the existing Std_Measure
notices; duplicate-child notices from the failed initial run are absent after the
correction. No warning-free or pointer-driven interaction claim is made.

**Limits and stop:** this covers command creation only. Later split/join property
input edits remain next, and other consumers remain unfinished. Same local-input /
defining-file support boundary as the preceding increments. No reference promotion,
raw assignment hook, owner package, shortcut update or Group 1 completion is claimed.
Runtime work stops here. All 43 Plus scripts and the three changed Part scripts
parse and match the retained development payload byte-for-byte. All 124 local links
in changed Markdown resolve, and whitespace checks pass. Task validation artifacts
`g1_7b3s_split_join` are removed after recording these results; useful builds remain.


**Publication:** source/acceptance checkpoint
`6416f489b13181e13986765c8c92150a58d442ac` pushed to
origin/codex/freecad-1.1.4-baseline; exact remote revision verified. No release,
owner package or shortcut delivery. This publication record is a separate docs commit.


## G1.7b3r Compound link-edit admission - October 11, 2026

**Authority:** applies the confirmed Reference prerequisite and component ownership
contract to existing native Compound inputs. No new operation workflow, reference
promotion or cross-component transfer decision is inferred. See the
[technical contract](ARCHITECTURE.md#compound-link-edit-admission-g17b3r).

**Implementation:** native Compound drop, replacement and Links-property additions
preflight the actual inputs and edited owner. Qualified drops preserve occurrence
context; tree replacement checks that context before its identity-only mutation.
Component compounds force drop-only behavior to retain input ownership. The property
editor checks every selected target before writing any, and its dialog stays open
when admission fails. Removal/reordering does not admit new geometry and bypasses
the addition check. Other property types and legacy behavior remain unchanged.

**Build and corrections:** initial PartGui + FreeCADPlusScripts build passed,
395.88 seconds. Pre-runtime review found that tree replacement lost occurrence
context; its preflight was added and an incremental build passed, 115.55 seconds.
Both used the retained `test-builds/freecad_1.1.4_context` tree.

The initial six native cases ran in 18.286 seconds (native exit 0, 23.17 seconds
wall time): four passed; two failed. The drop case exposed the native extension's
transfer permission despite the base provider's default; component Compound now
explicitly overrides that permission while preserving legacy behavior. The removal
case exposed SubObjectT equality comparing a cached label that picker references
do not populate. A single targeted diagnostic (5.159 seconds, native 10.00 seconds)
confirmed the same target/input identities; admission now compares stable document,
object and subpath identity. Diagnostic instrumentation was removed. The corrective
build passed, exit 0, 289.12 seconds. No further production correction was needed.

**Final validation:** all six focused cases have passed: the two unaffected cases
from the initial run plus four affected cases rerun after correction, zero failures/
errors/skips, 10.685 seconds (native exit 0, 15.56 seconds overall). Covered
Reference/Excluded occurrence rejection, a shared source through a different
Reference occurrence, unsupported foreign input, missing/wrong Edit, drop-only
ownership, native replacement, cleanup, actual Links-dialog refusal/continuation/
removal, atomic multi-property refusal, legacy bypass/transfer behavior, Undo/Redo
and save. Previous creation/Boolean/Section tests were not repeated.

Independent fresh-process reopen/source-edit passed, native exit 0, 5.31 seconds.
Exact identities, source/result owners and ordered Links survived; changing the
added source height from 4 to 6 recomputed the valid two-solid Compound from volume
128 to 160. Runtime work stops here. Logs contain the existing Std_Measure notices
and one Qt `edit: editing failed` notice when the harness requests editing an already
open property editor; its actual dialog continuation/removal assertions passed.
No claim of warning-free logs.

**Limits:** native drop/replacement hooks are exercised through their GUI Python
APIs; no end-to-end pointer drag is claimed. Property editing uses the actual Qt
editor/dialog. This GUI consumer boundary does not hook raw Python assignments,
file restoration or recompute. Same local-input/defining-file support limit as
Compound creation; other geometry consumers remain unfinished. No owner delivery.

**Final checks:** all 43 Plus Python scripts parse and match the retained development
payload byte-for-byte; 122 local links in changed Markdown resolve; whitespace passes.
Task artifacts `g1_7b3r_compound_links` were removed after recording the results.
Useful builds remain. No additional runtime work. Before publication, three native
files' original Git LF endings were restored to remove checkout-induced formatting
churn; code text was unchanged. Other native files retain their original CRLF.

**Publication:** source/acceptance checkpoint
`0dae6b5743f924e85489f52b95a6480806a09e10` pushed to
origin/codex/freecad-1.1.4-baseline; exact remote revision verified. No release,
owner package or shortcut delivery. This publication record is a separate docs commit.

## G1.7b3q Part Compound creation integration - October 11, 2026

**Authority:** applies the owner's explicit Reference prerequisite and confirmed
component-owned feature/History contract. No new operation workflow or design
decision was required. Existing compound dependencies are not component ownership.

**Implementation:** Part_Compound checks the complete unresolved selection before
native normalization and transaction creation. The component path creates its
Part::Compound in the edited definition, retaining original source ownership,
ordered/deduplicated Links and the native shape algorithm. Native source hiding and
appearance propagation remain in ViewProviderCompound. Ordinary legacy creation
bypasses Plus policy and retains its upstream behavior. See the
[contract](ARCHITECTURE.md#part-compound-integration-g17b3q).

**Build:** one PartGui + FreeCADPlusScripts build passed in retained
`test-builds/freecad_1.1.4_context`, exit 0, 265.42 seconds. No corrective source,
build or test-harness changes were needed after the build began.

**Validation:** four focused native cases passed first run, zero failures/errors/
skips, 11.020 seconds; native exit 0, 16.05 seconds overall. Covered atomic rejection
of Reference/Excluded, unsupported foreign Full Component input and missing Edit;
accepted occurrence-selected inputs with repeated face selections; ordered unique
Links; retained source and result ownership; History order; native input hiding;
Undo/Redo; save; unused-model single-input creation; and unchanged legacy behavior
with Plus preflight explicitly bypassed. The previous Boolean/Section cases were
not rerun. Native logs contain only the existing Std_Measure notices alongside
normal startup output.

Independent fresh-process reopen/source-edit passed, native exit 0, 6.31 seconds.
Exact document identities, ownership and ordered Links survived. The two-solid
compound retained volume 128; increasing one source box's height from 4 to 6
recomputed a valid two-solid compound with volume 160. Runtime checks stop here.

**Limits:** this covers command creation only. Existing-compound link edits and
drag/drop require their own intake integration. The same local-input/defining-file
support limit as G1.7b3o remains. No cross-component transfer/copy policy, automatic
reference promotion, new Compound workflow or complete consumer coverage is implied.
No manual visual acceptance, owner package or desktop shortcut delivery.

**Final checks:** all 43 Plus Python scripts parse and match the retained payload
byte-for-byte; 120 local links in changed Markdown resolve; whitespace passes.
Task artifacts `g1_7b3q_compound` were removed after recording these results. Useful
builds remain. No further runtime work.

**Publication:** source/acceptance checkpoint
`abcfa2a26008347147ece76ca2be30e50da7925b` pushed to
origin/codex/freecad-1.1.4-baseline; exact remote revision verified. No release,
owner package or shortcut delivery. This publication record is a separate docs commit.

## G1.7b3p direct Part Section integration - October 11, 2026

**Authority:** applies the owner's confirmed Reference prerequisite and the existing
component-owned feature/History contract. No new design choice or operation
workflow was needed. The direct command had its own result creation path, separate
from the previously guarded dialog and Boolean commands.

**Implementation:** Part_Section checks unresolved inputs before transaction
creation. Component files reuse BOPFeatures.make_section to preserve source
ownership and own the new native result in the edited definition. The base shape's
line material is retained. Ordinary legacy files execute the original command body,
including its parenting. The shared component-document probe was factored out of
the existing bridge without policy changes. See the
[contract](ARCHITECTURE.md#direct-part-section-integration-g17b3p).

**Build:** one PartGui + FreeCADPlusScripts build passed in retained
`test-builds/freecad_1.1.4_context`, exit 0, 251.59 seconds. No corrective native
build was needed. Before the first runtime run, the test's appearance assertion
was refined to compare actual material color values, with a distinctive base color;
that test script was copied to the retained payload. No production correction.

**Validation:** four focused native cases passed first run, zero failures/errors/
skips, 7.767 seconds; native exit 0, 12.58 seconds overall. Covered Reference/Excluded
and missing-Edit rejection with unchanged state, owned native Section dependencies,
History order, source visibility, line-color inheritance, Undo/Redo and save, the
existing dialog's Section Apply/Undo, and unchanged legacy parenting/policy bypass.
The previous Boolean cases were not rerun. Logs contain the existing Std_Measure
notice. The legacy grouped-input probe also emitted the native link-scope warning
for its unparented Section referencing features inside LegacyPart; this unchanged
legacy behavior is preserved, not claimed fixed by the component integration.

Independent fresh-process reopen/source-edit passed, native exit 0, 5.47 seconds.
Exact identities, source/result ownership and native Base/Tool links survived.
The section of a 4 x 4 box at z=2 retained length 16; changing the source length to
3 recomputed a valid section of length 14. Runtime checks stop here.

**Limits:** same supported local inputs/defining-document destination as G1.7b3o.
No cross-component transfer/copy policy, new geometry algorithm or complete consumer
coverage. Compound/split/join and direct exporter/view-output integration remain.
No manual visual acceptance, owner package or shortcut delivery.

**Final checks:** all 43 Plus Python scripts parse and match the retained payload
byte-for-byte; 118 local links in changed Markdown resolve; whitespace passes.
Task artifacts `g1_7b3p_section` were removed after recording these results. Useful
builds remain. No further runtime work.

**Publication:** source/acceptance checkpoint
`e6b3183c69808957c2e889bc3ebd0cdd4eef9e41` pushed to
origin/codex/freecad-1.1.4-baseline and exact remote revision verified. No release,
owner package or shortcut delivery. This publication record is a separate docs commit.

## G1.7b3o core Part Boolean eligibility and ownership - October 11, 2026

**Authority:** the latest explicit in-chat Reference prerequisite and the confirmed
component contract require eligible inputs and component-owned sketches/features/
geometry. No new owner operation workflow is inferred. Inspection found that native
BOPFeatures removes inputs from their parents; treating its Base/Tool dependencies
as ownership would leave component content outside the established ownership graph.
The local component path now preserves those inputs and owns the result explicitly.

**Implementation:** Cut/Common/Fuse preflight unresolved selections before shape
checks/transactions; the Boolean dialog checks actual list inputs before Apply.
The shared Reference/Excluded policy, explicit Edit requirement and current local
ownership support boundary are enforced by require_part_boolean_inputs. BOPFeatures
also preflights before object creation, preserves input containers, hides consumed
inputs and adds the native result to the edited definition. Legacy files retain
the upstream service behavior. See the
[contract](ARCHITECTURE.md#part-boolean-eligibility-and-ownership-g17b3o).

**Build:** one PartGui + PartScripts + FreeCADPlusScripts build passed in retained
`test-builds/freecad_1.1.4_context`, exit 0, 433.83 seconds. CMake regeneration also
rebuilt generated resources and GUI dependencies. No corrective build or source
correction was required after runtime began. No owner delivery.

**Validation:** all four focused native cases passed first run, zero failures/errors/
skips, 11.180 seconds; native exit 0, 16.16 seconds overall. Covered Reference and
Excluded mixed command input refusal, missing Edit, unchanged identities/ownership/
visibility/Undo on refusal, accepted Cut/Common/Fuse with expected volumes, preserved
input containers and History, native Undo/Redo, dialog foreign-input refusal followed
by successful local Apply, and legacy command/dialog bypass. The ordinary legacy
checks assert the Plus policy is never called.

Independent fresh-process reopen/source-edit recompute passed, native exit 0,
5.59 seconds. Exact object identities and ownership survived; all three saved native
results retained expected volumes, and increasing both input heights from 4 to 6
produced valid results at 1.5 times each original volume. Runtime validation stops
here. Logs contain the existing Std_Measure startup notice.

**Limits:** this supported path requires owned local inputs and a result in the
edited defining document. Cross-component bare catalog inputs and foreign source
routing through an importing assembly are refused, not given invented transfer/copy
semantics. The dialog supports native section creation through the same service,
but its Section mode was not independently exercised. Direct Part_Section and other
compound/split/join consumers remain separate work. No manual visual acceptance or
claim of complete Reference enforcement, Group 1 completion, or owner delivery.

**Final checks:** all 43 Plus Python scripts and BOPFeatures parse and match the
retained development payload byte-for-byte; 161 local links in changed Markdown
resolve; whitespace passes. Task artifacts `g1_7b3o_part_boolean` were removed after
recording these results. Useful development builds remain. No further runtime work.

**Publication:** source/acceptance checkpoint
`eae09d917762147a5ee65f744960055e36a55c03` pushed to
origin/codex/freecad-1.1.4-baseline and exact remote revision verified. No release,
owner package or shortcut delivery. This publication record is a separate docs commit.

## G1.7b3n PartDesign Boolean input admission - October 11, 2026

**Authority:** the owner's latest in-chat statement requires Add Reference Feature
in the active component's History before any use of Reference geometry. Rechecked
C10's latest related chat; no newer owner decision changes this rule or settles
Full Component tool transfer. This increment implements eligibility at existing
Boolean intake, without inventing that ownership policy or a new operation workflow.

**Implementation:** PartDesign_Boolean checks the entire unresolved selection and
active consumer before opening a transaction or calling native addObjects. Its
TaskBooleanParameters Add picker checks the original selection event before Body
resolution or mutation, retaining occurrence-specific Reference/Excluded state.
Refusal preserves IDs, tool ownership, list, visibility and transaction; Add remains
active. Removal bypasses admission as cleanup. Ordinary legacy documents bypass
the component policy. See the [contract](ARCHITECTURE.md#boolean-input-admission-g17b3n).

**Build:** one PartDesignGui + FreeCADPlusScripts build in retained
`test-builds/freecad_1.1.4_context` passed, exit 0, 814.19 seconds. CMake regeneration
rebuilt generated resources and GUI/workbench dependencies as well as the two
changed native files. It progressed within its 900-second deadline; no restart or
corrective build was needed. This is a development payload, not owner delivery.

**Validation:** six native cases passed on their first run, zero failures/errors/
skips, 14.145 seconds; native exit 0, 21.44 seconds including startup/shutdown.
Four new cases cover direct Reference and Excluded command rejection, mixed-batch
atomicity, forbidden shared occurrences, missing Edit context, empty-selection
Cancel, original-occurrence picker refusal, subsequent owned-tool acceptance,
removal cleanup and legacy command/picker bypass. Two affected ownership cases
confirm accepted Boolean geometry/History, Undo/Redo, save and Cancel restoration.

Independent fresh-process reopen/source-edit recompute passed, native exit 0,
5.83 seconds: exact identities, tool ownership, History, Body Tip and volume were
retained; changing the tool recomputed the valid Boolean to its expected new volume.
Logs contain the existing Std_Measure startup notice and the expected Reference
rejection message. No repeated runtime tests or visual capture were necessary.

**Limits:** PartDesign command-start and Add-picker intake only. No blanket claim
for all geometry consumers, direct Python property edits, existing dependency
rewrites, Part-workbench Boolean commands or the future Add Reference Feature
workflow. Native same-component ownership and existing legacy behavior remain.
Foreign Full Component tool transfer/copy remains a separate design question.

**Final checks:** all 42 Plus Python files parse and match the retained development
payload byte-for-byte; all 158 local links in changed Markdown resolve; whitespace
passes. The exact task validation directory `g1_7b3n_boolean_inputs` was removed
after recording durable results. Useful development builds remain. Stop here.

**Publication:** source/acceptance checkpoint
`751e77cbb2b246fe618b8ec8b09bb702e065a81b` pushed to
origin/codex/freecad-1.1.4-baseline and exact remote revision verified. No release,
owner package or shortcut delivery. This publication record is a separate docs commit.

## G1.6c6 Models file import - October 11, 2026

**Authority:** reread C09's original October 9 owner records: 14:03:43 UTC permits
importing files into an externally edited component's defining file; 19:00:28 UTC
separates importing a catalog into Models from placing components. Nested file
catalogs and immediate cycle rejection are confirmed. The menu wording/location
is a disclosed implementation choice. The new in-chat Reference prerequisite is
recorded separately in the evidence ledger, Component Panel and Task Panel specs;
it does not change this independent import action.

**Implementation:** Import Models from File is available on Models rows and its
background. The chooser names the target defining file. It uses the existing
saved-file/identity/cycle preflight and native import transaction. Closed sources
load hidden; the edited tab/context, domestic IDs and Part Tree placements remain.
External Edit imports into its own defining file. Cancel, duplicate import and
refusal create no transaction; native Undo/Redo belongs to the importing file.
Expected malformed archive/file errors are shown as panel feedback. Failed loads
close only documents newly opened by that attempt. See the
[contract](ARCHITECTURE.md#models-file-import-g16c6).

**Build:** FreeCADPlusScripts passed in retained
`test-builds/freecad_1.1.4_context`, exit 0, 59.11 seconds including configuration.
This is a Python-only increment; no native C++ rebuild or owner delivery.

**Validation:** five distinct native cases are complete, zero skips. Initial run:
one affected Rename menu regression passed; four new import cases timed out because
the test driver used selectFile before the visible chooser's directory model was
ready. Five cases, 63.887 seconds; native exit 0, 71.95 seconds overall. Corrected
the driver to enter the filename field and reran only the four unfinished cases:
three passed; one encountered an identity mismatch in a stale generated nested
fixture from the first run. Four cases, 18.968 seconds; native exit 0, 25.09 seconds
overall. Removed only that case's generated folder and reran it: passed, 4.709
seconds; native exit 0, 11.11 seconds overall. Neither correction required a
production change or another build; the corrected test script was copied to the
retained payload.

Covered actual Qt menus/chooser, closed nested catalogs without extra views,
unchanged IDs/placements/Edit, owning-file Undo/Redo, external unused Edit import,
Cancel, duplicate import, circular import refusal, stale editing context and invalid
archive feedback. Independent fresh-process reopen of both saved domestic and
externally owned catalog fixtures passed, native exit 0, 8.38 seconds. Exact domestic
and source identities and nested catalog ownership survived. Runtime checks stop
here. Native logs contain the existing Std_Measure startup notice.

**Limits:** accepts saved .cadprt catalogs, not arbitrary legacy-file conversion or
placement. No Add Component dialog, source relocation, new save UI or owner build.
Full Reference eligibility and Group 1 remain incomplete. Native chooser behavior
was exercised with Qt's non-platform dialog for deterministic automation; no manual
visual acceptance or platform shell-dialog coverage is claimed.

**Final checks:** all 41 Plus Python files parse and match the retained development
payload byte-for-byte. All 161 local links in changed Markdown resolve; whitespace
passes. Task artifacts `g1_6c6_import` were removed after recording the results;
the useful development build is retained. No further runtime work.

**Publication:** source/acceptance checkpoint
`6eda0296fcd867d61f77cbacafac99e8521afaca` pushed to
origin/codex/freecad-1.1.4-baseline and exact remote revision verified. No release,
owner package or shortcut delivery. This record is a separate documentation commit.

## G1.6c5 component definition Rename - October 11, 2026

**Authority:** reread the original C09 owner message of October 9, 18:52 UTC:
Part001 is an ordinary component that can be renamed, removed or deleted. The
confirmed Models contract requires names unique within a defining file, allows equal
names in separate files and assigns external edits to their source. The latest
related chat has no newer Boolean ownership decision. Rename is independent of that
pending question. Its menu placement is a disclosed implementation choice, not a
recovered exact owner menu layout.

**Implementation:** Models/Part Tree and the unused row expose Rename; the dialog
states that the name applies to all instances. hierarchy.rename_definition writes
only the defining object's Label in one defining-file transaction. Native names,
IDs, links, placements and geometry remain. Empty/duplicate/read-only names are
refused; unchanged names/Cancel do not create Undo. Dialog acceptance rechecks tab,
identity, catalog availability, current label and native task/transaction state.
Existing observers refresh shared rows and component window titles. See the
[contract](ARCHITECTURE.md#definition-rename-g16c5).

**Build:** FreeCADPlusScripts passed in the retained
`test-builds/freecad_1.1.4_context`, exit 0, 38.86 seconds including configuration.
Python-only increment; no native C++ rebuild or owner package/shortcut delivery.

**Validation:** initial native run: 5 cases, 4 passed and 1 failed status observation,
zero errors/skips, 9.900 seconds; native exit 0, 14.44 seconds including startup/
shutdown. Shared Part001 rename, stable rows, unchanged editing context/geometry/IDs,
one-step Undo/Redo, external defining-file edits, equal names in different files,
Cancel/unchanged/invalid/read-only checks and the existing window-title/no-polling
regression passed. The stale-dialog case preserved the concurrent name correctly;
its expected feedback was cleared by the existing queued observer refresh before the
assertion. The test now captures the rejection when emitted. Reran only that unfinished
case: 1 passed, zero failures/errors/skips, 2.472 seconds; native exit 0, 7.23 seconds
including startup/shutdown. This also completed the native editor guard check. No
production correction or second build was needed. All five distinct cases are complete.

Independent fresh-process reopen passed both domestic and external fixtures: names,
exact identities in the defining/assembly files, shared targets and domestic geometry
were retained. Native exit 0, 5.77 seconds including startup/shutdown. Runtime checks
stop here. Logs contain the existing Std_Measure startup notice.

**Limits:** this is shared definition Rename, not per-instance aliases, file rename,
delete/removal, storage transfer or a new naming convention. Native status feedback
is cleared by subsequent observer refresh as before. Stale-tab/catalog guards are
implemented; their full interaction matrix was not separately exercised. Group 1
remains incomplete and no owner build was delivered.

**Final checks:** all 40 Plus Python scripts parse and match the development
payload byte-for-byte; 123 local file links in changed Markdown resolve; whitespace
passes. Task artifacts `g1_6c5_rename` are removed after recording these results;
the useful development build is retained. No further runtime work.

**Publication:** source milestone `50d9d1c4ab5f6f6eda9c223eae42f8c3df184bf7`
pushed to `origin/codex/freecad-1.1.4-baseline`; exact remote revision verified.
No owner delivery. This increment is complete; stop here.

## G1.7b3m placed external export context - October 11, 2026

**Authority/finding:** checked the latest relevant chat, "Fix component activation
and part," plus the existing confirmed C09 source ownership and C10 Reference-use
rules. No newer cross-component Boolean decision was present. The native export
probe confirmed that an allowed placed external feature failed with "Select a
component occurrence or an owned feature to export": the resolved source file
had no original selection. Initial reproduction: one expected failing case,
3.302 seconds, native exit 0, 8.22 seconds including startup/shutdown.

**Implementation:** geometry.export_objects retains the originating assembly
selection when a selected external feature resolves into its defining file.
Native export dispatch obtains the resolved, deduplicated payload from that
selection and applies the existing require_export checks before options/writing.
Empty source selections never cause export of the source catalog. Ordinary legacy
dispatch and source-owned unused editing retain their existing behavior. See the
[contract](ARCHITECTURE.md#placed-external-export-context-g17b3m).

**Build:** one FreeCADGui/FreeCADPlusScripts build passed in the retained
`test-builds/freecad_1.1.4_context`, native exit 0, 205.56 seconds including
configuration and generated resources. The final added test case was copied into
the script payload before acceptance. No second native build, owner package or
shortcut delivery.

**Validation:** initial reproduction is recorded above. After the fix, three new
external export cases and two affected existing regressions all passed in one run:
5 passed, zero failures/errors/skips, 11.263 seconds; native exit 0, 16.17 seconds
including startup/shutdown. Actual Std_Export, its dialog, exporter options/writer
probe and BREP output exercised allowed external geometry, blocked Reference and
mixed Excluded occurrences, exact object identities, unchanged visibility and Undo,
source-only deduplication, no catalog fallback and bare foreign-member refusal.
Existing active-owned/derived, external-unused and ordinary legacy export passed.
Logs contain intentional eligibility rejection traces, the existing Std_Measure
startup notice and the existing OwnedReferenceResult/Pad scope warning fixture.

Independent fresh-process reopen of the assembly/source pair passed exact IDs in
both files, allowed BREP export with valid expected geometry, and Reference rejection
before writer/options. Native exit 0, 6.17 seconds including startup/shutdown.
Runtime checks are complete; no further tests are required for this increment.

**Limits:** whole-object native selection payload and a BREP-backed exporter probe;
this does not certify every format, occurrence-placement semantics, direct Python
writers, view-image/PDF output or arbitrary mixed-file export workflows. No modeling
operations or ownership policies changed. Group 1 remains incomplete.

**Final checks:** all 39 Plus Python scripts parse and match the development
payload byte-for-byte; 121 local file links in changed Markdown resolve; whitespace
passes. Task artifacts `g1_7b3m_external_export` are removed after recording these
results; the useful native development build is retained. No further runtime work.

**Publication:** source milestone `b9d36924725bc8fcf10907d856e16255605f311c`
pushed to `origin/codex/freecad-1.1.4-baseline`; exact remote revision verified.
No owner delivery. This increment is complete; stop here.

## G1.7b3l legacy Boolean conversion - October 11, 2026

**Authority/finding:** the confirmed C06 editable legacy conversion requirement and
current owner compatibility direction apply. Standalone conversion counted nested
Boolean-owned tool Bodies as independent roots, while Part conversion inspected
only direct Body features. Both rejected otherwise supported native editable graphs.
This work preserves existing authored content and makes no new cross-component
Boolean intake decision. The earlier pending owner question remains unanswered.

**Implementation:** both paths reuse legacy_hierarchy.body_objects and the canonical
document.owned_children structural contract. One outer Body can contain Boolean-owned
tool Bodies; Part/shared-link conversion retains them within the original definition.
Nested scripted features, unsupported/unowned content and independent outer Bodies
remain refused. No geometry algorithm, command/picker, native schema or UI workflow
was changed. See the [contract](ARCHITECTURE.md#legacy-boolean-tool-ownership-g17b3l).

**Build:** FreeCADPlusScripts passed in the retained
`test-builds/freecad_1.1.4_context`, exit 0, 38.86 seconds including configuration.
Python payload only; no native C++ compilation, owner package or shortcut delivery.

**Validation:** four new conversion cases and two affected native Body/Part shared-
link regressions passed first run: 6 passed, zero failures/errors/skips, 5.620 seconds;
native exit 0, 10.88 seconds including startup/shutdown. Checked exact original
names/types/IDs/labels, expressions, authored placements, Boolean Group, Body Tips,
History without Body rows, shared definition identity, editing and one-step Undo/Redo.
Live unsaved source edits were neither converted nor overwritten; source hashes
remained unchanged. Nested scripted features are refused even with explicit fallback;
general linked dependencies do not legitimize unowned geometry and independent root
Bodies remain refused without output. Logs contain expected UUID reassignment on
isolated restore, native scope warnings for deliberately unowned negative fixtures,
and the existing Std_Measure startup notice. No correction or repeated test run.

Separate fresh-process reopen of both converted Boolean fixtures passed exact IDs,
History, ownership, expressions, placements and geometry; changing the source tool's
expression input recomputed valid results with the expected volume increase.
Native exit 0, 5.67 seconds including startup/shutdown. Runtime checks are complete.

**Limits:** representative native Fuse with one nested tool Body, standalone and
inside a shared Part definition. Other Boolean modes, deeper nesting, external
legacy graphs and new cross-component Boolean tool intake are not certified here.
No owner files were converted. Group 1 remains incomplete.

**Final checks:** all 38 Plus Python scripts parse and match the development
payload byte-for-byte; 119 local file links in changed Markdown resolve; whitespace
passes. Runtime validation is closed. Task artifacts `g1_7b3l_legacy_boolean` are
removed after recording these results; the useful development build is retained.

**Publication:** source milestone `82028b9c0a859412cc9286d460cef01f034e959c`
pushed to `origin/codex/freecad-1.1.4-baseline`; exact remote revision verified.
No owner delivery. This increment is complete; stop here.

## G1.7b3k native Boolean ownership prerequisite - October 11, 2026

**Finding/authority:** inspection of native GeoFeatureGroup addObjects showed that
Boolean tools move into the Boolean's ownership group. The component validator
recognized only Part/Body/Origin ownership, so an accepted same-component operation
could leave its tools classified as orphans and prevent save. Reviewed preserved
owner messages C06 (editable sequential feature preservation), C09 (definitions and
ownership), C10/U069 (mandatory promoted Reference features), and the current
backend-Body direction. Checked the latest relevant chat, “Fix component activation
and part,” and preserved owner sources. No explicit Boolean cross-component transfer
policy was found. The disconnected old-computer source remains unavailable.

**Outstanding owner question:** native Boolean tools from a different Full Component
would leave their source definition and change all its instances. Should FC Plus
require an owned linked reference first (recommended), create one automatically, or
allow that transfer? Asked via the conversation's pending clarification. No answer
has been assumed. The same-component ownership prerequisite is independent of it.

**Implementation:** document.owned_children/owned_path own the native traversal
contract, including Boolean-owned tools. Validation and geometry eligibility share
it; general feature dependencies and component links are not ownership. History
places owned tool features before the consuming Boolean and hides Body containers.
Panel selection and native feature Edit use the complete ownership path. No native
operation algorithm, cross-component intake policy or document schema was changed.
See the [contract](ARCHITECTURE.md#native-boolean-ownership-within-a-component-g17b3k).

**Build:** FreeCADPlusScripts payload build passed in the retained
`test-builds/freecad_1.1.4_context`, exit 0, 44.55 seconds including configuration.
No native C++ changes/recompilation, owner package or desktop shortcut delivery.

**Validation:** four new native GUI cases and two affected existing regressions
passed in one run: 6 passed, zero failures/errors/skips, 9.983 seconds, native exit
0 (14.98 seconds including startup/shutdown). Verified valid same-component Fuse,
Boolean tool ownership, hidden Body History ordering, nested feature selection and
native Edit/Cancel, creation Cancel, one-step Undo/Redo, unchanged existing object
IDs, no general-dependency ownership traversal, and orphan rejection. Existing panel
projection and edited-component eligibility regression cases passed. The existing
OwnedDerived/Pad regression fixture emitted a native link-scope warning; startup
also reported the existing Std_Measure notice. No test correction or repeated suite.

Independent fresh-process reopen passed exact IDs, stored Boolean tools, History,
Body Tip and saved volume; changing the source tool length produced a valid result
with the expected volume increase. Native exit 0, 5.83 seconds including startup/
shutdown. Runtime checks are complete; no more are required for this increment.

**Limits:** same-component native Fuse and one level of Boolean tool nesting were
exercised. Other Boolean modes, deeper nesting, foreign/external tools and removal
of consumed tools are not certified here. Boolean command/picker input admission
remains pending, along with the cross-component decision. This prerequisite does
not make all Boolean workflows or Group 1 complete.

**Final checks:** all 37 Plus Python scripts parse and match the development
payload byte-for-byte; 150 local links in changed Markdown resolve; whitespace
passes. Task artifacts `g1_7b3k_boolean_ownership` are removed after recording these
results; the useful development build is retained. No further runtime work.

**Publication:** source milestone `2c48da7f9d8ae7272e419f8a01a340def0b0e9cf`
pushed to `origin/codex/freecad-1.1.4-baseline`; exact remote revision verified.
No owner delivery. This prerequisite increment is complete; stop here.

## G1.7b3j dress-up/transformation command admission - October 11, 2026

**Implementation:** shared dress-up and transformation command starts validate the
active component consumer and full unresolved selection before clearing, expansion,
Feature filtering or document mutation. The separate Multi-Transform conversion
branch uses the same check before changing Originals or Tip. Empty selection still
requires explicit Edit. Pattern Add/Remove Original picks no longer fall through to
direction/axis parsing; duplicates and rejected additions retain their picker.
Chamfer now clears selection only after shared preparation succeeds. See the
[contract](ARCHITECTURE.md#dress-up-and-transformation-command-admission-g17b3j).
Existing C09/C10 requirements suffice; no new design decision was required.

**Build:** initial batched PartDesignGui/FreeCADPlusScripts build passed, exit 0,
935.83 seconds. The runtime-discovered Chamfer cleanup issue required a second
native build, which passed with exit 0 in 685.25 seconds. CMake-file line-ending
normalization performed after the first build
started caused configuration/generated GUI dependencies to rebuild again; future
increments must finish that normalization before launching the build. The retained
`test-builds/freecad_1.1.4_context` remains the development tree. No owner package or
shortcut delivery.

**Validation:** the first launch macro had a quoting error before any test
ran; the exact isolated process was closed after identifying it (70.38 seconds).
Corrected launcher: 7 cases, 5 passed and 2 failed expectations, zero errors/skips,
17.907 seconds, native exit 0. Both expected Reference wording, while these
occurrences correctly become effectively Excluded outside their owner's Edit
context. Correcting that expectation and rerunning only those two cases gave
1 pass and 1 failure, 4.663 seconds, native exit 0. The remaining failure exposed
Chamfer's unconditional selection clear after rejected preparation. Corrective
checks cover that actual defect, the unfinished command batch, accepted Chamfer
creation/Undo and the extended legacy case. Earlier unrelated passing suites remain
closed. The corrective three-case run gave 2 passes (accepted Chamfer with Undo/
Redo and extended legacy bypass) and 1 test-driver error, 7.937 seconds, native exit
0: `PartDesign_Scaled` exists in source but is deliberately not registered upstream.
No command availability was changed. Removing that unavailable command from the
rejection matrix and rerunning only the unfinished case gave 1 pass, zero failures/
errors/skips, 5.196 seconds, native exit 0. All eight distinct focused cases are now
complete; no additional native fix or build was needed after the Chamfer correction.

Coverage includes all eight registered commands using these shared helpers with
configured Reference/effectively Excluded and Excluded occurrences, an unresolved
mixed batch, empty-selection Edit rejection and Cancel, unchanged identities/Tip/
geometry/selection/Undo/transaction on rejection, and rejected Multi-Transform
conversion without Originals mutation. Fillet/Chamfer/Linear Pattern accepted
creation and one-step Undo/Redo pass; ordinary legacy creation bypasses Plus policy.
Pattern rejected/duplicate Originals do not invoke direction parsing; accepted
Original additions and removal cleanup remain available.

Independent fresh-process reopen passed all three saved component fixtures: exact
object identities, Base/Originals, Body Tip and volumes were retained. Changing the
source box length recomputed valid results with increased volume. Native exit 0,
6.58 seconds including application startup/shutdown. Final logs contain the existing
Std_Measure startup notice, without a new application error. Runtime checks stop here.

**Limits:** representative successful geometry uses Fillet, Chamfer and Linear
Pattern; command admission covers the shared helpers and Multi-Transform conversion
rejection. This is not certification of every operation's geometry, nested
transformation or external context. Native active-Body resolution still precedes
these checks. Other collectors/command families, direct exporters/view output,
raw property/Python writes and retrospective dependency reclassification remain
outside this increment. Scale command runtime coverage is unavailable because
upstream does not register it. Group 1 is incomplete.

**Final checks:** all 36 Plus Python scripts parse and match the retained development
payload byte-for-byte; 147 local links in changed Markdown resolve; whitespace passes.
Task-generated `g1_7b3j_commands` validation artifacts are removed after recording
these results; the useful native build is retained. No more runtime work is needed.

**Publication:** source milestone `b35f8423e1eece2f1f687bbff84beab2317c1b8b`
pushed to `origin/codex/freecad-1.1.4-baseline`; exact remote revision verified.
No owner delivery. This increment is complete; stop here.

## G1.7b3i shared dress-up/transformed inputs - October 11, 2026

**Implementation:** shared native dress-up edge/face additions, Add All Edges and
Fillet/Chamfer Use All Edges require eligible component inputs before mutation;
rejected checkbox enabling restores the prior UI state. Shared transformed-feature
Original additions check original occurrences before list/property/transaction
changes. Existing-entry removal remains available. See the
[contract](ARCHITECTURE.md#shared-dress-up-and-transformed-feature-intake-g17b3i).
The owner's latest clarification keeps this as component-rule integration, not
operation workflow implementation. No new design choice required clarification.

**Build:** one batched PartDesignGui/FreeCADPlusScripts build passed in the retained
`test-builds/freecad_1.1.4_context` tree, native exit 0. All changed native files
compiled and linked. Later corrections affected only the test driver/verifier and
were copied to the development payload; no additional native build was needed.
No owner package or desktop shortcut delivery.

**Validation:** initial four-case run: 2 passed (dress-up pick/cleanup/Undo and
Fillet/Chamfer whole-edge routes/context loss/Cancel), 2 errors, zero failures/skips,
11.812 seconds, native exit 0. The two transformation cases stopped at the driver's
QToolButton lookup; those native controls are QPushButtons. The driver now uses
QAbstractButton for the shared lookup. The first affected-case rerun reached the
expected Ineligible geometry modal notification and hit the runner's 180-second
deadline; the isolated process was terminated by that deadline. This was a test
acknowledgment omission, not a stuck modeling operation. The driver now uses the
existing `messages()` helper and checks that captured dialogs contain the expected
rejection reason. It also supports the whole-edge test's expected context errors.
Only the two unfinished cases were rerun: 2 passed, zero failures/errors/skips,
5.886 seconds, native exit 0. Earlier passing cases and unrelated suites were not
repeated. No production correction was needed after the initial build.

Actual native checks prove original-occurrence rejection before stored references,
list entries, preview volume, Undo/transaction or object identities change; accepted
Fillet edges and Linear Pattern Originals; removal of existing entries via an
ineligible occurrence; one-step Undo/Redo; both Fillet/Chamfer whole-edge rejection
when Edit context is lost, including checkbox/enablement consistency; accepted
whole-edge actions and Cancel restoration; and ordinary legacy bypass.

The first independent reopen stopped in the verifier's source edit because it added
a dimensionless number to a FreeCAD Quantity. The driver now sets the numeric value
in the property's existing units. The corrected fresh process passed exact IDs,
stored Fillet Base/Pattern Originals and saved volumes, then changed each source
box's length and obtained valid recomputed results with increased volume. Exit 0.

**Limits:** the shared collector is exercised through Fillet and Linear Pattern,
with both Fillet/Chamfer whole-edge controls. Other dress-up geometry variants and
nested MultiTransform are not separately certified. Command-start preselection,
other collectors, raw property/Python writes and retrospective reclassification of
existing dependencies remain outside this increment. No operation redesign, schema
change, workbench removal or rendering/performance claim; Group 1 remains incomplete.
The unchanged Pattern selection handler falls through to its direction parser after
an Original is rejected and emits a secondary invalid-selection notice. The tests
confirm unchanged stored state; feedback routing remains a follow-up alongside
command-start admission. Completed logs otherwise contain expected eligibility
notifications and the pre-existing Std_Measure startup notice.

**Final checks:** all 35 Plus Python scripts parse and match the development payload
byte-for-byte; 145 local links in changed Markdown resolve; whitespace checks pass.
Task artifacts `g1_7b3i_collectors` were deleted after recording these results. The
useful development build is retained. No further runtime work is required.

**Publication:** source milestone `4a047f0cb36e7f0716b4f3fea1b61a06e6cd2176`
pushed to `origin/codex/freecad-1.1.4-baseline`; exact remote revision verified.
No owner delivery. This increment is complete; stop here.

## G1.7b3h Loft/Pipe reference admission - October 11, 2026

**Implementation:** original-occurrence component eligibility before native Loft
profile/section and Pipe profile/main-path/auxiliary-path/section mutation. Section
removal remains cleanup; picked Pipe edge removal needs eligibility because it also
assigns the selected source. Native picker behavior and legacy bypass are retained.
See the [contract](ARCHITECTURE.md#loftpipe-profile-section-and-path-intake-g17b3h).
Existing C10/U069 requirements suffice; no new design decision was required.

**Build:** one batched PartDesignGui/FreeCADPlusScripts build passed in the retained
`test-builds/freecad_1.1.4_context` tree, native exit 0. Both changed collector files
compiled and linked. Later test-driver corrections were copied to the development
payload; no further native build was needed. No owner package/shortcut delivery.

**Validation:** initial four-case native run stopped at a shared test-driver form
lookup mismatch (Qt generates `PartDesignGui__Task...` names): 4 failures, zero
errors/skips, 6.188 seconds, native exit 0. Corrected run: 2 passed (Loft and legacy
Loft/Pipe), 2 Pipe assertion failures, zero errors/skips, 10.338 seconds, exit 0.
The two assertions expected unmapped edge names; actual calls correctly retained
the original occurrence with FreeCAD's mapped sketch-edge suffix. The driver now
checks occurrence/object path and edge suffix. Only those two Pipe cases were rerun:
2 passed, zero failures/errors/skips, 7.028 seconds, exit 0. No production correction
was needed after the first build; passing cases and previous suites were not repeated.

Actual native collectors prove rejection before profile/path/section/list, preview
volume, Undo/transaction or object-identity mutation; correct original-occurrence
admission; accepted Loft/Pipe profiles/sections and main/auxiliary paths/edges;
existing-section removal; Pipe Cancel restoration; Loft one-step Undo/Redo; and
ordinary legacy bypass. An independent fresh process reopened both saved `.cadprt`
fixtures and passed exact object IDs, stored references and volumes, then changed
each source profile and obtained valid recomputed results with increased volume.
Native exit 0. Expected ineligible-geometry notifications and the pre-existing
`Std_Measure` startup notice were the only messages in the completed native logs.

**Limits:** this tests additive native Loft/Pipe; the shared collector code also
serves their subtractive variants, but separate subtractive geometry acceptance is
not claimed. This increment is picked-input admission, not retrospective policing
of existing dependencies, property/Python writes or every other collector. No new
operation workflow, schema, workbench removal, rendering/performance claim or owner
build delivery. The original C10/U069 owner message was re-read; its rule suffices.
Group 1 remains incomplete.

**Final checks:** all 34 Plus Python scripts parse and match the retained development
payload byte-for-byte; 143 local links in changed Markdown resolve; whitespace checks
pass. Task validation artifacts `g1_7b3h_sweeps` were deleted after recording these
results; the development build is retained. No further runtime work is required.

**Publication:** source milestone `0fdfdbf08a48d3418e8a03fdb056a0a2320ebe67`
pushed to `origin/codex/freecad-1.1.4-baseline`; exact remote revision verified.
No owner delivery. This increment is complete; stop here.

## G1.7b3g separate attachment and Extrude inputs - October 11, 2026

**Implementation:** component checks before Python attachment initial mutations,
original picked-path shortening, parsed-reference preview and Apply/OK; native
Extrude guards both sides' face/shape picks and typed face ownership before the
mutating native parser. Rejection preserves previous references/preview. Component
attachment Cancel now closes Apply's lazy application transaction before display
restoration, preventing a cleanup-only Undo entry. Legacy files retain their previous
confirmation/transaction path. See the
[contract](ARCHITECTURE.md#python-attachment-and-extrude-faceshape-intake-g17b3g).
Existing C10/U069 rules govern; no further design choice was needed.

**Build:** batched PartDesignGui/PartScripts native build passed in the retained
`test-builds/freecad_1.1.4_context` tree. FreeCADPlusScripts/PartScripts synchronization
passed. The later cancellation correction was Python-only and copied to the Part
payload; no additional native build was needed. No owner package/shortcut delivery.

**Validation:** initial five-case run: 4 passed, 1 failure, zero errors/skips, native
exit 0 (15.505 seconds). Native Extrude face/typed input, both sides' shape/face lists,
legacy Python attachment/Extrude bypass and initial mixed-batch rejection all passed.
The attachment Apply/Cancel case failed one-step Undo. One affected-case diagnostic
showed Apply left a lazy transaction with no document changes; document-only abort
could not close it before display restoration. The component-specific application
transaction close fixed it; that case passed (2.810 seconds). The four passing cases
were not repeated.

The first independent reopen then found the driver had left the Python editor in
Deactivated mode. It now explicitly selects Flat Face and asserts actual preview
placement before testing rejection and confirmation. Final affected-case run passed
(1 case, 2.870 seconds, zero failures/errors/skips, native exit 0). Independent fresh
reopen of both fixtures passed exact IDs/references, attachment following changed
source height and valid up-to-face Pad volume after moving its limit, native exit 0.

Checks drive actual selection observers, Qt text/control signals and native editors.
They prove no initial transaction/object mutation on mixed rejection; original
occurrence distinctions; typed rejection before property/metadata or preview change;
blocked Python Apply/OK retaining the task; accepted Apply, Cancel and one-step
Undo/Redo; and native legacy bypass. Both Extrude shape sides are checked for input
admission and cancellation, not successful two-sided machining geometry. No previous
modeling/export/native attachment suites were repeated.

**Limits:** the native Pad still reports an out-of-Body link-scope warning for the
fixture's owned limit box outside its backend Body (also seen in the ordinary legacy
fixture). Measured geometry/reopen/source updates pass; this increment does not
resolve that native scope warning or certify all cross-Body dependency handling.
Loft/Pipe and other collectors, stored combo references, property-editor/raw Python
writes, existing-dependency reclassification and direct exporter/view-output paths
remain unfinished. No rendering/performance change is claimed; Group 1 is incomplete.

**Final checks:** 33 Plus Python scripts and the changed Part attachment script
parse and match the retained development payload byte-for-byte; 141 local links
in changed Markdown resolve; whitespace checks pass. Task validation artifacts
`g1_7b3g_inputs` were deleted after recording these results; the development build
is retained. No further runtime work is required for this increment.

**Publication:** source milestone `7bf802ac7a07ff8c6d8a220beed7925ada0a1353`
pushed to `origin/codex/freecad-1.1.4-baseline`; exact remote revision verified.
No owner delivery. This increment is complete; stop here.

## G1.7b3f attachment and shared task references - October 11, 2026

**Implementation:** native TaskAttacher prechecks the entire initial reference batch,
individual picks and typed references before AttachmentSupport/RefName mutation.
Shared getReferencedSelection checks the original occurrence before the native
external reference/copy dialog. Rejected input preserves the current reference and
transaction. Legacy documents retain the native path. See the
[contract](ARCHITECTURE.md#attachment-and-shared-task-reference-intake-g17b3f).
Existing C10/U069 promotion rules govern; no new design decision was needed.

**Build:** one bounded batched PartGui/PartDesignGui build passed in the retained
`test-builds/freecad_1.1.4_context` tree; FreeCADPlusScripts synchronization passed.
Both changed native files compiled and linked. Subsequent corrections affected only
test drivers and were copied to that payload. No owner package or shortcut delivery.

**Validation:** initial four-case run: 3 failures, 1 error, zero skips, native exit 0
(5.876 seconds). The driver used a non-attachable App::Plane instead of Part::DatumPlane,
expected native datum acceptance to clear edit mode, omitted the direction combo's
activated signal, and compared a legacy origin reference without resolving its native
container path. These were test assumptions; no production correction was needed.
The corrected four-case run passed, zero failures/errors/skips, native exit 0
(7.265 seconds). No prior modeling/export suites were rerun.

Actual native checks prove: a mixed initial batch reaches the policy with both
unresolved references and mutates neither; rejected picked and typed occurrences
leave support, RefName, placement and editor transaction unchanged; accepted native
attachment supports Cancel and Undo/Redo; the Pad direction picker rejects the
forbidden shared occurrence before mutation and accepts the eligible occurrence;
and ordinary legacy attachment bypasses the component guard. The datum editor's
native lingering edit mode is explicitly reset after successful acceptance in the
driver, not changed by this increment.

Independent fresh-process reopen passed exact saved object IDs, attachment support
and axis identities. Changing source Pad Length moved the attached plane to the new
height; changing the axis-driven Pad Length retained valid geometry and expected
volume. Native exit 0. No viewport rendering or performance change is claimed.

**Limits:** runtime coverage drives native attachment and Pad direction, not every
shared collector caller. Revolution/Groove, Helix, Draft, Mirrored and Pattern use
the inspected shared resolver. The separate Python AttachmentEditor, other task
collectors, stored combo references, property-editor/raw Python writes and existing
dependency reclassification remain outside this increment. Full Group 1 is unfinished.

**Final checks:** all 32 Python files parse and byte-match the development payload;
139 local documentation link targets resolve and whitespace checks pass. Temporary
profiles, fixtures, logs and launchers in `validation/g1_7b3f_references` were deleted
after recording results. The useful native development build is retained.

**Publication:** source milestone `5212b219b3af00a0188417e21457ba286f353e5a`
was pushed to origin `codex/freecad-1.1.4-baseline`; the exact remote revision was
verified. No owner package, desktop-shortcut update, release or deployment.

## G1.7b3e native modeling intake - October 11, 2026

**Implementation:** shared ComponentGeometry.h bridge applies the existing occurrence
policy to native PartDesign profile preparation and Sketcher Projection/Intersection
intake. PartDesign checks unresolved selection and the later actual profile-picker
candidate before feature creation. Sketcher checks the original occurrence before
addExternal; rejection preserves the current editor transaction. Explicit component
Edit and consumer ownership are required. Legacy documents bypass the Python guard.
No global selection filter, schema change or new operation dialog. See the
[native intake contract](ARCHITECTURE.md#native-modeling-intake-eligibility-g17b3e).

**Owner source:** original C10/U068-U069 messages in **Fix component activation and
part** were rechecked. U069's required promotion of Reference geometry governs;
no further design decision was needed for these existing input consumers.

**Build:** one batched SketcherGui/PartDesignGui/FreeCADPlusScripts build passed in
`test-builds/freecad_1.1.4_context`. Subsequent corrections affected only the test
fixture/driver and were copied to that payload. No owner package or shortcut delivery.

**Validation:** initial 9-case native modeling/shared-policy run: 6 passed, 3 errors,
zero failures/skips, native exit 0 (11.839 seconds). All five existing eligibility
cases and the external-unused service-context case passed. The three errors were a
test helper colliding with the inherited fixture's sketch attribute, before commands
ran. Renaming the helper resolved them; the affected 3-case run passed with zero
failures/errors/skips, native exit 0 (7.292 seconds). Passing policy cases were not rerun.

These checks drive actual PartDesign_Pad task acceptance and Sketcher_Projection
selection. They cover shared Reference/Excluded refusal before mutation, allowed
occurrences, Pad shape/Tip and Undo/Redo, no-selection profile-picker recheck, native
legacy Pad bypass, original Sketcher selection and preserved editor transaction.
External unused/wrong-consumer checks exercise the shared service, not a complete
native external Pad workflow. Other profile commands and Intersection share the
reviewed native path but were not separately driven.

Independent Pad reopen passed exact IDs, native visibility, Profile/Tip and volume.
Projection reopen initially exposed a tuple/list comparison error in the test;
normalizing the reference representation then exposed the fixture's cylindrical
seam losing its reference after a Length change. A bounded ordinary legacy-document
reproduction in this same build showed the same loss without invoking the Plus guard.
The seam projects to a point in this plane; it did not prove real projected geometry.
The fixture now chooses a circular rim and asserts two actual sketch edges. The
corrected native projection case passed (1 case, 2.862 seconds, zero failures/errors/
skips, native exit 0). Its independent fresh-process reopen/source-Length update
passed exact IDs/reference, two projected/local edges and updated Pad volume, native
exit 0. The passing Pad checks were not repeated. The inherited seam-reference loss
remains unfixed; do not treat this increment as its resolution or general topology
stability certification. No viewport/rendering change or performance claim.

**Limits:** task-dialog reference fields, attachment, other non-profile commands,
raw Python writes and existing-dependency reclassification are outside this increment.
Full G1.7b3 and Group 1 remain unfinished. Add Reference Feature is separate operation
work. No owner build is being delivered.

**Final checks:** all 31 Python files parse and byte-match the native payload; 137
local documentation link targets resolve and diff whitespace checks pass. Task
profiles, fixtures, logs and launchers in `validation/g1_7b3e_modeling` were deleted
after recording results. The useful native development build is retained.

**Publication:** source milestone `8aeb91a3057b1dbbe59816772a9b4b2f15df698e`
was pushed to origin `codex/freecad-1.1.4-baseline`; the exact remote revision was
verified. No owner package, shortcut update, release or deployment.

## G1.7b3d native export eligibility - October 11, 2026

**Implementation:** native File > Export now checks component occurrence eligibility
before exporter import/options/writing. It verifies both unresolved selections and
the resolved object payload, rejects forbidden aggregates/mixed selections and
refuses the all-document catalog fallback. Whole-file export cannot inherit a
branch's temporary Edit override. Legacy files keep the original export dispatch.
The native command also recognizes the existing ExternalEditContext source selection
when editing an unused external component from the assembly tab. Document Save keeps
Reference source content. See the [export contract](ARCHITECTURE.md#native-export-eligibility-g17b3d).

**Owner source:** rechecked the original U068/U069 user messages in **Fix component
activation and part**, October 10 10:52/10:56 EDT. The later explicit prohibition on
using unpromoted Reference geometry governs. No new operation workflow was inferred.

**Build:** FreeCADGui and FreeCADPlusScripts passed in the retained native development
tree, including a corrective build for external unused selection routing. The initial
launcher quoting issue occurred before compilation and was corrected. Native patches
are limited to export dispatch/routing; no owner package or shortcut delivery.

**Validation:** initial 9-case export/shared-eligibility run: 6 passed, 1 failure,
2 errors, zero skips, native exit 0 (15.122 seconds). All five existing eligibility
cases and aggregate rejection passed. Two errors were the test file dialog retaining
FreeCAD's suggested filename; explicitly setting fileNameEdit fixed the driver.
The remaining failure exposed native Export ignoring the source selection while
an assembly tab edited an unused external component; the context routing fix above
resolved it. Final affected run: all 4 export cases passed, zero failures/errors/skips,
native exit 0 (8.570 seconds). The passing five shared-policy cases were not repeated.

Checks drive Std_Export's actual dialogs and prove rejection before exporter options
or writer calls, successful native BREP output/volume, shared occurrence distinctions,
owned source-linked results, source-owned unused geometry, exact identity/visibility,
no new Undo entries, payload mismatch refusal and legacy export bypass. Independent
fresh-process reopen passed blocked/allowed native exports, actual BREP geometry and
exact saved identities/native visibility, native exit 0. All 30 Python files parse
and byte-match the development payload. No viewport rendering change or new display
performance claim.

**Limits:** aggregates containing forbidden geometry are refused, not filtered into
replacement geometry. Direct exporter-module/Python calls, view-image/PDF paths and
native modeling consumers are not universally guarded. Full G1.7b3 and Group 1
acceptance remain unfinished. Add Reference Feature is separate operation work.

**Final checks:** all 30 Python files parse and match the native payload; 108
local documentation link targets resolve and diff whitespace checks pass. Task
profiles, CAD/BREP fixtures, logs and launcher files under
`validation/g1_7b3d_export` were deleted after recording the results. The useful
native development build is retained.

**Publication:** source milestone `8baa8ca44e45070882ef5fcc2711b1d4fc5fc322` was pushed to origin
`codex/freecad-1.1.4-baseline`; the exact remote revision was verified. No owner
package, shortcut update, release or deployment.

## G1.7b3c shared geometry eligibility - October 11, 2026

**Owner source:** reread the original user messages in **Fix component activation
and part** (`01a12645-26b9-7d32-b338-529e73a9c0d4`), retained as U067-U069/C10.
U069, October 10 10:56 EDT, requires Add Reference Feature before reference-child
geometry can be used in any way. This overrides the earlier any-visible-geometry
reference allowance; owned derived features remain usable without traversing their
outgoing source dependencies.

**Implementation:** new read-only `geometry.require_access` resolves the originating
view's Edit context and native occurrence chain. It rejects Reference/Excluded
branches, bare foreign members and aggregates containing forbidden descendants,
while preserving shared-instance distinctions, source-owned unused definitions and
the active editing override. Hidden is separate from eligibility. Existing Move
Components direction, axis, axis-point and pivot consumers call the guard before
reading a shape. Panel tooltips state the restriction; selection and Edit still work.
No global selection gate, native shape override, schema or geometry mutation, new
operation workflow, or Add Reference Feature dialog is introduced. See the
[contract](ARCHITECTURE.md#geometry-eligibility-g17b3c).

**Build:** FreeCADPlusScripts completed in the retained native development tree;
existing native libraries were reused. No C++ change or owner-build/shortcut delivery.

**Validation:** initial 9-case eligibility/Move/Rotate/display run passed 8, with
one error, zero failures/skips, native exit 0 (12.824 seconds). All five new cases
passed. The remaining direction regression exposed mapped topology names containing
dots; a focused correction then exposed native origin axes lacking a direct shape.
The final resolver uses FreeCAD's native object-chain parser and object-identity
lookup. Final affected run: all five eligibility cases and that Move regression
passed (6 cases, zero failures/errors/skips, 8.630 seconds, native exit 0).
Independent fresh-process reopen passed saved Reference rejection, allowed shared
occurrence access and exact object IDs/native visibility, native exit 0.

Checks include domestic/external unused ownership, active Edit overrides, aggregates,
foreign-member bypass prevention, owned source-linked features, Undo/Redo, read-only
queries and actual panel navigation/tooltips. Consumer tests fail deliberately if
forbidden geometry reaches Part.getShape; direction/axis/point/pivot rejection occurs
before that boundary. The successful Rotate/display regressions were not repeated.
No viewport rendering changed; this increment makes no new visual-performance claim.

**Limits:** the shared policy is not yet wired into all native modeling or export
consumers and does not intercept arbitrary direct Python shape reads. Full Reference
eligibility, Add Reference Feature and Group 1 acceptance remain unfinished.

**Final checks/cleanup:** all 29 Python files parse and byte-match the development
payload; 136 local documentation link targets exist and whitespace checks pass.
Task profiles, fixtures, logs and diagnostic output under
`validation/g1_7b3c_eligibility` were deleted after recording the results. The useful
development build is retained.

**Publication:** source milestone `10ae70841366fda1d12e710c6ff98fef515840ba` was pushed to origin
`codex/freecad-1.1.4-baseline`; the exact remote revision was verified. No owner
package, shortcut update, release or deployment.

## G1.7b3b Bodies Only filtering - October 11, 2026

**Implementation:** saved Bodies Only choices now filter native display paths in
placed and domestic/external unused views. Native Body Tips and standalone
face-bearing results remain; visible origins, non-Tip Body history, standalone
curves and points are filtered without persistent Visibility, geometry, placement,
identity or schema changes. Ordinary nested components remain subject to their own
saved types; explicit Full Component and contextual Reference/Excluded behavior
are preserved. See the [contract](ARCHITECTURE.md#bodies-only-content-filtering-g17b3b).

**Resolved defect:** newly added native link children could have stale Coin
snapshots when the filter ran. `display.apply_hidden` handles only the native
"temporarily unavailable" path condition by draining the queued Coin sensors once
and retrying once. A Qt post-paint retry alone did not resolve that ordering; the
extra retry machinery was removed. No polling, recurring timer or native C++ change.

**Build:** FreeCADPlusScripts completed in the retained native development tree.
The existing verified native libraries were reused; no C++ recompilation was needed.
All 27 Python files parse and exactly match the development payload. This is not
an owner build or shortcut delivery.

**Validation:** initial 21-case Bodies Only/visibility/unused-model suite: 19 passed,
one failure and one error, zero skips, native exit 0, 48.203 seconds. Both failures
were the native snapshot ordering defect above. After the final bounded fix, the
two affected cases plus four relevant editor/view lifecycle regressions passed
(6 cases, zero failures/errors/skips, 13.677 seconds, native exit 0). A separate new
Bodies Only native Sketch editor check passed (1 case, 2.413 seconds, native exit 0).
No complete successful suite was repeated. These runs cover all five new cases
and the 17 existing visibility/unused-model cases across the initial/focused runs.

Covered shared/repeated occurrences, nested saved Full/Reference/Excluded choices,
Body history, solid/sheet retention, curve filtering, Undo/Redo, recompute, independent
views, domestic/external unused editing, source-owned state, exact identity/native
visibility, idle refresh stability, editor entry/exit and panel/view cleanup.
Independent fresh-process reopen passed exact saved identity/visibility and resolved
filter checks, native exit 0. Inspected 2301x1278 normal-framebuffer images show the
active and faded repeated solid/sheet results retained, curves absent in Bodies Only,
and the edited occurrence's curve restored by Full Component while the other stays
filtered. This is bounded native-buffer evidence, not physical-monitor or long-session
responsiveness certification.

**Limits:** whole-object filtering does not split mixed solid/curve compounds into
new geometry. Native Body Tips remain authoritative. Reference-use eligibility,
Add Reference Feature operation design and full Group 1 acceptance remain unfinished.

**Final checks/cleanup:** all 27 Python files parse and byte-match the development
payload; 130 local link targets in the affected canonical documents resolve and
whitespace checks pass. Task profiles, fixtures, logs and captures under
`validation/g1_7b3b_bodies` were deleted after recording/inspecting the evidence.
The useful development build and dependencies are retained.

**Publication:** source milestone `93f6ac4f388af962a527297da3a94402b7e92576`
was pushed to origin `codex/freecad-1.1.4-baseline`; the exact remote revision was
verified. No owner package, desktop shortcut update, release or deployment.

## G1.7b3a unused-preview saved display — October 11, 2026

**Implementation:** unused-model previews now apply saved self Shown/Hidden/Excluded
and child Hidden/Excluded/nested Reference choices through the existing resolver and
native per-view selection context. A direct Reference remains visible; its own nested
exclusions remain hidden. The catalog definition's native visibility is still bypassed
only for temporary display. No new instances, identity/placement/geometry writes or
native Visibility changes. External choices remain source-owned. Recompute, Undo,
context exit and panel/view/source closure clear or reapply the temporary filtering.

`setComponentPreviewHiddenPaths` shares the existing native hide implementation,
using a separate scene context around PlusUnusedPreview. Resolution starts at the
first borrowed child provider to bypass the unused definition's hidden catalog switch.
Each preview has its own native key; other placed views retain their own visibility.
Refresh clears the wrapper before replacing borrowed display nodes; native wrapper
teardown clears its secondary entries. A private preview switch applies the self choice.
Bodies Only filtering and reference-use eligibility are not implemented by this increment.

**Build:** one batched FreeCADGui/FreeCADPlusScripts build passed in the retained
`C:/Users/GAMING-PC/Documents/_temp/freecad/test-builds/freecad_1.1.4_context` tree.
Subsequent scripts-only copies corrected test expectations/capture setup; production
code did not change after that build. No owner package or shortcut delivery.

**Validation:** the initial 17-case unused-model/placed-visibility run passed 15,
with two assertion failures, zero errors/skips, native exit 0 (32.901 seconds). All
existing unused-model/native-editor/window/source cleanup and all five placed-visibility
cases passed. The new separate-view filtering case also passed. Source-owned external
state, Undo and visibility passed after correcting the test's assumption that native
linked documents cannot receive a mirrored undo entry. A trace confirmed source-owned
PlusChild properties and the native assembly entry `-> Change component display setting`.

The remaining domestic test passed in a focused run (2.676 seconds), zero errors,
failures/skips, native exit 0. Its corrections drain a queued save refresh before the
idle check and expect saved nested Reference exclusion when returning to File Edit.
It covers self/child hiding, Excluded, direct/nested Reference, Undo/recompute, native
picking, invalid-path preservation, exact identities/native visibility, save, idle
stability and final cleanup/restoration. No successful suite was rerun.

**Independent reopen and visual check:** exact IDs, saved choices, unchanged native
visibility and correct filtered ray picking passed in a separate process, native exit 0.
QtOpenGLWidgets must be imported before views are created, otherwise PySide can retain
a generic viewport wrapper. The first successful buffer read was unpainted and was
not accepted. Only capture was repeated after explicitly exposing/redrawing the window.
The inspected 1521 x 1128 normal framebuffer shows only the component's own box top;
the excluded child and nested Reference geometry are absent. This does not claim a
physical-monitor or long-session performance test. No further runtime checks followed.

**Static checks/cleanup:** all 26 Python scripts parse and byte-match the development
payload; 283 canonical local Markdown paths resolve, and whitespace checks pass.
Task output in validation/g1_7b3_unused is removed after recording these results.
Useful native builds/dependencies remain. No further runtime checks or implementation.

**Publication:** source milestone `ad4fa8d26a643dac90f979bd4beba500a987a39f`
pushed to origin/codex/freecad-1.1.4-baseline; exact remote revision verified.
Task validation output was deleted. No release or owner-build delivery.

## G1.7b2 contextual fading — October 11, 2026

**Implementation:** per-view native occurrence context, 75% transparency floor outside
its edited occurrence and descendants, preserved authored higher transparency, and
context/file/panel cleanup. No saved material/geometry/identity writes. The native
traversal callback and stack element preserve the authored render state. Missing native
linked draw paths preserve panel rows and receive one post-paint retry per invalidation,
without idle polling. Active Qt window tracking handles native wrapper teardown.

**Resolved defect:** actual draw-path tracing showed correct active/inactive matching
and authored [0,0.9] face transparency in both ordinary and transparent passes. Sorted
transparent triangles bypass the ordinary Part face draw. Coin's primitive color cache
was built without a material dependency: another occurrence could reuse its faded
per-face colors. SoBrepFaceSet::generatePrimitives now registers that dependency with
SoGLLazyElement::sendOnlyDiffuseColor during GL rendering. Native sorting, buffers and
preferences remain intact. Temporary diagnostics were removed. Earlier VBO/material-ID
hypotheses alone did not fix the defect and are not recorded as its cause.

**Build:** final FreeCADGui, PartGui and FreeCADPlusScripts build passed in
`C:/Users/GAMING-PC/Documents/_temp/freecad/test-builds/freecad_1.1.4_context`.
The development executable is bin/FreeCAD.exe. The subsequent scripts-only refresh
changed the reopen verifier, not production code. No owner package or shortcut change.

**Runtime acceptance:** all five TestComponentFading cases passed, zero failures,
errors or skips, native exit 0 (18.274 seconds). These cover the exact single-face 75%
blend, active descendants/context switching, shared mixed per-face opacity, authored
90% transparency, independent views and panel closure, unavailable-path recovery with
zero idle refresh, identity/picking/recompute/Undo/hiding/isolation/save. The corrected
mixed-material normal framebuffer was inspected: the inactive red face fades while
the active red face remains opaque; both authored transparent blue faces retain their
appearance. This is normal-buffer inspection, not a physical-monitor or long-session
performance claim.

All six window cases, all nine unused-model cases and its window-cleanup prerequisite,
and all five explicit-hiding cases passed in the preceding affected runs. They were
not repeated after the narrowly targeted primitive material-cache correction.

**Independent reopen:** passed, native exit 0, exact native IDs and saved visibility,
zero saved transparency and preserved authored color at native serialization precision.
The first reopen failed an exact floating-point color comparison. Native
PropertyMaterialList stores rounded 8-bit RGBA; the verifier now permits only half an
8-bit channel step plus float rounding. Only this failed reopen was repeated. No
persistence implementation or saved fixture was changed.

**Checks and cleanup:** all 26 Python scripts parse and byte-match the development
payload; 283 canonical local Markdown paths resolve, and the whitespace check passes.
Task validation profiles, fixtures, diagnostics and captures under the approved
`validation/g1_7b2_fading` directory are removed after recording these results. The useful
native development build and required dependencies remain. No additional runtime tests
or subsequent implementation are authorized by completion of this increment.

**Publication:** source milestone `fbcecf84401b0f28675a4976035a880bcbaf75a8`
pushed to origin/codex/freecad-1.1.4-baseline; exact remote revision verified.
Task validation output was deleted after recording results. No release or owner delivery.

## G1.7b1 explicit per-view hiding — October 10, 2026

**Implementation:** Hidden/Excluded and nested Reference are resolved per occurrence
and applied through a unique native view context around existing geometry. No saved
native Visibility, identity or placement changes. Context transitions, Undo/recompute,
unused isolation and panel/view cleanup restore or reapply the appropriate paths.
The same saved shared-parent choice can produce different visibility in different
Edit views. Active self/ancestor traversal conventions are stated in ARCHITECTURE.
Fading, Bodies Only content filtering, Reference-use eligibility and saved display
choices inside unused previews are not implemented. Group 1/G1.7b remain incomplete.

**Build:** FreeCADGui and FreeCADPlusScripts passed in the retained development tree
with the VS BuildTools environment. The first plain-shell attempt lacked MSVCRT.lib;
initializing the compiler environment resolved that setup failure. The final native
wrapper-teardown rebuild also passed. No owner package/shortcut delivery.

**Validation:** initial four new cases passed (6.563 seconds). The affected 27-case
panel/window/unused-editor/saved-state run passed 25 and found two failures caused
by a missing/deleted Edit context in another visited view clearing panel rows.
The per-view update now uses the same file projection fallback as the tree. Review
also found an active-view unused lookup where an explicit view was required; corrected
and covered with simultaneous isolated/filtered views. Eight focused follow-up cases
passed (14.540 seconds), zero errors/failures/skips, native exit 0. This rerun covered
the four new cases, both failures and two affected external/window cleanup cases.
No complete Group 1 rerun was performed.

Independent reopen passed with exact IDs, saved display choices, unchanged native
visibility and recomputed Pad length. The initial framebuffer captures were uniform
unpainted buffers, not visual acceptance. Only the capture harness was repeated after
exposing and normally redrawing the test window; persistence was not repeated.
Inspected normal buffers show two original cylinders, one filtered occurrence with
the other intact, separate component-view context with both visible, and restored
geometry after panel closure. Native selection highlighting remains visible. Captures
were 1521 x 1128 on NVIDIA GTX 970, correct per-widget FBO, OpenGL error 0. This is
normal-buffer inspection, not a physical-monitor or long-session performance claim.

Native secondary Hide entries live on shared provider nodes. A final wrapper-destructor
cleanup and close/reopen case were added to prevent stale entries after view teardown.
The final five display/lifecycle cases all passed (8.309 seconds), zero errors, failures
or skips, native exit 0. No additional runtime tests followed. All twenty-five Python
files parse and match the development payload; 238 checked local Markdown targets
resolve and diff whitespace passes. The bounded payload's known unavailable Std_Measure
warning remains unrelated to this increment.

**Cleanup:** task profiles, fixtures, logs, helper scripts and captures in
`C:/Users/GAMING-PC/Documents/_temp/freecad/validation/g1_7b_visibility` are removed
after recording these results. Useful native development build/dependencies remain.

**Publication:** source milestone `8b7b382834` pushed to
`origin/codex/freecad-1.1.4-baseline`; exact remote revision verified. No owner delivery,
shortcut change, release or deployment.

## G1.7a saved display state — October 10, 2026

**Implementation:** schema-5 optional self/direct-child choices, old-schema defaults
without read-time migration, source-owned transactions, context-qualified checked
menus/tooltips, Excluded/Shown guard and non-destructive nested Reference resolution.
Structural Copy/Paste and independent definition copies preserve choices. Viewport
filtering/fading, reference-use enforcement and export integration are not implemented
by this increment. Existing native Visibility and geometry remain unchanged.

**Build:** FreeCADPlusScripts copy target passed in the existing development tree;
no native rebuild or owner delivery.

**Validation:** all six new saved-state cases passed, including real nested-menu
selection, self/direct-child defaults, shared context restoration, Excluded/Shown
refusal, schema-4 lazy reads and Undo/Redo upgrade, source-owned external state,
atomic rollback, independent copies and copied-instance choices. The initial run
passed all 35 existing affected pilot/conversion/hierarchy/external/panel/clipboard
cases before the menu harness stalled; that process was stopped and is not reported
as a completed passing suite. Follow-up checks were restricted to failures and code
affected by fixes. The final 18-case display/clipboard/window run passed 17 cases
and exposed one Copy-menu variable collision. After correcting it, both affected
Copy and Move menu cases passed (4.354 seconds), zero failures/errors/skips, native
exit 0. No unrelated complete-suite rerun was performed.

Corrections: internal metadata is hidden rather than marked read-only, allowing
panel edits while retaining actual read-only protection; the copy fixture supplies
unique nested definition labels; menu automation uses bounded native keyboard
navigation. Nested QAction wrappers were invalidated at popup return, so dispatch
captures the Python callback from the native triggered signal. Its callback list
has a distinct name from the selected component rows. Existing component-window,
stale-menu, native-editor and Copy/Move routing checks passed after relevant changes.

The independent process retained exact native identities and display choices for
domestic and external documents, both standalone and imported; the assembly checksum
was unchanged by source-only save, and Pad geometry was unchanged. Native exit 0.
Inspected actual menu captures show all four Part Types with Reference checked,
separate Visibility with Shown disabled for Excluded, and the intact tree hierarchy.
No viewport-rendering claim is made: no filtering/fading was implemented or tested.
All twenty-four Python files parse and match the copied development payload; whitespace
checks passed. Planned runtime verification is finished; do not repeat it absent a
new failure, change or material concern.

**Cleanup:** task profiles, fixtures, logs and captures were removed from
`C:/Users/GAMING-PC/Documents/_temp/freecad/validation/g1_7a_display` after results
were recorded. Useful native build/dependencies and tracked tests remain. All 121
checked local Markdown file targets resolve.

**Publication:** source milestone `47f766073d` pushed to
`origin/codex/freecad-1.1.4-baseline`; remote revision verified. No owner delivery,
shortcut change, release or deployment.

## Scope correction and parked operation — October 10, 2026

Point to Point implementation began after the owner allowed necessary new work,
but was stopped when the owner corrected its classification. Its unfinished source
and five proposed regression cases are preserved on local branch
`codex/point-to-point-parked`, commit `288f99e69c`; the branch was not pushed.
Python parsing and the script-copy target passed. **No runtime tests ran** and
no functional acceptance is claimed. The baseline checkout retains the previously
validated Translate/Rotate implementation. The development payload's twenty-two
scripts were restored byte-for-byte from that baseline and the new test copy removed;
no owner package, settings or shortcut was changed. Future CMake builds must use
the active branch's source configuration, as usual.

Group 1 owns panel/document structure and menu integration. Task-operation behavior
is tracked separately even where launched by that menu; its completion is not a
Group 1 gate. The roadmap preserves historical operation IDs/evidence without using
them as the next panel queue. For subsequent increments, run only relevant acceptance
checks once; repeat only in response to a failure, a fix or a material new concern.

## G1.6c4 Rotate — October 10, 2026

**Implementation:** the existing native task supports located parent/picked/two-point
axes, an optional picked pivot, native angular magnitude and Reverse. Both positions
and orientations change through one parent-frame rigid transform. Point references
include vertices/points, origins and circular-edge centers; references remain snapshots.
The view-only preview includes an axis arrow/pivot marker and corresponding shared
occurrences. Translate now uses the same placement-transform path. Existing atomic
source-owned Apply, Undo, reset, Persistent Selection, OK/Cancel and lifecycle guards
are reused. No modeling feature, joint, definition copy or persistence schema is added.

**Build:** FreeCADPlusScripts passed in the retained G1.6b native development tree.
Only the script payload changed; no native rebuild or owner/shortcut delivery.

**Validation:** **12/12 focused Translate/Rotate cases** passed (24.327 seconds),
then **62/62 combined Group 1 cases** passed (98.016 seconds). Both runs had zero
failures/errors/skips and normal native application exit. Coverage includes non-origin
pivots, located axes under rotated shared parents, two-point/reversed axes, circle
centers/origins, snapshot stability, rigid relative placement, nonaccumulating preview,
method switching, invalid angles, atomic rollback, full-turn no-op and Undo/Redo.

An independent process retained exact native IDs, rotated positions/orientations and
unchanged feature geometry. External source rotation survived standalone and assembly
reopen; source-only save left the assembly checksum unchanged. Inspected normal
framebuffer captures show clean shared previews with a located cyan axis arrow,
Cancel restoring original geometry without ghosts/axis overlay, and committed rigid
rotation matching the preview. Native task and Part Tree captures show the intended
controls, units and shared hierarchy. Camera, document identities and Undo state were
checked across preview/Cancel/Apply. The initial capture harness assumed an active
MDI subwindow while Tasks had focus; selecting the subwindow owning the model view
resolved that capture-only failure. The independent persistence verifier had already
passed and was not repeated. No renderer or owner-setting changes were made.

**Packaging/checks:** all twenty-two Python source/test scripts parse and match the
copied native development payload. All 117 checked local Markdown file targets
resolve; diff whitespace passed. Complete Group 1, remaining Move methods, original
workbench and long-session responsiveness acceptance remain unfinished. The bounded
development payload's known unavailable Std_Measure warning remains a limitation.
No further feature implementation or runtime tests followed planned acceptance.

**Cleanup:** task-only profiles, fixtures, captures and logs were removed from
`C:/Users/GAMING-PC/Documents/_temp/freecad/validation/g1_6c_rotate`
after recording results. Useful native build/dependencies and tracked tests remain.

**Publication:** source milestone `b14a8bc724` pushed to
`origin/codex/freecad-1.1.4-baseline`; remote revision verified. No owner-build
delivery, desktop shortcut change, release or deployment.

## G1.6c3 Move Components foundation and Translate — October 10, 2026

**Implementation:** the Part Tree action opens native Tasks. Whole sibling instances
move in their immediate parent's coordinates; shared/external parents own changes
in their defining file. Translate uses parent axes or a snapshot of a visible straight
reference, one nonnegative unit-aware length and Reverse. A temporary, unpickable
wire outline previews corresponding shared occurrences without document mutations.
Apply is one atomic Undo group; no-op, reset, Persistent Selection, Cancel after
Apply and OK behavior follow the confirmed workflow. Other workflow entries explain
that they await later implementation. No definitions/geometry/schema are copied.
The technical contract is in ARCHITECTURE, owner behavior in TASK_PANEL.

**Build:** existing G1.6b native development tree; FreeCADPlusScripts passed. Script
changes only, no native rebuild, owner package or desktop shortcut change.

**Validation:** **56/56 combined Group 1 cases** passed, zero failures/errors/skips,
normal application exit (79.406 seconds). After final preview-visibility and component
label corrections, the affected six movement cases passed again (14.677 seconds,
zero failures/errors/skips). Native context-menu entry and the Tasks Apply button,
preview without document mutations, rigid sibling movement, rotated/shared parents,
reverse, no-op, Apply/OK/Cancel, selection retention/removal and atomic Undo/Redo are
covered. Picked lines and infinite origin axes convert to parent coordinates; curved
or hidden references and invalid lengths are refused. Expression/read-only guards,
late-failure rollback, panel/file/Edit-context cleanup and external source ownership
also passed. Scaled frames remain explicitly unsupported; other Move methods and
complete Group 1/workbench/long-session responsiveness acceptance remain unfinished.

The independent fresh process retained exact native IDs, domestic placements and
external-source placements when opened both independently and through the assembly.
A further source-only save left the assembly archive checksum unchanged; a second
reopen retained that movement. Inspected viewport captures show temporary cyan wire
previews for shared children in differently rotated parents, restored original
placements after Cancel, and corresponding committed movement after Apply. Part Tree
shows the shared parent Edit state and the exact selected child; Tasks shows the
component's qualified model label, controls and unit-aware distance. Camera orientation
and document identities were retained. No owner settings or renderer changes were made.

Initial failures led to corrections for native form ownership, file-root context,
InputField rawValue/signals, Delete ShortcutOverride and qualified expression paths.
The first combined run had one old clipboard-fixture failure from delayed native
SyncView selection; draining that event before each independent fixture resolved it.
A final source review caught infinite axes without endpoints and preview of hidden
occurrences. Visual inspection caught internal link labels and a blank framebuffer
after the Tasks layout transition. The label is fixed; normal view.redraw before
capture produced clean Cancel pixels. That blank capture is not accepted evidence
of a renderer or on-screen display defect. No new feature work followed acceptance.

**Packaging/checks:** all twenty-one Python source/test scripts parse and match the
copied native development payload. All 115 checked local Markdown file targets
resolve. Diff whitespace passed. Task-only profiles, fixtures, captures and logs
were removed from
`C:/Users/GAMING-PC/Documents/_temp/freecad/validation/g1_6c_translate`
after recording results. Useful native build/dependencies and tracked tests remain.

**Publication:** source milestone `6e18b9289d` pushed to
`origin/codex/freecad-1.1.4-baseline`; remote revision verified. No owner-build
delivery, desktop shortcut change, release or deployment.

## G1.6c2 linked-instance Copy/Paste — October 10, 2026

**Implementation:** context-menu Copy/Paste and focused-tree Ctrl+C/Ctrl+V create
native links to the same definitions. A copied parent includes its children through
that shared definition; descendant selections are not pasted again. Repeated visible
occurrences remain distinct selections. Clipboard snapshots use document UUID/object
Name/ID plus copied local placement, LinkTransform and visibility. Paste preflights
all definitions and cycles, then creates the whole batch in one defining-document
transaction. External destinations require their own file's catalog/imports. No
implicit import, definition clone, schema change or system-clipboard override.
Failed transactions roll back all new links. New occurrences are selected; Edit,
History and camera remain unchanged. Native editors/pending operations and stale
menus/rows are guarded; panel closure discards its transient clipboard.

**Destination convention:** the owner notes confirm shared Copy/Paste followed by
movement but do not specify the exact Paste destination. An optional clarification
was asked; no answer had arrived when implementation began. The announced default
is the explicitly selected file/component parent, with copied placements retained
relative to that parent. This is an implementation convention, not recovered owner
approval. The technical contract records it; newer owner direction supersedes it.

**Build:** FreeCADPlusScripts passed in the existing native G1.6b development tree.
Only scripts changed; no native rebuild, owner delivery or shortcut change.

**Validation:** six focused cases and **50/50 combined Group 1 cases** passed,
zero failures/errors/skips, normal application exit (combined run 60.597 seconds). Two initial fixture assumptions
were corrected: a missing imported source removes invalid panel rows, and an empty
native transaction need not report HasPendingTransaction. Tests now retain the stale
row before closure and make an actual caller change before testing its transaction
guard. The first combined run's existing tab-switch check also required native
delayed SyncView selection to finish before starting its independent new-document
scenario; the isolated diagnostic confirmed this without changing application
preferences or selection behavior. A subsequent combined run exposed a real dock
reopen error: activeSubWindow could be temporarily absent while a native view still
existed. Panel state now finds the subwindow owning that view, and the singleton
releases the retiring panel before constructing its replacement. The clipboard's
panel-reopen case explicitly covers an absent activeSubWindow. The final combined
run passed after these fixes.

An independent process reopened domestic and external `.cadprt` fixtures with exact
native IDs, shared definitions/links and copied placements retained. A subsequent
external source-only change saved without changing the importing assembly checksum;
a second reopen retained that change. Clipboard contents correctly did not persist.
Inspected normal OpenGL pixels show three clean shared cylinders; the Part Tree
shows three parent occurrences with their shared children. The context menu shows
Copy and the expected disabled Paste after fresh startup. No owner preference or
renderer changes were made. These checks finish this increment; no further feature
implementation or runtime testing follows.

**Packaging/checks:** nineteen Python source/test files parse and match the copied
native development payload byte for byte. All 93 checked local Markdown file targets
resolve. Final diff whitespace passed. Task-only profiles, fixtures, captures and
logs were removed from
`C:/Users/GAMING-PC/Documents/_temp/freecad/validation/g1_6c_clipboard`
after recording the results; useful native build/dependencies and tracked tests remain.

**Publication:** source milestone `e092033275` pushed to
`origin/codex/freecad-1.1.4-baseline`; remote revision verified.
No owner build, shortcut delivery, release or deployment was performed.

## G1.6c1 component file tabs — October 10, 2026

**Implementation:** the two component context menus offer Open in new window.
It creates another native view of the current file with the selected occurrence's
Edit context, or the existing view-only isolation for an unused definition. Models
uses the originating tab's remembered occurrence. The original tab's context/camera
are retained, the new tab is labeled for its edited component, and the same native
source objects/transactions/save services are reused. No new document, placement,
model property, schema or permanent window record is introduced. Native feature
editors/pending operations block opening; stale menu actions are rejected. Failed
entry closes only the new view and returns to the original. View closure clears
panel state; panel reopening recognizes component tabs through a transient Qt property.
The component-window contract is in ARCHITECTURE.md.

**Build:** the existing native G1.6b development payload is reused; only the
FreeCADPlusScripts target changed. Its copy target passed. No native recompilation,
owner build, desktop shortcut change, release or deployment is part of this increment.

**Validation:** six focused GUI cases passed, followed by **44/44 combined Group 1
cases**, zero failures/errors/skips, normal application exit. These cover Models and
Part Tree menus, exact/remembered occurrence paths, child Edit in the same new tab,
original camera/context, source-owned Sketch/Pad and Undo/Redo, pending-editor and
stale-menu/row refusal, failed-open rollback, independent isolation, source/view
closure, event-driven labels and panel reopening.

The independent fresh-process verifier retained native IDs and source ownership,
changed a source Pad from 7 to 9 mm, saved it without changing the importing assembly's
archive checksum, then reopened again to confirm 9 mm. Inspected normal OpenGL
captures show the domestic component tab with its assembly context, a clean isolated
external cylinder, and the original two-cylinder assembly restored. Panel/tab-bar
captures show component/qualified external labels, active rows and Sketch/Pad History.
The original camera and Edit context remained intact. Contextual fading is still G1.7.

Two initial test expectations were corrected: native coordinated Undo legitimately
adds forwarding entries in dependent files for source changes (opening adds none),
and routine panel refresh clears transient menu feedback. The first combined runs'
sole picking failure was traced to the test fitting geometry before native camera
animation completed, producing an invalid camera/clipping combination. Test-owned
views now disable animation before rotation/fitAll; application defaults are unchanged.
The first visual harness also needed camera settling and an explicit hide/showNormal
transition after the hidden process launch before normal rendered pixels were
available. Renderer/read/draw framebuffer state was checked; final exposed-window
captures were clean. Earlier blank/widget-grab captures are not application display
acceptance. No renderer/driver/owner-preference change was made.

**Packaging/checks:** eighteen Python source/test files parse and match the copied
native-build payload byte for byte; 115 local Markdown link targets resolve. Diff
whitespace passed. Task-only profiles, fixtures, captures, probes and logs were
removed from `C:/Users/GAMING-PC/Documents/_temp/freecad/validation/g1_6c_windows`
after recording the results. Useful native build/dependencies and tracked tests remain.

**Publication/cleanup:** source milestone `a7c3adf4927648fb50213d95bda180af796b3654`
was committed and pushed to origin/codex/freecad-1.1.4-baseline; the remote revision
was verified. Task validation cleanup is complete. No broader
G1.6 completion, full-workbench inventory or long-session jitter acceptance claimed.
The development payload is retained; no owner delivery or shortcut change.

## G1.6b external completion and native acceptance — October 10, 2026

**Implementation:** unused external definitions stay in the assembly view for Models
selection, Edit, native Sketch/Pad History editing and viewport picking. Native
per-view catalog/edit contexts validate ownership and imported reachability, remain
silent/transient, and clear safely on view/panel/source/object teardown. A view-only
separator borrows live native display children rather than detached copies, preserving
picking and live editor preview. History starts the same active transaction as native
feature double-click, so accepted parameter edits support source-owned Undo/Redo.
No temporary App objects/links, visibility writes by isolation or schema changes.
The [architecture](ARCHITECTURE.md#unused-definitions-g16b) owns the contract.

**Build:** native development targets passed in
`C:/Users/GAMING-PC/Documents/_temp/freecad/test-builds/freecad_1.1.4_context`.
Release-pinned LibPack 3.1.1.3 was taken from this tag's Windows workflow; local tools
were MSVC 19.44, CMake 3.31.6, Ninja, Python 3.12 and Qt/PySide 6.8.3. The release
preset kept default workbench options; three compile jobs and native precompiled
headers were used. One internal MSVC C1001 in unchanged TaskDressUpParameters.cpp
passed an unchanged single-file retry; the remaining build then passed.

Application/Part/Sketcher/PartDesign native libraries and script targets were built,
plus FreeCADPlusScripts and the standard materials, appearance/models, Show,
stylesheet/interface and Part Design data targets listed in DEVELOPMENT_GUIDE.
The initial narrow payload lacked material data and Show/styles; those setup gaps
were corrected before acceptance. Native configuration also exposed the old Plus
module condition `BUILD_PARTDESIGN`; src/Mod/CMakeLists.txt now correctly uses
`BUILD_PART_DESIGN`, so its script target participates in the native build.

**Validation:** the final focused run passed **9/9** cases, and the combined pilot,
legacy conversion, hierarchy, external-file, panel and unused-model suite passed
**38/38**, with **zero skips**. All loaded modeling/interface modules came from the
new development build. Two actual workflow failures were found and fixed: History
entry lacked the native command transaction, and detached display copies were not
natively pickable. Tests now cover source-owned accepted Pad Undo/Redo, real viewport
selection retaining the assembly tab, per-view contexts, invalid/removed imports,
ordinary external-parent refusal, and closing the source during a native Sketch edit.

Fresh-process domestic/external reopen checks passed with object identities intact.
An external Pad changed from 7 to 9 mm and saved through its defining file; the
assembly archive checksum stayed unchanged, and another reopen retained 9 mm.
Normal OpenGL framebuffer captures were inspected: two assembly cylinders before
isolation, one external cylinder during isolation, clean native Sketch editing,
a shortened native Pad preview without an old solid, and the original two cylinders
restored afterward. The qualified temporary Part Tree row was bold/active and last;
other rows remained gray/selectable. Capture used the normal framebuffer, not
QOpenGLWidget.grabFramebuffer.

**Packaging/checks:** all seventeen Python source/test files parsed and matched the
native build's copied payload byte for byte. Diff whitespace and 115 local Markdown
link targets passed. Task-only profiles, fixtures, logs and captures were removed
from `C:/Users/GAMING-PC/Documents/_temp/freecad/validation/g1_6b_external` after
recording the results. The extracted pinned LibPack and useful native development
build remain; the unneeded downloaded LibPack archive was removed.

**Publication/delivery:** source milestone `54ea2843a3f8c3fe89d2a495964fa290274708cf`
was committed and pushed to origin/codex/freecad-1.1.4-baseline; the remote revision
was verified. No release, deployment or owner-build delivery. This bounded development payload is not full-workbench or
long-session responsiveness acceptance. The existing owner desktop shortcut was
not changed; original workbench source/configuration remains intact.

## G1.6b domestic increment and acceptance - October 10, 2026

Historical checkpoint: its external-editing limitations are resolved by the native
completion record above; the following preserves the earlier evidence.

**Implementation:** unused domestic definitions support Edit in the current view,
a temporary last Part Tree child, active fill/bold text, gray selectable assembly
rows, native History and Sketch/Pad adapters. Native display groups are hidden by
view-only scene switches while a detached native definition display is shown.
No temporary App objects, instance links, authored Visibility writes or Undo entries
are used for isolation. File/placed Edit and panel/view/document close clean up;
definition removal clears isolation and Undo does not reopen it. The
[architecture](ARCHITECTURE.md#unused-definitions-g16b) owns details.

**Runtime:** all thirty-five combined tests passed in 34.668 seconds using this
checkout's scripts in the verified 1.1.4 GUI runtime with an isolated profile.
Six new cases cover actual Qt domestic Edit/selection, temporary row placement,
native visibility commands remaining hidden, restoration, native Sketch editor and
context-exit guard, geometry/History ownership, Undo/Redo, save while isolated,
per-view state, panel/view/document cleanup and source-removal recovery. IDs, native
link inventory and authored visibility survive saving; no temporary instance is
serialized. External-unused Edit is tested for refusal without mutation or losing
an existing domestic isolation session. All twenty-nine earlier regressions passed,
including legacy conversion and placed-external editing.

**Known remaining case:** two focused attempts at external unused Edit failed when
native selection activated the source tab. A trace localized the switch after panel
Edit returned; native Tree sync and Document::trySetEdit's local-parent requirement
explain why an unplaced external definition does not have the same editor route as
a placed link. The unsupported route is now refused before isolation starts, with
a message directing editing to the defining file. Selecting its catalog row can
still activate that source tab. This is a bounded partial implementation, not a
change to owner requirements or a passed external-unused workflow. The next task
is to finish that integration, including source-only save and Undo checks.

**Fresh process / visual:** the saved isolated fixture reopened without isolation,
with all IDs, visibility and native link names intact. Editing its unused Pad from
7 to 9 mm produced valid 81*pi mm3 geometry and saved a separate file. Inspected
3441 x 1767 normal framebuffer captures show two assembly cylinders before editing,
only the larger unused cylinder during editing and both originals after exit.
The initial panel capture exposed a theme whose disabled text was white; explicit
gray inactive-row styling corrects that confirmed presentation requirement.
The repeated fresh-process/visual check passed and the final panel pixels show gray
assembly rows and the green/bold temporary last child. These are bounded automated
checks, not complete panel or long-session responsiveness acceptance.

**Build / delivery:** CMake script copy/install and syntax checks passed for all
seventeen module/test scripts. Native C++ was not rebuilt. No owner executable was
delivered or desktop shortcut changed; the panel remains developer opt-in.

**Publication / cleanup:** this domestic increment is committed and pushed to
origin/codex/freecad-1.1.4-baseline with remote hash verification at handoff. Task-only
profiles, fixtures, captures, logs and script packaging outputs are removed after
recording these results. Tracked code/tests and useful baseline builds are retained.

## G1.6a implementation and acceptance - October 10, 2026

**Implementation:** opt-in Components dock with Models/Part Tree/History, nested
external catalogs, one pinned file row, placed-component Edit, full occurrence
tracking and native selection. All shared occurrences/model rows have active fill
and bold text; the edited occurrence has a separate outline. Models reuses the last
occurrence per view. File History has undoable Origin/plane visibility controls.
Rows retain identity across updates; document/GUI events coalesce, idle has no polling,
invalid/stale actions are refused and closing unregisters observers. The
[architecture](ARCHITECTURE.md#panel-foundation-g16a) owns the detailed contract.
Unused-model editing, component windows, remaining context actions, Part Type and
contextual fading are not implemented by this increment.

**Runtime:** all twenty-nine combined tests passed in 24.228 seconds in the verified
1.1.4 GUI runtime with the checkout's scripts and an isolated profile. Six panel
cases joined all twenty-three prior regressions. Actual Qt mouse events checked
single-click selection without Edit, double-click Edit, occurrence memory and shared
highlighting. Tests also covered row preservation across rename/refresh, independent
view contexts, changed-tab/stale-row refusal, Undo of occurrence removal, external
Edit staying in the assembly, origin visibility Undo/Redo/save/reopen, observer cleanup
and no idle refresh. Twenty rename events coalesced into at most two refreshes.
Panel presentation created no native objects or Undo transactions.

The first focused run had a click-selection failure and an origin fixture that
assumed a hidden Origin implied a hidden plane. The fixture now explicitly hides
the plane before Show. The click failure did not reproduce in the next focused run
or the full suite; no speculative application fix is claimed for that first result.
The two final suites exited normally with no panel observer errors. Baseline regression
logs contained their expected invalid-Pad and source-copy UUID diagnostics.

**GUI/fresh process:** a separate process opened the saved panel fixture, retained
all native object IDs and Undo count through panel interaction, and returned to the
four file-origin History rows. Inspected captures of Models, Part Tree, component
History and file History were clean/readable. Both shared-child occurrences were
highlighted and the second had the Edit outline; History showed Sketch/Pad without
Body rows. This is bounded automated interaction evidence, not long-session jitter
acceptance or full panel completion.

**Build/delivery:** CMake script copy/install passed and all fifteen module/test
scripts matched source; syntax and whitespace passed. Native C++ was not rebuilt.
The developer panel is opt-in and the original tree/workbenches remain. No owner
executable was delivered or desktop shortcut changed. Reproduction is in the
[guide](DEVELOPMENT_GUIDE.md#component-panel-foundation-validation).

**Publication/cleanup:** the coherent G1.6a milestone is committed and pushed to
origin/codex/freecad-1.1.4-baseline, with remote hash verification at handoff. Task-only
profiles, generated CAD fixtures, captures, logs and script packaging outputs are
removed after recording results. Tracked implementation and tests are retained.

## G1.5 implementation and acceptance - October 10, 2026

**Implementation:** schema 4 adds native imported-file catalogs with persisted
source UUIDs and pre-restore dependency checks. Importing includes nested catalogs
without placing geometry. Native linked occurrences resolve across defining files;
Sketch/Pad edits transact in the source file while retaining the assembly tab/context.
Explicit source Save writes only that file. Independent recursive copies preserve
native graphs and require an explicit placement-replacement selection. Circular
imports/nesting are refused before mutation. Schemas 1-3 remain supported with an
explicit undoable upgrade before external imports. Full contracts, save ordering,
exact-path recovery and remaining UI boundaries are in [ARCHITECTURE](ARCHITECTURE.md).

**Runtime:** twenty-three tests passed in 14.221 seconds in the verified official
1.1.4 GUI runtime using this checkout's module and an isolated profile: seven new
external-definition cases and all sixteen prior regressions. They cover nested
unused catalogs, same-name distinct definitions, source-only geometry ownership,
source Undo/Redo, domestic/external independent copies with nested shared links,
explicit selected-placement replacement and Undo/Redo, unimported targets, file and
component cycles, schema upgrade, unsaved files, missing/wrong/future dependencies,
missing definition targets, failed defining-file saves and recovery. A review-found
save-order case now refuses unsaved intermediate import catalogs before overwriting
the assembly. Native dependent-file Undo entries are expected, not evidence that
model geometry moved into the importing file.

A separate process reopened the Assembly -> Hardware -> Fasteners fixture, retained
native source UUID/object IDs and full occurrence paths, changed the external Pad
from 5 to 8 mm and saved only Fasteners. The assembly archive hash stayed unchanged;
its two occurrences updated to 32*pi mm3 and retained the 8 mm length on reopen.
Missing dependency recovery restored the original exact file/path and retried;
identity mismatches never fell back to same-named definitions. Failure preflight
opened no documents and preserved fixture archives. No owner files were touched.

**GUI:** native Sketch and Pad editors entered/exited through the second nested
external occurrence using setEdit/resetEdit. The assembly stayed active; resolved
source feature and Edit path remained correct. The normal framebuffer (3441 x 1767)
showed exactly two clean cylinder instances. Initial capture-harness attempts found
an additional native OpenGL widget and an unloaded Qt binding; selecting the active
MDI window and importing QtOpenGLWidgets resolved capture, without product changes.
This does not claim full panel, mouse-driven flow or long-session jitter acceptance.

**Build/delivery:** script-only CMake copy/install passed; all thirteen module/test
scripts matched source and syntax/whitespace passed. Native C++ was not rebuilt.
No new owner executable or panel is delivered; the desktop shortcut remains on the
archived fork. G1.6 and other groups have not begun. Reproduction is documented in
[external-definition validation](DEVELOPMENT_GUIDE.md#external-definition-validation).

**Publication/cleanup:** the coherent G1.5 milestone is committed and pushed to
origin/codex/freecad-1.1.4-baseline, with the remote hash verified at handoff.
Task-generated profiles, fixtures, captures, logs and temporary script-build outputs
are removed after the recorded checks; tracked tests remain available.

## G1.4 implementation and acceptance - October 10, 2026

**Implementation:** schema 3 supports nested domestic definitions and shared native
App::Link instances, parent-owned local placements, full occurrence paths and cycle
preflight. Native Plus Edit, Part and Body contexts carry the selected path; History
omits child links and Body rows. Legacy Part/link trees convert with native IDs,
frames and shared targets preserved, with intentional group-edge replacements
recorded. Schemas 1/2 retain their previous bounds until an explicit undoable upgrade.
The [architecture](ARCHITECTURE.md) owns the full contract and remaining limitations.

**Runtime:** sixteen tests passed in 7.358 seconds using the verified official
1.1.4 GUI runtime, an isolated profile and this checkout's scripts. Five hierarchy
cases joined all eleven existing pilot/conversion regressions. They covered shared
Pad edits in repeated parents, composed rotations/translations, moving one child
placement across all parent occurrences, Undo/Redo, cycle/cross-file rejection,
rollback, independent view contexts, stale/ambiguous paths and explicit schema upgrade.
Definitions could retain their own geometry and child components simultaneously.

A second process reopened both a newly created hierarchy and a converted legacy
assembly, retained object IDs/paths/placements, edited shared geometry and saved
separate results. In the native fixture a 2 mm radius Pad changed from 9 to 11 mm;
in the converted fixture three occurrence paths reflected Box lengths of 5 then
7 mm (volumes 60 then 84 mm3). Legacy Part and link placements, native transform
modes, geometry centers and shared targets survived conversion. The source FCStd
hash remained unchanged. No owner files were converted.

**GUI:** original Sketch and Pad editors opened through the second repeated
occurrence and exited using native resetEdit. The full Edit path remained selected
and the original 9 mm Pad remained valid. A normal viewport framebuffer capture
(2301 x 1202) showed exactly two parent boxes and two shared child cylinders, with
no extra visible stored definitions or capture corruption. The check did not claim
full panel interaction, mouse-driven acceptance or long-session jitter testing.

**Build/delivery:** script-only CMake copy/install passed; all eleven module/test
scripts matched source and syntax/whitespace passed. Native C++ was not rebuilt.
No new owner executable or full panel is delivered; the desktop shortcut remains
on the archived fork. External-file work and panel construction have not started.

**Publication/cleanup:** the coherent G1.4 milestone is committed and pushed to
origin/codex/freecad-1.1.4-baseline with the remote hash verified at handoff.
Task-generated fixtures, profiles, captures, logs and temporary script-build outputs
were removed after results were recorded. Tracked tests are reproducible through
the [guide](DEVELOPMENT_GUIDE.md#hierarchy-validation).

## G1.3 implementation and acceptance - October 10, 2026

**Implementation:** isolated `conversion.convert_file` plus schema-2 support for
native standalone geometry. Preserves native single-Body features, sketch attachment
and profile references, expressions, names, labels, object IDs and placements.
Empty files, native Boxes and static shapes/curves are supported. Unknown standalone
Part-derived geometry requires explicit fallback; loss reporting persists in the
new file. Unsupported graphs fail without an output file. The [architecture](ARCHITECTURE.md)
owns the complete conversion and schema contract.

**Runtime:** eleven tests passed in 5.253 seconds in the matching official 1.1.4 GUI
process: five conversion tests and the six existing pilot tests. A separate process
then passed reopen/edit/recompute/save of the converted Body. Final processes exited
normally with code 0. Checks used only generated fixtures in an isolated profile.
No owner document was converted or modified.

The native Body fixture retained translation/rotation, an origin-plane sketch
attachment, Pad Profile and an expression-driven Length. The converted input changed
from 5 to 7 with Length changing from 10 to 14 mm; Undo/Redo restored those values.
A fresh process verified identity/reference/placement persistence and changed the
input to 8, producing Length 16 mm and valid geometry before saving a separate file.
The original FCStd hash remained unchanged. An open source's deliberately different,
unsaved input stayed at 9 and remained dirty; conversion used the saved disk version.

Other checks covered an editable native Box, a static curve, a valid empty file,
explicit geometry-only recovery and persisted warnings after reopen, rejection of
multiple roots, injected save failure, existing-destination protection and staging
cleanup. Schema-1 files reopened and saved without upgrading. Adding a new sketch
to a converted direct-geometry component still creates the backend Body correctly.
The new converted file deliberately has a distinct Document.Uid, with source/output
UUIDs recorded in ConversionReport; native object IDs remain stable except for the
explicitly reported replacement of a geometry-only fallback object.

**Build and delivery:** script-only CMake build/install passed; all eight scripts
matched source byte-for-byte and syntax/whitespace checks passed. Native C++ was
not rebuilt. No new owner executable, conversion dialog or full panel is delivered;
the desktop shortcut remains on the archived fork. No unrelated workbench/UI
behavior was changed or baseline display testing repeated.

**Publication/cleanup:** the coherent G1.3 milestone is committed and pushed to
origin/codex/freecad-1.1.4-baseline with the remote hash verified at handoff.
Task-generated profiles, fixtures, logs and temporary script-build outputs were
removed after recording results. Tracked fixtures remain reproducible through the
[guide](DEVELOPMENT_GUIDE.md#legacy-conversion-validation).

## G1.2 implementation and acceptance — October 10, 2026

**Implementation:** a new opt-in script module under src/Mod/FreeCADPlus and its
CMake inclusion. One native file root, domestic Part001 catalog definition and
linked occurrence; native per-view explicit Edit; automatically owned backend Body;
native Sketch/Pad adapters; Body-free history projection; validated schema-1 `.cadprt`
open/save. No archived application code was restored. Original native application
and workbench source and submodule pins remain unchanged. The [architecture](ARCHITECTURE.md)
owns metadata, invariants and pilot limits.

**Runtime validation:** this checkout's scripts loaded into the verified official
1.1.4 executable listed below, with an isolated temporary profile. Six regression
cases passed in 2.109 seconds: structure/empty file, per-view Edit isolation,
modeling/ownership/rollback/Undo/Redo, persistence, future-schema/failed-save
protection, and unchanged native legacy modeling. All final test processes exited 0.

The rectangle Sketch -> Pad produced 1000 mm3 at 5 mm and 1600 mm3 at 8 mm;
Undo/Redo restored both states. Invalid Pad and unowned geometry transactions
rolled back. A valid empty component file saved successfully. Selecting a component
while in File Edit did not grant the adapter an editing target. Independent views
retained separate contexts.

Exact `.cadprt` filenames, preserved CheckExtension, idempotent reopen, native
Document.Uid/object names/IDs, linked targets and rotated/translated occurrence
placement passed. A second process reopened the saved pilot, changed its native
Pad to 7 mm (1400 mm3), recomputed and saved a separate edited file. Future-schema
files were refused without content changes; a native save failure preserved the
prior valid file, pending edit and dirty state. A renamed FCStd was refused as
unversioned. A normal FCStd native Body/Sketch/Pad control remained functional.

**GUI validation:** the pilot sketch entered/exited the original Sketch editor.
The original PartDesign_Pad command opened its native task and accepted through
its existing OK button, producing a valid 2000 mm3 solid and the correct Body Tip.
The normal viewport buffer (2301 x 1202) showed one clean solid with definition
hidden and linked instance visible. Capture used the previously established
framebuffer-read procedure. Full panel, physical monitor and long-session jitter
acceptance are not claimed.

**Build:** this script-only module configured, copied and installed successfully
using the repository's CMake helper and existing Ninja. No unchanged native C++
code was rebuilt. Build/install outputs were byte-compared to source. No new owner
executable was produced; the desktop shortcut still targets the archived fork.
This is a development pilot, not a delivered component-panel UI. Original file and
workbench commands are not globally overridden. The full panel is G1.6.

**Publication and cleanup:** the coherent G1.2 milestone is committed and pushed
to origin/codex/freecad-1.1.4-baseline, with the remote hash verified at handoff.
Task-generated profiles, fixtures, captures, logs and the temporary script-build
harness/output were removed after recording these results. Tracked tests remain
reproducible using the [development guide](DEVELOPMENT_GUIDE.md#component-pilot-validation).

## Clean FreeCAD 1.1.4 baseline

Owner requested the clean latest stable source in the existing fork on October 10,
2026. Official releases/latest resolves to 1.1.4; 26.3rc1 is separately labeled a
release candidate. Selected official commit:
4fd3bf320d9566a27e60069fc8387448aaa3a094.

Local branch: codex/freecad-1.1.4-baseline. Source checkout and release-pinned
submodules are present. Original tracked source matched the official tag before
the documentation/ignore overlay. Four stable submodules replace the previous
seven recursive modules. Old dependency/cache remnants were removed only after
3,740 files in 45 directories matched the verified source archive.

Preserved the five UI specifications, source evidence, original documents/icons,
unverified-change inventory and archive reference. Historical implementation
records now live under archive/pre-restart-docs. Active source links in the review
inventory point to the immutable old-fork commit, not similarly named stock files.
No owner requirement has been approved or rejected by this transition.

Integrity checks pass: all original application source matches upstream 1.1.4;
all four pinned submodules are clean; requirement wording in the five specifications
is unchanged apart from evidence-link destinations; 664 historical documents/assets
are byte-preserved. Active documentation links/icons and staged whitespace pass.
Published baseline commit f608ea07afffa1ed3a426b09d207b59bf4e8bfd7 to
origin/codex/freecad-1.1.4-baseline and verified the remote hash. GitHub default
branch and local origin/HEAD now point to this baseline. Old main and the archive
tag remain intact. A final documentation commit records this completed handoff.
Committed archival blob hashes also match all 664 preserved documents/assets.
Temporary source staging was removed after checks. The subsequent runtime check
below uses the official binary; this checkout has not been compiled locally.

## Stable baseline inventory and light runtime check â€” October 10, 2026

**Result: provenance, source integrity, core functionality and the light baseline
display check pass.** The earlier viewport artifacts were reproduced only through
the capture method; direct display-buffer reads are clean. This is a bounded
baseline check, not exhaustive GUI acceptance or an owner-ready Plus build.
No application source was changed.

### External release evidence

- [Official FreeCAD 1.1.4 release](https://github.com/FreeCAD/FreeCAD/releases/tag/1.1.4):
  published September 28, 2026; neither draft nor prerelease. The latest-stable
  endpoint selected this release; 26.3 RC1 is a prerelease.
- Release commit `4fd3bf320d9566a27e60069fc8387448aaa3a094` has successful upstream
  [Build Release](https://github.com/FreeCAD/FreeCAD/actions/runs/36432494038) and
  [FreeCAD master CI](https://github.com/FreeCAD/FreeCAD/actions/runs/36431033844)
  workflow runs. This is publisher release/CI evidence, not an independent
  certification of this PC or a guarantee of every operation.
- Original source, workbench definitions, build files and tests still match
  `upstream-1.1.4`. Only the instruction/documentation/ignore overlay differs.
  All four release-pinned submodules are clean.

### Local package inventory

The tested executable is a fresh official portable package on this PC, separate
from older Plus builds and any separately installed FreeCAD. It reports exactly
this checkout's source commit. It is not a locally compiled fork binary.

| Item | Observed value |
| --- | --- |
| Package | `FreeCAD_1.1.4-Windows-x86_64-py311.7z`, 418,088,341 bytes |
| Package SHA256 | `4828741fc91ee37fafcdb97a1abacb18b04ba451ac4372d9ff7a7349b36f4d6d`, matches publisher release digest |
| Executable SHA256 | `7b38c5d5aa2c74f830539c1c5c44cbf6e3e8e157292c718f9ee24ac6d3e12cf6` |
| Windows signature | Valid; The FreeCAD project association AISBL |
| FreeCAD runtime | 1.1.4, revision `20260928 (Git shallow)`, commit `4fd3bf320d9566a27e60069fc8387448aaa3a094` |
| Python / Qt / Open CASCADE | 3.11.14 / 6.8.3 / 7.8.1 |
| Payload after checks | 35,589 files; 2,307,887,823 bytes, including runtime-created caches |
| Local source build | Not configured or compiled; cached 26.3 LibPack is not assumed compatible with 1.1.4 |

Payload directory:
`C:/Users/GAMING-PC/Documents/_temp/freecad/test-builds/freecad_1.1.4_official_baseline/FreeCAD_1.1.4-Windows-x86_64-py311`.
Executable: `bin/freecad.exe` beneath it. The verified download is retained under
`test-builds/dependencies/FreeCAD-1.1.4-official` for reproducible extraction.
Both are useful baseline dependencies, not superseded builds.

All 19 registered workbenches activated successfully: Assembly, BIM, CAM, Draft,
FEM, Inspection, Material, Mesh, OpenSCAD, Part Design, Part, Points, Reverse
Engineering, Robot, Sketcher, Spreadsheet, Surface, TechDraw and Test Framework.
`NoneWorkbench` is additionally registered as the empty workbench.

The package contains 30 module directories: AddonManager, Assembly, BIM, CAM,
Draft, Fem, Help, Idf, Import, Inspection, Material, Measure, Mesh, MeshPart,
OpenSCAD, Part, PartDesign, Plot, Points, ReverseEngineering, Robot, Show, Sketcher,
Spreadsheet, Start, Surface, TechDraw, Test, Tux and Web. Module directories are
not all selectable workbenches: upstream MeshPart does not register its own
workbench, and Start is a command. No Plus workbench filtering was applied.

### Local checks and limits

Checks used the actual GUI executable's Python/Qt APIs with temporary
`FREECAD_USER_HOME`, `FREECAD_USER_DATA`, `FREECAD_USER_TEMP`, user and system
configuration paths. Existing owner preferences and addons were not used.

| Check | Result |
| --- | --- |
| GUI startup, runtime identity and workbench activation | Pass; all 19 registered workbenches loaded |
| Sketch solver and Pad | Pass; constrained 20 x 10 mm rectangle padded 5 mm produced a valid 1,000 mm3 solid |
| Recompute, Undo and Redo | Pass; Pad length 5 -> 8 mm changed volume 1,000 -> 1,600 mm3; Undo and Redo restored both states |
| Pocket | Pass; radius 2 mm, depth 3 mm produced a valid 1,562.300888 mm3 solid |
| Spreadsheet expression and native Link | Pass; cell-driven pocket depth updated model and linked instance; 30 mm instance offset retained |
| Part Boolean | Pass; box/cylinder cut produced a valid solid with expected volume |
| STEP and STL | Pass; STEP export/reimport preserved volume; STL reopened as a solid mesh with 124 facets |
| FCStd persistence | Pass; 15-object model, expression and link survived save/reopen and separate-process restart; subsequent edits recomputed correctly |
| Model image export | Pass; visually inspected image shows both solid instances and their circular pockets correctly |
| Event processing and process exit | Pass; timed Qt callbacks and view switching completed; successful primary and cold runs exited normally with code 0 |
| Baseline viewport rendering and responsiveness | Pass in the focused follow-up below; capture-induced artifacts isolated, camera/resize/workbench checks clean. No comprehensive jitter benchmark claimed |

The primary run passed 10 automated check groups and the fresh-process run passed
four, including repeated startup/render/event-loop checks. Successful capture calls
alone do **not** establish correct visible rendering. The primary run took about
30 seconds, the cold run about 12; these include initialization and test delays,
and are not startup benchmarks. No exhaustive suite, complex real-world assembly,
CAM machining, FEM solver, long-duration interaction or manual jitter comparison
was performed.

Initial automation waited at BIM's normal welcome dialog. Only the task-owned
process was stopped; BIM `FirstTime=false` in the temporary profile allowed the
check to finish. A later capture-only harness used an unavailable compatibility
import; correcting it to PySide6 allowed that probe to finish. Neither interruption
is counted as an application crash.

OpenSCAD's workbench loaded, but reported its external OpenSCAD executable was
not found. Operations requiring that program are not verified or ready. Other
external solvers/toolchains were not validated.

### Display gate resolved â€” October 10, 2026

The owner requested resolution and was unavailable for manual tests. The agent
completed an automated comparison and interaction check using the same official
binary with fresh temporary settings. Native computer-use inspection still failed
to initialize (Windows sandbox helper setup), so FreeCAD's own GUI/OpenGL APIs
provided the evidence. No owner visual test or mouse-driven test is claimed.

**Finding:** `QOpenGLWidget.grabFramebuffer()` produces the stippled/colored image
on this system. Reading the existing viewport framebuffer directly with
`glReadPixels`, without invoking a capture-triggered redraw, produces the correct
image, including both blue solids, circular pockets, navigation cube and axes.
The normal display buffers before capture, after capture and after an ordinary
redraw were visually clean and byte-identical. This isolates the observed defect
to the capture path; it does not establish the precise underlying Qt/Coin/driver
fault. No application or graphics-driver workaround was necessary.

| Evidence | Observed result |
| --- | --- |
| Renderer | NVIDIA GeForce GTX 970/PCIe/SSE2; OpenGL 4.6.0 NVIDIA 560.94 |
| Qt / display scaling | Qt 6.8.3; device pixel ratio 1.5 |
| Initial display buffer | Default FBO 2 was bound; color attachment read; no OpenGL read error |
| Clean before/after/redraw images | All SHA256 `798ad968468a15cfc27962dcabf38c17f78e8baaea4834a6d165fd881a6ea040` |
| Corrupt Qt capture | SHA256 `9fb219e96b5cdf5ee91f865e2aa79dc63e906e1d79f05c14bc09569222b68133` |
| Camera changes | Front view, 13 orientation updates through 48 degrees, zoom to 80% of prior camera height, and restored isometric view completed |
| Window resizing | 1280 x 900 -> 1100 x 760 -> 1280 x 900 logical window sizes; viewport resized correctly |
| Workbench changes | Part -> Sketcher -> Part Design completed with clean viewport buffers |
| Display captures | Eight interaction-stage buffer reads, all without OpenGL errors; inspected front, rotated, zoomed, resized, switched-workbench and restored views were clean |
| Idle stability | Final view and repeat after a one-second idle interval were byte-identical: SHA256 `057eba7ce2c0cf4f4f4adea10f3feda72f22864970fb965b1f7307c38cc44252` |
| Event processing | 262 callbacks on a 50 ms timer; largest observed gap 0.344 seconds, including workbench initialization/capture overhead |
| Geometry and exit | Sample remained a valid solid at its expected volume; successful diagnostic and interaction runs exited with code 0 |

The first interaction harness omitted the Pivy camera binding import and stopped
advancing at zoom. Only its own process was terminated; importing the binding made
the complete rerun pass. This was a probe error, not an application crash. A Pivy
SWIG deprecation warning did not affect the completed check.

This closes the light baseline display gate without requiring owner testing.
It establishes clean rendered viewport contents and bounded API-driven interaction
on this PC; it is not a monitor/video capture, frame-rate benchmark, long-session
stress test, or proof about the archived fork's unrelated UI jitter. No source,
owner settings, global graphics settings or driver changes were made. The
[development guide](DEVELOPMENT_GUIDE.md#viewport-capture-validation) records the
capture method for future checks.

The existing desktop `FreeCADPlus.exe - Shortcut.lnk` still targets
`test-builds/freecad_plus_2026-10-10_part_types_payload/FreeCADPlus.exe`, with that
payload as its working directory. It launches the archived fork, not this baseline.
The official package is retained for baseline verification; no new owner build,
shortcut delivery or release is claimed. Temporary macros, test profiles, models,
logs and captures are removed after recording this durable result.

## Recovery references

Verified source archive and restoration evidence: [ARCHIVE_REFERENCE.md](ARCHIVE_REFERENCE.md).
Previous fork final main: b3d8a0a2fe532ca1693132eac5ab24a2bd1651c2.
Archive tag: archive/freecad-plus-2026-10-10, checkpoint
29496214b34a53fa1d479f35ab5669b41ed4fb18.
The old main history remains available; no force-push or history replacement is used.
## Working installation · December 20, 2026 · PLM startup and spline editing

The protected GUI harness verified configured PLM startup, both Start
fallbacks, repeated Start tabs from the plus button, and exact Recent Files
revision order. In a disposable copy of P-51 draft V01-B, the harness verified
double-clicking an existing spline on the canvas and in Sketcher Elements,
and checked that the viewport context menu omits spline-specific commands.

## Working installation · Sketcher through-point editor

The native Sketcher build was checked with the guarded harness using a
disposable P-51 V01-B copy. The harness removed a pre-existing redundant
constraint in that copy and seeded an editable spline in Fuselage side
contours. It verified handle edits with Tasks open and closed, Straight Point
handle lengths, line-to-curve tangency, a line-to-curve corner, and the forced
corner at a line-to-line join. Run ID `abc7e25f-d835-4cce-b518-ccdc3759ed59`.
The working installation received the tested Sketcher binary. The live model
and catalog were left intact.
