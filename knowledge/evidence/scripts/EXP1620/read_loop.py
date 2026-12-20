"""Select literal loop wrappers and bounded 28-byte member records."""
import base64
from collections import Counter
from hashlib import sha256
import json
import re
import struct
import sys

def decl(s):
    return struct.pack("<3H", 65535, 1, len(s)) + s.encode("ascii")

W, C, L = [decl(s) for s in ("moLoopRef_w", "moCompLoop_c", "moLoopRef_c")]
counts, rows = Counter(), []
for line in sys.stdin:
    h,i,c,b,_=json.loads(line)
    b=base64.b64decode(b)
    counts["archive"] += 1
    for m in re.finditer(re.escape(W+C), b):
        counts["wrapper"] += 1
        a=m.end()+82
        if not b.startswith(L,a):
            counts["innerDeclarationRefused"] += 1
            continue
        s=a+len(L)
        n,=struct.unpack_from("<I",b,s+8)
        first=s+38
        if not 2<=n<=256 or first+28*n>len(b) or b[s+20:s+28]!=b[s+28:s+36]:
            counts["leadRefused"] += 1
            continue
        keys=[]
        for j in range(n):
            q=first+28*j
            tag,ctx,fr,doc,owner,stamp,leaf,tail,z=struct.unpack_from("<4H5I", b,q)
            if min(tag,fr)<0x8000 or ctx or not 0<doc<0x8000 or not owner or not stamp or not leaf or tail not in (0,0xffffffff) or z:
                break
            keys.append([q,owner,stamp,leaf])
        if len(keys)!=n:
            counts["recordsRefused"]+=1
            continue
        rows.append(dict(file=h,stream=i,code=c,wrapper=m.start(),inner=a,countAt=s+8,keys=keys,
                         end=first+28*n,rfSHA256=sha256(b).hexdigest()))
counts["accepted"]=len(rows)
print(json.dumps({"counts":counts,"rows":sorted(rows,key=lambda r:(r["file"],r["stream"],r["wrapper"]))},sort_keys=True,separators=(",",":")))
