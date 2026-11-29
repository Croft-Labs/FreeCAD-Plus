# Document tabs and Start navigation — November 29, 2026

Owner approved implementation in chat: “approved, implement the document tab
changes: disable scroll wheel tab switching, add the + Start tab, put Open File
first, and have files replace the Start tab they were opened from”. The prior
isolated preview was review `8d4acd33a94a`. Chat approval was used; companion
approval state was not changed.

## Implemented behavior

- Wheel events over the document tab bar no longer switch documents. Viewport
  wheel handling and native keyboard navigation remain unchanged.
- A compact `+` control follows the tabs, creates an independent Start tab, and
  remains available with zero tabs or tab overflow. Native document indices,
  dragging and close buttons are preserved.
- Open File appears before New Component. Successful Start actions replace only
  their originating Start at its position. Other Start tabs remain open.
- Canceled or failed opens retain Start. Opening an already-open native file
  activates it without reloading unsaved edits or making duplicate documents.
  Multi-file opening consumes the initiating Start once.
- Normal startup shows one Start, respecting the existing startup opt-out.
  Explicit replacement supersedes the legacy closeStart preference for these actions.
- The delayed recent-file setup timer now has its Start view as QObject context,
  so closing Start cancels the callback instead of accessing a destroyed view.

## Verification and installation

- FreeCADGui and StartGui native builds passed. All 23 workflow checks passed in
  the staged runtime and again in the installed runtime. The existing file and
  part-file regression suites completed 39 tests in each runtime: 38 passed,
  one fixture-dependent fresh-process test skipped, zero failures/errors.
- Checks cover startup, zero/multiple Starts, moved initiating tabs, vertical and
  horizontal wheel input, recent-file and picker opens, cancellation, failed and
  multi-file opens, unsaved existing documents, keyboard activation/navigation,
  overflow, document reordering, close targeting and unsaved-close cancellation.
- Final runs have no access violations, unhandled native exceptions or paint-device
  warnings. The intentional malformed-file test logs an expected archive ValueError.
- Initial validation identified the unbound delayed Start callback, now corrected.
  Other initial harness corrections concerned Windows path comparison and valid
  synthetic PartDesign fixture ownership. No remaining focused failures.
- Two installed payload hashes match the checked build/stage: FreeCADGui.dll and
  StartGui.pyd. Owner profile and desktop shortcut hashes are unchanged. User CAD
  files and the running owner session were not modified. Save and restart to load.
- Screenshots below are real installed native widgets in an isolated test profile,
  not a simulation. Tests create only synthetic Alpha/Beta/Gamma documents.

![Installed startup](startup.png)

![New Start beside documents](new-start.png)

![Plus control with overflowing tabs](overflow.png)

The accompanying macro and runner record the native workflow. The runner uses the
local runtime path and an isolated FreeCAD Light profile; from the workspace run
`start-tabs-validation/run.py installed` using the bundled Python. Regression run:
`start-tabs-validation/run.py installed TestFileWorkflows TestPartsFiles`.
