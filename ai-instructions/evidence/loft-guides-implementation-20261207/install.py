import hashlib,json,shutil
from pathlib import Path
root=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus')
source=Path('C:/Users/dgium/Documents/__Apps/FreeCAD/FreeCAD-Plus/src/Mod/FreeCADPlus')
package=root/'app/Mod/FreeCADPlus';backup=root/'rollback/loft-guides-20261207'
evidence=source.parents[2]/'ai-instructions/evidence/loft-guides-implementation-20261207'
evidence.mkdir(parents=True,exist_ok=True);backup.mkdir(parents=True,exist_ok=True)
files=['TestLoftGuides.py']+['freecad_plus/'+name+'.py' for name in ('loft','loft_guides','loft_guide_panel','modeling_panels')]
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
protected={p:digest(p) for p in package.rglob('*.py') if p.relative_to(package).as_posix() not in files}
for p in (root/'app/bin/FreeCAD.exe',root/'Launch FreeCAD Plus.bat'):protected[p]=digest(p)
manifest=[]
for relative in files:
    src=source/relative;dst=package/relative;old=backup/relative
    if dst.exists() and not old.exists():old.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(dst,old)
    shutil.copy2(src,dst);assert digest(src)==digest(dst)
    manifest.append(dict(file=str(dst),sha256=digest(dst)))
assert all(digest(p)==h for p,h in protected.items())
(evidence/'installation.json').write_text(json.dumps(dict(files=manifest,protected_count=len(protected),protected={str(p):h for p,h in protected.items()},backup=str(backup)),indent=2))
print(f'Installed {len(files)} scoped files; {len(protected)} unrelated installed files unchanged.')
