# Reference dimension variables — November 29, 2026

Approved in chat after direct native UI previews. Review `374d5a974791`, fingerprint
`58bbff28258f8e523c19040aa8836622a9fa410efb3dc9faa9a67fe8c87831dc`.
Approval includes same-sketch use. Companion approval state was not changed.

## Behavior and implementation

- Reference dimensions publish named live measurements with optional notes from
  the default-collapsed section. Their values stay read-only in both dialogs and
  the Variables grid. Existing picker/completion/formula workflows use the names.
- A hidden native `PlusReferenceVariables` PropertyMap stores publication identity,
  label, notes and unit by native constraint name. Numeric values come directly
  from the reference constraint, without a copied VarSet value or observer loop.
- Ordinary native expressions bind to named reference constraints. Their graph
  is extended at solver level for independent same-sketch geometry: solve sources,
  evaluate measurements, evaluate consumer expressions, solve consumers. This
  shares the existing phased linked-pattern solver and rejects dependency cycles.
- Native constraint rename/removal callbacks maintain registry identity. Variable
  rename preserves canonical expressions. A reference variable cannot be removed
  through Variables while used. Reference-to-driving conversion is guarded in
  its Plus dimension editor. A native dialog constraint pointer is refreshed on
  acceptance because publication/driving-state changes can replace that object.
- The variable picker releases its global handle on finish/destruction. The
  first installed integration run exposed a stale destroyed picker retained by
  the old workflow; the fix prevents later formula dialogs from accessing it.
- Same-sketch support is for acyclic independent constraint groups. It does not
  turn mutually constrained geometry into a simultaneous formula feedback solver.
  The native guard still rejects reference expressions targeting nonconstraint
  properties of the source sketch; this change targets sketch dimensions.

## Validation and delivery

- Staged regression suite: 87 passed.
- Final sketch workflow checks: 22 passed (including variable picker, angular
  dimensions, drag updates, linked-pattern measurements, downstream sketches,
  source rename/delete, cycle rejection, save/reopen, Cancel and Undo/Redo).
- Final staged native build: 37 passed after refreshing the dialog pointer.
- Final picker lifecycle/formula integration: 41 passed.
- Installed application: **100 passed**, zero failures/errors.
- Twelve payload files match build/staged/installed SHA-256 hashes (`payload.json`).
  Rollback copies remain outside the checkout. Owner settings and desktop shortcut
  hashes are unchanged; the shortcut target exists and retains its owner launcher.
- Native screenshots below are from the installed test process, using synthetic
  documents and an isolated profile. No owner documents were opened or changed.
- Publication is tracked in Git on the configured fork; no release or upstream
  publication is part of this change. The unrelated unfinished
  pattern-projection investigation and its TestLinkedSketchPattern edits are not
  included; this feature does not claim to resolve that report.

![Publishing a reference variable](measured-variable-dialog.png)
![Using its name in the same sketch](same-sketch-formula.png)
