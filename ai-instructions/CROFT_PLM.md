# Croft PLM · Step 2

The [revision service](../src/Mod/FreeCADPlus/croft_plm/engine.py) runs in
ordinary Python with SQLite. The [FreeCAD adapter](../src/Mod/FreeCADPlus/freecad_plus/plm.py)
accepts saved independent parts. Loading FreeCAD Plus leaves PLM off. This
step adds no toolbar, dialog, Save interception, file conversion, Google
account access or background process.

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

For recovery close the live catalog. Call
`croft_plm.restore_database(snapshot, new_local_database, vault)` and
open the returned path with the same vault. It checks the schema, workspace,
foreign keys and hashes before publishing. Never run two active copies of
a restored catalog as independent writers. Never open a synced backup
directly as the live database.

[Installed checks and rollback](evidence/croft-plm-engine/README.md)
