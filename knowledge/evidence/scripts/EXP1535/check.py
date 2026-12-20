"""Join archived plane-frame copies to an earlier typed source and same-configuration LWDATA."""
from bisect import bisect_right
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import base64
import json
import lzma
import math
import re
import struct
import sys
import zlib

mode,S=sys.argv[1:3]
S=Path(S)
sys.path[:0]=[str(S/x) for x in ('EXP225','EXP195','EXP170')]
from placements import planes
from names import candidates,features_tag
from parameters import keyword

LABEL=b'moConstraintCoincLineAtAnglePlaneRefplaneData_c'
DECL=struct.pack('<3H',65535,1,len(LABEL))+LABEL
EMPTY=b'\xff\xfe\xff\x00'
ONE=struct.pack('<d',1)
SHIFTS=(-4,-2,2,4)
C=Counter()
REPORT=[]

def bytes64(v):return struct.pack('<'+'d'*len(v),*v)

def eligible(plane):
    o,n,m,t=plane
    return (all(math.isfinite(v) for v in o+n+m+t) and
            abs(math.hypot(*n)-1)<=1e-12 and
            any(abs(v)>=1e-6 and abs(abs(v)-1)>=1e-6 for v in m) and
            max(abs(sum(m[3*i+k]*m[3*j+k] for k in range(3))-(i==j)) for i in range(3) for j in range(3))<=1e-12 and
            max(abs(x-y) for x,y in zip(m[-3:],n))<=1e-12)

def match(b,p,signature):
    return p>=0 and b[p:p+len(signature)]==signature and b.startswith(ONE,p+len(signature))

def audit(h,i,c,b,stream,ld,j,rawkey,wins=None):
    C['streams']+=1
    if DECL not in b:
        C['streamsWithoutLiteral']+=1
        if mode=='original':return
    if not ld or not rawkey:
        C['streamsWithoutScopedWitness']+=1
        return
    C['streamsWithLiteralAndScopedWitness']+=bool(DECL in b)
    try:
        L=planes(dict(data=ld),c)
        K=keyword(dict(type='KeyWords',data=rawkey,parts=[]))[0]
        N=sorted((a,v,K[(v,name)]) for a,_,v,name in candidates(b,features_tag(b)) if (v,name) in K)
    except (AssertionError,KeyError,IndexError,struct.error,UnicodeError,ValueError):
        C['inputReaderRefused']+=1
        return
    offsets=[a for a,_,_ in N]
    if wins is None:
        wins=[]
        for m in re.finditer(re.escape(EMPTY),b):
            a=m.end(); z=bisect_right(offsets,a)
            if z<len(offsets) and 120<=offsets[z]-a<=600:
                wins.append((a,offsets[z]))
    C['windows']+=len(wins)
    literals=list(re.finditer(re.escape(DECL),b))
    for key,v in L.items():
        if not eligible(v):continue
        sig=bytes64(v[0]+v[1])+b'\x01'+bytes64(v[2]+v[3])
        positions=[]
        for d in literals:
            nd=bisect_right(offsets,d.start())-1
            if nd<0 or N[nd][1]!=key:continue
            for a in range(d.end(),d.end()+33):
                if not match(b,a,sig):continue
                positions.append((a,d.start(),N[nd][0]))
        if positions:
            C['planesWithLiteralOrigin']+=1
        elif mode=='original':
            continue
        if mode=='net':
            loose=[]
            for h0 in re.finditer(re.escape(sig+ONE),b):
                nd=bisect_right(offsets,h0.start())-1
                if nd>=0 and N[nd][1]==key:
                    loose.append((h0.start(),None,N[nd][0]))
            C['planesWithEarlierNamedFrame']+=bool(loose)
            if not positions:positions=loose
            if not positions:continue
        for a,end in wins:
            for m in re.finditer(re.escape(sig+ONE),b[a:end]):
                off=a+m.start()
                valid=[w for w in positions if w[0]<a]
                if len(valid)!=1:continue
                p,lit,node=valid[0]
                k=bisect_right(offsets,off)-1
                prev=N[k] if k>=0 else None
                following=N[k+1] if k+1<len(N) else None
                if following is None or following[0]!=end:continue
                shift=sum(match(b,q+d,sig) for d in SHIFTS for q in (off,p))
                C['shiftedCopies']+=shift
                C['exactFrameCopies']+=1
                C['exactFrameCopiesWithLiteral']+=lit is not None
                alias=[v0 for v0,p0 in L.items() if v0!=key and bytes64(p0[0]+p0[1]+p0[2]+p0[3])==sig[:48]+sig[49:]]
                C['otherPlaneAliases']+=len(alias)
                REPORT.append(dict(file=h,index=i,code=c,start=a,end=end,planeId=key,previous=prev,
                    following=following,sameConfigLWStream=j,literal=lit,typedFeature=node,
                    source=[[p,p+24],[p+24,p+48],[p+49,p+121],[p+121,p+145]],
                    target=[[off,off+24],[off+24,off+48],[off+49,off+121],[off+121,off+145]],
                    frameSHA256=sha256(sig).hexdigest(),shifted=shift,aliases=alias,scope=stream))

if mode in ('net','direct'):
    directScope={}
    if mode=='direct':
        for row in json.loads(Path(sys.argv[3]).read_text()):
            for h,i,c,a,z in row['rows']:directScope.setdefault((h,i),[]).append((a,z))
    for line in sys.stdin:
        h,i,c,n,j,rf,lw,kw=json.loads(line)
        if mode=='direct' and (h,i) not in directScope:continue
        audit(h,i,c,base64.b64decode(rf),n,base64.b64decode(lw),j,base64.b64decode(kw),directScope.get((h,i)))
else:
    sys.path.insert(0,str((S/'EXP1519').resolve()))
    from frame import extract
    root,scope=map(Path,sys.argv[3:])
    A=json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes()))
    W=defaultdict(lambda:defaultdict(list))
    for row in json.loads(scope.read_text()):
        if (row['left'],row['right'])==('parameterDisplayTail.emptyCString','feature.name'):
            for h,i,c,a,z in row['rows']:W[h][i].append((a,z))
    for f in root.rglob('*'):
        if f.suffix.lower()!='.sldprt' or 'not-a-part' in f.parts:continue
        raw=f.read_bytes();h=sha256(raw).hexdigest()
        if h not in W:continue
        c,_,_,p,T=A[h]
        wanted=W.pop(h)
        lws=[j for j,x in enumerate(T) if x[0]=='Config-N-LWDATA']
        rfs=[j for j,x in enumerate(T) if x[0]=='Config-N-ResolvedFeatures']
        keys=[j for j,x in enumerate(T) if x[0]=='KeyWords']
        if len(rfs)!=1 or len(lws)!=1 or len(keys)!=1:
            C['gapsWithNoUniqueLWArchive']+=sum(map(len,wanted.values()))
            continue
        j,=lws; k,=keys
        for i,wins in wanted.items():
            assert i==rfs[0]
            C['auditedOriginalGaps']+=len(wins)
            audit(h,i,c,extract(raw,p,i,T[i][1]),'single RF and LW archives',extract(raw,p,j,T[j][1]),
                  j,extract(raw,p,k,T[k][1]),wins)
    assert not W
print(json.dumps(dict(counts=C,rows=sorted(REPORT,key=lambda x:(x['file'],x['index'],x['start']))),sort_keys=True,separators=(',',':')))
