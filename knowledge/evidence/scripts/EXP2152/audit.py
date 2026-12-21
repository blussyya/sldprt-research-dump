"""Audit changes to separate byte ledgers since EXP2139."""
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

base=json.loads(load(2139,'ledger.json'))['offsetNamespaces']
atlas=json.loads(load(186,'atlas.json.xz'))
roles={}
for h,meta in atlas.items():
    for i,(role,size,_) in enumerate(meta[4]):
        key=h[:8],i
        assert key not in roles
        roles[key]=role,size
Rf=Counter(); added=Counter(); bounds=defaultdict(list)
for n in (2143,2144):
    P=json.loads(load(n,'delta.json'))
    for h,i,j,slots in P:
        role,limit=roles[h[:8],i]
        assert j is None and role in ('Config-N','Config-N-ResolvedFeatures')
        for a,b,k,t,old in slots:
            assert old=='outside' and 0<=a<b<=limit and t==n
            assert all(b<=x or y<=a for x,y in bounds[h[:8],i])
            bounds[h[:8],i].append((a,b))
            Rf[role]+=b-a;added[n]+=b-a
assert added=={2143:18,2144:880}
assert Rf=={'Config-N-ResolvedFeatures':18,'Config-N':880}
base.update(extracted=base['extracted']-sum(added.values()),
            resolvedFeatures=base['resolvedFeatures']-Rf['Config-N-ResolvedFeatures'],
            ordinaryConfig=base['ordinaryConfig']-Rf['Config-N'])
assert base==dict(extracted=6642667,resolvedFeatures=3693972,ordinaryConfig=801621,
                 staticExpanded=671,optionalLocalBodies=77832,optionalIntersectionData=70784)
print(json.dumps(dict(through=2152,offsetNamespaces=base,extractedByExperiment=added,
                      inputs=pins),sort_keys=True,separators=(',',':')))
