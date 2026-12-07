# SPDX-License-Identifier: LGPL-2.1-or-later
"""Run bounded headless experiments in an independent native process/profile."""
import argparse,json,os,subprocess,sys,time
from pathlib import Path

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--app',required=True);parser.add_argument('--out',required=True)
    parser.add_argument('--probe',choices=['probe.py','advanced_probe.py','review_probe.py'],default='probe.py')
    args=parser.parse_args();app=Path(args.app).resolve();out=Path(args.out).resolve();out.mkdir(parents=True,exist_ok=True)
    import msvcrt
    lock=(out/'runner.lock').open('a+b');lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    script=Path(__file__).with_name(args.probe);profile=out/'profile';profile.mkdir(exist_ok=True)
    env=dict(os.environ,SMOOTH_APP=str(app),SMOOTH_OUT=str(out),PYTHONDONTWRITEBYTECODE='1',
             FREECAD_USER_HOME=str(profile),FREECAD_USER_DATA=str(profile/'data'),FREECAD_USER_TEMP=str(profile),
             OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MPLCONFIGDIR=str(profile/'matplotlib'))
    receipt=out/'results.json'
    if receipt.exists():receipt.unlink()
    startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
    with (out/'process.log').open('w') as stream:
        process=subprocess.Popen([str(app/'bin/python.exe'),str(script)],env=env,stdout=stream,stderr=stream,startupinfo=startup)
        started=updated=time.monotonic();size=-1
        while process.poll() is None:
            time.sleep(.2)
            new_size=(out/'progress.json').stat().st_mtime_ns if (out/'progress.json').exists() else 0
            if new_size!=size:updated=time.monotonic();size=new_size
            if time.monotonic()-started>120 or time.monotonic()-updated>45:
                process.kill();process.wait();raise RuntimeError('Owned probe exceeded its hard/inactivity deadline.')
    print((out/'process.log').read_text())
    if receipt.exists():
        result=json.loads(receipt.read_text())
        print(json.dumps({'ok':result['ok'],'checks':{k:v['passed'] for k,v in result['checks'].items()},'receipt':str(receipt)}))
    return 0 if process.returncode==0 and receipt.exists() and json.loads(receipt.read_text())['ok'] else 1

if __name__=='__main__':sys.exit(main())
