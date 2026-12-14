# Native Croft PLM backup and recovery

## Installed workflow

The application opened [Croft PLM Preferences](preferences.png) with an
isolated profile and a synthetic assembly. The walkthrough clicked
**Backups & Recovery…**, saved a [manual backup](manual.png) and verified
that selecting an [unreadable snapshot](damaged.png) disabled restore.

FreeCAD restored the selected snapshot to a fresh local database.
[Use in Preferences](complete.png) populated the path while the existing
connection and saved preferences stayed unchanged. **Apply** switched to
the copy. After a controller restart, FreeCAD opened the same assembly
revision with two pin occurrences and valid geometry.

## Regression checks

- [130 staged checks](staged.txt) cover the PLM engine, native UI,
  adapter, identity, collection panel and independent file operations.
- [48 installed checks](installed.txt) repeat the six native backup tests
  and all 42 engine checks. Neither suite skipped any cases.
- Manual backup retry, alternate vault browsing, missing vault, unreadable
  rows, changed snapshots, missing CAD bytes, occupied targets, cancellation,
  disabled startup, applying a recovered copy and open documents are covered.

All checks used disposable local directories. Personal settings, owner CAD
files, live catalogs and Google Drive synchronization were outside the test.
The existing runtime logged a missing preferences icon for the Croft PLM
category. The page and its controls were accessible.

## Installation and rollback

The [installation manifest](installation.json) records the matching source,
staged and installed hashes. The two replaced scripts have original copies
in `../rollback/pre-plm-native-cb6ce02` relative to the repository.
With the application closed, verify the hashes and preserve any subsequent
changes before restoring those copies and removing the added
`freecad_plus/plm_recovery.py` module. The new module is also listed in
the build and install manifests. No schema or launcher change was needed.

[Backup and recovery guide](../../CROFT_PLM.md#back-up-and-recover-from-preferences)
