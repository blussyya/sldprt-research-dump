from collections import Counter
from hashlib import sha256
import json,lzma,sys

raw=json.load(sys.stdin)
base=json.load(lzma.open(sys.argv[1]))
cohort=json.load(lzma.open(sys.argv[2]))['rows']
idx={(r[0],r[3],r[4],r[5],tuple(r[6:9])):r for r in cohort}
assert len(idx)==len(cohort)
C=Counter()
D=Counter()
G=Counter()
checks=Counter()
seen=set()
rows=[]
for x,y in zip(raw,base,strict=True):
    a=x.pop('metadata')
    assert x==y and len(a)==len(y['associations'])
    h,i,j,d=(x[k] for k in ('h','stream','frame','expandedDigest'))
    for z,r in zip(a,y['associations'],strict=True):
        assert z[:3]==r[:3] and z[3:5]==r[-2][1:]
        form=z[3][1]; self_int=z[4][1]; geom=z[5]; p=r[6]
        C[f'{form}:{self_int}']+=1
        D[f'{form}:{geom}']+=1
        checks.update(z[6])
        key=(h,i,j,d,tuple(z[:3]))
        if key in idx:
            q=idx[key]
            assert r[6]==1 and q[9:11]==z[4]
            kind=q[-2]
            G[f'{form}:{self_int}:{geom}:{kind}']+=1
            seen.add(key)
        del z[-1]
    if a:rows.append([h,i,j,d,a])
assert len(seen)==len(cohort)
assert sum(C.values())==(4037 if sys.argv[3]=='original' else 2420)
assert not checks['compound']
print(json.dumps({'codes':dict(sorted(C.items())),'controlHull':dict(sorted(D.items())),
                  'degreeOneJoin':dict(sorted(G.items())),'controls':dict(checks),'frames':rows},
                 separators=(',',':')))
