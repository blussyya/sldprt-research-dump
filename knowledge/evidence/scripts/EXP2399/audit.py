from collections import defaultdict
from hashlib import sha256
import json,sys
from pathlib import Path

s,d,r=map(Path,sys.argv[1:4])
load=lambda p:json.loads(p.read_bytes())
R={(h,i,a,z):(c,l1,l2) for h,i,c,a,z,l1,l2,_,k in load(r)['rows'] if k=='Config-N-ResolvedFeatures'}
u=defaultdict(list)
ledgers=(2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395)
for n,k,f in ((2181,'delta','delta-and-ledger.json'),*((n,'extractedDelta','ledger.json') for n in ledgers)):
    p=s/f'EXP{n}'/f
    if n in (2392,2395) and not p.exists():p=Path(sys.argv[4 if n==2392 else 5])
    D=load(p)
    if n in (2392,2395):assert D['through']==n and D['rankSHA256']==sha256(r.read_bytes()).hexdigest()
    if n==2392:prior=sha256(p.read_bytes()).hexdigest()
    if n==2395:assert D['priorLedgerSHA256']==prior
    for h,i,j,rows in D[k]:
        assert j is None
        u[h,i].extend((a,z) for a,z,*_ in rows)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262,2286,2294):
    for h,i,a,z,*_ in load(s/f'EXP{n}'/'proposal.json'):
        u[h,i].append((a,z))
o=load(d/'original.json')
P=[]
for q in o['rows']:
    h,i,a,z,c=(q[k] for k in ('h','i','a','z','c'))
    if len(q['eligiblePairs'])!=1:continue
    assert q['strictLeft'] and q['eligiblePairs']==[q['stored']] and all(len(v)==1 for v in q['inferredLengths'])
    assert all(not any(v) for v in q['shifted'])
    l=['copiedNamingLink.savedSecond','parameterRelease.savedRelease']
    assert R[h,i,a,z]==(c,*l) and c==9000
    for p in (q['p']+10,q['q']+10):
        assert a<=p<p+4<=z and not any(p<e and v<p+4 for v,e in u[h,i])
        u[h,i].append((p,p+4))
        P.append([h,i,p,p+4,'pairedReleaseList.elementCountLE32','outside',a,z,*l,q['rfDigest']])
assert len(P)==108 and sorted(P)==o['proposal']
print(json.dumps(sorted(P),separators=(',',':')))
