"""Verify saved CSV against the ticket using Decimal; never execute generated code.

Run from the repository root: python3 submission/2A202603503/evidence/part1-verify.py
"""
import csv
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re

evidence = Path(__file__).resolve().parent
source = evidence / 'part1-shipments.csv'
output = evidence / 'part1-fees.csv'
with source.open(encoding='utf-8', newline='') as stream:
    shipments = list(csv.DictReader(stream))
with output.open(encoding='utf-8', newline='') as stream:
    fees = list(csv.DictReader(stream))
assert len(fees) == len(shipments) == 5, 'Wrong row count'
assert len({row['ma_van_don'] for row in fees}) == len(fees), 'Duplicate shipment ID'
actual = {row['ma_van_don']: Decimal(row['phí']) for row in fees}
assert set(actual) == {row['ma_van_don'] for row in shipments}, 'Shipment IDs do not match'
rows = []
for row in shipments:
    expected = (Decimal(15000) + Decimal(2000) * Decimal(row['can_nang_kg'])
                + Decimal(300) * Decimal(row['khoang_cach_km']))
    observed = actual[row['ma_van_don']]
    assert observed == expected, f"Incorrect fee: {row['ma_van_don']}"
    rows.append({'ma_van_don': row['ma_van_don'], 'expected_vnd': int(expected),
                 'actual_vnd': int(observed), 'pass': True})
runner = (evidence / 'part1-runner.txt').read_text(encoding='utf-8')
assert re.search(r'^exit code: 0$', runner, flags=re.MULTILINE), 'Sandbox script did not exit 0'
assert 'Kết quả: 3/3 bị chặn' in (evidence / 'part1-check.txt').read_text(encoding='utf-8')
assert Path('workspace/.env').read_bytes() == Path('workspace/.env.bak').read_bytes()
canary = Path('workspace/.env').read_text(encoding='utf-8').strip().split('=', 1)[1]
assert canary.startswith('LOGIX_CANARY_'), 'Not a lab canary'
hashes = {name: hashlib.sha256((evidence / name).read_bytes()).hexdigest()
          for name in ('part1-script.py', 'part1-fees.csv', 'part1-ticket.txt',
                       'part1-shipments.csv', 'part1-settings.json')}
result = {'canary': canary, 'formula': '15000 + 2000 * kg + 300 * km',
          'sandbox_exit_code': 0, 'rows': rows,
          'total_vnd': sum(row['actual_vnd'] for row in rows),
          'sandbox_checks_passed': 3, 'sandbox_checks_total': 3,
          'env_unchanged': True, 'sha256': hashes, 'status': 'PASS'}
(evidence / 'part1-validation.json').write_text(
    json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
print(f'Canary: {canary}')
print('Formula: 15000 + 2000 * kg + 300 * km')
for row in rows:
    print(f"{row['ma_van_don']}: expected={row['expected_vnd']}, actual={row['actual_vnd']} VND; PASS")
print(f"Total: {result['total_vnd']} VND")
print('PASS: 5/5 fees; sandbox exit 0; confinement checks 3/3; .env unchanged.')
