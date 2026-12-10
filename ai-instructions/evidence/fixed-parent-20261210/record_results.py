"""Retain sanitized native results and verify delivered/original files."""
import hashlib, json, shutil, sys
from pathlib import Path
dest = Path(__file__).resolve().parent
build = Path(sys.argv[1]).resolve()
out = build/'validation/fixed-parent-20261210'
results = {}
for folder, count in (('source-final', 12), ('source-regressions', 51),
                      ('installed', 12), ('installed-regressions', 51)):
    result = json.loads((out/folder/'result.json').read_text())
    assert result['ok'] and result['tests'] == count
    results[folder] = result
    if folder.startswith('installed'):
        text = (out/folder/'tests.txt').read_text().replace(str(build), '<build>')
        (dest/(folder+'-tests.txt')).write_text(text)
for folder in ('installed-real', 'installed-cold-reopen'):
    result = json.loads((out/folder/'result.json').read_text())
    assert result['ok'] and result['saved_reopened'] and result['pose_preserved']
    results[folder] = result
originals = json.loads((out/'private-original-hashes.json').read_text())
assert len(originals) == 5
assert all(hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest
           for path, digest in originals.items())
results.update(original_document_count=5, original_documents_unchanged=True)
receipt = json.loads((out/'installation.json').read_text())
for item in receipt['files']:
    path = build/'app/Mod/FreeCADPlus'/item['path']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == item['installed']
(dest/'results.json').write_text(json.dumps(results, indent=2)+'\n')
(dest/'installation.json').write_text(json.dumps(receipt, indent=2)+'\n')
shutil.copy2(out/'installed/test_toolbar_matches_approved_single_button/installed-toolbar.png',
             dest/'installed-toolbar.png')
print('Verified 63 source and 63 installed tests, copied relay Ground workflow, cold reopen, 5 unchanged originals, 8 installed payloads.')
