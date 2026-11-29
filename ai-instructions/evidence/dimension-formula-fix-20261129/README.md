# Named dimension formula acceptance — November 29, 2026

The owner's valid `1.4 mm * 0.7` formula evaluated as 0.98 mm in the sketch
dialog, but saving it as `between_tines` raised "syntax error". The installed
baseline reproduced the exact native-dialog failure. Variable validation was
mistaking the formula suffix `mm * 0.7` for a presentation unit and passing it to
the quantity unit parser. Subtraction could also be misclassified as a unit.

Unit hints now accept only actual unit products/powers, excluding scalar
arithmetic. Variable validation uses the same exception-safe unit-hint helper
as field feedback. The original valid formula and selected display unit survive
acceptance. No UI layout or native binary change is required.

## Verification

- Exact native dialog: creates `between_tines` from `1.4 mm * 0.7`, evaluates to
  0.98 mm, reopens with its formula/name, cancels an edit unchanged, and retains
  its value and identity across save/reopen.
- Multiplication, division and subtraction remain formulas; ordinary inches,
  area units and compound acceleration units remain recognized unit hints.
- All 62 staged and 62 installed checks passed: ordinary variables, shared
  formula workflows and same-sketch reference variables.
- Two source/build/staged/installed file hashes match (`payload.json`). Rollback
  copies are retained outside the checkout. Owner settings/shortcut unchanged.
- Screenshot is an installed native dialog reopened after successful acceptance,
  using a synthetic document and isolated profile. Owner documents were untouched.
- The unrelated pattern-projection investigation is not included in this fix.

![Accepted formula reopened](accepted-formula-reopened.png)
