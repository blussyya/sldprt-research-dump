"""Check a bounded RF projection middle against its geometry anchors."""
import base64
from collections import Counter, defaultdict
import hashlib
import json
import lzma
import math
from pathlib import Path
import re
import struct
import sys
import zlib

END=bytes.fromhex('08000000100000000100000001000000')
EMPTY=bytes.fromhex('fffeff00')
def vec(b,q):return struct.unpack_from('<3d',b,q)
def f(b,q):return struct.unpack_from('<d',b,q)[0]
def unit(v):return abs(math.hypot(*v)-1)<1e-12

def projection(b,q):
    if q<0 or q+310>len(b) or not b.startswith(END,q+282) or not b.startswith(EMPTY,q+306):
        return None
    if f(b,q+40)!=0 or f(b,q+48)!=-1 or not unit(vec(b,q)) or not unit(vec(b,q+194)):
        return None
    if b[q+56:q+80]!=b[q+80:q+104] or b[q+104:q+128]!=b[q+128:q+152]:
        return None
    d=[y-x for x,y in zip(vec(b,q+56),vec(b,q+104))]
    if not all(math.isfinite(x)for x in d) or not math.hypot(*d)>1e-12:
        return None
    r=abs(abs(sum(x*y for x,y in zip(d,vec(b,q+194))))-f(b,q+274))
    return r if r<=1e-9 else None

def middle(b,q):
    a=q+218
    return [b[a:a+28]==bytes(28), b[a+36:a+44]==bytes(8),
            b[a+44:a+48]==EMPTY, b[a+48:a+52]==bytes(4), b[a+52:a+56]==bytes([255])*4]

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

matched=[];misses=[];flags=Counter()
def check(h,i,c,b,q,err,sha):
    a=q+218;s=middle(b,q)
    if all(s):
        x=struct.unpack_from('<4H',b,a+28)
        flags[x]+=1
        matched.append([h,i,c,a,a+56,err,sha])
    else:
        misses.append([h,i,c,a,s,sha])

if sys.argv[1]=='net':
    for line in sys.stdin:
        h,i,c,p=json.loads(line);b=base64.b64decode(p);sha=hashlib.sha256(b).hexdigest()
        for m in re.finditer(END,b):
            q=m.start()-282
            r=projection(b,q)
            if r is not None:check(h,i,c,b,q,r,sha)
else:
    S,ROOT,CENSUS=map(Path,sys.argv[2:])
    atlas=json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes()))
    group=next(r for r in json.loads(CENSUS.read_text()) if
               (r['left'],r['right'])==('dimensionGap.projectionDirection','dimensionGap.projectedLengthMetres'))
    scope=defaultdict(lambda:defaultdict(list))
    for h,i,c,a,z in group['rows']:
        scope[h][i].append((a,z))
    for p in sorted(ROOT.rglob('*')):
        if p.suffix.lower()!='.sldprt' or 'not-a-part'in p.parts or '.git'in p.parts:continue
        raw=p.read_bytes();h=hashlib.sha256(raw).hexdigest();sc=scope.pop(h,None)
        if not sc:continue
        c,_,_,spans,table=atlas[h]
        for i,rows in sc.items():
            assert table[i][0]=='Config-N-ResolvedFeatures'
            b=extract(raw,spans,i,table[i][1]);sha=hashlib.sha256(b).hexdigest()
            for a,z in rows:
                q=a-218
                assert z-a==56 and (r:=projection(b,q)) is not None
                assert not any(projection(b,q+d)is not None for d in (-4,-2,2,4))
                check(h,i,c,b,q,r,sha)
    assert not scope and len(matched)+len(misses)==group['n']
print(json.dumps(dict(matched=len(matched),misses=sorted(misses),flags=sorted(flags.items()),
    parts=len({r[0]for r in matched}),codes=sorted({r[2]for r in matched}),
    maxErrorMetres=max(r[5]for r in matched),records=sorted(matched)),separators=(',',':')))
