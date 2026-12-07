# Active-part fade and component selection — December 7, 2026

Owner approved the [direct preview](../component-focus-preview-20261207/README.md)
with **“approved”**. Companion `596d3475244f` was re-inspected: valid preview,
no scope violations, fingerprint
`564f48fdc2df8c3547234b564ab0ac32328dddfcecabe54ce24d9bee02037774`.
Chat approval is authoritative; no tool approval state was changed.

## Delivered behavior

Active component and descendants retain authored appearance. Other visible
occurrences receive at least 75% transparency, preserving greater transparency.
This now includes nested parts in isolated/unused assembly roots. Switching
active parts updates the fade; root/file editing restores normal appearance.
Hidden objects stay hidden; temporary transparency is never stored in the model.

Viewport geometry clicks highlight the owning definition in Parts and the exact
occurrence in Assembly. Faces/edges, STEP child solids, nested/repeated instances
and relative isolated-root picks are covered. Matching rows reveal and scroll
without changing tab, active part or active assembly. Condensed groups highlight
their visible aggregate while retaining the native occurrence selection and
grouping mode. Clearing native selection clears the tree highlights.

Only occurrences represented in the chosen Assembly tree can be highlighted
there. Unqualified references to shared definitions do not arbitrarily select
an instance. If FreeCAD qualifies a bare feature with its current occurrence,
that exact native route is honored. Saved materials, geometry, placement,
hierarchy, visibility and Undo remain unchanged. History and modeling collectors
retain the original native face/edge selections.

## Implementation and delivery

`View3DPy.cpp` adds an optional preview argument to the existing `setComponentFade`
binding. It resolves the borrowed native child-provider path beneath
`PlusUnusedPreview`, including occurrence indexes. The established render action
and its `max(0.75, authored)` calculation are unchanged; existing callers remain
compatible. `isolation` clears the old fade scope before replacing its preview
and refreshes the new scope afterward. `panel` routes isolated fading and maps
native picks through object/link identity, ignoring labels and stale references.
Tree signal blocking prevents feedback into native selection.

Production scope is the native binding plus `panel.py` and `isolation.py`; two
existing test modules gain coverage. Native GUI and scripts build successfully.
Five files are installed with matching staged hashes and rollback copies;
293 protected files remain unchanged, including other Plus scripts, executable,
core libraries, owner settings and launcher. The owner session was not closed
or reloaded. Restart FreeCAD Plus to load the update.

## Checks and evidence

Five focused staged selection checks pass: native face identity/context,
duplicate labels, isolated multiselection, repeated/condensed instances, and
STEP child solids. Native framebuffer checks verify placed descendants,
isolated siblings, active-part switching, preview recreation, higher per-face
transparency and root/file restoration. Original properties and Undo are checked.

An actual Qt mouse click on the shaft highlights Shaft in both trees. The
capture uses the baseline fixture with simulation disabled: no hardcoded tree
selection or object-transparency override runs. The viewport and tab captures
are inspected against the approved preview. **122 targeted installed checks pass**
with zero failures/errors in 130.909 seconds: [result](installed-result.json),
[test report](installed-tests.txt). The [installed native screenshot](installed-native.png)
and [mouse-click receipt](installed-capture-result.json) show real functionality,
not the earlier simulation. [Build](build.log), [staging hashes](stage-manifest.json)
and [installation/preservation manifest](installation.json) distinguish delivery
from source checks. Existing C++ CRLF line endings are preserved; diff whitespace
verification uses `cr-at-eol` rather than reformatting the native source file.

An exploratory 133-test module-level run included legacy imported test classes
twice. All 117 unaffected targeted cases passed. New test expectations were
corrected for FreeCAD's mapped topology names and automatic qualification of
bare references. The final suite names classes explicitly. Eight duplicated
legacy failures/errors match the previously recorded Components-panel baseline
limitations (file-root, double-click, repeated-route and conflicting import-name
expectations); they are not claimed fixed.

Two other old fading tests fail identically on the unchanged installed app:
closing a managed dock hides rather than disposes it, and an old hidden-root
pending-state assertion no longer matches current context behavior. They are
recorded as baseline limitations and excluded from the final passing suite.
New isolated-fade checks use the current lifecycle. No unrelated behavior was
changed to satisfy legacy assertions.

Early visual attempts imported Qt OpenGL too late, producing a generic widget
wrapper/blank capture. Final capture registers QOpenGLWidget before creating the
document, disables camera animation and reads the actual native framebuffer.
Blank attempts are not retained as final evidence.

Build/staging/test/capture/install scripts are retained here. Validation uses
synthetic fixtures only. Hosted Actions are skipped under the current rationing
policy; commit and push use the standing owner authorization.
