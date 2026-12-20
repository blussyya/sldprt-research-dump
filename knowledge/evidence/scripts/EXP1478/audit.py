"""Check the native owner links, selector exceptions, and plane trials."""
from collections import Counter
import json
import sys

D = json.load(open(sys.argv[1]))
rows = [(p, r) for p in D['parts'] for r in p['records']]
assert len(rows) == 348
count = Counter()
for p, r in rows:
    a = next(x for x in r['source'] if x[0] == 'blendBound')
    o = next(x for x in r['source'] if x[0] == 'offset')
    assert o[4][0] in ('bspline', 'swept') and a[3][5] == 'intersection'
    sides = a[3][6]
    ids = [i for i, s in enumerate(sides) if s and s[1] == o[1]]
    assert len(r['adj']) == 2
    assert {f[1] for f in r['adj']} == {a[3][1], o[1]}
    assert {f[3] for f in r['adj']} == {True, False}
    [selector] = r['rawBoundary']
    if ids:
        assert ids == [1-selector]
        count[selector] += 1
    else:
        assert sides[1-selector][0] == 'offset' and sides[1-selector][2] == o[2]
        count['different node'] += 1
assert count == {0: 140, 1: 200, 'different node': 8}
assert Counter(next(s for s in r['source'] if s[0] == 'offset')[4][0] for _, r in rows) == {'bspline': 338, 'swept': 10}
trials = [r['trial'] for _, r in rows if r['trial']]
good = [t for t in trials if 'failure' not in t]
assert len(trials) == 112 and len(good) == 106
assert max(t['lastError'] for t in good) < 4.84e-14
assert sum(t['outsideFinite'] for t in good) == 30
assert sum(t['chart'] for t in good) == 334
print('348 opposing shared FIN incidences; 106/112 sampled offset/plane traces pass.')
assert sum(t['matched'] for t in good) == 240
assert max(t['maxChartTrace'] for t in good) < 4.21e-14
if len(sys.argv) == 3:
    pairs = [r for p in json.load(open(sys.argv[2]))['parts'] for r in p['records']]
    assert len(pairs) == 8
    for row in pairs:
        q = row['trial']
        assert q['sameSense'] and not q['metadataDifferences']
        assert q['rational'] == [False, False]
        assert q['degrees'] == [5, 5, 5, 5]
        assert all(a['exact'] for a in q['arrays'].values())
    print('Eight unshared support-node pairs have exact native B-spline definitions.')
