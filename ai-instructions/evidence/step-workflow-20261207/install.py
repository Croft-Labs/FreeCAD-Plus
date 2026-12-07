"""Scoped script installation after source acceptance; protect unrelated app files."""
import hashlib,json,os,shutil,subprocess,uuid
from pathlib import Path
repo=Path('C:/Users/dgium/Documents/__Apps/FreeCAD/FreeCAD-Plus')
base=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus');here=Path(__file__).parent
latest=json.loads((base/'validation/step-workflow-source/latest.json').read_text())
result=json.loads((Path(latest['directory'])/'result.json').read_text())
assert result['ok'] and result['tests']>=86,result
files=['Mod/FreeCADPlus/'+name for name in ('Init.py','InitGui.py','TestSurfaceGroups.py',
    'freecad_plus/shape_import.py','freecad_plus/shape_import_task.py','freecad_plus/surface_groups.py',
    'freecad_plus/surface_group_task.py','freecad_plus/editing.py','freecad_plus/toolbar_layout.py')]
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
cmake=base/'tools/cmake-3.31.6-windows-x86_64/bin/cmake.exe'
with (here/'script-build.log').open('w') as log:
    subprocess.run([str(cmake),'--build',str(base/'build'),'--target','FreeCADPlusScripts','-j','4'],stdout=log,stderr=log,check=True,timeout=120)
for name in files:assert digest(repo/'src'/name)==digest(base/'build'/name),name
targets={base/'app'/name for name in files}
paths=set((base/'app/Mod/FreeCADPlus').rglob('*.py'))|set((base/'app/Ext/freecad').glob('*.py'))|set((base/'app/bin/Lib/site-packages/freecad').glob('*.py'))
paths.update([base/'app/bin/FreeCAD.exe',base/'app/bin/FreeCADApp.dll',base/'Launch FreeCAD Plus.bat'])
protected={str(path):digest(path) for path in paths-targets}
backup=base/'rollback'/('step-workflow-'+uuid.uuid4().hex[:8]);backup.mkdir();existed={}
for name in files:
    target=base/'app'/name;existed[name]=target.exists()
    if target.exists():
        saved=backup/name;saved.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(target,saved)
try:
    for name in files:
        target=base/'app'/name;temporary=target.with_name(target.name+'.step-update')
        shutil.copy2(base/'build'/name,temporary);os.replace(temporary,target)
    assert all(digest(repo/'src'/name)==digest(base/'app'/name) for name in files)
    assert all(digest(Path(path))==expected for path,expected in protected.items())
except BaseException:
    for name in files:
        if existed[name]:shutil.copy2(backup/name,base/'app'/name)
        else:(base/'app'/name).unlink(missing_ok=True)
    raise
(here/'installation.json').write_text(json.dumps(dict(files={name:digest(base/'app'/name) for name in files},
    protected_count=len(protected),protected=protected,backup=str(backup)),indent=2))
print(f'Installed {len(files)} scripts; preserved {len(protected)} other runtime files.')
