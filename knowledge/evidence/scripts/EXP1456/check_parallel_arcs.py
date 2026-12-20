"""Represent parallel-axis trims as a continuous algebraic branch."""
from collections import Counter
from fractions import Fraction
import math
import json
from pathlib import Path
import struct
import sys

from mpmath import iv

iv.dps=int(sys.argv[2]) if len(sys.argv)>2 else 70
f=lambda h:Fraction(struct.unpack('<d',bytes.fromhex(h))[0])
d=lambda h:iv.mpf(f(h).numerator)/iv.mpf(f(h).denominator)
v=lambda a:[d(x) for x in a]
dot=lambda a,b:sum(x*y for x,y in zip(a,b))
mul=lambda a,s:[x*s for x in a]
sub=lambda a,b:[x-y for x,y in zip(a,b)]
add=lambda a,b:[x+y for x,y in zip(a,b)]
cross=lambda a,b:[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
sq=lambda x:x**2
mag=lambda a:iv.sqrt(sum(sq(x) for x in a))
unit=lambda a:mul(a,1/mag(a))
RAD=iv.mpf('1e-30')


def minbound(data):
    return min(math.nextafter(float(x.a),-math.inf) for x in data)


def maxbound(data):
    return max(math.nextafter(float(x.b),math.inf) for x in data)


def examine(k,chart):
    raw={q['type']:q for q in k['supports']}
    c,t=raw['CYLINDER'],raw['TORUS']
    if any(cross([f(x)for x in c['a']],[f(x)for x in t['a']])):
        return {'status':'axes not exactly parallel'}
    C,A,r=v(c['p']),unit(v(c['a'])),d(c['r'])
    T,R,s=v(t['p']),d(t['R']),d(t['r'])
    V=[v(p) for p,_ in k['vertices']]
    perpendicular=lambda p:sub(p,mul(A,dot(p,A)))
    W=[perpendicular(sub(p,C)) for p in V]
    X=unit(W[0])
    Y=cross(A,X)
    U=unit(W[1])
    cos,sin=dot(U,X),dot(U,Y)
    angle=iv.atan2(sin,cos)
    if angle.a<=0<=angle.b:
        return {'status':'azimuth interval ambiguous'}
    D=perpendicular(sub(C,T))
    ax=dot(sub(C,T),A)

    def radial(x):
        return add(mul(X,iv.cos(x)),mul(Y,iv.sin(x)))

    def inner(x):
        q=add(D,mul(radial(x),r))
        return s**2-(mag(q)-R)**2

    heights=[dot(sub(p,T),A) for p in V]
    if all(a>RAD for a in heights):side=1
    elif all(a< -RAD for a in heights):side=-1
    else:return {'status':'vertex axial signs ambiguous'}
    P0=add(D,mul(X,r))
    Gt=add(mul(P0,1-R/mag(P0)),mul(A,heights[0]))
    # With parallel axes, the torus gradient sign along the generator is the axial side.
    grads={'CYLINDER':X,'TORUS':Gt}
    g=cross(*(grads[q['type']] for q in k['supports']))
    s0=(1 if k['edgeSense'] else -1)*(-1)**sum(q['sense']=='-' for q in k['supports'])
    signed=dot(g,Y)*s0
    if signed>RAD: direction=1
    elif signed< -RAD: direction=-1
    else:return {'status':'azimuth tangent sign ambiguous'}
    if direction==1 and angle<0:angle+=2*iv.pi
    if direction==-1 and angle>0:angle-=2*iv.pi
    shortest=abs(angle)<iv.pi
    todo=[(Fraction(0),Fraction(1),0)]
    margins=[]
    while todo:
        a,b,depth=todo.pop()
        t=iv.mpf([iv.mpf(a.numerator)/a.denominator,iv.mpf(b.numerator)/b.denominator])*angle
        q=inner(t)
        if q>0:margins.append(q);continue
        if q<0:return {'status':'directed arc leaves support','shortest':shortest}
        if depth==24:return {'status':'could not bound discriminant','shortest':shortest}
        m=(a+b)/2;todo.extend(((a,m,depth+1),(m,b,depth+1)))

    err=[]
    for theta,p in zip([iv.mpf(0),angle],V):
        dv=radial(theta)
        z=-ax+side*iv.sqrt(inner(theta))
        P=add(C,add(mul(dv,r),mul(A,z)))
        err.append(mag(sub(p,P)))
    inside=[]
    opposite=[]
    for x in chart[1:-1]:
        p=v(x)
        W=unit(perpendicular(sub(p,C)))
        theta=iv.atan2(dot(W,Y),dot(W,X))
        if direction==1 and theta<0:theta+=2*iv.pi
        if direction==-1 and theta>0:theta-=2*iv.pi
        if not (abs(theta)<abs(angle)-iv.mpf('1e-12') and abs(theta)>iv.mpf('1e-12')):
            continue
        if not ((direction>0 and theta>0) or (direction<0 and theta<0)):
            continue
        H=iv.sqrt(inner(theta))
        X0=add(C,mul(radial(theta),r))
        P=add(X0,mul(A,-ax+side*H))
        Q=add(X0,mul(A,-ax-side*H))
        inside.append(mag(sub(p,P)))
        opposite.append(mag(sub(p,Q)))
    return {'status':'certified','side':side,'direction':direction,'shortest':shortest,
            'angleRadians':float(abs(angle).b),'discriminantSquareMetresLower':minbound(margins),
            'intervalBoxes':len(margins),'vertexToAnalyticEndpointMetresUpper':maxbound(err),
            'chartInteriorUsed':len(inside),'chartInteriorAll':max(0,len(chart)-2),
            'chartInteriorMetresUpper':maxbound(inside) if inside else None,
            'oppositeChartMetresLower':minbound(opposite) if opposite else None}

for line in Path(sys.argv[1]).open():
    q=json.loads(line)
    result=examine(q['stored'],q['chart'])
    print(json.dumps({**{k:q[k] for k in ('h','edge','curve','code','group')},**result},separators=(',',':')))
