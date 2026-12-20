"""Read two guarded loop-offset layouts and compare the typed sketch scalar."""
from collections import Counter
from bisect import bisect_right
from hashlib import sha256
from pathlib import Path
import base64
import json
import lzma
import math
import re
import struct
import sys

S=Path(sys.argv[1]);mode=sys.argv[2]
sys.path[:0]=[str(S/x)for x in ("EXP530","EXP195","EXP170")]
from extended_sketch_dimensions import dim
from names import candidates,features_tag
from parameters import keyword

def decl(text):
    return struct.pack("<3H",65535,1,len(text))+text.encode("ascii")

A=decl("sgPGMLoopOffsetData_c")
B=decl("sgPGMLoopOffsetEdgeData_c")
D=struct.Struct("<d")
SHORT={1:24,8:48}
C=Counter();R=[]
P={r[0]:r for r in json.load(lzma.open(S/"EXP796"/"checked-offset-relations.json.xz"))["rows"]}
for line in sys.stdin:
    h,i,c,b,k=json.loads(line)
    C["rf"]+=1
    b=base64.b64decode(b)
    hits=list(re.finditer(re.escape(A),b))
    if not hits:continue
    try:
        K=keyword(dict(type="KeyWords",data=base64.b64decode(k),parts=[]))[0]
        N=sorted((a,owner,K[owner,n])for a,z,owner,n in candidates(b,features_tag(b))if (owner,n) in K)
    except (AssertionError,UnicodeError,ValueError,IndexError,KeyError,struct.error):
        C["indexedModelRefused"]+=1
        continue
    points=[n[0]for n in N]
    for hit in hits:
        a,p=hit.span()
        C["literalLoop"]+=1
        if not b.startswith(B,p+10):continue
        C["literalEdge"]+=1
        count=struct.unpack_from("<H",b,p+8)[0]
        q=p+10+len(B)
        if count not in SHORT:continue
        d=q+SHORT[count]
        if b[d-2:d]!=bytes.fromhex("4502") or not -1<D.unpack_from(b,d)[0]<-1e-8:
            C["scalarShapeRefused"]+=1
            continue
        n=bisect_right(points,a)-1
        if n<0 or N[n][2]!="Sketch":
            C["notScopedToIndexedSketch"]+=1
            continue
        V=[]
        for klass in ("sgSkOffsetDim","sgOffsetDim"):
            for m in re.finditer(re.escape(decl(klass)),b[N[n][0]:a]):
                x=m.start()+N[n][0]
                try:z,t=dim(b,x,c,"measured")
                except (AssertionError,UnicodeError,ValueError,IndexError,KeyError,struct.error):continue
                if t[6]==klass:
                    d0=t[2]
                    V.append((klass,x,d0,D.unpack_from(b,d0)[0]))
        tested=[]
        for _,x,t,v in V:
            for step in (-4,-2,2,4):
                C['shiftedSavedOffsetMatches']+=D.pack(abs(v))==D.pack(abs(D.unpack_from(b,d+step)[0]))
                C['shiftedTypedOffsetMatches']+=D.pack(abs(D.unpack_from(b,t+step)[0]))==D.pack(abs(D.unpack_from(b,d)[0]))
        for _,x,t,v in V:
            if D.pack(abs(v))==D.pack(abs(D.unpack_from(b,d)[0])):
                tested.append([x,t,v>0])
        nextExtr=next((r for r in N[n+1:n+2] if r[2]=="Extrusion"),None)
        tagged=(h[:8]=="c613782b" and i in P and bool(tested) and all(t==P[i][3] for _,t,_ in tested))
        rows=dict(file=h,stream=i,code=c,loopAt=a,edgeAt=p+10,count=count,at=d,
                  sketchAt=N[n][0],sketch=N[n][1],followingExtrusion=nextExtr,
                  typedCandidates=len(V),typedExact=tested,priorGeometryWitness=tagged,
                  rfSHA256=sha256(b).hexdigest())
        C["framed"]+=1
        C["typedExact"]+=bool(tested)
        R.append(rows)
print(json.dumps(dict(counts=C,rows=sorted(R,key=lambda q:(q["file"],q["stream"],q["at"]))),
                 sort_keys=True,separators=(",",":")))
