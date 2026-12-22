from collections import Counter
import json
from pathlib import Path
import sys

read = lambda p: json.loads(Path(p).read_bytes())
a, b = map(read, sys.argv[1:])
assert len(a) == len(b) == 18
rows = []
counts = Counter()
shapes = Counter()
for x, y in zip(a, b):
    assert x['h'] == y['h'] and x['targets'] == y['targets']
    r = x['slots'] + y['slots']
    assert len({(z['edge'], z['fin']) for z in r}) == len(r) == x['expected'] + x['expectedOverlap']
    assert sum(z['cellExcludes'] for z in r) == x['expected']
    h = x['h']
    role = x['role']
    if role == 'positive':
        t, = x['targets']
        f = t['roles']
        assert f['tolerantShape'] and f['edgeTolerance'][0] == 'positive' and f['edgeTolerance'][2] == '3e4ad7f299e00000'
        assert all(v[0] == 'positive' and v[2] == f['edgeTolerance'][2] for v in t['bothVertex'])
        counts['knownTolerantControls'] += 1
    else:
        assert not x['targets'] and r
        counts['screenedFiles'] += 1
        counts['literalMismatchFinUses'] += len(r)
        counts['strictlyExcludedFinUses'] += sum(z['cellExcludes'] for z in r)
        counts['hasStrictRegularEdgeWithoutLocalPrecision'] += any(z['cellExcludes'] and z['regularNoLocalPrecision'] for z in r)
        counts['hasRegularEdgeWithoutLocalPrecision'] += any(z['regularNoLocalPrecision'] for z in r)
        counts['regularEdgeWithoutLocalPrecisionUses'] += sum(z['regularNoLocalPrecision'] for z in r)
        counts['strictRegularEdgeWithoutLocalPrecisionUses'] += sum(z['cellExcludes'] and z['regularNoLocalPrecision'] for z in r)
        counts['tolerantShapeUses'] += sum(z['tolerantShape'] for z in r)
        counts['tolerantShapeStrictUses'] += sum(z['tolerantShape'] and z['cellExcludes'] for z in r)
        counts['tolerantShapeUsesAboveVertexNumber'] += sum(z['tolerantShape'] and z['vertexWordCompare'] == 1 for z in r)
        counts['tolerantShapeUsesEqualVertexNumber'] += sum(z['tolerantShape'] and z['vertexWordCompare'] == 0 for z in r)
        counts['tolerantShapeUsesBelowVertexNumber'] += sum(z['tolerantShape'] and z['vertexWordCompare'] == -1 for z in r)
        counts['tolerantShapeUsesWithoutPositiveVertexNumber'] += sum(z['tolerantShape'] and z['vertexWordCompare'] is None for z in r)
        counts['usesBelowPositiveBodyNumber'] += sum(z['bodyWordCompare'] == -1 for z in r)
        counts['usesAtPositiveBodyNumber'] += sum(z['bodyWordCompare'] == 0 for z in r)
        counts['usesAbovePositiveBodyNumber'] += sum(z['bodyWordCompare'] == 1 for z in r)
        counts['usesWithoutPositiveBodyNumber'] += sum(z['bodyWordCompare'] is None for z in r)
        for z in r:
            shapes['/'.join([z['primary'],*sorted(z['auxiliaries'])])] += 1
    rows.append({k:x[k] for k in ('h','group','code','config','role')} | {'mismatchingUses': sorted(r, key=lambda z:(z['edge'],z['fin'])), 'controls': x['targets']})
print(json.dumps(dict(counts=counts,shapes=shapes,rows=rows), sort_keys=True,separators=(',', ':')))
