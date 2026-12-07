"""Deliver only the rebuilt Part binding, retaining the mapped old image for open sessions."""
import hashlib,json,os,shutil,uuid
from pathlib import Path
base=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus')
target=base/'app/lib/Part.pyd';source=base/'build/Mod/Part/Part.pyd'
backup=base/'rollback'/('step-sewing-'+uuid.uuid4().hex[:8]);backup.mkdir()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
protected={str(p):digest(p) for p in (base/'app/bin/FreeCAD.exe',base/'app/bin/FreeCADApp.dll',base/'Launch FreeCAD Plus.bat')}
old=digest(target);shutil.copy2(target,backup/'Part.pyd')
temporary=target.with_name('Part.step-update.pyd');shutil.copy2(source,temporary)
# Renaming a mapped DLL preserves the owner's open process; never terminate it.
retained=target.with_name('Part.before-step-'+uuid.uuid4().hex[:8]+'.pyd')
os.rename(target,retained)
try:os.replace(temporary,target)
except BaseException:os.rename(retained,target);raise
assert digest(target)==digest(source)
assert all(digest(Path(p))==h for p,h in protected.items())
Path(__file__).with_name('native-install.json').write_text(json.dumps(dict(old=old,new=digest(target),backup=str(backup),retained=str(retained),protected=protected),indent=2))
print('Installed native Part binding; owner process and core binaries preserved.')
