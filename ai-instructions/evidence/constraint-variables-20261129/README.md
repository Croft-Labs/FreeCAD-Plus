# Constraint variable names and markers — November 29, 2026

Owner requested a variable indicator in addition to the native driving/driven
indication, followed by implementation. The previous variable-label preview was
refined with `[Variable]` in review `9ecc652f14e2`; production preserves the native
icons, numbers, units, precision, selection and visibility controls. This delivery
covers the Constraints list. Properties/completion surfaces were subsequently delivered in the
[remaining variable-name update](../variable-surfaces-20261129/README.md). Start-tab navigation was also delivered separately.

## Implementation

- Native constraint rows display the existing shared leader alias followed by
  `[Variable]`. Ordinary names and `ConstraintN` fallback labels remain unchanged.
- Tooltips identify driving vs driven (measured) variables. Named filtering includes
  published variables. Registry changes refresh names while editing.
- List rename edits the public variable name through the validated variable draft,
  leaving solver constraint names, property IDs and expression paths unchanged.
- Visibility-only changes do not trigger renames. A redundant visibility transaction
  after label edits is skipped, so a single Undo restores the previous variable name.

## Verification and installation

- Native `SketcherGui` and `FreeCADPlusScripts` build passed.
- Final staged list suite: 3 passed. Installed focused suite: 47 passed, 0 failures
  or errors, including existing variable/formula and measured-dimension regressions.
- Native checks cover names/markers, ordinary and unnamed constraints, driving/driven
  tooltip/icons, visibility-checkbox identity preservation, public rename, external
  rename refresh, invalid names, Undo/Redo and save/reopen.
- Three payloads match source/build/staged/installed hashes where applicable:
  SketcherGui.pyd, sketch_dimension.py and TestVariables.py. Owner settings and
  desktop shortcut hashes are unchanged. Shortcut target remains the existing
  `Launch FreeCAD Plus.bat`, with the same working directory and empty arguments.
- Initial validation exposed a command quoting error and the redundant visibility
  Undo step; both were fixed before installation. No remaining focused failures.
- The installed screenshot is native widget output from a synthetic document.
  User CAD files were not edited. Running sessions need a restart to load the update.

![Installed constraint list](constraints-installed.png)
