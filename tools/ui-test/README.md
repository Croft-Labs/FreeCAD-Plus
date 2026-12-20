# FreeCAD Plus UI checks

Run the harness with Python 3 and the GUI executable you want to verify. On
Windows, the working copy includes a Python executable beside FreeCAD Plus.

```powershell
& "./bin/python.exe" "./tools/ui-test/run.py" "./bin/FreeCADPlus.exe" --artifacts "./ui-test-results"
```

Each run launches a separate GUI process with fresh preferences, a temporary
profile, and disposable CAD documents. Qt sends mouse and keyboard events
inside that process and leaves the system pointer available. The process exits
after the checks. The launcher returns a nonzero status on failure or timeout.

The save checks cover File → Save, the toolbar Save button, Ctrl+S, and
File → Save As. They look up controls by Qt object name or action ID,
check visibility and enabled state, and send input at the target's current
position. Save As uses FreeCAD's Qt file chooser with native dialogs disabled
in the disposable profile. The checks read the resulting CAD archives and
verify that Save As preserves the original.

The launcher prints the run directory. Open `results.json` for the FreeCAD
version, per-route timings and failures. Each route also records its last step
in `steps.log` and captures `failure.png` on an assertion failure.
`blocked.png` shows a dialog or popup that timed out. Use `freecad.log` to
diagnose startup failures. The directory retains the disposable profile and
archives for inspection.

To add a workflow, use the `Ui` input helpers in `ui_events.py` and assert
the result after the user-facing action. APIs are useful for setting up
fixtures and reading results.
