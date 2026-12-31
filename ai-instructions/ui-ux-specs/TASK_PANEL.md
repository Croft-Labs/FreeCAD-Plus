# Task panel

## Switching features · December 30, 2026

Double-clicking a different editable History feature or an unambiguous viewport
target offers Stay (default and Escape) when an operation blocks entry. A task
can be canceled before switching. A standalone transaction can be kept or
discarded. Show the target and current operation. Recheck the context and
transaction identity before acting. If cancellation fails, explain the block
and leave the requested editor closed.

Owner approved the interactive switch.html mockup in chat before implementation
on baseline 78bdb0155c. The untracked preview configuration prevented a clean
companion review. Native guarded captures and checks are recorded in WORK_STATE.

## Twist on Loft and Sweep

The optional **Twist** section precedes Preview. Each new task starts with
twist off. Loft lists selected profiles in order. Angles in degrees stay
with their profiles when reordered. Positive rotation uses the profile
normal with its dominant component positive. Rotate the entire section,
including any holes, around the outer wire's center of mass.

Sweep stations specify distance in mm along the path and angle in degrees
relative to the selected sweep orientation. Initially the two endpoints
are at zero degrees. Add station bisects the largest interval and interpolates
the angle. Remove operates on the selected station. Use unique distances
within the path. Assume zero at an omitted start and hold the final angle
to the end. Match the seam modulo 360 degrees on closed paths. Cancel
preserves the saved values. Turning Twist off restores the original inputs.

## Active plane preview

Edit Plane opens with **Show previous position** unchecked below **Show preview**. It toggles the original plane independently of the live preview. Restore the original visibility on exit. Omit this checkbox in New Plane.

## Point input and closed sketch regions

When the active collector accepts vertices, hover over an open edge to reveal
its actual endpoints. Click a gold marker to deliver that vertex to the current
field. The markers clear on leaving the curve, changing input type or ending
the operation.

In solid Extrude, including Add and Subtract, select the sketch as the profile
and hover inside a bounded region. Gold previews the candidate. Click to select
it in blue. Click neighboring regions to add them or click selected regions again
to remove them. The sketch keeps its overhangs and shared curves. The combined
profile drops shared internal boundaries and preserves unselected holes.
Whole-sketch, face, edge and open sheet selection remain available. If an edit
invalidates the saved boundary, clear the affected selection and pick it again.

## Through points and By poles

Right-clicking an interior Through Points anchor shows Smooth, Straight and
Corner with the current choice checked. A neighboring straight segment limits
the available choices just like the panel selector. Right-clicking the span
itself retains the segment command. The point menu and selector edit the same
draft. Apply or Done commits it and Cancel discards the draft.

Draw filled anchors above sketch geometry in both methods. Use the selection
preference for the active anchor and the preselection preference for the other
anchors, solid guide lines and filled square grips. Pick the nearest visible
anchor or grip before inserting a point on the underlying curve.

## New Sketch placement

Keep the local orange axis lengths and origin radius fixed on screen as the
camera zooms or the viewport changes size. Use bold captions and heavier lines.
Keep the frame attached to the proposed sketch origin.


## Completion buttons

Task panels with **Done**, **Apply**, and **Cancel** at the bottom keep that
row visible while the fields above it scroll. When all fields fit, the row
sits immediately below them.

## B-spline creation

Create and Edit show **Through points** then **By poles** as mutually exclusive
radio buttons. Each new open sketch spline remembers its creation mode.
Through points stores the ordered anchors in the native cubic curve and records
their count on the geometry. Reopening uses the current solved positions, including
after Apply and save. By poles records zero. Older curves without a mode use
their knot structure and control geometry. The
saved curve starts hidden on each edit. **Show previous curve** overlays it for
comparison during that edit. Apply and Cancel restore normal sketch display.

In Plus Sketcher, the **B-spline** ribbon action opens **Create B-spline**
in Tasks. New open splines default to **Through points**, which keeps the
listed points on the curve and recalculates the poles as they move.
**By poles** edits the control polygon directly and supports periodic curves.

During **Through points** creation, accept an automatic snap at an endpoint
or interior point to keep it coincident with a vertex or on an edge. Select
the point and choose **Free**, **Tangent**, or **Perpendicular** under
**Direction**. Free keeps the attachment and leaves the tangent adjustable.
Curved spans support direction constraints on both sides of a join. The
selected point and its handles use the selection color. Other points use
the preselection color. Finish stores the relationships as sketch constraints.

Selecting a row highlights its point in the sketch. Drag a row onto another
row or use **Move up** and **Move down** to reorder points at fixed locations.
Attachments, tangent handles and direction choices follow each point. A Y-axis
snap sets X to zero and keeps the picked Y coordinate. Dragging a point in
the viewport also changes its location. Click the curve to insert a point.

**Delete selected point** and the Delete key can remove either endpoint,
interior points or the last remaining point. Finish and Apply require at
least two points and a valid curve. Saved control-pole splines retain their
fixed pole count in By poles mode. **Finish B-spline** saves the native
sketch geometry in one undo step.
Cancel and Escape discard the draft. The standalone B-spline editing group
is removed from the Plus ribbon. The Classic toolbar and Sketch menu commands
remain available.

Single-click an existing spline to select it. Double-click or choose **Edit**
from the context menu on the curve or its Elements row to open **Edit B-spline**
Tasks. Only this editing session displays points and handles. **Apply** commits
the draft and **Cancel** discards it. Both exit editing. Delete on the Elements
row removes the entire spline. Delete in the point list removes the selected draft point.

**Show tangent handles** defaults to on during editing.
**Auto-adjust tangents** reshapes nearby tangents when a through point moves.
Smooth Point keeps opposite handles equal in length. Straight Point keeps them
collinear and allows different lengths. Corner Point lets them move independently.
Right-click a through-point span for **Make Segment Straight** or **Make Segment Curved**.
At a line-to-curve join, **Smooth/Straight Point** keeps the curve tangent to
the line, while **Corner Point** permits an angle. Two adjacent straight spans
enforce Corner Point.

## Engineering controls · December 17, 2026

**Clone** lists loaded direct children and skips exclusions. If a promoted
body remains in the parent, its existing face colors and captured material
are still available with its source unloaded. **Sketch Pattern** can show
one valid direction while the other is incomplete. Keep Apply disabled
until both are ready. An invalid formula clears the stale preview.

- **Tangent Cap** keeps the rim continuity and selected tip. With a tip
  vertex, adjust **Nose fullness** from 50% to 150% and **Tip yaw** and
  **Tip pitch** within 30° of the centerline. Local Z supplies the up
  direction, or local Y near a vertical centerline. Start at 100% with
  no tilt to reproduce an existing cap.
- **Surface Blend** uses the two selected edges in order. A positive
  setback moves the edge into its sheet by the distance along the middle
  cross-section. Use a single support face and a boundary at constant U
  or V on each side being trimmed. Set zero to keep that edge. New blends
  join both trimmed supports and the blend as one sheet by default.
  Uncheck **Join trimmed sheets and blend** for a standalone bridge.
  Previous standalone blends keep that behavior on edit.
- Check the preview for peak curvature, tangency error and the G2 curvature
  gap where applicable. These are sampled estimates. A folded patch,
  disconnected result or missed tip needs different inputs.
- In **Engineering properties**, thermal expansion accepts signed values.
  The machining fields use HSS and carbide cutting speeds, unit cutting
  force and chip thickness exponent. Enter extra properties as one
  `Name = value` per line. Custom text is retained as material metadata.
- Native CAM setup recognizes a common assigned material across the job's
  models when stock is unassigned. For a new native FEM analysis select
  one solid or leave one visible solid with complete elastic properties.
  Existing assignments and ambiguous choices are left for the user.

## Materials and measurement · December 16, 2026

**Assign Material** accepts selected solid or sheet bodies or all current
component bodies. Choose a family and optionally a grade, temper or construction.
Density uses kg/m³. Use measured dimensions in mm and mass in g to calculate
a sample density. Expand Engineering properties to enter known values. Save
named custom grades through **Material Library**. Generic densities and visual
textures are estimates. **Apply natural appearance** is optional. Explicit
paint takes precedence. **Remove paint** restores the enabled natural finish.

**Mass Properties** measures the assembly, component alone or selected bodies.
Show area, volume, grams, weight in newtons at standard gravity, mass shares
and CG, with optional marker and coordinate frame. Report missing density
instead of a partial total. Sheets have area and zero solid volume. A measured
component mass replaces that component's calculated contribution. Enter CG in
its local frame or retain the calculated center. When only mass is known,
the volume centroid is the fallback. Reference and Excluded links contribute
nothing. Hidden physical components still count.

**New CAM job with material** and **New FEM analysis with material** use one
assigned solid. Each creates an unsaved native document containing a static
copy. FEM requires density, Young's modulus and Poisson's ratio. Review and
save the new job or study separately.

## Surface creation · December 16, 2026

Use **Tangent Cap** on one closed rim. Add an optional tip vertex and
guide curves. **Surface Blend** joins two open edges with independent
edge settings. G0 requests contact, G1 tangency and G2 curvature continuity.
G1 and G2 need a single support face per free edge. Preview, name, apply and
edit the resulting sheet in History. A failed solve reports its reason.
Inspect the actual shape and any tangent or tip warning before accepting.

Guided Loft permits a point at the first or last station. Rails must meet
the point and cross the other sections in sequence. They may share a terminal
point. For thin parallel airfoils, use a consistent leading or trailing seam
and span order. The smooth single-spline path checks for pinch between stations.

## History geometry picker · December 16, 2026

Clone lists direct children. Each row shows the History feature, optional
nickname, numbered body and type. Viewport picks use the same labels.
Filter by Solid, Sheet, Sketch, Plane, Curve and Point or use All and None.
Search, **Show selected only** and **Include History stages** preserve checked
rows when they disappear from view. Local Copy / Extract Bodies limits the
body list to solids and sheets and keeps a separate Faces mode.

## Copy / Extract Bodies

Start in **Bodies**. Click solid or sheet results in the current component,
including a Clone or an earlier feature in History. A face or edge pick
identifies its whole result. Choose **Faces** for individual faces. **Join
faces** makes a connected sheet from faces that share edges. Clear it for
separate results. **Unite bodies** is available only for multiple solid
inputs that can make one valid solid. Put the error directly under the box.

**Associative** and **Retain appearances** start on. A link follows edits
to the selected stage and ignores later features. Clearing Associative
stores independent geometry. Each result supports its own subsequent edits.

One copy starts at the source position. **Number of copies** excludes
the original. Edit translation and rotation for each copy in the component
frame. All results in one Apply share an Undo step. Done finishes the pending
batch once. Cancel discards pending changes and leaves applied results.

## Viewport defaults for Extrude and linear patterns · December 15, 2026

For a new task, use about one quarter of the shorter visible side of
the 3D view, measured in model space at the current zoom. In perspective
use the camera's focal plane. Round to an easy starting number and keep
the usual editable, unit-aware fields. If the view is unavailable, use
the previous fixed defaults.

- Use that distance for Extrude length, including the second side when
  enabled. Symmetric Extrude continues to display the total length.
- For a linear body pattern, linear step of a multi-transform, sketch
  pattern or component instance pattern, distribute the distance from
  first to last instance. Apply it independently to both directions of
  a rectangular pattern. A 40 mm view starts a five-instance row at
  2.5 mm pitch, spanning 10 mm.
- While the distance is untouched, changing the count redistributes
  the spacing. Switching to total distance shows the full span. Once a
  user types, enters a formula or drags the handle, preserve their input.
  Zooming never changes the draft. Preserve saved values and expressions
  on edit. Keep circular, radial and angular defaults unchanged.
- A short extrusion can place the arrow over the sketch. A click on
  the arrow still starts the drag. Other clicks retain region selection.

This is a starting estimate. A profile near the edge of the view may
still project outside it. No automatic zoom or pan is applied.

## Extrude Add on a merged pattern · December 15, 2026

Add can connect a merged pattern's separate solids in a single extrusion.
The final result must be one valid solid. A short extrusion that leaves
plates apart reports an error before acceptance. The visible pattern's
hidden source drops out of automatic selection and remains selectable
explicitly. Keep the sole hidden standalone target rule and require an
explicit choice when several eligible results remain. Preserve the selected
pattern on edit and reopen. Subtract and Revolve retain their target rules.

## Boolean Union · December 15, 2026

Unite keeps the target and tool finishes on their respective surviving
faces, including trimmed faces and individual face overrides. This applies
to every output solid. A refined face that combines coplanar surfaces
has one native material. Use the largest contributing surface and break
ties in selection order, starting with the target. Keep user-applied
result finishes. Accepting an older Union painted with the first target
material can restore its source finishes. Opening it alone leaves it alone.

## Text attachments · December 14, 2026

The attachment field shows the feature label and local face number, for
example `PCB · Face10`. A plane shows its label alone. Preselecting a face
and picking it inside Text use the same display convention. The collector
retains the full reference for selection, recompute and later editing.

When a board edit loses a face reference, Text looks on the same feature
at the same depth and orientation. If a cut splits the face, the saved
anchor must be inside exactly one fragment. The lettering keeps its
position, orientation and editable offsets through preview and reopen.
Accept the recovered face in Text to update the native link. When the
anchor lies in a gap or on a shared edge, pick the intended support.

## Appearance on whole bodies · December 14, 2026

Use member colors restores a compound's finishes from its current linked
members. It is optional, applies only to whole compounds and replaces manual
face overrides. The display mode selector defaults to Keep display mode.
For supported whole bodies, choose shading with or without edges. Selecting
the shared Extrude row allows lettering to be shaded without dark outlines.
Both changes wait for Apply or Done. Face selections retain the original
local color and transparency controls.

## Separate Extrude outputs — December 14, 2026

Selecting a whole shared Extrude row preselects its current separate results
in Appearance and Compound. A face pick stays local. Each output can be removed
from the selection independently. Compound uses the owning bodies of current
tips and initializes the result with the input face materials.

On leaving Sketcher or saving a standalone linked pattern, a New Solid
Extrude can add or retire separate output bodies. A mirror, compound or
Text feature can keep an unchanged body at the same position in the
output list. Moving or deleting a referenced output still requires
resolving its dependencies. During sketch editing, the previous results
stay visible until exit.

## Image Trace curve quality — December 13, 2026

Prefer simple geometry within **Line smoothing**. Join compatible straight
runs and arcs, protect intentional corners and fit tangent transitions where
the samples allow it. Recognize whole circles and ellipses. Use a periodic
spline for smooth freeform outlines only when simpler primitives fragment.
Keep DXF contours closed using line and arc segments. Existing saved traces
keep their original fit during ordinary recompute. Accepting an edit in
Image Trace applies the improved fit. [Examples and limits](../evidence/trace-fit-20261213/README.md).

## Image Trace — December 13, 2026

Choose **Reference image** to follow an image in the active component or
**Load image file** to work directly from a raster. Accept preselection,
picks from History and the image list. Show pixel dimensions. For a file,
support physical sizing, aspect lock and calibration from two picked points
and a known length. For a new profile, use a component plane, nine preset
anchors or a custom point, U and V, normal offset and rotation. Read custom
coordinates from the lower left. Picking a custom pivot keeps the image still.

Keep **Threshold** (brightness) and **Blur tolerance** (transition width in
source pixels) independently automatic or manual. Trace one boundary per
transition and retain distinct holes and slots. Offer inversion and a minimum
area in square pixels. **Line smoothing** limits fitting error in model units.
**Preserve sharp corners** starts on. Show the source, overlay or final curves
and report closed contours, regions and holes. Explain unusable results.

**Create profile** adds a named editable profile for Extrude. Apply starts
another draft. Done commits and closes. **Export DXF** asks for a destination
and writes closed polylines in image-plane coordinates using mm or inches.
Canceling the save dialog keeps the draft. Export leaves History unchanged.
[Review and validation](../evidence/image-trace-20261213/README.md).

## Text profiles, Reference Image placement and Extrude — December 13, 2026

In the active component, **Text** accepts one origin plane, datum plane or
planar face. Enter or paste multiple lines. Shift+Enter inserts a line and
Enter invokes Done. Set font, cap height, baseline spacing and left, center
or right alignment. Preserve holes and disconnected contours. Reject missing
glyphs, invalid outlines and collisions with actionable feedback. Keep the
draft so the user can correct it. Never substitute another font silently.

**Placement** in Text and Reference Image offers nine block anchors or
**Custom → Pick point**. Coordinates are percentages from the lower left.
A custom pick leaves the geometry in place and sets the pivot for subsequent
sizing and rotation. Text offsets are relative to the support. Preserve
existing image calibration, attachment, free placement and saved anchors.
Show a compact summary when Offsets and rotation is collapsed.

**Extrude → Solid → New** makes one Body per disconnected solid for sketch
and text profiles. Report the count. Add requires a single connected solid
and added material. Subtract requires at least one cutter to remove material.
Other cutters may miss. Report partial hits and block a result that misses
completely or splits the target. Keep standard target selection and Sheet rules.
[Approved views and checks](../evidence/text-profile-20261213/README.md).

## Three-tier STEP surface workflow — approved December 7, 2026

**Later owner clarification: individual solids, December 7.** Stage 2 must also
organize solids within an imported compound: group, hide, isolate, move and copy
memberships while preserving source STEP structure. Only sewing excludes existing
solids. This supersedes the solid-only stage-2 limitation below. The expanded
concrete UI is [prepared for preview approval](../evidence/step-solid-groups-preview-20261207/README.md);
Owner subsequently approved and authorized implementation. Stage 2 includes
whole solids and loose surfaces, member visibility/isolation and move/copy;
only loose surfaces enter sewing, even within mixed groups. A separately approved,
unchecked-by-default **Make each solid its own part** importer choice adds child
parts under the source product. The owner's later December 7 instruction removes
the redundant source compound after successful separation; child geometry,
source provenance and any loose geometry remain. Apply
creates the import and child parts atomically; Cancel/Undo remain explicit.
[Implementation and verification](../evidence/step-solid-groups-20261207/README.md).

Keep source Structure, surface Groups and Sew / Solid as distinct tabs. Group
rows expand/collapse and carry visibility checkboxes; membership supports New,
Rename, Confirm, Find groups, Split, Merge, Move and Copy. Provide Show only this
group, Show adjacent objects with an independent unit-aware edge distance, Show
all groups and Restore view. Viewport click adds a face; Shift-click removes it.
Inferred or changed memberships require confirmation. Grouping is scoped to the
active source part and is applied before entering sewing.

**Import handoff correction, December 7:** show all three stage tabs in the
initial CAD review, with geometry counts and explicit guidance when no loose
surface objects are eligible. Existing solid compounds remain intact and need
no sewing. Import and review surfaces applies the staged import and opens the
organizer for its source part; multiple eligible imported parts require selection.
Do not offer unrelated existing parts as destinations for that handoff. The
review is idle while waiting for input and must show the normal pointer, even
inside a native Open/Import command. This restores the already-approved stage
navigation and direct import-to-review action, rather than a new workflow approval.
[Diagnosis, prior approval and verification](../evidence/step-handoff-20261207/README.md).

**Find groups algorithm refinement, December 7:** retain source shell memberships;
for loose faces, propose groups from aligned full boundaries with a unique mate
on each side and native sewing validation. Do not merge based on point contact,
tangency or merely close edges. Mark overlapping surfaces/competing edges in group
names for membership review, retaining every input once in the suggestions.
Known distinct shells remain separate. Partial-edge matches remain manual.
The existing controls and confirmation workflow are unchanged.
[Bearing/wheel example and native checks](../evidence/step-auto-group-20261207/README.md).

The third tier selects confirmed groups, output type, joining tolerance and
per-group result names. Preview native geometry and highlight open boundaries.
Solid output requires a closed, valid positive-volume result; do not fill gaps,
increase tolerance or fuse separate groups implicitly. Shared Apply/Done/Cancel,
unit/formula input, preview, keyboard behavior and scoped cleanup apply throughout.
Cancel preserves earlier Apply results and removes temporary isolation/search
display. [Installed workflow and limits](../evidence/step-workflow-20261207/README.md).

## Dimension entry and sketch snaps · December 14, 2026

Clicking a displayed task dimension value or its caption selects the
expression for replacement. The Result name caption selects its own
field. A delayed target picker respects a newer field selection.
Sketcher checks competing snap suggestions against existing constraints.
It keeps compatible suggestions and preserves the user's dimensions.
An already inconsistent sketch still requires correction.

## Shared task-panel keyboard controls — December 7, 2026

Owner requested Tab navigation and Enter equivalent to Done, then approved the
native keyboard prototype with "implement". This supersedes the earlier rule
against Enter-to-Done in task fields. The approval applies to keyboard behavior
only; geometry, rendering, layout, selection and mouse actions remain unchanged.

- Tab advances through visible enabled controls in displayed order; Shift+Tab
  reverses. The sequence wraps inside the task and scrolls focused controls into view.
- Enter and keypad Enter invoke the existing Done action, including validation,
  draft flushing and the same native commit/close behavior as clicking Done.
  Invalid fields retain the task, draft and highlights. Held Enter cannot repeat commits.
- Open dropdown/autocomplete popups retain Enter/Tab for choice selection.
  Shift+Enter retains multiline editing; modified shortcuts and unrelated windows
  keep their native behavior. Space still activates the focused button.
- Specialized completion labels such as Use measurement retain their own action.
  Property editors and legacy task forms outside the shared library are unchanged.

The reviewed native prototype is companion session `82b4168eb51b`, fingerprint
`c48451625f3e0cce13f391b9d4697e79bf629f5e2fa3e721472f78963ebcb25e`.
Approval was given in chat; companion approval state was not changed by the agent.
Implementation and installed checks: [keyboard evidence](../evidence/task-panel-keyboard-20261207/README.md).

## Loft guide curves — implementation authorized December 7, 2026

Following the earlier preview and feasibility assessment, the owner requested:
"now implement the loft with guide curves. use sketch curves and 3D curves in you testing".
Add optional Guide curves beneath the existing Profiles/Profile curves lists,
with source details, profile-intersection feedback, Remove/Delete/Clear and
actionable failure retention. The implemented bounded network requires two or
more guides; empty guides preserve ordinary Loft. Use the shared geometry
collector, preview, validation and completion controls. Missing intersections
identify the selected profile contour and direct the user to the separate Sketch
or 3D Curve tools; do not embed another curve editor in Loft.

Open profiles need endpoint guides. Guided output supports solids and sheets,
including rational curves, with positional continuity; tangent/curvature matching
is not promised. Holes, vertex endpoints, Closed and Ruled remain on the ordinary
Loft path. Preserve all existing controls and rendering.
[Implementation scope and native checks](../evidence/loft-guides-implementation-20261207/README.md).
This later authorization supersedes earlier guide-curve deferrals below.

## Remaining workflow migration — owner request December 7, 2026

Apply the established shared standard to Shell, Clone/Extract, Sketch Symmetry,
instances, Move Components, assembly constraints/joints, Mesh From Shape,
measurements, Reference Image, Appearance, Variables, missing-file recovery,
and native Part naming/confirmation tasks. Preserve native calculations and
all behavior outside that standard. Primitives and Loft guide curves stay deferred.

Done/Apply/Cancel are at the bottom of full workflows. Specialized measurement
popups retain Use measurement, and recovery retains explicit verified-file Use;
these do not gain meaningless Apply actions. Existing textures, measurement
annotations, solver previews and appearance editing retain their own semantics.
Use common formula tools for physical dimensions, with multiple expanded fields
stacked when necessary to keep them readable in the task dock. Discrete counts
remain discrete. Keep existing result-name and identity semantics.

## Loft profiles and curves — owner approved December 6, 2026

Use two coordinated lists. **Profiles** holds the ordered sources, with Add
profile, Remove, Up/Down and drag reordering. Keep at least two rows; an empty
new task contains two unfilled rows and cannot commit until they are populated.
Remove is disabled at two. Add profile offers eligible component sources;
viewport/History picks also collect sources. Clicking a profile shows its curves
in **Profile curves**, with independent checkboxes, Select all and Clear.
Keep each row's curve selection when switching or moving rows. Within the active
curve collector, viewport picks add curves and Shift-click removes them.
Selected curves must form one connected non-branching contour. Solid output
requires closed profiles; Sheet permits open profiles. Keep native vertex-endpoint
support. Route selection/contour errors to the applicable section and retain
selected geometry highlights on failure and loss of focus.

Preserve operation/output choices, Loft options, result naming, preview controls,
Done/Apply/Cancel, shared colors/rendering, calculations and other workflows.
Apply resets to two empty profile rows; Done after Apply closes without creating
another feature. Existing saved whole-profile recipes, including profiles with
holes, keep their interpretation until the user edits their curve selections.
Guide curves are explicitly deferred.

## Main modeling migration — December 6, 2026

Owner subsequently selected Revolve, Pipe, Loft, Sweep and Helix and explicitly
waived approvals for this migration. Adopt the full applicable standard below;
Pipe remains the existing Sweep route. Preserve parameters/defaults, ordered
profile/path rules, calculations, saved features and secondary tools. This waiver
covers this batch only. Future Plus conversions still adopt all applicable shared
components on implementation. Revolve uses a red angular handle; Helix uses a red
height/pitch handle. Loft/Sweep have no independent extent dimension to invent.

## Shared task-panel library — December 6, 2026

Extrude is the first authorized migration. Owner explicitly requested finishing,
testing and installing it, suspending preview-first **for this migration only**.
Retain the existing Extrude parameters, defaults, formulas, calculations and saved
features. Other existing operations remain unchanged until selected individually.
The migrated Extrude uses bottom Done/Apply/Cancel and section-local errors;
Apply clears accepted references and result-name drafts after success while
retaining the task, and Cancel preserves previous successful Applies. Formula
typing remains a draft until blur/confirmation; preview coalescing begins after
that commit. Its source document appearance is preserved; selected inputs and
contrasting preview boundaries remain visible independently of focus and failure.

Owner authorized library creation first. Existing operations (Extrude, Revolve,
Fillet, etc.) will be migrated individually. Every future conversion to a Plus
workflow must adopt **all applicable shared controls and behavior at initial
implementation**, not a partial subset deferred to later work. Preserve everything
outside explicitly requested changes. [Technical contract and plan](../SHARED_TASK_PANEL.md).

The shared standard includes:

- Overlay/final-result rendering, color coding, visible result boundaries,
  persistent selected-input highlighting and red draggable dimension handles,
  as specified below. Final-result mode always shows the actual result.
- Bottom Done/Apply/Cancel controls and their full lifecycle: Apply commits and
  stays open; Done commits and closes; Cancel discards pending work, retaining
  earlier successful Applies. Failed operations retain drafts and highlights.
- Result feature names for History, including edit and multiple-result cases;
  preserve typed names through recompute and reference changes.
- Multi-reference listboxes and single-reference pickers for geometry, axes and
  planes; click adds once/replaces a single reference, Shift-click only removes
  a match; Remove, Clear and Delete use the same accepted-reference state.
- Formula-based dimension fields with expand/collapse formula, measurement and
  variable actions; retain unit precision, expressions and dependencies.
- Expandable/collapsible sections. Errors appear at the bottom of the section
  responsible, in the existing yellow box with a dark yellow outline. Reveal
  the affected collapsed section; cross-section errors have task-level feedback.
- Validation and consistent action availability; automatic/manual preview
  updates with no unnecessary geometry recomputation for presentation changes.
- Temporary display restoration, deliberate user visibility choices, context
  checks, lifecycle cleanup, keyboard/focus behavior and accessible controls.

Native geometry, feature identities, history relationships, coordinate graphics,
camera/navigation and all other unrequested behavior remain unchanged. The new
library alone is not proof of migrated or installed operations.

## Overlay and Show result previews — December 6, 2026 owner clarification

These shared requirements come from the owner's review of the actual-app
comparison. They govern overlay previews separately from **Show result**:

- The chosen profile remains visible and highlighted until successful Apply or
  Done. Changing task-field focus or a failed preview must not remove that emphasis.
  Retain the existing failed-commit and Cancel cleanup rules.
- Overlay colors remain **blue** for new solids/sheets, **red** for subtractive
  volumes and **green** for additive volumes. **Purple** is used for patterning
  and transformations of solids and sheets. Owner correction December 6, 2026:
  **fuchsia** is used for modification previews such as Fillet/Chamfer and retained
  Trim & Slice splits. Subtractive trim volume remains red.
- Every overlay preview shows the resulting edges in the same color family as
  its faces, with a notably darker or lighter shade so the edges are clearly visible.
- An Add operation's target solid is **yellow with dark yellow edges**, not blue.
- Show the **red dimension handle** for direct click-and-drag dimension adjustment.
- **Show result always displays the resulting solid**, while still highlighting
  the selected features used by the operation. Overlay/tool-volume presentation
  must not substitute for the resulting solid in this mode.

This later direction takes precedence over conflicting older preview color and
Result-fallback descriptions below. It does not relax geometry validation or
authorize committing an invalid result. Preserve all other appearance and behavior
under the limited-change rule. These are recorded requirements; implementation,
native verification and installation of the shared correction remain outstanding.

## Fillet preview and completion controls — December 6, 2026 correction

The owner tested the installed collinear fillet and confirmed its geometry is
good. Preserve that solver behavior. Correct the Plus Fillet/Chamfer task's
display: keep the original document appearance and edge lines while picking and
after focus leaves Edges / faces. Keep accepted inputs highlighted through errors
and show the resulting fillet faces and boundary lines using Classic's preview
rendering. Do not fade all solids or replace the source with a face-only mesh.
The owner supplied Classic FreeCAD 1.1.4 as the visual reference.

Place Done, Apply and Cancel at the bottom. Proposed lifecycle follows the existing
selection rule: Done commits and closes; Apply commits, clears inputs/highlights
and stays open; Cancel discards the pending operation, retaining earlier Apply
results. Failed commit retains inputs for correction. Preserve all other controls,
formulas, saved geometry, document settings, picking gestures and coordinate axes.

Native candidate preview `627718c4c99f` is ready for direct screenshot
approval: [baseline, proposed and failure captures](../evidence/fillet-render-20261206/README.md).
The candidate uses a sample block and stubbed completion buttons; it is
not an installed change or tested commit lifecycle. Production code and installed
modules remain at the previously verified collinear-fillet version.

## Sketch-local dimensions and shared variables — December 4, 2026

Owner update December 29, 2026. In Plus sketch editing, list dimensional
constraints in **Local variables**. Keep geometric relationships in the
Constraints list. Solver references, local IDs, formulas, units and shared
variable names continue to use the existing sketch definition. Keep the
native list available whenever the Plus table is unavailable.

Owner approved the revised three-column screenshot and implementation. This
supersedes small D-only tags, shared-name leaders and the initially collapsed
publication section for Plus sketch dimensions.

Typed dimensional constraints get stable sketch-local IDs: L lengths, D diameters,
R radii, A angles. Serials count dimensions, not geometric constraints, and survive
unrelated deletion/reordering, Undo and save/reopen. Leaders read `L3 = 15 mm`.
Formulas such as `0.10 * L1` use this sketch's own dimension; saved bindings remain
native canonical references. Deletion must not silently retarget consumers.

The sketch list has single-line **ID**, **Variable name** and **Value / expression**
headers. The read-only ID column fits three characters plus padding and expands
for longer IDs such as `L100`. The other columns split the remaining table width
40/60, with room for both headers. Hovering over each heading explains the scope
of the ID, the part-wide name, or the values and formulas the field accepts.

On December 29, 2026 the owner approved matching the table to the existing
Edit Value dialog after reviewing the P-51 L3 comparison in run `5f8e07eb`.
Entering a length such as `72 in` in **Local variables** sets the
display unit of that dimension alone. The leader shows inches at the configured
precision while other dimensions keep their own units. A bare number uses
the dimension's current unit. Formulas retain that display unit. The unit
and value share one Undo step and survive saving and reopening the sketch.

The serial continues past 99 and is shared across dimension types in each sketch.
An optional variable name makes the dimension available throughout the part and
keeps its local ID. An expression can reference IDs in this sketch and previously
defined variables. New and renamed variables must have at least three characters
and a unique name in the part. Start with an ASCII letter or underscore, then
use letters, digits or underscores. A single letter followed only by digits is
reserved for sketch IDs in either case, regardless of the digit count or leading
zeros. `X1X`, `WingChord` and `Width2` are valid. `X`, `AB`, `2AB`, `X12` and
`x000123` are invalid. Unit names and expression constants remain reserved.
Existing short names keep their bindings until renamed. Legacy reserved names
remain qualified where they could conflict. The datum editor shows its ID and
optional shared name. Geometry controls measured dimensions.

Carbon Copy offers Independent — local dimensions and Linked to source.
Independent copies remap internal formulas to destination IDs, including nonempty
sketches, and do not duplicate shared publication names. Explicit external links
remain explicit. Existing linked copies retain their behavior.

Preferences > General > Language and Number Format includes Dimension text
orientation: Horizontal / Aligned with measurement. Rotate the complete label
while preserving measurement geometry, bounds and picking. Apply persists the
choice; Cancel does not. Preserve existing orientation until explicitly changed.

## Workflow selection lifetime — December 4, 2026 owner direction

Owner requests a full Plus workflow audit and consistent selection handling.
Clarification: **eligible preselected inputs populate the task and remain
highlighted until Apply**. Rejected/ineligible selections immediately deselect.
Validate items individually so one invalid pick does not drop later eligible picks.
Respect the operation's existing component/history/type/cardinality restrictions.

Successful Apply clears geometry input lists, selected rows, reference picks,
native selection/preselection and task-owned input highlights, including when the
task stays open. Pending pick callbacks must not restore cleared selections.
Done/OK also finishes unselected. Failed Apply retains valid draft inputs for
correction. Existing saved feature inputs, geometry, defaults, Undo, visibility
and coordinate graphics stay unchanged. Persistent variable/catalog/search rows
are data, not geometry selections to remove.

Persistent Selection applies to the existing quick Sketcher utility operations;
it does not override task-panel cleanup. Task-based sketch Pattern, Symmetry,
External Projection and Intersection follow the workflow rule. Nested dimension
measurement/variable utilities preserve parent-task stored inputs.

Owner approved the direct proposal with “Implement the fix.” The selection
lifetime is implemented and installed, with staged and installed native acceptance
checks recorded separately from baseline test limitations. See the
[workflow inventory, reproduced defects and screenshots](../evidence/workflow-selection-20261204/README.md).

## Tapered reference ends — December 2, 2026 correction

Owner identified the exact error: an Extrude to the XY plane previews correctly
without taper, and a Length extrusion accepts taper, but combining Up to shape
and taper was rejected. Correct this geometry evaluation within the existing
approved task controls; no new layout or selection workflow is introduced.

With nonzero taper, **Up to face / Up to shape** accepts a stopping plane parallel
to the profile, including the XY origin plane or the first applicable planar face
of a solid. Keep the selected reference and end mode in the saved feature and
derive the required distance on each recompute. Apply the end offset along the
side's extrusion direction. Preserve units, custom directions, sign reversal,
independent two-sided angles, Solid/Sheet, Add/Subtract, Undo and saved editing.
Finite limiting faces must cover the complete tapered end. Behind/coincident
limits fail explicitly. Curved or tilted stopping faces and symmetric tapered
reference ends remain unsupported with specific errors; zero-taper reference
ends retain their existing native behavior. Open Sheet taper remains unsupported.
See [native reproduction and delivery](../evidence/taper-reference-ends-20261202/README.md).

## Extrude taper reversal — approved December 2, 2026

Owner approved the direct native-widget proposal with “APPROVED, IMPLEMENT”.
Companion `2c41c37237ac`, fixture base `9eb2d7da3d7f2550058724b9a01d3d62c8e966b0`,
fingerprint `01452a162c2b32f08bb3d389aeedcd28588750aefd1492834b90ae96630f5c67`
was re-inspected as fresh and within scope. Chat approval is authoritative;
no companion approval state was modified. The [approved proposal](../evidence/taper-reversal-20261202/proposed.png)
used actual task widgets with prototype buttons and separately evaluated native
geometry; [installed evidence](../evidence/taper-reversal-20261202/README.md) is distinct.

Extrude has **Reverse taper** beside Taper angle and Side 2 taper. Each flips only
its signed angle; the main extrusion direction and other side remain unchanged.
Side 2 follows the existing Two sides visibility. Zero remains zero; repeated
reversal restores the value. Preserve units, precision, formulas and variable or
measurement dependencies by negating the expression, not the source variable.
Invalid drafts remain editable and are reported on explicit reversal. Existing
creation/edit, automatic/manual preview, saved identity, Cancel and Undo remain.
Other feature editors are unchanged. This button delivery did not extend kernel
eligibility; the subsequent tapered reference-end correction above resolves the
owner's now-identified Length-only rejection. The earlier selection-highlight
proposal remains separate and is not implemented by this approval.

## Saved per-feature edit visibility — approved November 29, 2026

Each feature remembers the visible/hidden scene from its creation or last accepted
edit, including unrelated geometry. Reopening restores those choices; do not infer
visibility from the input list. Done/Apply saves the context with the feature's
Undo step. Cancel keeps the last accepted context. Leaving the editor restores the
outside document scene, retaining normal successful result/input visibility changes.
Sketcher's Exit Sketch accepts its scene; the edited sketch remains visibly editable
and its History eye stays on, with its prior visibility restored afterward.

Saved contexts survive file reopening and object relabeling. Independent part
copies remap context to copied geometry. Deleted/reused identities are ignored;
objects added later retain their current visibility. Older features establish a
context on their next accepted edit. Temporary preview masks, colors and materials
remain separate. No additional controls are required. This supersedes earlier
input-only Extrude edit visibility and persistent outside-view eye changes during
feature editing. Native Classic documents retain their native behavior.

## Variable names across native UI — approved November 29, 2026

Owner approved implementation of the remaining variable-name preview after the
pending-feature audit. Properties constraint and variable rows show the public
variable name with `[Variable]`, retaining native driving/driven editability.
Related property and formula-icon tooltips show public names. Native expression
autocomplete shows and matches public names while inserting the same persistent
native paths. Preserve ordinary names, canonical identities, quantities, units,
selection/value editing, rename refresh, Undo/Redo and save/reopen. Classic task
presentation retains its native naming. See the
[implementation and verification](../evidence/variable-surfaces-20261129/README.md).

## External Projection and Intersection in Tasks

While creating or editing a projection or collecting intersections, show only
the active workflow. Apply keeps it open. Cancel, Finish and Escape restore
the sketch panels and their previous expansion states.

## External projection groups — November 29, 2026

Owner approved the direct Qt screenshots and requested implementation in chat
(“implement”). Companion review `4bf34d5d588b`, fixture baseline
`f5a6dc37dae35e7aeae2a0497d18197b06d1ce32`, approved capture fingerprint
`e266f1e6b210fc3aafeeb5a73d10de34ff9322211812adce917238e86ca1c485`.
The capture remained fresh at implementation start. Approval was given in chat;
the companion approval field was not altered on the owner's behalf.

In a Plus sketch, External Projection opens an isolated task, following Sketch
Pattern: source list, click-add/Shift-click-remove, Delete/Remove/Clear, linked
guidance, and bottom Done/Apply/Cancel. Source labels show readable object and
element names; internal mapped topology names remain stored, not displayed.
Apply commits one group and clears picks for another. Done commits pending picks
and closes; an empty Done closes. Cancel discards unapplied picks while preserving
prior Apply results. Canceling an existing group's edit leaves its saved state
unchanged. The normal sketch sections and top action Cancel return on leaving the
task, according to their previous visibility.

Each operation has one projection icon in the viewport, one Constraints entry,
and one condensed Elements entry with matching name/count. Double-click the icon
or either entry to reopen the source list. Curves remain individually pickable.
The Constraints checkbox controls the marker; the Elements checkbox controls its
curves. Preserve those states and native source links through recomputation.

Deleting the Elements operation removes its projected curves and relationship.
Deleting the Constraints relationship or viewport marker retains ordinary editable
curves and existing authored constraints, and lists those curves individually.
Source geometry is never deleted. Reject removal that would orphan dependent
constraints, pattern references or downstream element references. Keep deletion
atomic and Undo/Redo capable. Do not silently retarget deleted source curves.

Preserve native edge/face/point projection, defining/reference mode, component
and occurrence admission, original sketch coordinate graphics, and Classic
document behavior. Existing ungrouped external geometry is not silently regrouped.
New groups use native serialized external geometry identities; no fake solver
constraints or copied source-shape dependency mechanism is introduced. See the
[implementation and native evidence](../evidence/projection-groups-20261129/README.md).

## Reference dimension variables — November 29, 2026

Owner approved publishing reference (driven) dimensions as live measured variables,
explicitly including use by independent geometry in the same sketch. Keep the
reference value read-only. Show "Set measured value as a variable" using the same
section, variable name and notes as driving dimensions. New/unbound dimensions
start collapsed; editing an existing variable starts expanded with its name/notes.
Owner approved November 29: dimension leaders display the user variable name
instead of the generated constraint identifier, for published reference variables
and direct driving-variable bindings. Preserve native name-display preferences,
units, reference parentheses, symbols and colors; ordinary named constraints keep
their names. Internal names and formula paths remain unchanged. Formulas merely
consuming measured variables do not become variable definitions. The Variables list exposes the measured value as read-only;
names and notes remain editable. Existing variable completion/picker and formulas
can use it. Changing source geometry updates its consumers automatically.

Same-sketch source and consumer constraint groups must form an acyclic graph;
direct and indirect feedback are rejected before accepting the expression.
This includes linked sketch-pattern pitch, distance and angular inputs. A pattern
may use a published measurement from independent source geometry or an earlier
pattern in the same sketch. Evaluate the measurement before generating its consumer
copies; reject a pattern whose input depends on its own output. Reopening preserves
the variable formula, and later source changes update the copies in the same solve.
Later sketches/features use ordinary native dependencies. Preserve units, native
constraint identity, rename, Cancel, Undo/Redo and save/reopen. Removing a variable
that is still used is rejected. Published dimensions remain reference dimensions;
edit their geometry to change their values.

## Projection links through sketch-pattern edits — November 29, 2026

Changing pattern spacing, direction or count must preserve dependent projections
of surviving source curves. Native wire reconstruction/healing must not turn those
projections red/missing when the persistent sketch curve identity still exists.
Recover saved references only from one matching exposed curve identity; never
substitute the old edge index or nearby geometry. Truly removed or ambiguous
sources remain missing. Preserve projection identities, constraints, geometry
updates, Undo/Redo and save/reopen. Source editing still defers downstream updates
until the sketch is exited.

## Dimension error timing — November 29, 2026

Owner requested that error messages wait until a dimension field is exited.
Shared Plus task/property dimension editors and the sketch dimension dialog keep
validity checks active while typing but hide the draft's error message. Leaving
the field reveals any remaining error. Enter/OK/Apply remain explicit validation
attempts and may report an error rather than accept an invalid value. Refocusing
an invalid field hides its message while it is edited again; correcting it clears
the pending error. Completion popups remain part of editing.

Preserve existing error wording/style, layout, result feedback, acceptance guards,
units/precision, variables, formulas, Cancel and Undo. Unrelated task errors retain
their normal timing. This owner-specified feedback-timing correction reuses the
approved error presentation without adding controls or changing navigation.
See [installed verification](../evidence/dimension-errors-20261129/README.md).

## Sketch dependency updates — November 29, 2026

Owner reported dependent Extrude and other feature errors while temporarily
opening a profile during sketch editing and requested that all dependent items
wait until the sketch is exited. In a Plus document, entering the existing sketch
editor defers downstream feature recomputation. Sketch geometry, constraints and
solver feedback remain live; unrelated objects may still update. Exiting releases
the dependency chain and recomputes the finished profile. If it is still invalid,
normal feature errors are reported at that point. Preserve Undo/Redo, manual
recompute-freeze settings, file formats and native Classic document behavior.

This is a recompute-lifecycle correction authorized by the owner's request, with
no new controls, layout, navigation or visual styling. No UI mockup is required.

## Combined solid Boolean — approved November 28, 2026

Owner instruction: implement Plus Boolean Union, Subtract and Intersection.
This authorizes the existing native Qt proposal, companion `28689f960864`,
fingerprint `94c01fa40bb30ba9842dc9cff2b145c83751e29d40bb18c846076167864c5bc7`.
The preview remains fresh with no scope violations; tool approval state is untouched.

- Top Union / Intersection / Subtract choices retain the target, tool list and
  options. Union is the default. Intersection keeps material common to every
  operand; Subtract removes all tool material from the target.
- Pick one target and one or more different complete solid results. A face/edge
  pick promotes its whole solid after validating the original occurrence. Ordered
  preselection uses the first solid as target. Sole eligible target may initialize;
  ambiguity requires a pick. Never infer an active Body.
- Five-row tools list uses click-add, Shift-remove, focus-to-collect, Delete,
  Remove and Clear. Clear tools retains target. Swap exchanges the target with
  exactly one selected tool. Invalid additions retain existing valid inputs.
- Keep tool bodies defaults off, retaining source history in either case. On
  retains tools as separate visible results. Disconnected outputs become separate
  Bodies controlled by one editable operation, with in-place edit and Undo.
- Refine defaults on. Collapsed Advanced contains Fuzzy tolerance, default zero,
  with shared units/formulas. Preview contains result name, Result/Inputs, Show
  preview, Recompute on update and Update preview. Input roles have distinct
  target/tool colors; results use normal appearance. Cancel restores original display.
- Empty/no-volume results, invalid solids and no-effect subtraction block acceptance.
  Manual preview acceptance reevaluates the current draft. Downstream-dependent
  output removal is refused with a repair message; recomputed count changes ask
  to reopen the task rather than displaying stale bodies.

Native saved Boolean features retain native editors; non-solid Part selections
retain native Boolean capabilities. Surface/plane splitting remains Trim & Slice.
Section is a separate future modeling/curve workflow, per the owner's explicit
follow-up direction; it is not a fourth choice in this task.

## Unified Fillet & Chamfer — approved November 28, 2026

The owner approved implementation of the combined preview, with dimension defaults
following Settings decimal places while accepting additional precision. Top radio
buttons choose Fillet or Chamfer. The operation modifies one existing solid;
there are no Solid/Sheet or New/Add/Subtract selectors. This scope includes
constant-radius fillets and the three native chamfer modes, not variable radius
or sheet dress-ups.

Use a five-row edge/face collector with click-add, Shift-click-remove, Delete,
Remove and Clear. Faces select eligible native boundary edges. References infer
the source solid. Whole-solid selection or a sole eligible component result sets
context without selecting all edges. Multiple solids require a pick; never use
the ambient active Body. Reject mixed-solid additions while retaining valid picks.
Clear releases context, and clicking the list resumes picking.

Use all edges is initially unchecked and requires a resolved solid. It disables
manual collection while retaining the draft; unchecking restores the draft.
Clear resets both modes. Fillet shows Radius. Chamfer offers Equal distance,
Two distances and Distance and angle; Flip direction appears only for asymmetric
modes. Preserve inactive parameter drafts. All dimension defaults follow the
applicable primary/secondary decimal preference; entered extra precision and
formula bindings survive Accept, editing, saving and reopening.

Use shared Refine, result naming, preview visibility, automatic/manual update,
error feedback and read-only Cancel. Invalid inputs cannot save a stale preview.
The same saved feature may switch between Fillet and Chamfer without changing
identity. Existing native features retain their native editors. See
[delivery evidence](../evidence/fillet-chamfer-20261128/README.md).

### Selection-driven collinear fillets — approved December 6, 2026

The owner approved the direct native previews with: "Approved. Implement the
selection-driven fillet behavior and the highlighting fix, then test and install
both changes." Review `41a2483c5fa1`, fingerprint
`ad0d6b35a0d73e740b25ccbc44d17a79bd1229733fa69198b2f6572d694dbbab`.
The three selection cases and retained-highlights error render were approved in
chat; no companion approval state was written on the owner's behalf.

Selection itself chooses the profile, without another switch. For a straight
convex ridge between planar faces that continues collinearly past a step, selecting
the shallower ridge carries its constant-radius cross-section through the adjoining
segment. Selecting both segments produces the same result independent of pick
order. Selecting only the upper segment uses its local native fillet. The owner's
example is Edge15 (Face4/Face8) continuing through Edge14; Edge14 alone blends
Face4/Face7. Detect topology and support geometry; never hardcode those identifiers.

Only supported unambiguous edge selections use continuation. Face/all-edge
selection, Chamfer and unrelated native fillets retain their meaning. Do not
silently round perpendicular edges. Invalid, conflicting or oversized results
remain errors. Existing saved features keep their original geometry recipe.

Accepted input edges retain their existing highlight style on solver failure,
manual preview updates and Show preview changes. Clear/removal and task completion
remove the corresponding highlights; failure cannot accept stale geometry.
Preserve formulas, precision, reference identity, result names, Cancel/Undo,
visibility rules, axes and all other controls. See
[implementation and verification](../evidence/fillet-continuation-20261206/README.md).

## Unified Helix — approved November 28, 2026

The owner requested the combined Helix workflow, then approved implementation with
the correction that dimensions default to the decimal places in Settings and still
accept more precision. Use the common Solid/Sheet and New/Add/Subtract operation
controls. Sheet creates uncapped geometry and is New-only. Preserve profile and
inactive parameter drafts when changing options.

Offer Pitch + height, Pitch + turns, Height + turns, and Height + turns + growth.
Show only the applicable dimensions and a calculated dependent value. Pitch,
height, growth, cone angle and turns use shared quantity/formula fields. Default
literals and calculated summaries follow the applicable primary/secondary decimal
preference; entered extra precision is retained through Accept, edit and reopen.
The displayed decimal preference must not round stored geometry parameters.

Support sketch vertical/horizontal/normal axes, component X/Y/Z and a selected
straight edge or datum axis, plus handedness and reverse direction. Radius comes
from the profile's distance to the axis. Retain Refine and the native solid fusion
tolerance. Subtract offers Remove outside of profile. Use the shared target,
preview, status, update, Accept and Cancel workflow. New Plus Helix features reopen
in this editor; existing native Helix features keep their native editor.
See [delivery evidence](../evidence/helix-20261128/README.md).

## Unified Sweep — approved November 28, 2026

The owner approved the direct native Qt Sweep preview with **“approved, implement
it”**. One Sweep creation/edit task shares Loft's Solid/Sheet and New/Add/Subtract
layout, explicit target/sole eligible target policy, result naming, preview controls,
OK/Cancel and History editing. Solid/New is the default. Sheet accepts open or closed
section curves, creates uncapped surfaces without thickness, and locks New while
clearing/hiding the target. Returning to Solid preserves sections/paths and stays New.

Sections offer Constant (one profile) or Multisection (ordered profiles), with
Up/Down/drag, Remove and Clear. The independent Sweep path collector accepts a whole
curve sketch or connected, unbranched edges. Collectors use click-add/Shift-click-remove.
Sweep options offer Standard, Fixed, Frenet, Auxiliary and Binormal orientation;
Transformed, Right corner and Round corner transitions; and Refine result. Auxiliary
shows a separate path collector and Match path length ratios. Binormal shows
unitless X/Y/Z fields. Preserve inactive drafts when changing options. Do not expose
unimplemented native scaling-law placeholders. Invalid geometry remains an editable
error and cannot create a partial feature. Saved native Pipe features keep their
native editor. See [approval and delivery evidence](../evidence/sweep-20261128/README.md).

## Trim & Slice — approved November 28, 2026

Rename the Trim Body operation to **Trim & Slice**. At the top place mutually
exclusive **Keep one side** (default) and **Keep both sides** radio buttons.
Retain the target, surface/plane, offset and existing task workflow. One-side mode
retains Reverse and removed-material preview. Both-side mode disables Reverse,
previews both regions as retained, and offers Body 1 name / Body 2 name in Preview.
Apply creates two separate Body containers in the active component with shared
editable cutting inputs. Either result reopens the operation. Keep existing
appearance and positions, persistent identities, Undo and Cancel. Apply resets to
one-side mode; legacy trims remain one-sided. Switching back to one side must block
if removing the second result would break references or delete later features.
The owner approved the direct screenshot with “approved, implement it”; see
[preview provenance, approved layout and installed evidence](../evidence/trim-slice-20261128/README.md).

## Preserve active dimension drafts — approved November 28, 2026

Background task refreshes and dimension-action setup must preserve focus and typed
drafts. They must not commit a number or recompute the preview while typing.
Deliberately leaving a field commits once; manual preview still waits for Update
preview. Defer any editor wrapping until genuine focus-out. Cancel retains its
existing rollback behavior. See [focus repair evidence](../evidence/preview-focus-20261128/README.md).

## 3D Curve — approved December 7, 2026

One **3D Curve** tool has a radio-button list at the top: **Through Points**,
**From Two Sketches**, **Sketch + Depth**, in that order. Selecting a method
changes the input sections and retains that method's unfinished inputs within
the open task. Naming, preview, errors, and Done/Apply/Cancel use the shared
task-panel library. Straight segments and Smooth curve are available for each
method. Preserve Classic rendering and unrelated operations.

Through Points accepts ordered linked vertices, positions along edges, and XYZ
coordinate points. Linked coordinates are read-only; coordinate values use the
common quantity/formula tools. It has explicit Add/Remove/Clear and Up/Down,
optional closure, and native spline parameterization for smooth output.

From Two Sketches has two sketch-curve pickers, projection along their sketch
normals, and selection of a result branch when several are present. Sketch +
Depth has a base sketch curve and depth points defined by a position/depth or
linked 3D vertex. Depth is signed along the sketch normal. A linked depth point
must project onto the base curve. Do not call this method Sketch + Height.

Straight sketch-derived output is a tolerance-controlled approximation; it must
not silently claim exact coincidence with curved sketch inputs. Smooth output
retains the sketch-defined geometry and must report unsupported corners. Missing
references retain the draft and identify the correction needed. These reusable
curve features remain separate from Loft. Guided Loft integration is a later task.

Owner approved the [updated three-method screenshots](../evidence/curve3d-methods-preview-20261207/README.md)
directly in chat. [Implementation and current input limits](../evidence/curve3d-implementation-20261207/README.md)
are recorded separately from this owner-intent contract.

## Number the first default object — December 7, 2026

Owner rule: the first default object of a type starts with suffix **001**.
Implement this now for **sketches and 3D curves only**; other types will be
updated later. Examples: Sketch001, Sketch002; 3D Curve001, 3D Curve002. Do not
start with an unsuffixed Sketch or 3D Curve. Keep existing saved names, identities,
references, and explicitly entered custom names intact. Apply the rule to default
name generation and actual new-object allocation, not only task-panel display.

## Result names in Preview — approved November 28, 2026

Every operation that adds a feature to component History exposes an editable result
name in Preview. Start with the existing automatic label; mesh defaults instead use
`<Part_Name>_Mesh001`, then `002`, using the owning component's label. Multiple
outputs expose one field per output. Preserve drafts through recomputation and
input reorder; editing starts with the saved label. Done/Apply saves the name with
the operation, Apply prepares the next default, and Cancel discards draft edits.
Empty names retain the workflow and show inline feedback. Names change labels only;
internal identities and links remain stable. Immediate feature commands first show
name review before running their existing operation. Existing documents are not
renamed retroactively. See [approval, screenshots and delivery evidence](../evidence/result-names-20261128/README.md).

## Linked sketch pattern — approved November 28, 2026

Default new sketch patterns to generated copies linked to solved original curves,
without duplicating internal constraints. Retain one editable group and existing
layout/dimension controls. Keep the old constraint-based behavior as an Advanced
option; preserve old files until explicit conversion. Provide Make independent
to detach generated curves at their current positions, with Undo and confirmation.
Source geometry stays editable; generated copies cannot feed constraints back
into their source. Place Advanced options and Make independent side by side.
The owner explicitly approved this correction and implementation;
see [contract and screenshots](../evidence/linked-sketch-pattern-preview-20261128/README.md).

## Mesh selection and defaults — approved and installed November 27, 2026

Remove the Solid/Surface picker controls. Collect the solids/surfaces actually
selected in one list. Advanced uses radio buttons for the meshing model and sets
its default parameters. The main panel shows the controls available for that model,
initially Standard linear/angular deviation. Advanced OK defaults apply to this mesh
and future new meshes; main edits affect only this mesh. Keep existing feature
recipes when editing. This supersedes the earlier disabled-field proposal.
Apply clears inputs and restores saved defaults. Advanced Cancel discards draft
changes. Selected faces are not promoted to their whole body, and whole-source
coverage removes duplicate face coverage. See the
[approved preview](../evidence/mesh-defaults-20261127/README.md) and
[installed verification](../evidence/mesh-settings-delivery-20261127/README.md).

## Approved geometry workflows — November 27, 2026

November 28 unit-entry correction: whole-shape pattern length fields accept explicit
units such as `0.5 in`, preserving exact native lengths and the chosen display unit
when editing saved patterns. This covers linear spacing/overall length, mirror
offset, polar axis origins and Multi-transform steps. Keep the existing layout,
counts, angles and Apply/reset defaults. See
[installed verification](../evidence/body-pattern-units-20261128/README.md).

Mirror, Linear Pattern, Polar/Circular Pattern and ordered Multi-transform collect
complete finished bodies or sheets, including earlier cuts. A face/edge click selects
its whole source. Merge touching copies; keep separated copies in one History item
when Merge is enabled. Unmerged copies become separate results. Saved references and
parameters reopen in the same task. Use bottom Done/Apply/Cancel with Apply/reset.

Intersection curve has one mixed list and no Pick dropdown. Accept curves from earlier
sketches, solid edges/faces, surfaces and whole results only when owned by the active
component and preceding the edited sketch in History. Preserve exact topology; reject
self/later/foreign sources. Linked solids/sheets create section curves and crossing
curves create points. Done/Cancel leave the outer sketch editor open.

In External Intersection, click a line or spline endpoint on the sketch plane
to select its parent edge. Show that edge in Selected sources and preview the
linked point. For an end-on line, accept either end if one is on the plane
and the two ends coincide in plan. When several edges share a vertex, ask for
the intended edge. Reject off-plane picks without projecting a point. Keep
the camera orientation through preview and Done.

Mesh from Shape allows selection after opening, with solid/surface collection and
native meshing settings. One application creates one combined mesh in component
History. Empty lists stay empty; successful Apply resets and failures retain inputs.
Source geometry remains. This approval resolves the combined-output preview assumption.
Saved meshes follow their stored source geometry when recomputed, regardless of the
active component or file, including no active document. Interactive creation/edit
selection still requires the owning component. This December 3 correction preserves
mesh settings, source links and feature identity; see
[verification](../evidence/mesh-recompute-20261203/README.md).


Trim Body collects a target solid and either connected surfaces forming one combined
boundary or a fundamental/created plane. Include offset and reverse. Finite tool
surfaces must fully pass the target periphery; do not automatically extend short tools.
Retain editable dependencies, one Undo step and the common Apply/reset workflow.

Clone copies the child's whole/per-face appearance and transparency when creating the
body/surface result. Later clone appearance edits remain independent. The existing
Clone panel is unchanged. New components hide fundamental planes, while sketch and
datum-plane creation temporarily show them and restore prior/manual visibility.

All seven previews are approved and installed; see
[delivery and bounded validation](../evidence/approved-workflows-20261127/README.md).

## Clone · Unite bodies · approved December 15, 2026

In **Clone → Sources**, put **Unite bodies** immediately after Remove and
Clear. New Clones start unchecked and create separate results. Enable the
checkbox only when the selection contains two or more whole solid bodies
from direct child occurrences. Keep sketches, surfaces, curves, points,
planes and mixed geometry out of the union. Extract geometry keeps its
separate Join surfaces control.

When checked, show one result name, one preview and one editable History
entry. Intersections and shared faces are eligible if the complete set
forms one valid solid. Gaps and contact only at an edge or point prevent
acceptance. Clear the invalid preview and put the shared warning **directly
under Unite bodies**, above the explanatory text. Keep Done and Apply
disabled until the user corrects the selection or clears the checkbox.
The same check applies with Show preview off. Cancel discards pending edits.

Keep each visible source face's material, transparency and occurrence
overrides, including boundaries between different coplanar finishes.
Reopen the same task with the saved sources and checkbox state. Editing a
united result keeps its identity. Clearing the checkbox during edit reuses
the first result and creates the remaining ones in the same Undo step.
See [source links and exclusion](../PARTS_COLLECTIONS.md#united-clones).

## Clone viewport picks and Appearance boundaries — approved November 27, 2026

Clone accepts a viewport click on a body, surface or sketch of a direct child
occurrence without requiring Browse direct children. A face/edge pick resolves to
its whole source object; picking a Body's current Tip resolves to that Body.
Repeated occurrences retain their exact placements and separate references.
Duplicate picks, Shift removal, direct-child boundaries and Excluded validation
remain in force. Extract geometry retains its separate face-selection contract.

Appearance's selected and preselected faces retain the configured View preference
fill colors and enable flags. Their true boundary edges, including holes, receive
a contrasting black or white outline. Tessellation triangles are not outlined.
These temporary, unpickable overlays preserve original materials and Undo state
and disappear when targets are cleared or the task closes.
See [delivery evidence](../evidence/assembly-selection-20261127/README.md).

## Shared Apply workflow — approved November 27, 2026

The owner approved all pending previews together. Appearance, Move Components,
Sketch Pattern and Sketch Symmetry place **Done, Apply, Cancel** below every input
and selection field. Successful Apply commits once and restores fresh task defaults:
empty lists/references, default modes/numbers/options, and cleared pending picks,
previews and drag handles. Failed Apply retains inputs. Empty Done closes; otherwise
Done applies valid inputs and closes. Cancel discards only unapplied inputs, retaining
earlier Apply transactions. Move no longer offers Keep selection after Apply.
Native workbench tasks outside these Plus workflows retain their own behavior.

Symmetry starts with Create symmetry constraints enabled and Delete original disabled.
These remain mutually exclusive. A source point on a line axis receives Coincident
with its mirrored counterpart; other points retain Symmetric. Point-center symmetry
retains its native behavior. The bottom Cancel exits the tool; Exit Sketch remains
separate. The duplicate header Cancel is hidden for Pattern and Symmetry only.

Appearance Face mode shows collected/hovered faces in the View selection/preselection
preference colors, respecting both enable flags. Unpickable view overlays preserve
original materials, placements, visibility, native picking and Undo. Removing/clearing
targets, switching to Body, applying or closing removes these temporary highlights.
This section supersedes earlier retained-input/default-off descriptions below.

## Appearance workflow — owner approval November 27, 2026

Parts/History > Appearance opens a native task panel. Body and Face radio buttons choose
the selection mode; a list shows the targeted geometry. Body-to-Face expands all
CAD faces of the listed bodies; Face-to-Body lists each owning body once. The
collector follows existing click/Shift-click, Remove, Clear and Delete behavior.
Eligible explicitly selected bodies/faces are retained. Without such a selection,
the list starts empty; hover, edge and vertex inputs never select all component
results. A History feature action selects that exact owned feature, including
older Body features. Selecting a Body container resolves its current tip. Sketches
and child components remain excluded. Meshes support whole Body appearance;
mesh facets are not CAD faces. The November 27 approved History/selection correction
supersedes the earlier automatic whole-component default.

Selected/preselected face overlays contain only the requested face subelement,
never the whole source solid. Other faces retain their authored appearance, and
the existing selection preferences control highlight colors and enable flags.

Color uses a native chooser. Transparency uses a synchronized 0–100 percent slider
and number field, with Mixed displayed for differing initial values. Only edited
appearance fields change. A whole-body color replaces its face colors; editing
selected faces preserves other faces and all unrelated material fields.

Done applies and closes. Apply commits and keeps the task open. Cancel discards
unapplied edits, retaining earlier Apply results. Each application uses native Undo;
shared imported definitions retain native linked Undo across source and host files.
Changes affect all instances of the shared definition, with no occurrence overrides
or geometry/history nodes. Stale geometry/context is rejected before applying.

Status: owner-intent specification, reconstructed 2026-10-10. **Only the confirmed requirements are authoritative.** Material headed **Needs owner confirmation** is preserved for review and must not be treated as an approved change. The current application, agent-written specifications and implementation reports do not establish owner approval. Newer explicit owner decisions supersede older decisions on the same subject. See [evidence and unresolved decisions](EVIDENCE_AND_DECISIONS.md).

## Confirmed requirements

### Create/edit component instances — November 25, 2026

November 26 approved refinement: placement follows the native draw style live,
retains source colors, and applies at least 50% face transparency to the temporary
preview only. Parts > Add to active component opens this same task with the selected
sources. Outside-assembly destinations require the assembly-switch/Cancel prompt
specified in [Component Panel](COMPONENT_PANEL.md#active-component-additions-and-placement-display--november-26-2026).

Add existing/new keeps the component navigator and uses Next to open Create instances.
Quantity, Linear, Grid and Circular share one native form with per-definition counts,
parent-local coordinates, preview and prominent validation errors. Change parts
returns to the navigator preserving valid arrangement settings. New Component remains
separate. Right-click an individual pattern member to Edit instance pattern with the
same saved controls/references. Cancel leaves documents unchanged; OK commits one
operation. Preserve surviving identities and block referenced/edited-member removal.
Use native unit fields and reference collectors. Pattern members are controlled by
the pattern; independent Quantity links can be moved/constrained. See
[component contract](COMPONENT_PANEL.md#instance-quantities-and-patterns--approved-november-25-2026).

### Unified Clone and separate Extract geometry — November 25, 2026

Owner-approved extension, November 27: **Join surfaces** is checked by default
for new Extract geometry tasks. One face or one connected set of faces sharing
edges creates one extracted surface History feature. Connectivity may pass through
other selected faces; point-only contact is insufficient. Disconnected, overlapping
or invalid/nonmanifold joined input shows prominent TaskStatus feedback and blocks
acceptance without changing the document. The user can correct the selected faces
or uncheck Join surfaces. Unchecked creates one separate History feature per face,
in selection order, including disconnected faces. Keep the source solid intact.

History Edit restores the saved faces and checkbox. Joined results retain all source
associations and recompute as surfaces/shells, never solids. Splitting an existing
joined result retains its identity for the first face and appends the other results,
in one Undo step. Cancel preserves the existing feature. Missing source faces must
produce an error rather than silently shrink the joined result. Legacy extractions
open as separate-face results. Retain existing component ownership, face selection
gestures, preview controls, and contextual surface-selection toolbar behavior.
See [delivery evidence](../evidence/joined-extraction-20261127/README.md).

One Clone workflow collects whole geometric objects from direct child occurrences,
with parent-owned results named cloned body/surface/sketch/plane. Faces, edges and
vertices cannot be Clone inputs. Extraction is a later, separate operation: select
a face on a parent-owned cloned body to produce an extracted surface. Keep the
source body and child construction history intact. The native proposal uses the
existing list gestures, Remove/Clear, source/result columns, preview controls and
shared TaskStatus feedback. Creation and editing use the same task with saved
references. See [owner contract](COMPONENT_PANEL.md#clone-from-direct-children--november-25-2026).
The owner subsequently authorized implementation. Modeling > Other opens these forms;
History Edit reopens the existing result with its source. Direct-child browsing retains
occurrence identity. Preview creates no model objects; OK is atomic and Cancel leaves
no Undo entry. Saved source associations update independently of the preview toggle.

### Part-owned assembly constraints — November 25, 2026

Use the native joint tools and editor for constraints in the selected active assembly,
independent of the component in Edit. The parent row represents its fixed origin;
references may also use its own geometry or geometry within its direct child instances.
Reference/Excluded children cannot be selected as new assembly-constraint inputs.
Show component labels in the native reference list. Retain native joint types, values,
offsets, reversals and limit controls. Solve Assembly operates on the selected assembly.

Double-click/Edit on a saved constraint reopens the same editor with its references
and values. Acceptance updates that object in place. Cancel restores references,
values and placements; cancelling the first constraint also removes the newly created
backend. Creation, editing and deletion support native Undo/Redo. Invalid references,
incomplete input and conflicting constraints keep the editor open with the shared
prominent error feedback and do not commit a successful result. Collector layout and
approval are owned by [Component panel](COMPONENT_PANEL.md#assembly-constraints-and-padded-tabs--november-25-2026).

### Fillet edge selection repair — November 23, 2026

Owner reported a freeze after opening Fillet on an Extrude, clearing the automatically
selected edges, then picking an edge. Fillet must not automatically select every edge
on entry. In Plus component documents, whole-solid selection opens an empty collector;
explicit edge/face picks are retained. Keep the native explicit Use all edges option.
With no selection, a sole component result supplies the target; multiple results
require explicit selection, independent of Classic active Body. Connected/Tangent
curve selection must deliver each edge once and remain responsive when the task
consumes and clears picks. Preserve the native Fillet editor, geometry and identities.
This is a correction of the existing workflow, not a new task layout. See
[repair evidence](../evidence/fillet-20261123/README.md).

### Shell selection after opening — November 23, 2026

Owner requests opening Shell without choosing faces beforehand. Empty selection
or an incompatible curve must not prevent entry; users select faces in the open
task. This supersedes launch-blocking geometry guidance in the earlier routing repair.

Owner amended the proposal: **no target body/solid field**, and no Select faces or
Confirm Selection toggle. The selected faces implicitly identify their owning solid.
Clicking/focusing the face list activates viewport picking; clicking new faces adds
them. Delete removes highlighted list rows, as does Remove; Clear faces empties the
list. These actions remove references, never the source geometry. Keep at least five
visible rows with scrolling. Editing a parameter retains the list; click the list to
resume picking, without a confirmation step. Compatible preselection still populates
the list; empty or incompatible preselection still opens the task.

The owner requests this same list-driven selection pattern for Fillet/Radius and
comparable feature workflows, replacing their Select/Confirm Selection toggles as
they are updated. Preserve the installed selection-loop safeguards and native gates.

The [amended UI-only proposal](../evidence/shell-list-preview-20261123/README.md)
supersedes the earlier target-field prototype and awaits approval. It derives one
solid from the faces, preserves valid inputs on incompatible picks and allows a
different solid after clearing the list. Keep native Shell options and saved feature
identities, prominent recoverable errors and component access/history rules. No
active Body dependency. Owner approved Shell and shared Fillet/Radius, Chamfer and Draft list controls.
Implemented and installed; 20 focused and 99 installed native checks passed.
See [implementation acceptance](../evidence/dressup-lists-20261123/README.md).

### Unified Loft — November 23, 2026

Owner requests combining Additive/Subtractive Loft into one Loft with New/Add/Subtract,
matching Extrude/Revolve, and merging their Plus task entries. The
[native UI proposal](../evidence/loft-workflow-preview-20261123/README.md), including
the Solid/Sheet amendment, was explicitly approved in chat: "Approved. Implement".
Session `64ec80523dda`, fingerprint
`7f0837fb50c2141b8aa3107c2211c811187ef2617d025e89b32be62a6ace28ba`, was re-inspected
as fresh and within scope before implementation; tool approval state was untouched.

Owner additionally requested Solid/Sheet output. The approved workflow uses the
same two-column arrangement as Extrude/Revolve: Solid/Sheet left, New/Add/Subtract
right. Solid defaults on. Sheet selects and locks New, disables all operation
buttons, clears/hides the target and accepts compatible open or closed section
curves/edges/wires to create an uncapped sheet without thickness. Returning to
Solid keeps New, re-enables operation choices and preserves section selections.
Solid requires closed section profiles with supported native vertex endpoints.
Closed connects the final section back to the first; it does not cap a sheet.
Store output in saved features and restore it on editing; existing supported
Lofts default Solid. Sheet uses Loft preview in place of Tool volume.

New defaults to a new solid. Add/Subtract require an explicit current target or
the approved sole-eligible-target shortcut, independent of Classic active Body.
Choose target before collecting additional sections. Collect section profiles in
order in a five-row scrolling list, with drag reorder and Up/Down/Remove/Clear.
Use sketch profiles and planar faces, retaining supported native vertex end
sections. Require at least two compatible sections; preserve native validation
and expose Ruled surface, Closed and Refine result. Reordering sections changes
loft traversal, never the required predecessor order in History.

Reuse shared target highlighting/temporary visibility, Add green/yellow and
Subtract red/pink validity colors, Tool volume/Result, Show preview, Recompute on
update, Update preview and prominent recoverable errors. Same creation/edit task,
identity-preserving acceptance, clean Cancel, Undo/Redo and save/reopen; History
navigation/restoration, tree eyes and dependency/access rules remain applicable.
All sources/target belong to the explicit Component context; no ambient Body fallback.

Plus single/multiple-sketch and applicable binder task cards show one Loft entry.
Classic retains Additive/Subtractive Loft labels and routes to shared Add/Subtract
in Plus documents. Plus Loft entry defaults New. Preserve native legacy document
workflows, existing identities/settings and unrelated ribbon/tab/coordinate visuals.
Implementation scope: shared Loft engine/task, creation/edit dispatch, native Loft
command bridges, Plus task watchers/entry command and relevant registration/tests.
No Pipe/Helix migration is included. Saved native Loft features retain their native
editor and properties; newly created Plus Lofts use the shared creation/edit task.
See [implementation and native acceptance](../evidence/loft-20261123/README.md).

### Component-owned operation routing — November 23, 2026

Owner explicitly clarified that FreeCAD Plus has no active Body. Every modified
operation uses the active Component plus selected inputs/targets or saved feature
references. Selecting a solid for Shell must operate on that solid even when the
Classic native active Body is different or absent. Shell opens with an empty face
list when no faces are preselected; the first valid face determines the solid.
Extrude/Revolve use their shared Plus tasks for older Body-owned sketches too.
The rule and migration acceptance live in
[development guidelines](../DEVELOPMENT_GUIDELINES.md#component-routing-without-an-active-body--november-23-2026).
This repairs the approved workflow; no new layout was proposed.

### Shell and Thicken — November 23, 2026

Owner requests renaming Thickness to Shell for solid hollowing and a separate
Thicken feature that turns sheets into solids with designated thickness. Thicken
must offer New/Add/Subtract, matching Extrude/Revolve. Invalid geometry must not
leave a feature operation stuck. Existing prominent-error, target-selection,
preview-color, History and tree-visibility conventions apply. The
[native proposal](../evidence/shell-thicken-preview-20261123/README.md) illustrates total thickness, direction and invalid-selection feedback.
Owner later placed Thicken in Modeling's new Surface section, alongside the six
existing Surface tools, and removed the standalone Plus Surface tab. See the
[updated combined preview](../evidence/surface-modeling-preview-20261123/README.md).
Owner approved the combined scope in chat: "approved, implement". Session
`5e9afa49ce33`, fingerprint `54411b35662f1b635829af79c86f77f4f28f2201cd715b2343c81026f8634db4`
was re-inspected as fresh and within scope before implementation; tool approval
state was left untouched.

### Revolve Solid/Sheet output — November 23, 2026

Owner requests the same Solid/Sheet options as Extrude. Solid is selected by
default; Sheet automatically selects and locks New. Use the same left/right
operation layout and preserve the rotation axis and angular controls.
The owner approved the [native preview](../evidence/revolve-sheet-preview-20261123/README.md)
and requested implementation. Sheet clears any target; returning to Solid leaves
New selected and re-enables all operations. Open curves generate uncapped sheets;
existing saved Revolves default to Solid. See
[implementation evidence](../evidence/revolve-sheet-20261123/README.md).

### Extrude Solid/Sheet output — November 23, 2026

Owner requests Solid/Sheet radio buttons on the left of Operation, with
New/Add/Subtract on the right. Solid is the default. Sheet automatically selects
New and grays out/locks the entire operation group. Solid re-enables those choices.
Extruding an open line as Sheet creates a sheet with no solid thickness. Preserve
the shared creation/edit workflow. The owner approved the
[native proposal](../evidence/extrude-sheet-preview-20261123/README.md) and explicitly
requested implementation. Returning to Solid leaves New selected. Closed profiles
in Sheet produce uncapped sheets as well; existing saved Extrudes default to Solid.
See [implementation evidence](../evidence/extrude-sheet-20261123/README.md).

### Sketch Exit and action Cancel — November 23, 2026

The December 6 approved header update supersedes the button labels/visibility
below: simple active operations show their name and **Done** (same native Escape
callback); full workflows keep their own controls. **Exit Sketch is hidden for
every active operation**, including embedded workflows, and shown only when idle.
See [implementation](../evidence/sketch-operation-header-20261206/implementation.md).

Owner requests **Exit Sketch** replacing the sketch editor's Close button, plus an
adjacent **Cancel** while geometry creation, constraint application or another sketch
action is active. Cancel follows native Escape semantics for that action and keeps
the sketch open. Completed geometry/constraints are retained. Hide Cancel when no
action is active; Exit Sketch keeps native sketch-closing behavior. The
[native-widget proposal](../evidence/sketch-exit-preview-20261123/README.md) was
approved for implementation together with the selection toolbar changes. Cancel
is an action button rather than a dialog rejection: one Escape may reset an
unfinished drawing step while leaving its tool active, in which case Cancel
remains visible. This applies in both task UI modes and preserves the existing
LeaveSketchWithEscape preference.

### Sketch-selected modeling workflows — November 23, 2026

Owner requests Plus-mode Modeling Tools use current shared workflows, with Extrude
instead of separate Pad/Pocket entries. Classic retains its native buttons but
redirects to the shared workflow. The [proposal](../evidence/sketch-tools-preview-20261123/README.md)
also consolidates implemented Revolve/Groove in Plus and routes both Classic buttons
to shared Revolve; subtractive entries preselect Subtract. Other modeling tools keep
their current entries until corresponding workflows are implemented. The owner
approved the preview and implementation.

Owner subsequently approved implementation of all three pending previews. For
future migrations, combining additive/subtractive workflows (such as Loft) must
also combine their Plus task entries. Classic buttons remain and route to the
shared workflow with the matching operation. See the
[feature migration contract](../DEVELOPMENT_ROADMAP.md#shared-feature-workflow-migration-contract--november-23-2026).

### Remove New Body starting prompts — November 23, 2026

Owner instruction: remove all Tasks-panel entries offering New Body as the starting
point for a part. Component feature workflows create Bodies internally as results.
The proposal removes the Start Part watcher card across task-panel modes, preserving
Create Geometry and other task actions. [UI preview](../evidence/no-body-task-preview-20261123/README.md)
was approved for implementation with the other two pending previews.

### Prominent error feedback — November 23, 2026

Owner instruction: highlight the task-panel attachment/order error like the existing
Extrude target field; apply the same prominent treatment to all future implemented
error messages. Inline errors must stand out from ordinary task guidance and remain
readable. Use the target field's amber/pale-amber/dark-text palette consistently.
Keep the reason and recovery action in the text; do not rely only on color.

The owner approved the [native proposal](../evidence/task-error-preview-20261123/README.md).
It defines a
shared wrapped amber error box in Plane, Sketch, Extrude and Revolve. Newly raised
offscreen errors are brought fully into view without changing focus; repeats do not
keep scrolling. Valid recovery clears the highlight, while incomplete/idle/success
guidance remains normal. Use the shared treatment for future implemented inline
errors; existing native modal errors retain their native presentation. See
[implementation evidence](../evidence/task-errors-20261123/README.md).

### Attach Sketch in a linked component | December 27, 2026

Resolve the selected managed sketch from the active component occurrence,
including a sketch in a linked file when the parent assembly owns none.
Display its identifier, nickname and support. One compatible plane or flat
face can be selected before the task in either order. Validate the occurrence,
ownership, History order and recompute before accepting. Preserve the original
sketch identity and descriptive labels. See [History](COMPONENT_PANEL.md).

### Reject later sketch supports before attachment — November 23, 2026

Owner bug report identifies the Attach Sketch button (`Sketcher_MapSketch`): creating
a sketch, then a plane, must not allow attaching that sketch to the later plane.
Validate the pre-attachment History order before writing any support or map mode.
Reject the selection, preserve the previous support/placement/order, and tell the
user to reorder History so the input precedes the sketch, then try again. Do not
silently reorder History as a side effect of accepting the new dependency. After
the user explicitly reorders the independent plane before the sketch, attachment
may proceed. Apply the same guard to sketch support-property picks. This repairs
the already-approved sequential-input contract; it adds no new task layout.
See [repair evidence](../evidence/sketch-attachment-order-20261123/README.md).

### Guided construction plane methods

New Plane defaults to Parallel through point. The Method dropdown changes the
typed reference fields. Pick either a planar support or a point first. The
defining point supplies the position directly. Use Offset by distance for a
signed distance. XY, XZ and YZ populate plane fields. Clear, Delete and
Shift-pick remove individual inputs. Changing methods retains compatible picks.

Three points requires noncollinear vertices. Two coplanar lines accepts
intersecting or distinct parallel lines. Through line and point contains the
line and an off-line point. Normal to line at point uses the line as normal.
Midplane bisects two distinct parallel planes. Angle about a line rotates the
reference plane about an in-plane axis. Normal to curve at point uses the
tangent at a point on the selected curved edge.

The method selection supersedes automatic combination switching in New Plane.
Keep the original sketch placement collector, optional origin and orientation,
and saved definitions when editing existing documents.

### Compatible plane picks and interchangeable references — November 23, 2026

Owner request applies to both creating a datum plane and choosing a sketch plane.
Each pick updates the preview. Keep compatible defining references together; when
the newly picked reference conflicts with the existing defining set, replace the
whole set with that new reference alone. In particular, XY then XZ leaves only XZ
and previews that plane. Two distinct coplanar lines remain together and define a
plane; compatible incomplete sets stay available for the next pick.

A line and point define a plane through the point, normal to the line, in either
selection order. Planes and planar faces are interchangeable; so are lines and
straight edges, and points and vertices. These rules belong to the defining-geometry
collector. Keep the separate origin and axis override controls and their meanings.
Unusable/foreign/later geometry must not discard valid prior selections; distinguish
geometric conflicts from admission failures or invalid offset/axis settings.

The existing saved line-plus-point construction defines a containing plane. Preserve
those saved results and reference identities when adding the new normal-through-point
construction. No implicit geometry migration on open, recompute or Cancel.

Owner approved implementation together with History ordering: "implement the plane
and sketch placement as well as the reordering of the history tab". Both shared
tasks and the production solver are installed. A hidden `NormalToLine` construction
flag preserves older containing-plane results when absent/false; new selections use
the normal-through-point construction. Opening or cancelling does not migrate it.
See [implementation evidence](../evidence/plane-history-20261123/README.md).

### Target guidance and sole-solid selection — November 23, 2026

Owner revision supersedes the unapproved November 22 popup: highlight the target field
instead, and automatically choose the sole body when Add/Subtract is selected.
The approved shared Extrude/Revolve behavior selects the current result when exactly
one eligible solid exists in the edited component. Preserve an existing valid target.
With multiple candidates, focus/highlight Target solid in amber and say "Choose a
target solid before selecting curves." With none, explain that a solid is needed.
Use inline guidance, not a modal popup.

Count eligible current Body results, not every History feature. Respect source
ownership, validity and predecessor rules for edited features; never select the
edited feature or a later result. A hidden sole target uses the existing temporary
selected-solid display without changing its History eye. Retain profile selections.
New Solid needs no target. Handle direct startup, target removal/invalidity, region
picking and Cancel. Deliberate Clear must not trigger automatic reselection on every
preview/numeric update. Continue the shared behavior for similar future workflows.

The owner approved implementation together with coordinate-system persistence:
"then implement both the target selection and the coordinate system persistence".
The [revised native UI preview](../evidence/target-highlight-preview-20261123/README.md)
defines the appearance. See [implementation evidence](../evidence/target-coordinate-20261123/README.md).

### Unified Revolve workflow request — November 22, 2026

Owner instruction: apply the same workflow to Revolve New Body, Add and Subtract,
combining the former Revolution and Groove workflows, with an identified rotation
axis, offset measured in degrees and distance replaced by degrees of rotation.
Use the existing feature-centered New Solid wording for the new-body result, matching
Extrude. Creation and editing use one task. Carry over profile collection, the requested
at-least-five-row scrollable list, selected-target visibility/color, Add green/yellow
and Subtract red/pink validity colors, numeric commit timing, History task scope,
source ownership, visibility restoration and native validation/Undo behavior.

The owner approved implementation: **"implement the expanded selection list and revolves"**.
The [layout proposal](../evidence/revolve-workflow-preview-20261122/README.md) adds
Axis of rotation, angular Start offset and Rotation angle controls to the shared
sections. This instruction supersedes D2763–D2765's old confirmation gate
for combining the workflows and angular fields. Other archived details below remain
unconfirmed unless explicitly covered by this request or existing shared-task rules.

The implementation uses native angular construction for Angle, symmetric/two-sided
rotation and Through all (360°). Angular start/end references are planes containing
the selected axis; end offsets are also degrees. Unsupported native To first/To last
entries remain disabled with an explanation. Invalid axes, intersecting profiles,
overlapping sweeps beyond 360°, unreachable/unsupported limits and invalid Boolean
results cannot be accepted. Native/body-owned legacy Revolution and Groove editors
remain available outside the shared component workflow; no legacy conversion is implied.

### Expanded selected-curves lists — November 22, 2026

Approved with the combined Revolve implementation: Extrude and Revolve profile lists
must show at least five complete rows and scroll to every selection. Size from native
font/row metrics and allow for a horizontal scrollbar so long names do not consume
the five-row minimum. Full labels remain available in tooltips. Keep native selection,
Remove/Clear/Whole sketch actions and task-panel scrolling in creation and editing.

### Shared selected-target and validity display — November 22, 2026

Owner instruction: apply Extrude's selected-target visibility and valid/invalid
preview colors to all similar feature workflows as they are implemented. A selected
target must remain visible in the configured selection color even with its History
eye off, without changing saved visibility; use the same target-field opacity and
temporary-display cleanup. Additive volumes use green when valid and yellow when
invalid; subtractive volumes use red when valid and pink when invalid. Preserve real
validation and prevent invalid acceptance. Apply these operation meanings where
applicable; do not invent color meanings for unrelated operations. This is a standing
requirement for future workflow work, not a claim that those workflows exist today.

### Extrude selected targets and validity colors — November 22, 2026

The owner approved displaying a selected Add/Subtract target even when its History
eye is off. Show it in the configured selection color, opaque while the Target
field is active and translucent after leaving it. This is temporary task display;
do not turn on or save its History visibility. Keep this selected-target display
when Show preview is off or automatic recomputation is disabled. A target already
visible remains natively pickable for face/edge references.

Add tool volumes are green when valid and yellow when invalid. Subtract tool volumes
are red when valid and pink when invalid, including no intersection/no material
removed. Retain a constructible tool after result validation fails, with the real
error and disabled OK. Do not reuse stale geometry or invent a tool when construction
fails. New Solid remains blue. Valid Result view keeps its normal result; invalid
Result view falls back to the invalid colored tool. Changing inputs with automatic
recompute off clears the displayed old volume until Update preview; target display
and eyes still work without recomputing. Keep native geometry/validity rules, numeric
commit timing, source ownership, selection settings, saved visibility/materials,
Undo and task cleanup. Tool colors must remain distinct through translucent solids.

### View fitting after sketch exit — November 22, 2026

The owner requested "exiting a sketch should resize the view to include the sketch"
and approved the direct native preview. Leaving new or existing nonempty sketch
drawing fits the visible model so the full sketch is included. Retain the normal
post-exit camera orientation and existing object visibility; fit after native camera,
coordinate-system and task-layout restoration. Drawing zoom remains under user
control while editing. Empty/deleted sketches, cancelled placement and closed or
replaced views must not trigger a stale camera adjustment. Preserve History tab
restoration, selection, constraints, geometry and native Undo/Redo.

### Sketch coordinate-system visibility — November 22, 2026

The owner requested "opening a sketch should hide the coordinate system" and
approved the direct native preview. Entering new sketch drawing or editing an
existing sketch temporarily hides the component Coordinate System: Origin point,
X/Y/Z axes and XY/XZ/YZ planes. New Sketch plane selection still shows its planes.
Sketcher's own red/green drawing axes remain visible. Leaving restores prior
coordinate visibility, while explicit History eye choices retain native task and
Undo semantics. Other geometry visibility is preserved. Automatic hiding must
not change saved visibility, add document edits or persist through save/reopen.
History eyes remain usable and reflect the current viewport display.

### Sketch dimensions and feature-task History — November 22, 2026

Owner approval: "Approved, implement both changes: no automatic dimensions and
switch to History during feature tasks, then restore the previous tab when leaving."
Mouse-only sketch drawing must not create unsolicited width, height, length,
radius, diameter or angle dimensions. Clearly applicable geometric constraints,
including coincidence and horizontal/vertical, remain enabled. Deliberate numeric
entry and explicit dimension commands remain available; existing dimensions stay
intact. Cursor-driven numeric labels must not be mistaken for user-entered values.
Typed fields still commit on focus leave; spin steps still commit immediately.

Part-feature creation/edit selects Components History on entry and restores the
prior Models/Part Tree/History tab when finishing, cancelling or abandoning the
task. New Sketch placement and native drawing form one task for this purpose.
Manual browsing remains possible during editing; refreshes do not force History
again. Scope tab restoration to the task's panel/view and clean it up on view or
document closure. See the component-panel specification for tab ownership.

### Extrude visibility and shared tree controls — November 22, 2026

The owner approved the direct native storyboard and instructed: **"Approved,
implement these changes for Extrude and enable the tree visibility controls in
all similar workflows."** The [approval and preview record](../evidence/extrude-visibility-20261122/approval.json)
identifies the exact candidate; no Companion approval state was written for the owner.

History eyes and Part Tree visibility remain usable during feature tasks. Preserve
the edited component/occurrence checks. A visibility action joins an existing native
editor transaction without accepting, cancelling or replacing it; idle eye actions
remain independently undoable. Unrelated pending operations still guard idle changes.
This covers shared Sketch, Plane, Extrude and Move workflows and native feature/datum
tasks through their common panel controls; it does not change their geometry or forms.

New Extrude initially hides construction planes, axes, points and other unusable
geometry. Currently shown sketches and solids/sheets with faces remain visible;
previously hidden eligible geometry is not revealed. Explicit eye choices can show
or hide geometry throughout the task, including optional direction/start/end references.
Editing an existing Extrude initially reveals only its profile geometry and target
solid if applicable, alongside the operation preview. For a face profile, display
the referenced face, not the whole donor object unless that object is also the target.

Visible model solids are temporarily 65% transparent. Entering Target solid makes
them opaque for picking. The chosen target uses the SelectionColor preference;
moving to another task control restores translucency while retaining that color.
Viewport/tree picking continues the active reference field. Hidden objects stay
hidden through focus changes. Temporary colors/transparency and automatic visibility
restore on completion, cancellation, context change and document close; explicit
Extrude eye choices remain source-owned and undoable. Accept does not copy temporary
target materials into the new feature. Eye clicks do not recompute a manually held preview.

Extrude profiles accept whole sketches, closed sketch regions and individual planar
faces of solids or sheets. Native face links stay associative, including picks through
Body/occurrence paths. Bare solid edges, axes, points and datum planes are not profiles;
nonplanar faces report the native planar-profile limitation. Existing sketch profiles,
optional references, New Solid/Add/Subtract, numeric commit timing and panel layout
remain intact. A face profile does not consume/hide its entire donor solid or sheet.

### Extrude rendering and sketch visibility correction — November 22, 2026

The owner reported diagonal artifacts in a rectangular Extrude preview and existing
geometry disappearing when entering the next sketch. Owner direction: visible
items must stay visible, and hidden items must stay hidden during sketch editing.
Both corrections were previewed in native disposable fixtures and explicitly
approved in chat: "Approve both corrections".

Extrude keeps its existing colors, transparency, controls and operation behavior;
its solid preview must shade faces consistently without diagonal triangle artifacts.
Entering a component sketch editor preserves other geometry's visibility, including
prior sketches, solids, supports and external geometry. Native editing graphics and
camera behavior remain; History eyes continue to allow explicit changes. Temporary
fundamental planes during placement retain the previously approved lifecycle.

Direct native proposal: [clean extrusion](../evidence/render-visibility-fix-20261122/proposed-extrude.png),
[preserved sketch visibility](../evidence/render-visibility-fix-20261122/proposed-sketch.png).
Session `6701f7246f6c`, seed `988a72b88d2d9ac7a06c23b7ec83f508bcbc9e4d`,
allowlist `ui/fixes.py`, fingerprint
`3716426d3f9acdcae424a11acfdf14f7bc8e11418a1c7c276f3511096c95b927`.
The proposal changed only a disposable native fixture; production acceptance is
recorded in [WORK_STATE](../WORK_STATE.md#extrude-rendering-and-sketch-visibility-correction--november-22-2026).

### Typed values versus arrow steps — November 22, 2026

**Approved in chat November 22; implementation acceptance is recorded in WORK_STATE.** Owner:
“while editing an extrude and any other feature, keep it such that editing the
number value doesnt change the preview until the field is left. however, clicking
the up and down arrows to adjust the length should update the preview immediately”.
This refines the earlier blanket focus-leave rule: typed input is deferred, while
an explicit up/down spin-button step commits immediately with focus retained.
The step uses the current valid entry. Later focus leave must not duplicate that
update unless more text was entered. Recompute on update off retains manual preview.
Keep existing controls, units, precision, limits, expression handling and validation.
Apply consistently to shared feature inputs and native numeric editors; do not
special-case only the Extrude Length control in production.

The isolated native Extrude editing prototype demonstrates:
[typed 12, preview still 8](evidence/numeric-step-20261122/numeric-typing-proposed.png),
[Up to 13, preview immediately 13](evidence/numeric-step-20261122/numeric-arrow-proposed.png),
and the [current delayed-arrow baseline](evidence/numeric-step-20261122/numeric-arrow-before.png).
[Checks](evidence/numeric-step-20261122/prototype-check.json) exercise actual Qt
up/down clicks, retained focus, deferred typing, no duplicate blur update, manual
mode, and unchanged saved geometry/Undo. The temporary prototype step handler is
not the shared implementation; production implementation and native editor verification are recorded in
[acceptance](../WORK_STATE.md#design-interaction-implementation--november-22-2026).

Companion session `bd29cb90beec`, seed `0bbb563eaa428cad592b86ea209bea6eb0793d12`,
allowlist `ui/step_preview.py`, fingerprint
`cedbece46e79b70c1f021f61cf36368073b38dfa7b14c45a5ce5d13fbc1763db`.
The isolated prototype remains historical evidence; the owner subsequently approved
production implementation together with the Design idle and sketch visibility changes.

### Design idle actions proposal — November 22, 2026

**Approved in chat November 22; implementation acceptance is recorded in WORK_STATE.** Owner: “while in design
mode and nothing is selected, the options in the task panel should be new sketch,
Datum Plane, Datum Line, and Datum Point”. This is approved together with the sketch visibility
proposal below and the numeric arrow-step refinement above.

With an active editable component, no selection and no active operation, the Design
task panel offers exactly **New Sketch**, **Datum Plane**, **Datum Line**, and
**Datum Point**, vertically in that order. The proposal uses native task command
icons/links under **Create Geometry**, replacing the idle **Start Part / New Body**
prompt. Selection returns to contextual options; an ongoing operation retains its
task even if selection is empty. Toolbar, History, Origin visibility and operation
layouts are preserved. Datum Line/Point creation tasks are not redesigned here.

Direct screenshots: [current idle panel](evidence/design-empty-20261122/before.png),
[proposed four actions](evidence/design-empty-20261122/proposed.png).
Native TaskWatcher prototype commands only record activation; actual creation,
component ownership and transitions were subsequently implemented and verified;
see [acceptance](../WORK_STATE.md#design-interaction-implementation--november-22-2026).
[Fixture checks](evidence/design-empty-20261122/prototype-check.json) verified order,
stub activation, selection/active-task guards and unchanged objects/Undo.

Companion session `197361ac1c38`, seed `83398ae6271b74ccaecd0338a1c74cca0cba4a42`,
allowlist `ui/empty_preview.py`, fingerprint
`309d1ca9e3c8eb504bb6a4160de44cd23e96d9662dc6244343cb071d06b85a69`.
The isolated prototype remains historical evidence; production acceptance is separate.

### Sketch planes and History visibility proposal — November 22, 2026

**Approved in chat November 22; implementation acceptance is recorded in WORK_STATE.** Owner: “automatically show
the fundamental planes when creating a new sketch. also make it possible to hide
and show objects in the history tab while doing so”.

Approved sequence: New Sketch shows the edited component's XY, XZ and YZ planes
while choosing support. The existing fixed-left History eyes can hide/show model
objects and individual planes without closing the task or changing support picks.
Axes retain their existing visibility, and the task layout, native plane appearance,
Origin grouping, preselection and numerical focus-leave behavior are preserved.
Automatic plane visibility is temporary and restores when placement ends; explicit
eye choices should retain normal user visibility semantics. Implementation must
handle History visibility safely during native sketch drawing too, without breaking
the sketch transaction or Cancel. This last phase is not validated by the prototype.

Direct native simulation screenshots: [before](evidence/sketch-visibility-20261122/before.png),
[planes shown](evidence/sketch-visibility-20261122/proposed.png),
[solid and YZ plane hidden through History](evidence/sketch-visibility-20261122/hidden.png).
No new controls are proposed. The isolated handler changes only disposable fixture
visibility and restores it afterward; it is not production persistence integration.

Companion session `e312b15f0ebe`, seed `13628139222557fb2255a66696293e00e8372623`,
allowlist `ui/visibility_preview.py`, fingerprint
`02b290a86faa425eba51f54ce8c8a489b1350bb3e6ba4c3e483e7d85d99d47fe`.
Both sides use the installed native app corresponding to `74537162bf` and equivalent
disposable fixtures. [Prototype checks](evidence/sketch-visibility-20261122/prototype-check.json)
exercise actual eye clicks, hide/show, preserved task/support, restored visibility
and unchanged object inventory/Undo. Production acceptance is recorded separately.

### Sketch offset and local axes proposal — November 21, 2026

**Approved in chat and implemented.** The owner noted that Create Sketch lacks Offset and
asked how local X/Y/Z could stand out from coincident fundamental axes, suggesting
orange and bold. The isolated native proposal adds **Offset** and **Reverse offset**
under sketch support selection. Zero remains on the support; signed distance follows
its unflipped normal. Flip normal changes orientation without moving the offset
sketch plane. Numeric updates wait for focus leave, and automatic-off keeps the last
preview. Creation and placement editing share the saved control.

The proposed shared Plane/Sketch local indicator uses orange, thicker lines and
larger bold X/Y/Z labels. Its arms are 1.4 times the previous length, separating
local labels from fundamental labels when origins coincide. The preview draws the
local indicator visibly over geometry; fundamental/global axes remain unchanged.
This is a visual distinction, not a change to coordinate frames or geometry.

Direct screenshots: [current Sketch](evidence/sketch-offset-20261121/before.png),
[5 mm offset and orange axes](evidence/sketch-offset-20261121/proposal.png),
[coincident-origin axes](evidence/sketch-offset-20261121/axes.png) and
[reversed offset](evidence/sketch-offset-20261121/reverse.png).
[Prototype checks](evidence/sketch-offset-20261121/prototype.json) passed for deferred
updates, reverse offset, position-preserving normal flip, automatic-off, inherited
plane frame and unchanged object inventory/Undo. OK was disabled in that isolated
candidate. Production creation/editing now saves the offset and enters native sketch
drawing normally; older managed sketches default to zero without migration on open
or Cancel. See [installed acceptance](../WORK_STATE.md#sketch-offset-and-orange-axes-implementation--november-21-2026).

Session `3a22e0142561` supersedes unrendered `daeaead683ed` after the axes request.
Seed `b423e491db3a5fac2d5f9d571c5f615f61f98bb6`; allowlist `ui/sketch_task.py`.
Final inspected fingerprint:
`cd97d1eb5894ba755d80faa829ef7cbb4827e5d2d4807ccf3c00e5d4b6098e4f`.
Scope/capture checks passed; no tool approval state was changed.

### Idle task panel

Before a document exists, show **New File** and **Open**. Dock Tasks at the right initially and preserve the user's later customized location. The DOCX's proposed actions after New File are retained below for confirmation. Do not derive additional idle actions from whichever commands the current build happens to display. [C06](EVIDENCE_AND_DECISIONS.md#c06)

### Right-hand Tasks dock — November 21, 2026

The owner approved the docked Tasks preview in chat and instructed implementation.
Tasks initially occupies a resizable dock to the right of the modeling viewport,
both while idle and during an operation. Existing Tasks overlay/floating layouts
receive this default once. Subsequent user choices of location, width, floating
state and visibility are remembered; other overlay memberships are preserved.
The initial width is 320 logical pixels. Native task contents are unchanged.

Approved native screenshots: [before](evidence/tasks-dock-20261121/before.png),
[docked task](evidence/tasks-dock-20261121/approved-task.png) and
[docked idle](evidence/tasks-dock-20261121/approved-idle.png).
Companion session `c074100600fa` used an isolated source snapshot at
`b9f1a232a8c99be460c910180515ca82a295ca31` because the main repository's preview
configuration/submodules prevented direct review creation. Candidate fingerprint:
`11ae30691ad140ce547dd63dec99b1f701823dd8137c8d52ff216805a8c6daa5`.
Approval is the owner's chat instruction; no tool approval state was changed.
Installed-app and persistence evidence is in
[WORK_STATE](../WORK_STATE.md#right-hand-tasks-dock--november-21-2026).

### Plane source | December 29, 2026

Use **Existing Plane** and **New Plane** radio buttons for each attachment or plane limit.
Start with Existing Plane and an empty field when there is no explicit support.
Pick in the view or component History. Show the selected label and allow clearing it.
In New Plane, show just one action, **Create Plane…** or **Edit Plane…**, alongside
**No plane yet**, **Valid plane** or **Invalid plane**. Keep this feedback visible
at narrow task widths. Switching back restores the other source for the open task.
Only the active attachment applies to the feature. The plane editor returns to the
parent and defaults to private placement with Add to component history unchecked.

### One-level Plane editor | December 29, 2026

Sketch placement, Reference Image, Trim / Split, Mirror (including Mirror steps)
and Extrude start and both limits offer **Create Plane…**. **Edit Plane…** opens the linked
created plane. Direct picks, built-in planes and simple offsets stay available.

Keep the parent task open and suspend its pickers and preview. Host the complete
New Plane editor in its place with a parent heading. The child cannot open
another child. **Use Plane & Return** selects the result in the originating field.
**Cancel & Return** discards that visit. Restore the parent fields, camera and preview.

**Add plane to component history** starts unchecked for each new plane. Keep a local
definition linked to the feature, hidden from component History and from other
reference-image choices. Checking the box promotes that same support to a named
reusable History plane. List other dependents when editing a shared plane.
A shared plane remains shared.

Apply or Done commits the plane and consuming feature together. Parent Cancel
rolls back uncommitted creation, promotion and editing, including shared edits.
Apply establishes a new cancellation boundary. New Sketch can continue into
drawing under the same Undo transaction.

### Shared axis picker | December 29, 2026

Revolve, Linear pattern and Polar pattern offer Two points alongside their original
axis choices. Select Start point and pick a vertex, then pick End point. Start defines
the origin and the ordered pair defines positive direction. Use distinct points.
Switching to a picked straight edge restores the line chosen in this task.
Only the active references are stored. Polar pattern uses the picked origin.
Mirror continues to use its plane picker.

### Extrude start and end limits | December 29, 2026

In Start choose Reference. In Extent or Second side choose Up to face. Existing
face or plane accepts a model face or a plane in the view or History. Start uses a
planar reference. New Plane opens the complete plane workflow with component history
off by default. Return to the same field to edit the created plane. Preserve all
other inputs. Up to shape uses a whole-object field. Clicking a solid face in
that mode selects the solid. Keep each limit and each type's choices independently
during the task. Store only active links. Cancel rolls back local plane changes.

### Extrude after Apply | December 29, 2026

Clear the limit drafts between operations. Expand and reveal the profile list on
Apply. Route the next face pick to the new profile until another field is activated.

### History dependency warning | December 29, 2026

Use a red guide for a requested insertion that violates dependency order. A
reference image with an active plane attachment must stay after the named plane.
Identify both rows in the warning dialog and panel. Report unchanged order when
already adjacent, with no Undo entry. For a single loose row moved over unrelated
items, describe the nearest legal position used in the one undoable change.

### Component-local support ordering | December 29, 2026

Only displayed features have History insertion slots. A private plane created in
another feature's task travels before its first consumer. It does not add a row,
a group member or an independent blocker. Follow its links to enforce real input
dependencies. Shared planes retain their own rows even with the visibility eye off.
Use one Undo entry for the move and keep the attachment intact.

## Permanent plane sharing

New Plane starts private with an independent Private_Plane_XX sequence. Add to component history suggests the next public Plane_XX, counting renamed public planes. Preserve custom nicknames. Show Add plane to component history in the parent New Plane section and the child plane editor for the current draft. Carry the parent's choice into the editor and allow the parent to publish the returned draft. Once the parent applies or finishes, omit the checkbox from both panels for any saved support, private or shared. Keep geometry references intact. New Plane creates an independent support. Cancel restores the previous attachment and removes the draft.

## New Plane workflow revision — November 21, 2026

Owner direction: New Plane opens in the right-hand Tasks panel. Remove the
Select geometry/Enter values dropdown and the separate Select button. Geometry
selection is active immediately; retain the XY/XZ/YZ plane shortcuts. Once the
selected elements define a plane, show a purple preview with its origin and
orientation. A combined **Origin and Orientation** section expands for adjustments.
Owner refinement: remove origin-coordinate and X/Y/Z-vector readouts from this
section, including its collapsed summary. Retain the origin marker and axes in the
3D preview. Origin accepts only a selected point;
clearing/deselecting that point defaults to the universal origin projected onto the
plane. Choose X or Y, then use a line, edge or two points to define that axis. The
proposal uses first-to-second point order for direction and derives the other axis
to maintain a right-handed frame. **Flip normal** reverses the preview's Z axis,
preserving the plane position and chosen in-plane axis. No numeric origin/vector
entry fields are present. A selected off-plane point is projected onto the plane.
Direction references must be straight edges/lines or two distinct points; their
direction is projected into the plane. Degenerate/perpendicular directions are refused.
The preview's coordinate frame is local
to the proposed plane; existing global coordinate graphics stay unchanged.

The owner approved this simplified UI in chat and explicitly requested implementation.
The approved native prototype is session `bb9622ce36bb`, fingerprint
`26f40e674d694d71da62c2ad1da6a1ac8b5d4703e7c4915dbce94f4fb4e9bec9`:
[combined section](evidence/plane-task-20261121/combined.png),
[flipped normal](evidence/plane-task-20261121/flipped.png),
[native prototype checks](evidence/plane-task-20261121/combined-prototype.json).
This supersedes session `b81d0fbb375d`; its separate-section screenshots remain historical.
Those prototype images used presentation fixtures. The implemented task now accepts
real geometry picks, creates/edits associative component-owned planes, and supports
native Undo/Redo and save/reopen. Plane definition accepts a planar face/plane,
three noncollinear points, a line and off-line point, or two distinct coplanar lines.
The existing New Plane command opens this task for Plus component documents without
requiring a Body. Legacy documents retain their native datum command.
Approval is the owner's chat instruction; no tool approval record was modified.
See [installed acceptance](../WORK_STATE.md#new-plane-implementation--november-21-2026).
This direction supersedes conflicting unconfirmed plane-form proposals below.

### Archive-guided plane proposal — November 21, 2026

**Approved in chat:** “implement the concepts, do not copy over the code.”
The owner requested a review of the abandoned fork, starting with Create Plane.
[Source findings](../ARCHIVE_REFERENCE.md#plane-workflow-review--november-21-2026)
inform a focused refinement of the approved form above:

- Specific next-pick guidance distinguishes incomplete from invalid selections.
- Readable numbered reference names match persistent amber point markers;
  straight-line references also receive a temporary highlight.
- Picking an existing defining reference again toggles it off. Delete removes
  selected list entries or clears the focused origin/axis reference field.
- **Reverse axis** sits beside Clear axis, reversing X/Y together while preserving
  the origin and Z. Flip normal keeps its existing meaning.

Preserve the combined section, universal-origin default, X/Y definition controls,
purple plane/local frame, XY/XZ/YZ shortcuts and focus-leave numeric recompute.
No coordinate/vector forms or selection-mode controls return. Creation and editing
share the resulting workflow; axis reversal is now saved on the plane, while older
planes default to unreversed without mutation on opening/Cancel. Temporary origin-plane visibility and broader curve support
remain separate recommendations in the archive review.

Direct native screenshots: [current two-point state](evidence/plane-guidance-20261121/before.png),
[proposed next-pick guidance](evidence/plane-guidance-20261121/proposal.png),
[defined plane](evidence/plane-guidance-20261121/defined.png), and
[expanded frame with reversed axis](evidence/plane-guidance-20261121/frame.png).
The fixture uses an isolated document/profile; the candidate reuses the installed
read-only plane solver. OK is deliberately simulated and creates nothing.
[Prototype checks](evidence/plane-guidance-20261121/prototype.json) passed for
guidance/highlights, reversal preserving origin/normal, repeat-pick toggling,
Delete, focus-leave numeric updates and unchanged object inventory/Undo count.
These checks do not establish production acceptance or archived-build behavior.

Companion session `1a6b86c4f6b2`, source seed
`651cac309f2f62aa21f801f7ff1ecdcc0e86d537`, allowlist `ui/plane_task.py`.
Candidate fingerprint:
`4036cbc0e10ddda0f4528687063d79cbb4cd40b0503b73d1b017c9f27d5318c3`.
Scope inspection passed and capture was current at approval. No tool approval state
was changed. The concepts were implemented afresh in the current plane task/solver;
archived source was not copied. See [implementation acceptance](../WORK_STATE.md#plane-guidance-implementation--november-21-2026).

### New Sketch placement workflow — November 21, 2026

Owner direction: choose a plane or face, designate origin and orientation, then
create the sketch. Preselected items must appear as the sketch-plane references
when the task opens. The approved task reuses New Plane's visual structure:
**Sketch plane**, **Origin and Orientation**, and **Preview**. It retains XY/XZ/YZ
shortcuts and point-origin/X-or-Y-direction/Flip normal controls, without coordinate
readouts, a Select button or a selection-mode dropdown. The later approved Offset
controls above extend the initial support-only proposal. At zero offset the sketch
lies on the selected support. OK creates the sketch and proceeds
to native drawing/constraint editing; Cancel creates nothing. Placement editing must
reuse this same task with saved inputs under the shared create/edit rule.

Owner refinement: choosing a plane automatically inherits its origin and complete
orientation. Choosing a planar face instead projects the part-local origin and
part X axis onto that face. The existing fields show readable automatic reference
labels, without coordinates or vectors. Explicit point/direction overrides remain
available; clearing an override restores the support-dependent default. If part X
is perpendicular to the face, its zero-length projection requires an explicit axis
selection. These sketch defaults do not change the New Plane origin rule.

The proposal accepts one plane or planar face. Multiple preselected references are
shown without silently choosing one; the user removes extras to obtain a valid
support. References retain native mapped identities but display readable face names.
The original preview candidate used read-only frame calculation and a transient
overlay; its OK action was a simulation. The approved implementation now creates
a native sketch, enters drawing, and reuses the task for saved placement editing.
Reorient Sketch and attachment editing open that workflow for sketches created by
it; regular sketch drawing/constraint editing remains native. See
[installed acceptance](../WORK_STATE.md#new-sketch-placement-implementation--november-21-2026).

Owner approved this revised workflow and authorized creation/placement-editing
implementation in chat on November 21, 2026: "approved. implement the new sketch
workflow with these automatic origin and orientation defaults, and make sure
editing sketch placement opens the same workflow."
Approved session `a2bc3ec0e274` supersedes `c01f5acbdf83`, seed
`f4fe8fd90a4b432e238d95aca4a62b7b11f89f12`, candidate fingerprint
`64b13aadcffc48e2218b08dd30990acce93548ad83826dadf361dfe4b6d70d67`.
Direct renders: [current attachment dialog](evidence/sketch-task-20261121/baseline.png),
[preselected face](evidence/sketch-task-20261121/preselected-face.png),
[origin/orientation](evidence/sketch-task-20261121/origin-orientation.png),
[inherited plane frame](evidence/sketch-task-20261121/inherited-plane.png),
[preselected History plane](evidence/sketch-task-20261121/history-plane.png).
[Prototype checks](evidence/sketch-task-20261121/prototype.json) verify face/History
preselection, translated/rotated plane frame inheritance, part-local face defaults
under a moved/rotated part, restoring defaults, degenerate projection feedback and
recovery, preservation of multiple selections, invalid empty support and no
model-object creation. No tool approval state has been modified. This new owner
direction supersedes conflicting unconfirmed New Sketch proposals below.

### Extrude task proposal — November 21, 2026

This initial length-only proposal is superseded for review by the
[archive-guided proposal](#archive-guided-extrude-proposal--november-21-2026) below.
The archive-guided proposal was approved with the November 22 radio-button
amendment recorded below.

Owner request: preview a similar Extrude task with **New Solid**, **Add** and
**Subtract**, including target selection, before implementation. The isolated
native proposal reuses the New Plane/New Sketch section style: **Operation**,
**Profile**, **Extent** and **Preview**. New Solid hides the target field. Add and
Subtract show **Target solid**; click the field and pick the current result in
History or the model. Clear removes that target; OK requires one for these modes.
Selected sketch/curve references populate Profile, with Remove/Clear controls.

This first proposal covers length-based extrusion: One side, Symmetric or Two
sides (revealing Second length), Sketch normal and Reverse. Alternative native
termination types, custom directions and taper are not part of this first UI
proposal and remain available in the unchanged installed native task. The
proposal uses blue/green/red translucent tool volumes for New Solid/Add/Subtract,
including the full removal volume through the target. These are tool overlays,
not evaluated Boolean results. Show preview and Recompute on update follow the
existing task pattern; numbers redraw only after focus leaves their field.
Future creation and operation editing must share this task with saved inputs.

**Approval pending.** Companion session `45e8bcfeb03a`, isolated seed
`b81bd2ded194f80b2d3aa95a5c24ed7a14f7bc30`, exact allowlist `ui/extrude_task.py`,
candidate fingerprint `0890da6ef6250cd9f5060eec482d2c43cbd9d2b7b162dcfc64b47c75162a3607`.
Direct screenshots: [current native task](evidence/extrude-task-20261121/baseline.png),
[New Solid](evidence/extrude-task-20261121/new-solid.png),
[Add](evidence/extrude-task-20261121/add.png),
[Subtract](evidence/extrude-task-20261121/subtract.png),
[missing target](evidence/extrude-task-20261121/missing-target.png).
[Prototype checks](evidence/extrude-task-20261121/prototype.json) verify preselection,
mode/target controls, selection, deferred numeric redraw, automatic-update-off and
unchanged model object inventory/Undo count. The candidate renders a disposable
fixture through transient Coin geometry; OK is simulated. No production command,
extrusion/Boolean backend, persistence or installed payload has been changed.
No companion approval state was modified. This proposal does not approve the
conflicting historical/unconfirmed Extrude items below.

### Archive-guided Extrude proposal — November 21, 2026

**Approved November 22, 2026, with the radio-button amendment below.** The owner requested a fresh workflow informed
by archived concepts, with no old implementation copied. The
[archive review](../ARCHIVE_REFERENCE.md#extrude-workflow-review--november-21-2026)
explains what to recover and what to leave behind. The new native Qt proposal uses
the current light theme and right Tasks dock:

- **Operation:** New Solid/Add/Subtract; Add/Subtract require an explicitly picked
  current target solid. Mode changes retain the selected target for reuse.
- **Profile:** preselected sketch/curves, Remove/Clear/Whole sketch, persistent
  amber outline and planned closed-region picking. One connected closed region
  with optional holes is the intended initial solid-profile contract.
- **Start:** Profile plane, Offset or Reference; reveal a signed start offset and
  picked start reference only when relevant. This offsets the extrusion start,
  independently of the saved sketch placement offset.
- **Extent:** One side/Symmetric/Two sides; label a symmetric dimension Total length.
  Independent side end controls expose Length, Up to face, Up to shape, To first,
  To last and Through all. Reference and end-offset rows appear only when relevant.
  Target-dependent ends require a target; missing references receive direct guidance.
- **Direction and taper:** collapsed by default; profile normal or a picked straight
  axis/edge, length measurement convention, per-side taper and Refine result.
  No numeric XYZ direction-vector form is restored.
- **Preview:** Tool volume (blue/green/red) or Result, Show preview, Recompute on
  update and explicit Update preview. Numeric changes commit only on focus leave;
  automatic-off retains the previous overlay until refreshed. Future creation and
  editing must share all controls and saved inputs.

Direct screenshots: [New Solid](evidence/extrude-guidance-20261121/new-solid.png),
[Add to a picked face limit](evidence/extrude-guidance-20261121/add-limit.png),
[Subtract tool volume](evidence/extrude-guidance-20261121/subtract-tool.png),
[Subtract result](evidence/extrude-guidance-20261121/subtract-result.png),
[two sides](evidence/extrude-guidance-20261121/two-sides.png),
[start/direction/taper controls](evidence/extrude-guidance-20261121/advanced.png),
[missing target](evidence/extrude-guidance-20261121/missing-target.png), and
[installed native baseline](evidence/extrude-guidance-20261121/before.png).

**Prototype limits:** OK creates nothing. This fresh candidate simulates a known
circular profile and plate; transient Part shapes demonstrate actual fixture
Boolean results without adding document features. Region hit-testing, optional-hole
profiles, general first/last/whole-shape limits, nonplanar references, custom direction,
independent taper/measurement semantics, persistence and operation editing still
require production design/integration and tests. Showing controls does not establish
backend support. Temporary target visibility is restored on mode change/Cancel;
the owner documents/profile and installed payload were untouched.

[Prototype checks](evidence/extrude-guidance-20261121/prototype.json) passed for
preselection, required target/limit, real selection field routing, the shown
up-to-face and through-plate fixtures, tool/result switching, numerical focus-leave,
manual refresh, symmetric/two-side controls, unchanged object inventory/Undo and
restored target visibility. The archived tests were not run.

Session `c706bf161145`, clean isolated seed
`29009520f1f7d7a60e2e4be1c1713f600c477794`, allowlist `ui/extrude_task.py`.
Final inspected fingerprint:
`1284f27b1decce0620010a1e4fe709bc6a105cdb57a2505272f0a51841e06439`.
Scope/capture checks passed. No tool approval state was modified.

### Extrude implementation — November 22, 2026

Owner instruction: **"make the operation a radio button option stacked vertically,
new solid, add, subtract. then implement"**. This approves the preceding direct
native preview and explicitly authorizes that amendment and implementation.
Operation now uses an exclusive vertical **New Solid / Add / Subtract** radio
group; other approved sections, controls, colors and terminology are retained.

The amendment was rendered in isolated session `c706bf161145`, fingerprint
`551bd082d03c3d3e78b1c70bbff4de8f930d718086556f408faf88fba69e74dc`.
[Direct amended native preview](evidence/extrude-20261122/radio-preview.png).
Chat authorization governs this limited amendment; companion approval state was
not modified. No archived implementation was copied.

Plus Extrude opens the task directly, including with no profile selected.
Preselected sketch/curves and eligible targets populate their fields. After
selecting a sketch, clicking inside a closed region selects its boundary curves
and immediate holes; Whole sketch restores the complete profile. Fields route
native picks to target/start/limit/direction references. Remove, Clear and Delete
edit the profile/reference lists. The amber profile outline remains while an
end or target is incomplete. Numbers commit on field leave; automatic-off keeps
the old preview until Update preview. OK validates the latest field values.

OK creates one associative Extrude, supplying its internal native Body. History
Edit/double-click reopens the same prefilled task and preserves feature identity.
Cancel and previews do not change model objects, persistent visibility or Undo.
Result preview hiding is local to the active view and composes with component
display rules. Existing native body-centered features retain their editors.

Geometry boundaries: closed planar profiles must produce one valid solid;
targets are current component-owned native Body results. Start references must
be parallel to the profile. Taper accepts Length ends and parallel planar reference
ends as specified above; native until-face coverage restrictions remain for
zero-taper face/shape limits. Whole solid limits resolve the first
forward boundary intersected by the profile. Moving an operation to another
internal Body after it has downstream features is rejected. Imported-Part
targets and legacy migration remain separate. These are explicit validation
errors, not disabled mockup controls.

See [implementation and installed acceptance](../WORK_STATE.md#extrude-implementation--november-22-2026).

### Numerical field updates

**Numeric recompute rule — owner instruction, November 21, 2026:** all numerical
fields must defer "Recompute on update" until the user leaves the field. Do not
recompute previews or geometry for intermediate keystrokes, incomplete values or
while the user is still editing the field. Tab or clicking another control commits
the field; valid committed values trigger recompute only when that option is on.
When it is off, keep the prior preview until an explicit refresh or final acceptance.
Final acceptance validates the latest values before creating/updating geometry.
This is application-wide intent, including native and Plus task forms. Shared Qt
integer/decimal editors, native QuantitySpinBox/InputField and Plus Move/Rotate
preview consumers now defer numerical value updates until focus leaves. Bound
InputField expressions also avoid document writes while typing. Final acceptance
reads the latest valid value. The [acceptance record](../WORK_STATE.md#new-plane-implementation--november-21-2026)
distinguishes tested editor families and workflows from arbitrary third-party editors.

### Shared task patterns

**Shared create/edit workflow — owner instruction, November 21, 2026:** editing
any feature or operation must reopen the same task-panel workflow used to create
it. Reuse the same form, controls, selection methods, preview and validation;
populate them from the feature's saved parameters and references. Acceptance
updates that existing feature in one undoable operation, preserving its identity
and downstream references. Cancel leaves it unchanged. Numerical fields use the
same focus-leave recompute rule in both modes. Do not introduce a separate editing
dialog or a reduced editing form. This applies to all current and future feature/
operation workflows; each integration must verify both creation and editing.
Plane creation and editing already share `PlaneTask`, including History Edit and
native tree double-click. This rule does not claim that all legacy/native feature
editors have been individually audited or retrofitted.

Use sketches, operations/features and other geometry as the user's modeling vocabulary. Background Body ownership must not require independent Body management. Feature selection lists, collapsible sections, preview choices and their exact defaults are preserved in the DOCX-derived sections below; most earlier authorizing conversations are unavailable. Do not silently remove fields just because a toolbar action is consolidated. [Current owner direction](EVIDENCE_AND_DECISIONS.md#current)

A modeling operation requires an edited component. The file cannot own sketches or modeling geometry; selecting a component once does not enter Edit. Definitions, storage, external edits and the November 24 approved Add Component workflow follow [Component Panel](COMPONENT_PANEL.md). [C09](EVIDENCE_AND_DECISIONS.md#c09)

Component geometry inputs must respect the confirmed [Part Type rules](COMPONENT_PANEL.md#part-type-and-visibility): unpromoted Reference and Excluded geometry cannot be used. [C10/U069](EVIDENCE_AND_DECISIONS.md#c10) The owner reaffirmed that all Reference geometry must first be added to the active component's History through **Add Reference Feature**, before any use in that component. Direct selection or silent automatic reference creation cannot bypass this prerequisite. [October 11 clarification](EVIDENCE_AND_DECISIONS.md#reference-geometry-prerequisite---october-11-2026)

G1.7b3t extends that admission check to existing split/join link-property editors,
including Slice Apart filters. A refusal keeps the editor open; removing links
remains available. See the [technical boundary](../ARCHITECTURE.md#splitjoin-property-editor-admission-g17b3t).
Tree drop/replacement remains separate; this adds no new operation workflow.

G1.7b3s applies the prerequisite and edited-component result ownership to existing
split/join command creation, including individual Slice Apart results in History.
The [technical boundary](../ARCHITECTURE.md#splitjoin-creation-integration-g17b3s)
records supported inputs and deferred input editing; this defines no new workflow.

G1.7b3r extends that admission boundary to existing Compound link additions through
native drop/replacement hooks and the Links editor. Refusal retains current links;
removal remains available. See the [technical boundary](../ARCHITECTURE.md#compound-link-edit-admission-g17b3r).
This integrates component rules with the existing operation UI.

G1.7b3q applies the same prerequisite and component ownership to native Compound
creation, keeping ordered input links and the native geometry behavior. Its
[technical boundary](../ARCHITECTURE.md#part-compound-integration-g17b3q) covers
command creation only; this does not define a new Compound task workflow.

G1.7b3p applies that same component preflight and ownership to the separate
Part Section command, preserving the existing Section algorithm and base-derived
line appearance. Its [technical contract](../ARCHITECTURE.md#direct-part-section-integration-g17b3p)
records the supported scope; WORK_STATE records acceptance.

G1.7b3o extends eligibility checks to Part Cut, Intersection, Union and the Boolean
operation dialog's Apply action. Accepted local operations keep input ownership
and place the result in the edited component's History. Cross-component inputs and
external destinations through an importing assembly remain outside this supported
path; the [technical contract](../ARCHITECTURE.md#part-boolean-eligibility-and-ownership-g17b3o)
records the boundary. This does not approve a new Boolean workflow.

G1.7b3n applies the same prerequisite at PartDesign Boolean command start and tool
addition, before native selection normalization or ownership mutation. Refusal keeps
the current task and tool list intact; removal remains available. This is component
eligibility integration, not a redesigned Boolean or Add Reference Feature workflow.
See the [technical boundary](../ARCHITECTURE.md#boolean-input-admission-g17b3n);
WORK_STATE owns build/runtime acceptance. Cross-component Full Component tool
ownership remains undefined by the latest Reference-only clarification.

Implementation boundary: G1.7b3e guards native PartDesign profile intake and Sketcher
Projection/Intersection reference admission using the shared component policy. Their
native editors and geometry rules remain the baseline. G1.7b3f extends this to native
attachment inputs (picked, initial batch and typed) and the shared PartDesign picked
axis/direction/plane collector. A rejected input keeps the existing reference and
editor transaction. G1.7b3g adds the separate attachment editor's input/preview and
Apply/OK checks, plus Extrude up-to-face/shape intake. G1.7b3h adds picked Loft/Pipe
profile, section, main-path and auxiliary-path admission; its [bounded contract](../ARCHITECTURE.md#loftpipe-profile-section-and-path-intake-g17b3h) preserves native operation workflows. G1.7b3i adds shared dress-up edge/face and
transformed-feature Original admission, including whole-edge controls; see its
[bounded contract](../ARCHITECTURE.md#shared-dress-up-and-transformed-feature-intake-g17b3i).
G1.7b3j adds command-start checks before dress-up/transformation selection
normalization or mutation, including Multi-Transform conversion, and prevents a
rejected Pattern Original being treated as a direction; see the
[command boundary](../ARCHITECTURE.md#dress-up-and-transformation-command-admission-g17b3j).
G1.7b3k supplies the same-component [native Boolean ownership prerequisite](../ARCHITECTURE.md#native-boolean-ownership-within-a-component-g17b3k), including History/Edit and persistence. Boolean input guards and cross-component tool handling remain pending; native Boolean tasks have not been redesigned.
Other collectors remain unfinished; see the [intake contract](../ARCHITECTURE.md#native-modeling-intake-eligibility-g17b3e),
[attachment/reference boundary](../ARCHITECTURE.md#attachment-and-shared-task-reference-intake-g17b3f)
and [attachment/Extrude boundary](../ARCHITECTURE.md#python-attachment-and-extrude-faceshape-intake-g17b3g).

### Layers

The December 14 dock approval supersedes the earlier Tasks placement. Open
the [Layers dock](COMPONENT_PANEL.md#design-layers--december-14-2026) from
the Design toolbar and leave Tasks available. Support create, rename, delete,
assignment and choosing the active layer. Double-click a layer to activate
it. Show bold text and a check mark. Provide an eye on each row. Protect
Base from rename and deletion. Origin stays on Base. [R03](EVIDENCE_AND_DECISIONS.md#r03)

Each independent object has one layer. A sketch and a body consuming it are separate units and may use different layers. A body's building operations stay with that body; moving its layer does not move input sketches. Selecting a body-producing operation for assignment resolves its result unit; do not require the user to manage an exposed backend Body container. New independent objects use the active layer; operations on an existing result retain its layer. [R03](EVIDENCE_AND_DECISIONS.md#r03), [current owner direction](EVIDENCE_AND_DECISIONS.md#current)

Hide/show preserves individual visibility choices and must not reveal intermediate results. Deleting a layer moves its members to Base and never deletes geometry. Deleting the active layer activates Base. Save/reopen and Undo/Redo preserve layers, assignments, visibility and active choice. [R03](EVIDENCE_AND_DECISIONS.md#r03)

### Clone

Owner direction, November 25, 2026: provide one **Clone** task for geometric objects
from direct child components, with no single-element/whole-part mode split. The
[component ownership contract](COMPONENT_PANEL.md#clone-from-direct-children--november-25-2026)
owns source depth, history-free parent geometry and child history retention.
This is the current name for the earlier Add Reference Feature prerequisite.
References to that older name elsewhere in this document retain their admission
rules but do not authorize an additional competing promotion workflow.

Proposed task for subsequent review: one geometry collector, selecting eligible
objects through a specific direct-child occurrence, preview in the edited parent's
frame, and the shared Apply/OK/Cancel pattern. No copied child feature tree and no
automatic body union. Subsequent parent features modify/combine the clone. Exact
layout, multi-selection/result grouping and source-update controls are not yet
approved. This documentation records requirements, not implemented Clone behavior.

### Move Components

#### November 25, 2026 — approved Move/Rotate/Align workflow

The owner approved implementation with “implement the move component workflow”.
The reviewed Type/Method layout supersedes the older flat Workflow control.
Native occurrence routing must use the selected active assembly, including
unused and externally owned definitions, rather than treating the file as the root.

The workflow offers **Move Components** beside the Assembly selector and
on child-instance right-click menus. The fixed active assembly and immediate
parent frame are shown above the task inputs. The active root cannot be moved.
Keep active assembly and Edit independent; collecting a child identifies the
movement owner without silently replacing either user choice.

| Type | Method | Inputs |
| --- | --- | --- |
| Move | Distance and vector | Parent X/Y/Z, picked edge/axis, two points or entered direction vector; distance and Reverse. Normalize an entered nonzero vector; its magnitude does not multiply the distance. |
| Move | Point to point | From and To references; preserve orientation. |
| Move | Dynamic drag | Translation arrows/planes, editable/resettable pivot, numeric active-handle distance and optional snapping. |
| Rotate | Axis and angle | Parent/picked/two-point axis, pivot, angle and Reverse. |
| Rotate | Dynamic drag | Rotation rings, editable/resettable pivot, numeric active-handle angle and optional snapping. |
| Align | Axes | Source/target axes, Coincident or Parallel, Reverse target. |
| Align | Coordinate systems | Source/target frames; expandable origin/Z/X reference definitions. |

One Components collector supports tree/view picking, Remove/Delete/Clear and
Keep selection after Apply. One operation accepts siblings with a common parent
occurrence. Moving an assembly instance carries its descendants; moving children
inside a shared parent definition affects every occurrence of that parent.
References are transformed into the immediate parent's frame. The active
assembly supplies the fixed outer frame. Neither root switching nor pivot
editing rewrites geometry or saved placements.

Retain the established Apply/OK/Cancel and one-Undo group movement contract below.
Automatic preview updates after a numeric field is committed, with an explicit
Update preview option. Drag release keeps a pending preview; Escape cancels the
current drag. Invalid, constrained, expression-driven or read-only selections
must explain the blocker and disable Apply/OK; never silently detach constraints
or move only an unexpected subset. Solver-driven movement of partially constrained
components is outside this initial proposal; edit the constraint instead.

The owner approved the proposal directly in chat; companion approval state was not
changed on the owner's behalf. Earlier screenshots remain UI-only proposal evidence.
Current source and native validation are recorded in
[implementation evidence](../evidence/move-components-20261125/README.md), separately
from the [proposal](../evidence/move-components-proposal-20261125/README.md) and
[archive findings](../ARCHIVE_REFERENCE.md#move-components-review--november-25-2026).
The older detailed requirements below remain applicable where consistent with this
approved workflow. Pivot-only relocation uses Move / Dynamic drag; Rotate lets the
user pick/reset a rotation pivot without relocating components.

#### Established requirements and implementation boundary

Scope: this is an operation task, separate from Component Panel implementation.
Its Part Tree right-click entry is a convenient access point. The owner explicitly
clarified that Point to Point and the other movement workflows must not be treated
as panel work or required to finish Group 1. Confirmed workflow requirements below
remain valid for separately scoped operation implementation.

Implementation boundary: the November 25 implementation supplies the complete approved Type/Method workflow. The technical contract, WORK_STATE and linked evidence own native acceptance; the earlier G1.6c3/G1.6c4 entries are historical checkpoints.

This is one task panel for whole linked **component instances**, including descendants. Copy is performed separately through Part Tree Copy/Paste. Use the approved **Type** and **Method** controls above, followed by the Components collector with Remove/Delete and Clear. This supersedes the earlier flat Workflow order. [R03](EVIDENCE_AND_DECISIONS.md#r03)

The first movable instance establishes its immediate parent as the movement owner; accept only siblings under that exact parent occurrence. Preserve the independent active assembly and Edit choices. Listed children carry their descendants implicitly. Several siblings move as one rigid group. A parent definition owns its children's relative placements: moving them changes corresponding children in every instance of that parent. Visible geometry may supply a reference only when eligible under the newer [Part Type rules](COMPONENT_PANEL.md#part-type-and-visibility): raw Reference or Excluded geometry cannot be used; Add Reference Feature must precede use of Reference geometry. [C10/U069](EVIDENCE_AND_DECISIONS.md#c10) Resulting placement stays relative to the parent. Do not introduce global/local mode switches or individual child frames. [R03](EVIDENCE_AND_DECISIONS.md#r03)

Provide **Apply, OK, Cancel**. Preview does not commit geometry or placement. Apply commits one undoable group movement, keeps the task open and resets movement inputs. With Persistent Selection on, retain the component list; off clears it. OK applies pending movement and closes; after Apply it only closes. Cancel discards the pending preview but leaves earlier applied moves available through Undo. A no-op creates no Undo entry. Switching methods discards uncommitted movement inputs while retaining eligible siblings and context. Explain invalid selections inline; do not move an unexpected subset. [R03](EVIDENCE_AND_DECISIONS.md#r03)

| Method | Fields and reference choices | Interaction and reset |
| --- | --- | --- |
| Translate | Parent X/Y/Z or straight visible line/edge/axis; nonnegative Distance; Reverse | One direction and distance, not XYZ displacement fields. Apply clears direction, zeros distance and turns Reverse off. |
| Rotate | Parent axis through its origin, picked located line/axis, or two points; optional pivot; angle magnitude; Reverse | Positive follows the displayed axis/right-hand rule. Rotate both positions and orientations about the common pivot. Apply clears axis/pivot/angle and Reverse. |
| Point to Point | Separate Source and Destination point collectors; vertices, sketch/reference points, origins or well-defined centers | Pure translation; keep orientation. Source may be outside moved set. Coincident points are a no-op. Clear both references on Apply. |
| Align Axes | Source/Target line, reference, circular or cylindrical axes; Make Parallel / Make Coincident; Reverse Target Direction | Default Coincident maps source anchor to closest target-axis point. Parallel preserves source anchor. Use minimal rotation; no arbitrary axial slide or hidden roll. Reset picks and method defaults after Apply. |
| Align Coordinate Systems | Source and Target frames; existing origins/datums, Parent frame, or expandable Origin/Z/X definitions | Align origin and all axes including roll. Reject degenerate, reflected or scaled frames. Show triads, not matrices. Clear frame inputs on Apply. |
| Interactive | Translation arrows and plane handles, rotation rings, Move Components / Edit Pivot, Reset Pivot, numeric active-handle input, optional snapping | Parent-aligned group-center pivot initially. Pivot editing alone changes no geometry or Undo. Drag release leaves pending preview. Escape cancels the current drag before broader selection handling. Apply commits composed movement and resets/recenters the pivot for retained selection. |

References are snapshots for a one-time placement edit, not new joints or associative features. Respect constrained/read-only instances. Preview must remain stable as references on moving objects are picked. Preserve camera interaction and clean up handles and capture on task/mode/document exit. [R03 and adopted prompts 4–9](EVIDENCE_AND_DECISIONS.md#r03)

The owner explicitly allowed extrapolation **within the remaining Move Components workflows**. That permission does not authorize extrapolating other operation dialogs. The detailed adopted prompts are source evidence, not a queue to run again.

### Operation coverage and unconfirmed workflows

Every original toolbar command remains cataloged in [Toolbars and Buttons](TOOLBARS_AND_BUTTONS.md#section-3-combined-button-catalog-by-original-workbench). Unless a confirmed change appears here, its original upstream workflow is retained as the baseline; this does not approve the fork's later custom editor. Task fields not yet defined must remain explicitly unspecified.

The following transferred DOCX material covers New Component, Coordinate System/Plane/Axis/Point, New Sketch/attachment, Extrude, Revolve, Loft, Pipe, Helix, Primitive, Pattern, native dress-ups/transformations and CAM. Do not infer a new custom workflow for placeholders such as New Group or Variable Set. Sketch Freedom and Constraint Repair, Interactive Feature Handles, and Broken Reference Repair were explicitly deferred in the recovered discussion; their appearance in an old roadmap or implementation is not approval. [R03](EVIDENCE_AND_DECISIONS.md#r03)

## Transferred DOCX requirements — Needs owner confirmation

The following source candidates are not instructions to implement. Exact values, added restrictions and implementation-derived details need owner confirmation. D numbers identify the archived DOCX paragraphs; [the coverage record](archive/2026-10-10/docx-coverage.json) accounts for every source block. Confirmed rules above override conflicting candidate wording. Implementation reports remain archival only.

### Shared modeling task sections

**D2668 — Needs owner confirmation:** Combine the specified additive and subtractive Part Design operations into shared feature workflows. Preserve their native parameters and the additional fields specified here. A change in icon, toolbar grouping or task layout must not silently remove a required field or choice.

**D2669 — Needs owner confirmation:** Use the same task pane for creating and editing a feature.

**D2670 — Needs owner confirmation:** Section 1: Main Parameters, expanded by default.

**D2671 — Needs owner confirmation:** Boolean choice: New Body, Add or Subtract. Show the target Body selector for Add and Subtract only; the selected target remains a background result object.

**D2672 — Needs owner confirmation:** Profile selection: Whole Sketch or Selected Curves, with a list of the selected curves.

**D2673 — Needs owner confirmation:** Keep Mode and Type as separate fields: Mode controls sidedness; Type controls the extent or termination.

**D2674 — Needs owner confirmation:** Section 2: Dimensions, expanded by default.

**D2675 — Needs owner confirmation:** Retain the applicable direction selector, sketch-normal default, length and reverse-direction arrow buttons.

**D2676 — Needs owner confirmation:** Retain Offset and the other dimensions native to the selected operation, including taper or angular fields where applicable.

**D2677 — Needs owner confirmation:** Section 3: Advanced/Optional, collapsed by default. Keep applicable native controls available rather than deleting them to simplify the main section.

**D2678 — Needs owner confirmation:** Section 4: Preview, expanded by default.

**D2679 — Needs owner confirmation:** Retain Recompute on Change and the preview choices None, Overlay and Result. Overlay is the default.

**D2680 — Needs owner confirmation:** Overlay colors: blue for New Body, green for Add and red for Subtract. Show the full tool even without a target or Boolean intersection.

**D2681 — Needs owner confirmation:** Keep preview behavior consistent when fields, profile selection, direction or termination change.

### Common actions

**D2684 — Needs owner confirmation:** The common toolbar retains New File, Open, Save, Save As, Undo, Redo, Recompute, Cut, Copy and Paste. New File uses the native New Document icon. Detailed command placement and the complete button descriptions are now in TOOLBARS_AND_BUTTONS.md (the original reference is archived).

### Component creation and storage

**D2686 — Needs owner confirmation:** Use the component definition/instance distinction for structure actions. Do not create both a visible definition and a linked occurrence as two assembly instances when the user requests one.

**D2689 — Needs owner confirmation:** New Component offers domestic storage in the active componentâ€™s defining file, a new external file, or an existing external file. Choose a location for a new file or select the existing file, then enter a unique component name. Creation does not place an instance in the current assembly. A new external file contains the named component beneath its pinned file row, without an extra Part001. Add Component places one linked instance under the active component.

**D2691 — Needs owner confirmation:** Name automatically added parts Part001, Part002, Part003 and so on, using the next available number.

**D2692 — Needs owner confirmation:** Deleting an instance from Part Tree leaves its definition available in Models.

**D2693 — Needs owner confirmation:** Domestic components belong to the current file. External components belong to imported files. Display a domestic name as M3 screw and an external name as M3 screw (Hardware). The qualifier is the source filename; use its path when identical filenames would be ambiguous. Names must be unique within a file, but different files may contain components with the same name.

**D2694 — Needs owner confirmation:** Import Component File adds a collapsible file group to Models without placing a component. Show all components in that file, including unused components, and nested file imports beneath its definitions. Removing the last placed instance retains the imported file in Models. A missing file remains visible with Locate Component File for recovery.

**D2697 — Needs owner confirmation:** Copy to Domestic Components creates a separate definition and copies its domestic subcomponent hierarchy. Existing external child definitions remain shared. Prompt with a checklist of placements in the domestic file to replace; leave all unchecked by default. Cancel keeps the new copy and leaves placements unchanged. Preserve placement positions when replacing. Explain any downstream reference or display override that must be repaired before replacement.

**D2698 — Needs owner confirmation:** Copy to External File creates an independent file definition and retains the original definition and its placements. Do not offer an identity-preserving move between domestic and external storage. Editing a copied definition does not change the original definition. The destination file places the copied component beneath its pinned file row, without creating an extra Part001.

### Coordinate System and Datum Plane

**D2700 — Needs owner confirmation:** Provide a Coordinate System action in the new-file Tasks pane and as a medium Home action.

**D2701 — Needs owner confirmation:** Its dropdown offers Plane, Axis and Point.

**D2703 — Needs owner confirmation:** Make Datum Plane available from the new-file Tasks pane and within New Sketch creation.

**D2704 — Needs owner confirmation:** Section 1: Plane orientation and location. Select geometry is the default; Enter values is the alternative. The shared selection list accepts an origin/user plane, flat face, two coplanar non-collinear body edges or lines (including an origin axis with a line), three non-collinear points, or a line and an off-line point. Planar curves may participate; reject contradictory or non-coplanar geometry. An adjacent [...] menu offers XY, YZ and XZ planes. Show Under-defined, Defined or Invalid with an explanation. Enter values exposes X/Y/Z offsets and x'/y'/z' normal components, normalized on acceptance. Provide Reverse normal direction and a signed Offset distance with its own Reverse button.

**D2705 — Needs owner confirmation:** Section 2: Orientation. Use the same shared selection list for the projected X direction. Accept one body edge, line or origin axis, or two points including curve endpoints. The adjacent [...] menu offers X, Y and Z axes. Show Under-defined, Defined or Invalid. An empty list defaults to the component axis closest to the plane; break ties X, then Y, then Z. Project the chosen direction onto the plane; reject a zero projection. Provide Reverse direction for +X versus -X; derive Y to keep a right-handed frame.

**D2706 — Needs owner confirmation:** Section 3: Origin selection. A single-item selection textbox defaults to the part origin projected onto the plane. Clicking the field activates picking of an origin, point or curve endpoint. Project the selected point onto the plane. Delete clears the reference and restores the default.

**D2707 — Needs owner confirmation:** Section 4: Preview. Preview enables a translucent purple plane overlay; Recompute on update controls automatic updates. Both checkboxes default on. The overlay creates no document object and cannot intercept selections. When automatic updates are off, toggling Preview off/on refreshes it; OK always validates and recomputes the saved plane.

**D2708 — Needs owner confirmation:** A plane created while preparing a sketch becomes an available sketch attachment in the same workflow.

**D2835 — Needs owner confirmation:** Datum-plane create/edit uses the four sections specified above from the standalone Plus Plane action, native Datum Plane command in a component document, and component History editing. Both geometry lists reuse the modeling curve collector with broader reference filters, latest-item highlighting, repeat-click deselection, Remove/Clear and Delete. Plane inputs accept faces, planes, axes, edges, curves and points; orientation accepts edges, axes and points. Retain associative native dependencies, Undo/Redo, save/reopen, public PartDesign plane identity and hidden-helper cleanup. Opening older planes preserves their frame; legacy arbitrary rotations are retained as explicit values with stored origin and X direction. Existing sketch attachment and embedded Create Datum Plane behavior remain available. All task forms inherit Qt and active-theme colors. Prohibit task-level stylesheets that force foreground/background palette colors across child widgets, and copied form palettes that freeze colors. Preserve native dropdown, disabled-text and live theme handling; ribbon colors refresh with palette changes. Keep origin axes and planes small normally; show axes, planes and the origin point at twice normal size during plane and sketch placement editors, then restore prior size and visibility. Use a narrow task panel with vertical scrolling only.

### Other structure actions

**D2710 — Needs owner confirmation:** Keep Axis available from the Coordinate System dropdown. No additional task-field changes have been specified.

**D2712 — Needs owner confirmation:** Keep Point available from the Coordinate System dropdown. No additional task-field changes have been specified.

**D2714 — Needs owner confirmation:** No additional New Group changes are specified.

**D2716 — Needs owner confirmation:** Proposed consolidation: these link actions may be replaced by Add Instance or Add Reference Object. This remains a proposal; replacement behavior has not yet been specified.

**D2718 — Needs owner confirmation:** Proposed consolidation: these link actions may be replaced by Add Instance or Add Reference Object. This remains a proposal; replacement behavior has not yet been specified.

**D2720 — Needs owner confirmation:** Proposed consolidation: these link actions may be replaced by Add Instance or Add Reference Object. This remains a proposal; replacement behavior has not yet been specified.

**D2722 — Needs owner confirmation:** Proposed consolidation: these link actions may be replaced by Add Instance or Add Reference Object. This remains a proposal; replacement behavior has not yet been specified.

**D2724 — Needs owner confirmation:** Proposed consolidation: these link actions may be replaced by Add Instance or Add Reference Object. This remains a proposal; replacement behavior has not yet been specified.

**D2726 — Needs owner confirmation:** Proposed consolidation: these link actions may be replaced by Add Instance or Add Reference Object. This remains a proposal; replacement behavior has not yet been specified.

**D2728 — Needs owner confirmation:** No additional Variable Set changes are specified.

### New Sketch and attachments

**D2732 — Needs owner confirmation:** Open a sketch creation task without requiring a Body or attachment to another object.

**D2733 — Needs owner confirmation:** Show the origin XY, XZ and YZ planes when New Sketch is clicked. Clicking a plane selects and highlights only that plane and updates the task selector. Keep the other planes visible without selecting the whole Origin container. Retain temporary visibility restoration on Cancel and Base layer hiding of individual datums.

**D2734 — Needs owner confirmation:** Choose an origin plane, an existing user-created plane, one planar body face, two coplanar edges of one body, or Independent plane. Independent plane defines the sketch origin X, Y and Z and its orientation with rotation angles or explicit in-plane and normal directions, in component coordinates. Creating a separate datum plane remains available.

**D2735 — Needs owner confirmation:** Retain the plane selector and Offset field. Follow support is enabled by default; turn it off to copy the selected frame once without an attachment. Independent plane has no support. Reject collinear or non-coplanar edge pairs that do not define one flat plane.

**D2736 — Needs owner confirmation:** On OK, close the creation task before opening Sketcher. Do not show the prompt that another task dialog is already open.

**D2737 — Needs owner confirmation:** Retain New Sketch, Attach Sketch and Edit Sketch actions. For a body face, two-edge or user-plane attachment, save the last valid support plane location and orientation and the sketch origin and axes. Follow valid support movement. If the support is deleted, missing or unavailable because of an upstream error, keep the sketch at exactly its last valid frame and allow editing and downstream modeling. Resume following when the same support is repaired or restored by Undo; never attach to an unrelated replacement with the same name. Preserve the frame and support references through save/reopen.

**D2738 — Needs owner confirmation:** In Sketcher, retain active and reference curves, active and reference dimensions, and geometric constraints.

**D2739 — Needs owner confirmation:** Use Sketch001 for the first sketch in each component, independently of sketches in other components.

### Extrude

**D2741 — Needs owner confirmation:** The following sections capture the specified shared modeling workflows and the fields that must remain available.

**D2743 — Needs owner confirmation:** Combine Classic Pad and Pocket into Extrude, using the Pad icon. Classic Pad opens Add; Classic Pocket opens Subtract.

**D2744 — Needs owner confirmation:** Section 1: Main Parameters.

**D2745 — Needs owner confirmation:** Boolean: New Body, Add or Subtract; target Body selector for Add and Subtract only.

**D2746 — Needs owner confirmation:** Profile choice: Whole Sketch or Selected Curves. List all chosen curves in the task pane and allow a subset of a sketch.

**D2747 — Needs owner confirmation:** Selected curves must belong to the same sketch and form closed, non-self-intersecting boundaries.

**D2748 — Needs owner confirmation:** Require one connected region, with optional holes. Separate disconnected regions are not accepted as one extrusion.

**D2749 — Needs owner confirmation:** Clicking the area between two sets of closed curves in the viewport adds both boundary sets to the selected-curves list.

**D2750 — Needs owner confirmation:** Mode: One Sided, Two Sided and Symmetric. Preserve the familiar one-dimension, two-dimension and symmetric choices.

**D2751 — Needs owner confirmation:** Type: Dimension, To Last, To First, Up to Face/Surface and Up to Shape, with the native termination choices applicable to the operation retained.

**D2752 — Needs owner confirmation:** Section 2: Dimensions.

**D2753 — Needs owner confirmation:** Direction defaults to Sketch Normal; retain direction selection and reverse arrow buttons.

**D2754 — Needs owner confirmation:** Retain Length, the second length for Two Sided mode, Taper Angle and Offset, with the applicable termination reference fields.

**D2755 — Needs owner confirmation:** Section 3: Advanced/Optional. Keep applicable native Extrude settings available.

**D2756 — Needs owner confirmation:** Section 4: Preview.

**D2757 — Needs owner confirmation:** Retain Recompute on Change and None, Overlay and Result; default to Overlay.

**D2758 — Needs owner confirmation:** Show blue New Body, green Add and red Subtract preview volumes.

**D2759 — Needs owner confirmation:** Document window interaction.

**D2760 — Needs owner confirmation:** Show the selected preview and allow the specified handles to change Length and Taper Angle.

**D2761 — Needs owner confirmation:** Keep the background Body attached to its parent Extrude. Do not permit independent pane deletion to leave a visible orphaned solid.

### Revolve

**D2763 — Needs owner confirmation:** Combine Revolve and Groove into a shared additive/subtractive revolve workflow.

**D2764 — Needs owner confirmation:** Use the common task sections, preserving the native axis, angular extent, direction, target and termination fields applicable to the operation.

**D2765 — Needs owner confirmation:** Keep the colored Add/Subtract preview and the applicable native fields when changing the toolbar presentation. Additional angular-field changes are not specified here.

**D2836 — Needs owner confirmation:** Unified Revolve: Plus combines additive Revolution and subtractive Groove in one Tasks workflow for both creation and history editing. Main parameters, Dimensions, Advanced and Preview are collapsible sections. Main parameters, Dimensions and Preview start expanded; Advanced starts collapsed. Main parameters provides New Body, Add or Subtract, a target body shown only for Add or Subtract, a whole-sketch or selected-curves list, One angle / Two angles / Symmetric mode and native applicable extent types.

**D2837 — Needs owner confirmation:** Dimensions retains sketch vertical or horizontal axes and picked local axis references, angle values with synchronized direction arrows, and signed angular offsets from -360 through +360 degrees with an offset-flip arrow. Symmetric disables direction reversal. Entering a nonzero offset selects Offset automatically. Reference starts, first/last or surface termination, axis projection and refinement remain available where applicable. The rotational axis replaces the extrusion-only sketch-normal direction and angle replaces linear length.

**D2838 — Needs owner confirmation:** Preview offers Recompute on change, enabled by default, and None, Overlay or Result; Overlay is the default and uses blue for New Body, green for Add and red for Subtract. Cancel restores visibility and removes preview geometry. Native Revolution and Groove features retain geometry semantics. Type-changing edits preserve the component operation identity and published result references through undo/redo and save/reopen. Expression-driven definitions remain protected from task overwrites and can be edited through their native properties.

### Loft

**D2767 — Needs owner confirmation:** Combine Additive Loft and Subtractive Loft into the shared Loft workflow.

**D2768 — Needs owner confirmation:** Preserve the native section selection and applicable Loft fields, together with the common Boolean, target and preview controls.

**D2839 — Needs owner confirmation:** Unified Loft: Plus combines Additive Loft and Subtractive Loft in one component Tasks workflow for creation and History editing. Main parameters, Dimensions and Preview start expanded; Advanced starts collapsed. Main parameters has New Body, Add or Subtract, a target shown only for Add or Subtract, ordered sections, and Smooth or Ruled interpolation. Sections accept whole profiles, selected closed sketch regions with optional holes, or native end vertices. Retain ordered preselection and empty startup. Provide append, replace, remove, clear and section inspection.

**D2840 — Needs owner confirmation:** Loft Dimensions provides Move up, Move down and Reverse order. Section placements define the span; extrusion lengths, angular extents and offsets do not apply. Advanced retains Closed, Refine and Fuzzy tolerance: zero uses the native default; negative values request automatic tolerance. Preview has Recompute on change enabled and None, Overlay or Result. Default Overlay is blue for New Body, green for Add and red for Subtract. Cancel removes previews and restores visibility. Retain native geometry, associative sections and component result identities through edits, Boolean mode changes, undo/redo and save/reopen. Reject invalid or ineffective Booleans and protect expression-driven definitions from task overwrites.

### Helix

**D2770 — Needs owner confirmation:** Combine Additive Helix and Subtractive Helix into the shared Helix workflow.

**D2771 — Needs owner confirmation:** Preserve the native Helix geometry and dimension fields and the common Boolean, target and preview controls.

**D2845 — Needs owner confirmation:** Unified Helix: Plus combines Additive Helix and Subtractive Helix in one Tasks workflow for creation and History editing, with one Helix ribbon button and no additive/subtractive dropdown. Main parameters, Dimensions and Preview start expanded; Advanced starts collapsed. Main parameters provides New Body, Add or Subtract, an explicit target only for Add or Subtract, whole-profile or selected closed sketch-curve collection, and the four native modes Pitch-Height-Angle, Pitch-Turns-Angle, Height-Turns-Angle and Height-Turns-Growth. Helix has no independent sidedness or extent Type. Retain empty startup, preselection and curve add/remove/clear controls.

**D2846 — Needs owner confirmation:** Helix Dimensions retains sketch vertical (default), horizontal, normal and construction axes, direct component X/Y/Z choices, and picked or typed datum/origin/straight-edge/circular-edge axes. Show the selected mode's pitch, height, turns, cone angle or radial growth fields; derive dependent values when changing modes. Preserve the separate axial reverse arrow and Left handed choice. Suggest pitch and height from the profile uses the native bounds heuristic, also applied to initial preselection. Without a profile, defaults are pitch 10 mm, height 30 mm, 3 turns and zero angle/growth. Height-Turns-Growth supports native flat spirals. Advanced retains Subtraction/Common, Refine, fusion tolerance factor (default 0.1) and Fuzzy tolerance; the fusion factor is not a length. Do not invent extrusion-only length offsets or termination choices.

**D2847 — Needs owner confirmation:** Helix Preview retains Recompute on change enabled and None/Overlay/Result, default Overlay with blue/green/red for New Body/Add/Subtract. Cancel restores visibility. Preserve native geometry, associative references, component operation and published result identities, downstream consumers, undo/redo and save/reopen. Invalid geometry, stale/cyclic inputs and ineffective Booleans cannot be accepted; failed edits roll back and expressions remain protected.

### Primitive

**D2773 — Needs owner confirmation:** Combine additive and subtractive primitives into the shared Primitive workflow.

**D2774 — Needs owner confirmation:** Preserve the selected primitive type and its native dimensions, with the common Boolean, target and preview controls.

**D2848 — Needs owner confirmation:** Unified Primitive: Plus combines Additive and Subtractive Box, Cylinder, Sphere, Cone, Ellipsoid, Torus, Prism and Wedge into one creation and History editing task. Modeling retains one Primitive action and the Primitives dropdown presets a shape in the same task. Classic documents retain native Body tasks. Tab remains disabled because no native Tab feature exists. Main parameters, Dimensions and Preview start expanded; Advanced starts collapsed. Main parameters contains New Body, Add or Subtract, an explicit target only for Add or Subtract, and the shape selector. No sketch profile is required.

**D2849 — Needs owner confirmation:** Primitive Dimensions preserves every native shape property and default, including cylinder/prism X and Y skew, prism sides, angular limits and all ten wedge bounds. Shape switches retain the drafts dimensions during the task. Advanced retains the native attachment modes, ordered references with Add selected, Remove and Clear, reversal, path parameter and offset. Unattached primitives expose component-local XYZ and yaw/pitch/roll; attached primitives expose their offset. Defaults are Box, unattached, zero placement, Refine enabled and fuzzy tolerance zero. Subtract retains Subtraction or Common. Native attachment and dimension properties remain associative and editable.

**D2850 — Needs owner confirmation:** Primitive Preview uses Recompute on change enabled and None, Overlay or Result, default Overlay, with blue/green/red for New Body/Add/Subtract. Cancel restores display state. Shape or mode changes preserve operation and published-result identity, downstream consumers and History order. Native geometry, attachments, undo/redo and save/reopen remain intact; invalid solids, ineffective Booleans, stale/cyclic inputs and expressions are guarded.

### Dress-ups and transformations

**D2776 — Superseded placement:** The October 6 owner outline places Delete Face/Defeaturing in Other. The older DOCX Dress-Up placement is superseded; see [Modeling tab](TOOLBARS_AND_BUTTONS.md#confirmed-design-modeling-tab).

**D2778 — Needs owner confirmation:** Keep Part Design transformation operations in the Modeling Transformation group.

**D2779 — Needs owner confirmation:** Pattern editing must show individual instance suppression controls immediately on opening. Suppress or restore a selected copy without losing direction, reference collectors or the shared Linear/Circular settings; accepting with live preview disabled must still apply the final parameters. MultiTransform supports Circular, Path and Point Pattern entries and opens the matching native parameter editor. Preserve the Plus unified Pattern entry and its existing ribbon groups.

### Inherited workbench workflows

**D2781 — Needs owner confirmation:** No additional feature workflow changes are specified for this workbench in this outline.

**D2783 — Needs owner confirmation:** No additional feature workflow changes are specified for this workbench in this outline.

**D2785 — Needs owner confirmation:** No additional feature workflow changes are specified for this workbench in this outline.

**D2787 — Needs owner confirmation:** No additional feature workflow changes are specified for this workbench in this outline.

**D2789 — Needs owner confirmation:** No additional feature workflow changes are specified for this workbench in this outline.

**D2791 — Needs owner confirmation:** Preserve the existing CAM workflows while applying the inherited controls and behavior below.

**D2792 — Needs owner confirmation:** CAM operations and dress-ups use the selected work plane origin and orientation consistently in preview, inspection and post-processing. Avoid Faces keeps the selected regions protected with the corrected Safe STL clearance. Missing or invalid inputs must clear the generated toolpath and report the failure, including failed holding-tag generation and probe-map points outside the valid area. The CAM Job preferences include the Sanity report output-file setting; Mill Facing offers Circular clearing, and Simple Copy opens its native task.

### Idle actions after New File

**D2799 — Superseded November 22, 2026:** The approved Design idle actions above are New Sketch, Datum Plane, Datum Line and Datum Point.

### Pipe

**D2842 — Needs owner confirmation:** Unified Pipe: Plus combines Additive Pipe and Subtractive Pipe in one component Tasks workflow for creation and History editing, with one Pipe button after Loft in Modeling. Main parameters, Dimensions and Preview start expanded; Advanced starts collapsed. Main parameters provides New Body, Add or Subtract, a target only for Add or Subtract, ordered whole-profile or selected closed sketch-curve sections, append/replace/remove/clear, Constant or Multisection mode, and Transformed/Right corner/Round corner transition type. Constant retains additional sections for later Multisection use. Allow empty startup and ordered profile/path/section preselection.

**D2843 — Needs owner confirmation:** Pipe Dimensions collects the sweep path as a whole curve object or selected edges from one local object, with pick/remove/clear controls and section reordering. Path geometry and section placements define length and direction; extrusion lengths and offsets do not apply. Advanced retains Standard/Fixed/Frenet/Auxiliary/Binormal orientation, a separate auxiliary-path collector, curvilinear equivalence, binormal XYZ, native Subtraction/Common, Refine and Fuzzy tolerance. Preserve inactive options and stored tangent flags; native tangent expansion and Linear/S-shape/Interpolation scaling laws are not implemented. The inherited Pipe engine requires closed sections and cannot accept point-ended sections; report this clearly. Preserve native orientation and corner semantics.

**D2844 — Needs owner confirmation:** Pipe Preview retains Recompute on change enabled, None/Overlay/Result, and default Overlay colors blue/green/red for New Body/Add/Subtract. Cancel restores visibility. Preserve native associative profile/path links, component operation and result identities, downstream references, undo/redo and save/reopen through edits and Boolean type changes. Reject invalid, stale or cyclic inputs and ineffective Booleans atomically; protect expressions.

### Shared selection, preview, deletion and compact layout

**D2853 — Needs owner confirmation:** Deleting an Extrude must preserve its source sketch, remove unused internal profile helpers and make the sketch available again when no other operation consumes it. Both edge and region selection must support creating another Extrude. Delete, Undo and Redo retain geometry and visibility consistently; shared inputs remain protected.

**D2854 — Needs owner confirmation:** Compact Tasks panels: component Extrude, Revolve, Loft, Pipe, Helix, Primitive and Sketch/Datum Plane forms must remain usable in a narrow panel. Use vertical scrolling when the controls exceed the available height; do not require horizontal scrolling. Labels wrap above fields when space is limited. Long object names and attachment descriptions must not force the panel wider; dropdowns and curve lists retain full text in tooltips. Arrange vector components vertically, group collection buttons in short rows, and retain usable reference entry fields with Pick/Clear below them. Preserve all field values, native units, section defaults and create/edit/preview behavior.

**D2855 — Needs owner confirmation:** Narrow-panel acceptance covers a 360 logical-pixel Tasks dock with all applicable sections expanded, two-sided Extrude and custom direction, Primitive Wedge dimensions and attachment, and Sketch axis directions. Every displayed field must remain horizontally within the viewport and reachable by vertical scrolling. Retain the native task scroller and OK/Cancel controls.

**D2859 — Needs owner confirmation:** Component operation entry: starting Extrude or another component operation automatically displays the active component's History tab as its creation task opens. This applies to the shared Sketch, Extrude, Revolve, Loft, Pipe, Helix and Primitive workflows, including entry from Models or Part Tree. If the Components panel is hidden, reveal it. Preserve profile preselection, the active component and occurrence context, and return to the original component view on OK or Cancel. History editing continues to use the same task.

**D2860 — Needs owner confirmation:** Curve-list interaction: in every shared component modeling curve collector, highlight and scroll to the most recently picked curve in the task list. Picking a collected curve again removes it and leaves no row highlighted. Give the curve list keyboard focus after a viewport pick so Delete removes its highlighted entries immediately; Delete with no highlighted entries does nothing and never deletes the source sketch. Apply the same behavior to Extrude, Revolve, Helix, Loft and Pipe profile curves and Pipe sweep/auxiliary path edges. Remove the redundant Add selected curves, Add selected and Use selected capture buttons; retain automatic collection, preselection, Remove, Clear, Use all/Use whole and the explicit Pipe path-role picker. Region picking continues to collect the complete boundary and highlights its last collected entry. Keep persistent viewport emphasis for the remaining collected curves, preview validation and OK/Cancel restoration.

**D2862 — Needs owner confirmation:** Modeling preview types: Extrude, Revolve, Loft, Pipe, Helix and Primitive use a dropdown with None, Overlay (default) and Result. Automatic updates remain enabled by default. Once the required closed profile and other geometric inputs are complete, Overlay shows the full native tool in blue for New Body, green for Add or red for Subtract. Add/Subtract overlays do not require a target or Boolean intersection and are not clipped to the target: a 5-inch subtract extrusion remains 5 inches long through a 1-inch body. Reference-defined extents still require their geometric references. Result shows the evaluated final geometry in normal body appearance without operation colors; it requires valid targets and a valid result. None removes the preview. Switching types, failed previews and Cancel restore prior visibility and transparency; collected curves retain their task highlights. OK continues to validate the actual operation and preserve native geometry, undo and persistence.

### Layers details

**D2872 — Needs owner confirmation:** Design Layers: Each document has permanent Base and exactly one active layer, initially Base. Base cannot be renamed or deleted. Origin and origin features always belong to Base. New independent model objects take the active layer; missing or foreign assignments in an existing document migrate to Base. Layer IDs, labels, visibility, active choice and assignments are native saved properties, with undo/redo. Layer metadata has NoRecompute semantics and introduces no document dependency links.

**D2873 — Needs owner confirmation:** Design Layers: A sketch is indivisible and remains independent of every body that consumes it, including a sketch nested in a native Body. A Body and its building operations share a layer. Native Body membership and explicit Plus Producer/ConsumedResults relationships define the body unit; arbitrary dependency recursion is forbidden. Selecting several operations of one body resolves to one assignment owner. Sketch selection moves only that sketch. New operations inherit their existing body's layer. Same-document occurrences resolve the shared definition's model objects; external definitions are edited in their owning document, not implicitly reparented.

**D2875 — Needs owner confirmation:** Design Layers: The task panel creates, renames, deletes, assigns and activates layers. Double-click a layer to activate it; active text is bold with a check. An eye control toggles each row's visibility. Layer hiding gates scene geometry without changing individual Visibility properties or taking snapshots. Hidden intermediate results remain hidden, individual changes while hidden are respected, and independently layered sketches remain traversable in the Body's native Group display. Native container Visibility and native Through/Tip display choices continue to govern their own scene traversal. Delete moves assignments to Base, never deletes geometry, and activates Base when the deleted layer was active. Changes are individually undoable from the task panel.

### Movement details and historical constraints

**D2881 — Needs owner confirmation:** Move Components: Move Components opens one Tasks panel from Design Assembly or the Part Tree instance context menu. It moves whole linked component instances and their descendants. Models, permanent master/root contexts and geometry subelements are not movable instances. Copy remains a separate Part Tree operation. The first field is Workflow, ordered Translate, Rotate, Point to Point, Align Axes, Align Coordinate Systems, Interactive.

The permanent-master wording is superseded by C09’s pinned file container and ordinary Part001.

**D2882 — Needs owner confirmation:** Move Components: The next control is the Components list, using the existing add-selection, Remove/Delete and Clear collector conventions. The first valid batch establishes the immediate parent definition and its exact displayed occurrence path as the active editing context. Only direct siblings under that same displayed parent are accepted; mixed batches are rejected in full with inline explanation. Descendants are implicit and receive no second placement change. Clearing the list retains the parent context. Ordinary component clicks outside the task do not activate parents. External parent definitions must be opened in their owning file.

**D2883 — Needs owner confirmation:** Move Components: A parent definition owns its children's relative LinkPlacement values. Moving children changes them in every occurrence of that parent, including its standalone component tab. Preserve the selected parent occurrence path for reference conversion; do not create a display-path placement override, reparent links, copy definitions or change source shapes/history. The task displays this shared-parent consequence. Driven, read-only, grounded and relationship-owned instances are refused, including native assembly joint references that traverse a root plus a deep subpath.

**D2884 — Needs owner confirmation:** Move Components: Translate uses one normalized direction, one nonnegative unit-aware Distance and a Reverse toggle, initially direction unset, zero length and Reverse off. Directions are Parent X, Parent Y, Parent Z or a picked straight edge, line/reference axis from visible geometry. Picked occurrence/world vectors transform by the inverse parent rotation only; parent translation does not affect a direction. Reject curved, undefined, zero or ambiguous bare shared references. Snapshot the direction without adding associative dependencies. All selected siblings receive the same parent-frame rigid transform. Reverse changes sign while retaining Distance.

**D2885 — Needs owner confirmation:** Move Components: Teal, non-pickable geometry previews intended placements without writing document properties or creating document objects/undo records. Show the effects in every displayed occurrence of the shared parent, using each occurrence's native frame. Apply commits all siblings in one transaction and keeps the panel open. It resets Direction, Distance and Reverse; Persistent Selection on retains the list/highlights, off clears both. No-op Apply creates no undo record. OK applies a valid nonzero pending move and closes; after Apply it simply closes. Cancel discards only the pending preview, retaining earlier Apply transactions for Undo. Switching workflows discards uncommitted parameters/preview while retaining siblings and parent context.

**D2886 — Needs owner confirmation:** Move Components: Errors remain inline in the task. A changed parent or selected placement invalidates the pending preview and requires Reset movement inputs; stale placements are never silently applied. Selection changes and removals reset movement inputs. Close the task and release observers/preview on document or component-view exit; deleted instances leave the list, and deletion of the parent context closes the task.

**D2887 — Needs owner confirmation:** Move Components: Rotate uses Parent X/Y/Z through the parent origin, a picked straight line with its location and direction, or two distinct points. An optional picked pivot relocates a parallel axis. Vertex, native sketch/reference point, origin and analytic circle center picks retain their displayed occurrence transforms. Angle is a finite magnitude from 0 to 360 degrees; positive follows the right-hand rule and Reverse negates it. Rotate applies one common rigid delta to sibling positions and orientations. The transient preview labels the parent-frame pivot, positive axis and signed angle. Apply clears axis, pivot and angle and turns Reverse off.

**D2888 — Needs owner confirmation:** Move Components: Point to Point snapshots a Source and Destination vertex, sketch/reference point, origin or analytic circle center from any visible displayed occurrence. The Source need not belong to the moved group. Convert both to the active parent frame and translate every sibling by Destination minus Source, preserving orientations, group spacing and descendants. Show labeled points and distance with transient markers/vector; no joints, constraints or lasting references are created. Coincident points create no undo entry. Missing, invalid or deleted references prevent Apply. Apply clears both point inputs; selection follows Persistent. Reset/method switch/Cancel remove pending preview.

**D2889 — Needs owner confirmation:** Move Components: Align Axes snapshots Source and Target straight/reference axes, analytic circular axes or cylindrical-face axes through exact displayed occurrences. Default Make Coincident uses minimal-angle rotation and maps the Source anchor to its closest point on the Target axis; Make Parallel rotates about and retains the Source anchor. Reverse Target Direction explicitly negates Target. Opposite directions use Source cross the least-aligned parent X/Y/Z basis, with X winning ties, for a stable 180-degree rotation. Show resolved Source/Target direction arrows and transformed Source; all siblings receive one rigid parent-frame delta. Apply clears picks and restores Coincident/Reverse-off defaults. No joints, associations or arbitrary axial slide.

**D2890 — Needs owner confirmation:** Move Components: Align Coordinate Systems maps a complete Source rigid frame to a complete Target frame, including origin and roll, with one Target times inverse Source delta shared by siblings. Pick existing native component origins/datums, explicitly choose Parent, or expand Origin/Z/X definitions. Normalize Z, project X perpendicular to Z and derive right-handed Y. Reject zero/parallel directions and scaled, sheared, reflected or nonfinite frames. Show Source/Target triads and origins, without exposing matrices. Picks snapshot displayed occurrences against unchanged geometry; Apply clears definitions and references, and Cancel removes only pending preview.

### Legacy conversion interactions

**D2899 — Needs owner confirmation:** When a legacy file opens, Models lists its part definitions and Part Tree shows linked instances beneath the pinned file row. Repeated instances reference the same model. Review legacy conversion explains incomplete mappings, missing instances and any geometry-only recovery. Label recovered outputs as recovered geometry and explain that their parametric history has not been converted. Missing instances remain visible for repair. Save converted external parts as new .cadprt files before the parent, leaving legacy originals untouched. For supported simple Sketch and Pad histories, History lists the sketch, Pad operation and original Body result in that order, preserving their labels. Double-click the sketch to edit its constraints or Pad to open the Extrude task. Repeated instances update from the shared model. Review legacy conversion identifies histories that remain native and editable. Retained expressions use the property editor; operation and target changes reject downstream self-references and preserve the original feature identity. Legacy datum planes, axes, points and coordinate systems retain their labels and native attachment settings. Body-owned datums appear as hidden links in component History. Double-click opens the original attachment editor; Cancel preserves supports and offsets. Retained planes are available to New Sketch and follow their native offsets and frame changes. Missing or invalid datum sources show Needs repair. Origins and their planes keep their existing names and permanent controls. Retained Body-owned sketches appear as hidden links before their Body in History. Double-click edits the original sketch and its existing constraints; all consumers and repeated instances use that same sketch. Existing attachments, external references and expression-driven dimensions remain editable in their native controls. Missing or invalid sketch sources show Needs repair; repair the original input before using it.

Backend Body rows described in this historical conversion passage are superseded by the owner’s current background-Body requirement; the remaining conversion UI details still need confirmation.

**D2900 — Needs owner confirmation:** Supported legacy Pad and Pocket chains appear in History as independent sketches and Extrude operations with explicit target bodies, ending in the original Body result. Double-click a converted Pocket opens the shared Extrude task with Subtract, its existing target and the correct direction selected. Accept updates the operation; Cancel leaves its saved parameters and target unchanged. Existing expression-driven parameters remain available in the property editor. Converted Pad/Pocket modes and targets can be edited while keeping the original feature. Standalone native Part Extrusion retains New Body; create a separate operation to change its operation kind. Retained native Pad/Pocket histories appear as hidden History links; double-click opens the original native editor with its attachments and extent references intact. Missing or invalid retained operation sources show Needs repair. Supported independent Part Extrusions also open in the shared task; custom direction, taper and sheet or curve outputs retain their native controls.

Backend Body rows described in this historical conversion passage are superseded by the owner’s current background-Body requirement; the remaining conversion UI details still need confirmation.

**D2901 — Needs owner confirmation:** Supported legacy Revolution and Groove histories show their original sketches, Revolve operations, target bodies and final Body in History. Double-click opens the shared Revolve task with saved axes, angles, direction and signed start offset. Accept updates the operation; Cancel preserves saved settings. Preview follows rotated sketches and construction axes. Converted features retain their native Revolution or Groove type; create a separate operation to switch additive/subtractive type. Formulas remain editable in properties. Attached or reference-dependent histories and standalone Part Revolution retain their native editors and signed-axis controls. Missing or invalid retained sources show Needs repair. Review legacy conversion distinguishes mapped operations from retained native histories. Undo/Redo restores conversion and edits without stale component views.

Backend Body rows described in this historical conversion passage are superseded by the owner’s current background-Body requirement; the remaining conversion UI details still need confirmation.

**D2902 — Needs owner confirmation:** Supported legacy Lofts show their original section sketches before Loft operations, explicit target bodies and the final Body in History. Double-click opens the shared Loft task with sections in their saved order and existing Smooth/Ruled, Closed, Refine and tolerance settings. Preview section reorder or replacement before Accept; Cancel preserves saved sections and targets. Converted Loft modes and targets can change while keeping the original Loft. Vertex end sections retain their picks. Formula-driven settings use properties. Attached histories, native Common operations and legacy sketch-edge references that mean the whole sketch retain the original native editor. Standalone Part Loft retains its native degree, linearization and solid/sheet controls. Missing or invalid retained sources show Needs repair. Undo/Redo restores conversion and edits; repeated instances update from the shared model.

Backend Body rows described in this historical conversion passage are superseded by the owner’s current background-Body requirement; the remaining conversion UI details still need confirmation.

**D2903 — Needs owner confirmation:** Supported legacy Pipes show their original profile sections and path sketches before Pipe operations, explicit target bodies and the final Body in History. Double-click opens the shared Pipe task with saved section order, path and auxiliary edge picks, orientation, corner transition and Constant/Multisection settings. Preview changes before Accept; Cancel preserves saved references and targets. Converted Pipe modes and targets can change while keeping the original feature. Formula-driven settings use properties. Attached or unsupported histories, native Common operations and whole-sketch edge references retain the original native editor. Standalone Part Sweep retains its native solid/sheet, Frenet and linearization controls. Missing or invalid retained sources show Needs repair; unavailable selected path edges give a repair message. Review legacy conversion identifies stale outputs requiring recompute. Undo/Redo restores conversion and edits; repeated instances update from their shared model.

Backend Body rows described in this historical conversion passage are superseded by the owner’s current background-Body requirement; the remaining conversion UI details still need confirmation.

**D2904 — Needs owner confirmation:** Supported legacy Helix histories show original profiles before Helix operations, explicit targets and the final Body in History. Double-click opens the shared Helix task with saved parameter mode, pitch, height, turns, cone angle or growth, axis, handedness and direction. Preview changes before Accept; Cancel preserves saved settings and references. Converted modes and targets retain the original Helix feature. Formula-driven parameters remain editable in properties. Attached or unsupported axes and histories retain their native editors and available geometry. Standalone Part Helix retains its native curve controls. Review legacy conversion identifies unverified output requiring recompute; missing retained sources show Needs repair. Undo/Redo restores conversion and edits; repeated instances update from the shared model.

Backend Body rows described in this historical conversion passage are superseded by the owner’s current background-Body requirement; the remaining conversion UI details still need confirmation.

**D2905 — Needs owner confirmation:** Supported legacy Box, Cylinder, Sphere, Cone, Ellipsoid, Torus, Prism and Wedge histories show Primitive operations with explicit targets and the final Body in History. Double-click opens the shared Primitive task with the saved shape, native dimensions and placement. Preview changes before Accept; Cancel preserves saved settings. Converted Add/Subtract/New Body modes and targets retain the original primitive; create a separate operation to change its shape type. Formula-driven dimensions use properties. Attached or unsupported histories retain the original native editor. Standalone Part primitives retain their native controls. Review legacy conversion identifies stale or unavailable output; missing retained sources show Needs repair. Undo/Redo restores conversion and edits; shared instances update together.

Backend Body rows described in this historical conversion passage are superseded by the owner’s current background-Body requirement; the remaining conversion UI details still need confirmation.

**D2906 — Needs owner confirmation:** Legacy Fillet, Chamfer, Draft and Thickness operations appear in component History while retaining their native Body and selected faces or edges. Double-click opens the original native editor with saved settings. Standalone Part dress-ups retain their original controls and outputs. Missing or invalid retained sources show Needs repair; Review legacy conversion identifies unverified output requiring recompute.

Backend Body rows described in this historical conversion passage are superseded by the owner’s current background-Body requirement; the remaining conversion UI details still need confirmation.

**D2907 — Needs owner confirmation:** Legacy patterns and transformations appear in History with referenced inputs before consumers, retaining authored order where compatible. Double-click opens the native editor with saved originals, direction or axis references and transformation settings. MultiTransform preserves its ordered transformations; combined Pattern retains both Linear and Circular settings and suppressed copies. Boolean History opens the original native editor with its saved operation, target and tool Bodies. Native owners and geometry remain retained; these operations are not presented as newly flattened shared operations. Undo/Redo restores conversion and edits; saved files preserve the original model shared by repeated instances.

Backend Body rows described in this historical conversion passage are superseded by the owner’s current background-Body requirement; the remaining conversion UI details still need confirmation.


### File Open and legacy conversion

**D2908 — Needs owner confirmation:** Open legacy FCStd files through File > Open. Models contains definitions, Part Tree contains linked instances, and History shows inputs, operations and finished results. Mapped operations use the shared task; retained operations open their original native editor. Save converted content to a new cadprt file, saving external definitions before their parent. Legacy originals remain protected. Missing definitions remain visible; right-click and choose Locate Component File to repair them before saving. Review legacy conversion identifies retained native histories, unverified caches and explicit dumb geometry recovery. Geometry-only recovery preserves available output while reporting loss of parametric component editing. Repeated instances share model edits; instance placements remain independent. Conversion and geometry-only recovery both add the pinned file row, with its global Origin, above the converted domestic component. Recovered outputs belong to that component; the file has no modeling geometry. The file row is excluded from Models. One Undo reverses the entire conversion, including the file container, and Redo restores it. No additional Part001 is created.

Any exposed backend Body rows in historical conversion descriptions are superseded by the current background-Body requirement.

## Older Markdown-only workflows — Needs owner confirmation

The [separate implemented-change inventory](UNVERIFIED_IMPLEMENTED_CHANGES.md) lists these workflows individually with source evidence and review scope. It does not promote their archived details to approved requirements.

The former [UI specification](archive/2026-10-10/UI_UX_SPEC.md) retains detailed custom dialogs for Trim Body, Isocline, CAM/STL machining and holding tabs, named parameters, command search, temporary display, export, sketch support, dependency inspection, measurement, occurrence appearance, interference, sketch repair, Mirror, section planes, feature organization, Make Unique, drawing setup, document updates, mesh preparation, reusable sketches, BOM, Shape Builder, source replacement, face deviation, Select Other, thickening, CAM templates/simulation, exploded views, intersection curves, freedom guidance, dimension repair, joints, ordered Loft sections, CAM model review, state columns, Sweep, project packaging, Hole, selection filters, fillet/chamfer recovery, Trim gestures, Shell and face extension. These are preserved **only as archived candidates**; no accessible original owner message confirms their detailed custom UI. Native upstream workflows remain the baseline unless a confirmed owner requirement above changes them.

The removed [component-contract UI passages](archive/2026-10-10/superseded-passages/ai-instructions/architecture/COMPONENT_DOCUMENT_CONTRACT.md) similarly preserve proposed instance grouping, deletion/reparenting, context menus, Add Reference Object, missing-file repair and dumb conversion details. Use them to ask targeted confirmation questions, never to infer approval from implementation.

## Classic and Plus workflow presentations

Task panel (workflow) has its own Classic/Plus selector, independent of toolbars
and model/components presentation. Plus starts as a copy of the Classic workflows;
new Plus workflows are developed later. Both presentations use the same updated
component structure and operation services. Switching presentation does not cancel
or duplicate an active task. Pad/Pocket are additive/subtractive adapters to the
shared extrusion operation. Do not fork a legacy backend when building a Classic
adapter; investigate incompatibilities as they arise.

See [the October 11 owner decision](EVIDENCE_AND_DECISIONS.md#independent-classic-and-plus-ui-sections---october-11-2026) and [mode defaults](DEFAULT_SETTINGS.md#independent-ui-modes).

### Sketch dimensional constraint Enter - November 23, 2026

Approved and installed: after a valid numerical dimension, main or keypad Enter
commits once and closes the native dimension dialog, for creating and editing.
Native units/expressions, validation, Cancel/Escape, name/reference controls and
other task-panel numeric behavior are preserved. Invalid or incomplete text
stays focused with the dialog open. See the [approved preview](../evidence/dimension-enter-preview-20261123/README.md)
and [native implementation checks](../evidence/dimension-enter-20261123/README.md).

### Feature input click and Shift-click - November 23, 2026

Approved and installed: click to add/select and Shift-click to remove/deselect in feature
collectors: repeated plain clicks retain existing entries, Shift-click
on an absent entry does nothing, and curve-chain selection carries the gesture
through expansion. Apply across profile/edge/face/section/reference collectors;
preserve validation, History ordering, single-input replacement and existing list
controls. See the [approved native-list preview](../evidence/feature-pick-preview-20261123/README.md)
and [implementation acceptance](../evidence/feature-pick-20261123/README.md).

### Approved single Pattern item in Elements — November 24, 2026

November 29 clarification, preview `227bc285975a` approved in chat: Delete on the
Elements Pattern row removes all generated curves, spacing helpers and the pattern
relationship, retaining original inputs. The Constraints list must also contain
one Pattern entry for linked and free-copy recipes, including recipes with no
solver constraints. Selecting the viewport Pattern icon selects its relationship.
Deleting that icon or the Constraints entry releases the generated curves in place,
removes pattern relationships and spacing helpers, and replaces the condensed
Elements row with individual curves. Original input constraints remain intact.
Both routes support native Undo/Redo and save/reopen. Double-click continues to
open the existing populated Pattern editor. Native dependency guards still protect
curves used by another pattern or an explicitly referenced downstream feature.

Owner instructed: “also finish making the pattern show as a single item in the
elements list instead of listing all the curves”, authorizing completion of the
previously presented Elements preview. Show one non-expandable Pattern row with
the existing Pattern icon and counts for generated curves and spacing helpers.
Original inputs and unrelated geometry retain normal rows. Select the operation's
members together; retain individual viewport picking. Double-click or keyboard
activation opens the existing populated Pattern task with its approved completion
and Cancel behavior. Group visibility respects Hide spacing chain. Filters inspect
member types while retaining at most one row. Delete removes generated members and
their relationships, keeps originals, and supports Undo. Preserve equations, native
geometry identities and save/reopen. Free copies also retain their operation identity.
Use saved membership; never guess unrelated legacy curves into a group.
See [implementation and validation](../evidence/pattern-elements-20261124/README.md).

### Approved existing Sketch Pattern editor — November 24, 2026

Owner requested double-clicking either the Pattern icon in the sketch or its
constraint-list entry to reopen the populated Sketch Pattern task, then approved
the concrete workflow with “Approve and implement”. This replaces the pitch-only
popup described below. The dedicated panel restores original geometry, counts,
spacing modes/values, direction references, reverse and one/two/symmetric extents,
linear/circular and angular/radial modes, explicit units and spacing-chain choices.
The current pattern previews its replacement while pending edits leave the saved
model unchanged. Done on the left updates and closes; Apply on the right updates
and clears for another pattern; Cancel/Escape discards the pending edits.
Preserve the single nonexpandable group entry/icon, native constraints, surviving
geometry identities, Undo/Redo and save/reopen. Dependency conflicts retain the
inputs and explain what prevents the edit. Older grouped patterns may recover an
equivalent current layout where the spacing topology is unambiguous; unavailable
historical authoring choices must not be invented.
See [approval, native captures and implementation](../evidence/pattern-edit-20261124/README.md).

### Approved Pattern constraint presentation — November 24, 2026

Owner approved the concrete single-icon/list presentation in chat: “Approve this
presentation”. Each newly created sketch pattern represents all its generated
constraints with one Pattern icon in the viewer and one Pattern row in the constraint
list. There are no expandable children. Source constraints remain separate. The group
is selectable; deleting it removes its relationships while retaining geometry, and
Undo restores them. The later approved existing-pattern editor above supersedes the
initial pitch-only double-click popup and retains explicit units. Hide spacing chain hides the
helper geometry and every associated constraint graphic, including the Pattern icon;
the list entry remains available. Showing it restores one icon. Existing legacy
patterns retain their independent constraints rather than guessing membership.
See [approved screenshots and actual implementation evidence](../evidence/pattern-group-20261124/README.md).

### Approved and installed pattern/task corrections — November 24, 2026

Owner requests fields that fit narrow docks, previews for each ready direction
before all selected directions are complete, and visible preview spacing lines/arcs
unless Hide spacing chain is checked. Copied geometric sizes use Equal relationships
to the original instead of individual driving measurements. Keep source size drivers
and independent spacing drivers. For task completion Done/Apply pairs: Done is left
and applies then closes; Apply is right and applies then clears selections/references
for another operation, retaining settings. Cancel/Escape does not apply pending input.
See [the concrete workflow, simulations and implementation scope](../evidence/pattern-corrections-preview-20261124/README.md).
The owner approved the simulation with “Approved. Implement”. Functional changes are
installed in Pattern and Mirror, the audited completion pairs. Empty Done closes;
invalid or failed Done retains input. Geometry/reference selections clear after Apply,
while numeric and mode settings remain. Preview helpers never mutate the document.
Projected X/Y distances become Equal lengths only when a driving Horizontal/Vertical
constraint makes them actual lengths; otherwise endpoint spacing preserves source freedom.
See [native screenshots and final acceptance](../evidence/pattern-corrections-20261124/README.md).

### Approved spacing chains and quantity units — November 24, 2026

Owner follow-up replaces repeated pattern coordinate dimensions with connected,
equal spacing lines and confirms one driving length per independent pitch. Angular
spacing uses connected arcs; radial spacing uses connected lines. A Hide spacing
chain checkbox must hide helpers without disabling constraints or deleting geometry.
Keep independent positive/negative extents, symmetry and the existing pattern workflow.

All task dimension/value fields must support six-decimal numeric entry independently
of leader rounding, and accept/retain compatible explicitly entered units through
editing and save/reopen. Example: `1.29999 mm` displays `1.30 mm` but edits at its
full value; `0.100 in` remains `0.100 in` on the leader and in the editor even in
a millimeter document. General preferences need secondary units and their display
decimal count. Counts remain integers; preserve expressions and physical values.

[The new preference/field/chain previews and detailed contract](../evidence/spacing-units-preview-20261124/README.md)
were approved with “Approved. Implement”. The implemented persistence and native
acceptance are recorded in [spacing and units evidence](../evidence/spacing-units-20261124/README.md).

### Sketch Pattern task - approved November 24, 2026

Owner requests a dedicated geometry-first task replacing Move / Array Transform,
following Mirror's Apply/Done and task-section isolation. Linear supports one/two
directions, each with One dimension, Two dimensions (independent forward/backward
spacing and counts), or Symmetric. Circular uses the same extent options for
Angular, Radial, or Angular + radial directions. Counts include the original;
angular extents offer angular pitch or total angle. A compact click-add/Shift-remove
collector, reference pickers, reverse and optional dimensions are required.
Owner follow-up: **Create dimensions is selected by default**, creating relative
dimensions and constraints. Users can clear it to create copies without those dimensions.

The owner approved the [concrete workflow and screenshots](../evidence/sketch-pattern-preview-20261124/README.md)
in chat: "approved. implement". Each side of Two dimensions counts the original,
so its total is forward + backward - 1. Symmetric uses an odd total count around
the original; total distance/angle spans both sides. Full-circle total angle uses
360 / instances without duplicating the endpoint. Other overlapping angular
extents are invalid. Combined direction totals multiply.

Apply alone creates native geometry and optional relative dimensions, clears the
geometry list and retains parameters/references. Done, Cancel and Escape discard
pending input and restore the prior sketch sections, keeping earlier applies.
Undo/Redo clears pending input and references. Rotation centers accept points,
circle/arc centers and their radius/diameter dimensions. Radial reference defines
outward, with translation without scaling; reject inward extents reaching center.
Normal sketch axes, coordinate graphics and the separate move-only command remain.

### Compatible symmetry constraints - November 24, 2026

Owner correction: adding symmetry to an already horizontal/vertical rectangle must
not report an error merely because some symmetry equations are redundant. Retain
the rectangle's existing constraints and the symmetry constraint, including fully
constrained compatible cases. Actual contradictions must still fail validation.
Constraint creation, selection, appearance, editing and native Undo remain unchanged;
this is a solver correction within the existing workflow, with no new interface.

### Sketcher symmetric geometry task - November 23, 2026

Approved, including the owner's larger-list revision: Mirror opens its own symmetry
task while a sketch is being edited, with or without preselection. Its large,
scrollable Geometry list has a 360 logical-pixel minimum height and expands with
available space. Click adds once, Shift-click removes; Delete/Remove/Clear are
available without Select/Confirm toggles. A single-line Axis of symmetry field
collects native sketch axes, straight sketch/construction/external lines or a point
center; new valid references replace old ones, Shift-click clears a matching input.
Invalid picks retain valid references and show prominent feedback.

Apply alone creates mirrored geometry and remains open, clearing geometry while
retaining the axis for another set. Adjacent Done closes symmetry without applying
pending inputs. Previously applied sets remain. Native Delete original geometries
and Create symmetry constraints remain mutually exclusive and off by default.
No automatic dimensions are introduced; native copied constraints are preserved.

The dedicated symmetry task hides ordinary Sketch Edit, Constraints, Elements/lines
and advanced solver panels while active, restoring their prior visibility on exit.
Viewport sketch geometry remains selectable. Cancel/Escape discards pending picks
and preview; Exit Sketch retains its existing role. Undo/Redo clears pending
references so stale indices cannot be reused. A reference removed by Delete original
geometries is cleared; surviving internal references are remapped.

See the [approved native-widget preview](../evidence/sketch-symmetry-preview-20261123/README.md).
## Reference image — approved November 27, 2026

Design Tasks > Create Geometry includes Reference image for the active component.
Use one task for creation and History editing. Browse selects an image that is
embedded in the part file. Attachment is deliberately simple: select XY, XZ, YZ,
or an existing created plane in this component and enter a normal distance offset.
Do not introduce the sketch/plane-definition collector here. Free placement offers
component-local XYZ position and rotation instead of a support.

Width and height provide scaling, with aspect lock enabled initially. Two picked
image points and a known distance calibrate the size. Scaling and rotation use one
anchor: nine rectangle presets or a picked image point. Changing the anchor keeps
the image stationary; resizing and rotating keep the selected anchor stationary.
Opening an existing reference or choosing an image faces the image plane and
fits the image in the viewport once. Normal pan and zoom remain available.
Mark the anchor at a fixed screen size. Show its preset name or `Picked point`
and the coordinates measured from the image's lower-left corner.
Attached images rotate within their plane; all rotation fields display two decimal
places and step by 0.01 degrees. Transparency uses a synchronized slider and percent
field. New images and the next image after Apply start at 0% transparency.
Editing restores the saved percentage. At 100% the raster disappears and the
editing controls stay usable. Dragging back restores the image in the same
session, including when zoomed in. Preview is temporary. Done commits and
closes, Apply commits and resets the task for another image, and Cancel
discards unapplied changes. Buttons
are below all fields. Invalid inputs retain fields and use the shared error display.

Each image appears in component History. Double-click and Edit reference image
reopen its populated task. History offers Hide/Show and Delete, with native Undo.
Images follow their attached planes after recompute and reopen. A missing plane
can be replaced in the image task without making the Components panel disappear.

The owner approved **Crop** on December 25, 2026. Its collapsible section shows
four draggable edges in the viewport and Left, Right, Top, and Bottom margins
in source pixels. Each direction must retain
at least one pixel. **Trim transparent margins** fits the edges to the source's
nontransparent pixels. **Reset crop** restores the entire embedded original.
The retained pixels keep their model position and scale, including for rotated
or attached images. The saved plane uses the cropped bounds. Done and Apply
commit the crop in one native Undo step, and Cancel discards the draft.

### Reference image placement — approved December 28, 2026

In Create and Edit, expand Move and rotate. Committed dimensions, coordinates
and angles update the preview. Enter commits the current number and keeps the
task open. Lock aspect ratio starts checked for new images. Unlock it to edit
width, height and their ratio independently. Restore original proportions keeps
the width and uses the embedded source's pixel ratio.

Drag the image interior to translate in its plane. Eight square handles on
the retained rectangle resize around the selected preset or picked anchor.
Unlocked side handles change just one dimension. The circular handle above
the top edge rotates about the same anchor. Esc restores the state before a
drag and leaves the task open. Crop replaces these handles with its own four
edge handles. Point picking takes priority over dragging.

Align two points uses two ordered image picks followed by the corresponding
two target picks. Project model hits onto the current plane. Translate, rotate
and scale uniformly to match both pairs. Keep known-distance calibration
separate. Horizontal and vertical mirrors are independent toggles. Swap the
affected crop margins and keep the embedded original for later edits.

### Linear-dimension entry across workflows — November 28, 2026

Owner requires linear dimensions throughout Plus workflows to accept explicit
inches (for example `0.25 in`), preserving correct physical values in previews,
results and saved files. Apply must validate and commit pending input. Trim Body
now follows the shared quantity-entry behavior, including saved presentation units,
reset and legacy millimeter recipes. Angular fields, direction ratios and counts
retain their existing dimensions. See the
[audit and installed verification](../evidence/workflow-units-20261128/README.md).

### Remember entered dimension units — November 28, 2026

Owner requires editable workflows to reopen each dimension using the entered units.
For example, 0.25 in must reopen as inches, including after saving and reopening the
file. Save presentation metadata alongside native physical values, within the same
Undo transaction. Preserve mixed units per field and Cancel behavior. Legacy files
without metadata keep their prior defaults; do not guess previously entered units.
See [verification and delivery](../evidence/unit-persistence-20261128/README.md).

## Measurement workflow — owner approved November 28, 2026

Measure has Mode, Name, selected objects, Remove/Clear, delta display, compatible
result units and result component, followed by Done / Apply / Cancel. Done saves a
valid pending result and closes; empty Done only closes. Apply saves and clears all
inputs to defaults. Cancel discards the pending result and retains previous Apply
results. Saved measurements retain their chosen units in annotations and on reopen.

Measurements appear in the active component History: one ordinary row, or a
collapsible Measurements group for multiple rows. Grouping is presentation only.
Rows retain native identities and support editing, visibility and guarded deletion.

Editable length and angle fields have a measurement icon and `{}` side by side.
The modeless measurement popup accepts geometry and saved measurement annotations
clicked in the viewer; it does not use a separate saved-measurement browser.
December 2 correction: while the utility is open, viewer and History label picks
populate its Selected objects list before the parent feature can consume them.
Origin XY and offset planes are valid distance references. Repeated clicks retain
one input; Shift-click removes a matching input without adding an absent one.
Remove/Clear continue to work, and closing the utility restores parent picking.
Existing controls, layout, units, coordinate graphics and saved identities remain
unchanged. See [native correction evidence](../evidence/measurement-selection-20261202/README.md).
Choose a compatible scalar result and units, then Use measurement. Copying is
independent; Keep linked explicitly creates a native expression. A newly saved
measurement commits with the parent operation; cancelling that operation leaves no
orphan. Popup selection must not change the parent's selection. Cancel leaves the
field unchanged. The variables popup follows the variable editing workflow below.
Manual entry clears an existing reference. Missing sources, cycles and incompatible
values must block Use.

## Variables and inline sketch dimensions — owner approved November 28, 2026

Home > Variables opens a task for the active component, independently of selection.
The same editor opens from its variable set in History. Its editable grid has two
columns, Variable and Value; Notes below edits the selected variable. Add variable
and Remove are followed by status and Done / Apply / Cancel. Apply commits and
clears editing selection/notes, retaining the saved variable rows. Cancel discards
pending edits and preserves previous Apply results. A referenced variable cannot
be deleted. Values accept explicit units and native expressions.

The full `{}` popup provides editable Variable / Value / Notes columns and can
create, edit and select a compatible variable. Use variable stages its changes
with the parent operation; cancelling the parent leaves no orphan variable. Names
are editable display identities over immutable opaque keys and stable native
VarSet property paths. Renaming preserves dependencies and updates displayed names
in open task/sketch editors, the variable grid, and both editable and read-only
Properties formulas. Reusing or swapping names must preserve the original variable
identities and calculated values. Save/reopen and Undo/Redo preserve those identities.
Pending drafts absorb nonconflicting name-only changes; competing value edits or
conflicting renames remain guarded. Existing native variable properties are adopted without
changing their identity or precise values. Duplicate names, cycles, incompatible
dimensions and stale simultaneous drafts block acceptance.

The sketch dimension dialog has no constraint-name field. Below its value input,
Reference is on the left and fx / measurement / `{}` buttons are on the right.
The "Set value as a variable" disclosure starts collapsed for new/unbound dimensions
and expanded when editing an existing variable, with its saved name and notes.
Expanding it reveals optional Variable name and Notes fields to create or edit a
linked variable in the dimension's transaction. Collapsing it shrinks the dialog
and retains entered fields; it does not cancel variable creation or remove a link.
Existing internal constraint names
and unrelated expressions remain intact. Reference mode offers "Set measured value
as a variable" with a read-only measured value, following the same expansion rules.

Owner direction November 29, 2026: the sketch Constraints list uses the published
variable name followed by `[Variable]`, independently of the existing driving/driven
icon and state. Tooltips explicitly identify a driving or driven (measured) variable.
An ordinary named constraint has no variable marker; unnamed constraints retain the
native `ConstraintN` fallback. Renaming a variable through the list changes its public
variable name, preserving internal constraint/property identities and expression links.
Checkboxes remain visibility controls and never rename a constraint or variable.
With focus in the Constraints list, Delete and the row menu's Delete act on
the highlighted rows only. Additional viewport selections cannot add geometry
to that deletion. A multi-row deletion is one undo step. Pattern and projection
rows retain their relationship-specific deletion behavior.
The owner requested the marker as an addition to the earlier variable-name preview,
then explicitly instructed implementation. Review `9ecc652f14e2` was recaptured with
the marker; this authorizes the Constraints-list portion. Other property/completion
surfaces and the separate Start-tab proposal remain separate pending work.

New measured driving values truncate toward zero to the preference decimal count
in the displayed units. Manually entered additional precision is retained; opening
existing precise dimensions and viewing references do not round their geometry.
Entered units are preserved when editing again.

Owner approval November 29, 2026: the compact variable disclosure and plain sketch
dimension leaders are approved for implementation. Formula-driven leaders use
normal dimension colors and evaluated values without the formula suffix. Preserve
units, display precision, dimension symbols, configured constraint names,
reference parentheses, inactive colors and selection/preselection highlighting.
Formula storage, computation and the expression editor remain unchanged. Direct
screenshots from reviews `06a41c8e7f69` and `83da55abe3a6` were approved in chat;
see [implementation evidence](../evidence/dimension-display-20261129/README.md).

Dimensions use one expression field; fx only expands or collapses its editor.
The expanded editor is at least three lines tall and grows with its content.
A native fx icon and equals label show the calculated result below, rounded
to the configured precision. Variable suggestions appear at the caret and accept
click, arrow keys and Tab. Invalid formulas show no stale result and cannot be
accepted. Native expressions remain the evaluation/dependency authority.

## Inline formulas throughout dimensions — owner approved November 28, 2026

The same inline formula editor and variable completion apply to editable model
length and angle fields in Plus tasks, native-backed tasks, dimension dialogs and
Properties. Keep the dimension's label visible. Place fx, measurement and `{}` below
the input on the right. Both compact and expanded presentations accept expressions,
show the rounded result beside the input, and accept variable suggestions by mouse,
arrows or Tab. fx only changes editor height; expansion starts at three lines.
Invalid expressions retain their draft, clear the result and block acceptance.
There is no separate numeric mode. Replacing the expression replaces its dependency;
task resets restore defaults and clear prior formula state. Counts, ratios, percentages,
read-only results and Preferences retain their existing controls.

Properties expands the edited row, keeps auxiliary popups within the edit session,
commits valid formulas on Enter or leaving the field, and discards a pending formula
on Escape. Shift+Enter expands the editor and adds a formula line. It has no task
footer. A literal such as `2mm` is also an expression. Keep native Undo and unit display.
Variables created or renamed in a popup remain part of the owning operation;
other inline fields in that workflow use the updated names. Measurements opened
from modal dimension dialogs temporarily allow viewer interaction and restore the
dialog when the utility closes.

Native model properties and existing parametric recipes retain expressions and
stable variable references through rename, recompute and save/reopen. Immediate
commands such as Move retain their immediate placement semantics and consume the
evaluated input; new popup variables/measurements share their Undo transaction.

### One expression field — owner approved November 28, 2026

Keep authored arithmetic, including entirely numerical formulas, through editing
and save/reopen. `2 * 2.5 mm` must reopen as that calculation rather than only `5 mm`.
Preserve entered units and whitespace where the native binding remains unchanged.
Variable names display their current names while stored references retain stable
identities. Compact/expanded transitions never clear a formula or change its value.
Bare dimensionless results use the field's current units: with inches displayed,
`2` means 2 inches and `2 * 2.5` means 5 inches. Persist that unit interpretation so
later preference changes do not rescale saved geometry. Dimensioned expressions
retain ordinary scalar multiplication and native unit validation. Compatible mixed
units and adjacent unit suffixes, such as `2mm + .1in`, are accepted.

### Pattern appearance preservation — approved November 28, 2026

Owner requested that patterns preserve applied appearance colors, approved the
direct screenshot proposal by requesting implementation of unfinished work, then
clarified “Finish the pattern work only”. This covers Linear, Polar, Mirror and
Multi-transform, with merged and separate results, and the separately identified
copy-placement correction. No task controls or navigation change.

New copies inherit whole-body and per-face materials. Appearance applied directly
to a result remains when editing; new faces inherit source appearance. A merged,
refined face can display one material: use the source with the greatest overlapping
area, with source/copy order breaking ties. Preserve clean Boolean union geometry,
names, references, source visibility, Undo/Redo and saved object identities.

Companion session `e3120571c23b`, candidate fingerprint
`c1161970bfb2b6e0f9bec5096f7721a883f323239cd3c57ad485d5efb2782d80`,
was checked before implementation; approval was given in chat, not by altering
tool approval state. See [proposal and installed native evidence](../evidence/pattern-appearance-20261128/README.md).

### Extrude continuous coplanar faces — December 3, 2026 correction

With the existing default **Refine result** enabled, solid and sheet Extrude merge
continuous coplanar side faces produced by collinear profile segments and by the
two extrusion directions, including nonzero taper. These are actual single faces,
not hidden display edges. Preserve noncoplanar draft creases, curved surfaces,
holes, separate profiles and original sketch geometry. Disabling Refine continues
to preserve the unrefined face segmentation.

Draft signs remain relative to each side's extrusion direction: equal nonzero
signs create a real change in slope at the sketch plane; opposite equal-magnitude
signs produce a continuous slope and should have no coplanar seam there. No
controls or sign conventions change. See [verification](../evidence/extrude-faces-20261203/README.md).

December 3 follow-up: continuous portions of the same conical surface also merge;
true plane/cone boundaries remain. Saved references to boundaries that survive
refinement retain their identity. An edge that is itself a removed seam has no
replacement boundary; never silently attach it to another edge. The specific
owner-file repair uses the identical original sketch edge in a separate copy.
See [follow-up verification](../evidence/extrude-continuity-20261203/README.md).
