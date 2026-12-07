import os,sys,json,subprocess,uuid
from pathlib import Path
base=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus')
group=base/'validation'/('step-solids-installed' if 'installed' in sys.argv else 'step-solids-source')
out=group/('run-'+uuid.uuid4().hex[:10]);profile=out/'profile';profile.mkdir(parents=True)
(group/'latest.json').write_text(json.dumps({'directory':str(out)}))
env=dict(os.environ,PLUS_TEST_DIR=str(out),FREECAD_USER_HOME=str(profile),FREECAD_USER_DATA=str(profile/'data'),
    FREECAD_USER_TEMP=str(profile),PYTHONDONTWRITEBYTECODE='1',STEP_INSTALLED=str(int('installed' in sys.argv)),STEP_REGRESSIONS=str(int('regressions' in sys.argv)),
    STEP_USERFILE=next((arg.split('=',1)[1] for arg in sys.argv if arg.startswith('input=')),''),
    STEP_FOCUS=next((arg.split('=',1)[1] for arg in sys.argv if arg.startswith('focus=')),''),
    STEP_REOPEN=next((arg.split('=',1)[1] for arg in sys.argv if arg.startswith('reopen-from=')),''))
startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
print(out,flush=True)
with (out/'process.txt').open('w') as log:
    macro='menu.FCMacro' if 'menu' in sys.argv else 'capture.FCMacro' if 'capture' in sys.argv or env['STEP_REOPEN'] else 'test.FCMacro'
    result=subprocess.run([str(base/'app/bin/FreeCAD.exe'),'-u',str(profile/'user.cfg'),'-s',str(profile/'system.cfg'),str(Path(__file__).with_name(macro))],
        env=env,stdout=log,stderr=log,startupinfo=startup,timeout=300)
for name in ('result.json','runner-error.txt'):
    if (out/name).exists():print((out/name).read_text())
if (out/'tests.txt').exists():print((out/'tests.txt').read_text()[-12000:])
sys.exit(0 if result.returncode==0 and (out/'result.json').exists() and json.loads((out/'result.json').read_text())['ok'] else 1)
