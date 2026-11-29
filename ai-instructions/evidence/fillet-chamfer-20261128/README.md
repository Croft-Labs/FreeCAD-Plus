# Combined Fillet & Chamfer — November 28, 2026

The owner approved implementation with: “Ensure that the fillet and chamfer
dimensions display to the set number of decimal place in the settings by default,
but still allows the user to enter more decimal places. then implement”.
The existing native Qt prototype was refreshed with shared quantity fields in
companion session `bbd990494b3e`, fingerprint
`021caa764aafd0a341a8bde8880727d21df2fbbedf711cdcdd44666826b43c56`.
Scope/freshness were verified; no companion approval state was changed on the
owner's behalf. Direct screenshots below show working installed functionality.

## Delivered behavior

- One Fillet & Chamfer ribbon entry and shared creation/edit task. Radio buttons
  select Fillet or Chamfer; the feature modifies one existing solid.
- Edge/face collector with five visible rows, click-add, Shift-click-remove,
  Delete/Remove/Clear, connected/tangent gestures and list-based picking.
  Faces use native eligible boundary edges. Picks infer the solid; whole-solid or
  sole-result context never implicitly selects all edges. Clear releases context.
- Explicit Use all edges retains the manual draft. Mixed-solid additions are
  rejected without discarding valid references. Ambient active Body is not authority.
- Constant Radius, or Equal distance / Two distances / Distance and angle.
  Conditional Flip direction, Refine, result name and automatic/manual previews.
  Inactive parameter drafts survive operation changes.
- Defaults such as `2.00 mm` follow Settings decimal places; radius, both distances
  and angle accept extra precision. Explicit units and formula dependencies persist.
  `2.123456789 mm` survives save/edit/reopen/recompute. Invalid formulas or geometry
  cannot accept the last valid preview.
- Switching a saved Fillet to Chamfer retains the feature identity. Source edits,
  transformed bodies, imported owners, retargeting, Undo/Redo and downstream native
  features are checked. Existing native Fillet/Chamfer features keep native editors.
- Plus creation commands and edge/face task cards route to the combined task;
  Classic card labels and ordinary-document workflows retain native behavior.

Variable-radius and sheet dress-ups are outside this approved scope. Native kernel
limitations on small edges, excessive dimensions and intersecting fillets remain
editable errors. Boolean and Copy Part previews remain separate work.

## Verification and delivery

- Native PartDesignGui/script builds passed. [Initial native build](initial-build.txt)
  and [final incremental build](build.txt) are retained.
- **57 focused staged tests passed**: combined workflow, existing viewport/Shift/
  connected/tangent regressions, native dress-up editing, dimensions and units.
  See [result](staged-result.json) and [log](staged-tests.txt).
- **17 installed tests passed**: 15 combined-workflow tests and the two original
  native Fillet/Chamfer tests. Geometry subcases cover all chamfer modes, flip,
  edges/faces/all edges, invalid input and source updates. See
  [installed result](installed-result.json) and [log](installed-tests.txt).
- [Installed UI check](installed-ui.json) verifies all panels, exact entered
  precision, in-place operation switching and the actual ribbon button.
  [Fresh-process check](fresh-process.json) verifies explicit recompute, saved
  radius and distance precision, shared editor reopening and unchanged Cancel.
- All **nine** source/build/staged/installed payload hashes match. Only the scoped
  Python files and `lib/PartDesignGui.pyd` were installed. The
  [manifest](install-manifest.json) includes owner-settings and shortcut hashes;
  those files remained unchanged. Rollback and loaded-image copies are retained in
  the installed build's `validation/dressup28` directory.
- The owner shortcut still targets `Launch FreeCAD Plus.bat` under
  `C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus`, with empty arguments
  and that root as working directory. Its launcher and `profiles/owner-test` are
  preserved. Restart an existing FreeCAD instance to load the new native module.

Validation used isolated profiles and synthetic documents. No owner model was
opened or changed. The unrelated untracked `project.previewfirst.json` is excluded.

## Findings and limits

Early checks caught a task event-filter cleanup error and a real transformed-body
placement mismatch. Cleanup now ignores closed/unready tasks; native result frames
are baked with rigid transforms before shared Body-local conversion. Analytic
surfaces are retained. Test fixtures were updated for deferred creation, native
mapped edge references, compound solids and an eligible downstream fillet edge.
The final passing runs supersede the retained initial logs.
Final routing verification also covers ordinary documents with the interface set
to Plus: their task cards retain separate native Fillet and Chamfer entries.

Two pattern-editor errors in expanded regression discovery reproduce on the
unchanged installed baseline: an unavailable LinearPattern editor and a missing
legacy add-feature button. See [baseline comparison](baseline-pattern-errors.txt)
and [initial run](initial-tests.txt). They are outside this delivery and remain in
the [existing full-suite backlog](../full-regression-20261128/README.md).
This delivery does not claim a clean full application suite.

## Direct screenshots — installed functionality

- [Fillet default precision](fillet-default-panel.png) and
  [additional entered precision](fillet-precision-panel.png).
- [Rounded geometry](fillet-default-geometry.png).
- [Equal-distance Chamfer](chamfer-equal-panel.png).
- [Two-distance Chamfer](chamfer-two-distances-panel.png).
- [Distance-and-angle Chamfer](chamfer-angle-panel.png) and
  [beveled geometry](chamfer-angle-geometry.png).
- [Chamfer extra precision](chamfer-precision-panel.png).
- [Fresh-process editor](fresh-edit-panel.png).

Native task-dock grabs and native `saveImage` exports were visually inspected.
The capture-only profile uses software OpenGL because generic whole-window Qt
grabs corrupt the viewport on this machine. Owner graphics settings are unchanged.
The [harness](harness) retains build, staging, installation and validation scripts;
the original [native capability probes](native-capabilities.json) remain separate
from the integrated workflow tests.
