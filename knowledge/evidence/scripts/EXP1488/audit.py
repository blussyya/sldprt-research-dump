"""Check the frozen native scope and individual finite EDGE joins."""
from collections import Counter
import json
import lzma
from pathlib import Path
import sys


def read(name):
    p = Path(name)
    return json.loads(lzma.open(p, 'rt').read() if p.suffix == '.xz' else p.read_text())


keys, d = map(read, sys.argv[1:3])
assert not (d['missingGraphs'] or d['witnessMismatches'] or d['unjoinedPins'])
assert len(keys) == len({tuple(r[:3]) for r in keys})
statuses = Counter(r[-1] for r in keys)
assert statuses == {'finite_1nm': 3034, 'closed_full_edge': 203, 'partial_prefix': 23,
                    'finite_vertex_over_1nm': 7, 'finite_chart_order_refusal': 3}
rows = d['rows']
assert len(rows) == 1214
grp = {r['h']: r['group'] for r in rows}
families = Counter((g, f, c) for h,e,f,t,n,c in keys for g in [grp[h]])
out = {'families':sorted([*k,v] for k,v in families.items()), 'status':dict(sorted(statuses.items()))}
rep = {}
for g,N,E,F in [('original',215,58052,23006),('net',999,84655,38342)]:
    r=[x for x in rows if x['group']==g]
    assert (len(r),sum(x['nativeEdges'] for x in r),sum(x['nativeFaces'] for x in r))==(N,E,F)
    flags=Counter()
    for x in r:
        flags.update(x['flags'])
    rep[g]={'flags':dict(sorted(flags.items())), 'parts':N, 'edges':E, 'faces':F,
            'multiple_configs':sum((x['configCount'] or 0)>1 for x in r)}
out['representation']=rep
print(json.dumps(out, sort_keys=True, indent=1))
