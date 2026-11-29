# Combined Boolean — November 28, 2026

Owner instruction: implement FreeCAD Plus Boolean Union, Subtract and Intersection;
record Section as a modeling feature to revisit while rounding out functionality.
The existing approved native Qt proposal was checked in companion session
`28689f960864`, fingerprint
`94c01fa40bb30ba9842dc9cff2b145c83751e29d40bb18c846076167864c5bc7`.
Scope and freshness passed. Chat authorized implementation; no tool approval
state was changed on the owner's behalf. Archived [proposal](preview/boolean-proposed.png)
and [proposal checks](preview/ui-checks.json) are distinct from installed screenshots below.

## Delivered behavior

- One Boolean ribbon entry with Union / Intersection / Subtract radio buttons.
  Ordered target/tool preselection and whole-solid promotion of valid face/edge picks.
  Click-add, Shift-remove, Delete, Remove/Clear and selected-tool swap.
- One owned solid target and multiple owned solid tools. Intersection is common to
  every input; Subtract removes all tools. Disconnected output pieces become separate
  Bodies sharing one editable recipe. Imported component ownership is preserved.
- Keep tool bodies defaults off; source geometry remains in History. Editing,
  switching operations, source recompute, Undo/Redo, retargeting and save/reopen are
  checked. Removed inputs restore their original visibility unless another Boolean
  still consumes them. Cancel restores source display without creating history.
- Result and Inputs previews, automatic/manual updates, result name, Refine and
  advanced fuzzy tolerance. Target preview follows the configured selection color.
  Quantity fields retain units, formulas and extra entered decimal precision.
- Existing native features retain their native editors. Ordinary documents and
  non-solid Part preselection retain native behavior. Classic card labels remain.
- Section remains available and unchanged. Its future modeling/curve workflow is
  recorded separately in the roadmap; no relocation or implementation is included.

## Verification and installation

- [Native build](native-build.txt) passed for PartGui, PartDesignGui and scripts.
- [44 distinct staged checks](staged-result.json), [log](staged-tests.txt), plus
  [the final selection-color check](selection-color-result.json) passed.
- **[45 installed checks](installed-result.json) passed**, zero failures/errors:
  [full scoped log](installed-tests.txt). Coverage includes all operations, invalid
  geometry and inputs, owned/reference/excluded occurrence handling, multi-body
  results, downstream features, formulas, transformed bodies, collectors, Cancel,
  command routing, native Boolean conversion/ownership and preserved Section.
- [Installed UI checks](installed-ui.json) passed for all modes, Keep tools,
  same-feature editing and the actual Boolean ribbon button with duplicate entries
  removed. [Fresh-process checks](fresh-process.json) passed for saved Plus Boolean,
  multiple output bodies, original native graphs and Section; Cancel leaves state unchanged.
- All **13** source/build/staged/installed payload hashes match in the
  [installation manifest](install-manifest.json). Owner profile settings and
  desktop shortcuts have unchanged hashes. Only scoped Python files plus PartGui
  and PartDesignGui were installed. Initial and final rollback/loaded-image copies
  remain under the runtime's `validation/boolean28` directory.
- The verified `FreeCAD Plus 2.0.0.lnk` still targets `Launch FreeCAD Plus.bat`
  under `C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus`, with empty
  arguments and that root as working directory. Launcher and `profiles/owner-test`
  are preserved. Restart the owner app to load the native routing update.

All checks used isolated profiles and synthetic documents. Owner processes and
documents were left alone. The unrelated untracked `project.previewfirst.json`
is excluded. [Harness scripts](harness) retain the scoped validation procedure;
their absolute build/workspace paths are specific to this development machine.

## Findings and limits

The [initial build](initial-build.txt) caught a console method capitalization error;
it was fixed before the successful native build. Early fixtures required solid
center-of-mass access, explicit legacy-native construction and handling the new
deferred task rather than an immediately created feature. The [initial test log](initial-tests.txt)
and [intermediate log](intermediate-tests.txt) are retained; the latter run was
stopped after an error-dialog fixture blocked. Final isolated passing runs above
supersede those attempts. No clean full-application-suite claim is made; see the
[existing regression backlog](../full-regression-20261128/README.md).

Only complete solids use this workflow. Invalid, empty/contact-only and completely
removed results are blocked, as is a subtraction that removes no material. If a
source edit changes the number of disconnected outputs, recompute clears stale
geometry and requests editing Boolean to reconcile bodies. Removing an output
with downstream dependencies is blocked until those references are repaired.
Output correspondence uses overlap and proximity, not a guarantee of arbitrary
topology stability across major source changes. New outputs inherit the target's
first authored material; this is not a per-face appearance provenance feature.

## Direct screenshots — working installed functionality

- [Union task](union-panel.png) and [union geometry](union-geometry.png).
- [Intersection task](intersection-panel.png) and [intersection geometry](intersection-geometry.png).
- [Subtract task](subtract-panel.png) and [subtracted geometry](subtract-geometry.png).
- [Inputs preview](inputs-panel.png) and [target/tool geometry](inputs-geometry.png).
- [Keep tools and advanced tolerance](keep-tools-panel.png).
- [Saved feature reopened in a fresh process](fresh-edit-panel.png).

Task-dock grabs and native viewport exports were visually inspected. Capture-only
profiles use software OpenGL because generic whole-window Qt grabs corrupt the
viewport on this machine; owner graphics settings are unchanged.
