"""Join the original first-refusal scope and count exact support checks."""
from collections import Counter, defaultdict
import json
import lzma
import sys


def load(p):
    return json.load(lzma.open(p, 'rt'))


a = {(p['h'], p['config'], r['face']): r for p in load(sys.argv[1]) for r in p['rows']
     if r['status'] == 'partial or multiple circular FINs'}
groups = defaultdict(lambda: {
    'status': Counter(), 'geometryRefusals': Counter(),
    'exactPartIds': set(), 'exactSaveCodes': set(), 'counts': Counter(),
})
for p in load(sys.argv[2]):
    t = groups[p['group']]
    for r in p['rows']:
        key = (p['h'], p['config'], r['face'])
        assert a.pop(key)
        t['status'][r['status']] += 1
        t['geometryRefusals'].update(r.get('flaws', []))
        if r['status'] != 'exact finite supports':
            continue
        t['exactPartIds'].add(p['h'])
        t['exactSaveCodes'].add(p['code'])
        c = t['counts']
        c['mixedFaces'] += any(l['types']['arc'] and l['types']['line'] for l in r['loops'])
        for l in r['loops']:
            c['rings'] += l['types']['ring']
            c['lines'] += l['types']['line']
            c['arcFins'] += l['types']['arc']
            c['mixedLoops'] += bool(l['types']['arc'] and l['types']['line'])
            assert len(l['directions']) == l['types']['arc']
            for z in l['directions']:
                a0, a1 = z['ifSimpleSweep'], z['ifReversedSimpleSweep']
                assert {'half': 'half', 'minor': 'major', 'major': 'minor'}[a0] == a1
                c[a0] += 1
assert not a
for g in groups.values():
    g['exactPartCount'] = len(g.pop('exactPartIds'))
    g['exactSaveCodes'] = sorted(g['exactSaveCodes'])
print(json.dumps(groups, indent=1, sort_keys=True))
