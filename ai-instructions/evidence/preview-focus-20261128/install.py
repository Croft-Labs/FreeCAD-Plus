import hashlib,json,os,shutil,subprocess
from pathlib import Path
repo=Path(__file__).parents[1]/'FreeCAD-Plus'
root=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus')
out=root/'validation/preview-focus28'
run=Path(json.loads((out/'latest-stage.json').read_text())['path'])
assert json.loads((run/'result.json').read_text())['ok']
assert json.loads((out/'build-result.json').read_text())['exit_code']==0
names=['TestExtrudeWorkflow.py','TestTaskEntryWorkflows.py','freecad_plus/dimension_actions.py']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
entries=[('bin/FreeCADGui.dll',None)]
for name in names:
    rel='Mod/FreeCADPlus/'+name;src=repo/'src'/rel
    assert sha(src)==sha(root/'build'/rel),name
    old=subprocess.check_output(['git','show','HEAD:src/'+rel],cwd=repo)
    assert (root/'app'/rel).read_bytes().replace(b'\r\n',b'\n')==old.replace(b'\r\n',b'\n'),'Installed module changed: '+name
    entries.append((rel,sha(src)))
protected=list((root/'profiles/owner-test').glob('*.cfg'))+list((Path.home()/'Desktop').glob('*FreeCAD*.lnk'))
before={str(p):sha(p) for p in protected}
manifest={'protected':before,'native_source':sha(repo/'src/Gui/TaskView/TaskView.cpp'),'files':[]};done=[]
try:
    for rel,source in entries:
        src=root/'build'/rel;dst=root/'app'/rel;backup=out/'rollback'/rel
        entry={'path':rel,'before':sha(dst),'build':sha(src),'source':source}
        backup.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(dst,backup)
        temp=dst.with_name(dst.name+'.focus.tmp');shutil.copy2(src,temp);os.replace(temp,dst);done.append((dst,backup))
        entry['installed']=sha(dst);assert entry['installed']==entry['build'];manifest['files'].append(entry)
    assert before=={str(p):sha(p) for p in protected}
except BaseException:
    for dst,backup in reversed(done):shutil.copy2(backup,dst)
    raise
(out/'install-manifest.json').write_text(json.dumps(manifest,indent=2))
print(json.dumps({'installed_files':len(entries),'hashes_match':True,'settings_shortcuts_preserved':True}))
