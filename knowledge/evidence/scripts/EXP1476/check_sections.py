"""Certify generator roots on the stored cone and cylinder."""
from fractions import Fraction
import json
import math
from pathlib import Path
import struct
import sys
from mpmath import iv

iv.dps=int(sys.argv[2]) if len(sys.argv)>2 else 60
f=lambda h:Fraction(struct.unpack('<d',bytes.fromhex(h))[0])
frac=lambda a:iv.mpf(a.numerator)/a.denominator
d=lambda h:frac(f(h))
v=lambda xs:[d(x)for x in xs]
dot=lambda a,b:sum(x*y for x,y in zip(a,b))
sub=lambda a,b:[x-y for x,y in zip(a,b)]
add=lambda a,b:[x+y for x,y in zip(a,b)]
mul=lambda a,b:[x*b for x in a]
cross=lambda a,b:[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
sq=lambda a:sum(x**2 for x in a)
norm=lambda a:iv.sqrt(sq(a))
unit=lambda a:mul(a,1/norm(a))
sgn=lambda a:1 if a>0 else -1 if a<0 else 0
U=lambda a:math.ceil(math.nextafter(float(a.b)*1e21,math.inf))
L=lambda a:math.floor(math.nextafter(float(a.a)*1e21,-math.inf))
TAU=2*iv.pi


def check(row,i):
    if row.get('refused'):return {'status':row['refused']}
    S={q['type']:q for q in row['supports']}
    cone,cyl=S['CONE'],S['CYLINDER']
    kF=f(cone['sin'])/f(cone['cos'])
    if not kF:return {'status':'zero cone slope'}
    k=frac(kF)
    A,B=unit(v(cone['a'])),unit(v(cyl['a']))
    C=sub(v(cone['p']),mul(A,d(cone['radius'])/k))
    Q,R=v(cyl['p']),d(cyl['radius'])
    ca,ba=([f(x)for x in q['a']]for q in (cone,cyl))
    exact=1-(1+kF**2)*dot(ca,ba)**2/(dot(ca,ca)*dot(ba,ba))
    parallel=not any(cross(ca,ba))
    if parallel:return {'status':'exactly parallel generator axes'}
    ortho=lambda p,a:sub(p,mul(a,dot(p,a)))
    nc=lambda p:sub(sub(p,C),mul(A,(1+k**2)*dot(sub(p,C),A)))
    ny=lambda p:ortho(sub(p,Q),B)
    c0,a0=(C,A)if i==0 else (Q,B)
    rawVertex=row.get('vertices')
    closed=rawVertex is None
    if closed:
        a,b=row['start'],row['end']
        if not a or not b or not a[1] or a!=b or row['types']!=['H','H']:
            return {'status':'no admitted closed seed'}
        P=[v(a[1]),v(a[1])]
    elif all(rawVertex):
        P=[v(a)for a,t in rawVertex]
    else:return {'status':'missing EDGE vertices'}
    candidates=[ortho(sub(p,c0),a0) for p in P]
    if any(not norm(q)>iv.mpf('1e-15')for q in candidates):
        return {'status':'degenerate vertex azimuth'}
    orient=(-1)**sum(s['sense']=='-'for s in row['supports'])*(1 if row['edgeSense']else -1)
    def tangent(p):
        q={'CONE':nc(p),'CYLINDER':ny(p)}
        a=cross(*(q[s['type']]for s in row['supports']))
        return dot(a,cross(a0,unit(ortho(sub(p,c0),a0))))*orient
    reverse=not closed and float(abs(tangent(P[1])).b)>float(abs(tangent(P[0])).b)
    if reverse:P.reverse();orient=-orient
    direction=sgn(tangent(P[0]))
    if not direction or not sgn(tangent(P[1]))==direction:
        return {'status':'endpoint azimuth directions inconsistent'}
    X=unit(ortho(sub(P[0],c0),a0))
    Y=cross(a0,X)
    E=unit(ortho(sub(P[1],c0),a0))
    angle=direction*TAU if closed or P[0]==P[1] else iv.atan2(dot(E,Y),dot(E,X))
    if not sgn(angle):return {'status':'ambiguous azimuth interval'}
    if direction!=sgn(angle):angle+=direction*TAU
    def quadratic(x):
        E=add(mul(X,iv.cos(x)),mul(Y,iv.sin(x)))
        if i==0:
            pt=C
            g=add(A,mul(E,k))
            r=ortho(g,B)
            w=ortho(sub(C,Q),B)
            aa=sq(r);bb=dot(w,r);cc=sq(w)-R**2
            D=aa*R**2-sq(cross(w,r))
        else:
            pt=add(Q,mul(E,R))
            g=B
            w=sub(pt,C)
            aa=frac(exact)
            bb=dot(w,B)-(1+k**2)*dot(w,A)*dot(A,B)
            cc=sq(w)-(1+k**2)*dot(w,A)**2
            D=bb**2-aa*cc
        return aa,bb,cc,D,pt,g

    def at(theta,side):
        a,b,c,D,p,g=quadratic(theta)
        if i==1 and exact==0:
            if not sgn(b):return None
            z=-c/(2*b)
        else:
            if not sgn(a) or not D>0:return None
            z=(-b+side*iv.sqrt(D))/a
        q=add(p,mul(g,z))
        nappe=k*dot(sub(q,C),A)
        return q,nappe

    def endpoint_sign(p,theta):
        a,b,*_=quadratic(theta)
        h=dot(sub(p,c0),a0)
        return sgn(a*h+b)

    if i==1 and exact==0:side=0
    else:
        s=(endpoint_sign(P[0],iv.mpf(0)),endpoint_sign(P[1],angle))
        if s[0]!=s[1]or not s[0]:return {'status':'different or unclear quadratic roots'}
        side=s[0]
    pending=[(Fraction(0),Fraction(1),0)]
    boxes=trials=0
    minNappe=math.inf
    while pending:
        trials+=1
        if trials>4096:return {'status':'interval budget exhausted'}
        a,b,depth=pending.pop()
        th=iv.mpf([frac(a),frac(b)])*angle
        p=at(th,side)
        if p is not None and p[1]>0:
            boxes+=1;minNappe=min(minNappe,L(p[1]));continue
        if p is not None and p[1]<0 or depth>=42:
            return {'status':'root or cone nappe cannot be bounded'}
        m=(a+b)/2;pending.extend(((a,m,depth+1),(m,b,depth+1)))

    gaps=[U(norm(sub(p,at(t,side)[0])))for p,t in zip(P,(iv.mpf(0),angle))]
    if reverse:gaps.reverse()
    chosen=[]
    wrong=[]
    wrongOnly=0
    for raw in row['chart'][1:-1]:
        p=v(raw)
        X0=unit(ortho(sub(p,c0),a0))
        t=iv.atan2(dot(X0,Y),dot(X0,X))
        if sgn(t)==-direction:t+=direction*TAU
        if not (sgn(t)==direction and abs(t)<abs(angle)-iv.mpf('1e-12') and abs(t)>iv.mpf('1e-12')):
            continue
        x,z=at(t,side),at(t,-side)
        if x is None:continue
        q=U(norm(sub(p,x[0])))
        chosen.append(q)
        if z is not None and z[1]>0 and side:
            r=U(norm(sub(p,z[0])))
            wrong.append(r)
            wrongOnly+=q>10**12 and r<=10**12
    status='analytic section'
    if max(gaps)>10**12:status='vertex discrepancy at 1 nm'
    elif max(chosen,default=0)>10**12:status='chart discrepancy at 1 nm'
    return {'status':status,'support':'cone' if i==0 else 'cylinder','side':side,'reverse':reverse,
            'endpointUpperZeptometres':gaps,'chartCompared':len(chosen),'chartAllInterior':max(0,len(row['chart'])-2),
            'chartUpperZeptometres':max(chosen,default=0),'oppositeOnlyChartWithin1nm':wrongOnly,
            'nappeLowerZeptometres':minNappe,'boxes':boxes}

for l in Path(sys.argv[1]).open():
    row=json.loads(l)
    q=[check(row,i)for i in (0,1)]
    viable=[x for x in q if 'endpointUpperZeptometres'in x]
    out=min(viable,key=lambda t:max(t['endpointUpperZeptometres']))if viable else {'status':'not certified'}
    out['controls']=[t['status']for t in q]
    print(json.dumps({**{k:row[k]for k in ('h','edge','code','curve','group','types')},**out},separators=(',',':')))
