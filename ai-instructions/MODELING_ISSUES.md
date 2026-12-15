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
Keep this entry open for verification in the owner's installation.

### Removing a pattern leaves empty native body containers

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

## Verified fixes

Move resolved entries here with the fix commit and the result of repeating
the original steps in FreeCAD Plus. Retain the original report.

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
