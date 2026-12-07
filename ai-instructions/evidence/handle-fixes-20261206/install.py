"""Install the audited handle correction only, after source/stage verification."""
import hashlib,json,shutil,subprocess
from pathlib import Path
root=Path(__file__).parent.parent
repo=root/'FreeCAD-Plus';source=repo/'src/Mod/FreeCADPlus'
stage=root/'task-panel-library-validation/stage/Mod/FreeCADPlus'
app=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/app')
target=app/'Mod/FreeCADPlus';backup=root/'handle-fixes-validation/installation-backup'
files=['freecad_plus/'+name+'.py' for name in ('secondary_panels','extrude_panel','shell_task')]
files+=['freecad_plus/task_panel/native_preview.py','freecad_plus/task_panel/handle_geometry.py',
        'TestOperationHandles.py','TestExtrudePanel.py','TestModelingPanels.py']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
preserved={str(p):sha(p) for p in (app/'bin/FreeCAD.exe',app.parent/'Launch FreeCAD Plus.bat',
                                 Path('C:/Users/dgium/Desktop/FreeCAD Plus 2.0.0.lnk'))}
unchanged=[]
for name in ('extrusion','dressup','fillet_continuation','shell','modeling','revolution','helix','sweep','loft',
             'transforms','trim_body','thicken','boolean','planes','sketch_pattern','sketch_pattern_linked',
             'movement','movement_math','movement_handles','modeling_panels','secondary_shape_panels',
             'sketch_pattern_panel','construction_panels','sketch_reference_panels'):
    rel='freecad_plus/'+name+'.py';p=source/rel
    baseline=subprocess.check_output(['git','show','HEAD:src/Mod/FreeCADPlus/'+rel],cwd=repo)
    assert p.read_text(encoding='utf-8').replace('\r\n','\n')==baseline.decode('utf-8').replace('\r\n','\n'),rel
    assert sha(p)==sha(target/rel),rel+' differs from installed baseline'
    unchanged.append(dict(file=rel,source_sha256=sha(p),installed_sha256=sha(target/rel)))
records=[]
for name in files:
    src=source/name;dst=target/name;snapshot=backup/name
    assert sha(src)==sha(stage/name),'Staging mismatch: '+name
    if dst.exists() and not snapshot.exists():
        snapshot.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(dst,snapshot)
    records.append(dict(file=name,source_sha256=sha(src),previous_sha256=sha(snapshot) if snapshot.exists() else None))
for record in records:
    dst=target/record['file'];dst.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(stage/record['file'],dst);record['installed_sha256']=sha(dst)
    assert record['installed_sha256']==record['source_sha256']
for path,value in preserved.items():assert sha(Path(path))==value
manifest=dict(target=str(target),files=records,unchanged=unchanged,preserved=preserved)
(root/'handle-fixes-validation/install-manifest.json').write_text(json.dumps(manifest,indent=2))
print('Verified',len(records),'installed files,',len(unchanged),'unchanged modules and executable/launcher/shortcut.')
