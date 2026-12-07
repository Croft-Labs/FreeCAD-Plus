import json, os, subprocess, sys, uuid
from pathlib import Path
base = Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus')
group = base / ('validation/import-fix-baseline' if 'baseline' in sys.argv else
              'validation/import-fix-installed' if 'installed' in sys.argv else 'validation/import-fix-source')
reopen_from = json.loads((group/'latest.json').read_text())['directory'] if 'reopen' in sys.argv else ''
reopen_from = next((arg.split('=', 1)[1] for arg in sys.argv if arg.startswith('reopen-from=')), reopen_from)
out = group / ('run-' + uuid.uuid4().hex[:10])
profile = out / 'profile'; profile.mkdir(parents=True, exist_ok=True)
(group/'latest.json').write_text(json.dumps({'directory':str(out)}))
print('Validation directory:', out, flush=True)
env = dict(os.environ, PLUS_TEST_DIR=str(out), FREECAD_USER_HOME=str(profile),
           FREECAD_USER_DATA=str(profile/'data'), FREECAD_USER_TEMP=str(profile),
           PYTHONDONTWRITEBYTECODE='1', IMPORT_SOURCE='0' if ('installed' in sys.argv or 'baseline' in sys.argv) else '1',
           IMPORT_BASELINE='1' if 'baseline' in sys.argv else '0',
           IMPORT_FOCUSED='1' if 'focused' in sys.argv else '0',
           IMPORT_REOPEN_FROM=reopen_from,
           IMPORT_REGRESSIONS='1' if 'regressions' in sys.argv else '0')
startup = subprocess.STARTUPINFO(); startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW; startup.wShowWindow = 0
for name in ('result.json', 'runner-error.txt'):
    (out/name).unlink(missing_ok=True)
with (out/'process.txt').open('w') as log:
    p = subprocess.run([str(base/'app/bin/FreeCAD.exe'), '-u', str(profile/'user.cfg'), '-s',
                        str(profile/'system.cfg'), str(Path(__file__).with_name('test.FCMacro'))],
                       env=env, stdout=log, stderr=log, startupinfo=startup, timeout=240)
for name in ('result.json', 'runner-error.txt', 'tests.txt'):
    if (out/name).exists(): print((out/name).read_text())
sys.exit(0 if p.returncode == 0 and (out/'result.json').exists()
         and json.loads((out/'result.json').read_text())['ok'] else 1)
