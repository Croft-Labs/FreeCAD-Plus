"""Install the verified Assembly guard and scoped Plus payloads with rollback."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

repo = Path(__file__).resolve().parents[3]
build = Path(sys.argv[1]).resolve()
out = build / 'validation/assembly-constraints-20261210'
rollback = build / 'rollback/assembly-constraints-20261210'
module = build / 'app/Mod/FreeCADPlus'
names = ['Init.py', 'freecad_plus/task_selection.py', 'TestAssemblyConstraintTypes.py']
payloads = [(repo / 'src/Mod/FreeCADPlus' / name, module / name) for name in names]
payloads.append((build / 'build/Mod/Assembly/AssemblyApp.pyd', build / 'app/lib/AssemblyApp.pyd'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


for name in names[:2]:
    original = subprocess.check_output(['git', 'show', 'HEAD:src/Mod/FreeCADPlus/' + name], cwd=repo)
    assert (module / name).read_bytes().replace(b'\r\n', b'\n') == original.replace(b'\r\n', b'\n'), name
assert not (module / names[2]).exists()
results = json.loads((out / 'staged-final/matrix.json').read_text())
assert len(results) == 2 and results[0]['ok']
assert not results[1].get('native_fault') and not results[1].get('timeout')
baseline = [json.loads(line) for line in (out / 'baseline-selection/steps.jsonl').read_text().splitlines()]
def failures(events):
    return {event['test']: event['error'].splitlines()[-1] for event in events
            if event['event'] in ('test_error', 'test_failure')}
assert len(failures(baseline)) == 3
assert failures(results[1]['events']) == failures(baseline)
assert all(name.startswith('TestTaskSelection.') for name in failures(baseline))
assert any(e['event'] == 'suite_finished' and e['tests'] == 45 and e['errors'] == 0
           and e['failures'] == 3 for e in results[1]['events'])
real = [json.loads(line) for line in (out / 'staged-real/steps.jsonl').read_text().splitlines()]
assert any(item['event'] == 'fixed_reopened' and item['status'] == 0 for item in real)
assert len([item for item in real if item['event'] == 'real_type_entry_cancel' and item['ok']]) == 13
targets = {destination for source, destination in payloads}
protected = [p for p in module.rglob('*.py') if p not in targets]
protected += [p for p in (build / 'app/lib').glob('*.pyd') if p not in targets]
protected += [build / 'app/bin' / name for name in ('FreeCAD.exe', 'FreeCADApp.dll', 'FreeCADBase.dll', 'FreeCADGui.dll')]
protected += [build / 'Launch FreeCAD Plus.bat', Path.home() / 'Desktop/FreeCAD Plus 2.0.0.lnk']
protected += list((build / 'profiles/owner-test').glob('*.cfg'))
before = {path: digest(path) for path in protected}
originals = json.loads((out / 'private-original-hashes.json').read_text())
assert all(digest(Path(path)) == value for path, value in originals.items())
receipt = {'files': []}
for source, destination in payloads:
    relative = destination.relative_to(build / 'app')
    old = digest(destination) if destination.exists() else None
    if destination.exists():
        saved = rollback / relative
        assert not saved.exists()
        saved.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(destination, saved)
    shutil.copy2(source, destination)
    assert digest(source) == digest(destination)
    receipt['files'].append({'path': relative.as_posix(), 'before': old, 'installed': digest(destination)})
assert all(digest(path) == value for path, value in before.items())
receipt.update(protected_count=len(protected), protected_unchanged=True,
               original_document_count=len(originals), original_documents_unchanged=True)
(out / 'installation.json').write_text(json.dumps(receipt, indent=2))
print(json.dumps(receipt, indent=2))
