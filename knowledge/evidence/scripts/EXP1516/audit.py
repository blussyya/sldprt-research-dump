from collections import Counter
import json
import lzma
from pathlib import Path
import sys


def read(name):
    p=Path(name)
    return json.loads(lzma.open(p,'rt').read() if p.suffix=='.xz' else p.read_text())


p, q=map(read,sys.argv[1:3])
P={(f['h'],r['face']):(f,r) for f in p for r in f['rows']}
Q={(f['h'],r['face']):(f,r) for f in q for r in f['rows'] if r['status'].startswith('closed')}
assert len(P)==3762 and P.keys()==Q.keys()
status=Counter()
out=Counter()
controls=Counter()
total=Counter()
for k,(f,r) in P.items():
    F,R=Q[k]
    assert f['config']==F['config'] and r['surface']==R['surface'] and r['outerOrdinal']==R['outerOrdinal']
    assert r['chainDigests']==[l['chainDigest'] for l in R['loops']]
    c=r['contain'];status[c['status']]+=1
    if c['status']!='strict geometric containment':continue
    out[(f['group'],c['outer'])]+=1
    controls.update(c.get(k) for k in ('reversedRoleControl','reversedDirectionControl') if k in c)
    for k in ('holes','containmentTests','disjointTests','convexityTests'):total[k]+=c[k]
assert status=={'strict geometric containment':2320,'not exactly coplanar':880,
                'not exact native curve placement':527,'noncircular hole outside scope':20,
                'outer polygon not strictly convex':15}
assert out=={('original','circle'):148,('original','polygon'):61,('net','circle'):1817,('net','polygon'):294}
assert controls=={'circle not strictly contained':1937,'outer polygon not strictly convex':355}
assert total=={'holes':3230,'containmentTests':6718,'disjointTests':5973,'convexityTests':2984}
print('2,320 exact contained planar regions; 3,230 disjoint, strictly internal circular holes.')
