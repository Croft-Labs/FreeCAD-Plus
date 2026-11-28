"""Record exact native payload verification without owner document contents."""
import hashlib,json,shutil
from pathlib import Path
here=Path(__file__).resolve().parent;repo=here.parent/'FreeCAD-Plus'
runtime=repo.parent.parent/'_temp builds/FreeCAD-Plus'
evidence=repo/'ai-instructions/evidence/dimension-formulas-20261128'
runs={'staged':('1795897855',15),'installed':('1795897888',66)}
for name,(stamp,count) in runs.items():
    run=runtime/'validation/measurement-implementation'/stamp
    result=json.loads((run/'result.json').read_text())
    if not result['ok'] or result['tests']!=count:raise RuntimeError('Verification failed: '+name)
    for source,target in [('tests.txt',name+'-tests.txt'),('result.json',name+'-result.json')]:shutil.copy2(run/source,evidence/target)
    if name=='installed':
        for source in ('property-editor.png','properties-inline-formula.png','task-inline-formula.png'):shutil.copy2(run/source,evidence/source)
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
manifest=json.loads((evidence/'install-manifest.json').read_text())
for record in manifest['files']:
    if digest(runtime/'app'/record['path'])!=record['installed']:raise RuntimeError('Installed payload changed: '+record['path'])
for path,expected in manifest['protected'].items():
    if digest(Path(path))!=expected:raise RuntimeError('Protected file changed: '+path)
(evidence/'post-test-preservation.json').write_text(json.dumps({'payloads_verified':len(manifest['files']),'owner_settings_unchanged':True,'shortcut_unchanged':True},indent=2)+'\n')
for name in ('build.cmd','install.py','record_delivery.py'):shutil.copy2(here/name,evidence/name)
for name in ('run_tests.py','tests.FCMacro'):shutil.copy2(here.parent/'measurement-preview'/name,evidence/name)
shutil.copy2(here/'final-build.log',evidence/'native-build.txt')
session=runtime.parent/'app-render-companion/sessions/4050ac55c7d0'
for source,target in [('baseline-a0ba7e47.png','preview-before.png'),('candidate-da7b2dd5.png','preview-proposed.png')]:shutil.copy2(session/source,evidence/target)
(evidence/'owner-approval.json').write_text(json.dumps({'instruction':'approved. implement the inline formula editor and variable autocomplete in all dimension fields, including Properties','source':'Owner chat, November 28, 2026','companion_session':'4050ac55c7d0','candidate_fingerprint':'c89e1653a61c44a19a71300a2532003a95b1bec41d8c56199d452a5a7cfcb802','tool_approval_state_modified':False},indent=2)+'\n')
notes=here/'review-notes.md';content=notes.read_text(encoding='utf-8');start=content.index('Status:');end=content.index('\nCompanion',start)
content=content[:start]+'Status: owner approved all placements, explicitly including Properties.\nImplemented and installed; final native evidence is in\nFreeCAD-Plus/ai-instructions/evidence/dimension-formulas-20261128.\nUnrelated fixture commits and untracked project.previewfirst.json are preserved.\n'+content[end:]
content=content.replace('No production commit/push is due for this unapproved prototype.','Production implementation is now approved; see the separate delivery evidence.')
notes.write_text(content,encoding='utf-8')
print(json.dumps({'staged':15,'installed':66,'verified_payloads':len(manifest['files']),'evidence':str(evidence)}))
