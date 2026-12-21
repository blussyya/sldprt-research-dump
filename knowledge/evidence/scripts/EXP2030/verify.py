from collections import Counter
import json,lzma,sys
from pathlib import Path

S=Path(sys.argv[1])
rows=json.load(sys.stdin)
def load(e,f):
    return json.load(lzma.open(S/f'EXP{e}'/f,'rt'))
old=load(1763,'original-proof.json.xz')
first=load(1853,'detail-proof.xz')['frames']
joined={}; counts=Counter()
for a,b,c in zip(rows,old,first,strict=True):
    for k in ('h','code','config','stream','frame','streamDigest','expandedDigest','bytes'):
        assert a[k]==b[k]==c[k], (k,a[k],b[k],c[k])
    got=a['counts']
    for k,x in [('null','next literal null'),('localTyped','next typed ATTRIB_DEF'),('unresolved','next typed unresolved')]:
        assert got.get(k,0)==b['counts'].get(x,0)
    assert a['localTyped']==[r[:4] for r in c['rows'] if r[4]=='localTyped']
    assert not a['accepted'] and not a['negatives']
    counts.update(got)
    k=(a['h'],a['config'])
    v=[a[x] for x in ('mode','digest','ordinaryStream','ordinaryHead','stages')]
    assert k not in joined or v==joined[k]
    joined[k]=v
assert len(rows)==289 and len(joined)==41
stages=Counter((v[0],r[1],r[2],r[6]) for v in joined.values() for r in v[-1])
summary=dict(directNextCounts=counts,exactScopes=Counter(v[0] for v in joined.values()),
             stageClasses=sorted([*k,v] for k,v in stages.items()),
             shiftedWorldRootControls=sum(len(r[7] or []) for v in joined.values() for r in v[-1]),
             definitionSizeHistogram=sorted(Counter((r[2],r[4]) for v in joined.values() for r in v[-1]).items()),
             comparativeHistoricalMatches=sum(len(a['accepted']) for a in rows))
print(json.dumps(dict(summary=summary,frames=rows),sort_keys=True,separators=(',',':')))
