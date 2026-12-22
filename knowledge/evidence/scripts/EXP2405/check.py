from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import json
import struct
import sys

S,E,F=map(Path,sys.argv[1:4])
sys.path.insert(0,str(E))
from box import bounds,clip,into,plus,project,signed_root,square,times,minus
r,=json.load(sys.stdin)
a,=[u for u in r['hit'] if u['edge']==149]
b,=[u for u in r['hit'] if u['edge']==52]
assert a['reason']==b['reason']=='verified pair'
old=json.loads((F/'proof.json').read_bytes())
assert old['h']==r['h'] and old['frame']==r['digest']
assert {u['otherVertex'] for u in old['results'] if u['finiteBranch']}=={12,126}
def dec(w):return tuple(Q(z[0]) for z in struct.iter_unpack('>d',bytes.fromhex(w)))
def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))
def cross(a,b):return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))
def sub(a,b):return tuple(x-y for x,y in zip(a,b,strict=True))
C,T=sorted(zip(a['ordered'],a['sv']),key=lambda q:q[0][1]=='CONE')
O,A,(R,)=map(dec,C[1])
P,D,(B0,),(si,),(co,)=map(dec,T[1])
q=a['sharedCircle']
assert q['owner']==159 and set(q['seen'])=={159,164}
U,N,X,(radius,)=map(dec,q['circleRaw'])
assert dot(N,N)==dot(X,X)==1 and not dot(N,X) and not any(cross(D,N)) and not any(cross(sub(U,P),D))
assert B0+si/co*dot(sub(U,P),D)==radius>0
J=cross(A,D)
frame=D,J,A
assert all(dot(x,x)==1 and all(v in (-1,0,1) for v in x) for x in frame)
x0,Y0,Z0=[dot(sub(U,O),z) for z in frame]
assert R*R>x0*x0 and radius>0
Y=bounds(R*R-x0*x0)
cand=[]
for s in (+1,-1):
    y=times((s,s),Y)
    D0=minus((radius*radius,radius*radius),square(minus(y,(Y0,Y0))))
    for h in (-1,1):
        z=signed_root(D0,h)
        if z is not None:cand.append((s,h,[(x0,x0),y,plus(z,(Z0,Z0))]))
assert len(cand)==4
seen=[]
for e,fs in q['edges']:
    assert {v[3] for v in fs}=={288,297}
    for f in fs:
        Z=project(f[-1],O,frame)
        match=[];skip=[];held=[]
        for i,j,x in cand:
            if any(clip(v,p) is None for v,p in zip(x,Z,strict=True)):
                skip.append([i,j])
            elif all(into(v,p) for v,p in zip(x,Z,strict=True)):
                match.append([i,j])
            else:held.append([i,j])
        seen.append(dict(edge=e,vertex=f[4],fin=f[0],match=match,excluded=skip,withheld=held))
assert {z['vertex'] for z in seen}=={12,126,143,146}
assert not any(z['withheld'] for z in seen)
assert {z['vertex'] for z in seen if not z['match']}=={126}
l={}
for u in a['incident']:
    for z in u['loops']:l[z[0]]=z
assert {x[1] for x in l[150][3]}=={11,45,159,164}
assert {x[1] for x in l[48][3]}=={11,45,149,52}
print(json.dumps(dict(h=r['h'],frame=r['digest'],code=r['code'],sharedRing=dict(owner=q['owner'],edges=q['seen'],headReturning=q['returnsHead']),
     allExactCommonCircleCylinderPoints=len(cand),actualFaces=[l[150][1:3],l[48][1:3]],
     cells=sorted(seen,key=lambda x:x['vertex']),compatibleCompleteLoopsExcludedBySharedVertex=True),
     sort_keys=True,separators=(',',':')))
