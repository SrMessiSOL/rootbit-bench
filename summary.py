from pathlib import Path
import json
import sys,re
p=Path(sys.argv[1] if len(sys.argv)>1 else 'report.json')
if not p.exists():
    raise SystemExit('No completed comparison')
r=json.loads(p.read_text())
print('### Rootbit Bench · paired builds')
print('Group | N | p95 before | p95 after | Δ CU')
print('---|---:|---:|---:|---:')
for key,t in r['groups'].items():
    key=re.sub(r'[^a-zA-Z0-9 ._-]', '_',key)[:60]
    a,b=t['before']['p95'],t['after']['p95']
    print(f"{key} | {t['n']} | {a} | {b} | {b-a:+}")
print(f"\nProgram log differences: {r['programLogChanges']}/{r['cases']}. This check does not establish equivalence.")
