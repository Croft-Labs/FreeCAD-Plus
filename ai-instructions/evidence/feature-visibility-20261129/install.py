"""Install the checked Python-only payload; preserve owner settings and rollback."""
import hashlib,json,os,shutil
from pathlib import Path
root=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus')
source=Path(__file__).resolve().parents[1]/'FreeCAD-Plus/src/Mod/FreeCADPlus'
out=root/'validation/featurevisibility29'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for run in ('s11','s12'):
    assert json.loads((out/run/'result.json').read_text(encoding='utf-8'))['ok'],run
staged=json.loads((out/'stage-manifest.json').read_text(encoding='utf-8'))
protected=list((root/'profiles/owner-test').glob('*.cfg'))+list((Path.home()/'Desktop').glob('*FreeCAD*.lnk'))
before={str(p):sha(p) for p in protected};manifest={'protected':before,'files':[]};done=[]
try:
    for relative,expected in staged.items():
        relative=Path(relative);target=root/'app'/relative;checked=out/'runtime'/relative
        assert sha(checked)==expected and sha(source/relative.relative_to('Mod/FreeCADPlus'))==expected,str(relative)
        assert target.resolve().is_relative_to((root/'app').resolve())
        backup=out/'rollback'/relative;old=sha(target) if target.exists() else None
        backup.parent.mkdir(parents=True,exist_ok=True)
        if old and not backup.exists():shutil.copy2(target,backup)
        if old!=expected:
            temporary=target.with_suffix(target.suffix+'.visibility-update');shutil.copy2(checked,temporary);os.replace(temporary,target)
            done.append((target,backup,old))
        assert sha(target)==expected
        manifest['files'].append(dict(path=relative.as_posix(),before=old,source=expected,staged=expected,installed=sha(target)))
    assert before=={str(p):sha(p) for p in protected}
except BaseException:
    for target,backup,old in reversed(done):
        if old:shutil.copy2(backup,target)
        else:target.unlink(missing_ok=True)
    raise
(out/'install-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print(json.dumps(dict(installed=len(manifest['files']),hashes_match=True,settings_and_shortcuts_preserved=True)))
