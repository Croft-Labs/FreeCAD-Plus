# Plain leaders and compact variable section — November 29, 2026

## Approval and implementation

The owner approved both direct screenshot previews in chat and requested
implementation. The unchanged, valid previews were inspected before work:

- Plain leaders: review `06a41c8e7f69`, fingerprint
  `f787c8c4a305deb16d8f9e08b6c1272167e127a20c6bc3553dd8ab3c725f2cc7`.
- Collapsible variable section: review `83da55abe3a6`, fingerprint
  `bd1a70e3f99e9d5f0f2f10d71f7ac60d466de5c0389c7806038579b0f063c4f5`.

Approval was supplied in chat; companion approval records were not modified.

The native Sketcher leader renderer no longer applies expression-specific color
or appends the formula suffix. Values, units, names, symbols, reference formatting,
inactive colors and selection branches remain native. Expressions remain stored
and live. Legacy expression-color preference storage is retained for compatibility.

The Plus sketch dimension dialog uses the approved disclosure layout, collapsed
on each opening. Name/Notes values survive collapse, and expanding/collapsing
resizes the dialog. Reference mode hides the whole variable section. Acceptance,
variable identity, formula parsing, precision and transactions are unchanged.

## Validation and delivery

- Native `FreeCADPlusScripts` and `SketcherGui` targets built successfully.
- Five focused staged checks passed, including the three added checks and sketch
  error timing. The complete staged variable/formula/error suite passed all 60
  checks with zero failures/errors.
- The same 60 checks passed against the installed application, with zero failures
  or errors. A fresh installed process also verified native plain-leader capture.
- Added coverage: new/existing collapsed defaults; actual expand/collapse and
  shrinking; draft retention; Reference visibility; unchanged Cancel; native new
  dimension creation with a precise named variable; collapsed acceptance; reopen
  and save/reopen; live evaluated leader text; ordinary/selected/reference/inactive
  leader colors; unchanged formulas and updated labels after expression edits.
- Existing coverage includes units, extra input precision, rename, native dialogs,
  measurements, Properties formulas, Undo, Cancel and error feedback timing.
- The blur test now focuses the always-visible disclosure rather than the hidden
  variable-name field. No application validation rules were relaxed.
- A baseline diagnostic correctly encountered the old open section and formula
  suffix, but its failure-report writer could not encode the mathematical glyph.
  The harness now writes UTF-8. It is not counted as a completed passing run.
- Native captures use the compiled renderer with no preview scene overrides.
  The new dialog screenshots come from the real native dimension command.

Four payload files are installed with rollback copies: `SketcherGui.pyd`,
`sketch_dimension.py`, `TestVariables.py` and `TestDimensionErrors.py`.
Build/staged/installed hashes match, with Python source hashes checked too.
Owner settings and shortcut hashes are preserved. Tests use separate profiles
with software OpenGL; the owner's open documents were not modified.
Restart FreeCAD Plus to load both the native module and Python update.

See [staged tests](staged-tests.txt), [installed tests](installed-tests.txt),
[payload hashes](payload.json), [plain leaders](plain-leaders.png),
[collapsed dialog](dimension-collapsed.png) and
[expanded dialog](dimension-expanded.png). Full logs and rollback files remain
in the existing runtime's `validation/dimensiondisplay29` directory.
