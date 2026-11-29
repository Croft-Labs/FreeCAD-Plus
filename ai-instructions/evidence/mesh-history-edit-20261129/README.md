# Mesh History empty-editor fix — November 29, 2026

## Diagnosis

The owner reported an apparently frozen session showing Mesh Info. A direct
workbench switch did not resolve the full problem. The subsequent History action
reported `Finish the native feature editor first`; the live diagnostic showed a
native geometry view provider in mode 0 with no task dialog. The owner confirmed
that a guarded reset of that mesh edit session restored editing.

History's generic edit fallback called `setEdit(..., 0, ...)` for an imported
`Mesh::Feature`. `MeshGui::ViewProviderMesh::setEdit(0)` returns true but creates
no editor or task, while its ordinary native double-click handler returns false.
Plus therefore entered a native edit session and opened a transaction without
providing any completion controls. Mesh Info was an idle workbench watcher, not
the blocking dialog. No toolbar defect was established.

## Change

`editing.edit_feature` now rejects plain native meshes before the generic
transaction/setEdit fallback, with guidance to inspect properties or use Mesh
tools. Plus-generated meshes still route to their saved meshing task first.
This does not change native mesh commands, other feature editors, deletion,
geometry, saved schemas or user preferences. No automatic live-editor reset is
installed. The owner's model was not modified by the troubleshooting tools.

## Verification

- Unchanged installed baseline: both new regression tests fail as expected.
  The actual History double-click enters a geometry editor with no task.
- Staged fix: 13 tests pass, zero failures/errors.
- Installed fix: the same 13 tests pass, zero failures/errors.
- Coverage includes repeated rejected edits, actual tree double-click, no leaked
  native edit/transaction, subsequent component editing, History visibility and
  Undo, workbench navigation, native/imported mesh intake, external unused
  ownership, rollback, pending-edit protection, save/reopen and Classic intake.
  Existing Plus mesh recipe reopen/Cancel and transform/trim editor checks pass.
- The first staged run passed both new tests; a third requested test name was
  mistyped and failed to load. The corrected complete run is recorded here.
- `FreeCADPlusScripts` copied exactly the two changed Python files. Source,
  build, staged and installed hashes match. No native compilation was required.
- Installation retained originals and verified owner settings and shortcut hashes
  unchanged. Validation used temporary profiles and software OpenGL, independent
  of the owner's running session. Restart is required to load the Python update.

See [baseline reproduction](baseline-tests.txt), [staged checks](staged-tests.txt),
[installed checks](installed-tests.txt) and [payload hashes](payload.json).

Local rollback and full validation logs are retained under the existing runtime's
`validation/meshedit29` folder. The unrelated dimension-leader and collapsible
variable-section previews remain pending; neither is part of this fix.
