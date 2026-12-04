# Trim & Slice: Other group and dedicated icon

Owner approved the revised native preview in chat on December 3, 2026: “approved.
implement”. Review `fd14f95b5bd5` supersedes the intermediate Modeling-group preview.
Inspection confirmed the captured candidate remained fresh and within its five-file
scope. Chat approval is the authority; the companion approval state was not edited.
[Approval record](approval.json) records exact candidate/source hashes.

## Implementation

- Move `Plus_TrimBody` to Modeling tab > Other, using the approved medium size.
- Remove its special injection into the Classic Part Boolean inventory. Classic
  Boolean/split commands remain available and are not replaced by this Plus tool.
- Use the approved SVG of separated blue solids and a red cutting plane for the
  command and its History view provider. It no longer borrows `Part_Cut` artwork.
- Include the SVG in both the `FreeCADPlusScripts` build and installation rules.
- Preserve all existing trimming/slicing geometry, task options and dependencies.

## Verification and delivery

The existing toolbar regression now checks that exactly one button appears in
Other, not Boolean Tools, before and after activating Classic Part. It validates
the installed icon resource, command/view-provider agreement, enabled button,
native click dispatch and the Keep one side / Keep both sides task controls.

All **15 staged checks** and the same **15 installed checks** pass, including the
complete `TestTrimSlice` suite: two-body creation, references, recomputation,
surface/plane inputs, editing, mode switching, Undo and saved reopening. There are
no exclusions. See [staged tests](staged-tests.txt) and
[installed tests](installed-tests.txt).

`FreeCADPlusScripts` builds successfully, including copying the SVG:
[build log](build.log). Six installed files match their source, staged and built
counterparts; [installation manifest](install-manifest.json). Owner settings and
desktop shortcuts are unchanged, and rollback copies are retained. Restart the
owner application to load the updated modules and command icon.

The actual installed [ribbon capture](modeling-ribbon.png) was taken with the Trim
task open, so commands are disabled/gray as expected. The associated
[task capture](trim-slice-task.png) shows the existing two-sided workflow. No user
documents or owner application processes were modified or closed by validation.

Source and evidence are committed and published to the configured origin branch;
remote verification is recorded in the implementation chat.
