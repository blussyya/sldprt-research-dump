"""Audit whole-rail coverage and find a certified exact support mismatch witness."""
from pathlib import Path
import hashlib
import json
import sys
from math import comb

source=Path(sys.argv[1]).read_text()
prefix=source.split('\nassert deBoor(')[0]
assert len(prefix)<len(source)
exec(compile(prefix,sys.argv[1],'exec'))
r=next(r for r in json.load(sys.stdin) if r['edge']==7055)
assert r['basisSense']=='-' and r['chartCurveSense']=='+'
d=-F(r['offsetMetres'])
assert d>0
chart=r['chart']; c=v(chart['ctrl']); T=v(r['params'])
assert chart['degree']==1 and chart['mult']==[2,2] and v(chart['knots'])==(0,1)
assert T==(1,0) and len(c)==4 and c[0]==1 and c[2]==0 and c[1]==c[3]
v0=c[1]
assert v0>0
assert all(deBoor([c[:2],c[2:]],[F(0),F(0),F(1),F(1)],1,t)==(1-t,v0) for t in (0,F(1,3),F(2,3),1))
U, V=r['count']; raw=v(r['controls']);p=r['degree']
C=[[raw[(i*V+j)*4:(i*V+j+1)*4] for j in range(V)]for i in range(U)]
K=[knot(k,m)for k,m in zip(r['ks'],r['ms'])]
assert K[0]==[0]*3+[1]*3 and p==[2,3] and K[1][3]<v0<K[1][V]
O,A,R=v(r['origin']),v(r['axis']),F(r['radius'])
assert dot(A,A)==1 and R>0

# At constant v, substitute exactly before building the homogeneous polynomial.
# Recover coefficients from values at 0, 1/2, 1 (quadratic Bernstein stencil).
def trim(a):
    a=tuple(a)
    while len(a)>1 and a[-1]==0:a=a[:-1]
    return a
def ps(a,b):
    return trim((a[i]if i<len(a)else 0)+(b[i]if i<len(b)else 0)for i in range(max(len(a),len(b))))
def neg(a):return tuple(-x for x in a)
def pm(a,b):
    r=[F(0)]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):r[i+j]+=x*y
    return trim(r)
def mulc(a,k):return trim(x*k for x in a)
def pd(a):return trim((i*x for i,x in enumerate(a)if i)) or (F(0),)
def pv(a,b):return tuple(ps(x,neg(y))for x,y in zip(a,b))
def pdot(a,b):
    q=(F(0),)
    for x,y in zip(a,b):q=ps(q,pm(x,y))
    return q
def pcross(a,b):
    return tuple(ps(pm(a[i],b[j]),neg(pm(a[j],b[i]))) for i,j in [(1,2),(2,0),(0,1)])
def trans(Q):
    s=pdot(Q,[(x,)for x in A])
    return pv(Q,tuple(mulc(s,x) for x in A))
def interpolate(a,b,c):
    k2=2*(a+c-2*b)
    return trim((a,c-a-k2,k2))
def poly_at(P,x):return sum(k*x**i for i,k in enumerate(P))
sampleU=[F(0),F(1,2),F(1)]
HV=[(deBoor([deBoor(row,K[1],3,v0)for row in C],K[0],2,u),
     deBoor([df(row,K[1],3,v0)for row in C],K[0],2,u)) for u in sampleU]
H=[interpolate(*(r[0][i]for r in HV))for i in range(4)]
Hv=[interpolate(*(r[1][i]for r in HV))for i in range(4)]
Hu=list(map(pd,H));W=H[3];W2=pm(W,W)
Q=pv(tuple(pm(x,W)for x in Hu[:3]),tuple(pm(x,Hu[3])for x in H[:3]))
T=pv(tuple(pm(x,W)for x in Hv[:3]),tuple(pm(x,Hv[3])for x in H[:3]))
N=pcross(Q,T);S=pdot(N,N)
C0=trans(pv(H[:3],tuple(mulc(W,x)for x in O)));N0=trans(N)
L=ps(pm(ps(pdot(C0,C0),neg(mulc(W2,R*R))),S),mulc(pm(W2,pdot(N0,N0)),d*d))
B=mulc(pdot(C0,N0),2*d)
discriminant=ps(pm(L,L),neg(pm(pm(B,B),pm(W2,S))))
spec=[L,B,W,S,discriminant]
digest=hashlib.sha256(json.dumps([[str(k)for k in z]for z in spec],separators=(',',':')).encode()).hexdigest()

def evaluate(u):
    P,du,dv,n=tensor(C,K,p,(u,v0)); radial,eq=signed(P,n,d,O,A,R);x,y=radial
    lo=min(abs(x),abs(y)) if x*y>0 else F(0)
    return lo,u,radial,eq
lo,u,rr,eq=max(evaluate(F(i,64)) for i in range(65))
first=lo,u,rr,eq
for stage in [10,14,18,22,26,30]:
    lg=1<<stage
    center=round(u*lg)
    if stage==10:
        radius=24
    else:
        radius=18
    lo,u,rr,eq=max(evaluate(F(i,lg))for i in range(max(center-radius,0),min(center+radius,lg)+1))
assert lo>0 and not eq
def bracket(x):
    scale=10**58; a,b=x
    return [a.numerator*scale//a.denominator,-((-b.numerator*scale)//b.denominator)]
assert poly_at(W,u)>0 and poly_at(S,u)>0
def bernstein_on(p,a,b):
    # Direct affine composition in the power basis, then conversion to Bernstein.
    q=tuple((b-a)**k*sum(p[i]*comb(i,k)*a**(i-k) for i in range(k,len(p))) for k in range(len(p)))
    n=len(q)-1
    c=tuple(sum(q[k]*F(comb(i,k),comb(n,k)) for k in range(i+1))for i in range(n+1))
    return min(c),max(c)
def whole_bound(n):
    peak=F(0)
    min_w=None
    min_s=None
    for i in range(n):
        a,b=F(i,n),F(i+1,n)
        (al,ah),(bl,bh),(wl,wh),(sl,sh),(dl,dh)=(bernstein_on(z,a,b) for z in spec)
        signOpp=(al>0>bh or bl>0>ah)
        assert signOpp and wl>0 and sl>0
        min_w=wl if min_w is None else min(min_w,wl)
        min_s=sl if min_s is None else min(min_s,sl)
        a_abs=al if al>0 else -ah
        b_abs=bl if bl>0 else -bh
        normal=sqrt01(sl)[0]
        sq_gap=max(abs(dl),abs(dh))/(wl*wl*sl*(a_abs+b_abs*wl*normal))
        assert R*R>sq_gap
        denom=R+sqrt01(R*R-sq_gap)[0]
        peak=max(peak,sq_gap/denom)
    return dict(pieces=n,lowerWApprox=float(min_w),lowerNormalSquareApprox=float(min_s),
                exactRadialUpperCeilingUnits1eMinus58Metres=-((-peak.numerator*10**58)//peak.denominator),
                approximateRadialUpperMetres=float(peak),outwardSignedFactorEveryPiece=True)
print(json.dumps(dict(edge=7055,face=6253,fullWrapperDomain=['1','0'],chartMaps='u=1−t, v fixed',
     positiveWeight=True,distinctPolynomialDegrees=[len(z)-1 for z in spec],exactPolynomialsSHA256=digest,
     witnessLowerBracketUnits1eMinus58Metres=bracket(rr),witnessLowerMetresApprox=float(lo),u=str(u),t=str(1-u),
     uniform64LowerMetresApprox=float(first[0]),uniform64U=str(first[1]),independentWholeBound=whole_bound(32),isWholeAnalyticMaxClaim=False),sort_keys=True,separators=(',',':')))
