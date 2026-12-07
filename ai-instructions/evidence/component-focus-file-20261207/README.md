# Real STEP active-part focus verification — December 7, 2026

The owner requested testing the delivered focus behavior on their actual
56-solid STEP file. This exercises the existing approved behavior; it adds no
new interface or workflow. Private geometry, source labels, framebuffer images
and detailed diagnostics remain outside the repository.

## Failure and correction

The installed build reproduced a real failure: activating a child solid in the
nested placed assembly left the other solids opaque. The equivalent isolated
assembly faded correctly, and tested viewport picks mapped to the right rows.

Native tracing found that invalidating shape caches temporarily removed and
reinserted linked snapshot children. Coin audited the stored `SoPath`, shortening
the active occurrence from 17 nodes to a nine-node ancestor. The renderer then
treated the entire ancestor assembly as active. Successful name resolution and
the previous shallow/synthetic checks did not detect this case.

`SoFCSelectionAction.cpp` now retains the exact node identities and occurrence
indexes with explicit references before cache invalidation. It also snapshots
the shape nodes before touching them, since those touches can alter search paths.
The next context refresh replaces the snapshot; clearing the context or destroying
the view releases its references. The existing 75% opacity calculation, active
descendant exemption, native material renderer and selection projection are
unchanged. No saved appearance or geometry is changed by the fix.

A deterministic nested-link regression removes/reinserts the native child at the
same index, reproducing the cache lifecycle without relying on timing or private
geometry. It fails on the previous binary (118-channel pixel difference) and
passes on the corrected binary. Ten focused staged checks pass, covering this
regression, native selection, repeated and imported parts, placed/isolated fading,
per-face transparency, recompute, Undo, hidden objects and restoration.

## Real-file method

The isolated app uses the installed native STEP reader and actual import review
with **Make each solid its own part** checked. It verifies 56 child links beneath
the original source part and retains the hidden 56-solid source compound.

Each solid is independently framed with a temporary per-view occluder filter.
Framebuffer comparisons verify that it fades when a sibling is active and
retains its original appearance when activated through the Components panel's
Edit action. Native ray picking finds a face, then `QTest.mouseClick` clicks it
in the actual viewport. Both tree selections must match the owning definition
and exact occurrence; active context, current tab and Undo count must stay fixed.
Clearing selection must clear both tree highlights. No hardcoded tree selection
or programmatic `Gui.Selection.addSelection` supplies these results.

Three solids additionally compare face-interior pixels with native materials set
to 75% transparency in the disposable document. The reference is restored after
each comparison. Visible and revealed back edges are excluded from this opacity
comparison: contextual fading fades edge lines as well, whereas changing face
materials preserves the original dark edge styling. Original materials,
visibility, object identities, Undo count and source-file hash are checked after
the run. Whole-assembly captures check the unfiltered display as well.

The runner has a ten-minute hard limit and a 90-second inactivity limit. It uses
a private profile and never closes or reloads the owner's existing session.
The actual framebuffer and Qt tree panes are captured separately: ordinary
`QWidget.grab()` produces an unreliable image of the embedded OpenGL viewport.
Any combined evidence sheet labels the native captures outside the app images.

## Delivery status

All 56 solids pass the staged real-file checks; all three material-reference
comparisons have zero face-pixel error. A coarse click grid missed solid 36,
which is a thin rod. The first 35 successful checks were retained, then the
remaining 21 passed using geometry-derived click candidates verified by native
ray picking. This was a test-targeting correction, not an application change.
[Combined staged receipt](staged-file-result.json).

Two files are installed with rollback: `FreeCADGui.dll` and the added regression
test. The other 296 protected runtime/settings/launcher files are unchanged.
The owner session is left running; restarting Plus is necessary to load the
corrected native library. [Installation/preservation manifest](installation.json).

The final installed run passes all 56 solids in one fresh session (440.250 s).
With the first solid active, each of the other 55 is checked for fading; the
first is also checked with a sibling active. Every solid is activated separately
and clicked in the viewport, with exact Parts/Assembly identity assertions.
All three 75% material-reference comparisons have zero face-pixel error. An
additional unfiltered whole-assembly mouse click selects the correct two rows
without changing the active part. Materials, visibility, object identities,
Undo history and source STEP hash remain unchanged.
[Installed real-file receipt](installed-file-result.json).

The [ten focused staged regressions](staged-regression-tests.txt) pass; the
[new regression on the previous binary](old-build-regression.txt) fails as
expected. The [native build](build.log) succeeds. Installed payload hashes match
the tested staged library and regression source. Private screenshots remain in
the local validation output and are delivered directly in chat. No new menu,
import route, grouping behavior or selection projection was introduced.

Build and verification use the existing external build/runtime. No private STEP
data or screenshots are committed; hosted Actions remain skipped under the
December rationing policy. Prior broad-suite baseline limitations remain as
recorded in the [earlier focus delivery](../component-focus-20261207/README.md).
