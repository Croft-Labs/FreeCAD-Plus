import hashlib,json,shutil,subprocess
from pathlib import Path
root=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus')
repo=next(parent for parent in Path(__file__).resolve().parents if (parent/'src/Mod/FreeCADPlus').is_dir())
out=root/'validation/measurement-selection-20261202';backup=out/'rollback'
if subprocess.check_output(['powershell','-NoProfile','-Command','@(Get-Process FreeCAD -ErrorAction SilentlyContinue).Count'],text=True).strip()!='0':raise RuntimeError('Close FreeCAD before installing the native correction.')
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
protected=[root/'profiles/owner-test/user.cfg',root/'profiles/owner-test/system.cfg',root/'Launch FreeCAD Plus.bat',Path('C:/Users/dgium/Desktop/FreeCAD Plus 2.0.0.lnk')]
before={str(p):digest(p) for p in protected}
result={'protected_before':before,'files':[],'rollback':str(backup)}
files=['freecad_plus/measurement_task.py','freecad_plus/measurements.py','freecad_plus/panel.py','freecad_plus/selection_list.py','TestMeasurements.py']
for name in files:
    source=repo/'src/Mod/FreeCADPlus'/name;built=root/'build/Mod/FreeCADPlus'/name
    assert digest(source)==digest(built),'Build/source mismatch: '+name
    result['files'].append({'path':'Mod/FreeCADPlus/'+name,'build_path':'Mod/FreeCADPlus/'+name,'source':digest(source),'build':digest(built)})
result['files'].append({'path':'lib/Part.pyd','build_path':'Mod/Part/Part.pyd','build':digest(root/'build/Mod/Part/Part.pyd')})
for info in result['files']:
    installed=root/'app'/info['path'];target=backup/info['path'];target.parent.mkdir(parents=True,exist_ok=True)
    info['before']=digest(installed)
    if not target.exists():shutil.copy2(installed,target)
for info in result['files']:
    installed=root/'app'/info['path'];shutil.copy2(root/'build'/info['build_path'],installed)
    info['installed']=digest(installed);assert info['installed']==info['build']
result['protected_after']={str(p):digest(p) for p in protected};assert before==result['protected_after']
(out/'install-manifest.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
