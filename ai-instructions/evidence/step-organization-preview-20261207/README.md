# Two-tier STEP workflow — revised proposal, December 7, 2026

**Historical proposal:** superseded by the explicitly approved and installed
[three-tier STEP workflow](../step-workflow-20261207/README.md), including expanded
group controls and a separate sewing tier. The mockups below are retained as
design history, not the current implementation status.

Owner clarification: preserve a STEP file's own structure, and provide management
when hundreds of surfaces represent a much smaller number of bodies. This revises
the earlier single-group sewing proposal. It does not implement another import
change, install a utility or claim automatic reconstruction of lost source intent.
The [delivered import/History fix](../import-fix-20261207/README.md) remains installed.

## Direct previews

- [Tier 1: preserve STEP source structure](source-structure.png)
- [Tier 2: organize surfaces and make bodies](surface-groups.png)

Standalone Qt mockups with fictional counts/statuses and disconnected actions.
They are not native FreeCAD geometry results or an interactive CAD utility.
The second screen illustrates a later review state: 312 surfaces in 12 proposed
groups, with eight memberships confirmed and solid-ready, two confirmed but open,
and two still ambiguous. It does not imply those memberships were auto-approved.

## Tier 1 — import the declared structure

Preserve source assembly nesting, part definitions, occurrences, names, placements
and supported appearance. Keep repeated instances linked to one definition.
Distinguish assembly structure, part identity and geometric bodies: one part may
contain several bodies; a shell or face is not automatically a part. Valid native
solids remain solids without sewing. Preserve source body/shell membership wherever
the reader exposes it. Keep separate shells of a declared solid associated with
that solid, including inner cavity shells; do not split them solely by connectivity.

Surface objects inside a declared part belong to that part, without manufacturing
a separate child component for each surface. Where neither part nor body ownership
survives the source translation, retain loose surfaces in a clearly named unassigned
collection under valid Plus ownership. This is an organizational container, not a
claim that they were one original part or body. Wire/point content stays classified
and preserved outside the surface recovery operation.

Allow **Import structure and surfaces** to finish immediately. **Import and review
surfaces** first completes the same import transaction, then opens tier 2. Recovery
can also be opened later from imported parts/History. Canceling tier 2 retains the
accepted import. Never require a completely repaired solid before importing a
supported surface model. Import validation and all-or-nothing source conversion
remain separate from optional recovery of selected surface groups.

Source metadata takes precedence over inferred grouping. Names/colors alone are
not source body IDs. Detect when native merge/compound options remove hierarchy;
explain the conflict with preserving structure and offer a temporary reread using
appropriate options, without silently changing global importer preferences.
If the translation lacks necessary identities, disclose that limitation instead
of labeling inferred groups as original source structure. STEP structure means
logical assemblies/parts; it does not mandate separate disk files per part.

## Tier 2 — organize, review and recover bodies

Work within one source part/definition at a time. Analyze a repeated definition
once; preview it in the selected occurrence's coordinate frame, preserving the
other instances. Crossing part boundaries requires an explicit ownership action
with existing clone/extract rules. Never sew adjacent assembly components together
merely because their faces touch.

| Evidence | Treatment |
| --- | --- |
| Source-declared body/shell membership | Retain it and show its source identity. |
| Shared topology and uniquely matching boundary edges | Suggest a surface group; require membership review before body creation. |
| Color, name, proximity or overlapping bounds | Optional review/filter hints; insufficient to establish body identity. |
| Conflicting matches, missing faces, nonmanifold seams or possible cavities | Needs review; retain all affected surfaces. |

The list shows group name, member count, membership evidence/confirmation and
geometric result status independently. A closed shell is not proof of the intended
part identity. Open gaps can fragment one intended body into several connected
sets, while touching bodies can appear connected. Connectivity is therefore a
candidate-generation step, never the final grouping rule.

Required management: select/highlight/isolate/show all, name, confirm membership,
split a group, merge groups, move selected surfaces, and return surfaces to
unassigned. Explicitly distinguish **merge group membership** from Boolean union.
Keep face coverage accounted for: each eligible source face belongs to exactly
one accepted recovery group or unassigned pool, with no silent omission/duplication.
Support subfaces within a single imported compound as well as separate sheet
objects. A compound of hundreds of faces must not require hundreds of part rows.

For each confirmed group, offer **Sewn surface** or **Solid body**, using shared
tolerance/units/formula controls, preview, recompute, errors and completion behavior.
Show open boundaries in the actual future viewport, not just an edge count. Preserve
original geometry, identities and appearance. Keep associative source references
and derived output in History; grouping itself does not mutate source topology.
Changing membership or tolerance invalidates cached readiness until recomputed.

Bulk creation acts only on the explicitly reviewed list of confirmed, valid groups.
The example offers eight solids while leaving four groups unresolved. Present the
exact names, destination and output modes before committing those eight atomically
in one defining-file transaction. Revalidate immediately before commit; an unexpected
failure rolls back that selected batch instead of silently skipping a group. The
user can deliberately select a smaller ready subset next. No automatic retry with
a larger tolerance, hole filling, merging of solids or deletion of failed surfaces.
Done/Cancel retain prior accepted Apply/bulk transactions under the shared lifecycle.

Outputs remain separate bodies within their source part by default. Promoting
groups to separate child parts is an explicit organization operation with naming,
placement, reference and Undo checks; creating solids alone must not rewrite the
assembly tree. Saving pending assignments for later review needs a versioned recipe
contract, missing-reference behavior and reopen tests before implementation.

## Implementation order and checks

1. Extend the staging manifest to distinguish actual source containers/definitions,
   instances and body/shell/face membership from reader-created geometric objects.
   Check `ImportOCAF2`/XCAF translation and STEP options for loss before inferring.
   Current `shape_import.Plan` maps geometric nodes to part definitions in default
   mode; this can still produce one part per surface. The new grouping distinction
   is not already implemented by the delivered ownership fix.
2. Adjust normalization so geometric leaves stay within source-defined parts;
   qualify structureless files and mixed solid/surface compounds. Retain existing
   import staging, validation, rollback and History recovery.
3. Implement read-only group analysis, scalable edge candidate search with cancelable
   progress, and explicit membership editing. Do not globally sew all input faces
   to discover membership: ambiguous seams could join unrelated bodies. Reader
   metadata failures must not erase the raw source geometry.
4. Implement the per-group sewing evaluator and shared task adapter, then the scoped
   bulk commit. The earlier finding that the Python `sewShape(tolerance)` binding
   does not forward its argument still needs a narrow fix/test or verified alternative.
   For the bounded initial recovery, require one valid manifold shell; solids also
   require closure, correct orientation and positive valid volume. Source solids
   with cavities are preserved. Inferred multi-shell/cavity groups need explicit
   later semantics and must be reported unsupported rather than filled incorrectly.
5. Persist stable source-qualified membership references, evidence kind, confirmation,
   tolerance, output mode and result identities. Source deletion/change invalidates
   affected groups; never silently remap face indices to different geometry. Verify
   new properties fit current document validation or specify a schema migration.

Acceptance fixtures: nested/repeated STEP assembly; twelve source-defined parts
each represented by surfaces; a structureless 312-face/12-body dataset; several
bodies in one part; one compound containing all surfaces; nearby/touching solids;
gaps above/below tolerance; duplicate/reversed faces; nonmanifold edges; cavities;
mixed solids/sheets/wires; split/merge/reassignment with complete face accounting;
cancel/Undo/Redo; deleted source references; save/reopen of pending and accepted
groups; downstream modeling; deterministic results and usable progress at thousands
of faces. Third-party fixtures remain needed; illustrative counts are not test results.

## Preview evidence

Companion `adf9e89d9545`, baseline `f0fe0b88a5a50750032944d315c30b9c476ab774`
(the previous standalone sewing mockup, not an installed screen). Candidate allowlist
is `preview.py` only. Fingerprint
`bd69050c3f86caf7f2b665d40f44f48768c143a6cf918a0ba901db5d2e158f23`.
Capture was fresh with no scope violations; approval remains absent. Both states
were visually inspected. No production source/runtime or owner document changed.
