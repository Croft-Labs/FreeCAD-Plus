# Parts and collections file contract

Phase 3 connects the [metadata contract](../src/Mod/FreeCADPlus/freecad_plus/file_contract.py)
to [native split storage](../src/Mod/FreeCADPlus/freecad_plus/split_storage.py)
in the development app. It reads schemas 1–11. No PLM service or database
is required.

## United Clones

Select solid bodies in direct child occurrences and check **Unite bodies**
in Clone. A single local result can drive a pattern or another feature.
The native union keeps face subdivisions so materials can differ on a
shared plane. On an exactly coincident exterior patch, the first matching
source wins. Line and point styles are common to the result and come from
the first source. The child files remain unchanged.

The [derived feature](../src/Mod/FreeCADPlus/freecad_plus/derived_geometry.py)
uses `FreeCADPlus.DerivedGeometry.3` for this option only. Open such files
with the updated reader. Ordinary Clone and Extract retain their formats.
The first occurrence and object use Source and SourceObject. UniteSources
holds the other local occurrence links and whole-object paths. UniteSourceIds
checks external object identity on a revision change. UniteFinish records
inherited face materials separately from edits applied to the parent.

Excluding any input freezes the complete result. Reconnecting the last
excluded child resumes recomputation. If an external body was replaced,
the last valid result remains available. Edit the Clone in History, remove
the missing row and select its replacement. Check the preview and accept.
The existing result and downstream references keep their identities.
If a geometry edit disconnects the bodies, correct the source placement
or edit the Clone to use a connected set before relying on the result.

## Excluding an independent child · December 15, 2026

Promote the needed bodies with **Clone**. Pattern the local results and choose
**Part Type → Excluded** on the direct child in Assembly. Save the parent.
Reopening it can now use the promoted geometry with the child file offline.
To update the geometry, change the type back, update the source and verify the
results before excluding it again. For an older display-only exclusion, select
Excluded again and save the parent. Legacy multi-part files keep their shared
document and display behavior.

[Excluded occurrences](../src/Mod/FreeCADPlus/freecad_plus/excluded.py)
preserve the schema 11 placement link, occurrence ID, target part ID and
placement. A local empty target stores the owner-relative locator and the
expected part and document UUIDs in PlusExcludedSource. It owns no component
geometry. Promoted results retain the local occurrence and native object path.
Their external SourceObject links disconnect until restoration. The last
live placement releases the native import. Hidden clean dependencies can close
when unused. Native Undo must reopen the source before restoring its links.

Ordinary native preflight checks the dormant record locally. Croft PLM also
verifies the complete physical placement graph and pins the exact snapshots.
Copies rebase dormant paths alongside native references. The older display-only
reader cannot validate the local target. Use an updated reader for files saved
with unloaded children, or reconnect them before sharing with an older reader.

## Using independent files and collections

In **Components → Parts → Files & collections**, choose **New independent
part** and give it a new `.cadprt` filename. This is the opt-in entry point
for one definition per file. **Add existing part** places saved independent
parts under the visible file's definition. **Create child part** creates and
places one in a single operation. Save the parent after placement. The
ordinary New command and existing multi-part documents keep their previous
format.

1. Choose **New collection** to create an empty `.cadcol` or **Open part or
   collection** to browse an existing index. Opening a group is temporary.
   Double-clicking its first member with no model open establishes the tab.
   Further members can be edited in that same tab.
2. Right-click a folder to add part files or other collections, remove
   members, or locate a moved file. Membership changes update that index
   immediately. Removing a member preserves its file and its placements.
3. **Attach collection** keeps a folder with a saved independent part or
   assembly. Save the host to persist the attachment. **Detach collection**
   removes the folder from this view or removes the saved attachment from
   the host. Host attachment edits participate in Undo.
4. Double-click to edit. **Save** follows the edit target. Return to the
   assembly root to save its changes, or use **Save All**. If the host closes
   while a collection-only member still has unsaved changes, that member
   gets its own tab.
5. **Refresh collections** reloads indexes after an external change or
   reconnection. A missing group is empty and marked unavailable. Required
   parts stay visible at the root or under another available group.
6. **Convert legacy files** accepts closed inputs and publishes verified
   copies and a conversion map in a new folder. Select related top-level
   documents together. Preserve the originals and the map.

[Working panel screenshots and checks](evidence/parts-collections-phase9/README.md)

### Storage entry points

- `document.new_document(name, split=True)` creates a schema 11 definition.
  Persist it with `document.save_document`. The file root uses a separate
  display label so a definition such as M5 retains its exact name.
- With the parent saved, `file_actions.create_linked_file(host, path, owner=definition)`
  stages a new child in the destination directory and places it under that
  definition. Existing destinations are refused. Save the changed parent
  explicitly. Undo of a placement leaves the independent child file intact.
- Use `hierarchy.add_child` or `add_children` for existing saved split parts.
  Last-instance removal drops the direct import in the same transaction.
  `external.save_definition` writes only the owning document.
- `document.open_document` checks the saved graph before native restore.
  Native Save, Save As and Save Copy also check live references. Collection
  metadata is preserved verbatim. Collection resolution is an explicit,
  separate operation.

The independent copy service writes physical child paths relative to the
new owner. Move the owner and its dependencies together, retaining their
relative layout. Older copies with absolute links are unchanged.
[Relocation test and rollback](evidence/portable-assembly-copy/README.md)

### Single-tab editing

Open the top-level assembly normally. Its required children load in the
background. Editing an occurrence or an isolated definition keeps the
assembly tab active. Selecting another row alone leaves the edit target
unchanged.

| Command | Split assembly behavior |
| --- | --- |
| Save | Use the file that owns the active Edit target. At file level use the assembly. If the occurrence is stale, stop without writing. An edited subassembly retains the normal prompt for modified dependencies. |
| Save All | Use the native command across open files, including hidden owners. |
| Save As and Save Copy | Keep the visible document as the target. |
| Undo and Redo | Follow the tab's chronological native history across part switches. Recompute the linked graph after the entire transaction group. |

After a child-only save, an older assembly can produce native link timestamp
warnings on reopen. Validate identities first, then refresh the assembly in
memory. Recheck external clones even if both saves occurred within one
second. Opening never publishes refreshed files. See the [single-tab
checks](evidence/parts-collections-phase4/README.md).

### Collection membership

The [collection store](../src/Mod/FreeCADPlus/freecad_plus/collection_store.py)
provides the phase 5 backend. No panel or file association changes are needed
to run it. For example, given saved split parts and an open split assembly,
the following calls create nested hardware collections and attach them.

```python
from freecad_plus import collection_store as store, collection_links

metric = store.create(folder / "Metric.cadcol", ["M5.cadprt"])
metric = store.save_members(metric, [*metric.members, "Washer.cadprt"])
hardware = store.create(folder / "Hardware.cadcol", [metric.path])
collection_links.set_attachments(assembly, [hardware.path])
```

- `create` and `save_members` publish one collection at a time. A filename
  is relative to its owner's directory unless supplied as an absolute path.
  The stored path is always relative. `read` returns a snapshot. Pass its
  references in the desired order, retaining any offline entries. Omit a
  reference to remove membership. This leaves its target file intact.
- `resolve(snapshot)` checks nested membership. `collection_links.attached(doc)`
  reads the optional groups for a saved split document without opening their
  members. Inspect the list-level `error` before treating it as empty. Each
  member has its own `error`, ordered `children` and original `reference`.
  Use `binding` for comparisons across groups. It is the verified canonical
  path and identity, or `None` for an unavailable item.
- `set_attachments` replaces the ordered list as one Undo step. Include
  each retained member's `reference` when adding or removing other groups.
  Save the owning document explicitly. Editing a separate collection file
  is independent of native Undo. Remove a mismatched reference explicitly
  before adding a different identity at its path.

### Independent file operations

The [file services](../src/Mod/FreeCADPlus/freecad_plus/independent_files.py)
are available to the Parts panel and Python callers. For example, given an existing empty folder,

```python
from freecad_plus import collection_store as store, file_actions, independent_files as files

pin = file_actions.create_part(folder / "Pin.cadprt")
metric = store.create(folder / "Metric.cadcol", [pin.FileName])
kit = store.create(folder / "Hardware.cadcol", [metric.path])
opened = files.open_file(kit.path)
owner = files.open_member(opened, [opened.members[0], metric.members[0]])
fork = files.copy_part(owner, folder / "Long pin.cadprt")
backup = store.copy_collection(kit, folder / "Saved.cadcol", preserve_identity=True)
```

- Creating a part leaves a saved, hidden owner with no placement in any
  assembly. Opening a collection only reads its index. Pass the actual
  references along a route to open a nested group or part. The service
  checks each reference and reuses a loaded owner. Native members open
  hidden by default. Save edits with `document.save_document(owner)`.
- `copy_part` snapshots the current state of a previously saved split
  document, including finished edits since Save. It returns the new path.
  An independent part uses the destination stem as its definition name.
  It gets new document, part and local occurrence UUIDs. Its children
  remain shared. Local dimension references follow the new document.
  `copy_collection` gives a group its own ID and returns a new snapshot.
  It copies only the index. Both operations refuse occupied destinations.
- For recovery or relocation, use `preserve_identity=True`. The original
  stays in place. Both copy modes recalculate relative collection locators
  across folders, including missing targets. Unreadable attachment text
  survives same-folder copies and blocks a cross-folder copy. Native Save
  Copy can serialize absolute physical links. Use the explicit copy service
  for these operations. Ordinary Save As and Save Copy commands are unchanged.
- Update each affected owner explicitly with
  `store.relink_member(snapshot, old_reference, replacement_path)` or
  `collection_links.relink_attachment(doc, old_reference, replacement_path)`.
  Both verify the original identity at the chosen path. The first returns
  a saved snapshot, the second is undoable and needs a separate Save.
  Physical links still use the native recovery service. No copying or
  relinking operation deletes the old files or updates other users of them.

### Legacy conversion

The [phase 8 converter](../src/Mod/FreeCADPlus/freecad_plus/legacy_split.py)
is available from the Parts panel and from Python in FreeCAD Plus.
Use a new destination under an existing folder. Pass closed, saved Plus
documents. For example, with `source` and `output` as existing directories,

```python
from freecad_plus import legacy_split

report = legacy_split.convert(source / "Aircraft.cadprt", output / "Converted")
```

Pass a list of top-level paths in one call to convert shared dependencies
once. The service preflights all required imports, even catalogs with no
placements. It accepts legacy Plus inputs only. A closed file with the
same native UUID at another path remains a distinct source. The usual
case-insensitive open-filename guard applies across the batch.

| Output | Contents |
| --- | --- |
| One numbered `.cadprt` per definition | Fresh document and part UUIDs, original modeling objects and native IDs, and one new occurrence ID per child placement. Repeated placements share their target. |
| One `.cadcol` per source file | Original definition order including unused parts, any new root assembly and the source's directly imported collections. |
| `conversion.json` | Original absolute paths, hashes, document UUIDs, object names and IDs, mapped files, part and placement identities, collection IDs and initial output hashes. Keep the report private if the paths are sensitive. |

Read each source's `primary` field to find its assembly or displayed part.
A single local root placement retains its pose and display settings. More
than one root placement, or a single external placement, creates a separate
assembly. An unplaced library has a null primary. Open its collection.
Only the primary attaches its source collection. Every physical dependency
uses a direct part link.

The converter stages files beside the destination, moves them within
staging and reopens every result before publishing the directory. Lost
references, unsupported cross-part dependencies, changed geometry or
changed input bytes stop conversion. Keep the originals for rollback.
Use a new directory for another run. Each run generates new identities.
The map describes the conversion instant and is never updated by later edits.

## Two kinds of file

| File | Payload | Owns | Opens on its own |
| --- | --- | --- | --- |
| `.cadprt` | Native FreeCAD archive, Plus schema 11 | One part definition, its modeling history and any placed children | Yes, including its required references |
| `.cadcol` | UTF-8 JSON, collection schema 1 | An ordered list of references | Yes, as a Parts workspace |

A part can own geometry, child placements, or both. An assembly therefore
uses the ordinary part format. A collection can list that assembly. The
collection itself can never be placed, carry geometry, own constraints,
create BOM quantities or drive recomputation.

## Native part contract

Retain the document root, its fixed frame, and the native definition and
occurrence objects. Both the marker and the schema must match. A single
definition in an older file does not identify it as a split file.

| Location | Field | Requirement for schema 11 |
| --- | --- | --- |
| Native document | `Uid` | Retain the FreeCAD document UUID. |
| File root | `PlusFormat`, `PlusSchema` | `FreeCADPlus.ComponentDocument`, integer `11`. |
| File root | `Definitions`, `Group` | One local definition and one local root display link to it. The display link is outside the BOM. |
| Definition | `PlusPartId` | Permanent engineering identity, stored as a UUID string. |
| Child instance | `App::Link.LinkedObject` | Link directly to the external file's sole definition using its native target name. |
| Child instance | `PlusOccurrenceId`, `PlusTargetPartId` | Stable UUID for this placement and expected engineering identity of its target. |
| File root | `Imports`, `ImportIdentities` | One direct native root link per distinct placed component file, with matching native document UUID in the same order. |
| File root | `PlusCollections` | Optional string containing an ordered JSON array of collection references. Default to `[]` when absent. |

The new identity fields are read-only string properties. Keep existing native
object names, local IDs, link placements, visibility, pattern and solver
ownership, history, expressions and mesh source links. Preserve native
validation of permitted derived geometry through child links. Component
classification and identity checks supplement those validations.

Every child occurrence binds independently of the Parts workspace.
Two M5 screws have two occurrence IDs, one shared definition and one direct
file import. The screw's own dependencies are resolved in its file. Never
use a collection path as a fallback for a missing physical link.

## Collection and attachment encoding

A `.cadcol` contains exactly these keys. This example lists a part and a
nested collection. The same part record shape addresses an assembly.

```json
{
  "format": "FreeCADPlus.Collection",
  "schema": 1,
  "id": "382e5cbc-b759-4b11-91ce-efbf8dc809c9",
  "members": [
    {
      "kind": "part",
      "path": "Metric/M5.cadprt",
      "id": "66aa779b-0865-455e-b6c1-31291a760fec",
      "document_uid": "1ebc5678-4bf5-4b11-9cb3-ceac4c0bc059"
    },
    {
      "kind": "collection",
      "path": "Washers.cadcol",
      "id": "942adb49-4d17-4062-8736-26998c4f7ec0"
    }
  ]
}
```

The owning assembly's `PlusCollections` property could contain this text.

```json
[{"kind":"collection","path":"../Hardware.cadcol","id":"382e5cbc-b759-4b11-91ce-efbf8dc809c9"}]
```

A part reference pins both `PlusPartId` and `Uid`. A collection reference
pins its collection ID. Preserve member order, including empty lists.
Reject duplicate keys, unknown fields, wrong types, unsupported schemas,
duplicate direct paths and direct self-membership. Attachment lists accept
only collection references. A collection carries no view or file-opening
commands. Use the file stem as its default display name.

## Identity and resolution

- Mint opaque UUIDs with UUIDv4 on creation. Store canonical lowercase,
  nonzero UUID strings. Names, part numbers, filenames, paths and labels
  remain editable attributes. Keep the existing native naming safeguards.
- Save, check-in, rename, relocation and editing through an assembly retain
  identity. An independent copy receives new part and document identities
  and new IDs for its own placements. References to unchanged shared targets
  retain their identities. A new placement gets a new ID. Repositioning,
  Undo/Redo and deliberate replacement in the same slot preserve that slot's
  ID. Repeated nested instances use the full occurrence path.
- A recovery copy preserves IDs. A part revision retains its engineering
  identity. Two saved revisions can even share the same native UUID.
  Identify an open target by its canonical path **and** expected identities.
  Keep the existing case-insensitive open-filename guard. A different path
  never substitutes solely on a matching name, UUID or part number.
- New reference records use forward slashes relative to the file containing
  the reference. Leading `../` segments allow sibling libraries. Absolute
  paths, drive prefixes, URLs, backslashes and embedded `a/../b` are invalid.
  Require an owner-relative locator before publishing a new relationship.
  Native FreeCAD Save Copy can serialize absolute XLinks. Validate these
  through owner-relative paths without rewriting the native XML. Keep
  legacy native path handling intact. Resolve each path against its own
  parent, then check the actual target type, schema and identities. Recheck
  duplicate aliases and cycles on canonical paths before binding.
- Relinking must be explicit and verified. A different identity requires
  deliberate replacement. Recalculate locators on move without silently
  rewriting dependent files. No sibling-folder scan or automatic substitution.
- Validate the physical component graph and the nested collection graph
  separately. Each permits shared descendants and rejects cycles. Membership
  ends at a part. A collection listing an assembly that attaches that
  collection is legal. Never follow that attachment back through the member.

## Failure and presentation rules

| Condition | Required behavior at integration |
| --- | --- |
| Missing, wrong or incompatible physical component | Report the unresolved component through native preflight. Never open an apparently complete but incorrect assembly. |
| Missing, wrong, corrupt or cyclic attached collection | Preserve its reference and order. Show an unavailable empty group. Keep the assembly usable. |
| Damaged or future attachment text | Keep the raw value, report an optional metadata problem and prevent accidental replacement with an empty list. Never make native graph validation depend on decoding it. |
| One missing collection member | Keep its unresolved record. Continue showing valid siblings. |
| Collection removed or unavailable | Existing placements survive. Show required parts at the root unless another available collection organizes them. |
| Same bound part in multiple available collections | One definition, one row per applicable group, no extra root row. Preserve every physical occurrence. |

For example, losing Hardware.cadcol leaves both installed M5 screws in
Assembly and one definition at the Parts root. Reattaching the verified
collection moves that row back under Hardware. Phase 5 supplies the verified
membership data. The Parts panel uses the verified path and identity for grouping.

## Compatibility and rollback

1. Keep ordinary New and self-contained exports on schema 10. Read both
   layouts. Never reinterpret a legacy `Imports` entry as optional. Reject
   newer unknown schemas without rewriting them.
2. For legacy files, preserve the source path, document UUID and native
   definition name together. Reuse the existing object IDs for validation.
   Bind each source definition once in the conversion map, including
   unused definitions and repeated shared children. No implied conversion
   on open, save or attachment. A split target must already have a part ID.
3. Preserve physical root placements during conversion. If multiple root
   placements carry engineering meaning, represent them in a separate assembly
   definition. A collection alone cannot preserve placements or constraints.
   Block conversion on unresolved ownership or data loss. Retain the current
   self-contained multi-part export in the legacy format until an equivalent
   export path is proven.
4. Publish only verified copies in a new destination after reopen, dependency
   and geometry checks. Keep all source files and the identity map for recovery.
   Older apps cannot be assumed to read schema 11. Restore the original
   documents with the [phase 1 checkpoint](evidence/parts-collections-phase1/README.md)
   when rolling back.

## Verification

From the repository root run `python -B src/Mod/FreeCADPlus/TestFileContract.py -v`.
The source-only suite checks the reference records, independent identity
and placement rules, cycle detection, and reads the four phase 1 archives
without modifying them. See [phase 3 native checks](evidence/parts-collections-phase3/README.md)
for persistence and physical reference tests. See [phase 5 checks](evidence/parts-collections-phase5/README.md)
for collection storage and native attachments and [phase 7 checks](evidence/parts-collections-phase7/README.md)
for independent file operations. See [phase 8 checks](evidence/parts-collections-phase8/README.md)
for legacy conversion. See the [panel and installed checks](evidence/parts-collections-phase9/README.md).
