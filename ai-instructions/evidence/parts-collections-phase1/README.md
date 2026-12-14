# FreeCAD Plus recovery checkpoint • December 13, 2026

Phase 1 covers the source checkpoint, the installed application and four
synthetic CAD inputs. No owner CAD files were opened, copied or converted.

## Source recovery

The base commit is `959fa965a31dd0bb64cc0fa7a2748f7a0ba48c2a`.
The annotated tag `rollback/pre-collections-959fa965a3` anchors that commit.
The migration branch is `codex/parts-collections`. All four submodule
checkouts matched the base commit's pins. The original development branch
is `codex/freecad-1.1.4-baseline`. No server-side protection rule was changed.

For source recovery, use a **new, empty destination** and the project fork.
Keep any ongoing development and untracked files in place.

```powershell
git clone --branch rollback/pre-collections-959fa965a3 --recurse-submodules https://github.com/Croft-Labs/FreeCAD-Plus.git FreeCAD-Plus-recovered
git -C FreeCAD-Plus-recovered rev-parse HEAD
git -C FreeCAD-Plus-recovered submodule status
```

Check HEAD against the full commit above and confirm each submodule has a
space prefix. Create a new branch there before editing. The tag records
tracked source only. Restoring the app can be done offline.

## Installed application recovery

The local recovery folder is `__Apps/FreeCAD/rollback/pre-collections-959fa965a3`.
Keep it private. The ZIP contains the development app, launcher, launch notes,
desktop shortcut and the two owner configuration files. Logs, other profile
data, build trees and project documents are outside that backup.

| File | SHA-256 |
| --- | --- |
| `FreeCAD-Plus.zip` | `5c9bc2d20649f220f164c61c37cdf7ba772ced289dd1b06916e681a6e8d24b67` |
| `files.sha256.json` | `cd3ede8c2745807c0a96de8d56f9b4ee9e5436fb8d5f6a9c235a5b4dbad7c156` |

1. Close FreeCAD Plus. Preserve newer work and the current installation.
   Run `Get-FileHash` for both files and compare with this table.
2. Extract to an empty directory with a short path. Verify the extracted
   files before first launch. From the recovery folder in PowerShell 7,
   the following commands create a new directory inside it.

```powershell
$dest = Join-Path $PWD 'recovered'
if (Test-Path -LiteralPath $dest) { throw 'Choose an unused path' }
$zip = (Resolve-Path -LiteralPath 'FreeCAD-Plus.zip').Path
[System.IO.Compression.ZipFile]::ExtractToDirectory($zip, $dest, $false)
$expected = Get-Content -LiteralPath 'files.sha256.json' -Raw | ConvertFrom-Json -AsHashtable
if ($expected.Count -ne 29965) { throw 'Incomplete manifest' }
foreach ($name in $expected.Keys) {
    $hash = Get-FileHash -LiteralPath (Join-Path $dest $name) -ErrorAction Stop
    if ($hash.Hash -ne $expected[$name]) { throw "Mismatch in $name" }
}
```

3. Create the empty `logs` directory in the extracted folder. Test
   `app/bin/FreeCAD.exe` with a fresh profile and copies of the fixtures.
   The archived desktop shortcut points to the original installation.
   Keep the current shortcut and preferences intact during this test.
4. For an actual rollback, keep the newer installation available separately.
   Restore the verified app and launcher to the original location only after
   closing all instances. Restore personal settings separately only if needed.
   Verify the launcher target, working directory and shortcut before using it.
   Rollback of the executable cannot convert later-format user documents.

## Frozen CAD inputs

The [baseline folder](baseline/) contains synthetic native files created
with the installed Plus application. Only the machine-specific local paths
in the active-part bookmarks were cleared. External file references are
relative. Keep these inputs together and use copies for future migration tests.

| File | What it exercises |
| --- | --- |
| Pin.cadprt | Constrained sketch, expression-driven pad and linked mesh |
| Gear.cadprt | Four definitions in one file, an unused spacer, nested repeated plates and a fixed joint |
| Frame.cadprt | Two placed instances referring to the same external pin |
| Aircraft.cadprt | Top-level assembly joining Frame and Gear, including the indirect pin dependency |

In a new, empty FreeCAD Plus GUI process with a disposable profile, run the
following from the Python console using the absolute path to
[verify_baseline.py](verify_baseline.py).

```python
import runpy
runpy.run_path(r"<absolute path to verify_baseline.py>")["verify"]()
```

The expected return value is `Phase 1 baseline passed`. The checker pins
the fixture hashes, operates in a temporary directory and closes its own
documents. It checks the joint solver, instance placement and identity,
edits the pin through the top-level assembly, checks pad and mesh lengths
through 10 → 12 → 10 → 12 mm, then tests missing and wrong-identity files.
Those failures describe the current required external component behavior.
There is no collection implementation in this baseline.

## Evidence

- All 29,965 entries (3,589,761,068 bytes) matched the SHA-256 manifest
  in the archive, an unlaunched extraction and the live installation.
  The ZIP is 1,531,041,926 bytes. These checks include the launcher,
  two configuration files and desktop shortcut.
- A separate extraction ran the native fixture checker successfully with
  an isolated profile. The original shortcut was left in place. The
  application regenerated Python bytecode on launch, so compare an
  extraction against the manifest **before** running it.
- [16 focused installed tests](installed-tests.txt) passed in a fresh
  profile with normal shutdown. The initial test runner forced an exit
  after the assertions. The recorded rerun used normal window closure.
  The test-only bytecode added in the installed tree was removed before
  final verification. The recovery drill ran entirely beside the live app.
- No install swap, source rebuild, hosted CI matrix, private-file test or
  full regression pass was performed. These checks establish a starting
  point for the remaining migration phases.
