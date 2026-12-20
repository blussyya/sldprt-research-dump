"""Certify the literal whole-chart radial discrepancy by rational polynomials."""
import hashlib
from fractions import Fraction as F
from math import comb
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from compare_operator import basis, data, dot, q, signed_cylinder, surface, sqrt_bounds


class Poly:
    def __init__(self, val):
        a=tuple(map(F, val)) if isinstance(val,(list,tuple)) else (F(val),)
        while len(a)>1 and not a[-1]:
            a=a[:-1]
        self.a=a

    def __add__(self,b):
        if not isinstance(b,Poly):
            b=Poly(b)
        return Poly([(self.a[i] if i<len(self.a)else 0)+(b.a[i] if i<len(b.a)else 0)
                     for i in range(max(len(self.a),len(b.a)))])

    __radd__=__add__

    def __neg__(self): return Poly(tuple(-x for x in self.a))
    def __sub__(self,b): return self+-b

    def __mul__(self,b):
        if not isinstance(b,Poly):
            b=Poly(b)
        z=[F(0)]*(len(self.a)+len(b.a)-1)
        for i,x in enumerate(self.a):
            for j,y in enumerate(b.a):
                z[i+j]+=x*y
        return Poly(z)

    __rmul__=__mul__

    def derivative(self):
        return Poly([i*x for i,x in enumerate(self.a)if i] or [0])

    def power(self,n):
        out=Poly(1)
        for _ in range(n):out*=self
        return out

    def bernstein(self):
        n=len(self.a)-1
        return tuple(sum(self.a[k]*F(comb(i,k),comb(n,k))for k in range(i+1))for i in range(n+1))


def cut(c):
    l=[c[0]];r=[c[-1]]
    while len(c)>1:
        c=tuple((a+b)/2 for a,b in zip(c,c[1:]))
        l.append(c[0]);r.append(c[-1])
    return tuple(l),tuple(reversed(r))


def vsub(a,b):return tuple(x-y for x,y in zip(a,b))
def vmul(a,k):return tuple(x*k for x in a)
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def bounds(coeff,radius,depth=0,minimum_depth=0):
    A,B,W,S,D=coeff
    wl,sl=min(W),min(S)
    al=max(min(A),-max(A),F(0))
    opposed=(min(A)>0>max(B))or(min(B)>0>max(A))
    if depth>=minimum_depth and wl>0 and sl>0 and al>0 and opposed:
        bl=max(min(B),-max(B),F(0))
        ss=sqrt_bounds(sl)[0]
        den=(al+bl*wl*ss)*wl*wl*sl
        magnitude=max(map(abs,D))
        rough=magnitude/(den*radius)
        return magnitude/(den*max(radius,2*radius-rough)),depth,1
    if (min(A)>0 and min(B)>0) or (max(A)<0 and max(B)<0):
        return None,depth,1
    if depth>=8:
        return None,depth,1
    t=list(map(cut,coeff))
    a,b=map(lambda x:bounds(x,radius,depth+1,minimum_depth),([x[0]for x in t],[x[1]for x in t]))
    return (max(a[0],b[0])if a[0]is not None and b[0]is not None else None,max(a[1],b[1]),a[2]+b[2])


def model(r):
    assert r['edge']==7055 and r['face']==6253
    data0=r['operator'];grid,(K,L)=data(data0)
    assert K==[F(0)]*3+[F(1)]*3 and data0['degree']==[2,3]
    u1,v1,u0,v0=q(r['uv'])
    assert (u0,u1)==(0,1) and v0==v1 and r['bits']['degree']==1
    assert r['bits']['count']==2 and r['mult']==[2,2] and q(r['knots'])==(0,1)
    assert sorted(q(r['params']))==[0,1]
    (a,)=basis(L,3,len(grid[0]),v0)
    _,(VB,VD)=a
    U=Poly([0,1]);A=Poly([1,-1]);u=[A*A,2*U*A,U*U]
    def comb4(w):
        return tuple(sum(u[i]*sum(w[j]*grid[i][j][k]for j in range(len(w)))for i in range(3))for k in range(4))
    H,Hv=comb4(VB),comb4(VD)
    Hu=tuple(h.derivative()for h in H)
    W=H[3]
    D=vsub(vmul(Hu[:3],W),vmul(H[:3],Hu[3]))
    E=vsub(vmul(Hv[:3],W),vmul(H[:3],Hv[3]))
    N=cross(D,E)
    S=dot(N,N)
    cr=r['cylinder']
    O,Z,X,R=q(cr['base']),q(cr['axis']),q(cr['x']),F(cr['radius'])
    assert dot(Z,Z)==dot(X,X)==1 and dot(Z,X)==0
    def project(p):return vsub(p,vmul(Z,dot(p,Z)))
    C=project(vsub(H[:3],vmul(O,W)))
    T=project(N)
    d=F(data0['offset'])*(1 if data0['sense']=='+' else -1)
    if r['testReverse']:
        d=-d
    A=(dot(C,C)-W*W*R**2)*S+W*W*d**2*dot(T,T)
    B=2*d*dot(C,T)
    D=A*A-B*B*W*W*S
    spec=[A,B,W,S,D]
    gram=[x.bernstein()for x in spec]
    phases=[bounds(gram,R,minimum_depth=k)for k in ((0,2,4,6,8)if not r['testReverse']else (0,))]
    while len(phases)>1 and phases[-1][0] is None:
        phases.pop()
    b,depth,count=phases[-1]
    witnesses=[]
    for j in range(257):
        t=F(j,256)
        u0=basis(K,2,3,t)
        assert len(u0)==1
        P,Q=surface(grid,u0[0][1],a[1])
        exact,radial=signed_cylinder(P,Q,d,O,Z,R)
        lo,hi=map(F,radial)
        lower=min(abs(lo),abs(hi))if lo*hi>0 else F(0)
        upper=max(abs(lo),abs(hi))
        assert b is None or upper<=b
        witnesses.append((lower,j,lo,hi,exact))
    lo,j,x,y,exact=max(witnesses)
    serial=json.dumps([[str(k)for k in x.a]for x in spec],separators=(',',':'))
    if not r['testReverse']:
        assert exact is False and F(3288,10**15)<lo<=b<F(3353,10**15)
    return dict(h=r['h'],face=r['face'],edge=r['edge'],boundsCandidateMetres=str(b)if b is not None else None,
                approximationOfExactUpperMetres=None if b is None else float(b),dyadicMaximumDepth=depth,
                leaves=count,stages=[[depth,count,None if v is None else str(v)]for v,depth,count in phases],
                lowerWitness=dict(atU=str(F(j,256)),signedRadiusIntervalMetres=list(map(str,(x,y))),
                                  maxAbsResidualLowerMetres=str(lo),coincides=exact),
                operatorSenses='reversed'if r['testReverse']else 'saved',
                degrees=[len(x.a)-1 for x in spec],exactPolynomialsSHA256=hashlib.sha256(serial.encode()).hexdigest())

R=next(r for r in json.load(sys.stdin)if r['edge']==7055)
print(json.dumps([model(dict(R,testReverse=value))for value in (False,True)],sort_keys=True,separators=(',',':')))
