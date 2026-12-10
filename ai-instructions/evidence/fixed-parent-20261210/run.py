"""Run isolated native checks, with a bounded deadline and crash capture."""
import json, os, subprocess, sys, time
from pathlib import Path
build, out, source, case = sys.argv[1:5]
build, out = Path(build), Path(out)
(out/'profile').mkdir(parents=True, exist_ok=True)
env = dict(os.environ, FREECAD_USER_HOME=str(out/'profile'), FREECAD_USER_TEMP=str(out),
           PLUS_TEST_DIR=str(out), PLUS_TEST_CASE=case, PYTHONDONTWRITEBYTECODE='1')
env.pop('PLUS_TEST_SOURCE', None)
if source != '-': env['PLUS_TEST_SOURCE'] = source
startup = subprocess.STARTUPINFO(); startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW; startup.wShowWindow = 0
with (out/'process.log').open('w') as stream:
    proc = subprocess.Popen([str(build/'app/bin/FreeCAD.exe'), '--log-file', str(out/'native.log'),
        str(Path(__file__).with_name('probe.FCMacro'))], env=env, stdout=stream, stderr=stream, startupinfo=startup)
    deadline = time.monotonic() + 240
    while proc.poll() is None:
        fault = (out/'faults.txt').read_text(errors='replace').lower() if (out/'faults.txt').exists() else ''
        if 'access violation' in fault or '0xc0000374' in fault or time.monotonic() > deadline:
            proc.kill(); proc.wait(); raise RuntimeError('Native crash or test deadline exceeded')
        time.sleep(1)
assert proc.returncode == 0, proc.returncode
result = json.loads((out/'result.json').read_text())
print(json.dumps(result, indent=2))
sys.exit(0 if result['ok'] else 1)
