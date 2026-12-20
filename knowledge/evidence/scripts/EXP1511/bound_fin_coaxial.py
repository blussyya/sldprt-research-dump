"""Bound paired cylinder FINs with a shared raw directed frame."""
from fractions import Fraction as F
from math import comb,inf,isqrt,nextafter
from bisect import bisect_right
from collections import Counter
import json,sys

def source(q):
    d=q['degree']
    U=[F(u) for u,m in zip(q['knots'],q['mult']) for _ in range(m)]
    dim=q['dim'];a,b=map(F,q['cut']); C=[]
    for i in range(0,len(q['verts']),dim):
        u,v,*w=map(F,q['verts'][i:i+dim]);w=w[0] if w else F(1)
        assert w>0;C.append((u,v,w))
    assert len(U)==len(C)+d+1 and U[d]<=min(a,b)<max(a,b)<=U[len(C)]
    K={(u-a)/(b-a) for u in U if min(a,b)<u<max(a,b)}
    seats={i for k in range(d,len(C)) if U[k]<max(a,b) and U[k+1]>min(a,b) and U[k]<U[k+1] for i in range(k-d,k+1)}
    angles={C[i][0]/C[i][2] for i in seats}
    def ev(t):
        u=a+(b-a)*t
        k=min(len(C)-1,bisect_right(U,u)-1)
        W=[list(C[i]) for i in range(k-d,k+1)]
        for r in range(1,d+1):
            for j in range(d,r-1,-1):
                i=k-d+j;den=U[i+d-r+1]-U[i];assert den>0
                f=(u-U[i])/den
                W[j]=[(1-f)*x+f*y for x,y in zip(W[j-1],W[j])]
        return W[d]
    return d,K,ev,len(angles)>1

def invert(n):
    xs=[F(2*i+1,2*n+2) for i in range(n+1)]
    A=[[comb(n,j)*u**j*(1-u)**(n-j) for j in range(n+1)]+[F(i==j) for j in range(n+1)] for i,u in enumerate(xs)]
    for i in range(n+1):
        d=A[i][i];assert d
        A[i]=[x/d for x in A[i]]
        for j in range(n+1):
            if i!=j:
                d=A[j][i];A[j]=[x-d*y for x,y in zip(A[j],A[i])]
    return xs,[x[n+1:] for x in A]

def direction(a,b):
    a,b=([F(x) for x in v] for v in (a,b))
    if any(a[i]*b[j]!=a[j]*b[i] for i in range(3) for j in range(3)):
        return 'notCollinear'
    dot=sum(x*y for x,y in zip(a,b))
    return '+' if dot>0 else '-' if dot<0 else 'zero'

def measure(x,y):
    a,b=[list(map(F,q['n'])) for q in (x,y)]
    u,v=[list(map(F,q['x'])) for q in (x,y)]
    if a!=b or u!=v:return 'differentRawFrame',None
    n2=sum(t*t for t in a);x2=sum(t*t for t in u)
    if not n2 or not x2:return 'degenerate',None
    if sum(p*q for p,q in zip(a,u))!=0:return 'nonorthogonalFrame',None
    shift=[F(q)-F(p) for p,q in zip(x['origin'],y['origin'])]
    k=next(i for i,v0 in enumerate(a) if v0)
    lam=shift[k]/a[k]
    if any(t!=lam*v0 for t,v0 in zip(shift,a)):return 'noncoaxialOrigins',None
    Q=10**45;s=isqrt(n2.numerator*Q*Q//n2.denominator)
    lo,hi=F(s,Q),F(s+1,Q)
    if lo*lo==n2:hi=lo
    return 'coaxial',(lam*(lo+hi)/2,abs(lam)*(hi-lo)/2)

counts=Counter();rows=[];cached={}
for r in json.load(open(sys.argv[1])):
    x,y=r['inputs']
    if x['type']!='CYLINDER' or y['type']!='CYLINDER':continue
    key=[r[k] for k in ('h','g','c','cfg','id','primary')]
    p,K,A,va=source(x);q,L,B,vb=source(y)
    if not va or not vb:
        counts['notBothVarying']+=1
        rows.append([*key,'notBothVarying']);continue
    why,data=measure(x,y)
    if data is None:
        dirs=[direction(x[k],y[k]) for k in ('n','x')]
        counts[why]+=1;rows.append([*key,why,dirs]);continue
    shift,err=data
    rr=[F(v['radius']) for v in (x,y)];assert min(rr)>0
    rmax=max(rr);rdiff=abs(rr[0]-rr[1]);tol=F(r['edgeTol'])
    if p+q not in cached:cached[p+q]=invert(p+q)
    xs,M=cached[p+q]
    cuts=sorted({F(0),F(1)}|K|L)
    def bound(lo,hi,depth):
        samples=[]
        for t in xs:
            aa=A(lo+(hi-lo)*t);bb=B(lo+(hi-lo)*t)
            w=aa[2]*bb[2]
            samples.append([aa[0]*bb[2]-bb[0]*aa[2],aa[1]*bb[2]-bb[1]*aa[2]-shift*w,w])
        cc=[[sum(w*v[j] for w,v in zip(row,samples)) for j in range(3)] for row in M]
        if all(v[2]>0 for v in cc):
            value=rdiff+err+max((rmax*abs(a)+abs(b))/w for a,b,w in cc)
            if value<=tol:return value
        if not depth:return None
        mid=(lo+hi)/2
        u=bound(lo,mid,depth-1)
        if u is None:return None
        v=bound(mid,hi,depth-1)
        return max(u,v) if v is not None else None
    values=[bound(a,b,5) for a,b in zip(cuts,cuts[1:])]
    ok=all(v is not None for v in values)
    status='bounded' if ok else 'hullRefused'
    counts[status]+=1
    rows.append([*key,status,len(cuts)-1,nextafter(float(max(values)),inf) if ok else None,r['edgeTol']])
print(json.dumps(dict(counts=counts,rows=sorted(rows)),sort_keys=True,separators=(',',':')))

