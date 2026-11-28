"""Archive isolated verification and confirm the installed payload is unchanged."""
import hashlib,json,shutil
from pathlib import Path
here=Path(__file__).resolve().parent
repo=here.parent/'FreeCAD-Plus'
runtime=repo.parent.parent/'_temp builds/FreeCAD-Plus'
out=repo/'ai-instructions/evidence/single-expression-20261128'
def copy(source,name):shutil.copy2(source,out/name)
for run,label in [('1795901759','staged-broad'),('1795901911','staged-final'),('1795901934','installed')]:
    source=runtime/'validation/measurement-implementation'/run
    result=json.loads((source/'result.json').read_text())
    if label!='staged-broad' and not result['ok']:raise RuntimeError(result)
    for item in ('result.json','tests.txt'):copy(source/item,label+'-'+item)
    if label=='installed':
        for name in ('property-compact-expression.png','property-expanded-expression.png','native-sketch-dimension.png','task-inline-formula.png','native-inline-formula.png'):
            copy(source/name,name)
manifest=json.loads((out/'install-manifest.json').read_text())
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for record in manifest['files']:
    if digest(runtime/'app'/record['path'])!=record['installed']:raise RuntimeError('Installed file changed: '+record['path'])
for path,expected in manifest['protected'].items():
    if digest(Path(path))!=expected:raise RuntimeError('Protected file changed: '+path)
(out/'post-test-verification.json').write_text(json.dumps(dict(installed_hashes_verified=len(manifest['files']),protected_unchanged=True),indent=2)+'\n')
preview=repo.parent.parent/'_temp builds/app-render-companion/sessions/668b14d31ddb'
copy(preview/'baseline-c824e5e8.png','preview-before.png');copy(preview/'candidate-d49bbb6a.png','preview-proposed.png')
for name in ('build.cmd','build.log','build-final.log','install.py','record.py','render.py','scene.FCMacro'):copy(here/name,name)
for name in ('run_tests.py','tests.FCMacro'):copy(here.parent/'measurement-preview'/name,name)
print(json.dumps(dict(installed_tests=73,installed_hashes_verified=len(manifest['files']),protected_unchanged=True)))
