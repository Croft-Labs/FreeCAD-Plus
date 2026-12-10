"""Run each joint in its own native process, with bounded crash/timeout handling."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

build, out = Path(sys.argv[1]), Path(sys.argv[2])
source = sys.argv[3] if len(sys.argv) > 3 else ''
if source == '-':
    source = ''
cases = sys.argv[4:] or ['test_' + kind + '_lifecycle' for kind in
    ('Fixed', 'Revolute', 'Cylindrical', 'Slider', 'Ball', 'Distance', 'Parallel',
     'Perpendicular', 'Angle', 'RackPinion', 'Screw', 'Gears', 'Belt')]
results = []
for case in cases:
    folder = out / case
    (folder / 'profile').mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, FREECAD_USER_HOME=str(folder / 'profile'),
               FREECAD_USER_TEMP=str(folder), PLUS_TEST_DIR=str(folder),
               PLUS_TEST_MODE='types', PLUS_TEST_CASE=case, PYTHONDONTWRITEBYTECODE='1')
    env.pop('PLUS_TEST_SOURCE', None)
    if source:
        env['PLUS_TEST_SOURCE'] = source
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
    with (folder / 'process.log').open('w') as stream:
        proc = subprocess.Popen([str(build / 'app/bin/FreeCAD.exe'), '--log-file',
            str(folder / 'native.log'), str(Path(__file__).with_name('probe.FCMacro'))],
            env=env, stdout=stream, stderr=stream, startupinfo=startup)
        start = time.monotonic()
        outcome = {'case': case}
        while proc.poll() is None:
            faults = folder / 'faults.txt'
            fault_text = faults.read_text(errors='replace').lower() if faults.exists() else ''
            if 'access violation' in fault_text or '0xc0000374' in fault_text:
                outcome['native_fault'] = True
                proc.kill()
                break
            if time.monotonic() - start > (300 if case in ('all', 'regressions') else 120):
                outcome['timeout'] = True
                proc.kill()
                break
            time.sleep(1)
        outcome['exit_code'] = proc.wait(timeout=10)
        steps = folder / 'steps.jsonl'
        if steps.exists():
            events = [json.loads(line) for line in steps.read_text().splitlines()]
            outcome['events'] = events
            outcome['ok'] = (any(e.get('event') == 'suite_finished' and e.get('ok') for e in events)
                             and not outcome.get('native_fault') and not outcome.get('timeout')
                             and outcome['exit_code'] == 0)
        outcome['seconds'] = round(time.monotonic() - start, 1)
        results.append(outcome)
        (out / 'matrix.json').write_text(json.dumps(results, indent=2))
        print(json.dumps({k: v for k, v in outcome.items() if k != 'events'}), flush=True)
