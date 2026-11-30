import json,os,subprocess,sys,time
from pathlib import Path
import xml.etree.ElementTree as ET
phase=sys.argv[1];here=Path(__file__).parent;worktree=Path(phase)
app=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus')
base=app/'validation/versionopen29';base.mkdir(parents=True,exist_ok=True)
index=1
while (base/(phase[0]+str(index))).exists():index+=1
run=base/(phase[0]+str(index));run.mkdir()
(run.parent/('latest-'+phase+'.json')).write_text(json.dumps({'path':str(run)}))
print(str(run),flush=True)
if phase=='installed' and len(sys.argv)>2:
    (base/'installed-test-run.json').write_text(json.dumps({'path':str(run)}))
profile=run/'profile';profile.mkdir(exist_ok=True);(profile/'data').mkdir(exist_ok=True)
config=ET.parse(here.parent/'FreeCAD-Plus/src/Gui/PreferencePacks/FreeCAD Light/FreeCAD Light.cfg')
prefs=config.getroot().find(".//FCParamGroup[@Name='Preferences']")
mod=prefs.find("FCParamGroup[@Name='Mod']")
if mod is None:mod=ET.SubElement(prefs,'FCParamGroup',Name='Mod')
start=mod.find("FCParamGroup[@Name='Start']")
if start is None:start=ET.SubElement(mod,'FCParamGroup',Name='Start')
for key,value in [('ShowOnStartup','1'),('FirstStart2024','0')]:
    node=start.find("FCBool[@Name='"+key+"']")
    if node is None:node=ET.SubElement(start,'FCBool',Name=key)
    node.set('Value',value)
config.write(profile/'user.cfg',encoding='utf-8',xml_declaration=True)
env=dict(os.environ,FREECAD_USER_HOME=str(profile),FREECAD_USER_DATA=str(profile/'data'),FREECAD_USER_TEMP=str(profile),
         PLUS_PREVIEW_OUT=str(run),PLUS_PREVIEW_WORKTREE=str(worktree),PLUS_PREVIEW_IMAGE=str(run/'capture.png'),PYTHONDONTWRITEBYTECODE='1',PLUS_EXACT_RUNTIME='1' if phase=='staged' else '',PLUS_TEST_PHASE=phase,PLUS_TEST_DIR=str(run),PLUS_TEST_NAMES=','.join(sys.argv[2:]))
startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
env['QT_OPENGL']='software'
with (run/'stdout.txt').open('w') as stdout,(run/'stderr.txt').open('w') as stderr:
    proc=subprocess.Popen([str((base/'runtime' if phase=='staged' else base/'baseline' if phase=='baseline' else app/'app')/'bin/FreeCAD.exe'),'-u',str(profile/'user.cfg'),'-s',str(profile/'system.cfg'),str(here/('tests.FCMacro' if len(sys.argv)>2 else 'scene.FCMacro'))],
                          env=env,stdout=stdout,stderr=stderr,startupinfo=startup)
    deadline=time.monotonic()+300;last=time.monotonic();size=0
    while proc.poll() is None:
        current=sum(p.stat().st_size for p in run.glob('*.txt'))
        if current!=size:last=time.monotonic();size=current
        if time.monotonic()-last>120:proc.kill();proc.wait();raise RuntimeError('Versioned open validation inactivity timeout')
        if time.monotonic()>deadline:proc.kill();proc.wait();raise RuntimeError('Versioned open validation timeout')
        time.sleep(.5)
result=json.loads((run/'result.json').read_text());print(json.dumps({key:value for key,value in result.items() if key != "traces"},indent=2))
if not result['ok'] :raise RuntimeError(result.get("error","Validation failed; see tests.txt"))
