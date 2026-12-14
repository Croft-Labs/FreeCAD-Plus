# Croft PLM Step 9 · Migration and recovery

## Native walkthrough

The installed FreeCAD Plus development runtime converted copies of the
legacy aircraft documents. Their original hashes matched after conversion.
With the original folder offline, **Import** opened the conversion map in
[Check In](import.png). The seven components were saved together and then
released. The assembly contained two hinge pins and two mounting plates.

After disabling the module and taking the converted folder offline, the
test restored a backup to a new database. Preferences saved the new path.
After the PLM controller restarted, the [recovered BOM](recovered.png)
still contained the five component types under the aircraft. Export
reconstructed six distinct files including the assembly. The unused
spacer stayed in the project and out of the BOM. FreeCAD read the expected
volume. The original catalog hash was unchanged. [Walkthrough log](walkthrough.txt).

## Regression coverage

The staged and installed runtimes each passed these suites with no skips.

- [124 PLM, identity, collection panel and independent file checks](installed.txt)
- [100 conversion, link, storage and backup cleanup checks](legacy.txt)

These tests use isolated profiles, disposable vaults and synthetic CAD data.
They cover cancellation, changes during import, catalog identity and
history, damaged files, restored checkout state, stale recents and the
disabled startup path. No owner documents or live Google Drive sync were
used.

## Compatibility and failure checks

The following historical engines created synthetic SQLite catalogs with
two placements of a single pin. Both the staged and installed engines
verified each catalog, listed its backups, restored the earlier snapshot
and reopened the copy. Workspace identity, original revisions, file hashes,
BOM totals and where-used counts survived. The source snapshots retained
their original schema.

| Source schema | Source commit | Additional state checked |
| --- | --- | --- |
| 1 | `f1a00dca6d` | Original release history |
| 2 | `786f94e46b` | Project membership |
| 3 | `48b8998178` | Active checkout |
| 4 | `dd4bd34d12` | Current schema with no upgrade |

For a rollback rehearsal the previous schema 4 engine created a nested
assembly. The installed engine updated the pinned dependencies and
reconstructed the earlier configuration by date. The previous engine
then reopened the catalog, verified both versions and recovered each pin
with its original contents.

An isolated process exited during an open write transaction. Reopening the
database retained the committed record and discarded the pending record.
An injected SQL failure during a schema 2 upgrade left schema 2 intact
with a usable pre-upgrade copy. Restore tests rejected missing schema
guards, incomplete change history, unsafe relative links, damaged content,
wrong vaults, occupied destinations and leftover SQLite sidecar files.

## Installation and rollback

The [installation manifest](installation.json) records SHA-256 hashes
for eight scripts. The source, staged and installed files matched. The
previous files are in `../rollback/pre-plm-recovery-dd4bd34` relative to
the repository. To roll back the application, close FreeCAD, verify the
current and previous hashes and preserve any later changes before copying
those scripts back. The desktop shortcut and launcher are unchanged.

[Migration and database recovery guide](../../CROFT_PLM.md#legacy-migration-and-restore)
