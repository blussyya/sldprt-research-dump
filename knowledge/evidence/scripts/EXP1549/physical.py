"""Verify the ordinary CMgr and Config streams from their physical ranges."""
import base64
import hashlib
import json
import lzma
from pathlib import Path
import re
import sys
import zlib

S,ROOT,SCOPE=map(Path,sys.argv[1:])
rows=json.load(SCOPE.open())['rows']
wanted={h for h,c,i,a,z in rows}
D={}
for line in sys.stdin:
    h,c,rr=json.loads(line)
    D[h]=[(i,re.sub(r'^Contents/','',n),base64.b64decode(x))
        for i,n,x in rr if re.fullmatch(r'(?:Contents/)?(?:CMgr|Config-\d+)',n)]
assert set(D)==wanted
A=json.load(lzma.open(S/'EXP186/atlas.json.xz'))
out=[]
def extract(raw,spans,i,size):
    chunks=[]
    for a,z,k,*rest in spans:
        if not rest or rest[0]!=i:continue
        if k=='deflate':chunks.append((0,zlib.decompress(raw[a:z],-15)))
        elif k in ('stream','miniStream'):chunks.append((rest[1],raw[a:z]))
    b=bytearray()
    for p,x in sorted(chunks):
        assert len(b)==p
        b.extend(x)
    assert len(b)==size
    return b
for f in ROOT.rglob('*'):
    if f.suffix.lower()!='.sldprt' or 'not-a-part' in f.parts:continue
    raw=f.read_bytes();h=hashlib.sha256(raw).hexdigest()
    if h not in D:continue
    c,_,_,spans,T=A[h]
    for i,n,b in D.pop(h):
        k,size,_=T[i]
        assert k==('CMgr'if n=='CMgr' else 'Config-N')
        assert extract(raw,spans,i,size)==b
        out.append([h,c,i,n,size,hashlib.sha256(b).hexdigest()])
assert not D
print(json.dumps(sorted(out),separators=(',',':')))
