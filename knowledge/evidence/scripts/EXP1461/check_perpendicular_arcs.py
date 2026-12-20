"""Use the torus meridian angle to bound perpendicular-axis trims."""
from fractions import Fraction
import json
import math
from pathlib import Path
import struct
import sys
from mpmath import iv

iv.dps=int(sys.argv[2]) if len(sys.argv)>2 else 60
ratio=lambda x:Fraction(struct.unpack('<d',bytes.fromhex(x))[0])
f=lambda x:iv.mpf(ratio(x).numerator)/ratio(x).denominator
v=lambda x:[f(y)for y in x]
dot=lambda a,b:sum(s*t for s,t in zip(a,b))
add=lambda a,b:[s+t for s,t in zip(a,b)]
sub=lambda a,b:[s-t for s,t in zip(a,b)]
mul=lambda a,b:[s*b for s in a]
cross=lambda a,b:[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
norm=lambda a:iv.sqrt(sum(x**2 for x in a))
unit=lambda a:mul(a,1/norm(a))
A=lambda a:iv.mpf(a.numerator)/a.denominator
lo=lambda x:math.nextafter(float(x.a),-math.inf)
hi=lambda x:math.nextafter(float(x.b),math.inf)
sgn=lambda x:1 if x>0 else -1 if x<0 else 0
tol=iv.mpf('1e-12')


def check(k,chart):
    S={s['type']:s for s in k['supports']}
    c,t=S['CYLINDER'],S['TORUS']
    if dot(*([ratio(x)for x in s['a']]for s in (c,t))):
        return {'status':'axes not exactly perpendicular'}
    C,T=v(c['p']),v(t['p'])
    A1,B=unit(v(c['a'])),unit(v(t['a']))
    Y=cross(A1,B)
    r,R,rC=f(t['r']),f(t['R']),f(c['r'])
    center=sub(C,T)
    cb,cy=dot(center,B),dot(center,Y)
    V=[sub(v(p),T) for p,_ in k['vertices']]
    oriented=((-1)**sum(s['sense']=='-' for s in k['supports']))*(1 if k['edgeSense'] else -1)
    local=[]
    for p in V:
        x,y,z=(dot(p,U)for U in (B,Y,A1))
        rho=iv.sqrt(y**2+z**2)
        radial=sub(p,mul(B,x))
        nC=unit(add(mul(B,x-cb),mul(Y,y-cy)))
        nT=unit(add(mul(B,x),mul(radial,1-R/rho)))
        N={'CYLINDER':nC,'TORUS':nT}
        h=cross(*(N[s['type']]for s in k['supports']))
        dphi=((rho-R)*dot(h,B)-x*dot(h,mul(radial,1/rho)))/r**2
        local.append((x,y,z,rho,dphi))
    rev=hi(abs(local[1][4]))>hi(abs(local[0][4]))
    if rev:
        V.reverse();local.reverse();oriented=-oriented
    s=sgn(local[0][4]*oriented)
    if not s or hi(abs(local[0][4]))<=1e-8:return {'status':'unknown meridian orientation'}
    sigY={sgn(y-cy)for _,y,*_ in local if abs(y-cy)>tol}
    sigZ={sgn(z)for _,_,z,*_ in local if abs(z)>tol}
    if len(sigY)!=1 or len(sigZ)!=1:return {'status':'ambiguous branch sign'}
    sy,sz=next(iter(sigY)),next(iter(sigZ))
    rel=[iv.atan2(x,rho-R)for x,y,z,rho,d in local]
    phi0=rel[0]
    # Relative atan2 avoids subtracting independent wrap choices.
    delta=iv.atan2(iv.sin(rel[1]-phi0),iv.cos(rel[1]-phi0))
    if not sgn(delta):return {'status':'ambiguous angular span'}
    if sgn(delta)!=s:delta+=s*2*iv.pi

    def rad(phi):
        x=r*iv.sin(phi)
        g=rC**2-(x-cb)**2
        if not g>0:return None,g,None
        y=cy+sy*iv.sqrt(g)
        rho=R+r*iv.cos(phi)
        h=rho**2-y**2
        return (x,y,h),g,h

    def bound(b):
        pending=[(Fraction(0),b,0)]
        amin,bmin=math.inf,math.inf
        n=0
        while pending:
            u,w,d=pending.pop()
            theta=phi0+iv.mpf([A(u),A(w)])*delta
            p,x,y=rad(theta)
            if p is not None and y>0:
                amin,bmin,n=min(amin,lo(x)),min(bmin,lo(y)),n+1
                continue
            if x<0 or y is not None and y<0:return None
            if d==44:return None
            m=(u+w)/2
            pending.extend(((u,m,d+1),(m,w,d+1)))
        return (n,amin,bmin)

    def point(phi,flip_y=1,flip_z=1):
        ts=r*iv.sin(phi)
        rc2=rC**2-(ts-cb)**2
        if not rc2>0:return None
        y=cy+flip_y*sy*iv.sqrt(rc2)
        z2=(R+r*iv.cos(phi))**2-y**2
        if not z2>0:return None
        return add(add(mul(B,ts),mul(Y,y)),mul(A1,flip_z*sz*iv.sqrt(z2)))

    def heldout(b):
        distances=[]
        wrong=[]
        for row in chart[1:-1]:
            cur=sub(v(row),T)
            x,y,z=(dot(cur,k)for k in (B,Y,A1))
            phi=iv.atan2(x,iv.sqrt(y**2+z**2)-R)
            offset=iv.atan2(iv.sin(phi-phi0),iv.cos(phi-phi0))
            if sgn(offset)==-s:offset+=s*2*iv.pi
            if not (abs(offset)>iv.mpf('1e-12') and abs(offset)<abs(A(b)*delta)-iv.mpf('1e-12')):
                continue
            q=point(phi)
            if q is None:continue
            distances.append(hi(norm(sub(q,cur))))
            for flip_y,flip_z in ((-1,1),(1,-1),(-1,-1)):
                q=point(phi,flip_y,flip_z)
                if q is not None:wrong.append(lo(norm(sub(q,cur))))
        return {'witnessTested':len(distances),'witnessAvailableInterior':max(0,len(chart)-2),
                'witnessDistanceMetresUpper':max(distances)if distances else None,
                'oppositeDistanceMetresLower':min(wrong)if wrong else None}

    full=bound(Fraction(1))
    if full:
        p,q=point(phi0),point(phi0+delta)
        assert p is not None and q is not None
        return {'status':'certified','reverse':rev,'sideY':sy,'sideZ':sz,'boxBounds':full,
                'angleRadians':hi(abs(delta)),
                'vertexGapMetresUpper':max(hi(norm(sub(a,b)))for a,b in zip((p,q),V)),**heldout(Fraction(1))}
    for n in [55,52,49,46,43,40,37,34,31,28,25,22,19,16,13]:
        b=Fraction(2**n-1,2**n)
        if (prefix:=bound(b)):
            q=point(phi0+A(b)*delta)
            return {'status':'certified prefix','reverse':rev,'sideY':sy,'sideZ':sz,'boxBounds':prefix,
                    'angleRadians':hi(abs(delta)),'remainingMeridianFractionExact':[1,2**n],
                    'remainingEndpointMetresUpper':hi(norm(sub(q,V[1]))),**heldout(b)}
    return {'status':'cannot certify a near-terminal prefix','angleRadians':hi(abs(delta))}

for line in Path(sys.argv[1]).open():
    q=json.loads(line)
    r=check(q['stored'],q['chart'])
    print(json.dumps({**{k:q[k]for k in ('h','edge','code','group')},**r},separators=(',',':')),flush=True)
