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


def af(q):
    assert q['degree']==1 and not q['rational'] and q['dim']==2
    U=[F(u) for u,m in zip(q['knots'],q['mult']) for _ in range(m)]
    a,b=map(F,q['cut'])
    K=[k for k in range(1,len(U)-2) if U[k]<max(a,b) and U[k+1]>min(a,b) and U[k]<U[k+1]]
    k,=K
    assert U[k]<=min(a,b)<max(a,b)<=U[k+1]
    C=[tuple(map(F,q['verts'][i:i+2])) for i in range(0,len(q['verts']),2)]
    def uv(t):
        f=(t-U[k])/(U[k+1]-U[k])
        return [(1-f)*x+f*y for x,y in zip(C[k-1],C[k])]
    u0,v0=uv(a);u1,v1=uv(b);du=u1-u0;dv=v1-v0
    o=list(map(F,q['origin']))
    n,en=normalize(list(map(F,q['n'])));x,ex=normalize(list(map(F,q['x'])))
    y=cross(n,x);ey=2*(max(map(abs,n))*ex+max(map(abs,x))*en+en*ex)
    if q['type']=='PLANE':
        def ev(t):
            u=u0+t*du;v=v0+t*dv
            P=[oi+u*xi+v*yi for oi,xi,yi in zip(o,x,y)]
            D=[du*xi+dv*yi for xi,yi in zip(x,y)]
            return P,D,2*(abs(u)*ex+abs(v)*ey),2*(abs(du)*ex+abs(dv)*ey)
        return ev,F(0),False
    assert q['type']=='CYLINDER'
    r=F(q['radius']); assert r>0
    def ev(t):
        u=u0+t*du;v=v0+t*dv
        co,ec=trig(u,0);si,es=trig(u,1)
        normx=max(map(abs,x))+ex;normy=max(map(abs,y))+ey
        pe=r*(abs(co)*ex+abs(si)*ey+ec*normx+es*normy)+abs(v)*en
        de=r*abs(du)*(abs(si)*ex+abs(co)*ey+es*normx+ec*normy)+abs(dv)*en
        P=[oi+r*(co*xi+si*yi)+v*ni for oi,xi,yi,ni in zip(o,x,y,n)]
        D=[r*du*(-si*xi+co*yi)+dv*ni for xi,yi,ni in zip(x,y,n)]
        return P,D,2*pe,2*de
    return ev,2*r*du**2,bool(du)

def normdiff(a,b):
    return roots(sum((x-y)**2 for x,y in zip(a,b)))

C=Counter();rows=[]
for r in json.load(open(sys.argv[1])):
    x,y=r['inputs']
    key=[r[k] for k in ('h','g','c','cfg','id','primary')]
    try:
        A,ac,av=af(x);B,bc,bv=af(y)
    except (AssertionError,ValueError,TypeError,ZeroDivisionError):
        C['unsupportedSpan']+=1;rows.append([*key,'unsupportedSpan']);continue
    if not av and not bv:
        C['generatorsAlreadyHandled']+=1;continue
    tol=F(r['edgeTol']); hits=0
    cache={}
    def val(t):
        if t not in cache:
            a,d,e,de=A(t);b,f,g,fg=B(t)
            lo,hi=normdiff(a,b)
            dhu=normdiff(d,f)[1]
            cache[t]=(max(F(0),lo-e-g),hi+e+g,dhu+de+fg)
        return cache[t]
    def walk(lo,hi,depth):
        mid=(lo+hi)/2;rad=(hi-lo)/2
        low,up,der=val(mid)
        if low>tol:return 'pointRefused',low
        upper=up+rad*der+rad**2*(ac+bc)/2
        if upper<=tol:return 'bounded',upper
        if depth==0:return 'hullRefused',None
        s0,v0=walk(lo,mid,depth-1)
        if s0!='bounded':return s0,v0
        s1,v1=walk(mid,hi,depth-1)
        if s1!='bounded':return s1,v1
        return 'bounded',max(v0,v1)
    try:
        endpoint=max(val(F(0))[0],val(F(1))[0])
        why,v=('pointRefused',endpoint) if endpoint>tol else walk(F(0),F(1),12)
    except (AssertionError,ValueError,TypeError,ZeroDivisionError):
        C['chartRefused']+=1;rows.append([*key,'chartRefused']);continue
    C[why]+=1
    rows.append([*key,why,len(cache),nextafter(float(v),inf if why=='bounded' else -inf) if v is not None else None,r['edgeTol']])
print(json.dumps(dict(counts=C,rows=sorted(rows)),sort_keys=True,separators=(',',':')))

