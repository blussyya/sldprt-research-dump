"""Read the attachment pair before a literal extrusion start operand."""
from bisect import bisect_right
from collections import Counter
from hashlib import sha256
from pathlib import Path
import base64
import json
import math
import re
import struct
import sys

S, scope = map(Path,sys.argv[1:3])
mode=sys.argv[3]
sys.path[:0]=[str(S/x)for x in ("EXP195","EXP170")]
from names import candidates,features_tag
from parameters import keyword

def decl(s):
    return struct.pack("<3H",65535,1,len(s))+s.encode("ascii")

F=decl("moFavoriteHandle_c")
E=decl("moFromEndSpec_c")
D=struct.Struct("<d")
V=struct.Struct("<6d")
END=bytes.fromhex("fffeff00")
W={(h,i,a,z) for g in json.load(open(scope)) if (g["left"],g["right"])==("parameter.scalarF64","extrusionFromEnd.class")
   for h,i,c,a,z in g["rows"]}
counts=Counter()
rows=[]

def shape(b,f,a):
    if a<8 or f+536+len(E)>len(b) or not b.startswith(E,f+536):
        return None
    if b[f-4:f]!=END or b[f-20:f-12]!=struct.pack("<2I",1,1):
        return None
    bits=b[a-8:a]
    if bits!=b[f-12:f-4] or bits!=b[f-36:f-28]:
        return None
    depth=D.unpack(bits)[0]
    if not 1e-8<depth<10:
        return None
    p=a+23
    U=V.unpack_from(b,p)
    if not all(math.isfinite(v) and abs(v)<100 for v in U):
        return None
    v=[abs(x-y) for x,y in zip(U[:3],U[3:])]
    if sum(x>1e-12 for x in v)!=1 or abs(max(v)-depth)>1e-12:
        return None
    return p,abs(max(v)-depth)

for l in sys.stdin:
    h,i,c,x,k=json.loads(l)
    counts["rfStreams"]+=1
    b=base64.b64decode(x)
    fav=list(re.finditer(re.escape(F),b))
    counts["favoriteLiterals"] += len(fav)
    counts["fromEndLiterals"] += b.count(E)
    if not fav:continue
    try:
        K=keyword(dict(type="KeyWords",data=base64.b64decode(k),parts=[]))[0]
        N=sorted((p,id,K[id,name]) for p,q,id,name in candidates(b,features_tag(b)) if (id,name) in K)
    except (AssertionError,ValueError,UnicodeError,KeyError,IndexError,struct.error):
        counts["namedModelRefused"]+=1
        continue
    starts=[p for p,_,_ in N]
    for m in fav:
        f=m.start()
        if not b.startswith(E,f+536):continue
        counts["literalPairs"]+=1
        body=f+536+len(E)
        closure=body+32
        counts["shiftedFromLiterals"]+=sum(b.startswith(E,f+536+d)for d in (-4,-2,2,4))
        if b[body:body+4]!=bytes(4) or b[closure-4:closure]!=bytes([255])*4:
            counts["fromBodyRefused"]+=1
            continue
        k=bisect_right(starts,closure)
        if closure==len(b):
            end=closure
        elif k<len(starts) and closure+2<=len(b):
            word=struct.unpack_from("<H",b,closure)[0]
            if word==0xffff and closure+6<=len(b):
                schema,width=struct.unpack_from("<2H",b,closure+2)
                stop=closure+6+width
                end=stop if schema==1 and re.fullmatch(rb"[A-Za-z][A-Za-z0-9_]{3,63}",b[closure+6:stop]) else None
            else:
                end=closure+2 if 0x8000<=word<0xffff else None
            if end!=starts[k]:end=None
        else:
            end=None
        if end is None:
            counts["fromBoundaryRefused"]+=1
            continue
        Z=[]
        for d in (515,587):
            a=f-d
            v=shape(b,f,a)
            if not v:continue
            if mode=="original" and (h,i,a,f+536) not in W:
                counts["outsideSelectedAtlasFamily"]+=1
                continue
            j=bisect_right(starts,a)
            if not j or j<len(N) and N[j][0]<f+536 or N[j-1][2] not in ("Extrusion","ExtrusionCut","Cut","CutExtrusion"):
                counts["ownerRefused"]+=1
                continue
            Z.append((a,v,N[j-1]))
        if len(Z)!=1:
            counts["shapeRefused"]+=1
            continue
        a,(p,e),(ownerAt,owner,role)=Z[0]
        shifted=[]
        for offset in (-4,-2,2,4):
            v=V.unpack_from(b,p+offset)
            d=D.unpack_from(b,a-8)[0]
            if all(math.isfinite(q) for q in v):
                dv=[abs(x-y) for x,y in zip(v[:3],v[3:])]
                if sum(x>1e-12 for x in dv)==1 and abs(max(dv)-d)<=1e-12:shifted.append(offset)
        counts["checked"]+=1
        counts["shiftedArchiveGeometry"]+=len(shifted)
        rows.append(dict(file=h,stream=i,code=c,at=p,gap=[a,f+536],favoriteClass=f,
                         fromEndClass=f+536,fromEndBody=[body,closure],followingFeatureHead=end,ownerAt=ownerAt,owner=owner,ownerRole=role,
                         depthAt=a-8,depthCopies=[f-36,f-12],depthResidualMetres=e,
                         geometryShiftMatches=shifted,rfSHA256=sha256(b).hexdigest()))
print(json.dumps(dict(counts=counts,rows=sorted(rows,key=lambda q:(q["file"],q["stream"],q["at"]))),
                 separators=(",",":"),sort_keys=True))
