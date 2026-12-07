"""Scoped local script delivery after source checks; no native executable rebuild."""
import hashlib, json, os, shutil, subprocess, uuid
from pathlib import Path
repo = Path('C:/Users/dgium/Documents/__Apps/FreeCAD/FreeCAD-Plus')
base = Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus')
here = Path(__file__).parent
latest = json.loads((base/'validation/import-fix-source/latest.json').read_text())
receipt = json.loads((Path(latest['directory'])/'result.json').read_text())
assert receipt['ok'] and receipt['tests'] >= 63, receipt
files = ['Mod/FreeCADPlus/' + name for name in (
    'Init.py', 'InitGui.py', 'TestShapeImport.py', 'freecad_plus/panel.py',
    'freecad_plus/history_operations.py', 'freecad_plus/history_recovery.py',
    'freecad_plus/shape_import.py', 'freecad_plus/shape_import_task.py')]
files.append('Ext/freecad/module_io.py')
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
cmake = base/'tools/cmake-3.31.6-windows-x86_64/bin/cmake.exe'
with (here/'build.log').open('w') as log:
    subprocess.run([str(cmake), '--build', str(base/'build'), '--target', 'FreeCADPlusScripts', '-j', '4'],
                   stdout=log, stderr=log, check=True, timeout=120)
for name in files:
    assert digest(repo/'src'/name) == digest(base/'build'/name), name
sources = {name: base/'build'/name for name in files}
# This packaged Windows runtime imports freecad from site-packages. Keep its
# namespace copy and the conventional Ext copy synchronized.
sources['bin/Lib/site-packages/freecad/module_io.py'] = base/'build/Ext/freecad/module_io.py'
files = list(sources)
protected_paths = set((base/'app/Mod/FreeCADPlus').rglob('*.py'))
protected_paths.update((base/'app/Ext/freecad').glob('*.py'))
protected_paths.update((base/'app/bin/Lib/site-packages/freecad').glob('*.py'))
protected_paths.update([base/'app/bin/FreeCAD.exe', base/'Launch FreeCAD Plus.bat'])
desktop = Path.home()/'Desktop/FreeCAD Plus 2.0.0.lnk'
if desktop.exists(): protected_paths.add(desktop)
targets = {base/'app'/name for name in files}
protected = {str(path): digest(path) for path in protected_paths - targets}
backup = base/'rollback'/('import-fix-20261207-' + uuid.uuid4().hex[:8]); backup.mkdir()
existed = {}
for name in files:
    target = base/'app'/name
    existed[name] = target.exists()
    if target.exists():
        saved = backup/name; saved.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(target, saved)
try:
    for name in files:
        target = base/'app'/name
        temporary = target.with_name(target.name + '.import-update')
        shutil.copy2(sources[name], temporary); os.replace(temporary, target)
    for name in files: assert digest(sources[name]) == digest(base/'app'/name), name
    for name, expected in protected.items(): assert digest(Path(name)) == expected, name
except BaseException:
    for name in files:
        target = base/'app'/name
        if existed[name]: shutil.copy2(backup/name, target)
        elif target.exists(): target.unlink()
    raise
result = dict(files={name:digest(base/'app'/name) for name in files},
              protected_count=len(protected), protected=protected, backup=str(backup))
(here/'installation.json').write_text(json.dumps(result, indent=2)+'\n')
print(f'Installed {len(files)} checked script files; preserved {len(protected)} other files.')
