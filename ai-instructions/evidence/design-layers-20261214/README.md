# Design Layers — December 14, 2026

The owner approved the neutral History indicators and compact dock in chat.
The earlier color treatment is superseded. The design references are the
[compact panel](approved-compact-panel.png), [expanded panel](approved-expanded-panel.png)
and [closed dock indicator](approved-closed-bar.png).

## Installed behavior

Restart **FreeCAD Plus 2.0.0**, open a Plus file in Design and choose
**Layers → ⋯ → New layer…**. Select model items and use **Move to Layer**.
Choose **Change Active Layer** for new items. History keeps the object eye
and adds a separate layer name and eye when custom layers exist. Click a
hidden layer cell to identify the cause and offer to show that layer.

| Installed capture | Interaction |
| --- | --- |
| [Expanded](installed-expanded.png) · [Detail](installed-expanded-panel.png) | Hide Cover with its eye. Vented lid and Lid screws keep their object eyes on. |
| [Compact](installed-compact.png) · [Detail](installed-compact-panel.png) | Collapse the dock. The summary names Cover and offers Show. |
| [Shown](installed-shown.png) | Click Show. The lid and screws return. |

Captures use the running app's Qt widgets and OpenGL framebuffer with a
disposable enclosure model. The sidebar stayed 260 pixels wide in this
profile. The dock used 28 pixels collapsed and 128 expanded with four rows.
The native scrollbar can shorten long History labels when expanded.

## Verification

Source base `6ef11afd3b` on `codex/parts-collections`. The installed
development runtime was based on `959fa965a3`. Separate user profiles
and disposable models kept owner settings and projects out of the tests.

- [Source overlay](source-tests.txt) and [installed runtime](installed-tests.txt)
  passed all 11 native `TestDesignLayers` checks with no skips. Tests cover
  ownership, Base protections, independent sketch visibility, repeated
  occurrences, undo, toolbar actions, History, document changes and persistence.
- A new installed process called `TestDesignLayers.reopen` on the saved
  `LayerTest.cadprt`. Build stayed active, Cover stayed hidden, the Pad
  retained Cover, the sketch retained Base, individual visibility flags were
  preserved and the dock opened without recovery mode.
- An isolated copy with the branch GUI changes also passed the 11 cases,
  including the schema 11 independent part save. The installed app uses
  schema 10. No owner files were converted.
- [Component comparison](component-comparison.csv) records the older suites.
  The 23 cases from component visibility, Bodies Only and unused models had
  15 passes before and 14 after. Seven failures and one error occurred in
  both. The extra failure was `test_shared_body_history_and_full_override`.
  In a separate seven-case run it failed identically before and after, with
  six passes each. Both picked `X_Axis002` at (33, 0, 0) instead of empty
  space. This comparison used a restored copy verified against pre-change
  Python files and the installed GUI DLL. These older failures remain open.

## Installation and rollback

[Installation hashes](installation.json) cover the four modified Python
files and three additions under `app/Mod/FreeCADPlus`. Deployment retained
the installed panel's original save validation call for schema 10. The
branch uses its existing schema 11 signature. No unrelated migration or
binary update was installed. Checks verified 310 protected files including
the launcher, shortcut, executable and GUI DLL. The existing shortcut still
resolves to the launcher and its working directory exists. No installer or
public release was produced.

The local recovery folder is `_temp builds/FreeCAD-Plus/rollback/design-layers-1214`.
With the app closed, first check for subsequent updates against the recorded
hashes. To restore this exact baseline, copy the four original files back
under `app/Mod/FreeCADPlus` at their recorded paths and remove only the
three matching additions listed in `new-files.json`. Verify the original
hashes before restarting.
