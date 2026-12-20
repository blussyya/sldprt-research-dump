"""Check two angular resolutions and the seam/orientation controls."""
import json
from pathlib import Path
import sys


def load(file):
    p = json.loads(Path(file).read_text())
    return {(x['h'], r['id']): r for x in p['parts'] for r in x['rows']}


a, b = map(load, sys.argv[1:3])
assert a.keys() == b.keys() and len(a) == 11
torus = [r for r in a.values() if r['s'] == 'torus']
assert sorted(max(l['finCount'] for l in r['loops']) for r in torus) == [26, 60]
for k, r in a.items():
    q = b[k]
    if r['s'] == 'torus':
        for s in (r, q):
            assert s['band']['alignedBoundarySigns'] == [1, 1]
            assert s['band']['complementBoundarySigns'] == [-1, -1]
            assert all(l['iso']['finsAgreed'] == l['finCount'] for l in s['loops'])
        assert abs(r['band']['width'] - q['band']['width']) < 1e-13
    else:
        assert r['reversedFaceControl'] == q['reversedFaceControl'] == 'outer FIN orientation'
        x = r['membership'] + q['membership']
        assert len(x) == 4
        assert max(p['faceArea'] for p in x) - min(p['faceArea'] for p in x) < 4e-17
        assert min(p['minHoleBand'] for p in x) > 0.00038
        assert max(p['maxVertJoin'] for p in x) < 1.5e-15
        assert all(p['maxOuterSections'] == (2 if r['id'] == 50425 else 1) for p in x)
        if r['id'] == 50425:
            assert all(p['multiStripCells'] == 2 and p['maxHoles'] == 28 for p in x)
holes = sum(sum(l['wv'] == [0, 0] for l in r['loops']) for r in a.values() if r['s'] == 'cylinder')
assert holes == 44
print('Two multi-FIN torus bands and nine cylinder faces with 44 holes pass.')
if len(sys.argv) == 6:
    from collections import Counter

    for sensitivity in sys.argv[3:5]:
        t = load(sensitivity)
        assert a.keys() == t.keys()
        for k, r in a.items():
            if r['s'] != 'cylinder':
                continue
            for base, new in zip(r['membership'], t[k]['membership']):
                assert base['slabs'] == new['slabs']
                assert base['faceArea'] == new['faceArea']
                assert new['maxEventSpread'] < 7.6e-14
    fine = load(sys.argv[5])
    fail = Counter(
        p['failure'] for r in fine.values() if r['s'] == 'cylinder'
        for p in r['membership'] if 'failure' in p
    )
    assert fail == {'ambiguous hole section': 8, 'unpaired outer section': 4}
    print('1e-12 to 1e-8 rad event grouping preserves the sections; 1e-15 refuses 12 face/seam runs.')
