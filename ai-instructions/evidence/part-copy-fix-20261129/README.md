# Copying inactive parts and showing the source name — November 29, 2026

The owner reported that copying `header 7P` as `header 5P` failed because an
Extrude did not belong to the currently edited component. The exact error was
reproduced using a disposable copy of the referenced Dupont Headers file.

## Cause and correction

Extrude and Revolve shared a recomputation path that validated saved inputs as
new interactive selections. Copying while another component was active therefore
rejected correctly copied features. Their saved-feature evaluation now validates
references against their owning component without depending on the active GUI
editor. Ownership, predecessor/cycle checks and geometry validity remain enforced.
Interactive creation/edit selection retains the existing active-component checks.
This matches the stored-input distinction already used by Loft, Sweep and Helix.

The approved naming dialog adds the read-only line `Copying: header 7P` above
New part name. Names use plain text and wrap; the right-click menu, single naming
field, default suggestion, validation, Create copy and Cancel remain unchanged.
Native Qt preview `976d8e9663f1` was approved explicitly in chat with
“Approve and implement”. Approval was not written to the companion on the owner's
behalf. The owning UI contract is COMPONENT_PANEL.md.

## Validation

- Baseline: exact model error reproduced; the failed copy rolled back its objects.
  Synthetic Extrude/Revolve copy regression reproduced the same ownership failure.
- All 13 staged copy tests passed, including source-name display, unchanged Cancel,
  naming errors, native menu routing, imported sources, independent variables,
  materials, patterns, Boolean history and Undo/Redo.
- Installed: 79 of 81 broader tests passed, including all 13 copy tests. The only
  remaining failures are the two confirmed baseline issues described below.
- Real-model checks create a copy with matching shape types, volumes and areas;
  edit the copy without changing source geometry; preserve edit context; verify
  Undo/Redo, save/reopen and forced recomputation. The original file was never
  written. Private CAD files and detailed model dumps are excluded from Git.
- The broader suite has two established baseline failures: the external plane
  history fixture imports duplicate `Part001` labels, and a Revolve UI test's
  focus simulation does not commit its typed value. Both reproduce in the old
  installed runtime. Logs retain those limitations instead of claiming a clean
  full-suite pass. The new camera assertion checks position/orientation/zoom,
  allowing FreeCAD's automatic clipping-plane adjustment.
- Five installed Python files match build/staged hashes. Owner profile and desktop
  shortcut hashes are unchanged. No native rebuild or new release was needed.

Save work and restart the existing FreeCAD Plus shortcut to load the updated
modules. Then retry Copy part. The owner document was not copied or changed in
place by this installation.

The earlier variable-name surface preview is still awaiting separate approval;
it is not part of this change.

![Installed Copy part dialog](installed-dialog.png)
