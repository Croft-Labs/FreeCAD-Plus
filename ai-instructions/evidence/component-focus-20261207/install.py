import os,sys,shutil,hashlib,json
from pathlib import Path
base=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus')
out=base/'validation/component-focus07';runtime=out/'runtime';app=base/'app'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for run in sys.argv[1:]:assert json.loads((out/run/'result.json').read_text())['ok'],run
assert len(sys.argv)>1,'Passing staged test receipts are required'
manifest=json.loads((out/'stage-manifest.json').read_text())
protected=[p for p in (app/'Mod/FreeCADPlus').rglob('*.py') if p.relative_to(app).as_posix() not in manifest]
protected += [app/'bin'/name for name in ('FreeCAD.exe','FreeCADApp.dll','FreeCADBase.dll','FreeCADGui.pyd')]
protected += list((base/'profiles/owner-test').glob('*.cfg'))+list(base.glob('*.bat'))
before={str(p):sha(p) for p in protected};installed=[]
for rel,expected in manifest.items():
    checked=runtime/rel;target=app/rel
    assert sha(checked)==expected
    assert target.resolve().is_relative_to(app.resolve())
    backup=out/'rollback'/rel;backup.parent.mkdir(parents=True,exist_ok=True)
    assert not backup.exists(),'Do not overwrite a prior rollback'
    old=sha(target);shutil.copy2(target,backup)
    temp=target.with_name(target.name+'.component-focus-update');assert not temp.exists()
    shutil.copy2(checked,temp)
    loaded=out/'loaded'/rel;loaded.parent.mkdir(parents=True,exist_ok=True);assert not loaded.exists()
    os.rename(target,loaded)
    try:os.rename(temp,target)
    except BaseException:
        os.rename(loaded,target);raise
    assert sha(target)==expected
    installed.append(dict(path=rel,before=old,installed=expected))
assert before=={str(p):sha(p) for p in protected}
(out/'installation.json').write_text(json.dumps(dict(files=installed,protected_count=len(before),protected=before),indent=2))
print(json.dumps(dict(installed=len(installed),protected=len(before))))
