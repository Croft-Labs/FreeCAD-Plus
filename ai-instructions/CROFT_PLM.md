# Croft PLM in FreeCAD Plus

## Project actions and child working copies

Select the top-level part when creating a project. **Open Project** and
**View Project** use **Latest at all levels** for every active project.
FreeCAD follows each stable part ID through renumbering and resolves the
latest checked-in revision, including drafts, at every level. Each selected
assembly supplies its own placements and quantities. An abandoned draft
falls back to the last release when available.

Use **Configuration** to select **As saved** for the current assembly's
original components, an earlier revision or a serial range. These options
and archived projects use exact saved references. Choose **Latest at all
levels** to return to current work. Opening a project creates no revisions
and requires no catalog migration. Refresh the project and reopen the
assembly to pick up check-ins made while a document is open.

When opening a fresh read-only project, a newer linked revision can
trigger FreeCAD's link timestamp warning. The updated assembly is the
starting view for Latest. Closing that view without editing it requires
no save. Later edits still use the normal save and discard prompts.
Reactivating an open tab preserves its existing edit state.

Select a component in **Component Structure**. The upper actions apply
to its current revision or active checkout. Open in FreeCAD and Quick
Preview use the selected configuration. Check Out opens the current draft.
For released files use **Check Out for New Revision** to choose the
working scope. **More Actions** contains Edit Part Number, End Checkout
or Abandon Draft when applicable. Save a changed number and check it in
to record it. Use **Project Actions** for project settings and serial ranges.
If another member has the checkout, use **Refresh Status** after they finish.
When the selected action becomes stale, review the refreshed target and
retry. The workspace reports errors in its message area and diagnostics
under `plm_workspace_error`.

In Parts, the checkout marker identifies your checkout or another member's.
The document tab follows the active part. In a protected project, the first
save of an unowned edit offers checkout. Subsequent saves write your working
file. Open Project restores saved edits from your own matching checkout.
Check In records a draft. To record a new assembly snapshot with updated
components, check out the assembly from Latest and include the affected
intermediate assemblies in Check In. Release approves an exact checked-in
snapshot. Compare, Where Used and historical exports retain the recorded
references. Existing working copies keep their files until you finish
or end the checkout.

## Croft PLM document workspace · December 17, 2026

The FreeCAD workspace uses one document with an in-workspace Back
button, independent of the modeling Components and Tasks docks.
Search and filter the lists before opening a saved revision. Open
renders the verified revision and its pinned dependencies in the
workspace. Check Out and Revise still open an editable CAD working
document through the existing checkout service.

Create a project explicitly around a saved CAD assembly. The Part Tree
shows per-parent counts and the Bill of Materials totals the selected
configuration throughout the project. Under **Legacy groups**, copy earlier
check-in memberships into a collection or assign a verified root.
Archiving a project preserves the catalog and its historical references.

Check In records the selected files and change notes without a project
field. Collections organize references independently of projects and
assembly placements. An ordinary membership follows the catalog
component. Pin an exact revision for a historical collection. An imported
saved PLM collection retains its revision pins. Adding an existing
collection as a subcollection moves that folder, with its contents, into
the selected folder. **Add Starter Folders** creates the batteries,
sensor breakout board and microcontroller hierarchies in a catalog
without managed folders. Optional FreeCAD collection tables are included
in catalog backups and use the existing write and lock checks.

The catalog can retire a legacy grouping after all its components are
represented in Collections. FreeCAD hides retired groupings in its
project lists. The original assignments stay in the catalog history.
A component with no current display revision can be preserved in an
archive collection with an exact pin to a usable historical revision.

The FreeCAD Recent Files list resolves the profile's opened revision IDs to
current catalog entries and orders them by catalog check-in or import time.
Project dates come from the saved project state. FreeCAD records collection
creation, name, parent and membership changes in an optional catalog side
table in the same transaction as the edit. Older collections have no date
until they are edited. Catalog backups include the side table.

## Modified purchase links · December 17, 2026

An empty Product link on a modified purchase displays the source part's
current product URL. Open and Copy use that address. F2 edits the local
override. Clearing it restores inheritance on refresh. A source URL edit
flows through without copying inventory identifiers, pack cost or item
count onto the modified part. Existing cost calculations still use the
source pack price when no override is specified.

## Procurement and material use · December 16, 2026

New Part accepts **Unspecified**, **Purchased**, **Manufactured** or
**Modified Purchased**. Existing records start Unspecified. A purchased
item can carry a manufacturer and size. New numbers and renumbering accept
ASCII letters, digits, hyphens and underscores. PLM adds the parentheses in
`CNC-001(EXT-002)`. Enter only the project number. The complete number is
checked against existing, pending and locally reserved numbers.

For a modified purchase, **Browse** searches checked-in purchased and
unclassified sources by any combination of words from number, name,
manufacturer and size. Sort or filter the results, then choose one source.
New Part adds it at the origin as a Reference. Clone only the geometry needed.
On check-in, the dependency must still have the same placement ID, part and
pinned revision. A direct release of the same draft artifact is accepted.
The source remains in the checkout and release dependency graph. Only its
designated occurrence is omitted from the physical BOM and part type.

In the Component browser, choose **Procurement** for the selected revision.
Shopping counts purchased components and the sources of modified purchases.
A bought assembly counts once per occurrence. Manufacturing and Modification
separate the finished components and their operations. Unspecified collects
items awaiting classification. Package prices use the existing per-item cost.
For partial use enter the dollar amount consumed per finished part. Finished
cost combines that amount or the purchase unit price with the entered work
cost. Missing material cost remains unknown. Cutting plans and stock balances
are outside this workflow.

Classification and cost inputs are per part in the local catalog. The
component overview and work lists use saved material data from the particular
native revision. Older files can have no summary. Volume and mass are for the
component itself. Use Mass Properties for a complete assembly.

## Release selection

Search checked-in drafts by part number, name or change set. Combine
search with project membership and Part or Assembly. **Select All** checks
every draft. With filters active, **Select All Shown** adds the visible
matches. **Clear Selection** clears all checks, including hidden ones.

Changing filters preserves the checked drafts. Release stays disabled
while any checked row is hidden. **Show Selected** displays all checked
drafts together. **Reset Filters** restores the full list. Normal dependency,
checkout, effectivity and replacement checks still apply.

## Purchasing details

In Components, All
files, Related files or CAD file manager, select a purchasing cell and
press F2 to edit. Double-click a price, count or empty link to edit it.
Press Enter to save or Escape to cancel. Clear a field and press Enter
to remove its value. Ctrl+V pastes into the selected editable cell.
Ctrl+C on a link copies the full URL. Click the supplier name to open
the product in your default browser. Use Ctrl+click to select a link
without opening it.

Enter the USD price of **one pack** and its positive whole piece count.
A pack of 100 switches for $8.49 displays $0.0849 per switch. A blank
input leaves Cost/item blank, shown by a dash. An explicit zero price
is valid. Assembly Qty, inventory on hand and the number of packs on an
order are separate quantities.

The link, cost and count are catalog data visible to users of that
catalog. Use public product links only. These details follow a CAD
part through renumbering and revision changes. A duplicate with a new
identity starts blank. Managed files use their own identities. Updating
prices does not change CAD bytes, BOM quantities or release status.

### Private inventory setup

For background use in the owner's configured development profile, use
the connected FreeCAD Plus PLM controller. Supply a verified PLM
revision or managed file ID and the full Personal Inventory
`app_items.id`, never an abbreviated display number or a name match.

```python
from freecad_plus import plm_ui

controller = plm_ui._controller
controller.set_inventory_reference(revision_id, inventory_id)
stored_id = controller.inventory_reference(revision_id)
```

The first call records a static number only. Passing `None` removes it.
The private association is scoped to the FreeCAD profile, workspace
and part or file, under `FreeCADPlus/private/inventory-refs.sqlite` in
the profile's user data. Keep that profile private. The association is
outside the shared PLM database, vault, package and source repository.
It is not included when restoring the catalog on a different profile.

To copy purchasing data once, use
`controller.set_inventory_reference(revision_id, inventory_id, copy_fields=True)`.
This explicitly opens the local Personal Inventory SQLite file read-only.
An optional `database` argument selects a different local source. The
copy uses an available, well-formed web URL, an unambiguous pack size
and the latest purchased line's USD pack price. When only a line total
exists it must divide exactly into whole cents per purchased pack.
No request to the retailer is made. Missing or unsupported fields stay
blank. Resolve conflicts with manual values first. Later inventory changes
do not propagate. No user inventory is accessed on PLM startup or browsing.

Personal Inventory can record a size as `50 pieces (listing label)`.
The importer accepts this format. Review assorted packs, matched sets
and individual listings before using an average price as a component
cost. The private Supabase source view `inventory.plm_purchasing` can
verify source data separately during a one-time import. Croft PLM has
no cloud connection or dependency on that view.

The optional `plus_purchase` table is created on the first public edit.
The existing version 6 schema, shared slicer modules and backup format
are unchanged. Catalog backups retain purchasing data. Read-only recovery
copies cannot save edits.

## Working with a catalog

**Browser** and **Projects** now open the shared [project workspace](CROFT_WORKSPACE.md).
Select **CAD file manager** for the detailed revision browser described below.

Use **Croft PLM → Resume New** to return to an unsubmitted New Part or
Duplicate after closing it. The list is local to the current profile and
catalog and starts tracking newly created working files with this update.
The picker reads the last saved number and name from the original working
file after matching both the part and document identities. Renumbering or
renaming a draft leaves its managed filename alone. If the saved file cannot
be verified, the original entry remains available for recovery. Resume checks
the path and both identities again. The first check-in removes the part from
the list. Use **Check Out** for existing revisions.

With a saved model active, toolbar **Check In** selects that model even when
**Projects** remains open behind it. Activate the workspace tab to act on its
selection. The detailed browser and explicit component actions retain their
own selections. Working files remain local until checked in.

## Using the controls

1. Open **Edit → Preferences → Croft PLM**. Enable the module, select an
   empty dedicated folder for a new vault or the matching existing vault,
   and choose a local SQLite path. Apply. The default is off. A missing
   configured vault or database stops automatic reconnection.
2. In **Design**, choose **Croft PLM → Browser → CAD file manager**. Use **New Part** to
   create a local working file or **Import** to select one or more saved
   `.cadprt` files. Save all affected working files first. Import opens
   a review and leaves the originals in place. Optional collection
   members enter the catalog only when selected or physically referenced.
3. **Check In** records the selected components as one change set.
   Enter a project, a shared title and reason, and optional component
   notes. A new project name creates a project at check-in. A component
   can belong to more than one. Unselected physical children must match
   their exact pins. An edited working copy stays on disk until you
   decide what to check in. Save alone never publishes a revision.
4. **Release** lists active drafts. Selecting a parent initially checks
   its pending dependencies. Review the proposed labels, start date and
   optional exclusive end date. A release seals checked-in snapshots,
   regardless of subsequent changes to working files.
5. Search by number or name. **Revisions** selects an exact snapshot.
   **BOM** and **Where used** follow its physical links. Double-click
   a related row for its details. **Compare** shows metadata, file hash
   and placement differences. **Change History** and **Change Sets**
   include per-component notes. **Collections** filters by local
   `.cadcol` membership without adding anything to the BOM.
6. **Open** displays a read-only 3D view of the revision's faces.
   To reuse that revision, leave its view open, return to the saved
   parent and choose **Assembly → Add Component → Add existing**. Select
   the part under its file and revision, then choose **Next**. Placement
   uses a verified local copy of the exact revision and its dependencies.
   No edit checkout is needed. The source can be promoted with Clone and
   excluded normally. Check in the parent alone to keep its source pin.
   Cancel closes unused native documents. Verified reference copies stay
   under Working for reuse. If the view closed, reopen the revision and
   start Add existing again.
   Use **Check Out** for editable features or non-solid content.
   Working copies live under `Working` beside the database. A matching
   open, registered working file can be reused after verification and
   confirmation. Close conflicting filenames first. Use **Revise**
   to include the parent route when changing a part in an open assembly.
   An explicit checkout can create a draft even if the bytes match.
   **Duplicate** gives a copy a new identity. Only check-in records it.
7. **Abandon** ends an active checkout without deleting local files, or
   records abandonment of the latest checked-in draft. **Obsolete**
   ends a currently effective release today. **Available Updates** offers
   current effective replacements. **Replace Revision** can also use
   an older release. Both create a separate parent draft and leave the
   original assembly untouched. **Export Package** writes the
   selected snapshot, its physical dependencies and a file inventory.
8. Right-click a component in Parts or Assembly for revision commands.
   The two identity columns stay unchanged. Disabling the module closes
   the catalog and removes its commands. Existing working files,
   snapshots and profile bindings remain available.

## Step 4 · Browser and managed files

**New Part** shows **Part number** and **Part name** together. With automatic
numbering on, type your own number or leave the field blank to accept the gray
suggestion. The name defaults to the chosen number. Press **OK** with both
fields blank to use the suggested number for both. Turning off automatic
numbering makes the number required. The name remains optional.

An unavailable number shows a warning below the field and disables **OK**.
The dialog keeps both entries so you can correct the number. It checks
current and past PLM numbers, saved parts awaiting first check-in and local
assignments. Case and surrounding spaces cannot distinguish two numbers.
Confirmation checks availability again. Cancel leaves the suggestion free.

The new file lives in a unique subfolder of `Working` beside the local
database. Display names may repeat. Filenames include an independent
suffix to avoid conflicting native tabs. The permanent auto-number is
never a browser column. Unpublished files remain local until Check In.
Use Import to locate a saved working file if you have already closed it.

**CAD file manager** shows the current component list. Open a project to narrow
the list, or choose **Collection** to filter by the available members
of a local index. Project membership and physical usage are shown in
Overview. **Search** starts a fresh search across the component list.
**Recent** tracks the last 25 distinct revision snapshots opened or
used for working copies in this profile and workspace, newest first.
It does not infer access from modification dates. The Overview thumbnail
depends on the saved CAD file. Use Open for a full read-only 3D view.

**Save Collection** packages the listed, checked-in revisions. On Windows,
if a temporary file lock blocks the final folder rename, FreeCAD Plus
retries that step for up to 3.15 seconds of total wait time. The original
selection stays fixed. An existing destination is never replaced. If the
operation still fails, check whether the collection already exists and
whether the vault is writable before saving again.

**Duplicate** forks the selected snapshot with a new owner identity
and part number. A matching open owner must have saved, verified bytes.
Its child files remain shared. For a closed assembly the engine materializes
the exact dependencies alongside the new owner, keeping their identities
and pins. Close conflicting filenames before switching revisions. Use
**Export Package** to reproduce the existing identity and file graph in
a new folder. Existing destinations are refused.

[Browser checks and screenshots](evidence/croft-plm-browser/README.md)

## Step 5 · Checkout, check-in and change sets

When saving an edited child from a read-only PLM assembly, the Save dialog
identifies the child, its source revision, and the open assembly.
**Check Out & Save** writes the live edits to the child's working checkout.
**Check Out, Save & Check In** also records a new draft for the child, with
an optional change note. The assembly's published pins still refer to the
saved revisions. If check-in fails after the save, the working checkout
holds the edits and remains available for retry.

### Save current edits with a different working copy

If a protected component has edits and its working checkout differs from the
last saved version of this tab, Save identifies the component and open revision.
Cancel keeps the tab open. **Save Recovery Copy** writes the live component
and its saved references in a separate local Recovery folder. It leaves the
tab modified. **Open Recovery Folder** locates the files.

**Save as Next Draft** is available for your own checkout of the current
revision when its working file is accessible and closed separately. Confirm
the displayed draft and optionally enter a change note. PLM preserves the
open edits in Current and the prior checkout in Previous before replacing
the working file. The draft contains the edits from the open tab. The prior
edits stay separate. Check-in ends that checkout and subsequent saves use
the new draft as the base. An assembly keeps its existing revision pins.

If the owner, revision, checkout or working file changes during review,
retry Save to review the current checkout. A failed check-in keeps the tab
editable and shows the recovery location. PLM restores the earlier working
copy only if the checkout still owns the exact file staged for that attempt.

Two subassemblies can use the same excluded part from different
reference folders when that part has no children. Check In verifies
both saved files and keeps each relative path. Review shows one row for
the shared part. Conflicting edits, live copies, differing contents and
ambiguous revision pins still block check-in.

1. Select a revision in the browser and choose **Check Out**. Resume an
   existing checkout or create a local working copy. **Checked out**
   lists active work, including unavailable files. A part can have one
   active checkout. The source revision stays immutable. Ordinary Save
   writes the working file without creating a change set.
2. Save the files you want to include. **Check In** starts with the
   selected owner and its physical dependencies. Other compatible
   checkouts appear unchecked. Unavailable or unsaved unrelated files
   are listed as skipped. **Import** stays limited to the chosen inputs
   and their dependencies.
3. Select any subset, enter a project, title, reason and individual
   component notes, then confirm. The selection is one transaction.
   Remaining checkouts stay active. If a selected assembly relies on an
   excluded child, that child must still match a valid saved pin. A stale
   selection, mismatched file or checkout conflict stops the transaction.
4. **Change Sets** lists recorded changes with stable numbers such as
   `CS-000124`. **Change History** filters the same records by component.
   The identifier also appears in Overview. Numbering spans check-ins,
   releases, obsolescence and draft abandonment. Older notes remain intact.
5. **Abandon** on a checked-out component offers to end just that
   checkout and keep the local file. It never resets geometry or closes
   another checkout. Cancel keeps the checkout. After ending it, **Abandon**
   on a checked-in draft is a separate confirmation with a reason. The
   latest active draft leaves the current list, and its history and bytes
   remain retrievable. End any active checkout before releasing or
   abandoning a draft.

Schema 3 adds relational checkout and closure records and change details.
The first connection backs up a version 1 or 2 database before upgrading
it. Existing profile checkout flags are reconciled with the catalog.
Working file paths are stored in SQLite and included in its backups.
Working files themselves remain local until check-in. A restored checkout
may need its file restored or the checkout ended. Only one owner is
supported. There is no shared online locking service.

[Native check-in evidence](evidence/croft-plm-checkin/README.md)

## Step 6 · Revisions, release and effectivity

1. Select a snapshot under **Revisions**. Choose **Revise** to edit a
   local copy of that snapshot independently or in its open parent.
   Check In creates the next lettered draft. An obsolete source remains
   readable and the new draft gets the next available label for the part.
   Choosing **Create an independent part** gives it a new identity.
2. In **Release**, review the checked drafts and their proposed numbers.
   V03-B becomes V04. A selected assembly brings in its pending pinned
   drafts. Other components stay unchecked. End any active checkout on
   a selected component first. A missing child release, an invalid date
   range or a start before a pinned child's release blocks publication.
3. Choose **Effective from**, optionally **Effective until**, and enter a
   release note. The start day is included and the end day is excluded.
   Review which releases will end. Confirm once to publish the group as
   a single numbered change set. Dates use the local calendar. A future
   start leaves the previous release effective until its earlier end or
   the replacement date. A gap stays empty.
4. **Effectivity** opens Revisions and identifies today's effective
   revision and the next scheduled one. A release row shows its start
   date. Draft rows show their save date. **Overview** shows the selected
   snapshot's dates and source. The current list can show a newer draft
   or scheduled release while the **Released** filter shows today's parts.
5. **Obsolete** ends the selected effective release today after confirmation.
   Enter a reason for the change log. If an earlier end replaces a planned
   one, both dates remain on record. This leaves existing assembly links,
   checked-in bytes and prior change sets intact.

Schema 4 adds an append-only record for each earlier end. Opening an
older catalog creates a backup before the upgrade. The engine recalculates
the release plan inside the write transaction. It validates file hashes
before committing. Any failure rolls back the whole group's database changes.

[Native release evidence and recovery](evidence/croft-plm-release/README.md)

## Step 7 · Revision-controlled assemblies

Every physical placement refers to an exact child revision. Collections
organize the Parts tab and have no effect on this list. Opening, exporting
or checking out an old assembly uses its original children, even after
they become obsolete. Ordinary Save leaves these references alone.

1. Select the assembly and the exact source under **Browser → Revisions**.
   Open **More → Available Updates**. The list includes nested components
   with a newer release effective today. Each entry shows the revision
   change, total occurrence count and number of assemblies that need drafts.
2. Choose one change, or use **Together** to take independent updates in
   one change set. A replacement subassembly brings its own released
   configuration. Together excludes separate updates underneath it.
   Choose a nested component individually to revise the existing branch.
   A selection applies to every occurrence of that exact revision in
   the selected assembly. Other assemblies keep their previous pins.
3. To specify a particular release, use **More → Replace Revision**.
   The list includes obsolete and scheduled releases of the same part and
   FreeCAD document. Check the lifecycle before confirming. A parent cannot
   be released before a scheduled child begins. Cancel leaves no drafts.
4. Confirm to create checked-in drafts of the affected assemblies from
   the innermost through the root. No existing working file is changed.
   Review **BOM** and **Change Sets**, then **Release** the new parent
   and its required drafts together. To edit geometry instead, use
   **Revise** in the assembly and check in the changed files.

An active checkout or a different active draft on an affected assembly
blocks a replacement. Review that work first. The engine rechecks the
reviewed owner revisions and validates the proposed links and CAD files
as a single transaction. A conflict, missing artifact or invalid native
link rolls back every draft in the group. The checks cover file identity
and structure. Verify fit and clearances in the design before release.

[Native assembly checks and recovery](evidence/croft-plm-assemblies/README.md)

## Step 8 · BOM, where-used, comparison and reconstruction

1. Select a component in **Browser**. In **Revisions**, choose the exact
   draft or release to inspect. The heading above the detail tabs shows
   the selected revision. The main list can still show a newer revision.
2. **BOM** totals physical occurrences across every level. For example,
   two copies of a mount containing two pins each contribute four pins.
   A fifth pin placed directly in the top assembly brings the total to
   five. Multiple placements of one revision share a row. Collections
   and unused library parts contribute nothing.
3. **Where used** shows each assembly revision that contains this exact
   component revision. Quantities are per assembly. Avoid adding the
   totals of a subassembly and its parent together. Both tabs mark
   indirect-only rows with ↳. Hover for the direct quantity and each
   contribution. Double-click to inspect the saved revision on that row.
4. **Compare** starts with two numbered releases when available. Choose
   either side to compare any two snapshots of the same part. The assembly
   table shows number, name, quantity, both revision labels and differences.
   **Show changes only** removes unchanged rows. A revised assembly can
   keep the same root file and use different child revisions. Hover over
   the summary for root file fields and direct link changes, or a revision
   cell for its change set and notes. Parts without assembly history
   show property differences. These are file and link comparisons.
   Use the two **Open** buttons to inspect the actual geometry.
5. **Open** reconstructs the selected snapshot in a temporary folder
   for read-only inspection. **More → Export Package** writes the exact
   files to a new folder. Neither action checks out or changes a part.
   The export includes `croft-plm.json`. Its `root` field gives the
   relative path of the CAD file to open. Each entry lists its part
   number, name, revision, SHA-256, total quantity and direct child paths
   with counts. A failure during validation leaves no partial package.
   Keep the folder structure intact to preserve relative CAD links.

The engine keeps direct-only defaults for `bom` and `where_used`.
Pass `recursive=True` for totals or call `relationships` for the
breakdown. Use `configuration(revision_id)` for the inventory alone.
`reconstruct_at(part_id, on, destination)` chooses the effective root
on a calendar date, then follows its saved pins even when those releases
are now obsolete. A gap in effectivity returns an error. For releases on
the same day, use `reconstruct(revision_id, destination)` for an exact
choice. The browser uses explicit revision selection.

[Native walkthrough and checks](evidence/croft-plm-history/README.md)

## Legacy migration and restore

### Import a converted project

1. Close the legacy documents. In **Parts → Convert legacy files…** select
   related top-level files together. Choose a new folder for the copies.
   Keep the original files and the generated `conversion.json` map.
2. In **Croft PLM → Browser → Import**, change the file type to **Legacy
   conversion (conversion.json)**. Select that one map. Use the normal
   `.cadprt` filter for independent files that have already been edited.
3. Review the initial drafts in **Check In**. The map includes unused
   parts. Keep the complete selection to migrate them too. Enter a project,
   title, reason and any component notes. Cancel to leave the catalog as it
   was. Check In records the selected files together. Release is separate.
4. Review the BOM and open the assembly. Keep the `.cadcol` indexes for
   Parts organization. The physical assembly uses only its pinned parts.

Import reads converted files beside the map. It checks file hashes, part
and document identities and placement targets before review and submission.
A changed map, missing required file, active checkout or conflicting newer
content stops migration. Review changes using the normal working files.

### Back up and recover from Preferences

1. Open **Edit → Preferences → Croft PLM → Backups & Recovery…**.
   The button works when the module is off or a local catalog cannot open.
   **Browse** selects a vault for this window only. Choose the managed
   folder containing the marker, objects and backups. Use **Refresh** after
   sync or a connection change.
2. Use **Back up now** to save a snapshot of the connected catalog. The
   new row is selected after a successful save. Manual backup requires the
   active vault and works independently of the automatic backup setting.
   Preserve the complete vault and your working folders. **Unpublished
   edits are only in working files.**
3. To recover, compare the local backup file times, last change dates,
   revision counts, changes and checkouts. Hover over the time to see the
   exact file. An available row passed the catalog checks. An unreadable
   row cannot be restored. Check that Drive has finished syncing and the
   full vault is available locally, or choose another snapshot.
4. Choose **Review restore…**. Confirm the snapshot and choose a fresh
   local database outside synced folders. The suggested path is a new
   folder under local Croft PLM storage. **Cancel** leaves everything in
   place. **Restore copy** checks the catalog, historical links and every
   referenced CAD file before publishing. Existing files are never replaced.
5. **Keep current catalog** leaves the verified copy on disk for later.
   To switch, close open documents first. Choose **Use in Preferences**
   and review the managed folder and local database. This stages the paths
   and enables the checkbox. **Apply** or **OK** connects the copy.
   Canceling Preferences leaves the original connection and keeps the copy.
6. Check the latest change set, exact assembly revision, BOM and checkout
   paths before editing. The original and recovered catalogs may reference
   the same working files. Use only one for further work. To return to the
   original, select its local path and matching vault in Preferences.

[Native screenshots and verification](evidence/croft-plm-native-recovery/README.md)

### Optional console recovery

Keep the vault including its hidden marker, objects and backups available
locally. Preserve the original database, any SQLite sidecar files and your
working folders separately. **Unpublished edits are only in working files.**
Use a separate local folder outside Drive for the restored catalog.

1. Close working documents and disable Croft PLM in **Edit → Preferences**.
   Close other instances using this catalog. Open the FreeCAD Python console.
2. Substitute the actual vault path. The inventory shows the newest file
   first. Check the last change time, revision count and checkout count.
   Rows with an error cannot be used. Inventory checks database structure.
   Restore also checks every historical assembly layout and CAD file.

```python
from croft_plm import list_backups, restore_database
vault = r"G:\My Drive\Croft PLM"
choices = list_backups(vault)
for i, item in enumerate(choices):
    print(i, item)

```

3. Choose the required snapshot by index. Replace the example index and
   destination below. The destination must be a new file. Restoration
   refuses to overwrite a database or attach to leftover SQLite sidecars.

```python
index = 0
destination = r"C:\CroftRecovery\catalog.sqlite"
recovered = restore_database(choices[index]["path"], destination, vault)
print(recovered)
```

4. In **Edit → Preferences → Croft PLM**, select the same vault and the
   returned local path. Enable and apply. Check the latest change set,
   exact assembly revision, BOM and checked-out paths before editing.
   Use only one catalog for further work. To return to the original,
   disable the module and reconnect its original database and vault.

Opening a schema 1, 2 or 3 catalog verifies the vault and saves a standalone
pre-upgrade snapshot before upgrading inside one transaction. An interrupted
upgrade rolls back. Restoring an old backup preserves the source snapshot.
Active checkouts in the snapshot retain their original working paths.
An unavailable working file can be recovered separately or its checkout
ended. The database cannot supply changes made since the last check-in.

[Migration screenshots and verification](evidence/croft-plm-recovery/README.md)

## Revision service

The [revision service](../src/Mod/FreeCADPlus/croft_plm/engine.py) uses
ordinary Python and SQLite. The [adapter](../src/Mod/FreeCADPlus/freecad_plus/plm.py)
accepts saved independent parts. No Google account access is needed.
Schema 2 added project membership. Schema 4 preserves those links.
Keep the local database and vault paired. Prefer a separate local
database folder for each workspace.

[Installed controls and checks](evidence/croft-plm-ui/README.md)

## Use from a FreeCAD Python client

Choose an empty vault directory, for example a dedicated folder under
Google Drive. Keep the working files and local database outside that
directory. Supply `database=` to select a local path explicitly. The default
on Windows is `%LOCALAPPDATA%/Croft PLM/catalog.sqlite`. A catalog is bound
to one vault by a permanent workspace UUID. A missing vault, mismatched
marker or incompatible database fails without reinitializing the catalog.

The following example uses caller-supplied `vault` and `assembly_path`.
Check in the full physical graph on initial registration. Open documents
must be saved first. Review the selected parts before using release.

```python
from freecad_plus import plm

with plm.open_catalog(vault) as catalog:
    plan = plm.prepare(catalog, assembly_path, include_dependencies=True)
    revisions = catalog.check_in(plan, note="First fit check")
    # revisions maps each permanent part UUID to an exact revision UUID.
```

To work on a subset, give `prepare` a list of saved filenames. For each
unselected direct dependency supply `pins={part_uuid: revision_uuid}`.
The adapter verifies its physical subtree against those exact bytes.
An optional `notes={part_uuid: text}` records the reason for each edit.
One check-in creates one change set. An unchanged file with unchanged
references reuses its existing revision. Only actual changes enter the
change log. The optional folders in Parts have no BOM quantity.

```python
with plm.open_catalog(vault) as catalog:
    # Choose only the active drafts that are ready.
    promoted = catalog.release(draft_ids, on="2026-12-14", note="Fit verified")
    exact = promoted[assembly_draft_id]
    quantities = catalog.bom(exact)
    restored = catalog.checkout(exact, new_directory)
```

A checkout publishes writable copies in a new directory and returns the
root file path. Open that path with FreeCAD Plus. For an intentional
revision derived from an older configuration, pass
`bases={part_uuid: old_revision_uuid}` to `prepare`. Select the old child
pins explicitly to preserve earlier interfaces. To bring in a newer
child, select its actual saved file and pin that revision in the next
parent check-in. A release never searches for the latest child. Use an
independent file copy for an entirely new engineering identity.

## Revision and lifecycle rules

- The existing schema 11 part UUID is the primary key. The hidden decimal
  auto-number has its own unique constraint. Unicode-normalized,
  case-insensitive part numbers stay reserved for their original part,
  including after renumbering. Display names can repeat. Each snapshot
  keeps its own number, name, document UUID and exact bytes.
- Initial drafts are V00-A, V00-B and so on. Promoting one creates V01.
  V03-B promotes to V04. Labels use at least two digits. After Z comes AA.
  Abandoning a draft records the decision, preserving its bytes and label.
  A new draft takes the next available letter. Only the latest active
  draft can be promoted. Releases and obsolete snapshots remain readable.
- Dates are inclusive at the start and exclusive at the end. A new
  release closes its predecessor on its start date. Same-day releases
  retain separate IDs and history, with the last release effective that
  day. Call `effective(part_id, on)` for date selection or `revision(id)`
  to retrieve an exact historical configuration. `head` includes abandoned
  drafts so stale writes can be rejected.
- A parent can be released with its selected child drafts or after those
  exact drafts are promoted. Other drafts block publication. Every
  occurrence retains its own ID, owner-relative locator and exact child
  revision. A superseding release cannot rewrite an existing parent.
- `history`, `changes`, `status`, `by_number`, `where_used`, `bom` and
  `compare` expose revision records, lifecycle, notes, quantities and
  differences in file hashes, names, numbers and placement pins. Geometric
  comparisons are outside this service.

## Data integrity and recovery

The [schema](../src/Mod/FreeCADPlus/croft_plm/schema.py) uses foreign keys,
strict tables, append-only records, sealed placement lists, UUID identities,
workspace membership, actor attribution and a version/application stamp.
One local owner operates it today. Separate readers and a serialized
write transaction use SQLite WAL. Each check-in carries an expected head.
A stale write or failure on any selected part rolls back the entire SQL
change. Immutable hash-addressed bytes are staged before catalog commit.
A failed transaction can leave unreferenced blobs for later reconciliation.
There is no automatic deletion, authentication or cross-machine locking.

The [vault](../src/Mod/FreeCADPlus/croft_plm/vault.py) stores blobs under
`objects` and standalone SQLite snapshots under `backups`. Closing a
changed catalog creates a backup. `backup()` creates one on demand and
returns the path. Live transactions commit locally without waiting for
cloud sync. Keep the entire vault, including its marker. A database
snapshot alone cannot recover missing CAD bytes. `verify()` checks
database integrity and all referenced artifacts. Cloud availability
and synchronization remain the responsibility of the local Drive client.

For the [native recovery workflow](#back-up-and-recover-from-preferences), use Croft PLM Preferences.
For console recovery, close the live catalog and call
`croft_plm.restore_database(snapshot, new_local_database, vault)` and
open the returned path with the same vault. It checks the schema, workspace,
foreign keys and hashes before publishing. Never run two active copies of
a restored catalog as independent writers. Never open a synced backup
directly as the live database.

[Step 2 engine checks and rollback](evidence/croft-plm-engine/README.md)
