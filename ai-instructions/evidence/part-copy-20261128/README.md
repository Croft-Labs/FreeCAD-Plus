# Independent Copy part — November 28, 2026

The owner previously chose an independent editable copy. Their latest instruction
retained the proposed right-click menu, reduced the popup to naming only, and
explicitly authorized implementation. The native Qt proposal was revised and
captured before production changes in companion session `22ac5eca1550`, fingerprint
`5e445f2c60cc60628b18f31bf3ff6964c96e63536637013e385887d9224f28f7`.
Scope and freshness checks passed. No companion approval state was changed.
See the [naming-only proposal](proposal-name-only.png) and [checks](proposal-checks.json).

## Delivered workflow

- Parts > right-click one part > Copy part… remains in the proposed position,
  between Add to active component… and Open in new window. All other menu actions
  and groups are retained. Multiple-part selection disables this single-part action.
- The dialog has New part name, Cancel and Create copy. The suggested unique name
  is selected for replacement. Shared blank/duplicate checks and acceptance errors
  use conditional feedback; no extra options or informational sections are present.
- Creates an independent editable definition in the current host file, with any
  necessary copied definitions. Repeated children use the same new child definition.
  Native sketches/features, parameter expressions, placements and materials remain
  editable. Original occurrences continue to reference their original definitions.
- Completion selects the new part in Parts. It adds no assembly occurrence and
  does not enter Edit/isolation, switch active component or move the camera.
- One Undo transaction owns the graph and name changes. Cancel creates nothing;
  invalid names, changed source/host, active transactions and copy failures cannot
  leave a partial result. Normal Save persists the destination. Sources are not saved.

## Verification and installation

- The FreeCADPlusScripts build passed: [build log](build.txt). This delivery changes
  Python modules only; no native binary or new application package was built.
- **27 staged checks passed**, zero failures/errors: [result](staged-result.json),
  [log](staged-tests.txt). **27 installed checks passed**, zero failures/errors:
  [result](installed-result.json), [log](installed-tests.txt).
- Checks cover native editable history, independent source/copy edits, Undo/Redo,
  shared children, imported sources, meshes, materials, placements, copied variable
  identities and formula bindings, Plus Boolean history, pattern recipes/groups,
  naming conflicts, atomic failures, stale dialogs, actual menu activation and
  preservation of component/camera/assembly context. Existing Parts file operations
  and two passing assembly clipboard and two native transform cases are included.
- [Installed UI check](installed-ui.json) uses the actual native menu and modal
  dialog, creates the copy and verifies its selected Parts row.
- [Fresh process](fresh-process.json) explicitly opens and recomputes saved variable,
  Boolean and pattern copies, checking independent bindings/results. The existing
  native associative-copy reopen verifier also passes with no skip:
  [fresh test log](fresh-tests.txt). The [scene harness](harness/scene.FCMacro) invokes
  the detailed `TestPartCopy.verify_fresh_process` assertions, including patterns.
- All **seven** source/build/staged/installed file hashes match in the
  [install manifest](install-manifest.json). Owner profile settings and desktop
  shortcuts retained their hashes. Rollback copies are under the runtime's
  `validation/partcopy28/rollback`; currently loaded originals remain under `loaded`.
- The verified `FreeCAD Plus 2.0.0.lnk` still targets `Launch FreeCAD Plus.bat` in
  `C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus`, with empty arguments
  and that directory as its working directory. Restart the owner app to load the
  changed modules. No owner process was restarted, and no owner model was touched.

## Findings and boundaries

Initial checks exposed material restoration ordering and a saved-pattern recompute
dependency on ambient Edit context. Materials now restore after native recompute,
containers before features. The appearance fixture uses the actual authored material
API instead of the legacy ShapeColor projection. Saved pattern recompute now checks
its own component's owned predecessors; interactive selection admission stays strict.
See [initial appearance check](initial-material-test.txt) and
[initial pattern check](initial-pattern-test.txt). Both pass in final runs.

The expanded 31-case run had 27 passes and four clipboard failures:
[expanded log](expanded-tests.txt). The same three assertion failures and one naming
collision error reproduce in the unchanged installed baseline:
[baseline log](baseline-clipboard-tests.txt), [baseline result](baseline-clipboard-result.json).
They concern old menu/selection/clipboard expectations and a duplicate fixture name;
they were not changed to make this delivery pass. These remain in the existing
regression backlog; this is not a clean full-application-suite claim.

The native dependency graph must be fully copied. Unsupported saved quantity
references, pending dimension drafts or invalid recomputed features abort the
transaction with an error rather than baking geometry. Supported native and Plus
histories were tested; arbitrary third-party Python proxy state is not covered.
Document and native compatibility identities remain intact; copied Plus variables
and transformation groups receive independent identities. Non-native quantity
metadata and Boolean visibility snapshots are remapped along with native links.

Validation used isolated profiles and synthetic documents. The unrelated
`project.previewfirst.json` is excluded. [Harness scripts](harness) retain this
machine's scoped build, staging, install and validation procedures.

## Direct screenshots — installed functionality

- [Name-only dialog](copy-dialog.png).
- [Parts context menu](parts-menu.png).
- [New editable part selected in Parts](copied-part-in-parts.png).

These are actual native Qt captures from the installed application and were
visually inspected. The earlier proposal screenshot is a UI-only prototype.
