"""Prove exact ring incidence without selecting a finite spun-face interval."""
import json,sys
from fractions import Fraction as F
from math import isqrt


def allv(v):
    return tuple(map(F,v))


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def mul(a,x):
    return tuple(y*x for y in a)


def add(a,b):
    return tuple(x+y for x,y in zip(a,b))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def norm(a):
    return dot(a,a)


def sqrt_bounds(x, scale=10**36):
    """Enclose each algebraic root at rational decimal endpoints."""
    assert x >= 0
    d = x.numerator * scale**2
    q = isqrt(d // x.denominator)
    return F(q, scale), F(q+(q*q*x.denominator != d), scale)


def sphere_ring_gap(w, normal, sr, rr):
    t2 = norm(w)-dot(w,normal)**2/norm(normal)
    assert t2 >= 0
    linear = F(2)*rr*sqrt_bounds(t2)[1]
    k = norm(w)+rr*rr
    low = sqrt_bounds(max(F(0), k-linear))[0]-sr
    high = sqrt_bounds(k+linear)[1]-sr
    return dict(transverseCentreSquareMetres=str(t2),signedRadialBoundsMetres=[str(low),str(high)])

def check(r):
    q={k:r[k]for k in ('h','group','code','config','face','surface','kind','status')}
    if r['status']!='bound direct ring groups':
        return q
    O,C,A=map(allv,(r['basis']['centre'],r['base'],r['axis']))
    R=F(r['basis']['radius'])
    D=norm(A)
    assert D>0 and R>0
    Q=add(C,mul(A,dot(sub(O,C),A)/D))
    major2=norm(sub(O,Q))
    a,b=isqrt(major2.numerator),isqrt(major2.denominator)
    if a*a!=major2.numerator or b*b!=major2.denominator:
        q['status']='non-rational derived major radius'
        return q
    M=F(a,b)
    circles=[]
    for t in r['rings']:
        X,N,V=map(allv,(t['frame'],t['orbit'],t['centre']))
        r0=F(t['radius']);w=sub(V,Q)
        good_frame=r0>0 and any(X) and any(N) and dot(X,N)==0
        if M==0:
            center_condition=not any(cross(N,w))
            residual=norm(w)+r0*r0-R*R
        else:
            center_condition=not any(cross(A,N))and not any(cross(A,w))
            residual=dot(w,A)**2/D+(r0-M)**2-R**2
        circles.append(dict(edge=t['edge'],chain=t['chain'],orthogonalFrame=good_frame,
            centerCondition=center_condition,coaxialWithSpin=not any(cross(A,N))and not any(cross(A,w)),
            exactSupport=good_frame and center_condition and residual==0,
            implicitResidualSquaredMetres=str(residual) if good_frame and center_condition else None,
            sphereRingGap=sphere_ring_gap(w,N,R,r0) if M==0 and good_frame else None))
    q['rings']=circles
    q['status']='all native rings lie exactly on derived support'if all(x['exactSupport']for x in circles)else 'opposing ring exact support refused'
    return q


s=dict(h='synthetic',group='test',code=0,config=0,face=0,surface=0,kind='sphere support',
       status='bound direct ring groups',basis={'centre':[0,0,0],'radius':5},axis=[0,0,1],base=[0,0,0],
       rings=[{'edge':0,'chain':'synthetic','orbit':[1,0,0],'frame':[0,1,0],'centre':[3,0,0],'radius':4}])
assert check(s)['rings'][0]['exactSupport']
assert not check(s)['rings'][0]['coaxialWithSpin']
s['rings'][0]['radius']=3
assert not check(s)['rings'][0]['exactSupport']

a=json.load(sys.stdin)
print(json.dumps([check(r)for r in a],sort_keys=True,separators=(',',':')))
