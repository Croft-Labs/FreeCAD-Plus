# Croft PLM Step 5 · Checkout and change sets

## Verification

The staged copy and FreeCAD Plus 2.0.0 development installation passed
[85 native tests](installed.txt) using separate disposable profiles. All
21 engine tests also passed under ordinary Python. No owner files were
used and the launcher still points to the same development installation.

| Test suite | Passed |
| --- | ---: |
| Native PLM controls | 15 |
| Catalog engine and schema upgrades | 21 |
| Saved-file adapter | 6 |
| Independent files | 18 |
| Part identity | 7 |
| Collection panel | 7 |
| Single-tab storage | 11 |

A separate upgrade used the previous engine from source commit
`c5cbeccb7d` to create a real schema 2 fixture. The installed version
wrote a version 2 backup before upgrading. Project membership, the
revision ID, label and history survived. An active checkout persisted
through closing and reopening the upgraded catalog.

The tests exercise versions 1 and 2 of the catalog, rollback after
part-number conflict, active checkout exclusion, reconnect, duplicate
checkout refusal, closing one checkout, cancel, stale review, an
unavailable unrelated file and abandonment of a checked-in draft.
The restored catalog tests use local test folders. They do not verify
cloud synchronization or multiple simultaneous user accounts.

## Native walkthrough

The staged app used the same scripts as the installed app.
[Three checked-out components](work.png) were available. The
[check-in dialog](group.png) selected two related components.
The [checked-in draft](checked.png) and [change sets](log.png)
show CS-000003. Only the washer remained checked out. Ending its
checkout preserved the local file and the original draft.

## Installation and recovery

Nine Python scripts were updated. See the [SHA-256 manifest](installation.json).
The private originals are in `../rollback/pre-plm-checkin-c5cbecc`
relative to the repository. With FreeCAD closed, verify hashes and
preserve subsequent edits before restoring code. Source baseline
`c5cbeccb7df165862d002f733975324a495b667e` understands catalog versions
1 and 2. Keep schema 3 data with a compatible engine. Use the pre-upgrade
backup only for a separate recovery copy, since it omits later work.
Never overwrite a newer catalog or remove working files during rollback.

[Workflow guide](../../CROFT_PLM.md)
