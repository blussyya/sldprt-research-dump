"""Check short line-backup endpoint pairs in gaps after copied native names."""
from collections import Counter, defaultdict
import hashlib
import json
import lzma
import math
from pathlib import Path
import re
import struct
import sys
import zlib

S, root, scope, mode = sys.argv[1:]
S, root, scope = map(Path, (S, root, scope))
sys.path.insert(0,str(S/'EXP219'))
from coordinates import arrays, recover, geometry

B=S/'EXP898'
load=lambda p:json.loads(lzma.decompress(p.read_bytes()))
A=load(S/'EXP186/atlas.json.xz')
layout=load(B/f'checked-{mode}-layout.json.xz')
W=defaultdict(lambda:defaultdict(list))
if mode=='original':
    for row in json.loads(scope.read_text()):
        if (row['left'],row['right'])==('checkedCopiedName.nativeWord7','topologyComponent.innerTag'):
            for h,i,c,a,z in row['rows']:W[h][i].append((a,z))
else:
    for R in layout:W[R['file']][R['stream']]=None
known={(r['file'],r['stream']):r for r in layout if len(r['tags'])==1 and r['possible'] and 'literal' in r}
prefix=lambda n:struct.pack('<HHH',65535,1,len(n))+n
LINE=prefix(b'moLineBackedUpData_c')
POINT=prefix(b'moPointBackedUpData_c')
H=struct.Struct('<H')
D=struct.Struct('<ddd')
def word(b,a):return H.unpack_from(b,a)[0]
def extract(raw,spans,i,n):
    vals=[]
    for a,z,k,*r in spans:
        if r and r[0]==i and k in ('deflate','stream','miniStream'):
            vals.append((0 if k=='deflate' else r[1],zlib.decompress(raw[a:z],-15) if k=='deflate' else raw[a:z]))
    b=b''.join(u for _,u in sorted(vals))
    assert len(b)==n
    return b

def points(b,a,t,p):
    if a<0 or a+56>len(b) or word(b,a)!=t or word(b,a+2)!=p or word(b,a+28)!=p or word(b,a+54):
        return None
    u,v=D.unpack_from(b,a+4),D.unpack_from(b,a+30)
    if not all(math.isfinite(i) and abs(i)<=10 for i in u+v) or u[2]!=0 or v[2]!=0 or math.dist(u,v)<=1e-9:
        return None
    return u,v

R=[];C=Counter()
for f in root.rglob('*'):
    if f.suffix.lower()!='.sldprt' or '.git' in f.parts or 'not-a-part' in f.parts:continue
    raw=f.read_bytes();h=hashlib.sha256(raw).hexdigest()
    if h not in W:continue
    rows=W.pop(h)
    for i,gaps in rows.items():
        q=known.get((h,i))
        if not q:
            C['gapsWithoutLocalClassAnchor']+=len(gaps or ())
            continue
        if h not in A:
            C['heldOutWithoutPhysicalMap']+=1
            continue
        c,_,_,spans,T=A[h]
        assert T[i][0]=='Config-N-ResolvedFeatures'
        b=extract(raw,spans,i,T[i][1])
        lit=q['literal'];assert b.startswith(LINE,lit['at'])
        t,=q['tags'];p=q['pointTag']
        aa=[v['at'] for v in q['possible'] if points(b,v['at'],t,p)]
        if not aa:continue
        C['streamsWithClassAnchor']+=1
        if gaps is None:gaps=[(min(aa)+1,len(b))]
        for start,stop in gaps:
            C['boundedGapsWithAnchor']+=1
            for m in re.finditer(re.escape(struct.pack('<HH',t,p)),b[start:stop]):
                a=start+m.start()
                v=points(b,a,t,p)
                if a+56>stop or a in aa or not v or not any(x<a for x in aa):
                    continue
                if any(points(b,a+k,t,p) for k in (-4,-2,2,4)):
                    C['shiftedFrameStillMatches']+=1
                Q=list(arrays(b,c)); X,_=recover(b,c,Q);X=sorted([*Q,*(v for v,_,_ in X)])
                matches=[]
                for ar in X:
                    if not ar[0]<=a<ar[1]:continue
                    for j in range(len(ar[3])):
                        try:
                            w=[struct.unpack('<dd',x) for x in geometry(b,ar[2:5],1,j)]
                        except (IndexError,struct.error,AssertionError):
                            continue
                        if max(math.dist(x[:2],y) for x,y in zip(v,w))<=1e-12:
                            matches.append([ar[0],j])
                copies=[]
                for off in (a+4,a+30):
                    block=b[off:off+24]
                    anchors=sorted({l for v in (lit,*q['possible']) for l in v['offsets'] if l<off and b[l:l+24]==block})
                    copies.append(anchors)
                R.append([h,i,c,start,stop,a,lit['at'],min(aa),t,p,[a+4,a+30],matches,copies])
C['missingFiles']=len(W)
print(json.dumps(dict(counts=C,rows=sorted(R)),sort_keys=True,separators=(',',':')))
