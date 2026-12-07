import os,sys,json,subprocess,uuid
from pathlib import Path
import xml.etree.ElementTree as ET
worktree,output=map(Path,sys.argv[1:3]);here=Path(__file__).parent
base=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus')
out=base/'validation/active-part-preview'/uuid.uuid4().hex[:10];profile=out/'profile';profile.mkdir(parents=True)
config=ET.parse(here.parent/'FreeCAD-Plus/src/Gui/PreferencePacks/FreeCAD Light/FreeCAD Light.cfg')
config.write(profile/'user.cfg',encoding='utf-8',xml_declaration=True)
env=dict(os.environ,FREECAD_USER_HOME=str(profile),FREECAD_USER_DATA=str(profile/'data'),FREECAD_USER_TEMP=str(profile),
    PLUS_PREVIEW_OUT=str(out),PLUS_PREVIEW_WORKTREE=str(worktree),PYTHONDONTWRITEBYTECODE='1')
startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
with (out/'process.txt').open('w') as log:
    result=subprocess.run([str(base/'app/bin/FreeCAD.exe'),'-u',str(profile/'user.cfg'),'-s',str(profile/'system.cfg'),str(here/'scene.FCMacro')],
        env=env,stdout=log,stderr=log,startupinfo=startup,timeout=90)
receipt=json.loads((out/'result.json').read_text());print(json.dumps(receipt))
if result.returncode or not receipt['ok']:raise RuntimeError(str(out))
output.write_bytes((out/'preview.png').read_bytes())
