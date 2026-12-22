from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json
import sys

S,E,R=map(Path,sys.argv[1:])
read=lambda p:json.loads(p.read_bytes())
P=S/'EXP2408/ledger.json'
old=read(P)
base=old['offsetNamespaces']
D=sha256(R.read_bytes()).hexdigest()
assert old['through']==2408 and old['rankSHA256']==D
kind='Config-N-ResolvedFeatures'
bounds={(h,i,a,z):(c,n) for h,i,c,a,z,l,r,n,k in read(R)['rows']
        if (l,r,k)==('topologyReference.namingSavedSecond','topologyReference.shortTag',kind)}
patch=defaultdict(list)
seen=set()
for h,i,p,q,field,state,a,z,rf in read(E/'proposal.json'):
    assert h.startswith('118a3cb0') and bounds[h,i,a,z][0]==9000
    assert a+4==p and p+16==q and z-a==42 and q<z<=bounds[h,i,a,z][1]
    assert field=='topologyNamingRecord.exactSavedBitsRepeat' and state=='outside' and len(rf)==64
    assert (h,i,p,q) not in seen
    seen.add((h,i,p,q))
    patch[h,i].append([p,q,field,2414,'plain'])
for spans in patch.values():
    rr=sorted(spans)
    assert all(x[1]<=y[0] for x,y in zip(rr,rr[1:]))
assert len(seen)==100
rows=[[h,i,None,sorted(rr)] for (h,i),rr in sorted(patch.items())]
count=sum(q-p for *_,rr in rows for p,q,*_ in rr)
assert count==1600 and base['extracted']==6616466 and base['resolvedFeatures']==3688858
after={**base,'extracted':base['extracted']-count,'resolvedFeatures':base['resolvedFeatures']-count}
print(json.dumps(dict(through=2417,offsetNamespaces=after,extractedDelta=rows,rankSHA256=D,
                      priorLedgerSHA256=sha256(P.read_bytes()).hexdigest()),sort_keys=True,separators=(',',':')))
