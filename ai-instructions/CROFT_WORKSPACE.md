# Croft PLM workspace

## Windows development builds

FreeCAD Plus and PrusaSlicerPlus open the same project database through the same Qt workspace. Both integrations are optional and off by default.

1. In FreeCAD Plus open **Edit → Preferences → Croft PLM**. Select a local SQLite database outside the synced vault. Open **Croft PLM → Projects** or **Browser** to show the document tab. **CAD file manager** retains the earlier browser, including check-in, revision, comparison and collection workflows.
2. In PrusaSlicerPlus choose **View → Croft PLM**. Select the same database and vault and choose **Connect**. Opening the FreeCAD workspace suggests its paths. A previously connected slicer profile keeps its own selection until disconnected. Alternatively choose **Create workspace** for a new, independent database and empty vault.
3. The Windows slicer tab runs Python 3.11+ with PySide6 and SQLite 3.37+ in a separate process. The development launcher suggests the adjacent FreeCAD Plus Python runtime when available. Set CROFT_PLM_PYTHON to a trusted compatible python.exe or select it when prompted. No FreeCAD application or network service needs to be running. The tab is currently Windows-only.
4. Never place the live database under Google Drive or use different live copies of the same database concurrently. Existing catalogs are verified and backed up before the version 5 migration. Close older clients first. To roll back, restore the pre-upgrade backup to a fresh local database with the previous client and matching vault. Newer records remain in the upgraded database.

## From project to plate

- **Projects** lists active projects first. Existing check-in groups retain their membership. Select **Set top-level file** once to designate the intended revision. No guess is made from folder order. **New project** accepts an exact CAD revision, standalone STL or 3MF. Files are shared by reference. Archiving retains history.
- Open a project to see the exact saved occurrence graph. Quantities in the tree are per parent. The selected component's required quantity is rolled up through the project. **Latest** shows the current design head, including drafts. It never changes **Used** automatically.
- **Related files** includes explicit reference links and earlier project members outside the physical structure. It never adds BOM lines. **All files** includes unattached parts and original files. Collections remain organizational.
- A local view preference beside the database remembers a clicked child per root and actor. Opening that same project in the other application restores the selection if present. The workspace starts on Projects. It does not force another open application to navigate.
- For a checked-in CAD part, close any same-named working document and select **Publish print mesh** in FreeCAD Plus. This tessellates the verified saved part. In PrusaSlicerPlus select the same part, then **Prepare plate → Open on Plater**. Each handoff creates a verified working copy in a plate directory beside the catalog. Keep it while using reload from disk. The vault object stays immutable.
- **Import STL or 3MF** stores original bytes and optional source notes. **Attach saved 3MF** on the exact source records a setup. Identical bytes on the same source reuse the previous setup. Distinct setups get S01, S02 and so on. The native slicer still owns 3MF editing and saving. Attach the newly saved file to capture another setup.
- **Prints → Record print result** is manual. Zero completed records a failed attempt. Allocated copies must be accepted, and accepted copies must have completed. The print history is specific to the selected revision. Loading the Plater never records a successful print. No G-code tracking, printer upload or printer control is included.

## Maintainers

The canonical package is src/Mod/FreeCADPlus/croft_plm in FreeCAD Plus. The slicer distributes the same six Python modules under resources/croft_plm so it can operate independently. Keep the files identical. From the slicer checkout run python -B tests/slic3rutils/croft_workspace.py PATH_TO_CAD_PACKAGE to check parity and exercise two clients on a disposable database.

The shared SQLite schema adds immutable project state, links, managed artifacts, exact workspace item identities and manual print records. Prior assignments are unchanged. New writes use foreign keys and immediate transactions. The app-specific adapters own CAD geometry, native dialogs, lifecycle and Plater loading.
