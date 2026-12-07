# Active-part fade and component selection — December 7, 2026

**Later status:** owner replied “approved”; the implementation is now delivered.
See [native checks, installed screenshot and scope](../component-focus-20261207/README.md).
The proposal-only statements below are retained as historical preparation.

Requested: activating a part makes non-child parts 75% transparent; clicking
component geometry highlights its owner in both Parts and Assembly. Preview
prepared; functional implementation and installation await explicit approval.

## Direct preview

- [Current native behavior](before.png)
- [Proposed native UI simulation](proposed.png)

The synthetic fixture edits Motor module inside an isolated Machine assembly.
Its Shaft is a child; Base and Bracket are outside that active subtree. Current
native display leaves all opaque. Current geometry-face selection leaves both
component trees without the corresponding selection. Candidate presentation
fades Base and Bracket and highlights Shaft in both tabs while retaining Motor
as the green active part. Each tab is captured separately, with external labels.
No new controls or changed layout. The viewport image shows appearance before
selection so native selection color does not obscure the transparency comparison.

This is an actual FreeCAD/Qt rendering of simulated behavior. Candidate changes
only fixture-owned transient appearance and hardcoded tree selection. It does
not prove the general selection resolver, lifecycle or view-local fade repair.
Production must not write these temporary transparency values to saved objects.

## Contract and implementation preparation

- Active occurrence and all descendants retain authored appearance; other
  visible parts receive at least 75% transparency, retaining greater original
  transparency. Siblings and other occurrences of the same definition fade.
  File-level editing restores original appearance. Hidden objects stay hidden.
- Apply this to placed parts and nested parts in isolated/unused assembly roots,
  including imported child parts. Editing an isolated root still displays only
  that root and descendants; do not bring unrelated hidden parts into the view.
- Resolve geometry picks to the owning component definition for Parts and the
  exact occurrence for Assembly. Faces/edges/features must map to that component;
  do not highlight all repeated occurrences or infer identity from labels.
- Update both tab selections without switching tabs, changing the active part,
  changing the chosen assembly or replacing native feature selection. Reveal and
  scroll matching rows. Condensed instance groups may highlight their visible
  aggregate while preserving exact underlying occurrence and grouping mode.
- Clear the corresponding selections on empty-space clearing; retain native
  multiselection semantics and feature collectors. Preserve History behavior.
- Preserve geometry, placements, source hierarchy, colors, coordinate graphics,
  native Undo, authored visibility/appearance, save/reopen and ordinary documents.

Relevant source findings at `a2bb3ab6b3`:

1. `panel.ComponentPanel._update_display_views` calls `setComponentFade` only
   for a placed path when no isolation session exists; isolated edits clear it.
2. `editing.edit_unused` also clears fade. `isolation` displays live native
   children under `PlusUnusedPreview` while hiding the normal ObjectGroup.
3. `View3DPy.cpp::setComponentFade` locates a native provider path within the
   normal ObjectGroup. Its scope must cover the isolated preview for that case.
   `SoFCSelectionAction.cpp` already preserves higher material transparency with
   `max(0.75, value)` and exempts the active path/subtree.
4. `panel._sync_selection` matches exact `(document, object, subelement)` tuples.
   Feature/face picks differ from component occurrence selections and Parts
   definition selections. It needs an occurrence-aware component projection,
   leaving native selections and History matching intact.

Expected functional scope: narrow `panel`, `isolation`/`editing` adapters, a
selection resolver if needed, and bounded native fade path support if required.
No geometry evaluator or document-schema change. Native changes may require a
scoped local FreeCAD GUI build; no Expo/EAS build is involved.

Acceptance: placed/isolated/nested/imported/repeated instances; active subtree
appearance; pre-existing transparency >75%; hidden members; file-level restore;
per-view isolation; save/reopen and unchanged properties/Undo; face/edge/solid
and multi-selection; duplicate names; condensed/revealed rows; clearing selection;
task collector preservation; existing Parts/Assembly regression checks.

## Preview receipt

Companion `596d3475244f`, baseline fixture `da6602b8de2836f201b88294dfc043fcc074f7e9`.
Only `preview.py` is allowed to change. Valid fingerprint:
`564f48fdc2df8c3547234b564ab0ac32328dddfcecabe54ce24d9bee02037774`.
Inspection: preview valid, no scope violations, no tool approval recorded.
Candidate toggles the fixture's PROPOSED constant. The earlier attempt generated
bytecode in its baseline and was superseded; the retained harness disables it.
Baseline/candidate source and renderer are retained here for review.

Only preview evidence and preparation documentation are committed. Runtime and
production source remain at the preceding delivered importer implementation.
