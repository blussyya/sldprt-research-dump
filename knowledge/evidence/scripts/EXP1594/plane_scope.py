"""Read a bounded plane pose between two stamped short naming links."""
from collections import Counter
import base64
from hashlib import sha256
import json
import math
import re
import struct
import sys

mode = sys.argv[1]
W = {(h,i,a,z) for group in json.load(open(sys.argv[2]))
     if (group["left"],group["right"])==("copiedNamingLink.savedSecond","copiedNamingLink.shortTag")
     for h,i,c,a,z in group["rows"]}
lead = struct.pack("<4d",-1,1,1,-1)
sent = struct.pack("<3i",-12345,-12345,-12345)
raw_link = struct.Struct("<4H2I")
deltas = (108,120,128)
C = Counter()
rows = []

def link(b, p):
    if p<0 or p+16>len(b):
        return None
    outer,zero,inner,doc,feature,stamp = raw_link.unpack_from(b,p)
    if not (0x8000<=outer<0xffff and zero==0 and 0x8000<=inner<0xffff
            and 0<doc<0x8000 and 0<feature<100000
            and 600000000<=stamp<=2300000000):
        return None
    return (inner,doc,feature,stamp)

def guard(b,p,x):
    if p<100 or p+312>len(b) or b[p-32:p]!=lead:
        return None
    sentAt = p-64 if x==108 else p-68
    if b[sentAt:sentAt+12]!=sent:
        return None
    a,z=p-x,p+296
    first=link(b,a-16)
    second=struct.unpack_from("<HHII",b,z)
    if not (0<second[2]<100000 and 600000000<=second[3]<=2300000000):
        return None
    if not first or not second or first[:2]!=second[:2]:
        return None
    values=struct.unpack_from("<6d",b,p)
    if not all(math.isfinite(v) and abs(v)<100 for v in values):
        return None
    if math.hypot(*values[:3])<=1e-8 or abs(math.hypot(*values[3:])-1)>1e-12:
        return None
    return a,z,first[2],first[3],second[2],second[3]

for line in sys.stdin:
    h,i,c,x,_=json.loads(line)
    C["streams"] += 1
    b=base64.b64decode(x)
    for marker in re.finditer(re.escape(lead),b):
        p=marker.end()
        if b[p-64:p-52]!=sent and b[p-68:p-56]!=sent:
            continue
        C["poseLeads"]+=1
        g=[(n,r) for n in deltas if (r:=guard(b,p,n)) is not None]
        if len(g)!=1:
            C["linkGuardRefused"]+=1
            continue
        v,(a,z,f,t,g,k)=g[0]
        if mode=="original" and (h,i,a,z) not in W:
            C["outsideSelectedFamily"]+=1
            continue
        shifts=[s for s in (-4,-2,2,4) if guard(b,p+s,v) is not None]
        C["shiftedGuardHits"] += len(shifts)
        C["passed"] += 1
        rows.append(dict(file=h,stream=i,code=c,gap=[a,z],poseAt=p,feature=f,stamp=t,
                         nextFeature=g,nextStamp=k,rfSHA256=sha256(b).hexdigest(),shiftedGuards=shifts))
rows.sort(key=lambda q:(q["file"],q["stream"],q["poseAt"]))
print(json.dumps(dict(counts=C,rows=rows),sort_keys=True,separators=(",",":")))
