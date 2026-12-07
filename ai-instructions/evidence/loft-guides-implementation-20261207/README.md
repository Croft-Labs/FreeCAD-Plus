# Guided Loft implementation — December 7, 2026

The owner requested implementation of the earlier guided-Loft preview and tests
using sketch curves and 3D Curves. This is working native functionality, not the
earlier presentation prototype. The existing Profiles/Profile curves workflow
is retained; optional **Guide curves** sits immediately below it.

## Direct native screenshots and example documents

- [Sheet using sketch and 3D Curve guides](sheet-sketch-3d.png)
- [Solid using four 3D Curve guides](solid-3d.png)
- [Missing intersections retain the draft and disable Apply](missing-intersection.png)
- Native editable examples: [mixed-guide sheet](sheet-sketch-3d.cadprt),
  [guided solid](solid-3d.cadprt).

These screenshots capture the installed Qt task widget and native viewport.
Their labels are outside the captures. Some existing sections are collapsed for
readability. Disposable test documents/settings were used; the owner's open
session, documents, camera, appearance and preferences were not changed.

## Implemented behavior

The shared GeometryField/ReferenceCollector handles guide picking in the viewport
or History, Shift-click removal, Delete, Remove and Clear. Each row reports how
many selected profile contours it meets. Selecting it shows individual profile
checks. Missing intersections identify the actual selected contour and direct
the user to the separate Sketch or 3D Curve tools. The panel retains shared
preview caching, input emphasis, section errors, completion and keyboard handling.

Empty guide selections and legacy saved Lofts still use the original native
PartDesign solid or Part sheet evaluator. Guided Loft builds rational Coons cells
bounded by consecutive profile/guide crossings. Degree elevation, knot insertion,
exact C0 concatenation and homogeneous Bernstein products preserve the input
boundaries; the automatic approximate Gordon fitter from the feasibility probe
is not used or vendored. No extra dependency/workbench is installed.

Guides may extend past the end profiles; only their span between the first and
last selected profile is used. Guides can run in either direction. Profile order
must follow the guides. Compatible reversed profile traversal is handled without
changing the requested section sequence. Component transforms are resolved before
solving. Solids are capped and sewn, then use the existing New/Add/Subtract flow.

Optional `LoftGuideCount` and individual `LoftGuideN` native LinkSubGlobal slots
extend the existing Loft recipe. A deleted source retains its missing slot,
invalidates the result and remains visible for repair. Guide links participate
in history/cycle checks and topology naming. Existing feature identities and
ordinary Loft properties remain compatible. Editing, Cancel, Undo/Redo,
source recompute and document persistence use the established transaction/proxy.

## Supported boundaries

- At least two guides; one selected contour per profile, without holes or vertex ends.
- Open profiles require guides at both endpoints. Closed profiles form a cyclic strip network.
- Each guide must meet each selected contour once, at distinct points. Overlap,
  multiple crossings, crossing/touching rails and inconsistent order are rejected.
- Lines, piecewise curves, non-rational B-splines and rational arcs/circles are supported.
- Continuity is positional (C0). Tangent/curvature continuity is not enforced.
  Guided Closed/Ruled options are rejected explicitly; ordinary Loft retains them.
- Rational networks producing nonpositive homogeneous patch weights are rejected.
- Significant bends are exposed as face boundaries. Dense native projected curves
  retain every input knot/pole without generating a face for every tiny bend.
  The implementation limits a cell to 256 patches and a whole network to 512.

Intersections use 1e-7 mm admission tolerance. Native validity, closure/volume and
interference checks guard the result. Native BOP diagnostics consisting **only**
of `GeomAbs_C0` are accepted because C0 continuity is intentional; other errors,
including invalid curve-on-surface and interference findings, are rejected.
This does not promise success for arbitrary folded or pathological networks.

## Verification

The installed suite covers 12 guided-Loft tests plus 31 ordinary Loft, grouped
profile and component-modeling regressions. See [test output](installed-tests.txt)
and [machine receipt](installed-tests.json). A separate process reopens and
recomputes the saved solid: [reopen receipt](installed-reopen.json).

Guide-specific coverage includes:

- Sketch-only, 3D-Curve-only and mixed sheet guides; solid smooth/straight rails.
- Through Points, From Two Sketches and Sketch + Depth guide features.
- Circular profiles and rational arc guides; normal and reversed guide traversal.
- Component placement, reversed profile topology, Add and Subtract.
- Missing sources, overlapping/multiple intersections, crossing rails, invalid order,
  missing boundary guides and unsupported options.
- Actual panel picking, intersection detail, Apply/reset, edit/Cancel, and missing-link display.
- Guide edits/recompute, delete/Undo recovery, source Undo/Redo, downstream cap-face
  extrusion references, identity retention and native document save/reopen.

Boundary checks sample 41 points per connected input curve against the resulting
faces with a 1e-6 mm threshold. These are fixture-specific numerical checks, not
a claim of a sampled global maximum-error certificate. The construction itself
preserves the boundary curves algebraically, subject to intersection/native
floating-point tolerances. The old feasibility fitter's 0.001–0.002 mm errors
were not accepted by relaxing the check.

Development caught and corrected two geometry problems: unsplit polyline corners
gave inaccurate native extrema results, while splitting all 5,481 small segments
of a projected curve overwhelmed native shell sewing. Rational C0 boundaries
also required explicit patch splits to pass curve-on-surface checks. The final
tests exercise those cases. An exploratory test/reopen overlap was discarded as
acceptance evidence; the final runner locks its disposable profile and the final
suite/reopen/capture runs are serial.

## Packaging, preservation and provenance

`FreeCADPlusScripts` builds successfully; [build log](build.log).
Five installed files match source hashes, with 280 unrelated Python modules,
executable and launcher files preserved. [Installation manifest](installation.json).
The rollback directory is
`C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/rollback/loft-guides-20261207`.
The existing FreeCAD Plus 2.0.0 shortcut retains its launcher, arguments and working
directory. The owner session remains open and needs a restart to load the update.

The approved workflow basis is [the earlier native preview](../loft-guides-preview-20261207/README.md),
companion session `3ee79966c0dd`, fingerprint
`28e0fca22791a52ff2335494b1f2b3a46ae9ed8713942e0fddc6c1559d6850d1`.
Inspection remained fresh with no scope violations; approval state was not
changed by the agent. The later direct implementation request supplies authority.

Reproduction scripts/macros in this folder are evidence harnesses, not installed
modules. They use this machine's app/source paths and a disposable validation
profile. `test_run.py installed regressions`, then `installed reopen`, then
`installed capture` must be run serially. The source test lives in
`src/Mod/FreeCADPlus/TestLoftGuides.py`. The pre-existing untracked
`project.previewfirst.json` remains untouched.
