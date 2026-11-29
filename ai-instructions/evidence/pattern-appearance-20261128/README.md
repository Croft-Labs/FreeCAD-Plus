# Pattern appearance and separate-copy placement — November 28, 2026

The owner approved the presented color behavior with “implement any unfinished
tasks in this conversation”, then limited scope to **“Finish the pattern work
only”**. This includes the separate-copy placement defect found in that preview;
the unrelated full-regression findings remain outside this delivery.

Companion session `e3120571c23b`, candidate fingerprint
`c1161970bfb2b6e0f9bec5096f7721a883f323239cd3c57ad485d5efb2782d80`,
was rechecked fresh and in scope before implementation. Chat approval is the
authority; the tool approval state was not modified. The
[before](before.png) and [approved proposal](approved-proposal.png) images use
native synthetic geometry; the proposal's output materials were staged.
The [installed result](installed.png) uses real automatic material inheritance,
including actual separate Linear, Polar, Mirror and Multi-transform outputs.

## Delivered behavior

- New pattern results inherit source body/face materials, including transparency
  and the other material fields, plus line/point styling. All four transform kinds,
  solids, sheets and multiple input objects are covered.
- Merged faces are matched to transformed source faces in component space.
  The largest overlapping area supplies the material; input/copy order breaks
  ties. One refined face has one material. Colors never split or alter geometry.
- Editing keeps result-authored appearance. When recompute changes face count,
  surviving faces retain their appearance and new faces inherit source material.
  Uniform result styling remains uniform. Added separate results inherit source
  materials. Existing cached styles are not automatically recolored on opening.
- Unmerged solid copies now retain translation/rotation. Native Body features
  synchronize their Placement with their base; the copy transform is baked into
  analytic geometry before assignment, preserving planes and cylinders.
- Existing source references, result IDs, names, shared tasks, preview controls,
  visibility rules, transactions and native Undo/Redo remain intact.

## Verification

The new checks reproduce the baseline color and placement defects. Initial test
fixture assumptions about a compound's center property and RGBA line colors were
corrected before final validation. An additional merged-count edit check exposed
missing color on new faces; face remapping resolved it.

Final installed suite: **58 passed, zero failures/errors** — PatternAppearance (9),
ShapeTransforms (4), BodyPatternUnits (5), Appearance (11), HistoryAppearance (9),
DerivedGeometry (14), ClonePicking (6). See [test output](installed-tests.txt) and
[result](installed-result.json). Coverage includes nonidentity component/Body
frames, merged seams, material conflicts/ties, multiple sources, edited appearances,
count growth, Undo/Redo, saved identities and reopened geometry.

An independent [fresh-process check](reopen.json) verifies four saved polar copies,
per-face colors, placements, object identities and shared-editor Cancel.
The [native capture checks](installed-visual.json) verify valid geometry in all six
scenes; the touching merged pattern remains one solid with nine faces.

## Installed delivery and preservation

The two production Python files and new regression module are installed in both
the existing app and staged script trees. All six hashes match source; see
[installation manifest](install.json). CMake source/install lists include the new
files. No C++ or native binary change was required. Rollback copies are retained
under the runtime's `rollback/pattern-appearance28` directory.

Six owner-profile/desktop-shortcut hashes matched before and after installation.
The FreeCAD Plus 2.0.0 shortcut still targets the existing Launch FreeCAD Plus.bat,
with empty arguments and the existing runtime working directory. Test processes
used isolated profiles. No original user model was modified. The unrelated
untracked preview configuration is preserved and excluded from the commit.

Restart the existing app to load the scripts. Cached incorrect separate-copy
placements require recompute; existing result appearance remains authored data.
The earlier corrected union model and screenshots remain available locally.
Temporary test fixtures are removed after this durable evidence is recorded.
