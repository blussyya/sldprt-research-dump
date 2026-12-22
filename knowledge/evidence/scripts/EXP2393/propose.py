from collections import defaultdict,Counter
from hashlib import sha256
import json,sys
from pathlib import Path

s,d,r=map(Path,sys.argv[1:4])
load=lambda p:json.loads(p.read_bytes())
rank={(h,i,a,z):(c,x,y) for h,i,c,a,z,x,y,_,k in load(r)['rows'] if k=='Config-N-ResolvedFeatures'}
orig=load(d/'original.json')
u=defaultdict(list)
for n,k,f in ((2181,'delta','delta-and-ledger.json'),*((n,'extractedDelta','ledger.json') for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392))):
    p=s/f'EXP{n}'/f
    if n==2392 and not p.exists():p=Path(sys.argv[4])
    D=load(p)
    if n==2392:assert D['through']==2392 and D['rankSHA256']==sha256(r.read_bytes()).hexdigest()
    for h,i,j,rows in D[k]:
        assert j is None
        u[h,i].extend((a,z) for a,z,*_ in rows)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262,2286,2294):
    for h,i,a,z,*_ in load(s/f'EXP{n}'/'proposal.json'):
        u[h,i].append((a,z))
p=[]
for h,i,c,a,z,E,A,M,old,copies,H in orig['rows']:
    if len(A)!=1 or A!=M:continue
    x,y,t,k,n=A[0]
    assert E==[[t,'short']] and k=='short' and n==1 and not old and not copies
    assert y==x+8 and t==y+12 and z==t+12 and z-a==66 and x==a+34
    assert rank[h,i,a,z]==(c,'copiedNamingLink.savedSecond','topologyReference.shortTag')
    assert not any(x<b and v<x+4 for v,b in u[h,i])
    p.append([h,i,x,x+4,'topologyPreReferenceList.elementCountLE32','outside',a,z,H])
assert len(p)==3
print(json.dumps(sorted(p),separators=(',',':')))
