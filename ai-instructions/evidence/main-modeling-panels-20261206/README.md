# Main modeling shared-panel migration — December 6, 2026

## Scope and authority

Owner requested Revolve, Pipe, Loft, Sweep and Helix and explicitly waived approvals
for this migration batch. Pipe commands already route to Sweep; they continue to
use that same evaluator and now the same migrated panel. Secondary tools remain
unchanged. Earlier companion proposal screenshots are historical prototypes,
not the installed evidence below. The waiver does not apply to future migrations.

## Implementation

- `task_panel/modeling.py` extracts the tested common Extrude adapter into an
  opt-in mixin: completion lifecycle, section errors, geometry collectors,
  formula/unit registration, result naming, preview cache and resource/context
  ownership. Extrude retains its existing parameters and handle positioning.
- `modeling_panels.py` keeps narrow operation adapters. Revolve retains angular
  ends and axis references/guide, with a real red angular dragger. Loft retains
  ordered sections and vertex endpoints. Sweep retains ordered profile/path/
  auxiliary references and existing orientation/corner rules. Helix retains its
  definition modes and adds a real red height/pitch dragger. Loft/Sweep do not
  invent extent dimensions or handles that their operations do not have.
- Blue new-solid/sheet, green additive, red subtractive tool overlays include
  contrasting native BRep boundary edges. Add targets are yellow/dark yellow.
  Selected inputs remain a separate layer through focus, hidden preview and
  failure. Source appearance properties are not rewritten. Final-result mode
  only draws a valid actual result; a valid tool for an invalid Boolean can still
  appear in overlay mode. It never substitutes for the final solid.
- Apply calls each existing atomic save implementation, rebases visibility, then
  clears accepted references and name drafts. Done closes; Cancel preserves
  successful prior Applies. Edits retain saved identities and dependencies.
- Native Inventor reading now retains its input buffer through parsing. A long
  test run exposed a buffer-lifetime risk; corrected runs complete without the
  earlier heap-corruption exit. Native dimensions retain formula/measurement locks.

## Preservation

[Preservation hashes](preservation.json) verify 35 backend, secondary-task and
shared-service files against pre-migration commit
`a703c5e292ec0099a79b53825b087ce2dea45030` and the installed application, with line
endings normalized. This includes extrusion/revolution/loft/sweep/helix evaluators,
feature persistence/reference services, visibility, units and formulas. Part and
PartDesign native source have no changes. Legacy task classes stay available as
the original secondary-tool bases; only the four selected entry points switch
adapters. No user document, preference or shortcut is edited.

## Validation and delivery

[All 133 installed checks passed](installed-tests.txt), with zero failures, errors
or skips: 13 main-panel tests, 15 Extrude tests, 34 shared-library tests and 71
existing Revolve/Loft/Sweep/Helix regressions. The source integration run also
[passed 62 checks](source-tests.txt). Coverage includes actual mouse dragging,
geometry parity, solid/sheet modes, axes/end definitions, path ordering, variables
and measurements, Add/Subtract errors, persistent selection, manual/final/off
previews, names, repeated Apply/Done/Cancel, edit identity, Undo/Redo, saved-file
reopening, downstream dependencies, external ownership and cleanup.

CMake packaging/build/install passed. The [16-file manifest](install-manifest.json)
verifies matching source/stage/installed hashes; per-file rollback copies remain
under `FreeCAD/main-modeling-preview/installation-backup`. The installed runtime
is `__Apps/_temp builds/FreeCAD-Plus/app`; [the shortcut](shortcut.json) retains its
original launcher, arguments and working directory. No hosted CI was launched.

Installed native viewport and full Qt form captures are combined for legibility:
[Revolve](Revolve.png), [Loft](Loft.png), [Sweep/Pipe](Sweep.png), [Helix](Helix.png).
They show working installed panels, not the earlier prototype or a stock-FreeCAD
comparison. Final-result captures accompany them. Camera animation is disabled
only in disposable test views. All four overlay viewport captures are pixel-identical
before and after moving focus out of the geometry collector; see [capture results](capture-result.json).

Tests use disposable documents and isolated profiles with the existing executable.
Pointer tests disable camera animation only in their test views: hidden-window
animation left stale near/far planes and also failed unchanged installed Extrude.
A background formula test sends Qt's blur event explicitly because that window
may have no OS focus. Existing UI tests now target the actual shared formula
editor, wait/refresh for debounce, and inspect the shared native preview layers.
The isolation test no longer reloads live task class modules, which invalidated
later class-identity assertions in a combined run. The old Loft 65% source-transparency assertion is replaced by unchanged source
appearance, per the owner's explicit rendering rules.

The combined suite can log the pre-existing deferred `variable_ui.Formula.grow`
callback after a test widget has been deleted. That service is unchanged; the
acceptance report records failures/errors separately from diagnostic console output.

The owner process is not restarted or hot-patched. Save work and restart FreeCAD
Plus to load the installed Python update. No native binary rebuild is needed.
