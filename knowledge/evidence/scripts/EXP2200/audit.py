from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json
import sys

s, rank = map(Path, sys.argv[1:])
r=rank.read_bytes()
prior=json.loads((s/'EXP2196/ledger.json').read_bytes())
assert sha256(r).hexdigest()==prior['rankSHA256']
idx=defaultdict(list)
for h,i,c,a,z,l,k,n,role in json.loads(r)['rows']:
    if role=='Config-N':idx[h,i].append((a,z,l,k,n))
old=defaultdict(list)
for e in (2186,2194):
    for h,i,a,z,*_ in json.loads((s/f'EXP{e}/proposal.json').read_bytes()):old[h,i].append((a,z))
P=json.loads((s/'EXP2198/proposal.json').read_bytes())
assert len(P)==2
for h,i,a,z,label,priorLabel,k,source in P:
    assert label=='configLiteralNaming.ownedNativeTripleLE32' and priorLabel=='outside' and z-a==12 and k in ('moEndFace3IntSurfIdRep_c','moFromSktEnt3IntSurfIdRep_c')
    assert isinstance(source[0],int) and len(source[1])==64
    g,=[r for r in idx[h,i] if r[0]<=a<z<=r[1]]
    assert g[1]<=g[-1]
    assert all(z<=x or y<=a for x,y in old[h,i]);old[h,i].append((a,z))
n=sum(z-a for _,_,a,z,*_ in P)
assert n==24
x=prior['offsetNamespaces'];x['extracted']-=n;x['ordinaryConfig']-=n
assert x==dict(extracted=6623925,ordinaryConfig=783047,resolvedFeatures=3693804,
                 staticExpanded=671,optionalLocalBodies=77832,optionalIntersectionData=70784)
print(json.dumps(dict(through=2200,added=[[2198,'Config-N',n]],offsetNamespaces=x,
                      rankSHA256=prior['rankSHA256']),sort_keys=True,separators=(',',':')))
