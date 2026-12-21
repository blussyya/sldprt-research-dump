from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

p=Path(sys.argv[1])
q=json.load(open(sys.argv[2]))
prior=lzma.decompress((p/'EXP1933/residual.ndjson.xz').read_bytes())
assert sha256(prior).hexdigest()=='676272bd3ad4bd596fb6aa339713ebd041213af279ca523ac338991f610ffe64'
a=(p/'EXP1955/delta.json').read_bytes()
b=(p/'EXP1957/delta.json.xz').read_bytes()
assert sha256(a).hexdigest()=='f47e64a8d5b4f6ce305c20aaa4762d8c1bbc1408cd8789b62cd5cc78dfffc5e0'
assert sha256(b).hexdigest()=='fa9361833c0643c11ee888245d78baa64aeaa5eb6e3d8d189f94adf56615a19b'
before={(h[:8],i,j):ranges for h,i,j,ranges in map(json.loads,prior.splitlines())}
assert len(before)==289 and sum(y-x for r in before.values() for x,y,*_ in r)==88096
others=[{(h,i,j):ranges for h,i,j,ranges in json.loads(v)} for v in [a,lzma.decompress(b)]]
out={}
for h,i,j,x,y,curve,surf,prof,slot,row in q['proposedHalfOpenWords']:
    k=h[:8],i,j
    assert y==x+8 and slot in (0,1)
    hits=[item for item in before[k] if item[0]<y and x<item[1]]
    assert len(hits)==1 and hits[0][0]<=x<y<=hits[0][1] and hits[0][2:]==['INTERSECTION_DATA.values','f']
    assert all(not any(v<y and x<w for v,w,*_ in other.get(k,[])) for other in others)
    out.setdefault(k,[]).append([x,y,'intersectionData.sampledSweptTravelVBE64',1956,'plain'])
assert len(out)==1
result=[[*k,sorted(v)] for k,v in sorted(out.items())]
assert sum(y-x for *_,ss in result for x,y,*_ in ss)==48
assert all(u[1]<=v[0] for u,v in zip(result[0][-1],result[0][-1][1:]))
print(json.dumps(result,separators=(',',':')))
