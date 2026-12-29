# Model view window

## Deleting referenced sketch geometry

In Plus sketch edit mode, deleting internal geometry used by a downstream
feature opens the dependency warning before changing the sketch. List affected
features once each. Default to No and retain the selection on cancellation.
Allow explicit deletion. When saved Revolve inputs are missing, name the source
and the affected profile or axis so the owner can reselect them.

## Active plane preview

During plane creation and editing, draw the active origin and axes over the plane outline and translucent face. Draw the plane over other geometry, including any previous position shown for comparison. Keep the underlying geometry available for reference picks.

## Editing geometry from the viewport

Double-click a sketch curve or a construction plane to reopen its History editor
in the active component. A new solid with a single generating operation opens
that operation. On a body built by several operations, a generated fillet or
chamfer face opens its dress-up editor. A shared face or ambiguous body pick
keeps the ordinary selection. Active editing and task collectors take priority.

## Opening a part or assembly

Frame the model once on visible open from the front and above, on the +X side.
The eye direction from the target is proportional to (+1, −1, +1), with +Z
up and +Y aft. Preserve the current camera during refresh and component changes.


## On-view sketch dimensions · December 17, 2026

After entering or pasting a valid dimension, Tab confirms that value once.
Tab on an untouched field cycles to the next available parameter. Enter
and keypad Enter finish the current input. Pointer motion preserves the draft.
Leave invalid input editable and do not create a constraint for it.

## Material and placement display · December 16, 2026

A natural texture follows its body's display switch. Keep painted faces and
wireframe views clear. Mass Properties can show a temporary CG marker inside
an opaque body. Placement preview copies the source colors and applies at
least 50% transparency. Preserve greater existing transparency. Final mode
uses the saved appearance. Leave the original occurrence untouched.

## Part tabs and application title · December 15, 2026

Display the part number in each part tab. Append the exact PLM revision
for a managed working copy or saved snapshot. Keep the modified indicator on
the tab and the saved name in the document. The main window shows only
FreeCAD Plus and the application version, including when switching views.

## Coordinate visibility and label correction — December 7, 2026

Activating a nested part must preserve Bodies Only filtering on its ancestors;
it must not expose their coordinate systems or construction geometry. Explicit
Full Component choices remain respected. Coordinate label images retain native
pixel alpha and readable letters while surrounding inactive geometry fades.
The owner authorized implementation after live diagnostics showed the unwanted
ancestor frame and reproduced label blocks with component fading enabled.

## Operation preview appearance — December 6, 2026

The owner's [overlay and Show result requirements](TASK_PANEL.md#overlay-and-show-result-previews--december-6-2026-owner-clarification)
govern persistent input highlights, blue/red/green operation overlays,
purple transformation/feature overlays, contrasting result edges, yellow Add
targets with dark yellow edges, and red draggable dimension handles. Show result
displays the resulting solid with selected input features highlighted. This later
direction supersedes conflicting older preview wording; it is not evidence that
the shared correction has been implemented or installed.

## Start tab workflow — approved November 29, 2026

The document tab bar ignores wheel input. A compact `+` remains to the right of
the tabs and opens a fresh Start tab, including when no documents are open.
Open File precedes New Component. Opening a recent/example file, using Open File,
or creating a document from Start replaces that specific Start in its tab position.
Canceled and failed opens leave it available. Other Start tabs remain independent.
An already-open native file is activated without reloading its unsaved changes.
Preserve native close/reorder/keyboard navigation and viewport wheel behavior.
Normal startup still shows Start, with the existing startup opt-out respected.
This replaces the legacy optional closeStart behavior for Start actions.
See [installed native screenshots and checks](../evidence/start-tabs-20261129/README.md).

## Document tabs at top — approved November 27, 2026

File/document tabs sit above the central viewer, directly below the toolbars.
Preserve names, order, close/switch behavior and surrounding docks. The approved
native placement change is installed; see
[delivery evidence](../evidence/approved-workflows-20261127/README.md).

Implementation tracking: domestic/external unused-model isolation, native picking
and Sketch/Pad editor display have bounded native-build validation in
[WORK_STATE](../WORK_STATE.md). Component file tabs reuse native views and preserve
the originating tab context/camera; their bounded acceptance is recorded there.
G1.7a adds saved Part Type/visibility state. G1.7b1 adds explicit per-view
Hidden/Excluded and nested Reference filtering/restoration; the
[technical contract](../ARCHITECTURE.md#view-local-explicit-hiding-g17b1) states its limits.
G1.7b2 view-local fading is validated in the development payload, including active
shared mixed-material geometry and independent reopen. Its
[render-state contract](../ARCHITECTURE.md#contextual-fading-g17b2) and WORK_STATE
separate implementation from acceptance. G1.7b3a also applies saved self/child
visibility and nested Reference filtering in unused previews, with acceptance in
WORK_STATE. G1.7b3b Bodies Only filtering is validated in placed and unused views,
including native picking, independent reopen and an inspected normal-buffer comparison.
Reference eligibility remains unfinished. Bodies Only traversal follows the
owner-example interpretation in [Component Panel](COMPONENT_PANEL.md#part-type-and-visibility).
The requirements below are unchanged by that implementation boundary.

Status: owner-intent specification, reconstructed 2026-10-10. **Only the confirmed requirements are authoritative.** Material headed **Needs owner confirmation** is preserved for review and must not be treated as an approved change. The current application, agent-written specifications and implementation reports do not establish owner approval. Newer explicit owner decisions supersede older decisions on the same subject. See [evidence and unresolved decisions](EVIDENCE_AND_DECISIONS.md).

## Confirmed requirements

### Startup and workspace stability

Owner approval, November 26, 2026: Recent Files must display the embedded model
preview from `.cadprt` archives through the same native thumbnail reader as
`.FCStd`, including uppercase extensions. Preserve file order, labels, card
layout, click-to-open, Classic previews and the fallback icon for files with no
saved thumbnail. Existing owner documents and preferences must remain unchanged;
no conversion or resaving is required. Approval **"both approved. implement"**
follows the diagnosed extension-routing omission and the
[paired icon preview](TOOLBARS_AND_BUTTONS.md#freecad-plus-application-and-file-icon--november-26-2026).
See [native validation](../evidence/thumbnails-outline-20261126/README.md).

Owner decision, November 20, 2026: replace the Start page's **Parametric Body**
and **Assembly** cards with one **New Component** card, described as
"Creates a component for a part or an assembly". A component serves both roles.
Clicking creates a new component document with one definition and one instance,
opens that component for editing in Design, and leaves Body creation to modeling
tools. Preserve the remaining startup cards, recent files, examples, existing
documents, startup settings and all viewport/coordinate graphics.

The owner approved the source-derived Qt card mockup directly in chat ("approved")
on November 20, 2026. This explicitly accepts the isolated Qt mockup review method:
the companion does not support this repository's submodules. Review `f5c83deb67f0`
used startup source from `d19b36afce`, an isolated snapshot baseline
`3ca1c4b52b66cb9bf2b02840c4953cf8c83811b7`, and fingerprint
`3b542d164ae2fc7fdfdbe647be323bf89131e60f0b26c3f363927d3e150153f7`.
The only preview source change was `src/Mod/Start/Gui/StartView.cpp`; the card's
action was disconnected. [Before](evidence/startup-component-20261120/before.png)
and [approved proposal](evidence/startup-component-20261120/approved.png) are Qt
mockups, not full native application captures. No tool approval state was changed.
Native implementation and validation are recorded separately in [WORK_STATE](../WORK_STATE.md).

Show recent files in the main viewing area at startup and New File/Open in Tasks. Initialize the chosen interface and theme without displaying a sequence of old/different interfaces. Tasks is docked on the right by default. Restore the user's customized panel and toolbar positions on later startups. [C06](EVIDENCE_AND_DECISIONS.md#c06)

The owner reports a jittery interface on October 10. Smooth, stable interaction is a requirement to assess; the cause has not been diagnosed by this documentation task. Preserve this fork as reference if a clean reimplementation is later chosen; no restart or code migration has been authorized by that discussion. [Current owner direction](EVIDENCE_AND_DECISIONS.md#current)

### Component editing display

December 7 clarification, preview approved with “approved”: apply this fade to
nested parts within isolated/unused assembly roots too, including imported child
parts. Restore authored appearance on root/file editing without storing temporary
transparency. [Delivery](../evidence/component-focus-20261207/README.md).

While editing one occurrence, keep its geometry and descendants at their authored appearance. Fade all other visible geometry, including other occurrences of the same definition, to **at least 75% transparency**, preserving greater existing transparency. Restore normal appearance when the context changes. Active styling in the tree does not imply every occurrence remains opaque. When editing the file, show all components at normal transparency. [C09](EVIDENCE_AND_DECISIONS.md#c09), [C10](EVIDENCE_AND_DECISIONS.md#c10)

Editing an unused model temporarily hides the existing assembly and shows that model. Visibility controls must not override the temporary hiding. Restore the previous visibility on exit; do not save this temporary state. Part Type and Reference eligibility follow [Component Panel](COMPONENT_PANEL.md#part-type-and-visibility). [C09](EVIDENCE_AND_DECISIONS.md#c09)

### Selection behavior

Owner approval December 29, 2026, nearby Sketcher selection. In an idle
Plus sketch, right-click and expand **Select…** to list selectable geometry,
points, dimensions, constraints, axes and origin within 10 logical screen
pixels. Show nearest first and prefer sketch geometry over guides on ties.
Display names only. Hover previews, click selects, and dismissing the menu
restores the previous selection. Keep the normal menu commands available
and let active drawing tools handle their own right-click.

Include user constraints attached to the picked geometry or endpoint in
**Select...**, identified by type and constraint number. Coincident endpoints
share one visible highlight while retaining separate vertex identities. Hover
previews the corresponding point, curve or constraint in the viewport. Use the
horizontal/vertical symbol offset for Block on a line. Anchor a spline's Block
symbol beside its first point, perpendicular to the starting tangent.

Include Internal Alignment by subtype on its associated geometry. Make Weight
available on the spline when its pole circles are hidden. Hovering a constraint
previews each referenced point or curve, including the third reference of
symmetry and refraction. Clicking selects the original constraint by number.
Use the preselection color for the attached geometry while hovering over a
symbol, constraint row or Select menu entry. Leaving cancels the preview.
Selecting the constraint immediately restores the geometry's prior appearance,
even with the cursor still over the symbol. The constraint stays selected.
Selecting a vertex itself retains its normal selection highlight.
Keep solver relationships and visibility settings intact.

A visible constraint symbol under the pointer takes precedence over underlying
geometry for hover and direct click. When multiple constraints share a glyph,
use a stable single target for the direct click. Select lists the individual
constraint numbers and the geometry behind the glyph. Respect the sketch's
temporary constraint selection bypass. Recheck the pointer on a left press
in an idle Plus sketch even when no mouse move preceded the click. A preview
must never redirect a press on another target or on empty canvas.

Review eb4fbf0bbb6c used an isolated snapshot from 14168a0fb5, current and
proposed images baseline-80089bf5 and candidate-7ea37e2d, and an isolated
test-menu fixture. The owner approved in chat with the explicit removal of
pixel counts. The implementation uses the sketch view provider and harness.


The Design Selection toolbar's categories and controls are in [Toolbars and Buttons](TOOLBARS_AND_BUTTONS.md#selection-toolbar). Apply curve intent to drawing curves and body edges. Connected/Tangent traversal must not cross independent sketches or bodies merely because they overlap on screen. Command input filters still apply. [R03](EVIDENCE_AND_DECISIONS.md#r03)

Directional Selection on: left-to-right requires full enclosure; right-to-left also selects intersected geometry. Off: both directions require full enclosure. Enclosure and crossing boxes must look different. [R03](EVIDENCE_AND_DECISIONS.md#r03)

Persistent Selection retains surviving selected entities after operations, allowing Equal followed by Construction without reselection. Deleted items leave the selection; failures preserve usable inputs. Escape and an ordinary empty-space click clear selection even with persistence on. Persistence must not turn plain clicks into additive selection. In Sketcher, a plain click selects only the clicked item; Ctrl/Shift permits multiple selection. A plain empty click clears selection; modified empty clicks preserve native multiselection behavior. [R03](EVIDENCE_AND_DECISIONS.md#r03), [C06](EVIDENCE_AND_DECISIONS.md#c06)

When selecting an origin plane for New Sketch, highlight only that plane, not the entire Origin and all three planes. [C06](EVIDENCE_AND_DECISIONS.md#c06)

### Contextual Constraint Palette

A geometry click during sketch editing opens the palette for the **whole current selection**. Further clicks update it. Box selection alone does not open it. Prefer above the pointer, repositioning to keep the entire palette within the viewport. Keep its position stable during updates unless viewport bounds require adjustment. [R03](EVIDENCE_AND_DECISIONS.md#r03)

Keep it visible indefinitely while the pointer is inside the palette or a small travel corridor from the click. Leaving starts a **one-second** grace period; reentry cancels dismissal. This replaces the earlier five-second proposal. Dismissing by pointer travel leaves selection intact. [R03](EVIDENCE_AND_DECISIONS.md#r03)

Use native toolbar **icons and the same hover tooltips**, including on disabled actions. Remove the lingering tooltip/shadow when an action is chosen or the palette closes. Show only applicable constraints, Construction Geometry and separate Make Driving/Make Reference actions; hide inapplicable actions and disable known conflicting/redundant ones with an explanation. Merely selecting geometry or assessing unapplied constraints must not emit solver errors or alter the sketch. Actual committed operations retain diagnostics. [R03](EVIDENCE_AND_DECISIONS.md#r03), [C06](EVIDENCE_AND_DECISIONS.md#c06)

For a mixed normal/construction selection, the first toggle makes all normal and the next makes all construction. Uniform selections toggle together. Make Driving and Make Reference operate on multiple dimensions as one undoable action. Explicit exception: a Make Driving operation that produces an invalid sketch remains committed with its error so the user can Undo or repair it. [R03](EVIDENCE_AND_DECISIONS.md#r03)

With Persistent Selection on, successful actions keep selection and update the palette in place. Off clears selection and closes it after success. Escape/empty click clear and close it; sketch exit, deletion and document/task transitions clean it up. Uncommitted failures preserve selection. [R03](EVIDENCE_AND_DECISIONS.md#r03)

### Movement feedback

The placement preview, arrows, translation-plane handles, rings, numeric entry and Edit Pivot interaction belong to the shared [Move Components task](TASK_PANEL.md#move-components). Releasing a drag leaves a preview; Apply/OK commits it. Editing the pivot alone does not move geometry. This is distinct from the still-deferred feature handles for editing modeling dimensions. [R03 and adopted movement prompts](EVIDENCE_AND_DECISIONS.md#r03)

## Transferred DOCX requirements — Needs owner confirmation

The following source candidates are not instructions to implement. Exact values, added restrictions and implementation-derived details need owner confirmation. D numbers identify the archived DOCX paragraphs; [the coverage record](archive/2026-10-10/docx-coverage.json) accounts for every source block. Confirmed rules above override conflicting candidate wording. Implementation reports remain archival only.

### Startup content

**D2795 — Needs owner confirmation:** Show native recent-file cards in the viewing window at startup, without New File option cards or example files. An empty list shows No recent files. New File and Open remain visible in Tasks. Prepare the selected theme, toolbar style and restored workspace before exposing the main window; do not cycle through workbenches after it appears. Home loads only its required native command modules. Explicit theme and Plus/Classic choices persist.

### Initial left-panel arrangement

**D2797 — Needs owner confirmation:** Show Components above Attributes at the left with approximately a two-thirds/one-third height split.

### Status controls

**D2802 — Needs owner confirmation:** Keep the notification/status control, navigation-style selector and units selector present and functional.

### Sketch shading and collector emphasis

**D2852 — Needs owner confirmation:** October 3 ribbon and sketch feedback: the ribbon background must match surrounding panels in the active theme. Leaving sketch edit displays unfilled curves. During component Extrude region collection, closed sketch areas use translucent light blue, distinct from solid shading. An interior click can choose a sketch without first selecting it in the Profile field and collects all boundary curves, including holes, in Selected curves. Turning region picking off or closing the task removes its temporary fill. Retain individual edge selection, green/red volume previews and the shared profile collectors in Revolve, Loft, Pipe and Helix.

**D2858 — Needs owner confirmation:** Curve-selection feedback: throughout component Extrude, Revolve, Helix, Loft and Pipe tasks, collected curves stay highlighted in the selection color, including while editing an existing operation, changing fields or showing a solid preview. After the first curve is collected, other sketches show light-medium gray curves and no area shading. Keep light-blue region shading only on the active sketch when region picking is enabled. Loft retains highlights for all collected sections; Pipe includes its profile, sweep path and active auxiliary path. Changing collectors updates the emphasis. Clearing every collected input restores normal sketch colors and candidate region shading. OK and Cancel remove all temporary emphasis and restore prior display state. Do not persist temporary colors or create document geometry for highlighting. Preserve native edge and interior-region picking, validation and geometry semantics;

### Selection implementation choices

**D2867 — Needs owner confirmation:** Selection categories: Surfaces are sheets not associated with bodies; Faces and Edges belong to bodies. Curves are drawing items, including sketch curves and standalone three-dimensional curves such as isoclines. Points include sketch points, reference points and origins; Vertices are body corners. A sketch remains drawing geometry even when owned by or used to construct a body. Preserve full occurrence paths. A sheet boundary remains in the Surface category; solid result objects are selectable Bodies even when their native type is not PartDesign Body.

**D2868 — Needs owner confirmation:** Curve intent: Connected Curves follows endpoint connections within the picked sketch or shape, including every branch and closed multi-edge loop, without crossing separate objects. Tangent Curves follows endpoint-connected tangents and stops at branches or tangent discontinuities. Use 0.0000001 mm endpoint tolerance and 0.00001 radian tangent-angle tolerance, independent of zoom. A closed periodic curve remains one item; its parameter seam does not connect it to other curves. Sketch construction geometry retains its native geometry indices. Feature collectors retain ownership of their reference-picking behavior.

### Palette details

**D2876 — Needs owner confirmation:** Contextual Constraint Palette: Only a click while editing a sketch in Plus Design mode opens the palette. Use the entire native selection, including additional selection clicks; box or programmatic selection alone never opens it. Place above the click where possible, otherwise below or clamp within the viewport. Use logical pixels for DPI scaling. Keep a 24-pixel-wide travel corridor to the actual palette rectangle, with a 12-pixel anchor allowance and a 4-pixel palette margin. Remain visible indefinitely inside; outside starts a one-second grace timer and reentry cancels it. New clicks restart the travel context. Action updates retain position unless viewport clamping requires movement. Dismissal by pointer travel leaves selection intact. Choosing an action removes its native tooltip frame immediately, before solving. Refresh and close hide retired controls immediately; native icons, hover text and the one-second pointer-travel grace remain unchanged.

**D2877 — Needs owner confirmation:** Contextual Constraint Palette: The palette contains only applicable native constraints/dimensions, Construction Geometry and separate Make Driving/Make Reference actions. Display icon-only buttons using each corresponding native toolbar action icon and the exact native hover tooltip, including translated descriptions and shortcuts. Follow native icon and tooltip changes. Retain separate accessible names and the existing batch behavior for Make Driving and Make Reference. Structurally inapplicable actions are absent. Existing constraints and known conflicts/redundancies remain disabled. Show the unchanged native tooltip on disabled buttons too; show the palette-specific reason in the status bar on hover and retain it as the accessible description. A cloned native Sketch solver diagnoses additions without changing committed geometry, constraints or the live solver. Nonconvergence alone is unknown feasibility and does not disable an action. No hover action adds constraints. Revalidate the live sketch and full selection before execution; native dimension dialogs retain their normal units and command safeguards.

**D2878 — Needs owner confirmation:** Contextual Constraint Palette: Mixed construction selections become all normal, then all construction. Uniform selections toggle together. Dimension states are separate from construction flags. Dimension conversion validates all inputs, applies one native batch and solves once, as one undoable change. Preserve constraint order, names, identities, values and expressions. Making an expression-driven dimension reference is disabled because native conversion would remove its expression; the user must explicitly remove that expression first. Native external-only driving restrictions remain in force.

### Sketch selection and diagnostic correction

**D2897 — Needs owner confirmation:** October 6 sketch-edit selection correction: in Plus Design, a plain point/edge/constraint click replaces the selected item; a repeated plain click retains that item. Ctrl or Shift permits native multi-selection. A plain empty-space click clears selection, while Ctrl/Shift empty clicks retain it. Persistent Selection controls retention after operations and must not turn plain clicks into multi-selection. Dragging, box selection, context-menu picks and Classic native behavior retain their own semantics. Palette feasibility checks use cloned solver data and must not report errors or warnings for unapplied hypothetical constraints. Quiet handling belongs only to that probe; actual modeling/constraint operations retain native diagnostics and Undo behavior. Both defects reproduce on the preceding delivered build: two plain point clicks accumulate selection, and the hypothetical coincidence of a line's endpoints repeatedly reports failed solvers and geometry errors.


### Inherited viewport and task cleanup

**D2909 — Needs owner confirmation:** Inherited interface requirements: the TechDraw face-color preference explains that it affects projected faces; existing saved colors remain respected. The Start Page must not leave an overlay dock covering its content, and overlay menu colors follow the active theme. Sketch editing preserves the saved non-edit toolbar layout. Closing a document removes its task dialog and any attachment or feature-picker callbacks.
