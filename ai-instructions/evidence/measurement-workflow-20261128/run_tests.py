import json,os,subprocess,sys,time
from pathlib import Path
import xml.etree.ElementTree as ET
here=Path(__file__).resolve().parent
repo=next(candidate for parent in here.parents for candidate in (parent,parent/'FreeCAD-Plus') if (candidate/'src/Mod/FreeCADPlus').is_dir())
root=repo.parent.parent/'_temp builds/FreeCAD-Plus'
run=root/'validation/measurement-implementation'/str(int(time.time()));run.mkdir(parents=True)
print(str(run),flush=True)
config=ET.parse(repo/'src/Gui/PreferencePacks/FreeCAD Light/FreeCAD Light.cfg')
prefs=config.getroot().find(".//FCParamGroup[@Name='Preferences']")
mod=ET.SubElement(prefs,'FCParamGroup',Name='Mod');start=ET.SubElement(mod,'FCParamGroup',Name='Start')
ET.SubElement(start,'FCBool',Name='ShowOnStartup',Value='0');ET.SubElement(start,'FCBool',Name='FirstStart2024',Value='0')
config.write(run/'user.cfg',encoding='utf-8',xml_declaration=True)
env=dict(os.environ,FREECAD_USER_HOME=str(run),FREECAD_USER_DATA=str(run),FREECAD_USER_TEMP=str(run),PYTHONDONTWRITEBYTECODE='1',PLUS_TEST_DIR=str(run),PLUS_TEST_NAMES=','.join(sys.argv[1:]),PLUS_SOURCE=str(repo/'src/Mod/FreeCADPlus'))
startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
with (run/'stdout.txt').open('w') as out,(run/'stderr.txt').open('w') as err:
    proc=subprocess.Popen([str(root/os.environ.get('PLUS_RUNTIME','build')/'bin/FreeCAD.exe'),'-u',str(run/'user.cfg'),'-s',str(run/'system.cfg'),str(here/'tests.FCMacro')],env=env,stdout=out,stderr=err,startupinfo=startup)
    deadline=time.monotonic()+600
    while proc.poll() is None:
        if time.monotonic()>deadline:proc.kill();proc.wait();raise RuntimeError('Measurement test deadline exceeded')
        time.sleep(.5)
result=json.loads((run/'result.json').read_text());print(json.dumps(result,indent=2))
if not result['ok']:print((run/'tests.txt').read_text());sys.exit(1)
