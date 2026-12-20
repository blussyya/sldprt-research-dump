"""Read a repeated two-point frame from independent RF streams."""
import base64
import hashlib
import json
import math
import re
import struct
import sys

def word(b,q):return struct.unpack_from('<H',b,q)[0]
def short(n):return 0x8000<=n<0xffff
def vec(b,q):return struct.unpack_from('<3d',b,q)

def frames(b):
    for m in re.finditer(bytes.fromhex('ffffffff0000'),b):
        q=m.start()-134;z=q+206
        if q<28 or z+6>len(b) or b[q+120:q+134]!=bytes(14) or b[q+194:q+202]!=bytes(8):continue
        if not all(short(word(b,q+t))for t in (140,142,168,202,204,206)):
            continue
        if word(b,q+142)!=word(b,q+168) or b[z+2:z+6]!=bytes.fromhex('02000000'):
            continue
        tag,ctx,fr,doc,owner,stamp=struct.unpack_from('<4H2I',b,q-28)
        suffix=struct.unpack_from('<3i',b,q-12)
        if not (short(tag) and ctx<0x7fff and short(fr) and 0<doc<32767 and owner>0 and
                720000000<=stamp<=2200000000 and (suffix[1],suffix[2])==(-1,0) and suffix[0]>0):
            continue
        pts=[vec(b,q+144),vec(b,q+170)]
        if not all(all(math.isfinite(w) and abs(w)<10 for w in p)for p in pts) or math.dist(*pts)<1e-8:
            continue
        yield q,z,owner,stamp,suffix

out=[]
parts=set()
streams=0
for line in sys.stdin:
    h,i,c,raw=json.loads(line)
    b=base64.b64decode(raw)
    parts.add(h);streams+=1
    d=hashlib.sha256(b).hexdigest()
    for q,z,owner,stamp,suffix in frames(b):
        out.append([h,i,c,q,z,owner,stamp,suffix,[],d])
print(json.dumps({'partsWithAnchor':len(parts),'streamsWithAnchor':streams,'candidates':sorted(out)},separators=(',',':')))
