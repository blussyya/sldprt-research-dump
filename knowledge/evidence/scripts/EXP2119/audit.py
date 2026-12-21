"""Audit changes to separate byte ledgers since EXP2095."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

S=Path(sys.argv[1])
pins={}
def load(n,name):
    f=S/f'EXP{n}'/name
    b=f.read_bytes();h=sha256(b).hexdigest()
    file=f.parent/'SHA256SUMS'
    if file.is_file():
        H={name:val for val,name in (z.split(maxsplit=1) for z in file.read_text().splitlines())}
        assert H[name]==h
    pins[f'EXP{n}/{name}']=h
    return lzma.decompress(b) if name.endswith('.xz') else b

base=json.loads(load(2095,'ledger.json'))['offsetNamespaces']
atlas=json.loads(load(186,'atlas.json.xz'))
roles={}
for h,meta in atlas.items():
    for i,(role,size,_) in enumerate(meta[4]):
        key=h[:8],i
        assert key not in roles
        roles[key]=role,size
Rf=Counter(); added=Counter(); bounds=defaultdict(list)
for n in (2114,2115):
    P=json.loads(load(n,'delta.json'))
    for h,i,j,slots in P:
        role,limit=roles[h[:8],i]
        assert j is None and role in ('Config-N','Config-N-ResolvedFeatures')
        for a,b,k,t,old in slots:
            assert old=='outside' and 0<=a<b<=limit and t==n
            assert all(b<=x or y<=a for x,y in bounds[h[:8],i])
            bounds[h[:8],i].append((a,b))
            Rf[role]+=b-a;added[n]+=b-a
assert added=={2114:123,2115:7884}
assert Rf=={'Config-N':7884,'Config-N-ResolvedFeatures':123}
[h,i,j,field],=json.loads(load(2110,'delta.json'))
assert (h,i,j,roles[h[:8],i][0])==('300f9732',13,0,'VisualStates__ZLB')
[a,b,k,t,old],=field
assert (a,b,t,old)==(3140,3152,2110,'outside')
static=b-a
[h,i,j,words],=json.loads(load(2107,'delta.json'))
assert (i,j)==(0,24)
R={(f,g,k):rows for f,g,k,rows in map(json.loads,load(2029,'residual.ndjson.xz').splitlines())}
priorWords={(f,g,k):p for f,g,k,p in json.loads(load(2084,'delta.json'))}
bytesOptional=0
for a,b,role,ex,old in words:
    assert b-a==8 and ex==2107 and old=='plain'
    [q]=[name for x,y,name,d in R[h,i,j] if x<=a<b<=y and d=='f']
    assert q=='INTERSECTION_DATA.values'
    assert all(y<=a or b<=x for x,y,*_ in priorWords.get((h,i,j),[]))
    bytesOptional+=b-a
assert bytesOptional==32
base.update(extracted=base['extracted']-sum(added.values()),
    resolvedFeatures=base['resolvedFeatures']-Rf['Config-N-ResolvedFeatures'],
    ordinaryConfig=base['ordinaryConfig']-Rf['Config-N'],
    staticExpanded=base['staticExpanded']-static,
    optionalLocalBodies=base['optionalLocalBodies']-bytesOptional,
    optionalIntersectionData=base['optionalIntersectionData']-bytesOptional)
assert base==dict(extracted=6647215,resolvedFeatures=3694441,ordinaryConfig=805700,
                 staticExpanded=671,optionalLocalBodies=77832,optionalIntersectionData=70784)
print(json.dumps(dict(through=2118,offsetNamespaces=base,extractedByExperiment=added,
                      optionalByExperiment={2107:32},staticByExperiment={2110:12},
                      inputs=pins),sort_keys=True,separators=(',',':')))
