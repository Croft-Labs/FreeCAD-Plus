"""Installed-app check; private input and images stay outside the repository."""
import os, sys, json, subprocess, uuid, time
from pathlib import Path
import xml.etree.ElementTree as ET
base=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus')
out=base/'validation/component-focus-file07'/('run-'+uuid.uuid4().hex[:10])
profile=out/'profile';profile.mkdir(parents=True)
config=ET.parse(Path(__file__).resolve().parents[3]/'src/Gui/PreferencePacks/FreeCAD Light/FreeCAD Light.cfg')
config.write(profile/'user.cfg',encoding='utf-8',xml_declaration=True)
env=dict(os.environ,PLUS_TEST_DIR=str(out),STEP_USERFILE=sys.argv[1],FREECAD_USER_HOME=str(profile),
         FREECAD_USER_DATA=str(profile/'data'),FREECAD_USER_TEMP=str(profile),PYTHONDONTWRITEBYTECODE='1',
         FOCUS_START=next((a.split('=',1)[1] for a in sys.argv if a.startswith('start=')),'0'))
startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
runtime=base/'validation/component-focus07/runtime' if 'staged' in sys.argv else base/'app'
print(out,flush=True)
with (out/'process.txt').open('w') as log:
    result=subprocess.Popen([str(runtime/'bin/FreeCAD.exe'),'-u',str(profile/'user.cfg'),'-s',str(profile/'system.cfg'),
        str(Path(__file__).with_name('check.FCMacro'))],env=env,stdout=log,stderr=log,startupinfo=startup)
    started=time.monotonic();last=started;size=0;reason=None
    while result.poll() is None:
        time.sleep(2)
        progress=out/'progress.txt';current=progress.stat().st_size if progress.exists() else 0
        if current!=size:last=time.monotonic();size=current
        if time.monotonic()-started>600 or time.monotonic()-last>90:
            reason='Validation deadline or inactivity limit';result.kill();result.wait();break
    (out/'process-result.json').write_text(json.dumps(dict(exit_code=result.returncode,seconds=time.monotonic()-started,limit=reason)))
receipt=out/'result.json'
if receipt.exists():
    data=json.loads(receipt.read_text());print(json.dumps({**{k:v for k,v in data.items() if k!='checks'},'checked':len(data.get('checks',[]))},indent=2))
sys.exit(0 if result.returncode==0 and receipt.exists() and json.loads(receipt.read_text())['ok'] else 1)
