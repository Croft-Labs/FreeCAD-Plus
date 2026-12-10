"""Verify final receipts and retain only non-private validation summaries."""
import hashlib
import json
from pathlib import Path
import sys

build = Path(sys.argv[1]).resolve()
out = build / 'validation/assembly-constraints-20261210'
dest = Path(__file__).resolve().parent


def read(name):
    return json.loads((out / name).read_text())


def events(name):
    return [json.loads(line) for line in (out / name).read_text().splitlines()]


def failures(items):
    return {item['test']: item['error'].splitlines()[-1] for item in items
            if item['event'] in ('test_error', 'test_failure')}


def save(name, value):
    (dest / name).write_text(json.dumps(value, indent=2) + '\n')


baseline = failures(events('baseline-selection/steps.jsonl'))
assert len(baseline) == 3
staged = read('staged-final/matrix.json')
installed = read('installed-final/matrix.json')
isolated = read('installed-regressions-isolated/matrix.json')[0]
for result in (staged[0], installed[0]):
    assert result['ok'] and result['exit_code'] == 0
    assert result['events'][-1]['tests'] == 19
for result in (staged[1], isolated):
    assert result['exit_code'] == 0
    assert not result.get('native_fault') and not result.get('timeout')
    assert failures(result['events']) == baseline
    assert result['events'][-1]['tests'] == 45
    assert result['events'][-1]['errors'] == 0

save('test-results.json', {
    'staged': {'type_tests': 19, 'type_passes': 19, 'regression_tests': 45,
               'regression_passes': 42, 'regression_failures': 3},
    'installed': {'type_tests': 19, 'type_passes': 19, 'regression_tests': 45,
                  'regression_passes': 42, 'regression_failures': 3},
    'unchanged_baseline_failures': baseline,
    'first_installed_regression_run_failures': failures(installed[1]['events']),
    'isolated_installed_regression_run_failures': failures(isolated['events']),
    'note': 'The first installed regression run overlapped the real-file GUI probe. '
            'Its additional parent/child preselection failure did not reproduce '
            'when the regression suite ran alone. Both runs are retained here.'})

real = events('installed-real/steps.jsonl')
entries = [item for item in real if item['event'] == 'real_type_entry_cancel']
assert len(entries) == 13 and all(item['ok'] for item in entries)
assert any(item['event'] == 'apply_result' and not item['accepted'] for item in real)
assert any(item['event'] == 'complete_apply' and item['accepted'] for item in real)
for event in ('fixed_solved', 'fixed_reopened'):
    assert any(item['event'] == event and item['count'] == 1 and item['status'] == 0 for item in real)
assert real[-1] == {'event': 'finished', 'ok': True}
faults = (out / 'installed-real/faults.txt').read_text().lower()
assert 'access violation' not in faults and '0xc0000374' not in faults
originals = read('private-original-hashes.json')
assert len(originals) == 5
assert all(hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest
           for path, digest in originals.items())
receipt = read('installation.json')
for item in receipt['files']:
    assert hashlib.sha256((build / 'app' / item['path']).read_bytes()).hexdigest() == item['installed']
save('installation.json', receipt)
save('real-file-result.json', {
    'constraint_types': [item['kind'] for item in entries],
    'all_command_entry_highlight_incomplete_apply_cancel_checks_passed': True,
    'fixed_single_reference_safely_rejected': True,
    'fixed_two_references_applied_solved_saved_reopened': True,
    'original_documents_checked': len(originals), 'original_documents_unchanged': True})

for source, target in (
        ('installed-final/all/tests.txt', 'installed-types-tests.txt'),
        ('installed-regressions-isolated/regressions/tests.txt', 'installed-regressions-tests.txt'),
        ('baseline-selection/tests.txt', 'baseline-selection-tests.txt')):
    value = (out / source).read_text()
    value = value.replace(str(build), '<build>')
    value = value.replace(str(dest.parents[2]), '<source>')
    (dest / target).write_text(value)
print('Verified: 19 type tests, 42 regression passes, 3 unchanged baseline failures; 13 real-file commands; 5 originals unchanged.')
