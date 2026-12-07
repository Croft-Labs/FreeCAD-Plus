# Three-tier STEP workflow — implemented and installed December 7, 2026

The later [aligned-edge automatic grouping update](../step-auto-group-20261207/README.md)
supersedes the initial Find groups minimum-distance heuristic described here.
It retains this delivered task layout, source references and sewing workflow.

The owner requested implementation, preservation of STEP structure, expandable
and visible/hidden groups, isolation, nearby-edge discovery, surface move/copy,
and a separate sewing/solid tier. The expanded screens were explicitly approved
in chat: **“Approve these screens and implement.”** The earlier two-tier and
single-group sewing previews are superseded by this delivery.

## Using the workflow

1. **Import structure.** File Import/Open stages STEP through the native reader.
   The review now displays the source hierarchy, including instances, before
   acceptance. STEP assembly merging, object reduction, compound expansion and
   multi-document output are disabled for this import only; hidden objects are
   retained. Persistent importer preferences are not rewritten. Source assembly
   LinkGroups and their product definitions become Plus parts/instances; ordinary
   surface leaves in geometry containers stay in their owning part. Repeated
   definitions and occurrence placements remain shared. Valid solids are retained
   without being sent through surface recovery.
2. **Organize groups.** After Apply, use **Organize imported surfaces…** to choose
   a source part, or activate that part and use **Modeling > Other > Surface groups**.
   Expand/collapse groups and select member faces in the tree or viewport. Click
   adds a viewport face; Shift-click removes it. Group checkboxes control draft
   visibility; Show only this group and Show adjacent objects provide temporary
   inspection. Restore view clears those filters. Show all groups is a deliberate
   visibility edit. Apply stores group names, visibility, memberships and confirmation.
3. **Sew / Solid.** Apply grouping, then choose the third tab. Select confirmed
   groups, select Sewn surface or Solid body, set joining tolerance and result names,
   and inspect the actual native preview. Apply creates a separate result per selected
   group in one transaction. Open boundaries are highlighted and prevent solid
   creation. Existing groups and source geometry remain available. Double-click/Edit
   in History reopens the same group or sewing workflow.

## Actual installed screens and geometry

- [Tier 1: hierarchical STEP import review](import-structure.png)
- [Tier 2: expandable groups, visibility, move/copy and adjacent search](organize-groups.png)
- [Tier 3: eight checked groups ready for solid creation](sew-solids.png)
- [Native solid preview](solid-preview.png)
- [Eight created solid bodies](solid-results.png)

These are installed FreeCAD captures using a generated STEP assembly containing
a surface-bundle part and an independent solid cover. They are working native
geometry, not the earlier mockup. Shared task controls adapt to the native task
dock and scroll; the standalone proposal used a wider fixed window. The unrelated
viewport rendering, document appearance defaults and Classic workflow are unchanged.

## Group and display semantics

Groups store references to original source faces; moving removes assignments from
the origin and adds them to the destination. Copy retains both assignments. Existing
destination membership is not duplicated within a group. Copying never reparents,
duplicates or modifies the original imported object or BRep. Empty groups remain
available after a move, split, merge or Find groups operation. Merge combines
membership only, not Boolean geometry.

**Find groups** proposes connected sets using cached boundaries, an X-axis bounding
box sweep and exact native edge distances. Its groups are explicitly unconfirmed.
Proximity, shared color and mere contact do not prove intended body identity.
Confirm membership is a separate user action; moving/copying into a group clears
its confirmation. Changes to an original face fail a conservative identity guard
until the user reviews and confirms the current membership. Missing sources remain
errors instead of silently selecting another face. Native source links keep fixed
slots when source objects are deleted.

**Show adjacent objects** compares the selected group's/surfaces' edges with other
member surfaces in the same active part, including hidden groups. The distance is
a unit-aware search threshold, independent of joining tolerance. Matching surfaces
are temporarily highlighted and listed with measured edge distance. Clicking a
match selects its group member for move/copy. It does not change membership or
sew anything. Search has cancelable progress and does not write to the document.

Grouping runs within the active component's defining document. It does not move
surfaces across separate assembly part definitions, search the entire assembly,
or reorganize STEP instances. Activate the relevant source part to work there.
Unstructured compatible flat intake still has the explicit **Geometry in active
part** choice; the default does not guess that distinct source products are one
part. Solids are excluded from automatic surface inventory; mixed solid/surface
compound extraction and cross-part recovery remain separate cases.

During organization, temporary native scene nodes show group members and support
viewport picking. Original source geometry and accepted group objects are hidden
only for that draft display. Cancel restores its baseline. On accepted grouping,
the retained source objects are hidden and accepted group geometry supplies the
visible presentation, making group visibility meaningful. Original BReps, IDs and
owners remain intact and inspectable in History. A later Cancel retains earlier
Apply results and accepted visibility; isolation/adjacency filters are discarded.

## Sewing and persistence contract

Native BRep sewing uses the requested tolerance. A narrow correction in
`src/Mod/Part/App/TopoShapePyImp.cpp` forwards the Python argument to the existing
native `TopoShape::sewShape(tolerance)` implementation. No new sewing kernel,
triangulation or surface-fitting approximation was introduced. The native default
tolerance remains unchanged for callers that omit it.

Each group must form one connected, valid manifold shell with every input face
accounted for. Duplicate/dropped faces and disconnected results are rejected. Solid
mode additionally requires closure and a valid, positive-volume native solid;
orientation is corrected on the result copy. Periodic seam edges are distinguished
from open circular boundaries. No automatic hole filling, increasing tolerance,
fusion of groups or promotion to assembly parts occurs. Inferred multi-shell cavity
recovery is not supported in this increment; existing imported solids with cavities
remain untouched.

Accepted group nodes are `Part::FeaturePython` objects with versioned membership
properties. Sewn surfaces use a native shape feature; solids use a background
`PartDesign::Body` and `PartDesign::FeaturePython` result. There is no ambient active
Body requirement. Results depend on their saved group, native length tolerance and
mode, and support recompute, Undo/Redo, shared unit/formula controls and editing.
Changing a group's membership invalidates prior confirmation and therefore its
dependent sewing result until reviewed. Changing surface/solid type when editing
an existing result requires a new result, preserving the original feature identity.
Schema 10 already permits these native feature types; no document schema migration
or rewriting of existing files is performed.

## Verification

| Check | Evidence |
| --- | --- |
| Source acceptance | **86 passed**, zero failures/errors; [receipt](source-result.json), [log](source-tests.txt) |
| Installed acceptance | **86 passed**, zero failures/errors; [receipt](installed-result.json), [log](installed-tests.txt) |
| Large grouping fixture | 312 faces correctly yield twelve unconfirmed 26-face groups; included in both suites |
| Real STEP workflow | Import hierarchy, 70 source faces, twelve groups, eight created solids; source STEP removed; [receipt](workflow-result.json) |
| Fresh-process reopen | Twelve groups, 70 references, eight valid solids totaling 192 mm³, History edit reopened; [receipt](reopen-result.json) |
| Native build | Existing CMake Part target passed; [log](build.log) |
| Script packaging | Existing FreeCADPlusScripts target passed; [log](script-build.log) |
| Native installation | Part binding backed up and replaced; original mapped module retained for the open owner process; [manifest](native-install.json) |
| Script installation | Nine script files match source/build; **295 other runtime files preserved**; [manifest and rollback](installation.json) |

The suite includes 23 new surface-workflow cases plus all 63 preceding CAD import,
mesh import and file-workflow checks. Coverage includes real distinct STEP products
and repeated instances under conflicting requested reader options; direct geometry
ownership; materials/placement; move/copy; source deletion/change; adjacent distance;
search cancellation; actual viewport click/Shift-click; expand/collapse; isolation;
visibility acceptance/restoration; open/closed/disconnected/duplicate geometry;
tolerance above/below a physical gap; downstream Boolean use; single-step Undo/Redo;
group and result History editing; import-to-organizer handoff; and save/reopen.

Retained script-build output has trailing whitespace trimmed for repository
checks; diagnostics are unchanged. Local verification supplies this increment's
coverage; the commit uses `[skip ci]` under the December hosted-minutes policy.

During development, the initial 312-face search repeatedly resolved geometry and
was stopped in its explicitly identified disposable process. Cached geometry and
broad-phase filtering resolved that issue; the final full suites complete in about
one minute. Checks also caught visibility restoration after Apply/Cancel, native
reader identification (its callable metadata is not a reliable module identifier),
and a source-runner module-cache issue in History editing. Each was corrected before
final acceptance. An intermediate placement assertion incorrectly asked a Compound
for a center of mass; it now checks the known transformed solid center. These are
not reported as passing intermediate runs or owner-document incidents.

## Approval, delivery and reproduction

Approved companion review: `595ae1feb892`; baseline
`84a2f7a4adb33176e7eb3fdbce1f75bc0a011d6b`; allowlist `preview.py` only;
fingerprint `eb2ff3831c57ee0a0473fe4b1e937e2417e7018878fe341b452229127ad7b3d2`.
[Approved structure](approved-structure.png), [groups](approved-groups.png),
[sewing](approved-sewing.png), and [standalone fixture](approved-preview.py) are
retained separately from working-app evidence. Chat approval authorized the change;
the agent did not alter companion approval state.

Runtime: `C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/app`.
Restart the existing FreeCAD Plus application to load the new native binding and
scripts. Its owner session, files and settings were left open and unchanged. Core
executable, launcher and FreeCADApp library hashes were preserved; only Part's
sewing binding and the nine listed scripts were delivered. No separate app clone,
release, hosted build or packaging change was made.

Final run directories under that runtime's `validation`: source
`step-workflow-source/run-472fa00e3e`; installed suite
`step-workflow-installed/run-76ed02a7c1`; real workflow/captures
`step-workflow-installed/run-80402bd90f`; independent reopen
`step-workflow-installed/run-ef736d702f`. `run.py regressions` runs source checks;
`run.py installed regressions` tests the installed app. `run.py installed capture`
generates the real STEP demonstration; `run.py installed reopen-from=<capture-dir>`
opens it in another process. Each run uses an isolated profile and a unique directory.
`build.py`, `install-native.py` and `install.py` document scoped local delivery.

Remaining importer qualification stays in the [import plan](../../IMPORT_REWORK_PLAN.md).
This delivery does not certify every STEP encoding, add-on importer, legacy native
command, scaled source link or per-instance appearance override. Those earlier
explicit intake boundaries remain in force.
