"""Archive only this correction's isolated runs and verify the installed payload."""
import hashlib,json,shutil
from pathlib import Path
here=Path(__file__).resolve().parent
repo=next(candidate for parent in here.parents for candidate in (parent,parent/'FreeCAD-Plus') if (candidate/'src/Mod/FreeCADPlus').is_dir())
runtime=repo.parent.parent/'_temp builds/FreeCAD-Plus'
evidence=repo/'ai-instructions/evidence/variable-identity-20261128'
runs={'baseline':'1795903025','targeted':'1795903108','broad-intermediate':'1795903427',
      'validation-crash-1':'1795903548','validation-crash-2':'1795903574','validation-crash-diagnostic':'1795903641',
      'final-targeted':'1795903669','installed':'1795903694'}
for label,stamp in runs.items():
    folder=runtime/'validation/measurement-implementation'/stamp
    for name in ('result.json','tests.txt','stderr.txt','stdout.txt','fault.txt'):
        source=folder/name
        if source.is_file():shutil.copy2(source,evidence/(label+'-'+name))
        if source.is_file() and name=='tests.txt':
            (evidence/(label+'-'+name)).write_text('\n'.join(line.rstrip() for line in source.read_text().splitlines())+'\n')
installed=runtime/'validation/measurement-implementation'/runs['installed']
result=json.loads((installed/'result.json').read_text())
assert result['ok'] and result['tests']==79,result
for name in ('properties-variable-renamed.png','variable-renamed-editor.png'):
    shutil.copy2(installed/name,evidence/name)
for name in ('install.py','record.py','build.cmd','build.log'):
    shutil.copy2(here/name,evidence/name)
for name in ('run_tests.py','tests.FCMacro'):
    source=repo.parent/'measurement-preview'/name
    if not source.exists():source=evidence/name
    if source!=evidence/name:shutil.copy2(source,evidence/name)
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
manifest=json.loads((evidence/'install-manifest.json').read_text())
protected={name:digest(Path(name)) for name in manifest['protected']}
assert protected==manifest['protected'],'Owner settings or shortcut changed'
payload={r['path']:digest(runtime/'app'/r['path']) for r in manifest['files']}
assert all(payload[r['path']]==r['installed'] for r in manifest['files']),'Installed payload changed'
report={'installed_tests':result,'protected_unchanged':True,'verified_files':len(payload),'payload':payload}
(evidence/'post-test-verification.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'ok':True,'tests':result['tests'],'payload_files':len(payload),'protected_unchanged':True}))
