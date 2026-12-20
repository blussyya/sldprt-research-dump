"""Use both generator roots where a stored closed curve turns."""
from fractions import Fraction
import json
import math
from pathlib import Path
import struct
import sys

from mpmath import iv

iv.dps=int(sys.argv[3]) if len(sys.argv)>3 else 60
f=lambda h:Fraction(struct.unpack('<d',bytes.fromhex(h))[0])
d=lambda h:iv.mpf(f(h).numerator)/f(h).denominator
V=lambda xs:[d(x)for x in xs]
dot=lambda a,b:sum(x*y for x,y in zip(a,b))
add=lambda a,b:[x+y for x,y in zip(a,b)]
sub=lambda a,b:[x-y for x,y in zip(a,b)]
mul=lambda a,b:[x*b for x in a]
cross=lambda a,b:[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
norm=lambda a:iv.sqrt(sum(x**2 for x in a))
unit=lambda a:mul(a,1/norm(a))
U=lambda x:math.ceil(math.nextafter(float(x.b)*1e21,math.inf))
L=lambda x:math.floor(math.nextafter(float(x.a)*1e21,-math.inf))
TAU=2*iv.pi
acos=lambda t:iv.atan2(iv.sqrt(1-t**2),t)


def component(q,i):
    S=q['supports'];C,Q=(V(S[k]['p'])for k in (i,1-i))
    A,B=(unit(V(S[k]['a']))for k in (i,1-i))
    r,R=(d(S[k]['radius'])for k in (i,1-i))
    a,b=([f(x)for x in z['a']]for z in S)
    if not any(cross(a,b)):return {'status':'parallel axes'}
    N=unit(cross(A,B))
    Y=cross(A,N)
    ortho=lambda z,W:sub(z,mul(W,dot(z,W)))
    W=ortho(A,B)
    U0=unit(W)
    normW=norm(W)
    center=dot(sub(C,Q),N)
    lower=(-R-center)/r
    upper=(R-center)/r
    if lower>1 or upper< -1:return {'status':'no real generator'}
    if lower< -1 and upper<1 and upper> -1:
        a=acos(upper)
        windows=[(a,TAU-a)]
    elif upper>1 and lower> -1 and lower<1:
        a=acos(lower)
        windows=[(-a,a)]
    elif lower> -1 and upper<1:
        a,b=acos(upper),acos(lower)
        windows=[(a,b),(TAU-b,TAU-a)]
    else:return {'status':'not a transverse two-turn window'}
    vertices=[V(p)for p,t in q['vertices']]
    def angle(p):
        v=sub(p,C)
        return iv.atan2(dot(v,Y),dot(v,N))
    def candidates(t):
        for a,b in windows:
            for k in (-1,0,1):
                x=t+k*TAU
                if a<x<b:
                    yield a,b,x
    choices=[list(candidates(angle(p)))for p in vertices]
    if any(len(a)!=1 for a in choices):
        return {'status':'vertex does not select a unique open angular window'}
    (lo,hi,t0),(endLo,endHi,t1)=[q[0]for q in choices]
    if lo!=endLo or hi!=endHi:
        return {'status':'vertices on different components'}

    def points(theta):
        P=add(C,mul(add(mul(N,iv.cos(theta)),mul(Y,iv.sin(theta))),r))
        p=sub(P,Q)
        rr=R**2-dot(p,N)**2
        if not rr>0:return None
        b=-dot(p,U0)
        s=iv.sqrt(rr)
        return [add(P,mul(A,(b-s)/normW)),add(P,mul(A,(b+s)/normW))]

    def side(p,t):
        q=points(t)
        if q is None:return None
        d=[U(norm(sub(p,x)))for x in q]
        b=min(range(2),key=lambda a:d[a])
        return b,d[b],d[1-b]

    def direction(p,b):
        nc=unit(ortho(sub(p,C),A))
        nt=unit(ortho(sub(p,Q),B))
        g=[nc,nt]
        if i==1:g.reverse()
        s0=(-1)**sum(s['sense']=='-'for s in S)*(1 if q['edgeSense']else -1)
        orient=dot(cross(*g),cross(A,nc))*s0*(1 if b==0 else -1)
        return 1 if orient>0 else -1 if orient<0 else 0

    a,b=side(vertices[0],t0),side(vertices[1],t1)
    if a is None or b is None:return {'status':'endpoint nearest root unresolved'}
    if min(a[2],b[2])<=10**12:
        return {'status':'two indistinguishable endpoint roots'}
    direction0,direction1=direction(vertices[0],a[0]),direction(vertices[1],b[0])
    if not direction0 or direction0!=direction1:
        return {'status':'inconsistent vertex direction on component','directions':[direction0,direction1]}
    span=hi-lo
    phase=lambda t,side:(t-lo)if side==0 else (2*span-(t-lo))
    phi0,phi1=phase(t0,a[0]),phase(t1,b[0])
    length=direction0*(phi1-phi0)
    if length<0:length+=2*span
    if not length>0:return {'status':'coincident phase endpoints'}
    enclosedTurns=0
    for t in (iv.mpf(0),span):
        dx=direction0*(t-phi0)
        if dx<0:dx+=2*span
        enclosedTurns+=0<dx<length

    finite=[]
    componentWitnesses=[]
    charts=len(q['chart'][1:-1])
    pos=[]
    failed=0
    for h in q['chart'][1:-1]:
        v=V(h);ok=[z for l,u,z in candidates(angle(v))if l==lo and u==hi]
        if len(ok)!=1:
            failed+=1;continue
        t=ok[0]
        guess=side(v,t)
        if guess is None:
            failed+=1;continue
        k,e,wrong=guess
        componentWitnesses.append(e)
        dx=direction0*(phase(t,k)-phi0)
        if dx<0:dx+=2*span
        if 0<dx<length:
            finite.append(e)
            pos.append(dx)
    status='finite two-turn component'
    if max(a[1],b[1])>10**12:status='vertex discrepancy at 1 nm'
    elif max(componentWitnesses,default=0)>10**12 or failed:status='component chart discrepancy at 1 nm'
    return {'status':status,'windowCount':len(windows),'startSupport':i,'enclosedTurns':enclosedTurns,
            'vertexSeedUpperZeptometres':[a[1],b[1]],'chartComponentCompared':len(componentWitnesses),
            'chartFiniteCompared':len(finite),'chartAvailable':charts,'chartUnassigned':failed,
            'chartComponentUpperZeptometres':max(componentWitnesses,default=0),
            'chartFiniteUpperZeptometres':max(finite,default=0),
            'chartFiniteOrdered':all(a<b for a,b in zip(pos,pos[1:])),
            'chartCyclicOrder':len(pos)>1 and
                sum(a>b for a,b in zip(pos,pos[1:]+pos[:1]))==1 and
                all(a<b or a>b for a,b in zip(pos,pos[1:]+pos[:1])),
            'spanRadians':float(span.b)}
prior={(q["h"],q["edge"]):q for q in map(json.loads,Path(sys.argv[2]).open())}
for l in Path(sys.argv[1]).open():
    q=json.loads(l)
    if prior[q['h'],q['edge']]['status']=='certified' or not q['vertices'] or not all(q['vertices']):
        continue
    b=[component(q,i)for i in (0,1)]
    z=[x for x in b if 'vertexSeedUpperZeptometres' in x]
    if z:
        out=min(z,key=lambda a:max(a['vertexSeedUpperZeptometres']))
    else:out={'status':'finite component not certified'}
    out['controls']=[b[i]['status']for i in (0,1)]
    print(json.dumps({**{k:q[k]for k in ('h','edge','curve','code','group')},**out},separators=(',',':')))
