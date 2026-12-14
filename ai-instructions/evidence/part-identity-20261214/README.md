# Component identity and sorting

The owner approved the Parts and Assembly preview in chat. The installed
FreeCAD Plus 2.0.0 screenshots below show the working Qt controls and
a synthetic wing mount in an isolated profile. The main window captures
use the application's own viewport framebuffer.

| Tab | Full window | Components |
| --- | --- | --- |
| Parts | [Workspace](Parts.png) | [Part Number ascending](Parts-panel.png) |
| Assembly | [Workspace](Assembly.png) | [Part Name ascending](Assembly-panel.png) |

Right-click a column heading and choose **Sort A–Z** or **Sort Z–A**.
Right-click a component for **Edit Part Number…** or **Rename**. A second
placement retains the definition's identifiers. An independent copy
receives fresh ones. Subsequent number edits keep earlier reservations
for that part, including after Undo. The registry is local to the profile.
Files from other profiles are checked when brought together.

## Verification

The source comparison starts at `5f0a570fff` on `codex/parts-collections`.
Each run used an empty model list, a disposable test directory, an isolated
profile and synthetic CAD data. Run the named unittest classes in FreeCAD
with PLUS_TEST_DIR set. The conversion checks also use PLUS_BASELINE from
the phase 1 fixture directory. Suites overlap.

- [87 branch checks](branchFinal.txt) passed for identities, definition
  and import naming, rename, visibility, quantities, copy and independent files.
- [38 focused checks](focused.txt) passed including legacy conversion.
- [37 installed-format checks](ownerVerified.txt) passed in a private copy
  of the installed app with the staged Python changes.
- [Seven installed checks](installed.txt) passed. [Another installed process](reopen.txt)
  reopened the saved assembly and validated identities and the local index.
- Three older TestComponentPanel assertions failed in the regression run
  and reproduced separately with the original branch scripts. The origin
  visibility test expected no assembly placeholder after reopening. The
  mouse test expected a double-click to switch to History. The per-view
  guard test expected a different occurrence path. These remain open.
  The focused tests cover the requested sort behavior and preserve exact
  selection of a repeated occurrence.

## Delivery and rollback

The installed schema 10 development app received 14 changed Python files
and two additions. For files with newer branch storage code, only this
change was applied to the installed sources. The branch keeps its separate
schema 11 support. No executable, DLL, launcher, shortcut or existing CAD
file was changed. [SHA-256 inventory](installation.json).

The backup is in `_temp builds/FreeCAD-Plus/rollback/component-columns-1214`.
Close the app and check the installed modules against the recorded after
hashes before restoring. Preserve later work if hashes differ. Copy the
14 original modules to `app/Mod/FreeCADPlus/freecad_plus`. Remove only
matching additions with null before hashes. Verify the restored hashes.
Keep the profile's FreeCADPlusPartNumbers.sqlite file with the profile.
Older versions use native component labels and cannot display independent
duplicate names. Preserve copies of newer documents before using an older app.
