"""Select only the corroborated six-byte child header inside each existing gap."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

s,proof,idx=map(Path,sys.argv[1:])
o=json.loads(proof.read_bytes())
assert o['counts']['sameSixBytesInEarlierLiteralRFParent']==o['counts']['independentRegistryJoins']==21
assert o['counts']['shiftedRFChildCopy']==o['counts']['shiftedBodyPass']==0
assert sha256(idx.read_bytes()).hexdigest()=='e7f840aa0f878beecce8cdd2683be6257da8bd645356f44218d6683227834e21'
base={(h,i,x,z)for h,i,c,x,z,*_ in json.loads(idx.read_bytes())['rows']}
windows={(h,i,u):(a,z) for h,i,c,a,z,u,*r in json.load(open(s/'EXP2036/original.json'))['rows']}
prior=defaultdict(list)
for e,f in ((1908,'delta.json.xz'),(1921,'delta.json'),(1934,'delta.json'),(1941,'delta.json'),(1946,'delta.json'),
            (1990,'delta.json'),(1991,'delta.json'),(1996,'delta.json'),(1998,'delta.json.xz'),(2004,'delta.json.xz'),
            (2008,'delta.json'),(2014,'delta.json'),(2021,'delta.json'),(2024,'delta.json'),(2033,'delta.json.xz'),
            (2034,'delta.json.xz'),(2036,'delta.json')):
    b=(s/f'EXP{e}'/f).read_bytes()
    for h,i,j,v in json.loads(lzma.decompress(b) if f.endswith('.xz') else b):
        if j is None:prior[h,i].extend((a,z)for a,z,*_ in v)
rows=[]
for h,i,c,cfg,u,offs,controls,*r in o['rows']:
    a,z=windows[h,i,u]
    assert (h,i,a,z) in base and c==9000 and not any(controls) and offs==[u+46,u+48,u+50,u+52]
    assert a<=offs[0]<offs[-1]<=z
    assert all(y<=offs[0] or offs[-1]<=x for x,y in prior[h[:8],i])
    K=['shortClassTag','pathHandleReference','documentNameHandleReference']
    rows.append([h[:8],i,None,[[x,y,'nestedExternalObject.'+k,2038,'outside']
                               for x,y,k in zip(offs[:-1],offs[1:],K,strict=True)]])
assert len({(h,i)for h,i,*_ in rows})==21 and sum(z-a for *_,v in rows for a,z,*_ in v)==126
print(json.dumps(sorted(rows),separators=(',',':')))
