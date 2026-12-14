# Croft PLM engine verification · December 14, 2026

The [installed transcript](installed.txt) covers 47 checks in FreeCAD Plus
2.0.0 with an isolated profile and disposable local directories. All passed.
Ordinary startup loaded neither PLM module. The test explicitly imported
both from the installed application. The 16 standalone engine checks also
passed in stock Python.

| Suite | Passed | Scope |
| --- | ---: | --- |
| TestCroftPLM | 16 | Revision labels, same-day effectivity, stale writes, abandonment, historical numbering, notes, database constraints, atomic release, hash failures, backup and recovery |
| TestPLMAdapter | 6 | Physical links, selective check-in, changed inputs, historical geometry, independent copies, legacy refusal |
| TestCollectionPanel | 7 | Independent files and collection controls |
| TestPartIdentity | 7 | Identity, numbering and sorting |
| TestSingleTabStorage | 11 | Save, Undo, mesh updates and hidden owners |

The native fixture used a wing with two placements of a pin, plus an
unplaced washer in a library. Registration produced two part records.
The first release pinned both placements to a 12 mm pin. After a 19 mm
replacement, the old release retained its pins. With the original working
directory moved away, a restored SQLite backup reproduced both native
assemblies. Placement, shared ownership and solid volumes matched.
A separate test changed a child after inspection and verified that the
parent check-in failed without adding a record. No real CAD files,
owner database or cloud sync were used.

Run `python -B src/Mod/FreeCADPlus/TestCroftPLM.py -v` for the core checks.
Use an empty FreeCAD GUI with a disposable `PLUS_TEST_DIR` and profile
for the five test classes named above. Run the classes themselves to
avoid rediscovering imported fixtures.

## Local rollback

Start from source commit `a68221921b3bed01b5b770a573dbe7989039f4d9`.
The installed change added seven scripts and replaced no files. See the
[SHA-256 manifest](installation.json), also retained in the private sibling
folder `../rollback/pre-plm-engine-a68221` relative to the repository root.
With FreeCAD closed, check hashes before removing only those additions.
Retain any later edits and keep all catalog and vault data. Reverting the
adapter alone does not undo a check-in or a release.

[Storage and API guide](../../CROFT_PLM.md)
