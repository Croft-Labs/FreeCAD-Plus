# Assembly-aware Parts activation — December 4, 2026

## Approval and behavior

The owner approved native preview `d0b88ecaae6f` with “Approved. Implement with
check auto populated”. The checked checkbox is therefore explicit owner intent.
Preview inspection confirmed fresh source and scope. [Approval](approval.json)
records chat authority; no companion approval state was edited.

Parts double-click, Edit within assembly and Edit in isolation use the existing
recursive assembly projection to identify the selected definition's membership.
The active assembly itself and all nested/shared/imported members retain the
current root. An outside part becomes the active part and assembly. No link,
placement, shape or component definition is inserted or rewritten.

The warning names the selected part and current assembly. Don't show me this again
starts checked. Suppression is stored only after OK and successful editing entry
at `BaseApp/Preferences/Mod/FreeCADPlus/SuppressAssemblyActivationNotice`. A hidden
notice never bypasses the membership rule. With no current assembly, the selected
part establishes it without an unrelated-assembly warning. Explicit Make active
assembly retains its existing behavior.

Preflight and post-dialog checks protect native edit sessions, pending operations,
the file/view, selected identity and assembly/editing context. Window Close and Esc
reject this pre-activation message; QMessageBox would otherwise route its only OK
button as the Escape action. Failed editing does not promote the assembly or save
suppression. This changes dialog dismissal logic, not the approved visual layout.

## Verification

- **25 staged and 25 installed checks pass**: nine new activation tests, nine
  existing Active Assembly tests, five Active Part Bookmark tests and two
  unaffected Components-panel tests. See [staged](staged-tests.txt) and
  [installed](installed-tests.txt) reports.
- New coverage exercises actual native double-click and context-menu selection,
  checked/unchecked acknowledgement, repeated suppressed activation, root/direct/
  nested/hidden/repeated members, unplaced anchors, imported members and outsiders,
  failed entry, pending operations, changed contexts/tabs, Close/Esc, and saved
  component/assembly reopening through the normal Plus document opener.
- Separate two-process runs verify that a checked acceptance survives a fresh
  application launch and that suppressed activation still changes the assembly:
  [staged restart](staged-restart-read.json),
  [installed restart](installed-restart-read.json).
- Four older Components-panel cases fail identically on the unchanged installed
  baseline: file-origin tree expectations, double-click tab expectation, repeated
  occurrence selection and conflicting imported names. These are excluded from
  the final passing run, not repaired or counted as passing. The full unchanged
  [baseline report](unchanged-baseline-tests.txt) records them.
- During test development, a fixture helper collided with its existing `root`
  property, direct App.openDocument omitted Plus bookmark initialization, and one
  fixture incorrectly expected unimported catalogs in Parts. The helper and opener
  were corrected; the impossible catalog fixture was removed. Existing loaded-file
  assembly coverage remains in the passing suite.

The actual installed dialog, captured before acceptance with the default checked:

![Installed notice](installed-notice.png)

## Build and installation

`FreeCADPlusScripts` builds successfully and copies both new modules/tests:
[build log](build.log). Four payload files are installed with matching source,
staged, built and installed hashes; [manifest](install-manifest.json) and
[source hashes](source-hashes.json). CMake includes both build and install rules.
Owner settings and shortcuts are unchanged; rollback files remain available.
Validation used isolated profiles and synthetic files, never owner documents.
Restart FreeCAD Plus to load the changed panel and notice module.

The focused source/evidence commit is published to the configured origin branch;
remote commit verification is recorded in the implementation chat.
