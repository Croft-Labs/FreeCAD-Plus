import json,os,subprocess,sys,time
from pathlib import Path
import xml.etree.ElementTree as ET
here=Path(__file__).parent
# Historical AGENTS path belongs to a missing Windows user; use the current
# runtime's established external validation root (November 29 delivery harness).
root=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/validation/measurement-selection-20261202')
mode=sys.argv[1] if len(sys.argv)>1 else 'investigate'
root.mkdir(parents=True,exist_ok=True)
index=1
while (root/(mode+'-'+str(index))).exists():index+=1
run=root/(mode+'-'+str(index));run.mkdir()
profile=run/'profile';profile.mkdir();(profile/'data').mkdir()
repo=next(parent for parent in here.resolve().parents if (parent/'src/Mod/FreeCADPlus').is_dir())
config=ET.parse(repo/'src/Gui/PreferencePacks/FreeCAD Light/FreeCAD Light.cfg')
prefs=config.getroot().find(".//FCParamGroup[@Name='Preferences']")
mod=ET.SubElement(prefs,'FCParamGroup',Name='Mod');start=ET.SubElement(mod,'FCParamGroup',Name='Start')
ET.SubElement(start,'FCBool',Name='ShowOnStartup',Value='0')
ET.SubElement(start,'FCBool',Name='FirstStart2024',Value='0')
config.write(profile/'user.cfg',encoding='utf-8',xml_declaration=True)
env=dict(os.environ,FREECAD_USER_HOME=str(profile),FREECAD_USER_DATA=str(profile/'data'),FREECAD_USER_TEMP=str(profile),PLUS_TEST_DIR=str(run),PYTHONDONTWRITEBYTECODE='1',QT_OPENGL='software')
if len(sys.argv)>2:env['PLUS_PREVIEW_WORKTREE']=sys.argv[2]
if len(sys.argv)>3:env['PLUS_PREVIEW_IMAGE']=sys.argv[3]
if mode in ('tests','installed'):
    env['MEASURE_PHASE']='source' if mode=='tests' else 'installed'
startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
print(str(run),flush=True)
with (run/'stdout.txt').open('w') as out,(run/'stderr.txt').open('w') as err:
    macro='tests' if mode=='installed' else mode
    runtime=os.environ.get('MEASURE_RUNTIME','app')
    proc=subprocess.Popen(['C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/'+runtime+'/bin/FreeCAD.exe','-u',str(profile/'user.cfg'),'-s',str(profile/'system.cfg'),str(here/(macro+'.FCMacro'))],env=env,stdout=out,stderr=err,startupinfo=startup)
    start=time.monotonic();last=start;size=0
    while proc.poll() is None:
        current=sum(p.stat().st_size for p in run.glob('*.txt'))
        if current!=size:last=time.monotonic();size=current
        if time.monotonic()-last>90 or time.monotonic()-start>240:
            proc.kill();proc.wait();raise RuntimeError('Bounded native check timed out: '+str(run))
        time.sleep(.5)
result=json.loads((run/'result.json').read_text())
print(json.dumps(result,indent=2))
if not result['ok']:sys.exit(1)
