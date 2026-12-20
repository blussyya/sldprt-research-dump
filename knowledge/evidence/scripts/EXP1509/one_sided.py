"""Check the exact one-sided limits of the native offset at EDGE 11249."""
import json
from pathlib import Path
import sys
from bisect import bisect_left, bisect_right
from fractions import Fraction as Q
import struct
from hull_basis import coefficients

import mpmath as m
iv=m.iv;iv.dps=65
F=lambda x: Q(struct.unpack('<d',bytes.fromhex(x))[0])
S=lambda q: iv.mpf(q.numerator)/q.denominator
dot=lambda a,b:sum(x*y for x,y in zip(a,b))
cross=lambda a,b:[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
norm=lambda v:iv.sqrt(sum(x**2 for x in v))
T=lambda a:list(map(list,zip(*a)))


def basis(K,p,t,side):
    n=len(K)-p-1
    k=min(n-1,(bisect_left if side=='left' else bisect_right)(K,t)-1)
    assert p<=k<n and K[p]<=t<=K[n]
    A=[[Q(i==j) for j in range(p+1)] for i in range(p+1)]
    for r in range(1,p+1):
        for j in range(p,r-1,-1):
            i=k-p+j;d=K[i+p-r+1]-K[i]
            assert d
            u=(t-K[i])/d
            A[j]=[(1-u)*a+u*b for a,b in zip(A[j-1],A[j])]
    return {k-p+i:q for i,q in enumerate(A[p]) if q}


def deriv(net,axis):
    C,K,D=net
    if axis:C=T(C)
    U=K[axis];p=D[axis]
    out=[]
    for i,(a,b) in enumerate(zip(C,C[1:])):
        den=U[i+p+1]-U[i+1]
        # Empty derivative support contributes nothing on occupied spans.
        sc=p/den if den else 0
        out.append([[sc*(v-u) for u,v in zip(x,y)] for x,y in zip(a,b)])
    K=list(K);K[axis]=K[axis][1:-1]
    D=list(D);D[axis]-=1
    return out if not axis else T(out),K,D


def at(net,a,b,side):
    C,K,D=net
    A=basis(K[0],D[0],a,side);B=basis(K[1],D[1],b,'right')
    return [sum(x*y*C[i][j][k] for i,x in A.items() for j,y in B.items()) for k in range(3)]


def ivstr(x,power=21):
    def encode(y,upper):
        sign,mant,e,_ = y
        n=(-mant if sign else mant)*10**power
        if e>=0:return n<<e
        d=1<<-e
        return -((-n)//d) if upper else n//d
    return [encode(x._mpi_[0],False),encode(x._mpi_[1],True)]


r=next(q for q in map(json.loads,Path(sys.argv[1]).open()) if q['edge']==11249)
s=r['stored'];D=s['degrees'];u,v=s['grid']
a=[F(x) for x in s['controls']]
C=[[a[(i*v+j)*3:(i*v+j+1)*3] for j in range(v)] for i in range(u)]
K=[tuple(F(x) for n,x in zip(mult,ks) for _ in range(n)) for mult,ks in s['countKnots']]
net=(C,K,D);du=deriv(net,0);dv=deriv(net,1)
O=list(map(F,s['origin']));N=list(map(F,s['normal']));d=F(s['d'])
v0=K[1][D[1]];u0=Q(0)
assert r['seeds'][0][0]<u0<r['seeds'][-1][0] and u0 in K[0]
def one(u,side):
    p=at(net,u,v0,side);a=at(du,u,v0,side);b=at(dv,u,v0,side);c=cross(a,b)
    if not any(c):raise ValueError('zero normal')
    C=list(map(S,c));scale=S(d)/norm(C)
    x=[S(q)+scale*z for q,z in zip(p,C)]
    Y=S(dot(N,c));Z=S(dot(N,[q-o for q,o in zip(p,O)]))
    return p,a,b,c,x,Z+scale*Y,(dot(N,[q-o for q,o in zip(p,O)]),dot(N,c))


L=one(u0,'left');R=one(u0,'right')
def exact_sign(w):
    a,b=w[6]; b*=d
    sign=lambda x:(x>0)-(x<0)
    if a*b>=0:return sign(a) or sign(b)
    return sign(a)*sign(a*a*dot(w[3],w[3])-b*b)

proof={k:r[k] for k in ('h','edge','curve','code','nativeDigest')}
proof.update({'freeKnot':'0','rootDomainLower':str(v0),'supportPointEqual':L[0]==R[0],
              'freeDerivativeEqual':L[1]==R[1],'rootDerivativeEqual':L[2]==R[2],
              'normalsSameDirectionExact':not any(cross(L[3],R[3])) and dot(L[3],R[3])>0,
              'leftPlaneAtBoundaryZeptometres':ivstr(L[5]),'rightPlaneAtBoundaryZeptometres':ivstr(R[5]),
              'leftPlaneExactSign':exact_sign(L),'rightPlaneExactSign':exact_sign(R),
              'leftPlaneAtBoundaryUnits1eMinus30Metres':ivstr(L[5],30),
              'rightPlaneAtBoundaryUnits1eMinus30Metres':ivstr(R[5],30),
              'offsetBoundaryDiscrepancyZeptometres':ivstr(norm([x-y for x,y in zip(L[4],R[4])]))})
def vhull(net,a,b,side):
    C,K,D=net
    A=basis(K[0],D[0],u0,side)
    W=coefficients(K[1],D[1],a,b)
    H=[[sum(x*y*C[i][j][k] for i,x in A.items() for j,y in w.items()) for k in range(3)] for w in W]
    return [iv.mpf([S(min(s)).a,S(max(s)).b]) for s in zip(*H)]


uv=deriv(du,1);vv=deriv(dv,1)
span_end=min(x for x in K[1] if x>v0)
eps=min(span_end-v0,Q(1,10**6))
def boundary_derivative(side,a,b):
    x,y,z,w=[vhull(g,a,b,side) for g in (du,dv,uv,vv)]
    c=cross(x,y)
    dc=[u+v for u,v in zip(cross(z,y),cross(x,w))]
    rot=norm(c); assert rot.a>0
    I=list(map(S,N))
    return dot(I,y)+S(d)*(dot(I,dc)/rot-dot(I,c)*dot(c,dc)/rot**3)

for side,w in [('left',L),('right',R)]:
    D1=boundary_derivative(side,v0,v0+eps)
    label=side+'InwardNeighbourhood'
    f0=w[5]
    proof[label]={'width':str(eps),'boundaryResidualStrictPositive':f0.a>0,
        'derivativeZeptometresPerParameter':ivstr(D1),'noRoot':bool(f0.a>0 and D1.a>0)}
print(json.dumps(proof,separators=(',',':')))
