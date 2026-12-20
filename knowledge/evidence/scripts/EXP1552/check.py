"""Exact finite-span support identities for a direct 3D B_CURVE carrier."""
from fractions import Fraction as F
from functools import lru_cache
import hashlib
import json
from math import comb
import sys

def vr(x):return list(map(F,x))
def sub(a,b):return [x-y for x,y in zip(a,b)]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def sc(v,t):return [x*t for x in v]
def add(a,b):return [x+y for x,y in zip(a,b)]
def dist2(a,b):d=sub(a,b);return dot(d,d)
def project(a):
    assert a[3]>0
    return [t/a[3] for t in a[:3]]
def name(a):return [a.numerator,a.denominator]

@lru_cache(maxsize=None)
def transform(d):
    pts=[F(k+1,d+2) for k in range(d+1)]
    M=[[comb(d,i)*x**i*(1-x)**(d-i) for i in range(d+1)]+[F(k==j)for j in range(d+1)]for k,x in enumerate(pts)]
    for j in range(d+1):
        k=next(k for k in range(j,d+1) if M[k][j])
        M[k],M[j]=M[j],M[k]
        t=M[j][j];M[j]=[z/t for z in M[j]]
        for k in range(d+1):
            if k!=j:M[k]=sub(M[k],sc(M[j],M[k][j]))
    return pts,[q[d+1:] for q in M]

def de_boor(u,k,d,K,C):
    D=[v[:] for v in C[k-d:k+1]]
    for r in range(1,d+1):
        for j in range(d,r-1,-1):
            i=k-d+j
            den=K[i+d-r+1]-K[i]
            assert den>0
            a=(u-K[i])/den
            D[j]=add(sc(D[j-1],1-a),sc(D[j],a))
    return D[-1]

def bezier(a,b,k,d,K,C):
    X,M=transform(d)
    ys=[de_boor(a+(b-a)*x,k,d,K,C) for x in X]
    R=[[dot(v,col) for col in zip(*ys)] for v in M]
    u=F(1,2)
    test=[dot([comb(d,j)*u**j*(1-u)**(d-j) for j in range(d+1)],col)for col in zip(*R)]
    assert test==de_boor((a+b)/2,k,d,K,C)
    return R

def product(A,B):
    d,e=len(A)-1,len(B)-1
    return [sum(A[i]*B[k-i]*F(comb(d,i)*comb(e,k-i),comb(d+e,k)) for i in range(max(0,k-e),min(d,k)+1))for k in range(d+e+1)]

def support(P,r):
    s=r['signature']
    if s is None:return None
    A,O=vr(s['a']),vr(s['p']);D=dot(A,A)
    if not D:return 'invalid nominal support'
    points=[sub(x[:3],sc(O,x[3])) for x in P]
    if r['type']=='PLANE':return all(dot(x,A)==0 for x in points)
    z=F(s['r'])
    if z<=0:return 'invalid nominal support'
    W=[x[3]for x in P];c=[cross(x,A) for x in points]
    L=[sum(x) for x in zip(*(product(a,a) for a in zip(*c)))]
    return L==[z*z*D*x for x in product(W,W)]

def examine(p):
    r={k:p[k] for k in ['h','group','edge','code','config','depth','status']}
    if p['status']!='bound 3D B_CURVE':return r
    c=p['c'];r.update(basis=p['basis'],wrapper=p['wrapper'],topology=p['topology'],degree=c['degree'],rational=c['rat'])
    if c['periodic']:return {**r,'interval':'periodic basis refused'}
    d,n,j=c['degree'],c['nc'],c['dim']
    if not 1<=d<=8 or c['closed'] and p['params'] is None or not (j==4 if c['rat'] else j==3):
        return {**r,'interval':'unsupported basis or closed unwrapped cut'}
    K0=vr(c['knots']);ms=c['mult']
    if len(K0)!=len(ms) or K0!=sorted(set(K0)) or any(not 1<=m<=d+1 for m in ms):
        return {**r,'interval':'invalid distinct knots/multiplicity'}
    K=[u for u,m in zip(K0,ms)for _ in range(m)]
    if len(K)!=n+d+1 or len(c['xyz'])!=n*j or n<=d:return {**r,'interval':'invalid raw basis lengths'}
    C=[vr(c['xyz'][k:k+j]) for k in range(0,n*j,j)]
    if j==3:C=[p+[F(1)]for p in C]
    if any(p[3]<=0 for p in C):return {**r,'interval':'nonpositive raw homogeneous weights'}
    t0,t1=K[d],K[n]
    explicit=p['params'] is not None
    ss,ee=vr(p['params']) if explicit else ((t0,t1) if p['sense'] else (t1,t0))
    lo,hi=sorted((ss,ee))
    if not t0<=lo<hi<=t1:return {**r,'interval':'literal trim outside open basis range'}
    span=[];clip=0
    for k in range(d,n):
        a,b=max(lo,K[k]),min(hi,K[k+1])
        if a>=b:continue
        P=bezier(a,b,k,d,K,C)
        if any(v[3]<=0 for v in P):return {**r,'interval':'nonpositive occupied Bernstein weight'}
        if span and project(span[-1][-1])!=project(P[0]):return {**r,'interval':'occupied span discontinuity'}
        clip+=a!=K[k] or b!=K[k+1]
        span.append(P)
    assert span
    endpoints=[project(span[0][0]),project(span[-1][-1])]
    ep=endpoints if ss<ee else endpoints[::-1]
    sptest=[]
    for f in p['fs']:
        if f['signature'] is None:
            sptest.append({k:f[k]for k in ('fin','face','surface','type')})
            continue
        vv=[support(P,f)for P in span]
        sptest.append(dict({k:f[k]for k in ('fin','face','surface','type')},
                           exact=all(x is True for x in vv),positiveSpans=sum(x is True for x in vv),
                           invalid=any(isinstance(x,str) for x in vv)))
    V=[vr(v) if v is not None else None for v in p['vr']]
    vd=[name(dist2(p,v)) if v is not None else None for p,v in zip(ep,V)]
    alt=[name(dist2(p,v))if v is not None else None for p,v in zip(ep[::-1],V)]
    wit=[]
    if explicit:
        W=list(map(vr,p['wp']))
        wit=[name(dist2(x,y)) for x,y in zip(ep,W)]
    # The raw domain and homogeneous arrays stay in the input pipe.
    h=hashlib.sha256(json.dumps([c['degree'],c['dim'],c['rat'],c['xyz'],c['knots'],c['mult'],p['params']],
                     separators=(',',':')).encode()).hexdigest()
    return {**r,'interval':'explicit stored trim' if explicit else 'whole basis domain only',
            'inputDigest':h,'spanCount':len(span),'clippedSpanCount':clip,
            'rawParameterSign':1 if ss<ee else -1,'decodedEdgeSense':p['sense'],
            'edgeVertexDistanceSquared':vd,'oppositeOrderDistanceSquared':alt,'wrapperPointDistanceSquared':wit,
            'finiteIdentitySupports':sptest,
            'completeUnguardedDomainAtVertices':not explicit and all(q is not None and q[0]==0 for q in vd)}

P=json.load(sys.stdin)
assert len(P)==3786
out=[examine(x) for x in P]
print(json.dumps(out,sort_keys=True,separators=(',',':')))
