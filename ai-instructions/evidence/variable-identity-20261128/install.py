"""Install the checked immutable variable rename correction into the existing development app."""
import hashlib,json,shutil,subprocess,time
from pathlib import Path

here=Path(__file__).resolve().parent
repo=next(candidate for parent in here.parents for candidate in (parent,parent/'FreeCAD-Plus') if (candidate/'src/Mod/FreeCADPlus').is_dir())
runtime=repo.parent.parent/'_temp builds/FreeCAD-Plus'
evidence=repo/'ai-instructions/evidence/variable-identity-20261128'
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
processes=subprocess.check_output(['powershell','-NoProfile','-Command',"@(Get-Process FreeCAD -ErrorAction SilentlyContinue).Count"],text=True).strip()
if processes!='0':raise RuntimeError('Close FreeCAD before replacing the checked payload.')
protected=[runtime/'profiles/owner-test/system.cfg',runtime/'profiles/owner-test/user.cfg',Path.home()/'Desktop/FreeCAD Plus 2.0.0.lnk']
before={str(p):digest(p) for p in protected}
changed=subprocess.check_output(['git','diff','HEAD','--name-only','--','src/Mod/FreeCADPlus'],cwd=repo,text=True).splitlines()
new=subprocess.check_output(['git','ls-files','--others','--exclude-standard','--','src/Mod/FreeCADPlus'],cwd=repo,text=True).splitlines()
files=[]
for name in dict.fromkeys(changed+new):
    if not name.endswith('.py'):continue
    relative=Path(name).relative_to('src');source=repo/name;built=runtime/'build'/relative
    if digest(source)!=digest(built):raise RuntimeError('Runtime source differs: '+name)
    files.append((relative,relative,source))
files.extend((Path(p),Path(p),None) for p in ('bin/FreeCADBase.dll','bin/FreeCADApp.dll','bin/FreeCADGui.dll'))
files.append((Path('Mod/Sketcher/SketcherGui.pyd'),Path('lib/SketcherGui.pyd'),None))
style=Path('data/Gui/Stylesheets/FreeCAD.qss')
if digest(repo/'src/Gui/Stylesheets/FreeCAD.qss')!=digest(runtime/'build'/style):raise RuntimeError('Stylesheet staging differs')
files.append((style,style,repo/'src/Gui/Stylesheets/FreeCAD.qss'))
for built_relative,relative,source in files:
    if not (runtime/'build'/built_relative).is_file():raise RuntimeError('Missing payload '+str(built_relative))
backup=runtime/'rollback'/('variable-identity-'+str(int(time.time())))
manifest={'protected':before,'rollback':str(backup),'files':[]}
for built_relative,relative,source in files:
    target=runtime/'app'/relative;saved=backup/relative
    if target.exists():saved.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(target,saved)
try:
    for built_relative,relative,source in files:
        built=runtime/'build'/built_relative;target=runtime/'app'/relative
        record={'path':str(relative),'before':digest(target),'build':digest(built)}
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(built,target)
        record['installed']=digest(target)
        if source:record['source']=digest(source)
        if record['installed']!=record['build']:raise RuntimeError('Installation checksum mismatch')
        manifest['files'].append(record)
    if before!={str(p):digest(p) for p in protected}:raise RuntimeError('Owner settings or shortcut unexpectedly changed')
except Exception:
    for built_relative,relative,source in files:
        target=runtime/'app'/relative;saved=backup/relative
        if saved.exists():shutil.copy2(saved,target)
        elif target.exists():target.unlink()
    raise
evidence.mkdir(parents=True,exist_ok=True)
(evidence/'install-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({'installed':len(files),'protected_unchanged':True,'manifest':str(evidence/'install-manifest.json')}))
