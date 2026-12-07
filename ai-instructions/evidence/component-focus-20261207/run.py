import os,sys,json,subprocess,uuid
from pathlib import Path
import xml.etree.ElementTree as ET
base=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus')
work=base/'validation/component-focus07';out=work/('run-'+uuid.uuid4().hex[:10]);profile=out/'profile';profile.mkdir(parents=True)
runtime=base/'app' if 'installed' in sys.argv else work/'runtime'
if 'capture' in sys.argv:
    config=ET.parse(Path(__file__).resolve().parents[3]/'src/Gui/PreferencePacks/FreeCAD Light/FreeCAD Light.cfg')
    config.write(profile/'user.cfg',encoding='utf-8',xml_declaration=True)
names=[s for s in sys.argv[1:] if s not in ('installed','capture')]
env=dict(os.environ,PLUS_TEST_DIR=str(out),FREECAD_USER_HOME=str(profile),FREECAD_USER_DATA=str(profile/'data'),FREECAD_USER_TEMP=str(profile),
    PYTHONDONTWRITEBYTECODE='1',PLUS_TEST_NAMES=','.join(names))
startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
print(out,flush=True)
with (out/'process.txt').open('w') as log:
    process=subprocess.run([str(runtime/'bin/FreeCAD.exe'),'-u',str(profile/'user.cfg'),'-s',str(profile/'system.cfg'),
        str(Path(__file__).with_name('capture.FCMacro' if 'capture' in sys.argv else 'tests.FCMacro'))],env=env,stdout=log,stderr=log,startupinfo=startup,timeout=300)
for name in ('result.json','runner-error.txt'):
    if (out/name).exists():print((out/name).read_text())
if (out/'tests.txt').exists():print((out/'tests.txt').read_text()[-9000:])
sys.exit(0 if process.returncode==0 and (out/'result.json').exists() and json.loads((out/'result.json').read_text())['ok'] else 1)
