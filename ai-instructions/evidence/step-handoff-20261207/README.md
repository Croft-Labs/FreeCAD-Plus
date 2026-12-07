# STEP review stages and false busy cursor — December 7, 2026

The reported screenshot was already the Plus review, not a reader-routing bypass.
Two independent problems made it appear unfinished: the native Import command
kept its WaitCursor while the modal review waited for input, and the review did
not show the approved three-stage navigation. Surface organization was hidden
behind Apply and a second button, with no initial explanation for solid-only data.

## Diagnosis

An isolated native File > Import > STEP with colors run with the owner's file
reached review in about 3.4 seconds. Six timer samples continued while the cursor
remained WaitCursor; CPU usage settled and a real mouse click on Cancel closed
the review. This reproduces a false busy indication, not a hang. No owner FreeCAD
process was running when inspected, so this does not establish the state of the
earlier owner session. The private source's SHA-256 remained unchanged.

Native STEP entities and the reader agreed on one declared product containing
56 valid solids / 1,779 faces, with no assembly usage records or open shells.
One imported compound is therefore faithful to this source; it is not 56 declared
assembly parts. There are no loose surface objects eligible for the existing
surface organizer. Splitting valid solid compounds into parts remains outside
this surface-recovery workflow. Private source paths, model data and screenshots
stay outside the repository in the isolated validation directory.

## Approved scope and implementation

Reused the owner's explicit **“Approve these screens and implement”** approval
of [the retained three-tier preview](../step-workflow-20261207/approved-structure.png).
Companion session `595ae1feb892` was inspected and recaptured unchanged: source
`84a2f7a4adb33176e7eb3fdbce1f75bc0a011d6b`, candidate fingerprint
`eb2ff3831c57ee0a0473fe4b1e937e2417e7018878fe341b452229127ad7b3d2`.
Both screenshot hashes matched the original reviewed renders. Chat approval is
the authority; no tool approval state was set. This restores its three visible
stages and direct import-and-review action. No new solver or grouping algorithm
was introduced.

- Initial review exposes Structure, Groups and Sew / Solid, topology counts and
  eligible-surface guidance. Solid-only sources explain why sewing is unnecessary.
- Import and review surfaces applies once, then opens the existing native group
  task. Sole eligible source parts are selected directly; multiple newly imported
  eligible parts require a choice. Unrelated existing parts are excluded.
- The existing group task still requires confirmed, applied membership before
  producing a sewn surface or solid. Apply/Done/Cancel retain shared lifecycle.
- Review's scoped arrow cursor is balanced above the caller's native cursor;
  real reading/commit work uses a scoped wait cursor. Cancel restores the caller's
  stack, and native command completion removes its own override.
- Geometry, source hierarchy, placements, colors, units, original file and native
  libraries remain unchanged. No owner session is reloaded.

## Verification and delivery

| Check | Result |
| --- | --- |
| Source regressions | **111 passed**, zero failures/errors, 79.432 s: [receipt](source-result.json), [log](source-tests.txt) |
| Installed regressions | **111 passed**, zero failures/errors, 80.105 s: [receipt](installed-result.json), [log](installed-tests.txt) |
| Owner-file menu cursor | [Before](cursor-before.json): WaitCursor while responsive. [Installed](cursor-installed.json): ArrowCursor throughout review, real Cancel click accepted, no override after command exit, source unchanged |
| Native menu → Groups → Sew / Solid | Real STEP with six loose faces, mouse click on Import and review surfaces, native group task, confirmed membership, one valid volume-24 solid; included in both suites |
| Solid-only review | Native synthetic STEP: one compound, two solids, all three tabs, accurate inapplicable-surface explanation, unchanged geometry: [receipt](capture-result.json) |
| Installation | Two script copies, **306 other runtime files preserved**, source/build/runtime hashes and rollback: [manifest](installation.json), [script packaging log](script-build.log) |

Actual installed screenshots with synthetic data: [Structure](stage-1.png),
[Groups eligibility](stage-2.png), [Sewing eligibility](stage-3.png), and the
[native sewing task after creating a solid](sewing-after-apply.png). These are
native widgets, not interactive simulations. Original private-file screenshots
are deliberately excluded.

The new cases also verify caller cursor restoration, retaining review on failed
import, excluding an unrelated eligible part from the handoff, and preserving
solid compounds. The existing routing checks now assert an idle arrow cursor
across File Import, Part import, Open and GUI open/insert aliases. Previous
Cancel/Undo/save/reopen, hierarchy, colors, sewing and grouping checks remain.

Runtime: `C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/app`.
Restart the existing FreeCAD Plus app to load the scripts. Final source run:
`step-handoff-source/run-4fc2e703d9`; installed checks:
`step-handoff-installed/run-ef176d243d`; generic captures: `run-81ac78c6cc`;
installed owner-file cursor check: `run-6bfefe533d` (under the same installed root).

`run.py regressions` checks source overlays; `install.py` packages and installs
only the reviewed scripts with rollback; `run.py installed regressions` checks
ordinary startup. `run.py installed capture` captures a synthetic two-solid STEP.
`run.py installed menu input=<local STEP>` probes the real native menu, timer
responsiveness, cursor stack and Cancel mouse input without modifying the file.
All sessions have separate disposable profiles. Hosted checks are skipped under
the December Actions allowance policy; publication uses `[skip ci]`.
