# One expression field for dimensions — installed November 28, 2026

Owner approval: “approved. implement one expression field for all dimensions,
including Properties. keep the entered formula, make fx only expand or collapse
the editor, and interpret bare numbers in the field's current units”.

## Delivered behavior

Plus length/angle inputs and sketch dimensions use one expression editor in both
compact and expanded layouts. fx changes height only. Entered literals and arithmetic
retain their source through save/reopen, with stable variable references. Bare
dimensionless results acquire the field's current unit in the saved native expression;
for example, `2 * 2.5` in an inch field evaluates to 127 mm and reopens unchanged.
`2mm + .1in` evaluates to 4.54 mm. Invalid units block acceptance. Native Undo, popup
transactions, preview focus, reference dimensions and precise untouched values remain.

Task resets and native prefills synchronize with the editor. Property rows lay out
after delegate registration so compact controls and buttons are not clipped. Variable
insertion respects selected text; popup routing is refreshed after native Show events.
Tab accepts a visible completion suggestion, otherwise traverses focus.

## Preview and actual application screenshots

Before functional edits, an isolated Qt fixture rendered the approved design:
[before](preview-before.png), [proposed](preview-proposed.png).
Companion session `668b14d31ddb`, candidate fingerprint
`3dbf4ec5aee1ed75bf5a967146033aa6edd7701e726e47cecc5767dff7ce0181`.
Inspection reports a valid preview with no allowlist violations. The screenshots
were delivered directly in chat; the owner's explicit implementation approval is
the authority. No companion approval state was written on the owner's behalf.

Actual installed runtime captures:

- [Compact Properties expression](property-compact-expression.png)
- [Expanded Properties expression](property-expanded-expression.png)
- [Sketch dimension](native-sketch-dimension.png)
- [Sketch formula](native-inline-formula.png)
- [Pattern task formula](task-inline-formula.png)

## Verification and installation

The existing native GUI and FreeCADPlus scripts build successfully. The broad staged
run covered 73 checks; its two Tab-completion failures were corrected and the three
final staged completion/Properties checks pass. **All 73 final installed checks pass**
with zero failures/errors: [result](installed-result.json), [log](installed-tests.txt).
Coverage includes arithmetic/literal persistence, inches, mixed units, angles,
invalid units, variable rename/insertion, autocomplete, Properties Enter/Escape,
sketch native commands, Undo, mesh, images, trimming, component/body patterns,
movement, measurements and the deferred-focus regression.

Intermediate checks also exposed popup insertion, unit-prefill synchronization and
compact-row clipping, all corrected before delivery. Keyboard unit tests now operate
the visible expression widget, retaining geometry/Undo/persistence assertions and
checking that typing does not emit preview commit signals. The deferred legacy-control
test still verifies focus, draft and commit counts, then exercises the new editor.
The expected missing-source measurement diagnostic is emitted by its negative test;
Qt minimum-geometry warnings do not indicate test failures.

The installer required no running FreeCAD process, retained rollback copies, and
verified all **17 installed payload hashes**. Owner system/user settings and desktop
shortcut are unchanged, verified again after the installed tests. See
[manifest](install-manifest.json) and [post-test check](post-test-verification.json).
No owner document was opened or modified. No release package or separate test app
was created. The unrelated untracked preview configuration is excluded from this change.

Build/GUI test/record scripts are archived here. They use the established external
`_temp builds/FreeCAD-Plus` runtime and isolated validation settings; the rendering
fixture scripts expect the workspace `single-expression-preview` folder. Generated
fixture documents are disposable; durable results and screenshots are retained here.
