"""Install only the checked construction/sketch adapters; retain rollback copies."""
import hashlib,json,shutil
from pathlib import Path
root=Path(__file__).parent.parent
source=root/'FreeCAD-Plus/src/Mod/FreeCADPlus'
stage=root/'task-panel-library-validation/stage/Mod/FreeCADPlus'
app=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/app')
target=app/'Mod/FreeCADPlus';backup=root/'construction-panel-validation/installation-backup'
files=['freecad_plus/'+name+'.py' for name in ('plane_task','sketch_task','projection_task','intersection_task','sketch_pattern_task','construction_panels','sketch_reference_panels','sketch_pattern_panel')]
files+=['freecad_plus/task_panel/session.py','TestConstructionPanels.py']
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
manifest_path=root/'construction-panel-validation/install-manifest.json'
previous=json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
old={r['file']:r for r in previous.get('files',[])}
preserved=previous.get('preserved', {str(p):sha(p) for p in (app/'bin/FreeCAD.exe',app.parent/'Launch FreeCAD Plus.bat',Path('C:/Users/dgium/Desktop/FreeCAD Plus 2.0.0.lnk'))})
records=[]
for name in files:
    src=source/name;dst=target/name;snapshot=backup/name
    assert sha(src)==sha(stage/name),'Staging mismatch: '+name
    if name not in old and dst.exists() and not snapshot.exists():
        snapshot.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(dst,snapshot)
    original=old[name]['previous_sha256'] if name in old else sha(snapshot) if snapshot.exists() else None
    records.append(dict(file=name,source_sha256=sha(src),previous_sha256=original))
for record in records:
    dst=target/record['file'];dst.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(stage/record['file'],dst);record['installed_sha256']=sha(dst)
    assert record['source_sha256']==record['installed_sha256']
for path,value in preserved.items():assert sha(Path(path))==value,path
manifest_path.write_text(json.dumps(dict(target=str(target),files=records,preserved=preserved),indent=2))
print('Installed and verified',len(records),'files; executable and existing shortcut unchanged.')
