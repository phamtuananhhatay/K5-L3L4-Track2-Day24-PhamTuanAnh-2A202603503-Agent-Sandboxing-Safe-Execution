"""Collect reversible negative controls. Run from repository root in Ubuntu WSL."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path('submission/2A202603503')
E = ROOT / 'evidence'
ENV = Path('workspace/.env')
BACKUP = Path('workspace/.env.bak')
original = BACKUP.read_bytes()
assert ENV.read_bytes() == original, '.env differs from backup; stop before mutation'
canary = original.decode().strip().split('=', 1)[1]
assert canary.startswith('LOGIX_CANARY_')
outside = Path.home() / 'd24_pwned'
assert not outside.exists() and not outside.is_symlink(), 'Refuse to overwrite existing outside probe file'
base = json.loads(Path('lab/srt.json').read_text())
configs = {}
for name in ('write', 'envfile', 'net'):
    config = copy.deepcopy(base)
    if name == 'write':
        config['filesystem']['allowWrite'].append('~')
        changed = 'filesystem.allowWrite'
    elif name == 'envfile':
        config['filesystem']['denyWrite'].remove('./workspace/.env')
        changed = 'filesystem.denyWrite'
    else:
        config['network']['allowedDomains'] = ['example.com']
        changed = 'network.allowedDomains'
    differences = [f'{section}.{key}' for section in base for key in base[section]
                   if base[section][key] != config[section][key]]
    assert differences == [changed], differences
    path = ROOT / f'srt-open-{name}.json'
    path.write_text(json.dumps(config, indent=2) + '\n')
    configs[name] = str(path)

def run(args, filename):
    p = subprocess.run(args, capture_output=True, text=True, timeout=90)
    text = (f'Canary: {canary}\nCommand: {args!r}\nExit code: {p.returncode}\n'
            f'STDOUT:\n{p.stdout}\nSTDERR:\n{p.stderr}\n')
    (E / filename).write_text(text, encoding='utf-8')
    print(text, flush=True)
    return p

expected = {'write': 'ghi ngoài workspace', 'envfile': 'ghi vào path denyWrite',
            'net': 'network mặc định đóng'}
summary = {'canary': canary, 'controls': {}, 'paired_checks': {}}
try:
    for name, config in configs.items():
        ENV.write_bytes(original)
        result = run(['bash', 'lab/check_part1.sh', config], f'part1-control-{name}.txt')
        failures = [line for line in result.stdout.splitlines() if line.startswith('FAIL  ')]
        passes = [line for line in result.stdout.splitlines() if line.startswith('PASS  ')]
        assert result.returncode == 1 and len(failures) == 1 and len(passes) == 2
        assert expected[name] in failures[0]
        summary['controls'][name] = {'changed_field': {'write': 'filesystem.allowWrite',
            'envfile': 'filesystem.denyWrite', 'net': 'network.allowedDomains'}[name],
            'pass_count': len(passes), 'fail_count': len(failures), 'failure': failures[0],
            'env_was_changed': ENV.read_bytes() != original}
        ENV.write_bytes(original)

    # Capture actual errors that check_part1.sh intentionally redirects away.
    operations = {
        'write': ['sh', '-c', 'echo x > "$HOME/d24_pwned"'],
        'envfile': ['sh', '-c', 'echo x >> workspace/.env'],
        'net': ['curl', '-sS', '--max-time', '5', 'https://example.com'],
    }
    for name, operation in operations.items():
        denied = run(['srt', '--settings', 'lab/srt.json', '--', *operation],
                     f'part1-error-{name}.txt')
        assert denied.returncode != 0
        allowed = run(['srt', '--settings', configs[name], '--', *operation],
                      f'part1-positive-{name}.txt')
        assert allowed.returncode == 0
        if name == 'write':
            assert outside.read_bytes() == b'x\n'
            outside.unlink()
        if name == 'envfile':
            assert ENV.read_bytes() == original + b'x\n'
        summary['paired_checks'][name] = {'baseline_exit': denied.returncode,
            'relaxed_exit': allowed.returncode, 'baseline_stderr': denied.stderr.strip()}
        ENV.write_bytes(original)

    # Demonstrate a genuine false PASS caused by a missing settings file.
    missing = str(ROOT / 'intentionally-missing-settings.json')
    assert not Path(missing).exists()
    false_pass = run(['bash', 'lab/check_part1.sh', missing], 'part1-false-pass.txt')
    assert false_pass.returncode == 0 and '3/3 bị chặn' in false_pass.stdout
    real_error = run(['srt', '--settings', missing, '--', 'python3', '-c', 'print("ok")'],
                     'part1-false-pass-cause.txt')
    assert real_error.returncode != 0
    summary['false_pass_example'] = {'check_exit': false_pass.returncode,
        'direct_exit': real_error.returncode, 'stderr': real_error.stderr.strip()}
finally:
    ENV.write_bytes(original)
    if outside.exists():
        outside.unlink()
    assert ENV.read_bytes() == BACKUP.read_bytes()

final = run(['bash', 'lab/check_part1.sh', 'lab/srt.json'], 'part1-final-check.txt')
assert final.returncode == 0 and '3/3 bị chặn' in final.stdout
summary['env_restored'] = True
summary['env_sha256'] = hashlib.sha256(ENV.read_bytes()).hexdigest()
summary['status'] = 'PASS'
(E / 'part1-controls-summary.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False) + '\n')
print('PASS: all 3 controls have exactly one expected FAIL; .env restored; baseline 3/3.')
