# Loft profiles and curves — presentation preview, December 6, 2026

Historical preview record: the owner subsequently approved implementation,
testing and installation. See the [delivered implementation](../loft-profiles-20261206/README.md).
The captures below were preview-only; no production source, installed application,
Loft evaluator, saved feature or owner document changed during their preparation.

The owner requested two coordinated lists: ordered profiles with Add/Remove and
reordering, never fewer than two; selecting a profile exposes its individual
curves and preserves that profile's curve subset when switching rows. Selected
curves must form a connected contour; solids require closure and sheets can use
open contours. Guide curves were discussed but are deferred from this preview.

## Direct screenshots

- [Current installed panel beside the proposed panel](comparison.png)
- [Proposed panel with unchanged native Loft fixture](proposed.png)
- [Open-sheet and disconnected-curve selection states](selection-states.png)
- [Solid with an incomplete contour](solid-open.png)
- [Two-profile minimum; Remove disabled](minimum.png)

These are actual FreeCAD Qt widgets captured in a disposable Plus process,
using the shared Section/error widgets. The candidate replaces only the profile
selection area of the installed Loft panel. Existing operation choices, Loft
options, result name, preview controls and completion layout are retained.
The two-list interaction is a presentation prototype using fixture records;
it is not connected to feature creation, persistence, viewport picking or a new
Loft calculation. Add selects from mock source choices. Done/Apply/Cancel save
callbacks are disconnected in the fixture. The contour checks model the fixture's
four-edge rectangles and are not a general CAD connectivity validator.

The main before/after uses the same three rectangular sketches and existing native
Loft result. Geometry/constraint counts, volume, area and face count are unchanged.
Secondary screenshots show panel states only; they do not claim evaluated sheet
or invalid-result geometry. The fixture's frozen result status is cleared there.
Captions are outside the app captures. Both sides use the same disposable light
palette; screenshot scaling was corrected for Windows device-pixel ratio. Owner
preferences were not changed.

Seven presentation assertions passed: retained per-profile selection, open-solid
rejection, connected open-sheet acceptance, ordering, minimum two profiles,
disconnected selection rejection, and recovery through Select all.
[Baseline receipt](baseline.json), [candidate receipt](candidate.json).
The baseline emitted an existing deleted-Formula callback warning during teardown;
the capture and geometry preservation assertions passed. No unrelated fix was made.

Companion review `b65975b0edd3`; exact candidate allowlist `loft_profiles.py`.
Captured fingerprint:
`dedb20a14e7475a5d78d4db8adbfa919d68d7f8870d42a68d731f0e4dec5e5f5`.
Capture reported fresh, no scope violations, no approval. No approval state was
written on the owner's behalf. Original production baseline: `f52763557a`.

Isolated prototype and renderer:
`C:/Users/dgium/Documents/__Apps/FreeCAD/loft-profiles-preview`.
Candidate:
`C:/Users/dgium/Documents/__Apps/_temp builds/app-render-companion/sessions/b65975b0edd3/candidate`.
The older Loft workflow previews are historical and do not cover this revision.

Implementation remains a separate task after review. First verify whether a
narrow selected-curve-to-wire adapter can retain the existing Loft evaluator;
do not infer that a workflow change authorizes replacing its backend. General
connectivity, closure, profile compatibility, stable references, new/edit flow,
viewport selection/highlighting, Undo and save/reopen still require implementation
checks. Guide curves require their own capability assessment and scope decision.
