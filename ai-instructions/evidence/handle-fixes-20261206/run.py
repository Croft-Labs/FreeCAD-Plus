import os,sys,json,subprocess
from pathlib import Path
root=Path(__file__).parent
out=root/os.environ.get('CONSTRUCTION_RUN','baseline');profile=out/'profile';profile.mkdir(parents=True,exist_ok=True)
env=dict(os.environ,FREECAD_USER_HOME=str(profile),FREECAD_USER_DATA=str(profile/'data'),FREECAD_USER_TEMP=str(profile),CONSTRUCTION_OUT=str(out),PYTHONDONTWRITEBYTECODE='1',PLUS_TEST_DIR=str(out))
startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
with (out/'process.txt').open('w',encoding='utf-8') as log:
    p=subprocess.run(['C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/app/bin/FreeCAD.exe','-u',str(profile/'user.cfg'),'-s',str(profile/'system.cfg'),str(root/'run.FCMacro')],env=env,stdout=log,stderr=log,startupinfo=startup,timeout=1200)
print('Process exit',p.returncode)
r=json.loads((out/'result.json').read_text(encoding='utf-8'));print(json.dumps(r,indent=2))
sys.exit(0 if p.returncode==0 and r['ok'] else 1)
