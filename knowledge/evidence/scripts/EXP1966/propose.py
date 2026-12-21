from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

p=Path(sys.argv[1])
r=json.load(open(sys.argv[2]))
e1961=Path(sys.argv[3]) if len(sys.argv)>3 else p/'EXP1961/delta.json'
before=lzma.decompress((p/'EXP1933/residual.ndjson.xz').read_bytes())
assert sha256(before).hexdigest()=='676272bd3ad4bd596fb6aa339713ebd041213af279ca523ac338991f610ffe64'
files=[(p/'EXP1955/delta.json','f47e64a8d5b4f6ce305c20aaa4762d8c1bbc1408cd8789b62cd5cc78dfffc5e0'),
       (p/'EXP1956/delta.json','902936e05bb1659b19d06aa0ea34ba3736b92d82f9499d32a3d136b87b9ae5a8'),
       (p/'EXP1957/delta.json.xz','fa9361833c0643c11ee888245d78baa64aeaa5eb6e3d8d189f94adf56615a19b'),
       (e1961,'df66685e5c57ca6baa3de434c1da6994266d16b5aedbb20dca2c74d769823901')]
base={(h,i,j):v for h,i,j,v in map(json.loads,before.splitlines())}
assert len(base)==289 and sum(y-x for v in base.values() for x,y,*_ in v)==88096
others=[]
for file,digest in files:
    b=file.read_bytes()
    assert sha256(b).hexdigest()==digest
    others.append({(h,i,j):v for h,i,j,v in json.loads(lzma.decompress(b) if file.suffix=='.xz' else b)})
fields={
 'attachedPairedNullVertexNoSuccessor':'localFin.attachedVertexlessLiteralNullSuccessor',
 'unloopedPairedNullVertexNoSuccessor':'localFin.unloopedVertexlessLiteralNullSuccessor',
}
delta={}
for h,i,j,cfg,code,digest,a,z,role,scope,controls in r['rows']:
    k=h[:8],i,j
    x,=[v for v in base[h,i,j] if v[0]<z and a<v[1]]
    assert x==[a,z,'FIN.next_at_vx','p'] and z-a==2
    for m in others:
        assert not any(l<z and a<u for l,u,*_ in m.get(k,[]))
    delta.setdefault(k,[]).append([a,z,fields[role],1966,'plain'])
out=[[*k,sorted(v)] for k,v in sorted(delta.items())]
assert sum(z-a for *_,v in out for a,z,*_ in v)==1124
assert all(a[1]<=b[0] for *_,v in out for a,b in zip(v,v[1:]))
print(json.dumps(out,separators=(',',':')))
