## Plane ownership in component History | December 29, 2026

A plane created from a feature task defaults to a feature-local definition.
Omit its separate row and exclude it from other features' image plane choices.
The owning feature can reopen that definition after save and reopen.

**Add to component history** promotes the support without replacing its
identity. Show the reusable result before its consumer in dependency order.
A plane that already belongs to History stays shared.
See [one-level Plane editor](TASK_PANEL.md#one-level-plane-editor--december-29-2026).

## History groups and PLM status badges · December 25, 2026

**Group History Items** opens the shared Tasks panel for the edited component.
Pick one item or consecutive items from History or the viewport, including
related sketches or reference images. Only picked items appear in the list.
Use Delete or **Remove** to take selected rows out of that list. It grows to
show the picked items and scrolls when there is no more room in the Tasks dock.
A selection that would cross an intervening dependency
marks the affected item in red and explains which feature blocks it. Create
Group is available once at least one item is picked and the selection fits
one consecutive span. Grouping is undoable presentation metadata saved in
the component file.

Right-click a History group or one of its members and choose **Edit Group…**.
The shared Tasks picker starts with the current name and members. Pick more
items in History or the viewport, or use Delete and **Remove** on the picker
list. **Save Group** applies the name and membership as one undoable edit.
Invalid picks remain red until the ordered span is valid. **Cancel** leaves
the group as it was.

Click the eye on a fully or partially visible History group to hide it. The
group remembers its visible items, including across save and reopen. Showing
the group restores those items and leaves the other items hidden.
Adding an item while the group is hidden applies the group visibility to it
and records its prior visibility for restoration.

Right-click a History row or press Shift+F10 to open its context menu. The
component header offers Rename, Copy Part Number and Appearance. Sketches,
modeling features and user-created datums offer their applicable edit,
nickname, visibility, grouping and Delete commands. Supported geometry also
offers Appearance. Reference images and measurements retain their own edit
commands. History group rows offer Edit Group, visibility, Expand or
Collapse, and Ungroup. Coordinate and measurement folders offer visibility and
Expand or Collapse. Built-in coordinate items offer visibility. A menu on a
selected batch lists the actions that apply to the whole selection.

The owner approved group editing and the History menus in chat on
December 25, 2026, after the interactive preview `318591f0169b`.

Ctrl-click or Shift-click to select multiple History features. Drag a
selected row to move them as one block in their existing relative order.
Drop on a group header to append to the group, or use the indented line
between its members to choose a position. Use a top-level insertion line
to move members out. A group disappears when its last member leaves.
If the drop would reverse a dependency or split a group, show the blocker
and keep the order and membership. One Undo restores the previous order,
membership and any visibility changes made by the drop. The owner approved
this workflow in chat after the interactive preview `be616d955222`.

Drag the group header to move its whole block, whether expanded or
collapsed. Drop at a top-level insertion line or at the outer boundary of
another group. The group retains its membership, member order and visibility.
The same dependency checks apply, including to one-item groups. One Undo
restores the prior position. The owner approved the header drag in chat after
the interactive preview `3cf52504c541`.

Ctrl-click group headers to select several groups, then drag any selected
header to move them together. Nonadjacent groups move in their existing
History order. Each retains its members, expansion and visibility. A blocked
drop explains the dependency and leaves the groups in place. One Undo
restores all their previous positions. The owner approved this workflow in
chat after the interactive preview `8603e36bd5c5`.

Selecting a feature in the viewport reveals its History row and expands any
group containing it. A sketch edge keeps its native highlight and reveals its
parent sketch. The reference image border follows its visible pixels, including
when the source has transparent margins. Selection from the viewport or History
uses the configured Selection color. Viewport hover uses the configured
Preselection color.

Assembly, Parts and the active component at the top of History use the same
Checked out, Draft and Released badges. The checkout tooltip identifies who
holds the checkout. A component with no PLM revision uses its regular icon.
Assembly constraints retain their distinct icon. The standard Plus dock layout
starts with two-thirds of the left dock height for Components and one-third
for Properties.

## Properties and History relationships

View, Data and Relationships use equal-width tabs at the upper left of
Properties. View and Data keep their native editors. Select a single History
row or its geometry to see Attachments, Precedents and Dependents. A sketch plane
appears as both an attachment and an input. List direct and indirect inputs
and consumers once each, in the active component's History order, using the
same feature names and icons. Clear the list when the selection clears.

### Inspect a related item

Relationships shows **Nickname**, **Feature name** and **Relationship type**.
All three columns support header dragging. Use the History nickname, feature
name and icon. A click in any cell highlights the whole row, reveals the
matching History entry and selects its geometry in the active occurrence.
Keep the original feature's list and the chosen widths while inspecting
successive entries. Clicking in History explicitly changes the source.
Hidden geometry uses a temporary, unpickable outline. Preserve visibility,
placement and document state.

The owner approved the layout and click behavior in chat after seeing
the native fixture and requested implementation. Local companion review
`ba07bf82c176`, baseline `686b1073710904d3b54a5340413f89fe6a34d4fe`, UI file `relationships.py`.
[Before](../../../relationships-review/session/ba07bf82c176/baseline-4565a1d1.png) ·
[Approved](../../../relationships-review/session/ba07bf82c176/candidate-7e87074a.png).
The preview simulated the link on an example plate. The supervised native
test covers actual linked selection. See [verification](../WORK_STATE.md).

## Self-contained assembly bundles

Choose **FreeCAD Plus assembly bundle (.cadassy)** in **Save As** to
create a portable copy of an assembly and its defining files. Save any
changes to existing source files before creating the copy. Open the
bundle with **File → Open**, then use **Save** to keep edits inside it.
Croft PLM **Export Assembly Bundle** includes the selected saved revision
and its pinned components.

## Croft PLM document navigation · December 17, 2026

The approved `croft-plm-launch.html` preview adds **Recent Files** below
**All Components**. At startup a configured and available Croft PLM
catalog opens its workspace. Start opens when PLM is unconfigured or
unavailable. The document-tab plus button always opens another Start tab.

Owner approval, December 21, 2026, in the PLM Recent Files review.
**Recent Files** shows the latest available saved version of each recently
opened file, once per file. It orders files by **Last Edited**, newest
first, using the full catalog timestamp. Projects and Collections show
**Last Edited** in their existing list order. The column shows the saved
project state, collection edit, or file revision date in YYYY-MM-DD format.
An em dash marks rows without a recorded date. The owner approved the
three Qt previews rendered from baseline `6e245b5e58` and the isolated
`plm_workspace.py` proposal, including the column placement before
purchasing columns where present.

Use one **Croft PLM** document tab. Keep the document tabs in place
when switching between CAD and PLM or navigating within PLM.
Close the browser with its tab's close button. Reopening restores the
browser location, selection, presentation and custom column widths for
the current application session.
PLM Navigation uses the Components column width and shows icon rows
with a highlighted active destination. Its destinations are
**Projects**, **Collections** and **All Components**, in that order.
Projects opens a list of top-level components and an individual project
has a Component Structure, a printable Component List, and a rolled-up
Bill of Materials. Collections opens
the top-level folders and their nested contents. All Components is the
flat catalog with status, purchasing details and filters.
Projects and Collections expand in PLM Navigation. Project branches
offer all three project views. Collection branches can contain
more collection branches. Collection lists use the same product link,
pack cost, items per pack, and unit cost fields as All Components.
Component lists offer **List**, **Thumbnail List** and **Grid**.
List and Thumbnail List start with Type, Component and Part number.
Drag headers to reorder columns or drag their boundaries to resize them.
The grid shows the
component thumbnail, name, revision, status and a short description.

Open the PLM workspace with the top **Croft PLM** button. Use the
workspace for Check In and other lifecycle actions. Open the project
BOM from Projects or use **View Component BOM** to browse a nested
component's pinned children. Use **Edit Serial Ranges** in PLM Actions
to name ranges and pin each one to a released top-level revision.
Bounds are inclusive and ranges cannot overlap. Leave the last serial
blank to keep a range open-ended. Select a range or a root revision
under **Saved configuration**. The effectivity date shows what is
applicable without replacing the configuration's pins. The BOM aggregates the exact revisions
and shows usage, unit cost, and extended cost. Purchased units include
their modeled children. Separately installed children still count.
Save the listed CAD revisions as a collection snapshot
from All Components or an open collection.

### Project revisions and PLM Actions · December 29, 2026

Owner approved the three direct screenshot previews in chat on December 29
and requested implementation, testing and installation. FreeCAD Plus
source `4d59062c11`, isolated UI snapshot `2ae3457e45`. Local reviews
`6a9a150f61da` (Projects), `88324f284819` (Component Structure) and
`03852161d939` (checkout states) share the same proposed panel source.

The owner approved the follow-up screenshots in chat on December 29 and
requested **Latest at all levels** by default for all active projects.
Source `f3f5db304d`, isolated baseline `6f2959f1df`, direct screenshot
reviews `8101ec72a61b` (Latest) and `8f58fcbbbde3` (As saved).

Identify active projects by top-level part number. Follow the current
revision at each level, including checked-in drafts. Component Structure,
Component List, Bill of Materials, Quick Preview, native opening and new
checkouts follow the selected configuration. Offer **As saved** for the
current root. Historical, serial and archived views keep exact references.
Keep the ribbon layout fixed. Put the current revision and its available
actions first. A draft offers **Check Out** and **Release**. An owned
checkout offers **Check In** and **Open Working Copy**. A release offers
**Check Out for New Revision**. Explain other owners and read-only access.

When reviewing a superseded saved child, show **As saved** with that
revision and its status. Suppress cached assembly thumbnails when the
visible components differ from the snapshot. Keep comparisons exact.
Group secondary commands under **More Actions** and **Project Actions**.

**Open in FreeCAD** opens the selected revision and its configured
dependencies from a protected local copy in a native `.cadprt` tab.
Close that tab with its **×** to return to the PLM workspace.
If a protected read-only tab blocks Check Out or Open in FreeCAD, Croft
PLM offers to close the conflicting tabs before continuing. If a tab has
pending edits or unsaved changes, finish or close it manually first.
**Quick Preview** opens the saved revision inside the PLM document.
It reuses render-ready geometry cached for the exact pinned revision.
The first preview of an uncached revision prepares and saves that geometry.
Drag to rotate;
use Pan, Shift-drag or middle-drag to pan; scroll or use the zoom
buttons to magnify. Fit recenters the model at the current orientation.
For very slender components, keep the full part above a magnified inset
showing the outlined area. The inset belongs to the thumbnail. Quick Preview
and revision comparison retain the original camera and shared scale.
Thumbnails use saved JPEG renders in the active FreeCAD Plus profile.
Existing PNGs also load. Browse and scroll without opening CAD geometry.
Check In and Release queue JPEGs and Quick Preview meshes in a separate
FreeCAD process. On catalog connection, the worker also fills missing
preview meshes for existing revisions, including those with saved JPEGs.
New check-ins and releases take priority between revisions. Release can
reuse a draft image and mesh when the saved CAD and pinned occurrences match.
Use **Generate Thumbnail** in PLM Actions to queue an older revision or
retry a failed image. Pending jobs resume the next time the catalog connects.
Back returns to the previous view. Keep the right-hand
PLM Actions panel for the selected component's lifecycle, comparison
and the Overview, Revisions, Where Used and Change History tabs.
Compare shows both revisions
at the same camera angle and scale and reports the recorded change sets
between them. PLM Actions uses the Tasks panel's exact bounds. Each
PLM panel has its own content. Returning to CAD restores the modeling
panels in the same layout.

See [catalog organization and lifecycle](../CROFT_PLM.md#croft-plm-document-workspace--december-17-2026).

## Purchased source link · December 17, 2026

A modified purchase displays its [inherited product link](../CROFT_PLM.md)
in both purchasing views. Open, Enter and Copy use the displayed URL.
F2 edits the local value. Clear an override to follow the source again.

## Procurement and History · December 16, 2026

New Part offers a searchable source picker for Modified Purchased. Component
browser and Release support procurement filters. In the component browser,
include procurement type, source and finished cost, show source information
in the BOM and use **Procurement** for the [work lists](../CROFT_PLM.md).
Deleting a final Union in History checks its dependents and removes its owned
output Body. Retain the input geometry and restore available tips in one Undo.

## Component identity and release selection · December 15, 2026

In History, show the active component icon and part name under **Nickname**
and its part number and revision under **Feature name**. Keep the active
shading, context menu and existing rename behavior across both fields.

In Croft PLM, [Release revisions](../CROFT_PLM.md#release-selection) supports
search, filters, bulk selection and review before release.

## Croft PLM purchasing columns · approved December 15, 2026

In the FreeCAD Plus Components, Related files, All files and CAD file
manager lists, append **Product link**, **Pack cost**, **Items/pack** and
**Cost/item**. Keep the component tree's existing Qty as the required
quantity per parent. Preserve the project list, inspector, revision
selectors, printing columns and existing CAD actions.

Show the supplier or domain as the link label. Support manual entry and
pasting. Show a dash for missing data and retain sub-cent unit prices.
The fourth column is calculated. Keep the Personal Inventory number out
of all views, CAD files, shared catalog records and exported packages.
An explicit, local [one-time copy](../CROFT_PLM.md#purchasing-details)
can fill purchasing values. There is no live inventory connection.

## Reusing saved components · December 15, 2026

The existing Add existing navigator includes [open Croft revisions](../CROFT_PLM.md)
in its loaded file groups. Only the selected revision supplies the linked
definition. Recheck the preview, parent, source identities and physical
dependencies before placement. Keep the viewer read-only and preserve
the existing quantity, placement, Clone and Excluded controls.

After **Edit Part Number** rejects a reserved number, keep the original
number, reserve all previous assignments and allow another attempt immediately.
After **Link Placement** Apply and OK, allow Clone without restarting.
Cancel discards changes since Apply. Neither operation closes another edit.

## Sketch attachment and feature identifiers | December 27, 2026

Approved in chat after the isolated Qt comparison 008234adba73
(attachment.py, 69bf76b, baseline abda0703, candidate 43222c77).
In History, select one managed sketch, then Attach Sketch. Show the nickname
first in the sketch heading and for the support plane in Defining geometry,
followed by the feature name in parentheses, e.g. Station A (Plane_01).
Show the feature name alone when the nickname is absent or identical.
A plane or planar face
selected with the sketch in either order supplies the proposed support.
Only references admitted in the current component and before this sketch
are eligible. Apply keeps the same sketch. Done commits and closes. Cancel
discards the pending selection. Preserve existing labels on placement edits.

Feature result fields convert whitespace during entry or paste. Technical
names use family numbers in History order. User nicknames, component/PLM
identity, internal object names, and existing stored labels remain independent.

## History feature names · December 15, 2026

Show **Nickname** first with the feature icon and **Feature name** second in
the active component's History. Number each feature type in History order
starting at 01. The automatic Feature name is read-only. Replace whitespace
with underscores, including the operation suffix. Use `Plane_02`, `Sketch_05`,
`Ref_Image_03` and `Extrude_01_(new_body)`. Keep the operation
suffix and icon current when the feature changes.

Owner update December 29, 2026. **Nickname** shows the exact native **Label**
for History features. Right-click Rename, F2 and a second click after a pause
edit that same property. This includes reference images and individual
measurements. Enter commits the edit, Escape cancels and clearing the name
writes the current automatic name to Label. Keep the read-only Feature name
independent. Task Result name fields preserve spaces and edit Label. Results
follow Undo, Redo, save and reopen. Reading older files leaves their legacy
nickname property intact and uses Label for display. Component metadata,
operation identifiers, file links and group titles retain their own roles.

The owner approved the reference image proposal from review `a0a87314e01a`
in chat and extended the shared label rule to all History types and tasks.
The image review used the installed application with a disposable P-51 copy
and three isolated UI files from 6249a74967. The rendered proposal showed
Rename and the same label in all three locations. Existing double-click,
grouping, placement, visibility and deletion workflows continue to apply.

## Independent component names · December 14, 2026

Renaming an independent part or assembly updates the window, tab and
saved document title. Undo and Redo follow the definition's display name.
The working path, permanent identity and part number stay unchanged.
In a legacy file with several definitions, renaming one leaves the file
title alone. Native editing offers a result name only for a feature that
belongs to a component's History.

## Removing shared results in History · December 14, 2026

Select one compound or shared Extrude row and press Delete. The confirmation
defaults to No. Removing a compound keeps its members. Removing a shared
extrusion removes all the output bodies counted in the prompt and retains the
source profiles. Resolve dependencies first. Undo restores the result in one
operation. This applies to the Delete key in Plus History.

For a solid pattern or other Plus solid transformation, the same review
removes the selected output and its dedicated native Body together. Keep
the source features, separate occurrences and unrelated bodies. A reference
to the output, Body or origin, or another feature inside the Body, blocks
removal. Cancel leaves the model unchanged. One Undo restores the pair.
This rule does not apply to surface outputs or sketch patterns.

## Managed slicing · December 14, 2026

The optional [Croft PLM workspace](CROFT_WORKSPACE.md) now shares schema 6. Both clients read project setups and archived output summaries. PrusaSlicerPlus owns plate capture, protected drafts, local FFF slicing and verified file export. Physical print records stay separate.

## Croft PLM native backup and recovery · December 14, 2026

The owner approved the rendered Backups & Recovery workflow in chat
on December 14, 2026. Review `b51bc719b7fb` used the isolated preference
page from `cb6ce0211b` and changed only `plm_ui.py` in the proposal.
The [approved workflow](../CROFT_PLM.md#back-up-and-recover-from-preferences)
adds one Preferences entry, available even when disconnected. A verified
copy is selected separately from applying it. Component trees, viewport,
ribbon and automatic backup settings remain unchanged.
[Installed controls](../evidence/croft-plm-native-recovery/README.md).

## Croft PLM Step 9 · December 14, 2026

**Convert legacy files…** in Parts still writes copies. In the PLM
browser choose **Import → Legacy conversion (conversion.json)** to
review all converted parts in Check In. Collection indexes stay in
Parts. Cancel leaves the catalog unchanged. [Native screenshots](../evidence/croft-plm-recovery/README.md).

## Croft PLM historical reports · December 14, 2026

BOM and Where used show direct and nested totals per exact revision.
Mark indirect rows and expose the source counts on hover. Double-click
follows the saved link. Compare shows both revisions, part identity,
quantity and differences, with a changes-only filter and a read-only
Open button for each side. Export Package includes an inventory.
Keep the hidden auto-number out of the reports. [Workflow](../CROFT_PLM.md)

## Croft PLM assembly revisions · December 14, 2026

Available Updates lists newer effective releases at every physical
level and offers Together for independent replacements. Replace Revision
allows explicit historical choices. Show the affected quantities and
draft count before confirmation. Keep the original assembly and its
siblings unchanged. Change Sets counts distinct components and retains
all lifecycle events. [Workflow](../CROFT_PLM.md)

## Croft PLM release and effectivity · December 14, 2026

Release shows the selected drafts, next labels, effective dates, release
note and affected prior releases. Block invalid selections before submit.
Effectivity opens Revisions with the current and next effective release.
Overview shows the selected interval and source. Confirm Obsolete with
the existing end date, if any, and allow a reason. Keep identity columns
and ordinary Save unchanged. [Workflow](../CROFT_PLM.md)

## Croft PLM checkout and check-in · December 14, 2026

In Overview show checkout status separately from revision lifecycle,
along with the stable change set number. Check In offers eligible
unrelated checkouts unchecked. Include a shared title and reason and
one note per selected component. Exclusion keeps a checkout active.
Abandon distinguishes ending a checkout from abandoning a draft.
Both preserve local files. See [the workflow](../CROFT_PLM.md).

## Managed file operations · December 14, 2026

Use the approved Croft PLM ribbon and browser. Surface the engineering
part number, part name, exact revision, component type, lifecycle and
modification date. Preserve the selected revision across actions.
Recent follows opening order. Show project memberships and physical
usage in Overview. New Part and Duplicate save working files only.
Keep the Parts and Assembly columns and ordinary New and Save unchanged.

## Croft PLM — December 14, 2026

The optional module defaults off in **Edit → Preferences → Croft PLM**.
When enabled, expose the Croft PLM tab in Design, quick access to the
browser, check-in and release, and a Croft PLM submenu on component
rows in both Parts and Assembly. Preserve the Part Number and Part Name
columns, sort menus and concealed auto-number. Collections are filters
only. Follow the [check-in, release and revision workflow](../CROFT_PLM.md).
Save continues to write only working files.

## Independent files and collections — December 14, 2026

**Files & collections** appears below the Parts tree only. Use the
[approved workflow](../PARTS_COLLECTIONS.md#using-independent-files-and-collections).
A folder organizes definitions. It cannot be placed. A verified part in
two folders appears once in each and has no additional top-level row.
Unavailable folders show a status and no children. Keep required parts
available even if all their folders disappear. Assembly retains every
physical occurrence. The hidden identity never appears in either column.

[Working screenshots](../evidence/parts-collections-phase9/README.md)

## PLM revision on component labels

Append the exact Croft PLM revision to the displayed part number in Parts,
Assembly and the active component row in History. Use the open snapshot or
working copy's bound revision. Each assembly occurrence shows its own pinned
revision. A collapsed group with differing revisions shows the part number.
Local components display their part number. Sorting and number edits still
use the underlying part number.

## Part numbers and component columns — December 14, 2026

The owner approved separate **Part Number** and **Part Name** columns in
Parts and Assembly. Each definition has a hidden permanent auto-number and a
unique, editable part number. Different parts may share a name. A placement
reads both fields from its definition. Right-click the part to use **Rename**
or **Edit Part Number…**. Both actions edit the defining document.

Right-click either column heading for **Sort A–Z** or **Sort Z–A**. Parts
initially sorts by number and Assembly by name. Keep independent orders
during the panel session. Break name ties by ascending part number. Sort
only siblings and retain occurrence order, assembly parents, constraints,
visibility eyes, and expansion. Keep the four Assembly controls below the
list. History retains its existing layout. Earlier requirements for unique
user-facing component names are superseded.

[Native captures and checks](../evidence/part-identity-20261214/README.md)

### Croft PLM New Part · December 15, 2026

The approved [New Part dialog](../CROFT_PLM.md#step-4--browser-and-managed-files)
shows the number above the name. Blank fields show their effective values
in gray. The name follows the number until a user types a name. The
inline warning below a conflicting number preserves both entries and
blocks creation. This applies to the PLM command. Duplicate, New File
and New component keep their own workflows.

## Design Layers — December 14, 2026

The owner approved the neutral [History and dock preview](../evidence/design-layers-20261214/README.md)
in chat and requested implementation. Keep the normal History layout when
only Base exists. With custom layers, show the layer name and a separate
visibility eye to the right of each assignable History row. Keep the object
eye at the left. A hidden layer uses bold text and a crossed eye with the
same neutral colors as a visible layer. Do not use a warning color.

Click a hidden layer cell to see the cause and offer to show the layer.
Cancel preserves the current view. A shown layer cell opens its dock row.
Show the dock between Components and Properties with a compact summary,
an individual Show action for one hidden layer and Show all for several.
Expanding shows four rows before scrolling, including visibility, active
choice and object counts. The options menu manages layers and moves the
current selection. Preserve the History column if the dock is closed.
See [assignment rules](TASK_PANEL.md#layers).

## Image Trace — December 13, 2026

Show one named **Image Trace** feature in the active component's History.
Double-click to edit the same profile. Allow a Reference image row to
supply the source. A file-backed trace embeds its own raster. Both kinds
can drive downstream features. DXF export creates no History entries.
[Workflow evidence](../evidence/image-trace-20261213/README.md).

## Text and separate Extrude results — December 13, 2026

Keep one editable **Text** row in the active component's History. Reopen the
same populated task on double-click. One **Extrude** row drives all of its
separate New bodies. Its visibility control covers those results together.
Keep the bodies individually targetable in the view. Preserve dependency
ordering, including features on secondary bodies.
[Review and checks](../evidence/text-profile-20261213/README.md).

# Automatic saved-model backup cleanup — December 10, 2026

Owner instruction: automatically delete the model's `.FCBak` files after a
successful save and close in FreeCAD Plus. Retain them while the model remains
open. Apply this on model-tab close and accepted application exit, using the
existing native Save/Discard/Cancel prompts without adding controls. Preserve
backups on failed saves, cancelled closes and discarded unsaved changes. Only
clean up the exact saved model's backups; leave other files unchanged.

The implementation requires a successful save in the current session and an
unchanged saved file. Simply reopening and closing a model does not purge its
recovery history. Ambiguous same-stem native models retain backups.
[Implementation and native checks](../evidence/backup-cleanup-20261210/README.md).

# Component panel

## Fixed to parent (Ground) — approved December 10, 2026

One click captures each selected component instance's current translation and
rotation relative to its direct parent assembly. This is independent of the
active ancestor. Allow multiple grounded children and multiple selected items;
no options, task workflow or one-ground-per-assembly restriction. Each constraint
appears in its parent's Assembly constraints collector. Delete/Undo releases it;
double-click has no editor. Repeated application leaves an existing lock in place.
Parent movement carries the child along; saved models retain the local lock.
Shared subassemblies retain their existing shared-definition behavior.
[Owner approval, native preview and verification](../evidence/fixed-parent-20261210/README.md).

## Viewport component highlighting — approved December 7, 2026

Clicking component geometry highlights its owning part in Parts and its exact
instance in Assembly. Update both tabs without switching tabs or changing the
active part/assembly. Reveal and scroll matching rows; condensed groups may show
an aggregate highlight while retaining the exact underlying occurrence. Preserve
native face/edge selections, multi-selection and History/task behavior. Clearing
selection clears these highlights. Use object/link identity, not labels; do not
guess an occurrence for ambiguous unqualified references. Owner approved the
direct native preview with “approved”. [Delivery](../evidence/component-focus-20261207/README.md).

## Surface-group History editing — approved December 7, 2026

Accepted surface groups and sewn results remain owned by the active source part.
History double-click/Edit opens the group organizer or saved sewing result with
its selected group, tolerance and mode. Original imported geometry remains in
History; accepting groups hides its presentation without deleting or reparenting
it. Membership copies do not clone source definitions. Group expand/collapse,
visibility, isolation, adjacent-edge search and move/copy live in the organizer.
This does not change assembly hierarchy or the inspection-only recovery rules
below. [Installed behavior and native evidence](../evidence/step-workflow-20261207/README.md).

## Import ownership recovery — implementation authorized December 7, 2026

An unsupported or unowned object must not erase otherwise inspectable History.
When strict projection fails, show diagnostic Parts/Assembly rows, recognizable
active-part History and an Import needs attention group for unowned objects.
Mark the view inspection-only and offer Inspect import plus Retry. Recovered rows
have no editing, reorder or visibility actions; normal projection returns after
the document validates. Do not infer ownership, silently modify old files or
offer Undo last import without reliable transaction identity. If even inventory
fails, show an explicit error and inspection detail rather than stale file rows.
Imported native geometry identifies its source format in normal History.
[Installed behavior and captures](../evidence/import-fix-20261207/README.md).

## Parts activation requires assembly membership — approved December 4, 2026

Double-click and right-click activation in Parts keep the current assembly only
when the selected part is that assembly or occurs anywhere beneath it, including
nested/shared/imported components. If it does not, make the selected part both the
active part and active assembly after successful editing entry. No instance is
inserted, copied or moved. With no current assembly, establish the selected part
without an unrelated-assembly notice.

Show the approved **Active assembly will change** warning naming the selected
part and current assembly, with only **OK** and **Don't show me this again**.
The checkbox is **checked by default**, explicitly confirmed by the owner.
OK remembers suppression for this user after successful activation, across app
restarts; unchecking retains future notices. Suppression hides only the notice,
never the membership rule. Closing the window or pressing Esc cancels activation
without changing context or preferences. Revalidate pending edits, file/view,
assembly and selection after acknowledgement. Explicit Make active assembly remains
an independent command; single-click selection does not activate a component.

This supersedes the earlier rules that an unused/outside part retained the old
assembly and that Edit within assembly was disabled for outside Parts entries.
Both Edit within assembly and Edit in isolation use the new membership rule.
See [implementation and verification](../evidence/assembly-activation-20261204/README.md).


## Edited sketch visibility — approved November 29, 2026

While a sketch is being edited, its History eye stays visible, matching the native
edit overlay. Clicking that eye cannot hide the sketch or change its saved state.
Exiting restores the pre-edit visibility in both History and the document view:
hidden sketches return to hidden, visible sketches remain visible. Native temporary
visibility owns restoration; the History presentation must not replace its snapshot.
Owner approved direct preview `227bc285975a` in chat for implementation.

## Assembly visibility and permanent root expansion — approved November 28, 2026

Owner approved the proposed assembly-tab visibility for implementation. This
supersedes the earlier rule that an active assembly must remain visible.

- The active assembly stays expanded. Replace its collapse triangle with a
  visibility eye in the same gutter. Left/minus, collapse-all and refresh cannot
  collapse it. Preserve nested collapse arrows and the four right-side controls.
- Hiding a parent suppresses its whole descendant branch without changing child
  visibility flags. Showing it restores the same children: three of eight shown,
  hide to zero, show back to the same three. This applies recursively, including
  when a descendant is being edited. Hiding does not deactivate the assembly.
- Inherited hiding displays dimmed crossed eyes. The tooltip identifies the
  hidden parent; its descendants' eye/menu controls cannot change their saved
  visibility until that parent is shown. Selecting a hidden branch as the active
  assembly does not force it visible. Ancestors outside the displayed root still
  gate its visibility; show them from their assembly tree first.
- Keep native names/icons, indentation, selection, Edit context, scrolling and
  the Parts/History workflows. Root eye clicks do not change selection. Use native
  theme/palette drawing, with no fixed background color. Space toggles the eye.
- Retain existing occurrence/defining-parent ownership and active-component self
  settings. Root visibility belongs to its definition. Imported changes belong to
  the owning file. Condensed groups retain their existing aggregate toggle behavior.
  Hidden remains distinct from Excluded; the active assembly cannot become Excluded.

The native Qt proposal is companion session `27b30ea87ebf`, fingerprint
`2c645a58ba928820833e5ad1e1caf43a2911add8ee6ffdfd362cc9c59da9dbb6`.
Scope and freshness were verified; the owner's “implement the proposed assembly
tab visibility” is the chat approval. No companion approval state was changed.
See [direct screenshots and verification](../evidence/assembly-visibility-20261128/README.md).

## Copy part — naming-only workflow approved November 28, 2026

Owner revision: “for copy part, keep the right click menu as is. make the pop up
dialog just a naming dialog. all the rest is unnecessary. then implement”. This
authorizes the simplified prior proposal, with an independent editable copy as
previously selected by the owner.

In Parts, retain the proposed Copy part… entry after Add to active component… and
before Open in new window. Preserve all other menu groups and actions. The entry
operates on one part definition and is disabled for a multiple-part selection.
Assembly Copy/Paste remains the linked-instance workflow.

The modal Copy part dialog shows the read-only source label `Copying: <part name>`,
followed by New part name, Cancel and Create copy. The owner approved this native
preview on November 29, 2026 in chat (review `976d8e9663f1`). Render the source name
as plain text and wrap long names. Suggest
a unique source-name-plus-copy name, selected for replacement. Shared blank and
case-insensitive catalog conflict checks disable submission; actionable errors
appear only when needed and disappear after correction. Do not add destination
summaries, dependency lists, explanatory notes or an edit-in-isolation checkbox.

Create one independent editable definition in the current host file, with any
required independently copied definitions. Preserve repeated child relationships,
native history, parameters, materials and placements. Select the new definition
in Parts without placing it, entering isolation, changing the active component or
moving the camera. Existing assembly instances continue to use the original.
Cancel creates nothing. Revalidate host/source and transaction state at acceptance;
failures roll back the whole copy. Save uses the normal host-file workflow.
Saved copied features must recompute against their own component and saved inputs,
independently of which component is currently edited. Interactive input selection
continues to enforce the edited-component boundary.

The naming-only native Qt proposal was rendered before implementation in companion
session `22ac5eca1550`, fingerprint
`5e445f2c60cc60628b18f31bf3ff6964c96e63536637013e385887d9224f28f7`.
The owner's explicit revision-and-implementation instruction above is the chat
authorization; no companion approval state was changed. See
[direct screenshots and delivery evidence](../evidence/part-copy-20261128/README.md).

## Combined Fillet & Chamfer editing — approved November 28, 2026

New combined dress-ups reopen the shared task from History, with their source
solid, edge/face references, all-edge choice, operation and dimension drafts.
Changing Fillet to Chamfer retains feature identity and downstream references.
An existing native Fillet or Chamfer still opens its native editor. Clear in the
task releases the inferred solid so the owner can pick another eligible solid;
History and viewport picks use the established collector gestures. See
[delivery evidence](../evidence/fillet-chamfer-20261128/README.md).

## Combined Helix history — approved November 28, 2026

New Plus Helix features use the shared operation suffix and yellow New/Add or red
Subtract glyph. Sheets display `(new surface)`. Double-click reopens the combined
Helix task with saved settings, profile and axis references. Editing retains the
feature identity and downstream links. Existing native Helix features retain
their native editor. See [delivery evidence](../evidence/helix-20261128/README.md).

## Opening and activation camera stability — corrected November 27, 2026

Ordinary component activation preserves the current camera. Opening an additional
isolated component view fits its geometry in one transition. Opening a Plus file
restores its saved camera without a second automatic zoom. A new camera operation
supersedes an older animation; normal navigation animation preferences remain in
effect. Screen-sized coordinate graphics do not drive fit bounds, but retain
their visibility, rendering and picking behavior. See
[verification](../evidence/camera-transitions-20261127/README.md).

## History modeling operation display — approved November 27, 2026

Modeling feature icons use **yellow for both New and Add**, and **red for Subtract**.
This owner correction supersedes the earlier blue/green/red proposal. Retain the
recognizable tool glyph, shading and outlines; keep normal row text color.
Append the saved operation as a display-only suffix: `extrude001 (new body)`,
`extrude002 (add)`, `extrude003 (subtract)`. New sheets use `(new surface)`.

Apply to Plus Extrude, Revolve, Loft and Thicken and explicitly supported native
modeling equivalents. Classify native additive features using their preceding
solid, not their name. Refresh when operation/output or custom label changes.
Do not alter stored Label/Name, source icons, toolbar icons or reference identities.
Coordinates, sketches and features without a supported operation retain their
presentation. History editing, selection, eyes, menus and reorder retain their
existing behavior. See [delivery evidence](../evidence/history-operations-20261127/README.md).

## Assembly visibility eyes and row text — approved November 27, 2026

The root-eye and force-visible rules from this approval are superseded by
[the November 28 assembly visibility workflow](#assembly-visibility-and-permanent-root-expansion--approved-november-28-2026).
The root now has an eye and may be hidden; choosing a hidden assembly does not
expose its branch. Excluded remains unavailable for the active assembly.

Children have an inline eye after the native expand/collapse triangle and before
the component icon. The eye follows tree indentation; only assemblies have branch
triangles. Condensed instance groups use a mixed state when needed and toggle all
members in one Undo transaction. Excluded instances must change Part Type before
they can be shown. Eye clicks preserve selection, Edit context and tree expansion.
Nested/imported children update their actual defining parent's file. Visibility
uses the existing saved display metadata, including its shared-definition scope.

Children displayed under an isolated/unplaced assembly use normal text rather than
the grey reserved for file occurrences outside the edited definition.
See [delivery evidence](../evidence/assembly-selection-20261127/README.md).

## Active part on opening a one-part file — November 27, 2026

Opening a file with exactly one local component definition makes that component
the active Edit part and populates its History. Use its sole occurrence when
unambiguous; an unplaced definition or a repeated definition opens in definition
isolation without adding an occurrence or arbitrarily choosing a placement.
Imported catalogs and feature/Body objects do not count as extra local parts.

Apply this initialization to normal opening, recovered-file opening and the
Parts sub-file menu's Open file in new window. Hidden imports do not change the
host's active part. Preserve the current Components tab, native document data,
Undo and active-assembly rules. Do not reapply the default on refresh or override
an explicit file-level Edit in an already-open view. A valid saved active-part
bookmark takes precedence over these defaults. Save the exact occurrence or
isolated definition/assembly context and restore it when opening the file, including
multi-part files. Missing or invalid bookmarks use the safe default above; saved
navigation does not create geometry dependencies or Undo records. See
[persistence verification](../evidence/mesh-settings-delivery-20261127/README.md).
See [correction evidence](../evidence/single-part-open-20261127/README.md).

## Reference image History — approved November 27, 2026

Reference images belong to the active component's History, including when that
component is edited through an imported-file occurrence. Double-click or Edit
reference image opens the same populated task used for creation. The context menu
offers Edit reference image, Rename, Hide/Show, and Delete. Visibility and deletion use
native Undo in the defining file. Plane dependencies participate in History order.
See the [reference image workflow](TASK_PANEL.md#reference-image--approved-november-27-2026).

## History Appearance — approved November 27, 2026

History's part header retains Rename and adds Appearance. Its right-click action
preserves the bodies/faces selected before the click; an empty selection stays empty.
Geometric feature rows offer Appearance with exactly that feature preselected,
including older Body features. Do not substitute the current Body tip. Sketches,
origins and coordinate groups without editable surface/mesh geometry have no such
action. Opening Appearance does not change visibility, active component/assembly,
the selected Components tab or document Undo state.

The owner approved companion `f336305f1145` with “approved. implement the history
appearance menu and the face highlighting correction”. The reviewed fingerprint
was `a8aa6bf2633e54f4940909a0c4f73313872a6f994870ca30cf04deb893ce938b`.
Direct screenshots were approved in chat; companion approval state was not edited.
See [delivery evidence](../evidence/history-appearance-20261127/README.md).

## Assembly edit modes and default assembly — approved November 27, 2026

Parts and Assembly component menus offer **Edit within assembly** and **Edit in
isolation**. Within assembly preserves surrounding components and the exact chosen
occurrence; isolation shows the selected component and its descendants. The
December 4 activation rule supersedes disabling Within assembly for outside Parts
entries: selecting it promotes the part after the one-time notice. Double-click
on an assembly member uses within-assembly editing. Condensed groups edit their
representative occurrence without expanding or acquiring disclosure arrows.
Unplaced and imported assembly anchors preserve their native child coordinate frame.
A loaded, unimported assembly is edited in its defining file without importing it.

With no valid saved/manual assembly choice, a file containing exactly one local
component definition automatically uses it as its active assembly. Bodies, native
feature history and imported catalogs do not count as additional local components.
Valid saved/manual choices win; empty/stale cached choices are reconsidered. The
existing file bookmark persists this choice on save. Edit context, selected tab,
tree expansion, model visibility and Undo remain independent of assembly navigation.

These approved rules replace the earlier generic Edit menu item and supersede the
historical pending-preview statements below.

## Appearance and Parts context menu — November 27, 2026

Owner approved implementation of the reviewed Appearance task workflow. Component
rows in Parts use these groups, with separators before, between, and after them:

1. Edit; Make active assembly; Add to active component; Open in new window; Rename.
2. Appearance; Part Type; Visibility.
3. Import; Export.

Appearance opens the shared task described in TASK_PANEL.md. Right-clicking the
component preserves eligible faces previously selected in the viewport. Part Type
and Visibility retain their existing ownership restrictions and are disabled when
the current edit context cannot change them. Other tree menus retain their behavior.

The separately previewed navigation/tab retention and saved active-assembly changes
are not included in this appearance implementation approval.

## Imported meshes in History — November 26, 2026

Owner clarification: a mesh imported into a part is an item in that part's History.
File > Import and Mesh > Import Mesh must attach native mesh features to the active
edited component, including child and externally defined components. Keep mesh
data intact; importing a mesh does not create a component definition or occurrence.
Parts, Assembly and History must remain available after import. Undo/Redo includes
ownership, and cancellation or a failed reader must not leave orphan objects.
Use the existing History row, native mesh icon, selection and visibility behavior.
See [bug repair and verification](../evidence/mesh-import-20261126/README.md).

## Component terminology — owner clarification, November 25, 2026

**Component** is the general entity. A component can serve as a **part**, an
**assembly**, or **both**. A part provides modeled geometry; an assembly contains
child components. A component may contain both its own geometry and child
components, although combining these roles is not recommended. Mixed components
remain supported.

The owner clarified that the terminology may have been reversed in the November 24
discussion. Use this definition when interpreting those messages and in future
project guidance. Existing approved behavior and UI labels remain in effect.
See [the owner statement](EVIDENCE_AND_DECISIONS.md#component-terminology--november-25-2026).

## Classic and Plus file formats — November 25, 2026

The owner selected icon option **B**: a green plus with white outline over the
lower-right of the existing FreeCAD artwork. FreeCAD Plus and `.cadprt` share this
icon, including file/catalog rows and the desktop shortcut. Classic `.FCStd` keeps
its existing association and icon. The November 26 refinement adds the matching
white outer border; see the [current icon specification](TOOLBARS_AND_BUTTONS.md#freecad-plus-application-and-file-icon--november-26-2026).

The owner approved implementation with "implement file extensions and conversions".
**FreeCAD Plus document** uses `.cadprt`; **FreeCAD Classic document** uses `.FCStd`.
Format follows document content, independently of Classic/Plus presentation mode.
Open and Plus Import default to a combined **FreeCAD documents (*.cadprt *.FCStd)**
filter, so both types are visible together. The component import/Add existing source
chooser uses the same combined default. Separate format filters and other geometry
importers remain available. Save,
Save As, Save Copy, Save All and save-on-close use the document's native extension.
A mismatched native suffix is corrected for a new filename; ordinary Save cannot
overwrite a mismatched-format filename. Extension preferences cannot disable this
distinction.

Opening Classic offers **Convert and open**, **Open Classic**, or Cancel. Conversion
chooses a separate new `.cadprt`, preserves supported editable content, and leaves
the original `.FCStd` unchanged. It reads the saved source rather than unsaved live
edits. Existing destinations are not replaced. Unsupported structures show an
explicit error; do not silently flatten them into dumb geometry. Open Classic
remains available for ordinary native editing/saving.

Parts import offers both types, with **Convert and import** for Classic. Add
Component > Add existing > Open file offers **Convert and select parts**. Conversion
alone does not place children or change Edit/active assembly. Component export
remains independent editable `.cadprt` output only. Previously mislabelled Plus
content in `.FCStd` offers **Save .cadprt copy**; repair preserves the original,
uses a new document identity, and retains external links even in another directory.
Owner correction November 25: conversion/repair dialogs use the ordinary pointer
while waiting for a choice, including destination browsing. Busy starts only when
the user accepts conversion or **Save .cadprt copy**, and ends on completion or
error. Cancel and errors must leave no lingering busy cursor.
See [approval and acceptance evidence](../evidence/file-formats-20261125/README.md).

## Opening versioned files — November 29, 2026

Owner decision: differently named versions such as v02 and v03 may be open
simultaneously even when their saved internal document IDs match. Two files with
the same filename may not be open simultaneously, including from different
folders; compare filenames case-insensitively. Opening the identical path reuses
the existing document. Duplicate part names across unrelated open files are
allowed; importing still requires unique names within the destination catalog.
Do not alter source files or replace one revision with another when opening.
See [implemented behavior and checks](../evidence/versioned-files-20261129/README.md).

## Clone from direct children — November 25, 2026

Owner refinement: **only whole objects** can be cloned. Default result labels are
lowercase `cloned body`, `cloned surface`, `cloned sketch`, `cloned plane`, according
to geometry type. Do not reuse the child's source label as the result's default.
These geometry labels do not create or rename component definitions.

To obtain a face from child geometry, clone the whole body first, then use the
separate **Extract geometry** operation in the parent. A selected face becomes an
`extracted surface`; the cloned body remains. There is no face/edge/vertex Clone
mode and no implicit extraction during Clone. Source history remains in the child.

The owner renewed **“implement the clone and extract geometry workflow”** after
these native proposals. Modeling > Other contains **Clone** and **Extract geometry**.
Clone uses one whole-object collector and a direct-child occurrence browser. Extract
uses a face collector on parent-owned geometry. Both use the same form for creation
and History editing; editing replaces one result's source in place. Source/result
columns, Remove/Delete/Clear, click-add/Shift-click-remove and preview controls follow
the shared collector pattern. Cancel leaves the model and Undo history unchanged;
OK creates the selected results in one owning-file Undo step.

Reference children may supply Clone inputs. Excluded children cannot supply new
inputs. In independent part files Excluded freezes the last good promoted result
and keeps the source identity for later reconnection. While connected, source
edits and the chosen occurrence's placement update the parent result. A missing
or replaced source produces an explicit repair error, never label-based reassignment.
Default duplicate result names receive a numeric suffix. Recompute on update controls
the temporary preview; saved results remain associative. Extract creates one separate
`extracted surface` per selected face; edge/point extraction is outside this workflow.
See [implementation and native checks](../evidence/clone-extract-20261125/README.md).

**Repair after a revision change · December 15, 2026**

If the selected revision no longer contains the recognized body, keep the
existing Clone and its last good shape. Report the missing input. Restore a
loaded Part Type first if needed, then edit that Clone in History. Use the
existing direct-child selector to choose its replacement body and confirm.
The same feature drives the downstream pattern, which recomputes with the
new geometry. Never guess from a matching display name.

The owner specifies one operation named **Clone**, without separate single-element
and whole-part modes. While editing a parent component, the user may choose
geometric objects (sketches, bodies, sheets and other geometry) owned by a **direct
child**. Do not traverse another component boundary: geometry owned by a child's
child is ineligible, even if visible in the parent view. Native feature/body
containers within the direct child are not themselves additional component levels.
Choose the source through its child occurrence so repeated instances retain the
correct placement relative to the parent. Selecting a component must not silently
flatten its descendant geometry.

Clone creates native, history-free geometry owned by the edited parent. The child's
source geometry and all its defining sketches, constraints and modeling operations
remain with the child; do not copy or relocate that construction history into the
parent. A sketch clone supplies its geometric result, not the child's driving
dimensions/constraint history. The parent's History records Clone and subsequent
parent-owned operations.

Parent feature operations may modify the cloned result and incorporate a cloned
body into another parent body, for example through Boolean or other applicable
modeling features. Clone alone does not merge bodies. Do not achieve this by
reparenting the original child body, moving the child's history, or directly editing
the child's definition from the parent. Downstream parent operations affect the
parent's result; editing the source child remains a separate shared-definition edit.

This is the newly specified workflow for the earlier **Add Reference Feature**
promotion prerequisite. That earlier name and undefined-task wording below are
superseded by **Clone** for this component workflow. The prerequisite of an explicit
parent-owned feature remains: ordinary parent modeling must not silently create a
clone or consume unpromoted Reference geometry. This does not rename unrelated
upstream Draft, Sketcher, PartDesign or BIM commands without a separate UI decision.

The earlier contract requires an owned, derived, linked result. Retain that source
association unless the owner explicitly requests a detached snapshot; "dumb"
geometry here means no transferred construction history. Source geometry and
child-placement changes recompute Clone in the
parent frame, then recompute parent operations; parent operations never write back
to the child. Missing sources or invalid downstream results must be reported, not
silently converted into detached geometry. The renewed implementation instruction
authorizes the prepared controls and these associative semantics.

## Shared instances and names — November 25, 2026

The owner clarified that a part name must be unique in an assembly: `part2`
denotes the same shared definition in every occurrence, including occurrences
in other assemblies and linked imports into another file. Editing its definition
edits that part wherever referenced. Occurrence placement is independent of
definition geometry. Naming uniqueness applies to distinct definitions; repeated
instances of the same definition retain the same name.

This supersedes the older rule below wherever it allowed distinct definitions
with equal names from different files to coexist in an assembly merely by showing
a filename qualifier. November 25 implementation enforces uniqueness across the
open file's full component catalog, including unused and transitively imported
definitions. Comparison ignores case and surrounding whitespace and normalizes
Unicode. Repeated instances/import paths of one identity remain valid. Loaded
reverse importers also constrain source edits; unrelated open files do not.
Use persistent definition identity for links, not display-name matching. Do not
silently merge unrelated source definitions because their names happen to match.
Conflicting imports and renames identify both files and require a source Rename
before retrying. No automatic source renaming. Older conflicting files remain
navigable for repair, but cannot be saved until conflicts are resolved. Undo and
restore remain intact; restored conflicts must be repaired before saving.
Independent export currently creates detached copies;
it must not be described as a shared linked import or globally synchronized edit.
Closed dependent files see saved source changes when reopened/refreshed; this
requirement does not imply rewriting every closed file at edit time.

The reiterated tree convention is retained: domestic definitions show `part_3`;
external definitions show `part_4 (file_name_A)`. Each nested row identifies its
actual defining file, including `part_7 (file_name_B)` and `part_8 (file_name_C)`
inside an imported subassembly. Suffixes identify origin, not a separate name
namespace. Closed importers are checked on reopening rather than rewritten when
their source changes. See [implementation evidence](../evidence/component-names-20261125/README.md).

The owner also asked about condensed/expanded instances, adding more instances,
and removing one instance without deleting the part. Source audit at
`e9297f7b4572540481d810f8bd997be25bb166e6` found:

- Assembly projection emits one row per native link, using the definition label.
  There is no repeated-instance grouping toggle or numbered occurrence label.
- Add Component > Add existing can add the same definition again; Assembly
  Copy/Paste creates more links. The existing picker has no quantity control.
- The custom Assembly menu has no explicit Remove instance action. Native Delete
  fallback is not verified as a safe occurrence-only workflow.
- Each link has its own placement; its linked definition is shared. Linked imports
  preserve the source definition. Export parts to file creates independent copies.

November 25: the owner's renewed **implement Condensed/expanded instances** request
authorizes the [prepared native layout](../evidence/instance-display-proposal-20261125/README.md).
The Assembly tab's Instances selector defaults to Expanded and remembers the user's
choice across files and restarts. Group repeated sibling links by definition
identity beneath their immediate parent, never by matching labels. Condensed
shows `part2 ×3`; Expanded shows `part2 (1)`, `part2 (2)`, `part2 (3)`. Numbers are
display ordinals, not persistent occurrence identifiers or definition renames.
Singletons retain their names; imported labels retain their source filename.
The November 27 corrections below supersede the original expandable collectors:
condensed groups remain folded without disclosure arrows. Use Expand instances
to restore original occurrence rows and their own constraint collectors. Groups
retain the complete context menu and have no visibility eye.
Switching modes preserves exact selection and existing subtree folds; selecting a
hidden occurrence keeps its group condensed until explicitly expanded. No definitions, placements, Edit/active
assembly state, or Undo entries change. Keep individual instances reachable for
placement, constraint and visibility actions. See
[implementation and verification](../evidence/instance-display-20261125/README.md).

Quantity creation and the separate Remove instance workflow are implemented below.
Remove instance must remove selected links only, preserve the shared
definition and other links, and handle dependent constraints explicitly in one
Undo operation. A condensed group must not ambiguously delete every instance.
Definition deletion remains a separate action. Editing the contents of a shared
subassembly (including removing its child link) changes every occurrence of that
subassembly; a unique variant is needed to change just one copy's contents.

## Parts Delete — approved December 8, 2026

Select one domestic part in Parts and press Delete to review deletion of that
definition, its owned geometry/history and all listed same-file incoming instances.
The confirmation lists assembly/instance rows, defaults to Cancel and requires
explicit Delete part. Cancel is unchanged; one Undo restores all removed objects.
External uses, nonstructural references, constraints/patterns, active Edit ancestry,
the chosen active assembly and pending tasks block deletion with actionable errors.
Imported parts must be opened in their defining file. Changed scope is re-reviewed.
Deleting a parent never follows its child links into shared child definitions.
Preserve other parts, placements, appearance, schemas and Assembly Remove instance.
Invalid/multiple Parts selections consume Delete without native fallback.
[Approval, scope, tests and delivery](../evidence/part-delete-20261208/README.md).

## Remove individual instances — approved November 25, 2026

**Owner-approved deletion warning · December 15, 2026**

Removing a child is a separate action from changing revisions or excluding
the child. List the affected parent Clone features and dependent patterns by
History name and type. Require **Also delete the listed features** before
enabling Remove instance. Preserve the source part, other placements, their
own clones and unrelated features. Keep Cancel as the default. Recheck the
list and blockers at acceptance. Remove only the confirmed features, their
dedicated containers, the instance and any confirmed constraints in one Undo
step. Other dependencies still block removal.

Owner also requested Remove individual instances. Its separate
[native review proposal](../evidence/instance-removal-proposal-20261125/README.md)
was authorized by the owner’s renewed implementation request: right-click one Assembly occurrence, Remove
instance, review parent/instance/remaining count, then remove the link in one Undo
step. The component definition and other links remain. Explicitly include listed
dependent constraints or leave removal disabled; unsupported references block
with actionable feedback. Cancel is the default.

Removing a child inside a shared parent changes that parent's assembly contents
everywhere, so acknowledge that scope explicitly. Removing a whole subassembly
occurrence preserves its definition and children. Protect active root/Edit ancestry,
collectors and definition rows; do not treat condensed groups as remove-all.
Assembly Delete uses this same scoped review and consumes Delete for ineligible
roots/groups/multiple selections, without native definition-deletion fallback.
Hidden, Reference and Excluded instances are eligible. Pattern-controlled members
defer to Edit instance pattern. Revalidate document/view, Edit/assembly context,
owning file, exact link identity, sibling counts and dependency details at acceptance.
Unsupported geometry, expression, loaded external references or dependents of listed
constraints block removal. Preserve selection outside the removed route and prevent
solver-driven motion during this transaction. Implemented and installed; see
[acceptance](../evidence/instance-removal-20261125/README.md).

## Instance quantities and patterns — approved November 25, 2026

Owner requested creation of several instances at once, including patterns.
The [native workflow proposal](../evidence/instance-quantity-proposal-20261125/README.md)
was authorized by the owner’s renewed implementation instruction. Add existing keeps its navigator, then opens
Create instances with Quantity, Linear, Grid or Circular arrangement. Add new
creates one shared definition and the requested instances; New Component remains
the separate definition-creation command. Counts are per selected definition,
include the first new placement, and exclude existing links.

Quantity places independent links at the entered parent-relative position.
Patterns expose spacing/directions or center/axis/radius/angle/orientation, show
the total and preview, and save editable parameters in the destination component.
Edit instance pattern reopens the same controls. Preserve surviving link identities
and explicitly block removal of referenced members. One Undo step, unchanged Cancel,
recursive nesting guards and the fixed active assembly are required. Pattern members
cannot be moved or newly constrained independently; use Edit instance pattern.
Directions can use parent axes or native straight-edge/axis references; Linear also
accepts a typed vector. The operation supports at most 10,000 new links total.
Implemented and installed; see [acceptance](../evidence/instance-quantity-20261125/README.md).
Condensed/expanded display and name enforcement were delivered separately;
Remove instance is implemented in its separate workflow above.

## Fixed active assembly — November 25, 2026

The owner reiterated that the active assembly automatically becomes the locked
component and that every child is positioned relative to its immediate parent.
The active assembly supplies the fixed global frame for that assembly context;
it cannot be moved by Move Components while it is the active root. No child needs
to be grounded merely to establish that frame. Selecting a different active
assembly must not rewrite saved child placements or ground another child.
An assembly can still be positioned as a child within a different parent assembly.
Edit context and active assembly remain separate choices.

The owner approved implementation of the reviewed [Move Components](TASK_PANEL.md#move-components)
workflow on November 25. Assembly has a compact Move Components button beside its
selector, and child occurrence context menus offer the same task. Implementation
and native verification are tracked in [delivery evidence](../evidence/move-components-20261125/README.md).

## Responsive tab widths — November 25, 2026

Owner-approved native preview: Parts, Assembly and History shrink together with
the panel, using a common minimum that fits the longest label in normal and bold
selected states, with only native text-edge spacing. Their common maximum remains
the existing padded width. Keep the tabs left aligned and do not stretch beyond
that maximum. Native scroll arrows are needed only below the combined text-fit
minimum. This refines the earlier equal-width/padding approval; it does not change
tab labels, heights, styling, navigation or component workflows.

The owner approved the wide/medium/minimum screenshots with **"approved. implement"**.
See [native sizing and delivery evidence](../evidence/responsive-tabs-20261125/README.md).

## Transfer sets of parts — November 25, 2026

The owner renewed the previously cancelled import/export request and approved the
native dialog screenshots with **"approved. implement"**. This approval supersedes
the earlier cancellation for this scope.

**Add Component > Add existing** keeps its always-open dropdown and adds **Open
file…** plus checkboxes for multiple parts. Current-file parts appear directly;
other loaded `.cadprt` files are collapsed groups with eligible-part selection.
Component counts and blocked self/ancestor rows remain. Add the selected parts as
linked children at the edited component's origin in one Undo operation, including
necessary catalog imports. Preserve Edit, active assembly, source identities and
the separate Add new/New Component behavior. Opening a source alone places nothing;
Cancel closes only unused files opened by this chooser. Both files must already be
saved for external linking; never save a source implicitly.

In **Parts**, select one or more part rows and right-click **Export parts to file…**.
The dialog reviews the selected parts and component counts, then chooses a new
`.cadprt` filename. Export independent editable definitions with their complete child
graphs, history, expressions, display/reference states and assembly constraints.
Copy shared child definitions once; distinct definitions with conflicting labels
receive unique destination labels. Place each explicitly selected definition once
in the output file, using its local component frame. Source files and placements
remain unchanged, as do the current Edit and active-assembly contexts.

Do not replace an existing output file or append into one. Validate and finish the
new native archive before publishing it; remove temporary output on failure. Export
must have no remaining source-file dependencies. File > Import for `.cadprt` uses
the existing catalog-only import service; geometry-only File > Export is unchanged.

See [approval, implementation and runtime evidence](../evidence/part-transfer-20261125/README.md).

## Assembly constraints and padded tabs — November 25, 2026

Every part with assembly constraints has an **Assembly constraints** collector as
its first child in Assembly, before its component instances. This applies at every
nesting level and to every occurrence of a shared subassembly. Each collector lists
only its owning part's constraints. It appears when the first constraint is added,
starts collapsed, retains the user's expansion through refresh, and disappears when
the last constraint is deleted. Constraint rows support double-click/Edit and Delete.

The selected active assembly supplies the global reference frame for its assembly
operations. Its origin and own geometry remain fixed; no child must be anchored to
begin. Subassemblies retain their own local frames and constraints. Choosing another
active assembly changes navigation/operation context without rewriting stored
placements or changing the independently edited component. This supersedes older
wording that made the internal file container the user's assembly reference frame.

Parts, Assembly and History have equal widths with extra horizontal label padding.
The tab group is left aligned and does not stretch to fill the panel. Preserve native
tab height, styling, navigation and scrolling when the panel becomes narrow.

Owner approved the collector preview, clarified that every constrained subcomponent
needs its own collector, and then said **"approved, implement"**. The additional tab
preview was separately approved with **"Approve this tab layout"**. On November 25
the owner cancelled the separate file import/export request and directed continuation
of constraints. See [approval, native screenshots and verification](../evidence/assembly-constraints-20261125/README.md).

## Add Component — November 24, 2026

Owner-approved: **Add Component** in the Plus Assembly tools always opens a dropdown
with **Add existing** and **Add new**, including clicks on the main icon. It never
repeats the last choice. Add existing opens the part navigator with component counts,
current defining-file parts and collapsed groups for other loaded component files.
Add new opens a separate name/create dialog. There are no mode tabs in these dialogs.

Both paths target the active (edited) component. The November 26 contract below
adds assembly containment confirmation and the Parts context-menu entry.
Keep that parent in Edit. New Assembly is removed from the Plus Assembly
tools; the active-assembly selector remains. Standalone **New Component** retains
its existing definition-only creation and activation behavior, without placement.
Add new creates a definition and a child instance together; it is a different action.

Block self-reference and any direct/indirect parent-child cycle, including through
Reference/Excluded links, and block circular file dependencies. Recheck context and
eligibility at acceptance. Cancel and validation failures leave the graph unchanged.
Undo removes an entire addition, including its new definition or required catalog
import. Loaded external sources retain their defining-file identity; required files
must be saved before importing, without implicit saves.

Approved in chat: "Approved. Implement" after the revised always-open dropdown and
explicit distinction from New Component. See
[preview and native evidence](../evidence/add-component-20261124/README.md).

## Active-component additions and placement display — November 26, 2026

Owner approved the revised direct screenshots with “all approved. implement”.
Assembly Add existing/Add new always target the active component, including the
top level or a child of the active assembly. Parts > Add to active component… uses
the selected part definitions as sources and opens the existing instance task.
Selection does not change the destination. Multiple selected parts share one Undo.

If the active component is outside the active assembly, offer **Make active assembly
and add** or **Cancel**. Cancel is the default and changes nothing. Acceptance makes
the active component the assembly root, retains Edit, and continues adding. Nested
membership follows shared component definitions, including external children;
adding to a shared parent affects its occurrences as before. Keep cycle, saved-file,
identity, transaction and stale-context protections.

During placement, follow the current native draw style and update when the style
buttons are clicked. Preserve source colors. Normally opaque faces are 50%
transparent; retain greater source transparency. Do not change saved source
materials, visibility or geometry. Preview toggling and Cancel remove only the
temporary scene. The subsequently approved [Hidden line correction](TOOLBARS_AND_BUTTONS.md#save-all-and-hidden-line--approved-november-26-2026)
removes the native triangulation artifact, which also affected ordinary geometry.

See [implementation and verification](../evidence/placement-workflow-20261126/README.md).

## Active assembly — November 24, 2026

Owner-approved revised preview: the visible tabs are **Parts**, **Assembly** and
**History**. Assembly has a button showing the current assembly and opening its
selector. Right-click a definition in Parts and choose **Make active assembly**
to make that part the sole top-level Assembly row. Its children are component
instances. The file name is no longer an assembly or pinned tree root.

The selector lists all domestic parts from the current file directly, with a
**Components** count beside each. Other loaded component files are expandable
groups, collapsed by default, containing all their parts and counts. Counts include
every nested instance, including repeats and hidden components, excluding Reference
and Excluded branches. Select a part and press **Make active assembly**; Cancel
preserves the choice. Do not add count sorting or a default-assembly setting.

Assembly selection and component Edit are separate. Double-clicking a component
edits it and shows History without changing the selected assembly. Unused parts
remain in Parts and can be selected as assemblies; editing them does not append
temporary rows to Assembly. The approved History component heading and Rename
remain unchanged. This supersedes the older file-root and temporary-unused-row
requirements below. It does not change stored membership, placement or geometry.

Approved in chat: "Approved" after the revised selector preview. See
[preview and implementation evidence](../evidence/active-assembly-20261124/README.md).

## Active component in History — November 24, 2026

Owner-approved: show the active component as History's first row, above Coordinate
System. In this tab only, its native icon and name start at the far left, above the
history items' visibility eyes. Use the existing active bold/highlight treatment.
The component row has no visibility eye and cannot be hidden or reordered here.
Right-click anywhere on that row, including its far-left icon, to Rename using
the existing shared-definition dialog. Renaming updates all instances, supports
Undo/Redo and save/reopen, and retains the current component/occurrence context.
Cancel and invalid names retain the previous name. File-only History has no
component heading. Feature eyes/editing and coordinate graphics retain their
existing behavior. The active-assembly update above subsequently renames the other tabs.

Approved in chat: "Approved implement and also make sure that the user is able to
right click the part row and rename it" following the requested left alignment.
[Preview identity, direct screenshots and implementation evidence](../evidence/history-component-20261124/README.md).

## New component navigation — November 23, 2026

Owner approved that creating a component activates the new part and selects
Components > History. See [approved preview and implementation scope](../evidence/new-component-preview-20261123/README.md).
Creation ownership and instance counts retain their existing contracts.

Owner correction: after activating the newly created component and opening History,
clear all selection. The component stays active for editing; Coordinate System and
other rows must not remain selected. This permits the approved idle geometry tasks
to appear. Apply to New File, New Component and creation in an empty file; do not
clear subsequent user selections with a delayed callback.

Status: owner-intent specification, reconstructed 2026-10-10. **Only the confirmed requirements are authoritative.** Material headed **Needs owner confirmation** is preserved for review and must not be treated as an approved change. The current application, agent-written specifications and implementation reports do not establish owner approval. Newer explicit owner decisions supersede older decisions on the same subject. See [evidence and unresolved decisions](EVIDENCE_AND_DECISIONS.md).

Implementation planning and acceptance are owned by the [Group 1 roadmap](../DEVELOPMENT_ROADMAP.md#group-1--component-panel-and-document-structure) and [component contract](../ARCHITECTURE.md). The G1.6a opt-in panel foundation and preceding hierarchy/external-definition services do not establish completion of this panel or approve any deferred UI detail. Domestic and external unused-model editing have bounded native-build validation. Component file tabs have bounded development-build acceptance recorded in WORK_STATE. Linked-instance Copy/Paste is a separate increment tracked there and in the [clipboard contract](../ARCHITECTURE.md#linked-instance-clipboard-g16c2); its selected-parent destination/local-placement convention is an announced implementation choice, not a recovered owner decision. Move Components foundation/Translate is implemented with acceptance tracked in WORK_STATE and the [movement contract](../ARCHITECTURE.md#move-components-foundation-and-translate-g16c3). Rotate extends that shared task with its [located-axis/pivot contract](../ARCHITECTURE.md#rotate-g16c4); acceptance is recorded in WORK_STATE. The November 25 approved workflow adds the remaining movement methods; pending panel actions stay in Group 1. Implementation boundaries and remaining unused-model/action work are recorded in the linked roadmap and contract. Import/storage/copy services are available to the later panel; their existence does not establish a finished Add Component dialog or placement-selection checklist. Conversion support and its tested boundaries are recorded in the component contract; the legacy-file requirements below remain the intended full behavior.

## Scope boundary: panel behavior and launched operations

Owner-approved November 22, 2026: an Extrude target chosen from History remains
displayed as a selected solid even while its eye is off. The temporary task display
does not change the eye's persistent visibility intent. Eyes remain usable and
source-owned. See [Extrude target display and colors](TASK_PANEL.md#extrude-selected-targets-and-validity-colors--november-22-2026).

Owner-approved November 22, 2026: entering native sketch drawing/editing hides
the component Coordinate System temporarily. History eyes reflect this display
and remain usable. Exit restores saved visibility except for explicit eye choices,
which retain native task transactions. Plane-selection visibility and Sketcher's
own drawing axes remain available. See
[sketch coordinate visibility](TASK_PANEL.md#sketch-coordinate-system-visibility--november-22-2026).

Owner-approved November 22, 2026: entering part-feature creation/edit temporarily
selects History. Finishing or cancelling restores the tab selected before the task,
including Models, Part Tree or History. New Sketch placement-to-drawing is one
continuous task. Users may browse tabs during it; refreshes must not force History
again. Scope restoration to the originating panel/view and clean up abandoned or
closed tasks. This temporary behavior does not replace component Edit navigation.
See [feature-task interaction requirements](TASK_PANEL.md#sketch-dimensions-and-feature-task-history--november-22-2026).

The owner clarified that an operation is not Component Panel implementation merely
because it is conveniently offered by right-click. This panel owns its tabs, tree
and History presentation, component/document structure, selection/Edit context,
component windows, structural instance actions and appropriate menu access.
The behavior of Move Components (including Point to Point) belongs to
[TASK_PANEL.md](TASK_PANEL.md#move-components). Panel acceptance checks that the
entry opens the intended task with the correct selection/context; it does not require
implementing every workflow in that task. Operation completion is not a Group 1 gate.

## Confirmed requirements

### History drag ordering and corrected invalid moves — November 23, 2026

The fundamental Coordinate System must always be first; its native subtree is fixed.
All defining inputs precede their consumers, directly and transitively. For example,
a custom datum plane precedes the sketch placed on it, and that sketch precedes its
Extrude/Revolve. Allow feature rows to be clicked and dragged into valid order.

If an input is dropped after a dependent, move it immediately before its first
dependent in History, then display a popup stating that it cannot be moved after
that dependent. Name the moved feature and blocking dependent, and explain the
corrected position. Conversely, a dependent cannot move before its required inputs;
place it after the latest required predecessor and explain the correction. A valid
independent move needs no popup. Preserve unaffected row order, visibility controls,
selection/edit behavior and native geometry/reference identity.

Owner approved implementation together with Plane/Sketch placement. Installed History
supports one feature per drag, dependency-safe correction and the naming popup.
The preferred order persists with the source component and supports Undo/Redo and
save/reopen; it does not rewrite native feature links or ownership. Reordering requires
finishing any active feature task/transaction. Stale or cross-context drags are rejected.
This does not approve every archived drag/reorder behavior. See
[implementation evidence](../evidence/plane-history-20261123/README.md), including the
documented limitation of OS mouse verification in this session.

### Strict sequential feature History — November 22, 2026

Owner decision: sketches remain predecessors of the Extrude/Revolve or other feature
that uses them, and must never be reorderable after a consuming feature. Modeling is
strictly sequential. History must express feature/input sequence across backend Body
containers; flattening each Body ahead of later component sketches is incorrect.
Apply the same predecessor rule to other feature inputs. New features follow their
inputs; editing must not introduce forward or cyclic dependencies. Any eventual
reordering must preserve direct and transitive predecessor/dependent order.

This confirms the dependency restriction, not every interaction in the historical
D2864 reordering proposal. The November 23 decision above now authorizes and
implements single-feature History drag reordering within these constraints.
The owner approved the [native ordering preview](../evidence/sequential-history-preview-20261122/README.md)
and implementation with "approved, implement strict sequential history and prevent
sketches or other inputs from being ordered after the features that use them".
Source/build/install acceptance lives in WORK_STATE.

### Persistent base coordinate system — November 23, 2026

The owner approved protecting the base coordinate system created with every part.
Its Coordinate System, native Origin point, axes and planes cannot be deleted
individually, including through History. Visibility controls remain usable. Keep
the existing native objects and identities; do not replace them after deletion.
Normal deletion of the owning component, Undo/Redo and cancellation still work.
User-created datum geometry remains deletable. Existing saved component files
receive the same protection without migration.

See [implementation evidence](../evidence/target-coordinate-20261123/README.md).

### History coordinate icons and initial expansion — November 22, 2026

Owner request: Axes and Planes groups use the same native icons as their respective
children, replacing folder icons. Coordinate System and its descendants start collapsed.
Apply the collapse default when creating their History rows; ordinary refreshes retain
the user's later expand/collapse choices. Preserve visibility eyes, geometry visibility,
labels, source ownership and the other tabs. The owner approved the direct native
[preview](../evidence/history-icons-preview-20261122/README.md) with "implement".
Installed acceptance is recorded in
[WORK_STATE](../WORK_STATE.md#history-coordinate-icons-and-collapsed-defaults--november-22-2026).

### Component, definition and instance

A component serves as both a part and an assembly: it can contain its own sketches, operations/features and other geometry, and linked instances of child components. Models holds definitions; Part Tree holds placed instances. Repeated instances share their definition. Core Bodies are background implementation objects, not objects the user must create, activate or manage independently. The user works with sketches, operations/features and geometry. [Current owner direction](EVIDENCE_AND_DECISIONS.md#current)

### File root and new files

New File creates a domestic **Part001** definition, places one instance beneath the file, and enters Edit for Part001. Part001 is an ordinary component that may be renamed, removed or deleted. An empty file is valid. The November 24 active-assembly decision supersedes C09's pinned filename row: the selected part is now the Assembly root. The native file container remains internal. [C09](EVIDENCE_AND_DECISIONS.md#c09)

The file owns a fixed Origin and three origin planes defining global coordinates. Its History shows only these, with visibility controls. File-level assembly relationships and placement controls are managed in Part Tree. Sketches, features and modeling geometry must belong to a component. Starting a modeling command while editing the file requires the user to explicitly edit or create a component; do not silently choose one. Existing files gain the file container without another Part001 or changes to existing names, geometry, placements or references. [C09](EVIDENCE_AND_DECISIONS.md#c09)

### Models tab and storage

List domestic definitions first, followed by expandable imported-file groups containing all definitions from each file. Include nested imported files: the later multi-level requirement replaces the earlier single-level outline. Importing a file populates Models; it does not place the entire file in Part Tree. Unused definitions remain available. [C09](EVIDENCE_AND_DECISIONS.md#c09)

The Models **Import Models from File** action imports a saved component catalog
into the file owning the edited definition, including while editing an external
component. It keeps the editing tab/context and creates no placed instances.
The menu placement and label are implementation choices for C09's confirmed
import behavior, not a recovered exact owner layout. The chooser states the target
file. See the [import contract](../ARCHITECTURE.md#models-file-import-g16c6).

**New Part creates a definition without placing an instance.** Placement in Part
Tree remains a separate action. The November 23 owner update now activates the new
definition for editing and selects History automatically, superseding the former
requirement to preserve the previous editing context after creation.

New Component allows storage in the current defining file, a new external file, or an existing external file such as Hardware. Use **domestic** and **external** terminology. The historical C09 rule allowed equal names in different files as distinct definitions, qualified as **M3 screw (Hardware)**. The [November 25 shared-name clarification](#shared-instances-and-names--november-25-2026) supersedes that allowance within an assembly. Filename qualifiers may communicate source, but cannot resolve a conflicting part identity. Do not silently substitute a domestic definition for an external one with the same name. [C09](EVIDENCE_AND_DECISIONS.md#c09)

Editing an external definition edits and saves its defining file. Other files using it receive the saved change when reopened. Child components must come from the active definition's own file or from files imported into that defining file. An external Hardware component cannot simply acquire a component from the importing assembly's domestic list. Edit Hardware and import the required file there first. Immediately flag and block circular file references and circular component nesting. [C09](EVIDENCE_AND_DECISIONS.md#c09)

Copying between domestic and external storage creates an independent definition; it is not an identity-preserving move. When copying an external definition to domestic storage, prompt the user to choose placements to replace with the new copy. The original external definition remains independently usable. Exact checklist defaults and cancellation behavior have not been confirmed by the accessible owner messages. [C09](EVIDENCE_AND_DECISIONS.md#c09)

### Edit, selection and component tabs

Use **Edit** as the UI term for making a component active. Double-click or context-menu Edit in Models or Part Tree edits the chosen component in the **current file tab** and shows its History. A single click selects only, including on the file row. Double-click activation must work reliably. [C09](EVIDENCE_AND_DECISIONS.md#c09), [C10](EVIDENCE_AND_DECISIONS.md#c10)

Show the active definition in bold with the configured active-item fill color in Models and on **all its Part Tree occurrences**. Keep a separate selection indicator on the occurrence used to enter Edit. Editing a definition from Models reuses its last edited occurrence in that tab, otherwise its first occurrence in Part Tree. [C09](EVIDENCE_AND_DECISIONS.md#c09)

**Open in new window**, offered by right-click in both tabs, opens a new file tab for the component. Ordinary Edit must not open that tab automatically. Viewport context display is specified once in [Model View Window](MODEL_VIEW_WINDOW.md#component-editing-display). [C09](EVIDENCE_AND_DECISIONS.md#c09)

### Editing an unused model

The December 4 activation decision supersedes the November 24 retained-root rule.
Activating an unused definition from Parts also makes it the active assembly, with
the approved one-time notice when replacing another assembly. Existing isolated
viewport editing and display restoration remain. Saving retains definition edits
and navigation bookmarks, not temporary display state. No unused tree instance is
created. [C09](EVIDENCE_AND_DECISIONS.md#c09)

### Part Type and visibility

#### Direct-child Part Type and loading

**Owner clarification, December 28, 2026.** The development copy implements
the direct-child rule. It supersedes the earlier inheritance preview and
the self-display proposal below. The development copy uses **Empty** for the earlier Excluded choice.

Drive assembly contains Gearbox. Gearbox contains Shaft. **Gearbox owns the
single Part Type setting for its Shaft child.** Drive assembly reads that same
choice through Gearbox. It has no separate Shaft override. Drive assembly's
choice for Gearbox applies to Gearbox's own content. It does not replace
Gearbox's choice for Shaft. Components have no saved Part Type for themselves.

Save the relationship in the direct owner's definition. All instances of
that definition use it. Editing an ancestor or reopening the assembly must
neither copy nor rewrite it. Keep the existing Bodies Only default for new
child relationships. The active component has its normal full editing view.

Assume both branches are shown, no layer filtering applies, and the required
geometry is available except for Empty. These columns describe Shaft only.

| Gearbox → Shaft | Drive assembly active | Gearbox active |
| --- | --- | --- |
| Full Component | All Shaft geometry | All Shaft geometry |
| Bodies Only | Shaft solids and sheet bodies only | Shaft solids and sheet bodies only |
| Reference | Nothing visible | All Shaft geometry |
| Empty | Nothing visible, unloaded | Nothing visible, unloaded |

Bodies Only hides the component's own sketches, datum and origin planes,
axes, reference images and other construction geometry. Only solid and
sheet bodies pass the filter. Verify using a Gearbox and Shaft that each own
a visible plane, sketch and body. With Gearbox on Bodies Only and Shaft on
Full Component, only Shaft's plane and sketch appear. Switching Shaft to
Bodies Only removes those too. Neither change alters the saved visibility
of any feature. A hidden or Empty branch still blocks its descendants.

Reference depends on the exact active owner. Switching from Gearbox to Drive
assembly hides the reference Shaft without unloading it or changing the saved
choice. Switching back restores it. Existing Clone rules still govern use.

An unloaded Empty Shaft cannot become active. Retain a tree entry, identity
and placement so its owner can change the type. A visibility toggle cannot
load it. Preserve existing parent-owned clones and unrelated uses of a shared
source. Read old Excluded values as Empty at their existing enumeration index.
A legacy self setting can still supply the visibility eye. Ignore its old
Part Type. Never migrate a file just because someone opened it.

**Empty activation · approved December 28, 2026.** Double-click an Empty
occurrence or choose its Edit action to offer **Load as Reference** and
**Cancel**. Cancel is the default. Escape and closing the prompt cancel.
Show the child and its defining parent. Check the same occurrence again
after the prompt. If accepted, verify the original source, change only this
occurrence in its owning file, then activate the restored component. This
shortcut also works while an ancestor is active. A failed source check leaves
the placeholder, siblings and current editing context intact. A component
being edited has the normal full editing view. Returning to its parent or
an ancestor immediately reapplies the saved Reference rule.

Split-file Empty links keep the original identity, placement and parent-owned
results, without a dependency that opens the child. A sibling occurrence
or an open editor may still require the file. Earlier single-file assemblies
keep the shared definitions in the same file. Empty blocks display and
activation there without deleting their native definitions.

#### Selective and lightweight loading study

**Deferred proposals for review.** Part Type controls what may appear. Loading
controls which data is available. Keep the load decision separate from the
saved relationship. Empty prevents loading through that relationship.

- **Open top level only** loads the root and enough structure to list children.
  Keep deferred children identifiable in the tree without opening their files.
- **Load** on a selected row resolves that component's own model and lists its
  direct children. Leave their models deferred. **Load Assembly** resolves the
  selected branch recursively, skipping Empty links. Neither command changes
  Part Type, visibility or the active component. Leave unrelated branches alone.
- **Lightweight** could display cached triangles for solids and sheets with
  component identity and placement. Omit editable feature history and exact
  geometry. Before editing, snapping to exact features or computing a precise
  result, resolve the required source and verify its revision. Report a missing
  or stale source instead of silently using approximate geometry.
- Decide how to expose unavailable construction geometry for Full Component
  and Reference in lightweight mode, when to resolve dependencies, and whether
  to remember a session's load choices. Check reopen, shared sources and
  dependency failures before claiming a memory benefit.

#### Earlier implementation and decisions

Implementation boundary: G1.7a adds saved self/direct-child state and contextual
menu controls/tooltips in the opt-in development panel; see the
[saved-state contract](../ARCHITECTURE.md#saved-part-type-and-visibility-state-g17a).
G1.7b1 adds explicit view-local Hidden/Excluded and nested Reference filtering and
restoration; see the [view-local contract](../ARCHITECTURE.md#view-local-explicit-hiding-g17b1).
G1.7b2 contextual fading is validated in the development payload, including shared
mixed face materials; Model View Window and WORK_STATE state its acceptance boundary.
G1.7b3a applies saved self/child visibility and nested Reference choices in domestic
and external unused previews; its validation is recorded in WORK_STATE. G1.7b3b
Bodies Only content filtering is validated in placed and unused development views;
see the [technical contract](../ARCHITECTURE.md#bodies-only-content-filtering-g17b3b).
G1.7b3c adds the shared eligibility guard and applies it to existing Move Components
reference reads; navigation/Edit remain available. The [technical contract](../ARCHITECTURE.md#geometry-eligibility-g17b3c)
states the boundary. G1.7b3d adds the native File > Export preflight: a selection
containing unpromoted Reference/Excluded geometry is rejected before exporter options
or writing. Mixed aggregates are refused rather than silently rewritten. This bounded
integration does not establish filtering for every export format or modeling command;
see the [export contract](../ARCHITECTURE.md#native-export-eligibility-g17b3d). G1.7b3m preserves
the original assembly occurrence when exporting a placed external member; the
[source-context contract](../ARCHITECTURE.md#placed-external-export-context-g17b3m)
records the integration boundary. This does not change the export workflow.
G1.7b3e adds native PartDesign profile and Sketcher Projection/Intersection intake
checks. G1.7b3f extends the same rules to native attachment and the shared picked
axis/direction/plane collector; [Task Panel](TASK_PANEL.md#shared-task-patterns)
records these integration boundaries, including G1.7b3g's separate attachment editor
and Extrude face/shape inputs, G1.7b3h's Loft/Pipe input admission and G1.7b3i's
shared dress-up/transformed input checks, followed by G1.7b3j command-start admission. Full Reference-use enforcement remains pending. The descendant interpretation is recorded
in the [Part Type source recheck](EVIDENCE_AND_DECISIONS.md#part-type-source-recheck---october-11-2026).
Saved metadata alone does not establish the full behavior below. WORK_STATE owns validation.

**December 28 amendment.** The [direct-child matrix](#direct-child-part-type-and-loading)
governs current display and activation. The earlier terms and self-setting
rules below are retained for historical context.

Use **Part Type**, replacing Part View. The types are **Full Component**, **Bodies Only**, **Reference**, and **Excluded**. Shown/Hidden is separate visibility state; Excluded is not another name for Hidden and cannot be overridden with Show. [C10](EVIDENCE_AND_DECISIONS.md#c10)

**Owner clarification and approved hover text · December 15, 2026**

Use the same tooltips in Parts and Assembly, including grouped instances.

| Part Type | Tooltip |
| --- | --- |
| Full Component | Show all visible geometry, including sketches and construction planes. |
| Bodies Only | Show only solid and sheet bodies. Hide sketches and construction geometry. |
| Reference | Keep the part loaded. Show it only while editing its direct parent. |
| Excluded | Unload the part to save memory. Its cloned bodies stay in the parent. |

Excluded removes the independent child's load requirement. A separate open
tab, another live occurrence or unsaved work can still need the same document.
The parent retains a selectable Assembly row, placement, source identity,
promoted bodies and editable patterns. Changing back to a loaded type verifies
the source and reconnects the clones. A missing or replaced file leaves the
excluded results intact. Visibility alone never reloads the part.

The active component defaults to Full Component; its direct children default to Bodies Only. Save overrides on the component for itself and its direct children, persist them through save/reopen, and restore them when that component is edited again. The parent's definition owns its child choices, so all instances of that parent share them. Do not substitute a global display preference or independent per-occurrence override. [C10](EVIDENCE_AND_DECISIONS.md#c10)

The owner's fan-assembly example retains ordinary nested component contents and
excludes reference copies according to context. For Bodies Only implementation,
interpret this as retaining eligible descendant bodies while respecting the saved
child types and exclusions, rather than discarding every nested component. This
descendant rule is inferred from the owner's example; see the
[source recheck](EVIDENCE_AND_DECISIONS.md#part-type-source-recheck---october-11-2026).

A direct Reference child displays its full geometry while its parent is edited, respecting its own nested exclusions. Editing an ancestor makes that reference behave as Excluded without erasing its saved Reference setting. Reactivating its owner restores Reference. To use an excluded nested component as a reference, add that component separately as a direct Reference child. [C10](EVIDENCE_AND_DECISIONS.md#c10)

**Clone is mandatory before reference-child geometry may be used.** Earlier C10 called this **Add Reference Feature**: an owned, derived and linked reference sketch/body/other feature in the active component. The [November 25 Clone clarification](#clone-from-direct-children--november-25-2026) supplies its current name, direct-child source restriction and history-free result contract. A cloned body becomes geometry of the parent component; unpromoted source geometry is not directly usable for modeling or as final component geometry. Displayed Reference geometry alone cannot be used as sketch/attachment inputs. The task's detailed controls and implementation remain pending. [C10](EVIDENCE_AND_DECISIONS.md#c10)

### History and legacy files

November 22, 2026 approved replacement: part History starts with **Coordinate
System**, containing **Origin** (the native point at component-local 0,0,0), an
**Axes** subgroup (X Axis, Y Axis, Z Axis), and a **Planes** subgroup (XY Plane,
XZ Plane, YZ Plane). Every group and individual item keeps a visibility eye fixed
at the far-left margin. A group eye hides all its members when all are visible;
otherwise it shows all. Mixed groups use an open eye with a horizontal pupil.
Individual toggles remain independent. New components start with the origin,
three axes and three planes visible; existing saved visibility is preserved.
This supersedes the older Origin hierarchy/defaults below. Approval was given
in chat for companion session `a738581b957c`, fingerprint
`c682681f99f6fe438156e200e5b7435db452b8554db97c9249f041c18443b832`.
See [implementation evidence](../WORK_STATE.md#coordinate-system-history--november-22-2026).

November 21, 2026 owner-approved History update: activating a part with double-click
or Edit in Models or Part Tree opens its History in the current file tab. History
starts with an expandable Origin containing X Axis, Y Axis, Z Axis, XY Plane,
XZ Plane and YZ Plane, including for empty components. Existing sketches and
features follow. Use these clean display labels without changing native identities.
Each part History row, including Origin and every child, has a visibility eye in
a fixed column at the far-left margin. Tree depth affects only the name/icon column;
eyes stay aligned when Origin expands/collapses or the dock is resized. Open eyes
mean shown; crossed eyes mean hidden. Clicking an eye toggles visibility without
selecting a different item or entering an editor. Tooltips identify Show/Hide and
the item; Space on a History item performs the same action. Visibility uses native
Origin/Body parent semantics and defining-file Undo/Redo/save. File-level History
retains its existing controls; coordinate graphics and initial visibility defaults
are unchanged.

November 22 correction, explicitly approved after native previews: entering sketch
editing must preserve the current shown/hidden state of other geometry, including
linked component rendering. Native support/dependent visibility automation must
not override History choices. See the
[correction contract](TASK_PANEL.md#extrude-rendering-and-sketch-visibility-correction--november-22-2026).

November 22 refinement, approved in chat: History eyes remain usable during New
Sketch placement and native sketch drawing. They preserve the selected support and
active editor. Automatic fundamental-plane reveal is temporary; explicit visibility
choices retain native persistence/Undo semantics. See the
[Sketch visibility contract](TASK_PANEL.md#sketch-planes-and-history-visibility-proposal--november-22-2026).

Approval: the owner said "approved. implement the history changes with the grouped
origin, axes and planes, and the visibility eyes fixed to the left margin." in this
chat on November 21. This approves the direct
[screenshot](../evidence/history-20261121/approved.png), companion session
`13924304d75b`, fingerprint
`5b74dd441f12f6e86c40dfdca5ff43072fd2a7c143584086364ec59349995841`.
The isolated panel snapshot matches source commit `2b42f56e03`; its snapshot commit
is `2aabfa2316a400c39c64b564a6c766286b5e01e7`. Approval was given directly in chat;
no companion approval state was changed on the owner's behalf. This supersedes
earlier flat-plane/right-eye previews and conflicting unconfirmed origin proposals
below. [WORK_STATE](../WORK_STATE.md#grouped-history-and-left-margin-visibility--november-21-2026)
records implementation and native acceptance separately.

Show the active component's sequential sketches, operations/features and other geometry. Background Bodies must not reappear as separately managed rows. A legacy conversion should retain editable features where possible, putting required sketches and producing operations before their results. Move definitions to Models and represent links as Part Tree instances. If a feature cannot be converted parametrically, preserve recoverable final geometry as explicitly identified dumb body/curve geometry rather than losing it. The current backend's conversion limits are not restrictions on the intended workflow. [C06](EVIDENCE_AND_DECISIONS.md#c06), [current owner direction](EVIDENCE_AND_DECISIONS.md#current)

Implementation boundary: G1.7b3k recognizes native Boolean-owned tools in the
component file and projects their features before the Boolean in History, keeping
backend Bodies hidden and retaining full selection/Edit paths. See the
[native ownership contract](../ARCHITECTURE.md#native-boolean-ownership-within-a-component-g17b3k).
G1.7b3n checks command/tool intake against the Reference/Excluded prerequisite;
[its contract](../ARCHITECTURE.md#boolean-input-admission-g17b3n) records that bounded
integration. This does not establish the unsettled handling of Boolean tools from
another Full Component. G1.7b3l extends legacy conversion to preserve these
editable native graphs in standalone Bodies and existing Part/shared-link structures;
its tested boundaries are in the [conversion contract](../ARCHITECTURE.md#legacy-boolean-tool-ownership-g17b3l).
This is preservation of authored content, not a new Boolean operation workflow.

The owner reaffirmed on October 11 that **all geometry from a Reference component
must first be added to the active component's History through Add Reference
Feature before it can be used in that component in any way**. This is a mandatory
prerequisite for every geometry consumer, including Boolean inputs; direct source
use or automatic reference creation does not satisfy it. See the
[latest owner clarification](EVIDENCE_AND_DECISIONS.md#reference-geometry-prerequisite---october-11-2026).

Part Boolean results and their inputs retain ownership in the edited definition;
the original source features remain in History. G1.7b3o implements this for its
supported local Part Boolean path; see the [ownership contract](../ARCHITECTURE.md#part-boolean-eligibility-and-ownership-g17b3o).
This preserves the existing component/feature model rather than treating native
Boolean dependencies as another component container.

### Context-menu requirements and deferred decisions

| Location | Confirmed action | Required behavior |
| --- | --- | --- |
| Models / Part Tree | Edit | Edit definition in the current tab; retain occurrence context. |
| Models / Part Tree | Open in new window | Open a component file tab. |
| Models / Part Tree | Rename | Rename the shared definition in its defining file; update all occurrences, retain identity and support Undo. Names remain unique across each affected file's complete imported catalog. |
| Part Tree | Copy / Paste | Create another linked instance for subsequent movement; do not embed Copy in Move Components. |
| Part Tree instance | Move Components | Open the shared task described in [Task Panel](TASK_PANEL.md#move-components). |
| Models / storage copy | Copy external to domestic | Independent definition; prompt for placements to replace. |

G1.6c5 offers Rename through these menus and the temporary unused row. This menu
placement is an implementation choice for the confirmed C09 rename permission;
its exact position was not recovered from owner messages. The dialog states that
all instances share the name. Cancellation and unchanged names make no edit.
See the [rename contract](../ARCHITECTURE.md#definition-rename-g16c5).

The November 24 Add Component approval above supersedes the former deferral of
that workflow. Catalog-only Import Models remains separate; Add Component may
register a required saved source catalog while placing the selected child in one
Undo transaction. The detailed delete/grounding/fixed-relationship menus, grouped
instance presentation, status columns, History drag/drop and suppression rules
below need source confirmation where not supported by the cited owner messages.

## Transferred DOCX requirements — Needs owner confirmation

The following source candidates are not instructions to implement. Exact values, added restrictions and implementation-derived details need owner confirmation. D numbers identify the archived DOCX paragraphs; [the coverage record](archive/2026-10-10/docx-coverage.json) accounts for every source block. Confirmed rules above override conflicting candidate wording. Implementation reports remain archival only.

### Definitions and background geometry

**D3 — Needs owner confirmation:** Components

**D5 — Needs owner confirmation:** Separate the component definition from its instances. Creating one placed component must create exactly one linked instance, without displaying its definition as an additional assembly instance.

**D6 — Needs owner confirmation:** New Component creates a domestic or external definition without a placed instance. Add Component creates or selects a definition and places one linked instance under the active component.

**D7 — Needs owner confirmation:** Bodies, excluding independently imported dumb bodies

**D9 — Needs owner confirmation:** A modeling feature owns its background result. Deleting or changing the feature must maintain valid result ownership; a visible solid must not remain detached from its background Body.

### Panel structure

**D10 — Needs owner confirmation:** Component panel

**D11 — Needs owner confirmation:** Replace the Model pane with Components and a separate Attributes pane.

**D13 — Needs owner confirmation:** Keep a component definition in the file even when every linked instance has been removed. Removing an instance must not remove its definition or leave orphaned links.

**D14 — Needs owner confirmation:** Deleting a definition from Models, when supported, is a distinct operation from deleting an instance from Part Tree; it must not happen implicitly.

**D15 — Needs owner confirmation:** Part Tree replaces Component Structure and Assembly Structure. It lists linked component instances only.

**D17 — Needs owner confirmation:** Allow Cut/Paste and drag/drop to rearrange the tree. Move existing instances without creating duplicate definitions or losing their links.

**D18 — Needs owner confirmation:** History replaces Model History and Part History. Show the sequential history of the active component.

**D19 — Needs owner confirmation:** Origin is always the first item, visible by default for the active component, and cannot be deleted.

**D20 — Needs owner confirmation:** Origin Planes is a separate child under Origin, hidden by default, and cannot be deleted.

**D21 — Needs owner confirmation:** Keep background Bodies out of both the component tree and History.

### Names and numbering

**D22 — Needs owner confirmation:** Names and numbering

**D23 — Needs owner confirmation:** Use untitled001 as the default file name.

**D25 — Needs owner confirmation:** Number feature labels within each component. The first sketch is Sketch001 and the first background Body is Body001 in every component.

**D26 — Needs owner confirmation:** Use Origin rather than exposing globally suffixed labels such as Origin001. Preserve the internal identities required by FreeCAD separately from the displayed labels.

### Classic panel outline

**D2640 — Needs owner confirmation:** Models: domestic definitions first, followed by nested imported-file groups and component instance counts.

**D2641 — Needs owner confirmation:** Part Tree: the file is the pinned top-level container, identified by its file name and FreeCAD icon. Linked component instances appear beneath it. The file container is not a component model in Models. Renaming the file row changes the file display name without renaming any component.

**D2642 — Needs owner confirmation:** In the Classic panel outline, history may be collapsed under each component instance. Editing a shared component definition affects all its instances.

**D2643 — Needs owner confirmation:** Do not show background Bodies as separately deletable objects.

**D2644 — Needs owner confirmation:** Attributes provides the former Model pane View and Data tabs.

### Edit state and Part Type details

**D2647 — Needs owner confirmation:** A new document creates a domestic Part001 definition, places its first occurrence beneath the file, and enters Edit for that component. Part001 is ordinary: it can be renamed, removed or deleted. An empty file is valid. Existing documents gain the file container without adding another Part001 or changing component identities, geometry, placements or references. Opening an older .cadprt file adds this container in memory after checking the saved file. The original on disk stays unchanged until Save. The added file row stays pinned through Undo; reopening an upgraded file does not add another container. In Models, select one unused domestic definition and choose Delete component or press Delete. Remove its occurrences and outside references first; otherwise explain why deletion is blocked. Imported definitions must be opened in their defining file before deletion. Deleting the edited unused model restores the file view and closes its isolated component tab. Undo restores the definition and geometry without reopening that tab. Part Tree Delete removes occurrences only; the file row remains protected. Reference checks cover open files, not other closed assemblies on disk.

**D2648 — Needs owner confirmation:** Edit is the user-facing term for making a component active. Double-click or Edit in Models or Part Tree changes the active component and displays its History within the current file tab. Single-click only selects. Open in new window is available in both context menus and opens a component in a new file tab. Opening, closing or switching component tabs preserves the original tabâ€™s edited occurrence and camera view. A child component can also be edited in the separate tab, with the same contextual transparency behavior. In Part Tree, double-click the component name or icon to edit that exact occurrence, including a nested or repeated instance. Activation must work when the tree refreshes between clicks. A pending click must not change another tab or activate a removed occurrence. Finish an open modeling task before editing a different component.

**D2650 — Historical proposal. See [direct-child ownership](#direct-child-part-type-and-loading).** Part Tree uses Part Type for Full Component, Bodies Only, Reference and Excluded. Visibility is a separate Shown or Hidden choice. Excluded geometry cannot be shown through visibility; change its Part Type first. The active component and its parent branch cannot be hidden. Editing an excluded component restores its own editing display without changing the exclusion saved by its parent.

**D2651 — Superseded by [direct-child ownership](#direct-child-part-type-and-loading):** Part Type choices are saved on the active component for itself and its direct children, shared by every instance of that component and retained through save/reopen. The active component defaults to Full Component; its children default to Bodies Only. The active component may use Full Component or Bodies Only. Reset to Default restores the applicable default. Edit a deeper component's owner before changing that child's type. Switching the active component restores its saved choices.

**D2653 — Needs owner confirmation:** Existing nested display overrides remain effective until the affected child receives an explicit Part Type. New Part Type choices take precedence without changing another component's saved data. Parent and sibling geometry remains at least 75% transparent while the edited component and its descendants retain authored appearance.

**D2654 — Needs owner confirmation:** Geometry outside the chosen active occurrence and all its descendants is at least 75% transparent, preserving any greater existing transparency. Other occurrences of the same definition are also faded. Restore normal appearance when the edit context changes; authored visibility and transparency are preserved. Preserve component and individual face colors. Apply the transparency floor separately to each material, retaining faces already more transparent than 75%. This display belongs to the current file tab and does not change saved appearance settings.

### File editing and command availability

**D2655 — Needs owner confirmation:** Editing the file row shows only its fixed Origin and origin planes in History, with visibility controls. These establish global coordinates and support placement and assembly alignment. Geometry creation and editing require explicitly activating a component. Every component retains its own origin. When the file is active, all components use their normal transparency. File Edit refreshes references within its domestic component assembly without creating file-owned geometry or History entries. The Datum Plane action is disabled while the file is being edited; selecting a component alone does not enable it. Sketch and datum-plane commands must refuse the file as their destination before opening a task or changing the document. Move Components can change occurrence placements beneath the file, with Undo and Redo, without adding modeling History to the file. In a component document, the Part workbench Primitive, Extrude, Revolve, Loft and Sweep commands use the shared component tasks; Sweep opens Pipe. They require an edited component and must not fall back to a legacy dialog when file Edit refuses modeling. Legacy documents retain their existing Part dialogs. Native Part Boolean, copy, shape, datum, direct primitive and link-array commands are disabled during file Edit. Selecting geometry does not enable them. Direct invocation must leave objects, visibility and undo history unchanged. Inspection and display controls remain available.

### Placement and relationship menus

**D2659 — Needs owner confirmation:** Part Tree: linked component instances support Cut/Paste and drag/drop rearrangement beneath the pinned file container. File-level assembly relationships and placement controls are managed here without file-owned modeling geometry. With the file in Edit, right-click one top-level occurrence to Ground component at its current position or Unground component. Grounding applies to that occurrence, including occurrences of external models, and does not change the shared definition. Expand grouped instances to choose one occurrence. Nested or multiple selections, component Edit, unused-model Edit and unfinished tasks cannot change file grounding. Selecting the file once does not enter Edit. Grounding and ungrounding support Undo/Redo and keep the current tab and origin-only Model History. Changing Edit context while a menu is open cancels that action.

**D2660 — Needs owner confirmation:** Fixed relationships: while the file is in Edit, select two individual top-level occurrences and choose Fix relative position. Their current positions and orientations are retained; at least one must already be grounded or connected to a ground. Right-click the file or an occurrence and choose Assembly relationships to review Ground and Fixed relationships. Entries identify components by qualified name and occurrence number. Selecting entries highlights their components without changing Edit context or Model History. Edit fixed offset changes the second component relative to the first using X, Y and Z in millimeters and yaw, pitch and roll in degrees. Cancel or accepting unchanged values makes no change. Remove selected removes relationships, keeping the components; removing a ground releases its placement lock. Applied changes support Undo/Redo. Changing Edit context or deleting a listed relationship prevents a stale dialog from applying changes. These controls keep the current file tab and origin-only file History.

### Panel layout and controls

**D2662 — Needs owner confirmation:** Origin is first, visible by default and protected from deletion.

**D2663 — Needs owner confirmation:** Origin Planes is its own child, hidden by default and protected from deletion.

**D2665 — Needs owner confirmation:** On first startup, Components is visible at the top left and occupies about two-thirds of the left panel height. Attributes is below it and occupies about one-third. Tasks is docked on the right and shows New File and Open with no document. Subsequent startups restore the user-customized positions, floating state and sizing of panels and toolbars instead of resetting this initial layout.

**D2666 — Needs owner confirmation:** Attributes retains functional View and Data tabs.

### History editing, ordering and temporary suppression

**D2863 — Needs owner confirmation:** Components panel double-click editing: in History, double-click an operation or feature name, icon or status area to open its existing edit task; double-click a sketch to enter Sketcher edit mode directly. Editing must still work if a document notification rebuilds the History rows between the clicks. Resolve the selected document object before opening the editor, preserving the component and occurrence context. Keep single-click selection, visibility eyes, suppression checkboxes, Models and Part Tree component editing, and context-menu Edit unchanged. Origins remain protected and another active task must be finished before opening a different editor. Closing or cancelling the editor returns to the original component context.

**D2864 — Needs owner confirmation:** Model History ordering: drag feature/object names, icons or status areas to reorder within the active component. Drop above or below a row; empty space means the end. Clamp an invalid drop to the closest valid position after all predecessor objects and before all dependents, following transitive geometry and expression dependencies, including hidden profile binders and published results. The native part Origin remains the first displayed item and cannot be dragged; its origin planes remain protected. Dropping near the origin places a movable item at its earliest legal position below it. Multiple selected items retain their existing relative order, as do unselected items; an intervening dependency remains between selected items when needed. Show the actual allowed insertion line and scroll long histories at viewport edges. Store the change as one undoable History-order edit, preserving geometry, links, object/result identities, ownership and save/reopen behavior. Background results travel with their visible producer. Refuse cross-component, stale and active-edit moves. Keep existing selection, double-click editing, visibility and suppression behavior.


### Editing an earlier History item

**D2865 — Needs owner confirmation:** Editing Model History: temporarily suppress every subsequent feature or object in the active component, following the current reordered History sequence. Editing item 5 of 10 suppresses items 6 through 10, including independent later items and their background results. Keep the edited item, earlier items and native Origin available. Apply this shared behavior to sketches, native feature editors and combined modeling tasks. Later items show an unchecked Suppressed during edit state, are hidden and are unavailable as evaluated component inputs or results until editing ends. Keep existing authored suppression unchanged. Accept or Cancel restores prior suppression and display choices; a failed validation keeps the edit and temporary suppression active, while failed editor startup restores them. Refresh downstream results after completion. Temporary state must not create an Undo entry, alter object identities or persist when saving during an edit. Preserve component and occurrence context on return.

## Classic and Plus presentation

Plus UI Mode presents the Components panel (Models, Part Tree, History); Classic
UI Mode presents the native Model tree. The choice belongs to the model/components
selector and is independent of toolbar and task workflow choices. Both operate on
the same updated component/document backend; switching presentation must not
recreate objects, change ownership or discard Edit/task context. The property
editor remains available. In Plus UI Mode, Components occupies the top of the left
dock area, with Properties directly below it. Components must be available through normal startup and
the panel menu, not only a developer Python call.

See [the October 11 owner decision](EVIDENCE_AND_DECISIONS.md#independent-classic-and-plus-ui-sections---october-11-2026) and [mode defaults](DEFAULT_SETTINGS.md#independent-ui-modes).
# Approved Parts file workflows — November 27, 2026

The same owner approval covers Parts file-actions review `e2cefeaaa3b9`, fingerprint
`01658d784c8d20b8c2738350e2b8b1ec29b817d36bbfc5768832824906d91596`.
Create new part file appears above Import and uses the native Save picker. It
creates a default part and links its catalog into the current file without placing
an assembly instance. Sub-file menus offer Open file in new window, Import models
to file, and Search folders; a missing sub-file also offers Locate file and disables
Open/Copy until recovered. Independent copying targets the current file even while
editing an imported component. Dependent copies prompt for copying the editable
dependency graph, baking final shapes/meshes with placements, or Cancel. Shared
dependencies are copied once; unique domestic labels avoid imported-name collisions.

Search folders uses the approved task with multiple locations, recursive search,
Stop, verified candidates, explicit Use selected file, and optional locations saved
in the host. Pre-open missing-file prompts reuse Locate/Search/Cancel. Recovery
checks file UUID, required object names, graph validity and cycles. Searches never
change files. Relocations preserve loaded native object identities and become
durable on normal Save; originals are not rewritten during recovery.

# Approved Assembly controls — November 27, 2026

Owner approval covers review `ae8dafb11414`, fingerprint
`5a69bfb4d52c9bd1fe05376e4a91cdf41492ddc1e9e36fc7e140440791ec7658`.
The first assembly row has inline Expand all instances, Condense all instances,
Choose active assembly, and Move Components icons. The old Instances dropdown
and large chooser are removed. Repeated siblings can be condensed per parent.
Condensed menus retain all occurrence actions, replacing Condense with Expand.
Copy/Move and display choices address the grouped siblings; single-instance
removal/pattern actions explicitly choose an instance before the existing review.
Group display changes are atomic and reflect mixed values without false checkmarks.

## Corrected condensed and expanded views — November 27, 2026

Owner: “implement the corrected condensed and expanded instances views in the
assembly tree.” This approves the instance-view portion of review `5826d20f99b1`,
fingerprint `03fda706509a442b0c616aa334b6b8f154c2275a62a119f7f8e1a1eccd98bc68`.
The separate Edit within assembly/Edit in isolation menu revision remains pending.

Condensed groups are presentation rows with no disclosure arrow; double-click,
keyboard expansion, bulk tree expansion and viewport selection do not open them.
Expand instances and Expand all instances restore numbered occurrence rows;
real assembly branches keep their normal disclosure controls. Exact selection
survives both mode changes, including nested/imported occurrences. Full group
menus remain available when one member is being edited; grouped display actions
are disabled when all members cannot be addressed in that edit context.
Geometry, placements, object identities, active assembly, selected tab and Undo
are unchanged by presentation switches.

# Approved Components navigation — November 27, 2026

Owner: “implement all components tab changes previewed.” Approval covers native
review `30a2bb731e86` (fingerprint
`ab8728c6fbd9edac71464463805ba562a111f8030ee5ff28cf06eba2a66c955d`).
Component activation and Add existing/new retain the selected panel tab. Assembly
parent activation retains tree expansion. Standalone New Part still opens History;
modeling/sketch tasks retain their existing temporary History routing.

The active assembly and preferred occurrence are saved with the host document,
separately from the edited component. Saved choices override workspace history;
unavailable targets do not bind by label or a reused object name. Different views
retain their choices; saving uses the current view for that file. Older files remain
readable. See `evidence/components-20261127` for implementation validation.

## Imported mesh History editing — November 29, 2026

Owner troubleshooting request: prevent the blocked session caused by editing an
imported mesh from History. A plain mesh has no feature editor: its History
double-click must leave editing/navigation available and explain that properties
or Mesh tools can be used. It must not open an invisible native edit session or
transaction. Meshes created by the Plus meshing operation retain their existing
settings editor. Native mesh commands and deletion behavior are unchanged.
## Batch visibility and Delete in Assembly and History

The owner approved the interactive `components-batch-actions.html` preview
in chat on December 20, 2026. Clicking a selected eye applies that eye's
Show or Hide action to the selection. Clicking an unselected eye affects
that row alone. A visibility change retains the selection.

Pressing Delete opens one Cancel-default review of the selected placements
or History features. Assembly removal keeps source definitions. Existing
dependency and ownership checks apply before making any change. Review
generated History results and shared or dependent placements individually
where their dedicated removal workflow must show additional consequences.
Cancel leaves all objects in place.

## History group preferences · December 30, 2026

Remember each explicit expand or collapse in the local FreeCAD user profile.
Start groups collapsed until the user makes a choice. Retain child choices
while the parent is folded. Viewport picks can temporarily reveal ancestors.
Opening a different component uses its own preferences. Opening another PLM
revision of the same part reuses its preferences. Disclosure does not edit the
document, create an Undo action, or require a PLM save.

The owner approved the interactive history.html preview in chat on December 30
against baseline 5dde2cfe5f. The untracked preview configuration prevented a
clean companion session. See WORK_STATE for guarded installation checks.
