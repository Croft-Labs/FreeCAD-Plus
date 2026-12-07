import ast,hashlib,json,subprocess
from pathlib import Path
root=Path(__file__).parent;repo=root.parent/'FreeCAD-Plus';source=repo/'src/Mod/FreeCADPlus';installed=root.parent.parent/'_temp builds/FreeCAD-Plus/app/Mod/FreeCADPlus'
names=['planes','sketch_placement','projections','intersections','sketch_pattern','sketch_pattern_edit','sketch_pattern_linked','sketch_pattern_legacy','quantity_fields','quantity_links','dimension_formula','task_selection','feature_visibility','sketch_visibility','document','editing','extrusion','revolution','sweep','loft','helix','dressup','fillet_continuation','thicken','boolean','transforms','trim_body','modeling_panels','secondary_panels','secondary_shape_panels','extrude_panel','extrude_task','revolve_task','loft_task','sweep_task','helix_task','dressup_task','boolean_task','thicken_task','transform_task','trim_task']
receipt={'baseline':subprocess.check_output(['git','rev-parse','HEAD'],cwd=repo,text=True).strip(),'files':[]}
def digest(data):return hashlib.sha256(data.replace(b'\r\n',b'\n')).hexdigest()
for name in names:
    relative='freecad_plus/'+name+'.py'
    head=subprocess.check_output(['git','show','HEAD:src/Mod/FreeCADPlus/'+relative],cwd=repo)
    original=digest(head);current=digest((source/relative).read_bytes());runtime=digest((installed/relative).read_bytes())
    assert original==current==runtime,relative
    receipt['files'].append({'file':relative,'sha256_normalized':original})
for file in (source/'freecad_plus').glob('*.py'):ast.parse(file.read_text(encoding='utf-8-sig'),str(file))
for file in (source/'freecad_plus/task_panel').glob('*.py'):ast.parse(file.read_text(encoding='utf-8-sig'),str(file))
evidence=repo/'ai-instructions/evidence/construction-panels-20261206';evidence.mkdir(parents=True,exist_ok=True)
(evidence/'preservation.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print('Verified unchanged calculation/support/unselected-workflow files:',len(names))
