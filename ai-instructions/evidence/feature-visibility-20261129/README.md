# Saved feature edit visibility

Owner approved preview 29ef3c287520 and implementation on November 29, 2026.
Approved fingerprint: b9ba178cfe35f49d54d676b0d7911f1c8ada42f9aa93aca55b94aea88fec0f5a.
Chat approval is authoritative; companion approval state was not changed.

Features save the scene chosen during creation or their last accepted edit,
including unrelated visible guides. Reopening restores that scene. Cancel keeps
the previous context, and leaving restores outside visibility. A successful
operation retains its normal new-result/source visibility changes. Apply records
each accepted result, including both Slice bodies. Sketcher's Exit Sketch accepts
its scene while preserving native self-visibility restoration and the History eye.

## Implementation

- `feature_visibility` owns a single editor session, baseline/desired states and
  transient restoration. Hidden `PlusEditVisibility` output metadata contains
  local names plus native IDs and booleans, never dependency links.
- The shared transaction helper writes context only inside explicit Done/Apply
  scopes, before the geometry transaction commits. Field edits cannot publish an
  unaccepted scene. Operation failure reapplies the editing scene.
- Extrude-derived editors (Revolve, Loft, Sweep, Helix, Boolean, dress-ups and
  Thicken), Shell, Plane, Sketch placement/drawing, Transform, Trim/Slice, Mesh,
  derived geometry, images and measurements use the common lifecycle.
- Plus native edit routes and native result-name hooks cover native feature and
  primitive dialogs. Datum metadata joins the native commit, preserving Undo.
  Immediate reviewed operations write context through their pre-commit callback.
- App Visibility is a NoModify mirror: ordinary show/hide changes are observed
  on the GUI provider. Native changes are sampled after the event so TempoVis's
  exit restoration cannot overwrite user choices. History eyes are immediate.
- Preview masks/materials remain separate; save-in-editor writes normal display
  state and resumes the editing scene. Source/host document closure cleans up.
- Labels can change without losing context. Deleted/reused IDs are ignored;
  new objects retain their current state. Independent copy remaps local identities.
  Legacy features acquire a context on their next accepted edit. Classic documents
  retain native routing. Optional metadata needs no document schema conversion.

## Validation and delivery

- Final staged suite: **42 passed**, zero failures/errors (`staged-tests.txt`).
  Includes dedicated visibility tests, Trim/Slice and transform suites, relevant
  Extrude, Shell, native datum, sketch and document-close checks.
- Native GUI scene capture: **both recall checks passed**. The unrelated guide
  returns on Extrude reopen, and surrounding geometry stays hidden on sketch
  reopen. `native-workflow.png` combines actual History-widget and native viewport
  captures with explanatory headings. No simulated recall code is used.
- Python-only update: 23 source/staged/installed file hashes match. No new native
  executable or library was built. Original files retained in validation rollback.
  Owner settings and desktop shortcut hashes are unchanged (`install-manifest.json`).
- **12 installed tests passed**, plus **4 fresh-process reopening checks**
  against the staged saved model; results are recorded alongside this file. Save work and restart the owner app to load the updated Python modules.

An exploratory run of older Shell tests found two focus-dependent failures and
one test still expecting the superseded native Fillet editor. All three reproduced
on the unchanged installation (`unchanged-baseline-tests.txt`). They are not
counted as passes. An old immediate-command suite still expects Boolean's old
dialog and left a modal task open; only that isolated test process was stopped.
Its native Compound coverage was replaced with a dedicated passing context/Undo
test. Obsolete visibility expectations were updated to the approved Cancel/exit
behavior. Earlier investigations also corrected fixture filenames and imported
component-name collisions without changing production naming rules.

Generated runtime evidence lives under `_temp builds/FreeCAD-Plus/validation/
featurevisibility29`. All documents used here are synthetic; owner documents and
the running owner process were not modified or closed. Publication is tracked by
the focused implementation commit, pushed under standing owner authorization.
