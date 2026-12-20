"""Check the three early archive streams against their physical range map."""
import hashlib
import json
import lzma
from pathlib import Path
import sys
import zlib

S,O,P=map(Path,sys.argv[1:])
r={x['h']:x for x in json.load(P.open())['docs']}
a=json.load(lzma.open(S/'EXP186/atlas.json.xz'))
out=[]
for f in O.rglob('*'):
    if f.suffix.lower()!='.sldprt' or 'not-a-part' in f.parts:continue
    raw=f.read_bytes()
    h=hashlib.sha256(raw).hexdigest()
    if h not in r:continue
    x=r.pop(h);i=x['stream']
    c,_,_,spans,streams=a[h]
    assert c==x['code']
    k,n,_=streams[i];assert k==('Definition'if c==629 else 'Config-N')
    b=bytearray()
    chunks=[]
    for p,z,k,*rest in spans:
        if not rest or rest[0]!=i:continue
        if k=='deflate':chunks.append((0,zlib.decompress(raw[p:z],-15)))
        elif k in ('stream','miniStream'):chunks.append((rest[1],raw[p:z]))
    for at,z in sorted(chunks):
        assert at==len(b)
        b.extend(z)
    digest=hashlib.sha256(b).hexdigest()
    assert len(b)==n and digest==x['streamSha']
    out.append([h,c,i,n,digest])
assert not r
print(json.dumps(sorted(out),separators=(',',':')))
