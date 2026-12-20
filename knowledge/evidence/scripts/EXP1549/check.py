"""Bound copied CMgr appearance bodies without using them to select native bodies."""
import base64
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

S=Path(sys.argv[1])
sys.path.insert(0,str(S/'EXP191'))
from manager import headers, manager

def literal(name):
    return struct.pack('<HHH',65535,1,len(name))+name.encode()

def positions(b,v):
    return [m.start() for m in re.finditer(re.escape(v),b)]

W=defaultdict(list)
for h,c,i,a,z in json.load(open(sys.argv[2]))['rows']:
    W[h].append((c,i,a,z))

C=Counter()
proof=[]
proposed=[]
classes=('moFaceRef_c','moSimpleSurfIdRep_c','moFR_c','moExtObject_c','moCStringHandle_c')
for line in sys.stdin:
    h,c,rows=json.loads(line)
    gaps=W.pop(h)
    d={n.split('/')[-1]:(i,base64.b64decode(v)) for i,n,v in rows}
    m_id,m=d['CMgr']
    assert all((c,m_id)==(cc,i) for cc,i,_,_ in gaps)
    scopes=manager(m)
    H=d.get('CMgrHdr2')
    if H:assert {x[3]:x[4] for x in scopes}=={r[4]:r[6] for r in headers(H[1],c)[0]}
    for _,i,a,z in gaps:
        scope=[x[3] for x in scopes if x[0]<a][-1]
        own=d.get('Config-'+str(scope))
        C['noOrdinaryScope']+=own is None
        C['rows']+=1
        C['bytes']+=z-a
        if not h.startswith('ceefa2a9'):
            continue
        assert own and scope==0 and len(scopes)==1
        src_id,src=own
        _,_,first,end=gaps[0]
        token=literal('moVisualProperties_c')
        decl=m.index(token,first,end)
        base=decl+len(token)
        assert end-base==152
        p=z-152
        v=m[p:z]
        assert p>=a and v==m[base:end] and len(set(v))>=8
        if a!=first:
            assert m[p-2:p]==b'\x49\x80'
        hit=positions(src,v)
        assert len(hit)>1
        shifted=sum(src[x+s:x+s+len(v)]==v for x in hit for s in (-4,-2,2,4))
        assert not shifted
        C['exactAppearanceBodies']+=1
        C['ordinaryWitnessesPerBody'+str(len(hit))]+=1
        C['ordinaryShiftedControls']+=len(hit)*4
        proof.append([h,i,scope,p,z,src_id,hit,hashlib.sha256(v).hexdigest()])
        proposed.append([h,i,p,z,'managerBodyComponent.appearanceBodyCopyUnknown'])
        if a!=first:
            continue
        q=a+140
        fp=m[a:q]
        copy=positions(src,fp)
        assert copy==[8886] and q<decl
        begins=[]
        p=a
        for name in classes:
            p=m.index(literal(name),p,q)
            assert src.startswith(literal(name),copy[0]+p-a)
            begins.append([p,p+len(literal(name)),name])
            p+=len(literal(name))
        assert all(src[copy[0]+s:copy[0]+s+140]!=fp for s in (-4,-2,2,4))
        C['literalFacePrefixes']+=1
        C['literalDeclarations']+=len(begins)
        proof.append([h,i,scope,a,q,src_id,copy,begins])
        start=a
        for lo,hi,name in begins:
            if start<lo:proposed.append([h,i,start,lo,'managerBodyComponent.faceReferenceCopyUnknown'])
            proposed.append([h,i,lo,hi,'managerBodyComponent.literal'+name[2:-2]+'Class'])
            start=hi
        if start<q:proposed.append([h,i,start,q,'managerBodyComponent.faceReferenceCopyUnknown'])
assert not W
print(json.dumps(dict(counts=C,proof=sorted(proof),proposed=sorted(proposed)),sort_keys=True,separators=(',',':')))
