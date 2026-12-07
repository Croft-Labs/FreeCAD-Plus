import os,sys,subprocess,json
from pathlib import Path
root=Path(__file__).parent;profile=root/'capture-profile';profile.mkdir(exist_ok=True)
env=dict(os.environ,HANDLE_FIXES_ROOT=str(root),PLUS_TEST_DIR=str(profile),FREECAD_USER_HOME=str(profile),
         FREECAD_USER_DATA=str(profile/'data'),FREECAD_USER_TEMP=str(profile))
startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
with (root/'capture-process.txt').open('w') as log:
    p=subprocess.run(['C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/app/bin/FreeCAD.exe',
        '-u',str(profile/'user.cfg'),'-s',str(profile/'system.cfg'),str(root/'capture.FCMacro')],
        env=env,stdout=log,stderr=log,startupinfo=startup,timeout=300)
result=json.loads((root/'captures/result.json').read_text())
print('Process exit:',p.returncode,'Captures:',len(result['cases']),'OK:',result['ok'])
if not result['ok']:print(result.get('error'))
sys.exit(0 if p.returncode==0 and result['ok'] else 1)
