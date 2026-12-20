"""Bound paired plane pcurves under an affine trim correspondence."""
from fractions import Fraction as F
from math import comb,isqrt,nextafter,inf,factorial
from bisect import bisect_right
from collections import Counter
import json,sys

Q=10**45
def roots(x):
    n=isqrt((x.numerator*Q*Q)//x.denominator)
    lo=F(n,Q)
    return lo,lo if lo*lo==x else F(n+1,Q)
def normalize(v):
    lo,hi=roots(sum(x*x for x in v))
    assert lo>0
    return [x/lo for x in v],max(abs(x)*(1/lo-1/hi) for x in v)
def cross(a,b):
    return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]

class VaryingAzimuth(ValueError):pass

def trig(u,odd):
    assert abs(u)<=16
    n=96
    value=sum((-1)**(k//2)*u**k/F(factorial(k)) for k in range(odd,n+1,2))
    return value,abs(u)**(n+1)/factorial(n+1)
def source(q):
    p=q['degree']; U=[F(u) for u,m in zip(q['knots'],q['mult']) for _ in range(m)]
    a,b=map(F,q['cut']); o=list(map(F,q['origin']))
    n,en=normalize(list(map(F,q['n']))); x,ex=normalize(list(map(F,q['x'])))
    y=cross(n,x)
    ey=2*(max(map(abs,n))*ex+max(map(abs,x))*en+en*ex)
    dim=q['dim']; R=[list(map(F,q['verts'][i:i+dim])) for i in range(0,len(q['verts']),dim)]
    assert len(R)==q['nverts'] and dim==(3 if q['rational'] else 2)
    assert all(not ws or ws[0]>0 for _,_,*ws in R)
    assert len(U)==len(R)+p+1 and U[p]<=min(a,b)<max(a,b)<=U[len(R)]
    if q['type']=='CYLINDER':
        seats={i for k in range(p,len(R)) if U[k]<max(a,b) and U[k+1]>min(a,b) and U[k]<U[k+1] for i in range(k-p,k+1)}
        angle={R[i][0]/(R[i][2] if q['rational'] else 1) for i in seats}
        if len(angle)!=1:raise VaryingAzimuth
        u0=next(iter(angle));co,ec=trig(u0,0);si,es=trig(u0,1)
        radius=F(q['radius']); assert radius>0
        o=[oi+radius*(co*xi+si*yi) for oi,xi,yi in zip(o,x,y)]
        eo=radius*(abs(co)*ex+abs(si)*ey+ec*(max(map(abs,x))+ex)+es*(max(map(abs,y))+ey))
        C=[tuple((ws[0] if ws else 1)*oi+v*ni for oi,ni in zip(o,n))+((ws[0] if ws else F(1)),) for u,v,*ws in R]
        err=2*(eo+en*max(abs(v)/(ws[0] if ws else 1) for u,v,*ws in R))
    else:
        assert q['type']=='PLANE'
        C=[]
        for u,v,*ws in R:
            w=ws[0] if ws else F(1)
            C.append(tuple(w*oi+u*xi+v*yi for oi,xi,yi in zip(o,x,y))+(w,))
        err=2*max((abs(u)*ex+abs(v)*ey)/(ws[0] if ws else F(1)) for u,v,*ws in R)
    assert len(U)==len(C)+p+1 and U[p]<=min(a,b)<max(a,b)<=U[len(C)]
    K={(u-a)/(b-a) for u in U if min(a,b)<u<max(a,b)}
    def ev(t):
        u=a+(b-a)*t
        k=min(len(C)-1,bisect_right(U,u)-1)
        d=[list(C[i]) for i in range(k-p,k+1)]
        for r in range(1,p+1):
            for j in range(p,r-1,-1):
                i=k-p+j
                den=U[i+p-r+1]-U[i]
                assert den>0
                f=(u-U[i])/den
                d[j]=[(1-f)*x+f*y for x,y in zip(d[j-1],d[j])]
        return d[p]
    return p,K,ev,err

def inverse(n):
    xs=[F(2*i+1,2*n+2) for i in range(n+1)]
    A=[[comb(n,j)*u**j*(1-u)**(n-j) for j in range(n+1)]+[F(i==j) for j in range(n+1)] for i,u in enumerate(xs)]
    for i in range(n+1):
        d=A[i][i];assert d
        A[i]=[x/d for x in A[i]]
        for j in range(n+1):
            if i==j:continue
            d=A[j][i];A[j]=[x-d*y for x,y in zip(A[j],A[i])]
    return xs,[x[n+1:] for x in A]

out=[];C=Counter();tables={}
for r in json.load(open(sys.argv[1])):
    key=[r[k] for k in ('h','g','c','cfg','id','primary')]
    try:p,K,A,ea=source(r['inputs'][0]);q,L,B,eb=source(r['inputs'][1])
    except VaryingAzimuth:
        C['varyingAzimuth']+=1;out.append([*key,'varyingAzimuth']);continue
    except (AssertionError,ValueError,TypeError,ZeroDivisionError):
        C['sourceRefused']+=1;out.append([*key,'sourceRefused']);continue
    interior=sorted({F(0),F(1)}|K|L)
    xs,M=tables.setdefault(p+q,inverse(p+q))
    def bound(lo,hi,depth):
        data=[]
        for x in xs:
            a=A(lo+(hi-lo)*x);b=B(lo+(hi-lo)*x)
            data.append([a[i]*b[3]-b[i]*a[3] for i in range(3)]+[a[3]*b[3]])
        V=[[sum(w*v[i] for w,v in zip(row,data)) for i in range(4)] for row in M]
        if all(v[3]>0 for v in V):
            hi2=max(sum(x*x for x in v[:3])/v[3]**2 for v in V)
            if t>0 and hi2<=t*t:return (hi2,1)
        if depth==0:return (None,1)
        mid=(lo+hi)/2
        u,a=bound(lo,mid,depth-1);v,b=bound(mid,hi,depth-1)
        return (max(u,v) if u is not None and v is not None else None,a+b)
    t=F(r['edgeTol'])-ea-eb
    wrong=False
    for s0 in (F(0),F(1)):
        aa,bb0=A(s0),B(1-s0)
        bad2=sum((x/aa[3]-y/bb0[3])**2 for x,y in zip(aa[:3],bb0[:3]))
        wrong|=bad2>(F(r["edgeTol"])+ea+eb)**2
    C["reverseEndpointRejected"]+=wrong
    tried=0;bb=F(0);ok=True
    for lo,hi in zip(interior,interior[1:]):
        q0,nn=bound(lo,hi,6);tried+=nn
        if q0 is None:ok=False;break
        bb=max(bb,q0)
    C['bounded' if ok else 'refused']+=1
    out.append([*key,'bounded' if ok else 'refused',len(interior)-1,tried,
                nextafter(float(roots(bb)[1]+ea+eb),inf) if ok else None,r['edgeTol']])
print(json.dumps(dict(counts=C,rows=sorted(out)),sort_keys=True,separators=(',',':')))


