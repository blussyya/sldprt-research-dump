"""Evaluate saved chart endpoints directly in exact homogeneous arithmetic."""
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
from math import isqrt
import json
import sys

def v(q): return tuple(map(F,q))
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def mul(a,t):return tuple(x*t for x in a)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def knot(k,m):return [F(x) for x,m0 in zip(k,m) for _ in range(m0)]
def span(K,p,n,x):
    assert K[p]<=x<=K[n]
    return next(i for i in range(p,n) if K[i]<K[i+1] and (K[i]<=x<K[i+1] or x==K[n]==K[i+1]))
def deBoor(P,K,p,x):
    assert len(K)==len(P)+p+1
    u=span(K,p,len(P),x); Q=list(P[u-p:u+1])
    for j in range(1,p+1):
        for i in range(p,j-1,-1):
            k=u-p+i;t=(x-K[k])/(K[k+p-j+1]-K[k])
            Q[i]=add(mul(Q[i-1],1-t),mul(Q[i],t))
    return Q[-1]
def df(P,K,p,x):
    return deBoor([mul(sub(b,a),p/(K[i+p+1]-K[i+1])) for i,(a,b) in enumerate(zip(P,P[1:]))],
                 K[1:-1],p-1,x)
def tensor(C,K,D,uv):
    A=[deBoor(r,K[1],D[1],uv[1]) for r in C]
    B=[df(r,K[1],D[1],uv[1]) for r in C]
    h=deBoor(A,K[0],D[0],uv[0]);a=df(A,K[0],D[0],uv[0]);b=deBoor(B,K[0],D[0],uv[0])
    assert h[3]>0
    p=mul(h[:3],1/h[3]);du=mul(sub(a[:3],mul(p,a[3])),1/h[3]);dv=mul(sub(b[:3],mul(p,b[3])),1/h[3])
    return p,du,dv,cross(du,dv)
def sqrt01(x,scale=10**80):
    assert x>=0
    Y=x.numerator*scale**2
    a=isqrt(Y//x.denominator)
    return F(a,scale),F(a+int(a*a*x.denominator!=Y),scale)
def radical0(a,b,n):return a==b==0 or a*b<0 and a*a*n==b*b
def signed(P,N,d,O,A,R):
    def pr(x):return sub(x,mul(A,dot(x,A)/dot(A,A)))
    W,V=pr(sub(P,O)),pr(N);n=dot(N,N)
    lo,hi=sqrt01(n)
    assert lo>0
    a=dot(W,W)+d*d*dot(V,V)/n;b=2*d*dot(W,V)
    l,h=sorted((a+b/lo,a+b/hi))
    return (sqrt01(l)[0]-R,sqrt01(h)[1]-R),radical0(a-R*R,b,n)
def fmt(x):return format(D(x.numerator)/D(x.denominator),'.18E')
def outward(interval,M=10**55):
    lo,hi=interval
    return [(lo.numerator*M)//lo.denominator,-((-hi.numerator*M)//hi.denominator)]

def work(r):
    nu,nv=r['count']; raw=v(r['controls']);p=r['degree']
    C=[[raw[(i*nv+j)*4:(i*nv+j+1)*4] for j in range(nv)] for i in range(nu)]
    assert all(z[3]>0 for row in C for z in row)
    K=[knot(k,m) for k,m in zip(r['ks'],r['ms'])]
    for i,(k,m) in enumerate(zip(K,r['ms'])):
        assert m[0]==m[-1]==p[i]+1 and len(k)==r['count'][i]+p[i]+1
    transpose_control=[[raw[(j*nu+i)*4:(j*nu+i+1)*4] for j in range(nv)] for i in range(nu)]
    ch=r['chart']; cw=v(ch['ctrl']);cp=[cw[i:i+2]for i in range(0,len(cw),2)];ck=knot(ch['knots'],ch['mult'])
    O,A,R=v(r['origin']),v(r['axis']),F(r['radius'])
    d=F(r['offsetMetres'])*(1 if r['basisSense']=='+' else -1)
    alt=F(r['offsetMetres'])*(1 if r['chartCurveSense']=='+' else -1)
    result=[]
    for t,z in zip(v(r['params']),r['numeric']):
        UV=deBoor(cp,ck,ch['degree'],t)
        assert UV==v(z['uv'])
        P,du,dv,N=tensor(C,K,p,UV)
        norm=dot(N,N);assert norm>0
        native,eq=signed(P,N,d,O,A,R)
        wrong,weq=signed(P,N,alt,O,A,R)
        assert d==-alt and z['correctSense']==(-1 if r['basisSense']=='-' else 1)
        assert dot(N,v(z['normal']))>0
        wrongP,_,_,wrongN=tensor(transpose_control,K,p,UV)
        cell=[span(K[i],p[i],r['count'][i],x) for i,x in enumerate(UV)]
        assert all(K[i][cell[i]] < K[i][cell[i]+1] for i in range(2))

        # One-sided approach from the interior only. The retained polynomial spans and positive
        # weight give continuous derivatives at the tested corner. No extrapolation or clamp.
        near=[]
        for j in (12,24,36):
            uu=[x+(K[i][p[i]]+K[i][r['count'][i]]-2*x)/10**j for i,x in enumerate(UV)]
            assert all(span(K[i],p[i],r['count'][i],x)==cell[i] for i,x in enumerate(uu))
            y,_,_,n=tensor(C,K,p,uu)
            interval,_=signed(y,n,d,O,A,R)
            near.append(max(abs(x-y) for x in interval for y in native))
        swapped=None
        if all(K[i][p[i]]<=x<=K[i][r['count'][i]] for i,x in enumerate(UV[::-1])):
            X,_,_,Y=tensor(C,K,p,UV[::-1]);swapped=bool(N==Y and P==X)
        result.append(dict(exactNormalNonzero=True,normalSquaredApprox=fmt(norm),
          normalAngleWithPinnedPositive=True,uvOrderAgreesPinned=True,
          reverseUvIdentical=swapped,regularOneSidedConvergenceUpperMetres=[fmt(x) for x in near],
          finiteSpanCell=cell,alternateControlOrderPositionDifferent=wrongP!=P,
          alternateControlOrderNormalDifferent=wrongN!=N,
          signedRadialMetres=list(map(fmt,native)),signedOutwardUnits1eMinus55Metres=outward(native),
          offsetChartSenseControlMetres=list(map(fmt,wrong)),chartSenseControlOutwardUnits1eMinus55Metres=outward(wrong),
          exactCoincidence=eq,chartSenseCoincidence=weq,pinnedBinary64RadialMetres=z['cylinderRadial']))
    return {k:r[k] for k in ('h','face','edge','ownFin','peerFin','cylinder','surfaceIndex','chartIndex','basisSense','offsetSense','chartCurveSense','offsetMetres')}|{'ends':result}

assert deBoor([(F(0),),(F(2),)],[F(0),F(0),F(1),F(1)],1,F(1,4))==(F(1,2),)
assert df([(F(0),),(F(2),)],[F(0),F(0),F(1),F(1)],1,F(1,4))==(F(2),)
with localcontext() as c:
    c.prec=90
    print(json.dumps([work(r) for r in json.load(sys.stdin)],sort_keys=True,separators=(',',':')))
