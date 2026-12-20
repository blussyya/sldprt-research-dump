"""Check whether a repeated generator root is a true support tangency."""
import json
import sys
from pathlib import Path
from fractions import Fraction as F
from math import isqrt

sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from check import Q,across,as_vec,as_float_word,box_absolute,cylinder_generator_chart,dot,minus,multiply,polynomial,remainder,root_bounds,scale,split_boxes,sturm,sub,value
from neighbourhood import I,interval


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def add(a,b):
    return tuple(x+y for x,y in zip(a,b))


def uinterval(q):
    l,h=root_bounds(q.D)
    return tuple(sorted((q.a+q.b*l,q.a+q.b*h)))


def pscale(p,k):
    return polynomial([x*k for x in p])


def pplus(a,b):
    return minus(a,pscale(b,-1))


def pconst(x,D):
    return (x if isinstance(x,Q) else Q(F(x),F(0),D),)


def ngcd(a,b):
    while any(b):
        a,b=b,remainder(a,b)
    return a


def psign(a,u,v):
    q=I(u,v);p=interval(0)
    for x in reversed(a):p=p*q+I(*uinterval(x))
    return p.nonzero()


def repeat_test(row):
    st=row['stored'];T,=[r for r in st['supports']if r['type']=='TORUS']
    C,=[r for r in st['supports']if r['type']=='CYLINDER']
    side,=[i for i,v in enumerate((st['start'],st['end']))if v[0]=='T']
    P=as_vec((st['start'],st['end'])[side][1][0])
    seq,A2,D,r,sq=cylinder_generator_chart(P,C,T)
    if sq:
        return None
    gcd=seq[-1]
    gamma=gcd[0].D
    out=dict(h=row['h'],group=row['group'],code=row['code'],edge=row['edge'],side=side,gcdDegree=len(gcd)-1)
    C0,A=as_vec(C['p']),as_vec(C['a'])
    T0,B,R,s=as_vec(T['p']),as_vec(T['a']),as_float_word(T['R']),as_float_word(T['r'])
    B2=dot(B,B)
    raw=sub(P,C0);ax=scale(A,dot(raw,A)/A2);v=sub(raw,ax)
    assert dot(v,v)==D
    if gamma:
        V=tuple(Q(F(0),r*x/D,gamma)for x in v)
    else:
        a,b=isqrt(D.numerator),isqrt(D.denominator)
        assert a*a==D.numerator and b*b==D.denominator
        V=tuple(Q(x*r/F(a,b),F(0),gamma)for x in v)
    w0=sub(add(add(C0,ax),V),T0)
    U=A;Z=cross(A,V)
    assert dot(A,V).sign()==0 and (dot(V,V)-r*r).sign()==0
    L=(dot(w0,w0)+R*R-s*s,2*dot(w0,A),Q(A2,F(0),gamma))

    def wdot(a):
        z=dot(A,a)
        return polynomial([dot(w0,a),z if isinstance(z,Q)else Q(z,F(0),gamma)])

    def grad(a):
        W=wdot(a);WB=wdot(B)
        return minus(pscale(multiply(L,W),4),pscale(minus(W,pscale(WB,dot(B,a)/B2)),8*R*R))

    def Hess(a,b):
        w=pscale(multiply(wdot(a),wdot(b)),8)
        w=pplus(w,pscale(L,4*dot(a,b)))
        return minus(w,pconst(8*R*R*(dot(a,b)-dot(a,B)*dot(b,B)/B2),gamma))

    ang=grad(Z)
    common=ngcd(gcd,ang)
    limits=(-F(1,10**8),F(1,10**8))
    g=sturm(gcd)
    roots=split_boxes(g,*limits)
    h2=minus(Hess(Z,Z),pscale(grad(V),A2))
    determinant=minus(multiply(Hess(U,U),h2),multiply(Hess(U,Z),Hess(U,Z)))
    distance=[]
    for x,y in roots:
        tangent=False
        if len(common)>1:
            if x==y:
                tangent=not value(common,x).sign()
            else:
                tangent=across(sturm(common),x,y)==1
        u0,u1=box_absolute(x,y);q0,q1=box_absolute(*(x-r for x in root_bounds(D)))
        distance.append(dict(t=[str(x),str(y)],exactSupportTangency=tangent,
                             exactHessianDeterminantSign=psign(determinant,x,y)if tangent else None,
                             sourcePointDistanceMetres=[str(root_bounds(u0*u0*A2+q0*q0)[0]),str(root_bounds(u1*u1*A2+q1*q1)[1])]))
    out.update(commonGradientRootDegree=len(common)-1,totalRepeatedRootsNear=len(roots),
               angularDerivativeIdenticallyZero=not any(ang),roots=distance)
    return out


rows=[r for r in map(json.loads,sys.stdin)if sorted([r['stored']['start'][0],r['stored']['end'][0]])==['L','T']]
assert len(rows)==70
out=[q for r in rows if (q:=repeat_test(r)) is not None]
assert len(out)==3
print(json.dumps(sorted(out,key=lambda q:(q['h'],q['edge'])),sort_keys=True,separators=(',',':')))
