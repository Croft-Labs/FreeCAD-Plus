"""Deliver only checked Python payloads; retain rollback and preservation hashes."""
import hashlib, json, shutil, subprocess, sys
from pathlib import Path
repo = Path(__file__).resolve().parents[3]
build = Path(sys.argv[1]).resolve()
out = build/'validation/fixed-parent-20261210'
module = build/'app/Mod/FreeCADPlus'
rollback = build/'rollback/fixed-parent-20261210'
names = ['Init.py', 'InitGui.py', 'freecad_plus/constraints.py', 'freecad_plus/panel.py',
         'freecad_plus/toolbars.py', 'freecad_plus/fixed_parent.py',
         'freecad_plus/fixed_parent_feature.py', 'TestFixedToParent.py']
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
for name in names[:5]:
    old = subprocess.check_output(['git', 'show', 'HEAD:src/Mod/FreeCADPlus/'+name], cwd=repo)
    assert (module/name).read_bytes().replace(b'\r\n', b'\n') == old.replace(b'\r\n', b'\n'), name
for name in names[5:]: assert not (module/name).exists(), name
for folder, count in (('source-final', 12), ('source-regressions', 51)):
    result = json.loads((out/folder/'result.json').read_text())
    assert result['ok'] and result['tests'] == count, result
protected = [p for p in module.rglob('*.py') if p.relative_to(module).as_posix() not in names]
protected += list((build/'app/lib').glob('*.pyd'))
protected += [build/'app/bin'/name for name in ('FreeCAD.exe', 'FreeCADApp.dll', 'FreeCADBase.dll', 'FreeCADGui.dll')]
protected += [build/'Launch FreeCAD Plus.bat', Path.home()/'Desktop/FreeCAD Plus 2.0.0.lnk']
protected += list((build/'profiles/owner-test').glob('*.cfg'))
before = {p: digest(p) for p in protected}
receipt = {'files': []}
for name in names:
    target, source = module/name, repo/'src/Mod/FreeCADPlus'/name
    old = digest(target) if target.exists() else None
    if target.exists():
        saved = rollback/name
        assert not saved.exists()
        saved.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(target, saved)
    shutil.copy2(source, target)
    assert digest(source) == digest(target)
    receipt['files'].append({'path': name, 'before': old, 'installed': digest(target)})
assert all(digest(path) == value for path,value in before.items())
receipt.update(protected_count=len(protected), protected_unchanged=True, native_build_needed=False)
(out/'installation.json').write_text(json.dumps(receipt, indent=2))
print(json.dumps(receipt, indent=2))
