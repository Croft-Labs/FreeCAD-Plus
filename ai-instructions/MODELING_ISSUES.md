# FreeCAD Plus modeling issues

Use this log for the next modeling checkpoint. Add one entry per distinct
issue under Open. For a repeat, update the existing entry with the new
conditions or frequency. Save the work through Croft PLM before trying a
workaround. Stop if continuing could damage the part or lose edits.

Record the date, installed version or update, part and feature, steps to
reproduce, expected and actual results, impact, and any safe workaround.
Include a diagnostic timestamp when useful. Keep private file paths, PLM
identifiers, inventory records and personal data out of this shared file.

## Open

<!-- Add entries here using a short heading for each issue. -->

### Interpolated wing loft twists between airfoil stations

December 20, 2026, Plus 2.0.0. In a saved outer mold line study, open a
smooth solid loft with five closed 3D airfoil curves. The outer panels
fold over between the break and tip sections even though the tool
reports one solid. Turning on **Ruled surface** removed the visible twist
and retained the five sections. The corrected draft remains unreleased
pending contour and continuity checks. A smooth loft still needs reliable
section correspondence or validated leading- and trailing-edge guides.
The additive volume check below protects the downstream union. The smooth
loft itself still needs a reproducible section-correspondence case.

December 28 development check. The aligned five-station regression passed
the symmetric taper check and the optional −6°, −3°, 0°, −3°, −6° angles
in a second case. Sampled profile points met the rotated surface. This
fixture does not qualify the original study for release.

### Boolean union can remove solid volume when an upstream loft self-intersects

December 20, 2026, Plus 2.0.0. Open the last additive loft of a scale
airframe, view its side elevation, and switch between **Tool volume**
and **Show final result**. The intake lip and outlet fairing produce a
tool that extends below the fuselage and follows the side drawing. The
lower scoop is visually absent from the fused silhouette even though
the task reports one solid. The failed union lost 8.9% of the target
volume. Reversing the scoop sections, disabling refinement, and using
a standalone Boolean Union with 0.1 mm fuzzy tolerance did not recover
the contour. Feature-by-feature checks isolated the self-intersections
to the upstream smooth canopy loft. Switching that loft to ruled
interpolation and fusing the separate scoop restored its full visible
depth and produced one closed solid with a positive volume increase.
Both main wingtips were rounded and checked against the reference plan.
The finished model is released for nominal envelope reference. Detailed
checks still report C0 continuity and curve-on-surface errors. The
application should detect material loss on an additive Boolean operation.
The candidate now rejects additive Boolean and loft results that lose
material compared with their inputs. Native Boolean and loft regression
tests pass. The candidate does not repair an upstream self-intersection.

December 28 development check. Total volume can increase despite missing
target geometry. Boolean Union and additive Loft now also subtract the
final shape from each input and reject residual material above tolerance.
This catches the masked loss case. Existing upstream defects require editing.

### A copied sketch can lose custom properties used by its constraints

December 20, 2026, Plus 2.0.0. In a split component, add a custom
`App::PropertyLength` to a sketch and bind a named diameter constraint
to it. Use the sketch as a Pad profile. In the isolated native fixture
the recomputed profile reported that `PitchLength` was missing from
`Envelope001.Constraints`, and the Pad had a null shape. With the
expression removed, the Pad had a valid shape, but the sketch still
lacked its custom tooth-count property. The completed models use
ordinary diameter constraints and store reference metadata on the
component definition. Preserve sketch properties and their expression
bindings when the defining profile is copied.
An isolated native copy preserved the custom property and named constraint
through parameter changes and save/reopen. The original failure remains
open pending a reproducible source sketch.

December 28 development check. The independent part copy retained a
custom pitch length driving a named diameter, tooth count and expression.
Changing only the copy changed its pad volume in proportion to diameter
squared. No failure reproduced with the disposable fixture. Keep the
source-specific case open until we have an example that fails.

### Full-length strip thumbnails lose recognizable detail

December 20, 2026, Plus 2.0.0. In Grid, inspect thumbnails for long,
narrow components such as LED tape. The isometric fit shows the full
length but reduces the width to a thin line. A future renderer can pair
the full view with a close-up of a representative section. The native
read-only document can be zoomed to inspect the current models.
The proposed full-strip render with a detail inset is awaiting visual review.

December 28 development check. Owner approved the full view and detail
inset. The development renderer now uses this composite for slender parts.
Synthetic strip and normal-aspect tests passed. The interactive 3D preview
continues to use the original renderer.

### Dense pattern preview delays access to the feature parameters

December 20, 2026, Plus 2.0.0. In a native read-only document, open the
Linear Pattern feature for a straight 300-occurrence LED strip from
Components → History. The app stopped responding during initial preview
construction. The pattern task eventually opened with the correct count
and spacing, and Cancel returned to the saved view. Consider showing the
inputs immediately and deferring or simplifying the initial preview for
dense patterns, especially during read-only inspection.
The candidate opens saved patterns with at least 128 estimated occurrences
in manual preview mode. A native 300-occurrence regression verified that
the fields open before geometry evaluation and Update preview renders all
300 occurrences.

### The release dialog still labels CAD rows Part or Assembly

December 19, 2026, Plus 2.0.0. Select a draft in All Components and
open Release. The main list calls it Component, while Release exposes
Part and Assembly as types and filter values. The release and dependency
checks worked. Align the labels across release review and other shared
PLM forms while preserving the sourcing and dependency distinctions.
The candidate shows Component in the Release table and retains structure
filters as With subcomponents and Without subcomponents. The native
release-filter regression and disposable release workflow pass.

## Verified repairs · December 17, 2026

The original reports below are retained as reproduction steps.

- December 20, 2026. Check In and Release now queue persistent JPEG jobs
  in a separate hidden FreeCAD process. The live check-in populated both
  thumbnail views. A disposable native fixture verified new rendering at
  check-in and byte-for-byte reuse when the release matches the draft.

- The Clone browser skips excluded links and unloaded identities. Saving
  an external pattern, reopening it, promoting and moving its occurrence
  now preserves the mapped names through preview, save and recompute.
  Four nested patterns reproduced the native string hasher warning.
  Transferring the occurrence names for both selection and preview removed
  the warning on the same geometry.
- Exclusion snapshots assigned materials before detaching the source. Two
  different densities in a united clone survived both exclusions and reload.
  Old files with no material snapshot may need the child reconnected once.
- Closing a purchasing tree releases its event targets. Reopening binds the
  current tree. Tested with deletion, both browsers and link edits.
- The [sketch retry](#on-view-dimension-entry-sometimes-needs-another-confirmation)
  reproduced with single-insertion drafts. Edited Tab now locks the value.
  Both rapid insertion and typing passed for a circle and centered rectangle
  with pointer motion. Untouched Tab still advances without a constraint.

### Clone cannot browse new children after earlier sources were excluded

December 17, 2026, Plus 2.0.0 with the December 16 engineering update.
On a Colorduino display driver, add four read-only connector revisions,
promote the bodies, exclude their sources and save. Pattern the sockets,
mirror the terminals, save and close the four read-only views. Keep the
parent open. Add a programming header and tactile switch from two other
read-only revisions, place them and save. Choose Clone → Browse direct
children.

The picker should offer the two loaded children. On two attempts it did
not open. The notification reported `ValueError: Definition does not
belong to this file` in `document.history` via `geometry_picker.names`
and `geometry_picker.choose`. The cause has not been isolated.

The Clone task stayed active. Clicking a visible face of each new child
in the viewport selected its complete final body. Verify both source
names in the list, accept the clones, exclude the two children and save.
The saved driver retained both multicolor bodies and all six exclusions.

### Croft purchase columns reference a deleted tree after closing a view

December 16, 2026, Plus 2.0.0 with the materials update at `e5d2f42fc2`.
While building a Feather controller, open several checked-in header and
connector revisions from All files in Croft PLM. Add the loaded parts to
the parent, place the references, promote the final bodies and exclude the
children. Save and check in the parent alone. Close the parent, the Croft
workspace and the read-only views in succession with Ctrl+F4. Check the
notification list as the workspace closes.

Expected the purchase columns to stop tracking the closed tree. The
notifier reported a repeated RuntimeError for an already deleted PySide6
QTreeWidget in `plm_purchase_columns.py`, line 110, in `eventFilter`
at the call to `self.view.viewport()`. The notifier obscured part of
the task area. This also appeared earlier in the session. The exact
destruction order that triggers it still needs isolation.

Save and verify the parent first. Check for a real save prompt before
closing each remaining read-only view. The component browser could
reopen and duplicate the checked-in assembly in this session. Both
saved files retained their six promoted solids and five excluded sources.

### Natural appearance warns about missing topology on promoted headers

December 16, 2026, Plus 2.0.0 with the materials update at `e5d2f42fc2`.
Open released ten-pin straight and five-pin right-angle headers read-only.
Each has a two-color patterned body and an excluded seed. In a new I/O
expander, use Add existing for both, place them, and clone the complete
“Mating positions” patterns. Set both occurrences to Excluded and pattern
the straight clone as two rows. Fit the assembly and save through Croft.

Expected the cached header colors to remain available without repair
warnings. The notifier reported missing source objects or topology for
several natural appearance updates during insertion, promotion and
patterning. The pattern warning appeared even though both rows showed
dark housings and gold pins. The first save after patterning had pending updates on
the parent part and its instance. No invalid geometry was reported.

Save, recompute and save again. Check the actual clone geometry, colors
and excluded references before check-in. In this case the pending flags
cleared, both source links remained unloaded, and the saved bus connector
and two-row pattern retained both face colors. No header edits were needed.
The warning source still needs an isolated reproduction.

The same warning appeared with the Feather board while adding two
straight headers with twelve and sixteen contacts from checked-in
drafts. Recompute and save preserved both colors on the two promoted
patterns and all five exclusions. The independent controller variant
also retained both colors after editing its component positions.

## Verified repairs · December 16, 2026

The following five reports are retained for reproduction. The updated
runtime handles the operations going forward. No saved model was rewritten.

- Extrude Subtract carries the Union palette onto retained faces. New bore
  walls use the adjacent contributor with the longest shared boundary.
  Explicit result paint remains an override.
- Thin parallel airfoil loops use aligned seams and shape-preserving span
  interpolation. Read-only evaluation of the five original curves gave a
  271.2 mm chord at 620 mm span, previously 36.8 mm. The fuselage and four
  later additions each produced one valid solid. Reopen the draft, recompute
  the wing and check the top view before deciding whether to release it.
- Apply now resets rotation as an angle. The repeated task accepts degrees.
- Recoloring a Union input refreshes its inherited colors. For an older stale
  Union, reaccept its edit and verify any earlier manual paint.
- History removes the final Union and its own otherwise empty Body together.
  Remaining dependencies block deletion. The operation supports Undo.

### A pocket after a multicolor Union can turn the whole socket gray

December 16, 2026. FreeCAD Plus 2.0.0 through `3e22036d95`.
XT90 female socket, two axial contact bores.

1. Unite a yellow keyed housing and a gold terminal pair. The terminals
   extend slightly past the nose and project from the rear of the housing.
2. Sketch two 4.5 mm circles on 11 mm centers with a linked sketch
   pattern. Extrude Subtract both through the nose of the Union.
3. Recompute, save through Croft and inspect the fitted isometric view.

Expected yellow on the case and gold on the unchanged contact faces.
The resulting solid appeared entirely gray. The saved Union still had
23 face materials while the final body showed a single default gray.
The cut was valid, but the two materials could no longer be distinguished.

Verified workaround in the same working file after saving. Undo the cut
and Union. Use the same constrained sketch in two Extrude Subtract
operations, one on the housing and one on the terminals. Confirm their
separate finishes, then Unite last. The saved result had one solid with
27 faces and 27 matching appearance entries in the two intended colors.
The same approach survived the two smaller socket sizes.

### A five-section wing loft can pinch and twist despite a one-solid preview

December 16, 2026. FreeCAD Plus 2.0.0 through `3e22036d95`.
RC airframe exterior study, main wing.

1. Make five smooth closed 3D Curves on parallel XZ planes, in span order.
   Use matching leading-edge starts and the same traversal on each airfoil.
   Put the tips at ±914.4 mm, intermediate sections at ±252 mm and root at zero.
2. Loft Add these five curves to the fuselage. Check the preview, save through
   Croft, hide the curves and look straight down on the whole wing.

Expected the sections to preserve the taper on both sides. Both outer panels
twisted into narrow pinches. The preview reported one solid. The saved loft
had no error and had Ruled surface off, despite an attempted click on the
option. It is unclear whether the click registered. A solid count alone cannot
verify the planform. Kept the draft unreleased. Check the option visually and
inspect the top view before accepting a repair. No verified workaround yet.

### Reference image rotation can display a length after Apply

December 16, 2026. FreeCAD Plus 2.0.0 through `3e22036d95`.
RC airframe study, orthogonal reference images.

1. Attach the top image to XY, expand Offsets and rotation, and choose Apply.
2. Apply a second image on XZ. Choose YZ for the third image and type
   `90 deg` in Rotation on plane.

Expected an angle field throughout. The field changed to millimeters after
Apply and rejected the explicit angle as incompatible. The bare number
`90` was accepted and displayed as 90.00 mm. Verified the front image
was upright and the saved orientation corresponded to a 90-degree in-plane
turn. Use the bare numeric angle and verify the preview for this case.

### Existing Union keeps the original colors after recoloring its inputs

December 16, 2026. FreeCAD Plus 2.0.0 through `3e22036d95`.
Brushless motor, rotor bell and mounting base of a duplicated model.

1. Duplicate a saved three-color motor. Adjust its dimensions. Use
   Appearance on the fillet and the final mounting cut upstream of Union.
   Change the bell from orange to black and the base from gray to red.
2. Save through Croft. Open the existing Union, confirm its preview,
   change the result nickname, accept and save again.

Expected the updated Union to reflect the new input colors on the
corresponding faces. The saved input features had black and red materials.
The Union still had the old orange and gray alongside the steel shaft
after both saves. This affects identification of variants. A new Union
correctly took the new colors. In this saved duplicate with no downstream
features, I removed only the final Union, showed the source tips again,
added the variant's front shoulder and rebuilt the Union. Verified one
solid with all three intended materials and seven constrained sketches.
Do not remove a feature with dependents to work around this.

### Removing a final Union leaves an empty Body

December 16, 2026. FreeCAD Plus 2.0.0 through `3e22036d95`.
Same motor copy. Save the model, select just the last Union in History,
press Delete, show its three source tips and make a new Union. Save again.
Expected the removed result's container to be gone, as with the earlier
pattern deletion repair. The old container remained with no tip, no
members and no solid, with visibility enabled. It did not appear as
geometry. Counting visible containers alone overstates the result count.
Verify the actual tips and solids. The new Union had one valid solid.

## Withdrawn · December 15, 2026

### Copy a saved design into an existing part's next draft

The owner withdrew this proposal after preview. For an existing part,
add the source as a direct child, promote the required whole bodies with
**Clone** and set the child to [Part Type → Excluded](PARTS_COLLECTIONS.md#excluding-an-independent-child--december-15-2026).
Clone brings over the resulting geometry. For a header with a different
position count, clone the repeating unit and create the editable pattern
in the destination. Verify the row count and contact style as well.

## Verified in development · December 15, 2026

These tests used disposable documents and a separate profile. Owner-session
confirmation is pending. See [development checks](WORK_STATE.md).

### Add existing sometimes stays open after Done

December 15, 2026, Plus 2.0.0 after the Save Collection update
(`eb8a066598`). Observed with the water level, optical pulse and tachometer
boards using Windows accessibility controls. Manual reproduction is pending.

1. Save the board and open a checked-in header read-only through Croft.
2. Return to the board and choose Assembly > Add Component > Add existing.
3. Select the header, enter offsets for one occurrence, press Tab and click Done.

Expected one occurrence and a closed task. On these three boards the
first click left the task open with the correct coordinates, one preview
and no error. The parent still showed no unsaved change. This makes it
unclear whether the placement committed. A focus change or input timing
may account for the first click.

Wait for the panel to settle. Check the occurrence count and the active
task before retrying. Only if the task is still open and no instance was
added, click Done once more. Each board then showed exactly one occurrence.
Placement, Clone, Excluded and check-in all succeeded.

**Development check, December 15.** Tab could focus the underlying numeric
control. A delayed preview restored the Ready line while the pointer was
down and moved Done by 22 pixels. Only the visible editor takes focus now,
and the status line retains its space. A disposable read-only PLM source
placed exactly once at the three entered coordinates on one press and
release. The test also completed Clone, Excluded, check-in and reopen.

### On-view dimension entry sometimes needs another confirmation

**December 17 follow-up.** See the [verified repairs](#verified-repairs--december-17-2026)
for the reproduction, changed input handling and regression coverage.

December 15, 2026, same installed version. On the optical pulse board,
start a center circle or centered rectangle with Position and dimensions
enabled. Enter the coordinates, confirm the center, then enter and confirm
the size. The expected result is a committed profile with driving dimensions.
During keyboard automation the circle remained a preview once, and the
rectangle showed a locked height and an active width after confirmation.
Sketcher still reported an empty sketch. Manual reproduction is pending.

Check the active field before proceeding. Confirm a remaining correct
dimension with Enter. If the preview is wrong and the sketch is still
empty, end only the drawing tool and enter the dimensions again. Verify
the dimension table and Fully constrained status before exiting Sketcher.

**Development check, December 15.** Reproduced a lost draft when a pointer
move refreshed the unlocked value during entry. The active field now keeps
the typed draft while the label moves. Center, size, Tab and Enter with
interleaved pointer movement produced one fully constrained circle and
one centered rectangle. The exact input timing in the original session
is unknown.

**December 16 observation, materials update at `e5d2f42fc2`.**
While entering enclosure features with Position and dimensions enabled,
several circles and rounded rectangles still showed Empty sketch after
the final confirmation. On a centered clasp slot 18 mm wide and 4 mm high,
the size editor stayed active. A second Enter committed the correct
dimensions. When the preview values were wrong, ending only the drawing
tool and reentering the dimensions worked. All affected sketches were
fully constrained before exit. The cause remains unconfirmed.

### A filleted pushbutton head can look gray while Appearance shows red

December 15, 2026, Plus 2.0.0 with the viewport update at `4b1f33368d`.
On the 22 mm emergency stop switch, color the head red, fillet the upper
rim to 2 mm, then open Text to add the sign lettering. Expect the rounded
head to remain red. In one session it appeared gray, although Appearance
on the final fillet still showed `#CB211F`. The exact trigger is unconfirmed.
The mismatch makes visual review unreliable.

For this uniformly colored head, select the final rim feature in History,
reapply red in Appearance, then save and check the thumbnail. Using
`#CE211F` restored a red head in the saved view. Avoid recoloring an
entire result if it has different finishes on individual faces.

**Development check, December 15.** The three-face cylinder passed three
materials to a four-face fillet. The renderer needs one whole-shape
material or an entry for every face. Uniform inherited finishes now use
one material. The scene graph retained the red through save and reopen.
Distinct colors and transparencies remain separate. Existing saved parts
were left untouched.

### Selection lists retain the previous feature name after a nickname change

December 15, 2026, Plus 2.0.0 with the viewport update at `4b1f33368d`.
Observed on the locking toggle and miniature paddle switch. Duplicate a
pushbutton, change the cap extrusion nickname in History to “Locking
sleeve”, save, then select its top edge in Fillet & Chamfer. Expect the
current nickname in the selection list. The list still showed “Push cap”
beside Edge3. On the paddle switch, Extrude Add showed “Button stem”
after selecting “Panel bezel”. Appearance also showed the old names for
two renamed bodies. These labels make the target ambiguous.

The selections and saved geometry were correct. Select the current
History row, verify the highlighted shape, location and preview, then
check the saved result. Do not change internal names to align the labels.

**Development check, December 15.** Fillet, Extrude Add, Loft and Appearance
resolve explicit History nicknames for their picks. Clearing an override
restored the numbered name in the test. The saved label, selected feature,
edge and geometry references did not change.

### Intermittent access denial during Save Collection

The working session recorded Windows error 5 on December 15 at
22:39:55 and 22:40:16 UTC for 31 drafts and 22:51:30 UTC for 46 released
revisions. In both cases, a later manual save under the same name worked.
Both original collections passed their index and archive checks.

Holding a nested file open reproduced this failure on Windows. The
original process holding the file is unknown. The fix retries the last
rename for temporary Windows access and sharing errors, reusing the
verified snapshot. Both collection sizes recovered automatically in
development. A competing save under the same name was preserved.
See the [diagnostic events](DIAGNOSTICS.md#what-is-recorded).

### Bill of Materials can leave an unowned object after a second launch

December 15, 2026, Plus 2.0.0 through `42e1f5a37c`. Dual-output slide
potentiometer, three-pin header placement. The saved board, grip and
lettering were clean before adding the read-only header. At 19:25:21 UTC
the session recorded `Assembly_CreateBom` failing at `showDialog` with
“Active task dialog found”. A Bill of Materials task was visible. The
trigger for the extra invocation was not established.

Reproduction to check in a disposable part: add a saved component, edit
its Link Placement, open Bill of Materials and invoke it a second time
with the panel open. Cancel the panel and refresh Components. Expect no
new BOM or ownership change on failure or Cancel. In this session the
assembly became inspection only at 19:26:01 UTC. Inspect import identified
one unowned `Bill_of_Materials` of type `Assembly::BomObject`. Retry did
not restore ownership. Saving and promotion were blocked. Preserve the
clean Croft draft and avoid running the command while a task is open.

Development verification in `3bee7953f8`. Reproduced the extra launch
committing the first sheet. Reopening the command is guarded while a task
or placement edit is active. Export uses a separate document. Cancel,
failed launch and failed export left no orphan. A disposable Croft draft
retained the read-only child's placement through promotion, save, check-in
and reopen. See [development checks](WORK_STATE.md) for the limits of
native spreadsheets in component files.

### Resume New shows the original automatic number after renumbering

December 15, 2026, Plus 2.0.0 through `fdcdabd304`. Multi-row header.
Create a new Croft part, edit its number in Parts, save, close and choose
Resume New before first check-in. Expected the saved engineering number.
The picker retained the initial automatic number beside the correct name.
This can make similar pending parts hard to identify. Open the matching
draft by name and verify its number in Parts and Check In. Both showed
the saved engineering number. Leave the managed filename unchanged.

Reproduced on the KY-040 encoder module with `51371224ed` on December 15.
Parts and Check In retained the correct number after a full restart.

Development verification in `6b3b394216`. Resume New read the saved number
and name after a restart. Both identities and the original filename matched.
Missing, unreadable, replaced and ambiguous files kept their recovery path.

### Removing a pattern leaves empty native body containers

Also observed on December 15 through `51371224ed` when replacing two
patterns in a duplicated right-angle header with a single pattern of a
united contact and carrier. Two empty containers remained alongside the
one solid result. Whole-body promotion of the final result worked.

December 15, 2026. FreeCAD Plus 2.0.0 through `550ce90348`.
Straight header, extracting one position from an unpublished copy.

1. Start with two separate extrusions, a linear pattern for each and
   a second pattern of the carrier row. Save the working copy.
2. Delete the three pattern features from History in reverse order.
   Show the two original extrusions, recompute and save.

History correctly showed the two sketches and two extrusions. The saved
file also contained three empty Body groups with no tip and zero shape
bytes. Two still had their visibility flag set. A check that counted
visible containers overcounted geometry. Count only actual solids and
check that the empty groups are absent from Clone and target selection.
The two source solids remained intact. No file edits were needed.

Development verification in `6b3b394216`. History Delete removed the three
pattern results with their own Body containers. Cancel, Undo, Redo, sibling
outputs and dependent features were checked. Only the two original solids
remained on reopen. No existing files were cleaned up retroactively.

### Isometric shortcut reports a conflict after Resume New

December 15, 2026. FreeCAD Plus 2.0.0 through `550ce90348`.
Straight single-row male header, final view.

1. Save the new carrier, close it and resume it from the Croft Projects
   tab via CAD file manager and Resume New. Leave Projects open behind
   the part. Finish the pin and carrier patterns and their appearance.
2. With the part visible in top view, press `0`, fit all and save.
   Expect isometric orientation. Qt reported `QAction::event: Ambiguous
   shortcut overload: 0` and the saved thumbnail remained in top view.

View > Standard Views > Axonometric > Isometric worked. Fit all and
save again. The saved thumbnail showed both pin projections. Observed
once. The cause of the shortcut conflict is unconfirmed.

Development verification in `6b3b394216`. After the first use, Standard Views
also registered the Isometric shortcut. The group now retains its own binding.
Repeated top-to-isometric key presses reached the expected camera rotation
with Projects behind the part. A custom group shortcut stayed assigned.

### Check In prompts for files with a resumed model active

December 15, 2026. FreeCAD Plus 2.0.0 through `550ce90348`.
Straight single-row male header, first check-in.

1. Resume the new part as above and leave the Croft Projects tab open.
   Verify the part number in Parts and save the completed part.
2. With only the part and Projects tabs open and the part active,
   click Check In on the top toolbar. Expect the active saved component
   to be selected in Check in changes. Instead, Choose saved components
   opened at the working directory. This risks selecting another model.

Cancel the picker, close only the background Projects tab and click
Check In again. The correct part and project were preselected and
check-in succeeded. The reason for the first selection failure is
unconfirmed.

Development verification in `6b3b394216`. A background Projects tab was still
visible to Qt and took precedence over the active model. The toolbar now
respects the active tab. The resumed component was preselected and its
checked-in bytes matched the saved file. An active empty workspace still
offered the file picker.

### Applying Sketcher preferences leaves multiple documents marked modified

December 15, 2026. FreeCAD Plus 2.0.0 with the extrusion map patch.
Two checked-in flat holders and one saved cylindrical holder open.

After saving all three, switch Sketcher General on-view parameters from
Position and dimensions to Dimensions only and accept Preferences.
Expect this tool preference to leave saved models clean. The active model
showed a modification star and both other documents prompted to save
during normal exit. The precise trigger for the two background documents
is unverified. Save each managed working file when prompted. No changes
were discarded. Check for preference or check-in side effects separately.

Development verification in `6b3b394216`. All three saved documents were
marked modified before the fix. Applying the Sketcher tool preference now
leaves saved models clean and preserves an actual unsaved edit and its Undo.
Intentional display changes still applied. Reapplying unchanged values
produced no view-property writes.

### A previously assigned number can leave Edit Part Number blocked

December 15, 2026, Plus 2.0.0 through `51371224ed`. Four-button keypad
and its bare PCB. Reproduced twice in separate sessions.

1. Assign a short engineering number to a new managed board. Rename the
   draft as the bare PCB, give it a different number, save and check in.
2. Create the keypad assembly in Croft. Try the board's first number in
   Parts > Edit Part Number. Then try to open the same editor again.

The registry retains old numbers. Expect the reserved number to be
rejected with an explanation and the editor to accept another number.
The automatic number remained. A retry showed “Finish the current
operation first” with an empty Tasks pane. Add existing was disabled.
Closing both documents and resuming the saved draft in that session
did not clear the block. The same sequence recurred with only the
assembly open. This did not involve changing a placement.

Save the draft through Croft and close it. In a clean session, use
Resume New and assign a distinct, previously unused number. Verified
that this restored editing, promotion, exclusion and patterning. Check
transaction cleanup after a rejected number without freeing old numbers.

Development verification in `42e1f5a37c`. A reassigned board number still
belonged to its original definition. Reproduced the empty transaction on
rejection. The new preflight rejects the old number before opening an
edit. Immediate retry, Undo, Redo and protection of another edit passed.

### Clone reports an unfinished operation after editing Link Placement

December 15, 2026, Plus 2.0.0 through `51371224ed`. KY-040 encoder
module with a five-position right-angle header. Observed in one session.

1. Add the loaded native header as an existing component using its board
   offsets. In Assembly, select its occurrence and edit Link Placement
   using the ellipsis in Properties.
2. Set the rotation axis to X, enter 90 degrees, click Apply and then OK.
   Clear the selection and choose Modeling > Clone.

Expected Clone to offer the positioned header. The Tasks panel was empty
but Clone reported “Finish the current operation first”. Saving preserved
the correct link coordinates and rotation. Closing the documents and
using Resume New in the same session still left Clone blocked.

Recovery verified once. Save through Croft, close the saved documents,
exit normally, relaunch from the owner shortcut and use Resume New.
Clone then accepted the whole body. All five contacts lined up with the
bores. Excluding the source retained the local colors and geometry.
The source digest stayed unchanged. The triggering transaction remains
unconfirmed. Preserve transaction guards when investigating.

Development verification in `42e1f5a37c`. Reproduced a Placement transaction
after Apply and OK in the native Link Placement task. The updated task
released only its own transaction. Clone opened immediately. Rotation,
Undo, Redo, Cancel and a different task's transaction were checked.

### Croft read-only preview offers no body to Add existing

December 15, 2026, Plus 2.0.0 through `fdcdabd304`. Single-position header.
Open a checked-in component with Croft Open, return to an editable parent
and use Assembly > Add Component > Add existing. A reusable source is
expected, but Open provides a preview without a loaded definition. A
temporary checkout makes the source selectable and adds a step to avoid
an unnecessary new revision. Verify the source is unchanged, uncheck it
in the parent's check-in plan and end only that checkout. The End checkout
prompt must explicitly preserve the checked-in revision and working file.

Reproduced with the five-way right-angle header through `51371224ed`
on December 15. The temporary checkout and recovery still worked.

Development verification in `42e1f5a37c`. The Add existing picker and
placement task reused a read-only Pin. Clone, Excluded, parent-only
check-in, the exact source pin, unchanged source bytes and reopening
without the child passed. No edit checkout was created. Nested assembly
Cancel, retry and closed-preview rejection passed separately.

### Add offers a hidden source instead of the visible pair of plates

December 15, 2026. FreeCAD Plus 2.0.0 with the extrusion map patch.
Cylindrical three-cell holder, radial divider.

1. Extrude a centered 21 mm circle by 2 mm. Make a two-position Z pattern
   at 50 mm spacing with Merge into one result enabled. Leave the two
   separated plates visible and the source hidden.
2. Sketch a 10 by 0.6 mm radial web on XY at Z = 2 mm. Extrude 48 mm,
   choose Add, and inspect the automatic target. Select the plate pattern
   in History and update the preview.
3. Expect the visible pair as the target or a clear explanation if a
   multi-solid target is unsupported. The panel reported only one solid
   and named the original extrusion. The preview reported one solid.
   On acceptance the new feature belonged to the hidden original body.
   The visible pair still had two plates and no visible web.

Saved and inspected the working copy. Undo restored the web sketch. New
followed by a three-position polar pattern made the web visible as a
separate fused body meeting both plates. Check target eligibility and
visibility before changing the automatic selection rules.

Development verification in `42e1f5a37c`. Repeated the two-plate case
with a 48 mm web. Add selected the merged pattern and produced one solid.
The 47 mm case failed before a write. Confirmed explicit target selection,
the unchanged hidden seed, edit, Undo, Redo and save/reopen.

## Verified fixes

### Check In rejected a shared excluded pin in two header sizes

December 16, 2026 · FreeCAD Plus 2.0.0 through `3e22036d95`. On the
Mega V3 prototyping shield, add two different header banks derived
from one single-pin part. Promote their bodies, exclude both, save and
check in the shield. The two reference folders contain identical copies
of the excluded pin. Check In reported “Multiple working copies of one
part in a change set” before showing the review. It should offer the
parent once and preserve both pins in the assembly graph.

Keep the saved parent in Resume New until updated. Leave the managed
folders untouched. The [verified repair](WORK_STATE.md#shared-excluded-pins--december-16-2026)
allowed the original shield to check in and reopen without modeling changes.

### Boolean Union loses tool materials

December 15, 2026, Plus 2.0.0 through `a4ab4ce6eb`. Single-position screw
terminal. Unite the green insulating housing, slotted metal screw and
tin lead. Expect the exposed faces of all three solids to keep their
materials. All 26 faces became green, making the source unsuitable for
promotion and patterning. Saved the checkout with its input history intact
and paused before check-in.

Verified `5e3e0686c1` in the owner installation through `51371224ed`.
Resumed through Croft, edited and accepted the existing Union again.
The saved solid retained all 15 green housing and 11 metal faces and all
six sketches stayed fully constrained. Checked in the repaired draft.

### Resume New lost the folder of a duplicated assembly

December 15, 2026, Plus 2.0.0 through `92b50c68a9`. Hilitchi XH
five-position housing with an excluded child and a promoted section.

1. Duplicate a checked-in assembly whose child uses a sibling path.
   Renumber, edit the two patterns, recompute, save and close the copy
   before first check-in. Select the copy in Croft > Resume New.
2. Expected the saved draft to reopen. Croft said the original file was
   unavailable even though the file was present. Only the last folder
   name was remembered, so successive pending duplicates could also
   replace one another in the picker. Keep the saved file in place.
   On an older install, check in before closing a new duplicate.
3. Verified `a4ab4ce6eb` with isolated tests and on the owner installation.
   It remembers the full managed folder and only recovers an older entry
   if the original filename is unique in the allowed layout and the part
   and document identities match. After restarting, Resume New reopened
   the same saved housing with its full history. Its first check-in
   retained one source revision. Closed the file and verified no checkouts.

### A downstream Boolean can lose the housing color after a pattern edit

December 15, 2026, Plus 2.0.0 through `fdcdabd304`. Hilitchi XH plug
housing, union of the patterned cream housing and two shoulder tabs.

1. Create the two-position union with a uniform natural-white target.
   Check it in. Duplicate for three positions, adjust the main count
   and tab spacing, recompute, save and check in. Duplicate for four
   positions and adjust both patterns again. Recompute, fit and save.
2. Expect one cream solid on all sizes. The three-position thumbnail
   looked correct but its 50-face union still had the 37 original
   materials. The four-position thumbnail rendered gray with 37 entries
   for 63 faces. The upstream clone and pattern were still cream and
   the Appearance dialog reported the intended color on the union.
3. For a uniformly colored result, select the final union in History,
   open Appearance, choose Change, confirm the existing color, choose
   Done and save. Verified a cream thumbnail and 63 material entries
   for 63 faces. Do not use this on intentionally multicolored results.
   Check the material count after future edits. Geometry remained valid.

Verified `92b50c68a9` in isolated tests and in the installed owner UI.
Duplicated the four-position housing, changed count to five and adjusted
tab spacing. Recompute and save preserved 76 cream materials on 76 faces
without manual recoloring. Reopening and check-in retained the appearance.
The previously checked-in three-position draft was left unchanged.


Move resolved entries here with the fix commit and the result of repeating
the original steps in FreeCAD Plus. Retain the original report.

### Excluded still depends on the child document

December 15, 2026. FreeCAD Plus 2.0.0 through `550ce90348`.
Single-position header reused in a multi-position header. Found by
inspecting the installed menu and loading code. The following is a
verification procedure, not a completed runtime test.

1. Place a saved header as a direct child. Clone its carrier and contact
   bodies into the parent and pattern the clones. Select Part Type >
   Excluded for the child. Save and close both files.
2. Reopen only the parent. Expect the patterned bodies to remain usable
   without loading the child document. Changing the type back should
   allow the correct source revision to load and its clones to update.

The installed display filter hides an Excluded occurrence. The split
file still requires its direct import, and Clone retains a native link
to the source object. This prevents the intended memory saving. Closing
a tab or hiding an occurrence cannot guarantee unloading. No verified
workaround. Preserve the stored child identity, placement and cloned
geometry. Check reopening with other occurrences that need the same
source as well as with every occurrence excluded.

December 15 source verification in an isolated profile. The revised code
reopened an independent parent with only its document loaded and the source
file offline. Its promoted solid stayed valid. Increasing the local pattern
from two to three copies changed its volume as expected. Restoring a loaded
type reconnected the verified source. Removing an excluded child with a
clone and two dependent patterns required explicit confirmation. Undo
restored all three features. A revision missing the original body could
be repaired in the existing Clone feature, preserving the pattern identity.
Verified on December 15 in the owner's updated installation through
`fdcdabd304`. Placed the single position and cloned both whole bodies.
Excluded the occurrence, closed the separate source, patterned both clones
in two directions and reopened the saved parent with only the parent in
Parts. Both clones and all four patterns survived, with no external native
file links. The final shapes had one carrier and 80 separate post solids.
Check-in preserved one pinned source revision without changing that source.

### A width edit breaks a sketch attached to the top of an extrusion

December 14, 2026. FreeCAD Plus 2.0.0 before the extrusion map patch.
Flat three-cell holder, first bay recess.

1. Extrude an origin-anchored 36.4 by 51.8 mm rectangle by 12.9 mm.
   Sketch a recess on the top face and cut back 11.7 mm.
2. Edit the initial width to 12.8 mm and recompute. Expect the top plane
   to remain usable. The recess lost its plane, the stored attachment
   became `?Face6`, and recompute reported a missing plane reference.

Reattaching the recess sketch to XY at Z = 12.9 mm restored the model.
Commit `a5c4e725dd` avoids rewriting an unchanged native element map.
The isolated regression passed. In the restarted installation a new
sketch on a cut face survived depth edits from 11.7 to 11.6 mm and back.

Verified December 15 on the owner installation through `550ce90348`.
Recreated the constrained 36.4 by 51.8 mm base and 12.9 mm extrusion
with a 10 by 48 mm recess cut 11.7 mm deep. Changing width to 12.8 mm
kept the sketch on the top face and preserved the expected cut volume
after recompute, save and reopen. Existing manual repairs were left intact.

### The document tab shows a generated filename after naming the part

December 14–15, 2026. FreeCAD Plus 2.0.0 before the pending owner update.
Flat three-cell holder, new managed part.

Create a named part in Croft, edit its part number in Parts, save, and
resume the new part. Expect the component name in the window title and
document tab. Both showed the working filename stem, while History and
Check In showed the correct name. This makes the active part hard to
identify. Verify the name and number in Check In and keep the managed
filename unchanged.

Verified December 15 with `f3f96a7088` installed through `550ce90348`.
Used a new Croft part with an automatic number in an isolated vault.
Changed its number through the Parts command and saved. The document
title and visible tab both retained the part name before and after
Resume New. The path and identity stayed fixed, and Check In stored
the new number and correct name.
