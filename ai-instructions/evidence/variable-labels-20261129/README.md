# Variable names on dimension leaders — November 29, 2026

Owner approved the direct native UI preview (review 6d7d0bccc3e3) in chat and
explicitly requested implementation. Reference-variable leaders now show the
published variable name, such as `(tine_span = 4.76 mm)`, and direct driving-variable
dimensions use their variable name in place of an arbitrary constraint name.
Internal constraint names, variable IDs, native expressions and dependencies remain
unchanged. Native name-display preferences, format, units, reference parentheses,
dimension symbols and ordinary dimension colors are preserved.

Editing an existing variable automatically expands the variable section with its
saved name/notes. New and unbound dimensions stay collapsed. Named native constraint
paths also recognize the normalized `.Constraints.Name` spelling on reopen.

## Verification

- Baseline native regression reproduced generated/arbitrary names on the leaders.
- All 63 staged and 63 installed checks passed: ordinary variables, shared formulas,
  reference variables and the new native display/edit regression.
- Native regression covers driving/reference labels, existing arbitrary names,
  ordinary nonvariable names, automatic expansion, unchanged Cancel, variable
  rename, unchanged internal names/expressions, Undo/Redo, name-display preference
  and save/reopen. Existing tests retain new-dimension collapsed behavior,
  precision, formula acceptance, plain colors and reference dependency solving.
- Real installed screenshots below match the approved native prototype. The final
  capture verifies `(tine_span = 4.76 mm)`, automatic expansion and unchanged Cancel.
  Synthetic documents and isolated profiles only; owner documents were untouched.
- Four installed payloads match build/staged hashes. Owner settings and shortcut
  hashes are unchanged. Desktop shortcut still targets the existing launch script
  and runtime directory. Save work and restart to load the changed native module.
- Unfinished pattern-projection investigation/test edits are excluded from this
  change; this delivery makes no claim about that separate report.

![Installed variable leader](leader.png)
![Installed expanded variable editor](dialog.png)
