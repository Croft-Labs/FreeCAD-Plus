import os,sys,json,subprocess
from pathlib import Path
root=Path(__file__).parent
side=sys.argv[1] if len(sys.argv)>1 else 'plus'
group=sys.argv[2] if len(sys.argv)>2 else ''
out=root/(side+('-'+group if group else ''));profile=out/'profile';profile.mkdir(parents=True,exist_ok=True)
env=dict(os.environ,FREECAD_USER_HOME=str(profile),FREECAD_USER_DATA=str(profile/'data'),FREECAD_USER_TEMP=str(profile),HANDLE_AUDIT_OUT=str(out),HANDLE_AUDIT_SIDE=side,HANDLE_AUDIT_GROUP=group,PYTHONDONTWRITEBYTECODE='1',PLUS_TEST_DIR=str(out),FREECADPLUS_TASK_PANEL_GUI_TESTS='1')
exe='C:/Program Files/FreeCAD 1.1.4/bin/FreeCAD.exe' if side=='stock' else 'C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/app/bin/FreeCAD.exe'
startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
with (out/'process.txt').open('w',encoding='utf-8') as log:
    p=subprocess.run([exe,'-u',str(profile/'user.cfg'),'-s',str(profile/'system.cfg'),str(root/'audit.FCMacro')],env=env,stdout=log,stderr=log,startupinfo=startup,timeout=900)
print('exit',p.returncode)
print('result',out/'result.json', 'exists', (out/'result.json').exists())
