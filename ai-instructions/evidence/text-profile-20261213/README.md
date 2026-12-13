# Editable Text, shared anchors and separate Extrude bodies

## Owner review on December 13, 2026

The owner approved the Text and updated Extrude previews in chat with
“approved, implement” and approved the additional shared placement controls
with “Approve both additions”. The direct screenshot reviews below used
isolated snapshots of production `c3a8a15af47fa0c8ba049ec72611d5908a53be02`.
All three inspections showed fresh captures and no scope violations.
The approval record is the conversation. Companion approval state was left alone.

| Review | Before | Approved screenshots |
| --- | --- | --- |
| Text | [Draft form](before-text.png) | [Task](approved-text.png), [History](approved-history.png), [missing character](approved-missing.png) |
| Extrude | [Existing rejection](before-extrude.png) | [New](approved-extrude.png), [Add](approved-add.png), [Subtract](approved-subtract.png), [cut](approved-cut.png), [miss](approved-miss.png) |
| Placement supplement | [Original controls](before-placement.png) | [Preset](approved-preset.png), [custom](approved-custom.png) |

The original review used fixed examples. The placement supplement governs
both panels and supersedes the first grid. Review identifiers and fingerprints
are retained for comparison.

| ID | Snapshot | Fingerprint |
| --- | --- | --- |
| 45ae297559d3 | d29d67c094eef6bde15ed29012638ea538933632 | ec4f04a656f7db6485ec577a7ce58240f136de10b835abe30bf87d9ccda1fcea |
| 6ceeab94b830 | 8dae7284aa27ae81f97b060b19b365705a418bf7 | f82cb19ac99631e80d0b945f3344c8cfefc25d0f6246620d698d8ae23e821ebb |
| c9c66f2bd141 | 8acf62cd33d876c8ed2a3b8a3b1723676e45a39c | 59418e1133e55546af0dd897da8834a981e70f3180d1370516049a275d579f13 |

## Implementation

Modeling → Sketch → Text stores one editable component feature with a native
link to the plane or predecessor face, layout settings and shared dimension
bindings. Selecting the Body face resolves its current feature to avoid a cycle
when cutting or adding to that Body. The stored shape consists of closed wires.
Extrude and Revolve accept the whole profile. Existing Loft and Sweep contour
limits still apply. Classic commands and native model units are unchanged.

The selected local font must provide each visible character. The tool checks
closed valid wires, filled faces, retained holes and positive-volume glyph
extrusions. Successful extrusion tests are cached by font revision, character
and physical cap height. Each layout checks for collisions. Unsupported
characters and invalid contours block completion and leave the draft editable.
Spaces and blank lines affect layout. No Windows font files are redistributed.
These checks do not imply complete Unicode coverage or complex-script shaping.

Placement uses normalized coordinates from the lower left. Custom picks use the
view ray and support plane. On Text, picking a point updates both offsets while
keeping the original outlines fixed. Bound offsets must first be unlocked.
Reference Image keeps its attachment, free placement and calibrated size logic.
The collapsed summary uses display precision without altering the stored values.

The native Pad evaluator already generated the required volumes. New now
retains one Extrude recipe on the first Body and one linked result per other
Body. The primary result owns the complete generated shape for distribution.
Subsequent edits reuse output objects by index. Explicit Text or Extrude edits
resize the set within one Undo transaction and reject ambiguous remapping of
referenced outputs. A sketch recompute that changes the count reports that
Extrude needs review. Reopen Extrude to confirm the new set. A recompute never
creates or deletes Bodies. Add still requires a connected result and positive
material change. Subtract retains all cutters and accepts partial contact when
the target loses material and remains one solid.

## Native verification

The [installed toolbar](installed-ribbon.png) opened the [Text task](installed-text.png)
in a temporary component. A [live preview](installed-preview.png) on the
mounting plate produced 13 closed wires for MOTOR and A8. Picking a
[custom point](installed-text-custom.png) and accepting produced one
[Text History row](installed-text-history.png). The installed
[Extrude task](installed-extrude.png) produced [seven separate solids](installed-result.png)
and [one Extrude row](installed-extrude-history.png). The plate is a separate
pre-existing solid. [Reference Image presets](installed-image-preset.png)
and [picked point](installed-image-custom.png) use the same placement control.
These are real GUI captures at full control height with the FreeCAD Light
preference pack and an isolated profile. No owner files or settings were used.

The installed [font sweep](glyphs.json) exercised 194 visible characters
per font at 8 mm cap height. The set includes visible ASCII, visible Latin-1
excluding soft hyphen, the diameter sign, Greek capital omega, en and em dashes,
bullet and euro. All 1,345 supported combinations produced closed valid geometry
and passed extrusion checks. Thirteen unavailable glyphs were rejected.
Arial, Arial Bold, Consolas, Georgia and Impact each covered 193. Each lacked
the diameter sign. osifont covered 186 and Segoe UI Symbol covered all 194.
Overlapping parts of a single character are joined before validation. The
initial sweep caught this in Arial and Arial Bold for Å, Ç and ç and in
Segoe UI Symbol for Ç and ç. The complete sweep passed after the fix.

[Source tests](source-tests.txt) passed 30 checks. The added
[accent regression](source-accents.txt) passed separately with the layout test.
[Installed tests](installed-tests.txt) passed 16 Text and Extrude tests,
15 Reference Image tests and 42 shared task-panel tests. A fresh process
reopened the saved part, forced recompute and validated the Text, one Extrude
and seven individual solids. The checks include viewport input, Shift+Enter
and Enter, custom anchor placement on rotated lettering, Undo/Redo, formula
recovery, face motion, body count changes and protection of downstream uses.
The rotated-pick test compares each vertex since display tessellation can
change the bounding box. The viewport check waits for dock layout and uses a
fixed orthographic scale. Reused export fixtures were avoided with clean
test directories. A queued resize exception during rapid panel closure was
resolved by tying the callback to its editor.

[Installed Extrude regressions](extrude-tests.txt) passed 39 of 40 checks.
The loose-curve visibility assertion at TestExtrudeWorkflow.py line 162 also
[failed on the unchanged installation](baseline.txt) before any files were
copied. Existing visibility behavior was preserved.

A second [installed check](checks.json) exercised the two-circle sketch
in the same native panel. [New](installed-two-new.png) reported two bodies.
With [one hit and one miss](installed-two-subtract.png), [the cut](installed-two-result.png)
reduced volume from 7,680 to 6,775.2213 mm³, the volume of one 6 mm radius
through-hole in an 8 mm plate. Done was disabled for
[detached Add](installed-two-add.png) and [two missed cuts](installed-two-miss.png).
These images pair the actual viewport and the full task control contents.

## Development installation

The [verified manifest](installation.json) records 19 scoped Python files.
Fourteen prior files were backed up in the development runtime's
`rollback/text-profile-20261213` folder and five new paths were recorded.
The 288 protected files include all other Plus Python modules, the executable,
the launcher and the FreeCAD Plus 2.0.0 desktop shortcut. The shortcut still
targets Launch FreeCAD Plus.bat with the development runtime as its working
directory and no arguments. The original launcher and owner profile are
unchanged. Restart Plus to load the changes. No native rebuild or public
release was made. Validation used temporary profiles in the existing host
build tree. The untracked preview project configuration was preserved.
