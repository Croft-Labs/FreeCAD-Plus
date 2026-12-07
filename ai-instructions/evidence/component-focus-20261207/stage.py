import os,shutil,hashlib,json
from pathlib import Path
repo=Path(__file__).resolve().parents[3]
base=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus')
out=base/'validation/component-focus07';runtime=out/'runtime'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if not runtime.exists():shutil.copytree(base/'app',runtime,copy_function=os.link)
files={'bin/FreeCADGui.dll':base/'build/bin/FreeCADGui.dll'}
for name in ('freecad_plus/panel.py','freecad_plus/isolation.py','TestComponentPanel.py','TestComponentFading.py'):
    files['Mod/FreeCADPlus/'+name]=repo/'src/Mod/FreeCADPlus'/name
manifest={}
for rel,source in files.items():
    target=runtime/rel
    assert target.resolve().is_relative_to(runtime.resolve())
    if target.exists():target.unlink()  # Break the staging hardlink, never write through it.
    shutil.copy2(source,target);manifest[rel]=sha(target)
(out/'stage-manifest.json').write_text(json.dumps(manifest,indent=2))
print(json.dumps(manifest,indent=2))
