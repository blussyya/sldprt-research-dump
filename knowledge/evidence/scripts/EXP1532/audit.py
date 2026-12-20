"""Check complete keyed coverage and compare outward rounded bounds."""
from collections import Counter, defaultdict
import json
import lzma
import sys


def read(p):
    return json.load(lzma.open(p, 'rt'))


prior = {(p['h'], p['config'], r['face']) for p in read(sys.argv[1])
         for r in p['rows'] if r['status'] == 'literal cone equation disagrees'}
seen = set()
groups = defaultdict(lambda: {'peer': Counter(), 'faces': 0, 'rings': 0, 'subsets': defaultdict(list)})
p, q = map(read, sys.argv[2:4])
for a, b in zip(p, q, strict=True):
    assert a.keys() == b.keys() and all(a[k] == b[k] for k in a if k != 'rows')
    t = groups[a['group']]
    for r, s in zip(a['rows'], b['rows'], strict=True):
        key = (a['h'], a['config'], r['face'])
        assert key in prior and key not in seen
        seen.add(key)
        t['faces'] += 1
        assert all(r[k] == s[k] for k in r if k != 'rings')
        for x, y in zip(r['rings'], s['rings'], strict=True):
            assert all(x[k] == y[k] for k in x if k != 'discrepancy')
            u, v = x['discrepancy'], y['discrepancy']
            if u is None:
                assert v is None
                continue
            assert u['projected'] and v['projected'] and u['sg'] == v['sg']
            assert u['sg'][0] == u['sg'][1] != 0
            for k in ('radial', 'orthogonalDistance'):
                a0, a1 = map(int, u[k])
                b0, b1 = map(int, v[k])
                assert 0 < a0 * 2**32 <= b0 <= b1 <= a1 * 2**32
                assert a1 - a0 <= 2 and b1 - b0 <= 2
            t['rings'] += 1
            t['subsets']['all'].append(u)
            if not x['coneEquation']['signed']:
                t['subsets']['saved sign disagrees'].append(u)
            if x['coneEquation']['atSchemaOrigin']:
                t['subsets']['at reference level'].append(u)
            peer = x['peerCheck']
            t['peer'][f"{peer['type']}: {peer['exact']}"] += 1
assert seen == prior and len(seen) == 920
assert sum(t['rings'] for t in groups.values()) == 938
for t in groups.values():
    for name, rs in t['subsets'].items():
        t['subsets'][name] = {'rings': len(rs), **{
            k: [str(min(int(z[k][0]) for z in rs)), str(max(int(z[k][1]) for z in rs))]
            for k in ('radial', 'orthogonalDistance')}}
print(json.dumps({'boundUnit': '2^-160 m', 'groups': groups}, sort_keys=True, indent=1))
