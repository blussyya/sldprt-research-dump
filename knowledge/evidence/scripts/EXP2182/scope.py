import json
import lzma
from pathlib import Path
import sys

s = Path(sys.argv[1])
prior = json.loads((s / 'EXP2175/proof.json').read_bytes())['selected']
cases = {h: r['literalPlaneMisses'] for h, r in prior.items() if r['literalPlaneMisses']}
controls = {r['file']: r['edge'] for r in json.loads((s / 'EXP1824/result.json').read_bytes())['results']}
base = json.load(lzma.open(s / 'EXP1448/checked.json.xz'))['rows']
old = {r['h']: r for r in json.load(lzma.open(s / 'EXP1945/merged.json.xz'))['perSource']}
assert len(cases) == 16 and len(controls) == 2 and not set(cases) & set(controls)
rows = []
for r in base:
    h = r['h']
    if h not in cases and h not in controls:
        continue
    p = old[h]
    assert r['sel']['selected'] == p['config'] and r['code'] == p['code']
    if h in cases:
        assert r['sel']['selected'] == prior[h]['config']
        assert sum(p['count'].get(k, 0) for k in ('literal mismatch excludes','literal mismatch overlaps')) == cases[h]
    rows.append(dict(r, precisionScope='negative' if h in cases else 'positive',
                     expect=p['count'].get('literal mismatch excludes', 0),
                     expectedOverlap=p['count'].get('literal mismatch overlaps', 0), target=controls.get(h)))
assert len(rows) == 18
print(json.dumps({'rows':rows}, separators=(',', ':')))
