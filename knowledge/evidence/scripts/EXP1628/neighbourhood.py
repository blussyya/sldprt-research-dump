"""Prove a source tangent LIMIT's ambient intersection-free neighbourhood."""
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction as F
from math import isqrt
import json
import sys
from check import TARGET, as_float_word, as_vec, dot, scale, sub


@dataclass(frozen=True)
class I:
    lo:F
    hi:F

    def __add__(self,b):
        b=interval(b)
        return I(self.lo+b.lo,self.hi+b.hi)

    __radd__=__add__

    def __neg__(self):
        return I(-self.hi,-self.lo)

    def __sub__(self,b):
        return self+-interval(b)

    def __mul__(self,b):
        b=interval(b)
        c=[self.lo*b.lo,self.lo*b.hi,self.hi*b.lo,self.hi*b.hi]
        return I(min(c),max(c))

    __rmul__=__mul__

    def __truediv__(self,b):
        b=interval(b)
        assert b.lo>0 or b.hi<0
        return self*I(1/b.hi,1/b.lo)

    def nonzero(self):
        return 1 if self.lo>0 else -1 if self.hi<0 else 0


def interval(x):
    return x if isinstance(x,I) else I(F(x),F(x))


def sqrt_bounds(x,places=80):
    x=interval(x)
    assert x.lo>=0
    S=10**places
    def stage(r,upper):
        a=r.numerator*S*S
        n=isqrt(a//r.denominator)
        return F(n+int(upper and n*n*r.denominator!=a),S)
    return I(stage(x.lo,False),stage(x.hi,True))


def addpol(a,b):
    out=dict(a)
    for k,x in b.items():out[k]=out.get(k,interval(0))+x
    return out


def mulpol(a,b):
    out=defaultdict(lambda:interval(0))
    for (i,j),x in a.items():
        for (k,l),y in b.items():
            out[i+k,j+l]+=x*y
    return dict(out)


def times(a,x):
    return {k:x*y for k,y in a.items()}


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def envelope(a,m,n):
    def bound(x,i):
        if not i:return interval(1)
        p=x**i
        return I(0 if i%2==0 else -p,p)
    return sum(x*bound(m,i)*bound(n,j)for (i,j),x in a.items())


def polynomial_case(P,cyl,tor,places):
    C,A,r=as_vec(cyl['p']),as_vec(cyl['a']),as_float_word(cyl['r'])
    T,B,R,s=as_vec(tor['p']),as_vec(tor['a']),as_float_word(tor['R']),as_float_word(tor['r'])
    A2,B2=dot(A,A),dot(B,B)
    assert A2>0 and B2>0 and r>0 and R>s>0
    par=scale(A,dot(sub(P,C),A)/A2);v=sub(sub(P,C),par);D=dot(v,v)
    assert D>0 and dot(v,A)==0
    q=sqrt_bounds(D,places)
    qA=sqrt_bounds(A2,places)
    X=tuple(interval(a)/q for a in v)
    Y=tuple(interval(a)/(q*qA)for a in cross(A,v))
    W={(0,0):interval(1),(2,0):interval(1)}
    W2=mulpol(W,W)
    Q=[]
    for i in range(3):
        z=C[i]+par[i]-T[i]
        Q.append({(0,0):interval(z)+X[i]*r,(2,0):interval(z)-X[i]*r,(1,0):Y[i]*(2*r),
                  (0,1):interval(A[i]),(2,1):interval(A[i])})
    Q2={}
    Z={}
    for i in range(3):
        Q2=addpol(Q2,mulpol(Q[i],Q[i]))
        Z=addpol(Z,times(Q[i],B[i]))
    Qa=addpol(Q2,times(W2,R*R-s*s))
    Qperp=addpol(Q2,times(mulpol(Z,Z),-1/B2))
    Fscaled=addpol(mulpol(Qa,Qa),times(mulpol(W2,Qperp),-4*R*R))
    cylinderCorrection=max(abs(q.lo-r),abs(q.hi-r))
    def bound(eps):
        d=eps+cylinderCorrection
        angularDen=sqrt_bounds(4*r*r-d*d,places).lo
        assert angularDen>0 and qA.lo>0
        alpha,beta=d/angularDen,d/qA.lo
        val=envelope(Fscaled,alpha,beta)
        return dict(testRadiusMetres=str(eps),azimuthHalfTangentBound=str(alpha),
                    axialParamBound=str(beta),strictSign=val.nonzero(),
                    scaledResidualSignAtCentre=Fscaled[(0,0)].nonzero())
    return dict(nzTerms=len(Fscaled),projectionCorrectionMetresUpper=str(cylinderCorrection),
                tests=[bound(F(v,100*10**9))for v in (50,100,200,300,350,380,400,405,409,410,415)])


def run(r,places):
    st=r['stored'];tor,= [s for s in st['supports']if s['type']=='TORUS']
    cy,= [s for s in st['supports']if s['type']=='CYLINDER']
    t,=[v for role,v in (st['start'],st['end'])if role=='T']
    P=as_vec(t[0]);V=[as_vec(v)for v,_ in st['vertices']]
    gaps=[dot(d,d)for d in (sub(v,P)for v in V)]
    i=min(range(len(gaps)),key=lambda i:gaps[i]);assert gaps[i]>0 and len(set(gaps))==2
    g=sqrt_bounds(gaps[i],places)
    return dict(h=r['h'],edge=r['edge'],code=r['code'],curve=r['curve'],
                tangentLimit=polynomial_case(P,cy,tor,places),nearVertex=polynomial_case(V[i],cy,tor,places),
                otherVertex=polynomial_case(V[1-i],cy,tor,places),
                adjacentVertexIndex=i,limitToVertexMetres=[str(g.lo),str(g.hi)])


if __name__=='__main__':
    r=[r for r in map(json.loads,sys.stdin)if (r['h'],r['edge'])in TARGET]
    assert len(r)==len(TARGET)
    places=int(sys.argv[1])
    assert places>=70
    print(json.dumps([run(q,places)for q in sorted(r,key=lambda x:x['edge'])],sort_keys=True,separators=(',',':')))
