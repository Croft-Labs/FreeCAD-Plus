import os, shutil, hashlib, json
from pathlib import Path
root=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus')
source=Path(__file__).resolve().parents[1]/'FreeCAD-Plus'
out=root/'validation/featurevisibility29'; runtime=out/'runtime'
def link_missing(src,dst):
    if not Path(dst).exists(): os.link(src,dst)
    return dst
shutil.copytree(root/'app',runtime,copy_function=link_missing,dirs_exist_ok=True,
    ignore=shutil.ignore_patterns('__pycache__','*.pdb','*.obj','*.pre-*','*.before-*','*.mapped-before-*'))
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
scripts=['feature_visibility.py','result_names.py','operation_task.py','document.py','editing.py','modeling.py','panel.py','part_copy.py','task_visibility.py','extrude_task.py','shell_task.py','plane_task.py','sketch_task.py','clone_task.py','trim_task.py','transform_task.py','mesh_task.py','measurement_task.py','reference_image_task.py']
manifest={}
for name in ['freecad_plus/'+s for s in scripts]+['TestFeatureVisibility.py','TestShellWorkflow.py','TestExtrudeVisibility.py','TestDesignInteractions.py']:
    src=source/'src/Mod/FreeCADPlus'/name; rel=Path('Mod/FreeCADPlus')/name; dst=runtime/rel
    temporary=dst.with_suffix(dst.suffix+'.new'); shutil.copy2(src,temporary); os.replace(temporary,dst)
    manifest[rel.as_posix()]=digest(dst)
(out/'stage-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print(json.dumps(manifest,indent=2))
