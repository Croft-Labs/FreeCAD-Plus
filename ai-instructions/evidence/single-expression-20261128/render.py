import json,os,subprocess,sys,time
from pathlib import Path
import xml.etree.ElementTree as ET
worktree,output=map(Path,sys.argv[1:3]);here=Path(__file__).parent
runtime=here.parent.parent/'_temp builds/FreeCAD-Plus'
run=runtime/'validation/dimension-formula-preview'/worktree.name;run.mkdir(parents=True,exist_ok=True)
config=ET.parse(here.parent/'FreeCAD-Plus/src/Gui/PreferencePacks/FreeCAD Light/FreeCAD Light.cfg')
prefs=config.getroot().find(".//FCParamGroup[@Name='Preferences']")
mod=ET.SubElement(prefs,'FCParamGroup',Name='Mod');start=ET.SubElement(mod,'FCParamGroup',Name='Start')
ET.SubElement(start,'FCBool',Name='ShowOnStartup',Value='0');ET.SubElement(start,'FCBool',Name='FirstStart2024',Value='0')
config.write(run/'user.cfg',encoding='utf-8',xml_declaration=True)
env=dict(os.environ,FREECAD_USER_HOME=str(run),FREECAD_USER_DATA=str(run),FREECAD_USER_TEMP=str(run),PYTHONDONTWRITEBYTECODE='1',PLUS_PREVIEW_OUT=str(run),PLUS_PREVIEW_WORKTREE=str(worktree),PLUS_PREVIEW_IMAGE=str(output))
startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
with (run/'stdout.txt').open('w') as out,(run/'stderr.txt').open('w') as err:
    proc=subprocess.Popen([str(runtime/'app/bin/FreeCAD.exe'),'-u',str(run/'user.cfg'),'-s',str(run/'system.cfg'),str(here/'scene.FCMacro')],env=env,stdout=out,stderr=err,startupinfo=startup)
    deadline=time.monotonic()+120
    while proc.poll() is None:
        if time.monotonic()>deadline:proc.kill();proc.wait();raise RuntimeError('Preview exceeded its deadline')
        time.sleep(.3)
result=json.loads((run/'result.json').read_text());print(json.dumps(result,indent=2))
if not result['ok'] or not output.exists():raise RuntimeError(result)
