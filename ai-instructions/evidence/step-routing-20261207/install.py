"""Deliver the reviewed STEP routing scripts only, preserving unrelated runtime files."""
import hashlib,json,os,shutil,subprocess,uuid
from pathlib import Path
repo=Path('C:/Users/dgium/Documents/__Apps/FreeCAD/FreeCAD-Plus')
base=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus');here=Path(__file__).parent
latest=json.loads((base/'validation/step-routing-source/latest.json').read_text())
result=json.loads((Path(latest['directory'])/'result.json').read_text())
assert result['ok'] and result['tests']>=106,result
files={f'Mod/FreeCADPlus/{name}':f'Mod/FreeCADPlus/{name}' for name in
       ('TestShapeImport.py','freecad_plus/shape_import.py','freecad_plus/shape_import_task.py')}
files.update({'Ext/freecad/module_io.py':'Ext/freecad/module_io.py',
              'bin/Lib/site-packages/freecad/module_io.py':'Ext/freecad/module_io.py'})
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
cmake=base/'tools/cmake-3.31.6-windows-x86_64/bin/cmake.exe'
with (here/'script-build.log').open('w') as log:
    subprocess.run([str(cmake),'--build',str(base/'build'),'--target','FreeCADPlusScripts','-j','4'],
                   stdout=log,stderr=log,check=True,timeout=120)
for source in set(files.values()):assert digest(repo/'src'/source)==digest(base/'build'/source),source
targets={base/'app'/name for name in files}
paths=set((base/'app/Mod/FreeCADPlus').rglob('*.py'))|set((base/'app/Ext/freecad').glob('*.py'))|set((base/'app/bin/Lib/site-packages/freecad').glob('*.py'))
paths.update([base/'app/bin/FreeCAD.exe',base/'app/bin/FreeCADApp.dll',base/'app/bin/FreeCADGui.dll',
              base/'app/lib/Part.pyd',base/'app/lib/PartGui.pyd',base/'app/lib/ImportGui.pyd',base/'Launch FreeCAD Plus.bat'])
protected={str(path):digest(path) for path in paths-targets}
backup=base/'rollback'/('step-routing-'+uuid.uuid4().hex[:8]);backup.mkdir()
for name in files:
    saved=backup/name;saved.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(base/'app'/name,saved)
try:
    for name,source in files.items():
        target=base/'app'/name;temporary=target.with_name(target.name+'.step-update')
        shutil.copy2(base/'build'/source,temporary);os.replace(temporary,target)
    assert all(digest(repo/'src'/source)==digest(base/'app'/name) for name,source in files.items())
    assert all(digest(Path(path))==value for path,value in protected.items())
except BaseException:
    for name in files:shutil.copy2(backup/name,base/'app'/name)
    raise
(here/'installation.json').write_text(json.dumps(dict(files={name:dict(source=source,hash=digest(base/'app'/name)) for name,source in files.items()},
    protected_count=len(protected),protected=protected,backup=str(backup)),indent=2))
print(f'Installed {len(files)} script copies; preserved {len(protected)} other runtime files.')
