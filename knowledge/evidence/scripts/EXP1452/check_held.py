"""Check the literal packet and geometric relationships in independent streams."""
import base64
import json
import math
import re
import struct
import sys
from collections import Counter

tag=bytes.fromhex('ffff01000f00')+b'moCThreadData_c'
name=b'\xff\xfe\xff\x02D\x001\x00'
stats=Counter()
rows=[]
for line in sys.stdin:
    h,i,c,raw=json.loads(line)
    b=base64.b64decode(raw)
    for s in re.finditer(re.escape(tag),b):
        a=s.start()
        if a+295>len(b):
            stats['truncated']+=1
            continue
        stats['literal']+=1
        f=lambda k:struct.unpack_from('<d',b,a+k)[0]
        points=[struct.unpack_from('<3d',b,a+k)for k in (70,94,118,142)]
        if not all(math.isfinite(x)for p in points for x in p):
            stats['nonfinite']+=1
            continue
        p,q,r,t=points
        unique=0<f(62)<100 and 0<f(190)<100
        checks=[unique and abs(math.dist(p,q)-f(62))<=1e-9,
                unique and abs(math.dist(p,r)-f(190))<=1e-9,
                r==t,
                f(42)==f(287) and 0<f(42)<100]
        joined=[]
        for m in re.finditer(re.escape(name),b[a+295:a+1100]):
            k=a+295+m.start()
            if k+38<len(b) and b[k+16:k+20]==bytes([255])*4 and b[k+20:k+30]==bytes(10) and struct.unpack_from('<d',b,k+30)[0]==f(42):
                joined.append(k+30)
        stats['geometry']+=all(checks[:3])
        stats['parameter']+=checks[3] and len(joined)==1
        rows.append([h,i,c,a,checks,joined])
print(json.dumps(dict(stats=stats,rows=sorted(rows)),separators=(',',':')))
