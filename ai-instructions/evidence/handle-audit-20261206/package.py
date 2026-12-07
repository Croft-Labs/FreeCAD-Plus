import json,hashlib,shutil,subprocess
from pathlib import Path
root=Path(__file__).parent;repo=root.parent/'FreeCAD-Plus';dest=repo/'ai-instructions/evidence/handle-audit-20261206';dest.mkdir(parents=True,exist_ok=True)
installed=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/app/Mod/FreeCADPlus/freecad_plus')
modules=['extrude_panel.py','modeling_panels.py','secondary_panels.py','secondary_shape_panels.py','construction_panels.py','sketch_pattern_panel.py','sketch_reference_panels.py','movement_handles.py','task_panel/native_preview.py','task_panel/handles.py','task_panel/modeling.py','task_panel/standalone.py','task_panel/session.py']
checks=[]
for name in modules:
    source=repo/'src/Mod/FreeCADPlus/freecad_plus'/name;target=installed/name
    a=hashlib.sha256(source.read_bytes()).hexdigest();b=hashlib.sha256(target.read_bytes()).hexdigest()
    assert a==b,name
    checks.append(dict(file=name,source_sha256=a,installed_sha256=b))
(dest/'preservation.json').write_text(json.dumps(dict(baseline=subprocess.check_output(['git','rev-parse','HEAD'],cwd=repo,text=True).strip(),installed=str(installed),files=checks),indent=2))
for name in ('audit.py','audit.FCMacro','run.py','package.py'):shutil.copy2(root/name,dest/name)
for group in ('plus','plus-extrude','plus-move','plus-shell','stock-Fillet','stock-Chamfer','stock-Extrude'):
    for file in ('result.json','process.txt','move-tests.txt'):
        path=root/group/file
        if path.exists():shutil.copy2(path,dest/(group+'-'+file))
for group,name in [('plus','Fillet'),('plus','Fillet-circular-rim'),('plus','Chamfer-Two-distances'),('plus','Revolve-reversed'),('plus','Sketch-Linear-Pattern-two-dimensions'),('plus','Sketch-Radial-Pattern-reverse'),('plus-extrude','Extrude-taper-five-degrees')]:
    shutil.copy2(root/group/(name+'.png'),dest/(name+'.png'))
    shutil.copy2(root/group/(name+'-panel.png'),dest/(name+'-panel.png'))
rows={}
for group in ('plus','plus-extrude'):
    for r in json.loads((root/group/'result.json').read_text())['rows']:rows[r['case']]=r
assert not any('error' in r for r in rows.values())
assert all(r.get('valid',True) for r in rows.values())
handles=[h for r in rows.values() for h in r.get('handles',[])]
assert all(h['draft_round_trip'] for h in handles)
assert all(r.get('document_objects_before')==r.get('document_objects_after') for r in rows.values())
for r in rows.values():
    for h in r.get('handles',[]):
        # The default whole-shape polar extent is already at its explicit 360-degree limit.
        expected=0 if r['case']=='Polar pattern' and h['value']==360 else .2/h['scale']
        assert abs(h['callback_deltas'][0]-expected)<.003/abs(h['scale']),r['case']
        assert abs(h['callback_deltas'][1]+.2/h['scale'])<.003/abs(h['scale']),r['case']
summary=dict(scenarios=len(rows),valid_operation_scenarios=sum(r.get('valid',False) for r in rows.values()),native_handle_samples=len(handles),reverse_arrow_cases=[r['case'] for r in rows.values() if any(not h['arrow_increases_dimension'] for h in r.get('handles',[]))],round_trips_pass=True,draft_object_counts_unchanged=True)
(dest/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
