"""Install only the checked approved native variable-name display payload, retaining originals and rollback."""
import hashlib,json,os,shutil
from pathlib import Path
root=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus')
source=Path(__file__).resolve().parents[1]/'FreeCAD-Plus/src/Mod/FreeCADPlus'
out=root/'validation/variablesurfaces29'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for run in ('s7',):assert json.loads((out/run/'result.json').read_text())['ok'],run
regression=json.loads((out/'s6/result.json').read_text())
baseline=json.loads((out/'i2/result.json').read_text())
assert (regression['tests'],regression['failures'],regression['errors'])==(78,0,1)
assert (baseline['tests'],baseline['failures'],baseline['errors'])==(70,0,1)
for name in ('s6','i2'):
    log=(out/name/'tests.txt').read_text(encoding='utf-8')
    assert 'ValueError: The dimension document is no longer available.' in log
    assert 'ERROR: test_compact_arithmetic_and_fx_are_one_persisted_expression' in log
    assert 'FAIL:' not in log
staged=json.loads((out/'stage-manifest.json').read_text())
protected=list((root/'profiles/owner-test').glob('*.cfg'))+list((Path.home()/'Desktop').glob('*FreeCAD*.lnk'))
before={str(p):sha(p) for p in protected};manifest={'protected':before,'files':[]};done=[]
try:
    for relative,expected in staged.items():
        relative=Path(relative);target=root/'app'/relative;checked=out/'runtime'/relative
        built=root/'build/Mod/Sketcher'/relative.name if relative.name in ('Sketcher.pyd','SketcherGui.pyd') else root/'build'/relative
        assert sha(checked)==expected and sha(built)==expected,str(relative)
        if relative.suffix=='.py':assert sha(source/relative.relative_to('Mod/FreeCADPlus'))==expected,str(relative)
        assert target.resolve().is_relative_to((root/'app').resolve())
        backup=out/'rollback'/relative;old=sha(target) if target.exists() else None
        backup.parent.mkdir(parents=True,exist_ok=True)
        if old and not backup.exists():shutil.copy2(target,backup)
        if old!=expected:
            temporary=target.with_name(target.name+'.variable-display-update');shutil.copy2(checked,temporary)
            loaded=out/'loaded'/relative;loaded.parent.mkdir(parents=True,exist_ok=True)
            revision=1
            while loaded.exists():
                loaded=(out/'loaded'/relative).with_name(relative.name+'.'+str(revision));revision+=1
            if target.exists():
                assert not loaded.exists(),str(loaded)
                os.rename(target,loaded)
            try:os.rename(temporary,target)
            except BaseException:
                if old:os.rename(loaded,target)
                raise
            done.append((target,backup,old))
        assert sha(target)==expected
        manifest['files'].append(dict(path=relative.as_posix(),before=old,build=sha(built),staged=expected,installed=sha(target)))
    assert before=={str(p):sha(p) for p in protected}
except BaseException:
    for target,backup,old in reversed(done):
        if old:shutil.copy2(backup,target)
        else:target.unlink(missing_ok=True)
    raise
(out/'install-manifest.json').write_text(json.dumps(manifest,indent=2))
print(json.dumps(dict(installed=len(manifest['files']),hashes_match=True,settings_and_shortcuts_preserved=True)))
