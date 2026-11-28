# Immutable variable renames — installed November 28, 2026

Owner request: renaming a variable must update its name in every formula,
including Properties dimensions, without breaking references or changing values;
store an arbitrary primary key, not the editable name.

## Correction

Variables retain UUID identities and immutable native VarSet property paths.
Formula bindings and persisted authored source use these paths; names remain
editable presentation aliases. Renaming does not rebuild native bindings.

Open task, sketch, variable-grid and Properties editors refresh their displayed
tokens by identity after committed renames and Undo/Redo. The native Properties
read-only expression display also resolves current aliases. Reusing an old name
or swapping two names cannot redirect an existing formula. Name-only changes can
rebase pending drafts; conflicting renames and concurrent value edits remain
blocked. Duplicate, malformed and reserved unit names fail before mutation.

No layout redesign was introduced. Actual installed native captures:
[Properties](properties-variable-renamed.png) and
[renamed editor with unchanged 27.40 mm result](variable-renamed-editor.png).

## Verification

The baseline reproduced three failures: stale open Properties/task names, old-name
reuse retargeting an open formula, and stale sketch/grid names. The first five
targeted checks passed after the identity-refresh fix.

A broader 79-check staged run found the missing reserved-unit guard and an old
test that expected all simultaneous renames to be rejected. That test now verifies
safe name-only rebasing while retaining rejection of conflicting renames and actual
value changes. A trial using the legacy quantity parser to validate arbitrary names
triggered a native heap exception for the name-swap case. The archived fault trace
locates it in name validation. Validation now uses the native expression parser;
the crash reproducer and both guard tests pass. No owner session was involved.

**All 79 final installed checks pass, zero failures/errors**:
[result](installed-result.json), [full log](installed-tests.txt).
Coverage includes UUID/native-expression equality, same calculated values, name
reuse/swapping, popup drafts, save/reopen, Undo/Redo, concurrent edits, native
Properties Enter/Escape, sketch dimensions, parametric body patterns, measurements,
unit persistence, mesh, image, trim, component patterns and Move/preview behavior.
Expected missing-source measurement diagnostics and Qt geometry warnings are from
negative tests and isolated window sizing, respectively.

## Installation

The native GUI and FreeCADPlus scripts built successfully. Installation required
no running FreeCAD process, backed up the existing payload and verified all
**11 installed file hashes**. Protected owner settings and desktop shortcut remain
unchanged, checked again after the tests. No owner document was opened or modified.
See [manifest](install-manifest.json) and
[post-test verification](post-test-verification.json).

Scripts and bounded test logs are archived here. Tests run the existing external
runtime with isolated settings/documents and `PLUS_TEST_EXACT=1`; installed checks
also set `PLUS_RUNTIME=app`. The build script uses the existing development build;
no release package or separate test app was created. Generated validation fixtures
can be removed after archiving; keep rollback copies. The unrelated untracked
`project.previewfirst.json` is excluded from this change.
