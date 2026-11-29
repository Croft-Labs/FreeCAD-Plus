# Sketch visibility and pattern deletion — November 29, 2026

The owner approved direct preview `227bc285975a` in chat for implementation.
The unchanged preview was inspected and valid, with no scope violations:
`e1d9d0a5f2a87357b4d36e3fe2c79fa9ece37df238004f7c760a17ca4bb80806`.
Companion approval state was not modified on the owner's behalf.

## Delivered behavior

- History shows an edited sketch as visible, matching its native edit overlay.
  Its eye cannot overwrite the native temporary visibility snapshot. Exiting
  restores the original visible/hidden state in History and the viewport.
- Elements Delete routes the entire saved pattern operation, including hidden
  spacing helpers, through native Delete and its Undo transaction.
- Linked and free-copy recipes have a Constraints row without fake solver
  equations. Stable `Pattern<identity>` selection names select the relationship
  from the row or viewport icon. Deletion releases generated curves in place,
  removes their constraints, generation flags, recipe bindings and spacing helpers,
  and replaces the Elements group with individual curves. Original inputs and
  their constraints remain. Geometry identities are retained on dissolution.
- Existing double-click editing and dependency guards remain. A pattern whose
  curves drive another pattern or explicitly referenced downstream feature must
  have those dependencies resolved before its generated geometry can be removed.

## Native validation

The unchanged installed baseline reproduced a hidden History eye during edit
and the missing linked-pattern Constraints row; see [baseline checks](baseline-regressions.txt).

The staged runtime passed [57 regression checks](staged-tests.txt), plus
the [large grouped-constraint deletion check](staged-large-pattern.txt). The
final selection-refresh refinement also passed [11 focused checks](staged-selection-refresh.txt). The installed application then passed [the same 58 checks](installed-tests.txt),
with zero failures or errors. Coverage includes native list clicks, Delete key,
context action, actual viewport icon picking/deletion, original constraint and
geometry identity preservation, generated-curve freedom, Undo/Redo, file reopen,
linked/legacy/free patterns, hidden helpers, source dragging, pattern editing,
dense grids, filtering, downstream features and deferred sketch recomputation.

Existing icon tests now expect relationship selection instead of curve selection;
the older grouped-constraint test now expects spacing helpers to be removed.
These changes match the owner's approved behavior. No production assertions or
dependency guards were relaxed to make validation pass.

Installed native screenshots (not simulations): [Constraints row](pattern-constraint.png),
[Elements group](pattern-elements.png), [individual curves](released-elements.png),
[released geometry](released-curves.png), and History [before](history-before.png),
[during](history-editing.png), [after editing](history-after.png).
A separate installed capture process asserted restored native viewport visibility.

## Installation

`FreeCADPlusScripts` and `SketcherGui` targets built successfully, including the
updated `Sketcher` dependency. Nine files were installed atomically with rollback
copies retained. [Payload hashes](payload.json) match source/build/staged/installed
Python files and build/staged/installed native modules. Owner profile and shortcut
hashes were unchanged. Tests and captures used isolated profiles/documents with
software OpenGL; the owner's open documents were not modified.

Save work and restart FreeCAD Plus to load the updated native modules and Python.
Full runtime logs and rollback files remain under `validation/sketchpatterndelete29`.
