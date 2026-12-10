"""Install only this task's Python payloads, retaining rollback and hash evidence."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

repo = Path(__file__).resolve().parents[3]
build = Path(sys.argv[1]).resolve()
source = repo / 'src/Mod/FreeCADPlus'
target = build / 'app/Mod/FreeCADPlus'
out = build / 'validation/backup-cleanup-20261210'
rollback = build / 'rollback/backup-cleanup-20261210'
assert target.is_dir()
files = ['Init.py', 'InitGui.py', 'freecad_plus/backup_cleanup.py', 'TestBackupCleanup.py']


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


for name in ['Init.py', 'InitGui.py']:
    baseline = subprocess.check_output(['git', 'show', 'HEAD:src/Mod/FreeCADPlus/' + name], cwd=repo)
    assert (target / name).read_bytes().replace(b'\r\n', b'\n') == baseline.replace(b'\r\n', b'\n'), name
for name in files[2:]:
    assert not (target / name).exists(), name
protected = [p for p in target.rglob('*.py') if p.relative_to(target).as_posix() not in files]
protected += [build / 'app/bin' / name for name in ['FreeCAD.exe', 'FreeCADApp.dll', 'FreeCADGui.dll']]
protected += [build / 'Launch FreeCAD Plus.bat', Path.home() / 'Desktop/FreeCAD Plus 2.0.0.lnk']
protected += list((build / 'profiles/owner-test').glob('*.cfg'))
before = {p: digest(p) for p in protected}
receipt = {'files': []}
for name in files:
    destination = target / name
    old = digest(destination) if destination.exists() else None
    if destination.exists():
        saved = rollback / name
        assert not saved.exists(), saved
        saved.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(destination, saved)
    shutil.copy2(source / name, destination)
    assert digest(source / name) == digest(destination)
    receipt['files'].append({'path': name, 'before': old, 'installed': digest(destination)})
assert all(digest(p) == value for p, value in before.items())
receipt.update(protected_count=len(protected), protected_unchanged=True)
(out / 'installation.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
print(json.dumps(receipt, indent=2))
