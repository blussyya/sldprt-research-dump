"""Count guarded native conical bands, with separate exact equation refusals."""
from collections import Counter, defaultdict
import json
import lzma
import sys


groups = defaultdict(lambda: {'status': Counter(), 'exact': Counter(), 'failed': Counter(),
                              'parts': set(), 'codes': set()})
with lzma.open(sys.argv[1], 'rt') as f:
    rows = json.load(f)
seen = set()
for p in rows:
    a = groups[p['group']]
    for r in p['rows']:
        key = (p['h'], p['config'], r['face'])
        assert key not in seen
        seen.add(key)
        a['status'][r['status']] += 1
        if 'rings' not in r:
            continue
        assert not r['swappedAxialRolesPass'] and not r['reversedFaceSensePass']
        assert [r['rings'][r[k]]['winding'] for k in ('lowerOrdinal', 'upperOrdinal')] == [1, -1]
        q = [x['coneEquation'] for x in r['rings']]
        nbad = sum(not (x['signed'] and x['equal']) for x in q)
        if nbad:
            assert r['status'] == 'literal cone equation disagrees'
            a['failed'][f'{nbad} rings fail'] += 1
            a['failed']['failed ring at reference level'] += sum(
                x['atSchemaOrigin'] and not (x['signed'] and x['equal']) for x in q)
            a['failed']['failed band with sign disagreement'] += any(not x['signed'] for x in q)
        else:
            assert r['status'] == 'strict exact conical band'
            assert not any(b for x in q for b in x['shiftedRadiusPass'])
            assert not all(x['reverse'] for x in q)
            a['parts'].add(p['h'])
            a['codes'].add(p['code'])
            a['exact']['lower ring second'] += r['lowerOrdinal'] == 1
            a['exact']['rings with native vertex'] += sum(x['hasNativeSeamVertex'] for x in r['rings'])
            a['exact']['rings at reference level'] += sum(x['atSchemaOrigin'] for x in q)
assert len(seen) == 3036
for a in groups.values():
    a['parts'] = len(a['parts'])
    a['codes'] = sorted(a['codes'])
print(json.dumps(groups, sort_keys=True, indent=1))
