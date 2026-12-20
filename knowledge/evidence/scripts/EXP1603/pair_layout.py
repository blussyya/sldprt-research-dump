"""Read two saved name tuples between verified topology guards."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import base64
import json
import re
import struct
import sys

S,G=map(Path,sys.argv[1:3])
mode=sys.argv[3]
sys.path[:0]=[str(S/x) for x in ("EXP567","EXP268","EXP266","EXP203","EXP195","EXP170")]
from standalone_topology_prefixes import prefix
from topology_naming_rows import naming
from parameters import keyword

W={(h,i,a,z) for g in json.load(G.open()) if (g["left"],g["right"])==("topologyReference.namingSavedSecond","topologyReference.shortTag") for h,i,c,a,z in g["rows"] if z-a==42}
T=bytes([255])*4+bytes(14)
C=Counter(); rows=[]
def shape(b,a,ids):
    if a<54 or a+80>len(b) or b[a+24:a+42]!=T:
        return None
    if not prefix(b,a-54) or not prefix(b,a+44):
        return None
    l,r=naming(b,a-16),naming(b,a+4)
    if not l or not r or l[:2]!=r[:2] or not all(k[-2] in ids and 700000000<=k[-1]<=2200000000 for k in (l,r)):
        return None
    leftWord=struct.unpack_from("<I",b,a)[0]
    rightWord=struct.unpack_from("<I",b,a+20)[0]
    if not (0<leftWord<100000 and 0<rightWord<100000):
        return None
    return (*l[-2:],leftWord),(*r[-2:],rightWord)
for line in sys.stdin:
    h,i,c,x,k=json.loads(line)
    b=base64.b64decode(x)
    C["rfStreams"]+=1
    try:
        key=keyword(dict(type="KeyWords",data=base64.b64decode(k),parts=[]))[0]
    except (AssertionError,IndexError,ValueError,UnicodeError,struct.error,KeyError):
        C["keywordRefused"]+=1
        continue
    ids={f for f,_ in key}
    if mode=="original":
        candidates=sorted(a for hf,ii,a,z in W if hf==h and ii==i)
    else:
        candidates=(m.start()-24 for m in re.finditer(re.escape(T),b))
    for a in candidates:
        C["checkedStarts"]+=1
        pair=shape(b,a,ids)
        if not pair:
            C["shapeRefused"]+=1
            continue
        shifts=[d for d in (-4,-2,2,4) if shape(b,a+d,ids) is not None]
        C["shiftedShapeMatches"]+=len(shifts)
        C["accepted"]+=1
        rows.append(dict(file=h,stream=i,saveCode=c,start=a,end=a+42,
                         leftName=pair[0],rightName=pair[1],leftWordAt=a,rightWordAt=a+20,
                         shifted=shifts,rfSHA256=sha256(b).hexdigest()))
print(json.dumps(dict(counts=C,rows=sorted(rows,key=lambda q:(q["file"],q["stream"],q["start"]))),
                 sort_keys=True,separators=(",",":")))
