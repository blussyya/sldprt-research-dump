"""Read the cone elevation on a parallel cylinder generator."""
from fractions import Fraction
import json
import math
from pathlib import Path
import struct
import sys
from mpmath import iv

iv.dps=int(sys.argv[2]) if len(sys.argv)>2 else 60
f=lambda h:Fraction(struct.unpack('<d',bytes.fromhex(h))[0])
d=lambda h:iv.mpf(f(h).numerator)/f(h).denominator
V=lambda xs:[d(x)for x in xs]
dot=lambda a,b:sum(x*y for x,y in zip(a,b))
sub=lambda a,b:[x-y for x,y in zip(a,b)]
add=lambda a,b:[x+y for x,y in zip(a,b)]
mul=lambda a,b:[x*b for x in a]
cross=lambda a,b:[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
norm=lambda a:iv.sqrt(sum(x**2 for x in a))
unit=lambda a:mul(a,1/norm(a))
sgn=lambda a:1 if a>0 else -1 if a<0 else 0
U=lambda a:math.ceil(math.nextafter(float(a.b)*1e21,math.inf))
L=lambda a:math.floor(math.nextafter(float(a.a)*1e21,-math.inf))
F=lambda q:iv.mpf(q.numerator)/q.denominator
TAU=2*iv.pi


def check(row):
    if row.get('refused'):return None
    S={s['type']:s for s in row['supports']}
    c,s=S['CONE'],S['CYLINDER']
    ax,ay=([f(x)for x in r['a']]for r in (c,s))
    if any(cross(ax,ay)):return None
    A,B=unit(V(c['a'])),unit(V(s['a']))
    k=d(c['sin'])/d(c['cos'])
    C=sub(V(c['p']),mul(A,d(c['radius'])/k))
    Q,R=V(s['p']),d(s['radius'])
    Praw=row['vertices'];closed=Praw is None
    if closed:
        x,y=(row[h]for h in ('start','end'))
        if not x or not y or x!=y or x[0]!='H'or not x[1]:return {'status':'no closed H seed'}
        P=[V(x[1]),V(x[1])]
    elif all(Praw):P=[V(p)for p,t in Praw]
    else:return {'status':'missing EDGE vertex'}
    ortho=lambda x,a:sub(x,mul(a,dot(x,a)))
    directionFactors=(-1)**sum(s['sense']=='-'for s in row['supports'])*(1 if row['edgeSense']else -1)
    def theta_dir(p):
        z=sub(p,C);t=ortho(sub(p,Q),B)
        g={'CYLINDER':t,'CONE':sub(z,mul(A,(1+k**2)*dot(z,A)))}
        return sgn(dot(cross(*(g[x['type']]for x in row['supports'])),cross(B,t))*directionFactors)
    direction=theta_dir(P[0])
    if not direction or theta_dir(P[1])!=direction:return {'status':'vertex directions not decided'}
    X=unit(ortho(sub(P[0],Q),B))
    Y=cross(B,X)
    W=unit(ortho(sub(P[1],Q),B))
    phi=TAU*direction if closed or P[0]==P[1] else iv.atan2(dot(W,Y),dot(W,X))
    if not sgn(phi):return {'status':'ambiguous angular span'}
    if sgn(phi)!=direction:phi+=direction*TAU
    def foot(th):
        p=add(Q,mul(add(mul(X,iv.cos(th)),mul(Y,iv.sin(th))),R))
        z=sub(p,C)
        rho=norm(ortho(z,A))
        return add(p,mul(A,rho/k-dot(z,A))),rho

    delta=ortho(sub(Q,C),A)
    minimum=abs(norm(delta)-R)
    if minimum>0:gap=L(minimum);boxes=1
    else:
        if closed:return {'status':'full ring can meet cone apex'}
        pending=[(Fraction(0),Fraction(1),0)]
        gap=math.inf;boxes=tries=0
        while pending:
            a,b,dep=pending.pop();tries+=1
            if tries>=4096:return {'status':'interval budget exhausted'}
            _,r=foot(iv.mpf([F(a),F(b)])*phi)
            if r>0:
                gap=min(gap,L(r));boxes+=1;continue
            if dep==42:return {'status':'arc can meet cone apex'}
            m=(a+b)/2
            pending.extend(((a,m,dep+1),(m,b,dep+1)))
    endpoints=[U(norm(sub(p,foot(t)[0])))for p,t in zip(P,(iv.mpf(0),phi))]
    chart=[]
    for q in row['chart'][1:-1]:
        p=V(q);w=ortho(sub(p,Q),B)
        t=iv.atan2(dot(w,Y),dot(w,X))
        if sgn(t)==-direction:t+=direction*TAU
        if sgn(t)!=direction or not abs(t)<abs(phi)-iv.mpf('1e-12') or not abs(t)>iv.mpf('1e-12'):continue
        chart.append(U(norm(sub(p,foot(t)[0]))))
    return {'status':'analytic section' if max(endpoints)<=10**12 and max(chart,default=0)<=10**12 else 'vertex or chart discrepancy at 1 nm',
            'closed':closed,'endpointUpperZeptometres':endpoints,'chartAllInterior':max(0,len(row['chart'])-2),
            'chartCompared':len(chart),'chartUpperZeptometres':max(chart,default=0),
            'boxes':boxes,'coneApexRadialLowerZeptometres':gap}

for l in Path(sys.argv[1]).open():
    row=json.loads(l);q=check(row)
    if q is not None:
        print(json.dumps({**{k:row[k]for k in ('h','edge','code','curve','group','types')},**q},separators=(',',':')))
