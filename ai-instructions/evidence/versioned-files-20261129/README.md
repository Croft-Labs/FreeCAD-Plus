# Concurrent versioned files — November 29, 2026

Owner confirmed the failing pair was wire organizer v02 and v03 and requested:
both may be open together; duplicate part names remain rejected when importing;
two files with the same filename must not be open simultaneously.

## Diagnosis and correction

Both revisions store the same document UUID. The old Plus open preflight treated
that as a global identity conflict. Native FreeCAD successfully opens them at their
distinct paths without changing their saved UUIDs. The fix scopes identity to the
actual document/path rather than treating a UUID as globally unique across revisions.

- Open/recovery preflight permits distinct filenames with matching UUIDs. A saved
  file replacing the identity at an already-open path remains rejected.
- A case-insensitive filename check rejects a different path with an already-open
  basename (including extension), and checks dependencies before restoration.
  Reopening the same path reuses its existing document. Original files are not renamed.
- Native XLink paths and each expected target UUID still verify saved dependencies.
  Import validation checks actual document cycles and duplicate catalog targets;
  shared part-name validation still rejects conflicting imported names. Renaming
  the part permits linking two revisions, including save/reopen.
- Variable/quantity resolution uses the owning or active document. Inline editors
  pin the native document name as well as UUID and do not synchronize another
  revision's draft. Unscoped ambiguous lookups fail instead of selecting the first. Pending modeling commands
  also pin their native document identity to reject switches between revisions.
- Assembly counts include document identity. Saved bookmarks retain external file
  paths, while legacy three-element references remain readable in their host context.
- Independent copy metadata maps source document names, variable IDs and transform
  groups separately, preserving references when both revisions are copied together.

## Verification and installation

- Reproduced the original toolbar rejection using temporary copies of v02/v03.
- Six native workflow checks pass in staged and installed runtimes: first/second
  toolbar open, active second view, duplicate filename refusal, Start replacement,
  and byte-for-byte preservation of both owner source files.
- Initial affected regression run: 107 tests, 106 passed and one fixture-dependent
  skip. Final focused copy/navigation/context run: 34 passed, no failures/errors.
- Installed main regression run: 136 tests, **135 passed, 1 skipped**,
  zero failures/errors. Suites cover files, imports, recovery, part copying,
  variables, measured dimensions, active assemblies and navigation/visibility.
- Final modeling-routing acceptance: six additional tests pass in both staged
  and installed runtimes, including current solid and sheet dialogs and rejection
  of a command started in the other revision.
- One separately run legacy test,
  `TestComponentModeling.test_profile_shared_occurrence_rejection_and_native_pad`,
  expects a native Pad editor and fails with `getInEdit() is None`. The same error
  reproduces on exact pre-change HEAD `7d0066f89b` (baseline logs included). This
  existing test failure is not hidden by the passing current-workflow checks.
- The skipped fresh-process copy test requires a fixture produced by its separate
  two-process runner. The dedicated revision copy and reopen tests pass.
- Eleven Python payloads match source/staged/installed hashes. No native binary build
  was required. Owner settings and shortcut hashes are unchanged. Existing running
  sessions require restart to load all module updates together.
- Expected negative tests log filename/identity/import errors. The owner models
  were tested only as temporary copies, never edited or saved in place.

The regression cases are in `src/Mod/FreeCADPlus/TestFileWorkflows.py`. The included
workflow macro exercises the actual toolbar and Start commands. It copies the two
owner files into its isolated validation directory and compares original hashes.
No owner CAD archives or model screenshots are included in this evidence.
