import subprocess
from pathlib import Path
here=Path(__file__).parent
with (here/'build.log').open('w') as log:
    subprocess.run(['cmd','/c',str(here/'build.cmd')],stdout=log,stderr=log,check=True,timeout=900)
print('Part build complete')
