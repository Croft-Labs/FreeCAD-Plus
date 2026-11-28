"""Install only the checked measurement payload into the existing development app."""
import hashlib,json,subprocess,shutil,time
from pathlib import Path

here=Path(__file__).resolve().parent
repo=next(candidate for parent in here.parents for candidate in (parent,parent/'FreeCAD-Plus') if (candidate/'src/Mod/FreeCADPlus').is_dir())
workspace=repo.parent
runtime=workspace.parent/'_temp builds/FreeCAD-Plus'
evidence=repo/'ai-instructions/evidence/measurement-workflow-20261128'
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
processes=subprocess.check_output(['powershell','-NoProfile','-Command',"@(Get-Process FreeCAD -ErrorAction SilentlyContinue).Count"],text=True).strip()
if processes!='0':raise RuntimeError('Close FreeCAD before installing the tested payload.')
protected=[runtime/'profiles/owner-test/system.cfg',runtime/'profiles/owner-test/user.cfg',Path.home()/'Desktop/FreeCAD Plus 2.0.0.lnk']
before={str(p):digest(p) for p in protected}
changed=subprocess.check_output(['git','diff','--name-only','--','src/Mod/FreeCADPlus'],cwd=repo,text=True).splitlines()
new=subprocess.check_output(['git','ls-files','--others','--exclude-standard','--','src/Mod/FreeCADPlus'],cwd=repo,text=True).splitlines()
files=[]
for name in changed+new:
    if name.endswith('.py'):
        relative=Path(name).relative_to('src')
        source=repo/name;built=runtime/'build'/relative
        if digest(source)!=digest(built):raise RuntimeError('Unstaged runtime source: '+name)
        files.append((relative,relative,source))
files.extend((Path(p),Path(p),None) for p in ('bin/FreeCADBase.dll','bin/FreeCADApp.dll','bin/FreeCADGui.dll'))
files.extend((Path('Mod/Measure')/name,Path('lib')/name,None) for name in ('Measure.pyd','MeasureGui.pyd'))
backup=runtime/'rollback'/('measurement-workflow-'+str(int(time.time())))
manifest={'protected':before,'rollback':str(backup),'files':[]}
for built_relative,relative,source in files:
    built=runtime/'build'/built_relative;target=runtime/'app'/relative
    if not built.is_file():raise RuntimeError('Missing built payload '+str(built))
    record={'path':str(relative),'before':digest(target),'build':digest(built)}
    if target.exists():
        saved=backup/relative;saved.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(target,saved)
    target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(built,target)
    record['installed']=digest(target)
    if source:record['source']=digest(source)
    if record['installed']!=record['build']:raise RuntimeError('Installed checksum mismatch')
    manifest['files'].append(record)
if before!={str(p):digest(p) for p in protected}:raise RuntimeError('Owner profile/shortcut changed unexpectedly')
evidence.mkdir(parents=True,exist_ok=True)
(evidence/'install-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({'installed':len(files),'protected_unchanged':True,'manifest':str(evidence/'install-manifest.json')}))
