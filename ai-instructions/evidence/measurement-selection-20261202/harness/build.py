import os,subprocess,time
from pathlib import Path
root=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus')
out=root/'validation/measurement-selection-20261202/build.txt'
out.parent.mkdir(parents=True,exist_ok=True)
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')
with out.open('w') as stream:
    p=subprocess.Popen(['cmd.exe','/d','/c',str(Path(__file__).with_name('build-target.cmd'))],stdout=stream,stderr=subprocess.STDOUT,env=env)
    start=last=time.monotonic();size=0
    while p.poll() is None:
        current=out.stat().st_size
        if current!=size:last=time.monotonic();size=current
        if time.monotonic()-last>180 or time.monotonic()-start>900:
            p.kill();p.wait();raise RuntimeError('Script build timed out')
        time.sleep(.5)
print(out.read_text());raise SystemExit(p.returncode)
