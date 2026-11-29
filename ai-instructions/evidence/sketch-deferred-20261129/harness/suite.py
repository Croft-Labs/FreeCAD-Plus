"""Repeat the passing scoped regressions plus the corrected explicit pattern ID."""
import subprocess,sys
from pathlib import Path
base=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/validation/sketchdeferred29')
names=[line.split(' (',1)[1].split(')',1)[0] for line in (base/'s4/tests.txt').read_text().splitlines() if line.endswith(' ... ok')]
names.append('TestSketchPattern.TestPatternGeometry.test_closed_patterns_support_downstream_extrusion')
assert len(names)==34
subprocess.run([sys.executable,str(Path(__file__).with_name('run.py')),sys.argv[1],*names],check=True)
