"""Render native Qt presentation controls in an isolated FreeCAD process."""
import os, sys, json, subprocess
from pathlib import Path
import xml.etree.ElementTree as ET

root = Path(__file__).parent
worktree, output = map(Path, sys.argv[1:3])
out = Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/validation/loft-guides07') / worktree.name
profile = out / 'profile'
profile.mkdir(parents=True, exist_ok=True)
config = ET.parse(root.parent / 'FreeCAD-Plus/src/Gui/PreferencePacks/FreeCAD Light/FreeCAD Light.cfg')
prefs = config.getroot().find(".//FCParamGroup[@Name='Preferences']")
mod = ET.SubElement(prefs, 'FCParamGroup', Name='Mod')
start = ET.SubElement(mod, 'FCParamGroup', Name='Start')
for name in ('ShowOnStartup', 'FirstStart2024'):
    ET.SubElement(start, 'FCBool', Name=name, Value='0')
config.write(profile / 'user.cfg', encoding='utf-8', xml_declaration=True)
env = dict(os.environ, FREECAD_USER_HOME=str(profile), FREECAD_USER_DATA=str(profile/'data'),
           FREECAD_USER_TEMP=str(profile), PLUS_PREVIEW_WORKTREE=str(worktree),
           PLUS_PREVIEW_OUT=str(out), PLUS_PREVIEW_IMAGE=str(output), PYTHONDONTWRITEBYTECODE='1')
startup = subprocess.STARTUPINFO()
startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
startup.wShowWindow = 0
with (out/'process.txt').open('w') as log:
    run = subprocess.run(['C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/app/bin/FreeCAD.exe',
        '-u', str(profile/'user.cfg'), '-s', str(profile/'system.cfg'), str(root/(sys.argv[3] if len(sys.argv)>3 else 'scene.FCMacro'))],
        env=env, stdout=log, stderr=log, startupinfo=startup, timeout=180)
result = json.loads((out/'result.json').read_text())
print(json.dumps(result, indent=2))
sys.exit(0 if run.returncode == 0 and result['ok'] and output.exists() else 1)
