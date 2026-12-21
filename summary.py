from pathlib import Path
import json
p=Path('report.json')
if not p.exists():
    raise SystemExit('No completed comparison')
r=json.loads(p.read_text())
print('### Rootbit Bench · SPL Memo v1 → v4')
print('Group | N | p95 before | p95 after | Δ CU')
print('---|---:|---:|---:|---:')
for key,t in r['groups'].items():
    a,b=t['before']['p95'],t['after']['p95']
    print(f"{key} | {t['n']} | {a} | {b} | {b-a:+}")
print(f"\nProgram log differences: {r['programLogChanges']}/{r['cases']}. This check does not establish equivalence.")
