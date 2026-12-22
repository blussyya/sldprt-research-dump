from fractions import Fraction as Q
from pathlib import Path
import json
import struct
import sys

S,E,F=map(Path,sys.argv[1:4])
sys.path.insert(0,str(E))
from box import bounds,minus,plus,project,signed_root,square,times,cell
prior=json.loads((F/'proof.json').read_bytes())
r,=json.load(sys.stdin)
a,=[u for u in r['hit'] if u['edge']==149]
assert prior['h']==r['h'] and prior['frame']==r['digest']
def dec(p):return tuple(Q(x[0]) for x in struct.iter_unpack('>d',bytes.fromhex(p)))
def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))
def sub(a,b):return tuple(x-y for x,y in zip(a,b,strict=True))
def cross(a,b):return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))
def bin(q):
    assert q>0
    b=q.numerator.bit_length()-q.denominator.bit_length()
    return b-(q<Q(2)**b)
def add(a):
    t=Q(0),Q(0)
    for x in a:t=plus(t,x)
    return t
C,T=sorted(zip(a['ordered'],a['sv']),key=lambda v:v[0][1]=='CONE')
O,A,(R,)=map(dec,C[1])
P,D,(B,),(si,),(co,)=map(dec,T[1])
V=cross(A,D)
frame=D,V,A
assert all(dot(x,x)==1 and all(q in (-1,0,1) for q in x) for x in frame)
q=a['sharedCircle']
v,=[y for e,fs in q['edges'] if e==164 for y in fs if y[4]==126]
U,N,X,(R0,)=map(dec,q['circleRaw'])
x0,Y0,Z0=[dot(sub(U,O),w) for w in frame]
assert not any(cross(N,D)) and R>0 and R0>0 and R*R>x0*x0
ys=bounds(R*R-x0*x0)
archived=project(v[-1],O,frame)
literal=tuple(dot(sub(dec(v[-1]),O),a0) for a0 in frame)
stats=[]
for i in (-1,1):
    y=times((i,i),ys)
    rad=minus((R0*R0,R0*R0),square(minus(y,(Y0,Y0))))
    for j in (-1,1):
        z=signed_root(rad,j)
        if z is None:continue
        box=[(x0,x0),y,plus(z,(Z0,Z0))]
        d2=add(square(minus(u,(w,w))) for u,w in zip(box,literal,strict=True))
        e2=add(square(minus(u,w)) for u,w in zip(box,archived,strict=True))
        assert d2[0]>0 and e2[0]>0
        stats.append(((i,j),d2,e2))
assert len(stats)==4
k=min(stats,key=lambda v:v[1][1])
assert all(k[1][1]<n[1][0] and k[2][1]<n[2][0] for n in stats if n!=k)
m0,m1=k[1];n0,n1=k[2]
p=[]
for T0,i,field,bits in q['precision']:
    if bits is None:state='omitted';compare=None
    elif bits=='c2bc928f996e0000':state='literal null';compare=None
    else:
        x,=dec(bits)
        state='positive' if x>0 else 'other'
        compare=[int(m1<x*x),int(x*x<m0)] if x>0 and field!='res_size' else None
    p.append(dict(nodeType=T0,id=i,field=field,state=state,nominalDistanceBelowAboveWord=compare))
print(json.dumps(dict(h=r['h'],frame=r['digest'],v=126,circ=165,closestCandidateSigns=k[0],
                 nominalSquaredGapMetres2Bins=[bin(m0),bin(m1)],
                 pointBoxDifferenceSquaredMetres2Bins=[bin(n0),bin(n1)],
                 actualCandidateDistanceAttometresCeil=(bounds(m1)[1]*10**18).__ceil__(),
                 lowerGapFromAllCellPointsAttometresFloor=(bounds(n0)[0]*10**18).__floor__(),
                 localPrecision=p), sort_keys=True,separators=(',',':')))
