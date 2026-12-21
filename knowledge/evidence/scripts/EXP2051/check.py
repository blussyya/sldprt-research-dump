"""Locate counted DeleteBody raw candidates without assigning a body state."""
from base64 import b64decode
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import gzip
import json
import lzma
import re
import struct
import sys

S=Path(sys.argv[1])
mode=sys.argv[2]
scope=Path(sys.argv[3])
assert mode in ('original','net')
W=defaultdict(list)
for r in json.load(open(scope))['rows']:W[r[0],r[1]].append(r)
D=defaultdict(list)
if mode=='original':
    for r in json.load(gzip.open(S/'EXP203/ranges.json.gz')):D[r[0],r[1]].append(r)
E=defaultdict(list)
if mode=='original':
    for h,i,r in json.load(lzma.open(S/'EXP567/original-ranges.json.xz')):
        if len(r)==14:E[h,i].append(r[0][0])
def decl(k):
    return struct.pack('<3H',65535,1,len(k))+k
tag=decl(b'moDeleteBodyData_c')
face=decl(b'moDelFaceData_c')
U2=lambda b,p:struct.unpack_from('<H',b,p)[0]
U4=lambda b,p:struct.unpack_from('<I',b,p)[0]
def top(b,p):
    if not 0<=p<=len(b)-40:return False
    a,x,y,k,t,w=struct.unpack_from('<H5I',b,p)
    return (0x8000<=a<65535 and (x,y) in ((1,0),(0xffffffff,0xffffffff)) and
            1<=k<=4096 and b[p+22:p+38]==bytes.fromhex('7dc39425ad49b254')*2 and
            b[p+38:p+40]==bytes(2))
def guard(b,q):
    if q<0 or q+21>len(b):return None
    count,t,r,variant=struct.unpack_from('<3HI',b,q)
    if count!=1 or not all(0x8000<=x<65535 for x in (t,r)) or variant!=2 or b[q+10:q+13]!=bytes(3):
        return None
    x,y=struct.unpack_from('<2I',b,q+13)
    if 0<x<100000 and 0<y<100000:return x,y
C=Counter();out=[];faces=[];files=set()
for l in sys.stdin:
    h,c,ss=json.loads(l);files.add(h)
    for i,n,raw in ss:
        if not n.endswith('-ResolvedFeatures'):continue
        b=b64decode(raw)
        cfg=int(n.rsplit('-',2)[1])
        ranges=W.pop((h,i),[]) if mode=='original' else [[h,i,c,0,len(b),'pinnedNet',None,len(b)]]
        if not ranges:continue
        C['streams']+=1
        if mode=='net':
            C['code'+str(c)]+=1
        for _,_,cc,a,z,*r in ranges:
            assert cc==c and r[-1]==len(b)
            C['windows']+=1
            for m in re.finditer(re.escape(face),b[a:z]):
                C['separateFaceDeclarations']+=1
                if mode=='original':faces.append([h,i,c,cfg,a,z,a+m.start()])
            for m in re.finditer(re.escape(tag),b[a:z]):
                C['literalDeleteBody']+=1
                p=a+m.start();q=p+len(tag)
                vv=guard(b,q)
                if vv is None:continue
                C['guardedBodyPrefix']+=1
                if mode=='original':
                    assert top(b,z) and z in E[h[:8],i]
                    linked=[t for t in D[h,i]if t[7]+(8 if c==10000 else 12)==a]
                    assert len(linked)==1
                    node=linked[0][8]
                    C['typedFeatureTail']+=1
                    zz=[z]
                else:
                    zz=[j for j in range(q+21,min(q+113,len(b)-39)) if top(b,j)]
                    node=None
                C['completeRightLead']+=len(zz)==1
                if len(zz)!=1:continue
                right=zz[0]
                C['narrowRightWidth']+=right-q in (49,85)
                controls=[guard(b,q+d) is not None for d in (-4,-2,2,4)]
                C['shiftedCompletePrefix']+=sum(controls)
                words=[U4(b,q+13+d)for d in (0,-4,-2,2,4)]
                out.append(dict(h=h,stream=i,code=c,cfg=cfg,start=p,data=q,right=right,rfDigest=sha256(b).hexdigest(),
                     words=words,neighbor=vv[1],outer=[a,z],checkedFeature=node,bodyShiftControls=controls))
if mode=='original':assert not W
print(json.dumps(dict(mode=mode,files=len(files),counts=dict(C),rows=sorted(out,key=lambda x:(x['h'],x['stream'],x['start'])),
                      otherFaceLocators=sorted(faces)),sort_keys=True,separators=(',',':')))
