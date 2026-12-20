"""Read the first name tuple following the repeated reference marker."""
from base64 import b64decode
from collections import Counter
from hashlib import sha256
import json
import re
import struct
import sys

def decl(s):
    return struct.pack("<3H",65535,1,len(s)) + s.encode()

marker=bytes.fromhex("7dc39425ad49b254")*2+bytes(2)
counts, rows = Counter(), []
for line in sys.stdin:
    h,i,c,bs,_=json.loads(line)
    b=b64decode(bs)
    counts["streams"]+=1
    for cls in ("moCircleRef_w","moLineRef_w"):
        for m in re.finditer(re.escape(decl(cls)),b):
            counts[cls+":literal"]+=1
            d=m.end()
            hits=[p for p in range(d+76,d+142) if b.startswith(marker,p)]
            if len(hits)!=1:continue
            a=hits[0]+len(marker)
            tag,ctx,fr,doc,owner,stamp,leaf=struct.unpack_from("<4H3I",b,a)
            if not (0x8000<=tag<0xffff and 0x8000<=fr<0xffff and 0<doc<0x7fff and 0<=ctx<=2 and owner and stamp and leaf):
                counts[cls+":tupleRefused"]+=1
                continue
            counts[cls+":tuple"]+=1
            rows.append(dict(file=h,stream=i,code=c,wrapper=m.start(),kind=cls,record=a,
                             rfSHA256=sha256(b).hexdigest()))
print(json.dumps(dict(counts=counts,rows=sorted(rows,key=lambda r:(r["file"],r["stream"],r["wrapper"]))),sort_keys=True,separators=(",",":")))
