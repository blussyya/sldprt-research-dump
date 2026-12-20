"""Find bounded long RF transitions by their independently framed suffix."""
import base64
import hashlib
import json
import math
import re
import struct
import sys

sentinel=struct.pack('<2d',1e100,1e100)
def short(t):return 0x8000<=t<0xffff
def name(b,x):
    t,c,f,d,o,s=struct.unpack_from('<4H2I',b,x)
    return (o,s) if short(t) and c<0x7fff and short(f) and 0<d<0x7fff and o>0 and 720000000<=s<=2200000000 else None
rows=[];streams=0;parts=set()
for line in sys.stdin:
    h,i,c,buf=json.loads(line);b=base64.b64decode(buf);streams+=1;parts.add(h)
    for m in re.finditer(re.escape(sentinel),b):
        z=m.start()-22
        if z<116 or z+56>len(b) or b[z+38:z+40]!=bytes(2):continue
        tag,w0,w1,v=struct.unpack_from('<HIII',b,z)
        if not short(tag) or (w0,w1) not in ((1,0),(0xffffffff,0xffffffff)) or not 1<=v<=4096:continue
        n=name(b,z+40)
        if n is None:continue
        for width in (94,100):
            a=z-width;o=name(b,a-16)
            if not o or o!=n:continue
            one,tag,count=struct.unpack_from('<HHI',b,a+24)
            if one!=1 or not short(tag) or count!=1 or b[a+64:a+68]!=bytes.fromhex('01000000'):continue
            data=struct.unpack_from('<4d',b,a+32)
            if not all(math.isfinite(x) and abs(x)<100 for x in data) or not any(data[:3]):continue
            rows.append([h,i,a,z,*o,*n,hashlib.sha256(b).hexdigest(),tag])
print(json.dumps(dict(partsWithSentinel=len(parts),streamsWithSentinel=streams,rows=sorted(rows)),separators=(',',':')))
