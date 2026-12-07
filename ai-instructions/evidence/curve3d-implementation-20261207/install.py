import hashlib,json,shutil
from pathlib import Path
root=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus')
source=Path('C:/Users/dgium/Documents/__Apps/FreeCAD/FreeCAD-Plus/src/Mod/FreeCADPlus')
app=root/'app';package=app/'Mod/FreeCADPlus';backup=root/'rollback/curve3d-20261207'
evidence=source.parents[2]/'ai-instructions/evidence/curve3d-implementation-20261207'
evidence.mkdir(parents=True,exist_ok=True);backup.mkdir(parents=True,exist_ok=True)
files=['InitGui.py','TestCurve3D.py','TestResultNames.py']+['freecad_plus/'+name+'.py' for name in ('curve3d','curve3d_task','result_names','modeling','editing','sketch_task','sketch_placement','construction_panels','toolbar_layout')]
hashfile=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
protected={p:hashfile(p) for p in package.rglob('*.py') if p.relative_to(package).as_posix() not in files}
for p in (app/'bin/FreeCAD.exe',root/'Launch FreeCAD Plus.bat'):protected[p]=hashfile(p)
manifest=[]
for relative in files:
    src=source/relative;dst=package/relative
    if dst.exists():
        old=backup/relative;old.parent.mkdir(parents=True,exist_ok=True)
        if not old.exists():shutil.copy2(dst,old)
    shutil.copy2(src,dst);assert hashfile(src)==hashfile(dst)
    manifest.append(dict(file=str(dst),sha256=hashfile(dst)))
for module in ('Sketcher','PartDesign'):
    src=root/f'build/Mod/{module}/{module}Gui.pyd';dst=app/f'lib/{module}Gui.pyd';old=backup/f'{module}Gui.pyd'
    if not old.exists():shutil.copy2(dst,old)
    shutil.copy2(src,dst);assert hashfile(src)==hashfile(dst)
    manifest.append(dict(file=str(dst),sha256=hashfile(dst)))
assert all(hashfile(p)==digest for p,digest in protected.items())
(evidence/'installation.json').write_text(json.dumps(dict(files=manifest,protected_count=len(protected),protected={str(p):h for p,h in protected.items()},backup=str(backup)),indent=2))
print(f'Installed {len(manifest)} scoped files; {len(protected)} other Python modules/executable/launcher unchanged.')
