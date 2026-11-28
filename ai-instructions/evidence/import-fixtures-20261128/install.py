import hashlib,json,os,shutil,subprocess
from pathlib import Path
repo=Path(__file__).parents[1]/'FreeCAD-Plus'
root=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus')
out=root/'validation/import-fixtures28'
run=out/'s1'  # Focused repair acceptance: all three originally failing imports pass.
assert json.loads((run/'result.json').read_text())['ok']
files=['TestExtrudeWorkflow.py','TestRevolveWorkflow.py','TestLoftWorkflow.py']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
protected=list((root/'profiles/owner-test').glob('*.cfg'))+list((Path.home()/'Desktop').glob('*FreeCAD*.lnk'))
before={str(p):sha(p) for p in protected}
for name in files:
    baseline=subprocess.check_output(['git','show','HEAD:src/Mod/FreeCADPlus/'+name],cwd=repo)
    for layer in ('build','app'):
        assert (root/layer/'Mod/FreeCADPlus'/name).read_bytes().replace(b'\r\n',b'\n')==baseline.replace(b'\r\n',b'\n'),name
manifest={'protected':before,'files':[]};done=[]
try:
    for name in files:
        src=repo/'src/Mod/FreeCADPlus'/name;entry={'name':name,'source':sha(src)}
        for layer in ('build','app'):
            dst=root/layer/'Mod/FreeCADPlus'/name;backup=out/'rollback'/layer/name
            backup.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(dst,backup)
            temp=dst.with_suffix('.fixture.tmp');shutil.copy2(src,temp);os.replace(temp,dst);done.append((dst,backup))
            entry[layer]=sha(dst);assert entry[layer]==entry['source']
        manifest['files'].append(entry)
    assert before=={str(p):sha(p) for p in protected}
except BaseException:
    for dst,backup in reversed(done):shutil.copy2(backup,dst)
    raise
(out/'install-manifest.json').write_text(json.dumps(manifest,indent=2))
print(json.dumps({'test_modules_updated':3,'native_app_unchanged':True,'hashes_match':True,'settings_shortcuts_preserved':True}))
