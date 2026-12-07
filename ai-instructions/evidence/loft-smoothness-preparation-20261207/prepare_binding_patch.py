# SPDX-License-Identifier: LGPL-2.1-or-later
"""Generate an UNAPPLIED review patch from the pinned baseline, without editing source."""
import difflib
import json
import subprocess
from pathlib import Path

BASELINE = 'ed78ee09a6056e42eef5f8ee83d56e0c891369f6'
SOURCE = 'src/Mod/Part/App/AppPartPy.cpp'
folder = Path(__file__).resolve().parent
root = folder.parents[2]
original = subprocess.check_output(['git', 'show', BASELINE + ':' + SOURCE], cwd=root).decode('utf-8').replace('\r\n', '\n')
before = '                &obj,\n                &pySurface,\n                &orders,'
after = '                &obj,\n                &(TopoShapePy::Type),\n                &pySurface,\n                &supports,\n                &orders,'
assert original.count(before) == 2, 'Review the binding source before regenerating.'
updated = original.replace(before, after)
patch = folder / 'optional-filling-binding-fix.patch'
patch.write_text(''.join(difflib.unified_diff(original.splitlines(True), updated.splitlines(True),
    fromfile='a/' + SOURCE, tofile='b/' + SOURCE)), encoding='utf-8')
# --check --cached verifies applicability to the independent clone's index; it does not apply it.
subprocess.run(['git', 'apply', '--check', '--cached', str(patch)], cwd=root, check=True)
(folder / 'binding-audit.json').write_text(json.dumps(dict(baseline=BASELINE, source=SOURCE,
    affected_functions=['Module::makeFilledSurface', 'Module::makeFilledFace'],
    finding='O! lacks its type descriptor; supports lacks its output slot in both parser calls.',
    patch_applies_to_baseline_index=True, applied=False, compiled=False, runtime_validated=False,
    required_for_network_experiment=False), indent=2), encoding='utf-8')
print('Prepared and checked unapplied binding patch; no C++ source changed.')
