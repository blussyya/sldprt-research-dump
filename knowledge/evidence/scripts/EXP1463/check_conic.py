"""Read and check an exact conic branch before using stored chart points."""
from fractions import Fraction
import json
import math
from pathlib import Path
import struct
import sys

from mpmath import iv

iv.dps=int(sys.argv[2]) if len(sys.argv)>2 else 60
f=lambda q:Fraction(struct.unpack('<d',bytes.fromhex(q))[0])
frac=lambda q:iv.mpf(q.numerator)/q.denominator
d=lambda q:frac(f(q))
v=lambda q:[d(x) for x in q]
dot=lambda a,b:sum(x*y for x,y in zip(a,b))
plus=lambda a,b:[x+y for x,y in zip(a,b)]
sub=lambda a,b:[x-y for x,y in zip(a,b)]
mul=lambda a,s:[x*s for x in a]
cross=lambda a,b:[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
norm=lambda a:iv.sqrt(sum(x**2 for x in a))
unit=lambda a:mul(a,1/norm(a))
sgn=lambda a:1 if a>0 else -1 if a<0 else 0
lo=lambda a:math.nextafter(float(a.a),-math.inf)
hi=lambda a:math.nextafter(float(a.b),math.inf)
sinh_scalar=lambda a:(iv.exp(a)-iv.exp(-a))/2
cosh_scalar=lambda a:(iv.exp(a)+iv.exp(-a))/2
sinh=lambda t:iv.mpf([sinh_scalar(t.a).a,sinh_scalar(t.b).b])
cosh=lambda t:iv.mpf([cosh_scalar(abs(t).a).a,cosh_scalar(abs(t).b).b])
asinh=lambda a:iv.ln(a+iv.sqrt(1+a**2))
TAU=2*iv.pi
up_zm=lambda a:math.ceil(math.nextafter(hi(a)*1e21,math.inf))
down_zm=lambda a:math.floor(math.nextafter(lo(a)*1e21,-math.inf))


def examine(row):
    if row.get('refused'):return {'status':row['refused']}
    if not row['vertices'] or not all(row['vertices']):return {'status':'missing finite vertices'}
    S={s['type']:s for s in row['supports']}
    cone,plane=S['CONE'],S['PLANE']
    if not f(cone['sin']) or not f(cone['cos']):return {'status':'degenerate cone angle'}
    A,N=unit(v(cone['a'])),unit(v(plane['n']))
    exactA,exactN=([f(x) for x in k]for k in (cone['a'],plane['n']))
    kt=f(cone['sin'])/f(cone['cos']);K=frac(kt)
    exactLambda=1-(1+kt**2)*(1-dot(exactA,exactN)**2/(dot(exactA,exactA)*dot(exactN,exactN)))
    kind='ellipse' if exactLambda>0 else 'hyperbola' if exactLambda<0 else 'parabola'
    L=frac(exactLambda)
    apex=sub(v(cone['p']),mul(A,d(cone['radius'])/K))
    h0=dot(sub(v(plane['p']),apex),N)
    O=plus(apex,mul(N,h0))
    a=dot(A,N)
    if any(cross(exactA,exactN)):
        U=unit(sub(A,mul(N,a)))
    else:
        U=unit(sub(v(plane['x']),mul(N,dot(N,v(plane['x'])))))
    W=cross(N,U)
    b=dot(A,U)
    c=1+K**2
    z0=h0*a
    M=-c*z0*b
    Q=h0**2-c*z0**2
    V=[v(p)for p,t in row['vertices']]
    xy=lambda p:(dot(sub(p,O),U),dot(sub(p,O),W))
    source=list(map(xy,V))
    branch=None
    if kind=='parabola':
        if not sgn(M):return {'kind':kind,'status':'degenerate parabola'}
        inv=lambda y:y[1]
        comp=lambda t:(-(t**2+Q)/(2*M),t)
        deriv=lambda t:(-t/M,iv.mpf(1))
    else:
        C=-M/L
        q=Q-M**2/L
        if kind=='ellipse':
            if not q<0:return {'kind':kind,'status':'no real ellipse'}
            r,s=iv.sqrt(-q/L),iv.sqrt(-q)
            inv=lambda y:iv.atan2(y[1]/s,(y[0]-C)/r)
            comp=lambda t:(C+r*iv.cos(t),s*iv.sin(t))
            deriv=lambda t:(-r*iv.sin(t),s*iv.cos(t))
        elif q>0:
            r,s=iv.sqrt(-q/L),iv.sqrt(q)
            branch=sgn(source[0][0]-C)
            if not branch or branch!=sgn(source[1][0]-C):
                return {'kind':kind,'status':'different hyperbola components'}
            inv=lambda y:asinh(y[1]/s)
            comp=lambda t:(C+branch*r*cosh(t),s*sinh(t))
            deriv=lambda t:(branch*r*sinh(t),s*cosh(t))
        elif q<0:
            r,s=iv.sqrt(q/L),iv.sqrt(-q)
            branch=sgn(source[0][1])
            if not branch or branch!=sgn(source[1][1]):
                return {'kind':kind,'status':'different hyperbola components'}
            inv=lambda y:asinh((y[0]-C)/r)
            comp=lambda t:(C+r*sinh(t),branch*s*cosh(t))
            deriv=lambda t:(r*cosh(t),branch*s*sinh(t))
        else:return {'kind':kind,'status':'degenerate conic centre'}
    t0,t1=map(inv,source)
    def point(t):
        x,y=comp(t)
        return plus(O,plus(mul(U,x),mul(W,y)))
    def oriented(i,t):
        r=sub(V[i],apex)
        g=sub(r,mul(A,c*dot(r,A)))
        D={'CONE':g,'PLANE':N}
        signed=(-1)**sum(s['sense']=='-' for s in row['supports'])*(1 if row['edgeSense']else -1)
        x,y=deriv(t)
        return sgn(signed*dot(cross(*(D[s['type']]for s in row['supports'])),plus(mul(U,x),mul(W,y))))
    s0,s1=oriented(0,t0),oriented(1,t1)
    if not s0 or s0!=s1:
        return {'kind':kind,'status':'endpoint orientation ambiguous','directions':[s0,s1]}
    if kind=='ellipse':
        diff=iv.atan2(iv.sin(t1-t0),iv.cos(t1-t0))
        if not sgn(diff):return {'kind':kind,'status':'coincident angular endpoints'}
        if sgn(diff)!=s0:diff+=s0*TAU
        t1=t0+diff
    else:
        diff=t1-t0
        if sgn(diff)!=s0:
            return {'kind':kind,'status':'edge direction opposes native orientation','directions':[s0,sgn(diff)]}
    sec=iv.mpf([min(t0.a,t1.a),max(t0.b,t1.b)])
    phys=K*(z0+b*comp(sec)[0])
    if not phys>0:
        # The quadratic also describes the other nappe; require the stored cone side.
        return {'kind':kind,'status':'no positive nappe enclosure','radialNappeMetres':[lo(phys),hi(phys)],
                'vertexNappeMetres':[hi(K*(z0+b*comp(t)[0]))for t in (t0,t1)]}
    endpoints=[up_zm(norm(sub(p,point(t))))for p,t in zip(V,(t0,t1))]
    endpoint=max(endpoints)
    measured=[]
    compared=0
    available=max(0,len(row['chart'])-2)
    for q in row['chart'][1:-1]:
        p=v(q)
        t=inv(xy(p))
        if kind=='ellipse':
            offset=iv.atan2(iv.sin(t-t0),iv.cos(t-t0))
            if sgn(offset)==-s0:offset+=s0*TAU
            t=t0+offset
        else:
            offset=t-t0
        if sgn(offset)!=s0 or not abs(offset)<abs(diff):
            continue
        compared+=1
        measured.append(up_zm(norm(sub(p,point(t)))))
    return {'kind':kind,'status':'certified','branch':branch,'vertexUpperZeptometres':endpoint,'vertexIndividualUpperZeptometres':endpoints,
            'radialNappeLowerZeptometres':down_zm(phys),'chartAllInterior':available,'chartCompared':compared,
            'chartUpperZeptometres':max(measured)if measured else None,
            'bodyResolutionLowerZeptometres':down_zm(d(row['bodyResLinear']))if row['bodyResLinear'] else None,
            'bodyOwnerUnique':row['ownerUnique'],
            'edgeToleranceMetres':float(f(row['edgeTolerance']))if row['edgeTolerance'] else None,
            'vertexTolerancesMetres':[float(f(t))if t else None for p,t in row['vertices']]}

for line in Path(sys.argv[1]).open():
    r=json.loads(line)
    if len(sys.argv)>3 and r['h'][:8]!=sys.argv[3]:continue
    out=examine(r)
    print(json.dumps({**{k:r[k]for k in ('h','edge','group','code','curve','wrapped')},**out},separators=(',',':')))
