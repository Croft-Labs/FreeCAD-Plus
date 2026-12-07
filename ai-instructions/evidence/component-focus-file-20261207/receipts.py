"""Retain counts/verification only; never publish owner geometry or labels."""
import json,sys,shutil
from pathlib import Path
here=Path(__file__).parent
def read(folder):return json.loads((Path(folder)/'result.json').read_text())
mode=sys.argv[1]
if mode=='staged':
    first,last=map(read,sys.argv[2:4])
    assert not first['ok'] and 'no face pick candidate' in first['error']
    assert last['ok'] and len(first['checks'])==35 and len(last['checks'])==21
    checks=first['checks']+last['checks'];data=last
else:
    data=read(sys.argv[2]);assert data['ok'];checks=data['checks']
assert [c['solid'] for c in checks]==list(range(1,57))
assert all(c['fade']['changed']>10 and c['active']['mean']<.5 and
           c['mouse_pick'] and c['parts'] and c['assembly'] for c in checks)
references=[c['reference75'] for c in checks if c['reference75'] is not None]
assert len(references)==3 and all(r['mean']<2 for r in references)
for key in ('source_unchanged','materials_preserved','visibility_preserved','identities_preserved','undo_preserved','whole_assembly_mouse_pick'):
    assert data[key],key
summary=dict(ok=True,solids=56,fade_checks=56,active_appearance_checks=56,actual_viewport_clicks=56,
    correct_parts_rows=56,correct_assembly_rows=56,face_opacity_reference_checks=3,
    max_mean_face_pixel_error=max(r['mean'] for r in references),
    **{key:data[key] for key in ('source_unchanged','materials_preserved','visibility_preserved','identities_preserved','undo_preserved','whole_assembly_mouse_pick')})
(here/(mode+'-file-result.json')).write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary))
