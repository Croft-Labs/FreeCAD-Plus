"""Install only the checked GUI library and its new regression test."""
import os,sys,shutil,json,hashlib
from pathlib import Path
base=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus')
work=base/'validation/component-focus-file07';out=work/'delivery';out.mkdir(exist_ok=True)
app=base/'app';runtime=base/'validation/component-focus07/runtime'
repo=Path(__file__).resolve().parents[3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert len(sys.argv)==3,'Require staged GH and regression receipt paths'
for argument in sys.argv[1:]:assert json.loads(Path(argument).read_text())['ok']
files={'bin/FreeCADGui.dll':runtime/'bin/FreeCADGui.dll',
       'Mod/FreeCADPlus/TestComponentFading.py':repo/'src/Mod/FreeCADPlus/TestComponentFading.py'}
protected=[p for p in (app/'Mod/FreeCADPlus').rglob('*.py') if p.relative_to(app).as_posix() not in files]
protected += [app/'bin'/n for n in ('FreeCAD.exe','FreeCADApp.dll','FreeCADBase.dll','FreeCADGui.pyd')]
protected += list((base/'profiles/owner-test').glob('*.cfg'))+list(base.glob('*.bat'))
before={str(p):sha(p) for p in protected};installed=[]
for relative,source in files.items():
    target=app/relative;backup=out/'rollback'/relative;loaded=out/'loaded'/relative
    assert target.resolve().is_relative_to(app.resolve())
    assert not backup.exists() and not loaded.exists()
    backup.parent.mkdir(parents=True,exist_ok=True);loaded.parent.mkdir(parents=True,exist_ok=True)
    prior=sha(target);shutil.copy2(target,backup)
    temp=target.with_name(target.name+'.focus-file-update');assert not temp.exists()
    shutil.copy2(source,temp);os.rename(target,loaded)
    try:os.rename(temp,target)
    except BaseException:os.rename(loaded,target);raise
    assert sha(target)==sha(source)
    installed.append(dict(path=relative,before=prior,installed=sha(target)))
assert before=={str(p):sha(p) for p in protected}
(out/'installation.json').write_text(json.dumps(dict(files=installed,protected_count=len(before),protected=before),indent=2))
print(json.dumps(dict(installed=len(installed),protected=len(before))))
