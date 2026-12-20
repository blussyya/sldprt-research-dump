"""Test literal FromEndSpec bodies against the shorter gap form."""
import collections as C
import hashlib
import json
import lzma
from pathlib import Path
import re
import struct
import sys
import zlib

S,ROOT,SCOPE=map(Path,sys.argv[1:4])
A=json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes()))
L=struct.pack('<3H',65535,1,15)+b'moFromEndSpec_c'
d=C.defaultdict(list)
for r in json.loads(SCOPE.read_bytes()):
    if (r['left'],r['right'])==('parameterDisplayTail.emptyCString','feature.name'):
        for h,i,c,a,z in r['rows']:
            if z-a in (170,189):d[h].append((i,c,a,z))
stats=C.defaultdict(C.Counter)
out=[]
for p in ROOT.rglob('*'):
    if p.suffix.lower()!='.sldprt' or 'not-a-part' in p.parts or '.git' in p.parts:continue
    b=p.read_bytes();h=hashlib.sha256(b).hexdigest()
    for i,c,a,z in d.pop(h,[]):
        chunks=[]
        for x,y,k,*r in A[h][3]:
            if r and r[0]==i and k in ('deflate','stream','miniStream'):
                chunks.append((0 if k=='deflate' else r[1],zlib.decompress(b[x:y],-15) if k=='deflate' else b[x:y]))
        v=b''.join(q for _,q in sorted(chunks));n=z-a;t=stats[n];t['rows']+=1
        assert len(v)==A[h][4][i][1] and v[a-4:a]==b'\xff\xfe\xff\0'
        q=a+130
        b0=q+(len(L) if n==189 else 2)
        t['literal']+=v.startswith(L,q)
        t['short']+=0x8000<=struct.unpack_from('<H',v,q)[0]<65535
        t['followingNameShape']+=v[z+2:z+5]==b'\xff\xfe\xff'
        t['outerClassBeforeNodeTag']+=0x8000<=struct.unpack_from('<H',v,z-2)[0]<65535 and 0x8000<=struct.unpack_from('<H',v,z)[0]<65535
        t['alternateWidths']+=sum(0x8000<=struct.unpack_from('<H',v,b0+k)[0]<65535 and v[b0+k+4:b0+k+7]==b'\xff\xfe\xff' for k in (32,34,38,40))
        t['zeroPrefix']+=v[a:a+56]==bytes(56)
        t['negativeControl505']+=v[a+12:a+16]==b'\x02\0\x01\0' and v[a+88:a+92]==b'\xff\xfe\xff\0'
        prior=[m.end() for m in re.finditer(re.escape(L),v[:q])]
        t['earlierLiteral']+=bool(prior)
        copies=[x for x in prior if v[x:x+34]==v[b0:b0+34]]
        t['earlier34ByteCopy']+=bool(copies)
        t['earlier32ByteCopy']+=any(v[x:x+32]==v[b0:b0+32] for x in prior)
        t['nonzeroEarlier34ByteCopy']+=bool(copies) and any(v[b0:b0+28])
        t['shiftLiteral']+=sum(v.startswith(L,q+s) for s in (-4,-2,2,4))
        t['shiftCopy']+=sum(any(v[x:x+34]==v[b0+s:b0+s+34] for x in prior) for s in (-4,-2,2,4))
        out.append([h,i,c,a,z,b0,copies])
assert not d
print(json.dumps(dict(counts=stats,rows=sorted(out)),separators=(',',':')))
