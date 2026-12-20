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
    seed=V(q['start'][1])
    def angle(p):
        v=sub(p,C)
        return iv.atan2(dot(v,Y),dot(v,N))
    def candidates(t):
        for a,b in windows:
            for k in (-1,0,1):
                x=t+k*TAU
                if a<x<b:
                    yield a,b,x
    select=list(candidates(angle(seed)))
    if len(select)!=1:return {'status':'seed does not choose a unique inside window'}
    lo,hi,t0=select[0]

    def points(theta):
        P=add(C,mul(add(mul(N,iv.cos(theta)),mul(Y,iv.sin(theta))),r))
        p=sub(P,Q)
        rr=R**2-dot(p,N)**2
        if not rr>0:return None
        b=-dot(p,U0)
        s=iv.sqrt(rr)
        return [add(P,mul(A,(b-s)/normW)),add(P,mul(A,(b+s)/normW))]
    seedPair=points(t0)
    if seedPair is None:return {'status':'seed root unproved'}
    ds=[U(norm(sub(x,seed)))for x in seedPair]
    side=min(range(2),key=lambda j:ds[j])
    if max(ds)<=10**12:return {'status':'singular seed'}
    nc=unit(ortho(sub(seed,C),A));nt=unit(ortho(sub(seed,Q),B))
    g=[nc,nt]
    if i==1:g.reverse()
    s0=(-1)**sum(s['sense']=='-'for s in S)*(1 if q['edgeSense']else -1)
    orient=dot(cross(*g),cross(A,nc))*s0
    forward=True if orient>0 else False if orient<0 else None
    if forward is None:return {'status':'starting orientation ambiguous'}
    span=hi-lo
    checked=[]
    order=[]
    failed=0
    for raw in q['chart'][1:-1]:
        p=V(raw)
        eligible=[x for a,b,x in candidates(angle(p))if a==lo and b==hi]
        if len(eligible)!=1:
            failed+=1;continue
        t=eligible[0]
        pair=points(t)
        if pair is None:
            failed+=1;continue
        D=[U(norm(sub(p,x)))for x in pair]
        k=min(range(2),key=lambda i:D[i])
        checked.append(D[k])
        # After the first turning point the other root returns across the same window.
        x0=(t-lo)if forward else (hi-t)
        a0=(t0-lo)if forward else (hi-t0)
        a=x0-a0 if k==side else 2*span-x0-a0
        if a<0:a+=2*span
        order.append(a)
    return {'status':'closed two-turn component','windowCount':len(windows),'startSupport':i,
            'seedUpperZeptometres':ds[side], 'spanRadians':float(span.b),
            'chartPassed':sum(x<=10**12 for x in checked),'chartAvailable':max(0,len(q['chart'])-2),
            'chartUnassigned':failed,'chartUpperZeptometres':max(checked)if checked else None,
            'chartMonotoneForward':all(a<b for a,b in zip(order,order[1:])),
            'chartMonotoneReverse':all(a>b for a,b in zip(order,order[1:]))}

prior={(q['h'],q['edge']):q for q in map(json.loads,Path(sys.argv[2]).open())}
for l in Path(sys.argv[1]).open():
    q=json.loads(l)
    if prior[q['h'],q['edge']]['status']=='certified' or q['vertices'] is not None or q['types']!=['H','H']:
        continue
    b=[component(q,i)for i in (0,1)]
    z=[x for x in b if x['status']=='closed two-turn component']
    if z:
        out=min(z,key=lambda a:a['seedUpperZeptometres'])
        if out['seedUpperZeptometres']>10**12 or out['chartPassed']!=out['chartAvailable']:
            out['status']='closed candidate not corroborated'
    else:out={'status':'closed component not certified'}
    out['controls']=[b[i]['status']for i in (0,1)]
    print(json.dumps({**{k:q[k]for k in ('h','edge','curve','code','group')},**out},separators=(',',':')))
