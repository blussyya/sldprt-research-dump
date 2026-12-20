"""Verify the retained, redacted circular FIN clipping counterexamples."""
import collections
import json
import sys

d = json.load(open(sys.argv[1]))
assert len(d['parts']) == 1
p = d['parts'][0]
assert p['h'].startswith('0739c559') and p['code'] == 8000
cases = [s['orientedArc'] for r in p['rows'] for s in r['sections']
         if s.get('orientedArc') and s['orientedArc']['endpointFit'] > 1e-10]
assert len(cases) == 10
counts = collections.Counter()
endpoint_counts = collections.Counter()
edges = set()
for a in cases:
    clipped = [i for i, k in enumerate(a['pointToContacts']) if min(k) > 1e-10]
    endpoint_counts[len(clipped)] += 1
    for i in clipped:
        [q] = a['endpointAdj'][i]
        w = q['witness']
        assert q['kind'] == 'intersection'
        assert w['nearestChart'] < 7.21e-16
        assert min(w['startLimitError'], w['endLimitError']) < 7.21e-16
        edges.add(q['edge'])
        if 'blendBound' in q['curveSupports']:
            [[_, owner]] = w['nestedBlend']
            [[_, name, actual]] = q['peers']
            assert name == 'blend' and owner == actual
            counts['nested'] += 1
        else:
            [r] = w['planeError']
            assert r < 1.61e-18
            counts['plane'] += 1
assert endpoint_counts == {1: 8, 2: 2}
assert counts == {'plane': 8, 'nested': 4}
assert len(edges) == 6
print('10 clipped finite section FINs, 12 endpoint incidences on six shared INTERSECTION edges.')
