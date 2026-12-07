import os,subprocess,sys
import json
from pathlib import Path
root=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus')
out=root/('validation/loft-guides-installed' if 'installed' in sys.argv else 'validation/loft-guides-implementation');profile=out/'profile';profile.mkdir(parents=True,exist_ok=True)
import msvcrt
lock=(out/'runner.lock').open('a+b');lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
env=dict(os.environ,PLUS_TEST_DIR=str(out),FREECAD_USER_HOME=str(profile),FREECAD_USER_DATA=str(profile/'data'),FREECAD_USER_TEMP=str(profile),CURVE_SOURCE='0' if 'installed' in sys.argv else '1',CURVE_REOPEN='1' if 'reopen' in sys.argv else '0',PYTHONDONTWRITEBYTECODE='1')
env['FREECADPLUS_TASK_PANEL_GUI_TESTS']='1'
env['CURVE_REGRESSIONS']='1' if 'regressions' in sys.argv else '0'
startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
for name in ('runner-error.txt','tests.json','reopen.json'):
    if (out/name).exists():(out/name).unlink()
with (out/'process.txt').open('w') as log:
    macro='capture-installed.FCMacro' if 'capture' in sys.argv else 'test.FCMacro'
    p=subprocess.run([str(root/'app/bin/FreeCAD.exe'),'-u',str(profile/'user.cfg'),'-s',str(profile/'system.cfg'),str(Path(__file__).with_name(macro))],env=env,stdout=log,stderr=log,startupinfo=startup,timeout=240)
print('process exit:',p.returncode)
for name in ('tests.json','reopen.json','capture.json','runner-error.txt','tests.txt'):
    if (out/name).exists():print(name+'\n'+(out/name).read_text())
receipt=out/('capture.json' if 'capture' in sys.argv else 'reopen.json' if 'reopen' in sys.argv else 'tests.json')
sys.exit(0 if p.returncode==0 and receipt.exists() and json.loads(receipt.read_text()).get('ok') else 1)
