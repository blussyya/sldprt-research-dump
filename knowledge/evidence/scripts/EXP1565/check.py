from fractions import Fraction as F
from functools import lru_cache
from math import comb,isqrt
import json,sys,struct,collections
E={3007,3002,2992,2987,3279,2650,2645,2615,2610,2470,2465}
def f(h):return F(struct.unpack('<d',bytes.fromhex(h))[0])
def V(x):return list(map(f,x))
def add(a,b):return [x+y for x,y in zip(a,b)]
def sub(a,b):return [x-y for x,y in zip(a,b)]
def sc(a,t):return [x*t for x in a]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def sgn(x):return (x>0)-(x<0)
def s(x):return 1 if x=='+' else -1
def name(x):return [x.numerator,x.denominator]
@lru_cache(maxsize=None)
def bernstein_coeff(d):
    X=[F(k+1,d+2) for k in range(d+1)]
    M=[[comb(d,j)*x**j*(1-x)**(d-j) for j in range(d+1)]+[F(i==j) for j in range(d+1)]for i,x in enumerate(X)]
    for j in range(d+1):
        k=next(k for k in range(j,d+1) if M[k][j]);M[k],M[j]=M[j],M[k]
        M[j]=sc(M[j],1/M[j][j])
        for i in range(d+1):
            if i!=j:M[i]=sub(M[i],sc(M[j],M[i][j]))
    return X,[q[d+1:] for q in M]
def deBoor(u,k,d,K,C):
    Y=[x[:] for x in C[k-d:k+1]]
    for r in range(1,d+1):
        for j in range(d,r-1,-1):
            i=j+k-d;z=(u-K[i])/(K[i+d-r+1]-K[i])
            Y[j]=add(sc(Y[j-1],1-z),sc(Y[j],z))
    return Y[-1]
def bez(k,d,K,C):
    X,M=bernstein_coeff(d);a,b=K[k],K[k+1]
    P=[deBoor(a+(b-a)*u,k,d,K,C) for u in X]
    return [[dot(x,y)for y in zip(*P)]for x in M]
def prod(a,b):
    d,e=len(a)-1,len(b)-1
    return [sum(a[i]*b[k-i]*F(comb(d,i)*comb(e,k-i),comb(d+e,k))
                for i in range(max(0,k-e),min(k,d)+1))for k in range(d+e+1)]
def deriv(a):
    return [(len(a)-1)*(y-x)for x,y in zip(a,a[1:])]
def power(a):
    d=len(a)-1
    return [sum(a[i]*comb(d,i)*comb(d-i,j-i)*(-1)**(j-i)for i in range(j+1)) for j in range(d+1)]
def trim(a):
    q=a[:]
    while q and not q[-1]:q.pop()
    return q
def gcd(a,b):
    a,b=trim(a),trim(b)
    while b:
        while a and len(a)>=len(b):
            k=len(a)-len(b);r=a[-1]/b[-1]
            for i,x in enumerate(b):a[i+k]-=r*x
            a=trim(a)
        a,b=b,a
    return sc(a,1/a[-1]) if a else None
def ev(a,x):
    q=a[:]
    while len(q)>1:q=[(1-x)*u+x*v for u,v in zip(q,q[1:])]
    return q[0]
def spans(p):
    plane,bs=p['supports'];assert plane['type']=='PLANE' and bs['type']=='B_SURFACE'
    no,O=V(plane['n']),V(plane['p'])
    knot=[[f(x) for x,m in zip(h,k)for _ in range(m)] for k,h in bs['countKnots']]
    assert not bs['rational'] and not bs['closed'] and bs['dim']==3 and bs['degrees'][1]==1 and bs['grid'][1]==2 and knot[1]==[F(0),F(0),F(1),F(1)]
    n=bs['grid'][0];d=bs['degrees'][0];K=knot[0]
    assert len(K)==n+d+1
    src=V(bs['controls']);assert len(src)==n*6
    C=[src[i:i+6] for i in range(0,len(src),6)]
    out=[]
    for k in range(d,n):
        if K[k]==K[k+1]:continue
        bc=bez(k,d,K,C)
        lo,hi=K[k],K[k+1]
        P=list(map(lambda a:a[:3],bc));Q=list(map(lambda a:a[3:],bc))
        assert bez(k,d,K,[q[3:]+q[:3]for q in C])==[q[3:]+q[:3]for q in bc]
        z0=[dot(no,sub(x,O))for x in P];z1=[dot(no,sub(x,O))for x in Q]
        delta=sub(z1,z0)
        Y=[sub(prod(x,delta),prod(sub(y,x),z0))for x,y in zip(zip(*P),zip(*Q))]
        sign=1 if all(x>0 for x in delta) else -1 if all(x<0 for x in delta) else 0
        inV=bool(sign and all(-sign*z>=0 for z in z0) and all(sign*z>=0 for z in z1))
        out.append(dict(lo=lo,hi=hi,F0=z0,F1=z1,D=delta,Y=Y,sign=sign,inV=inV))
    return no,O,out
def split(a,x=F(1,2)):
    q=[a]
    while len(q[-1])>1:q.append([(1-x)*u+x*v for u,v in zip(q[-1],q[-1][1:])])
    return [b[0]for b in q],[b[-1]for b in reversed(q)]
def strict_sign(a,d,n):
    if all(x*d>=0 for x in a) and any(x*d>0 for x in a):return True
    if n==0:return False
    u,v=split(a)
    return strict_sign(u,d,n-1) and strict_sign(v,d,n-1)
def useful(b,k,d):
    Y=b['Y'][k];D=b['D']
    return strict_sign(sub(prod(deriv(Y),D),prod(Y,deriv(D))),d,10)
def restrict(a,lo,hi):
    if lo==hi:return [ev(a,lo)]
    b=split(a,hi)[0]
    return split(b,lo/hi)[1] if lo else b
def hull(b,lo,hi,k):
    Y,D=b['Y'][k],b['D']
    den=prod(D,[F(1)]*(len(Y)-len(D)+1))
    r=[x/y for x,y in zip(restrict(Y,lo,hi),restrict(den,lo,hi))]
    return min(r),max(r)
def at(x,b):
    return [ev(k,x)/ev(b['D'],x) for k in b['Y']]
def sqrt_unit(t):
    q=t*10**42;k=isqrt(q.numerator//q.denominator)
    return [k,k if k*k==q else k+1]
def bounds(X,B,k,m):
    target=X[k]
    got=None
    for i,b in enumerate(B):
        q=at(F(0),b)[k];r=at(F(1),b)[k]
        if not min(q,r)<=target<=max(q,r):continue
        a,z=F(0),F(1)
        for _ in range(100):
            v=(a+z)/2;z1=ev(b['Y'][k],v)/ev(b['D'],v)
            if z1==target:a=z=v;break
            if m*(z1-target)<0:a=v
            else:z=v
        got=(i,a,z)
        break
    if got is None:return None
    i,a,z=got;b=B[i]
    h=[hull(b,a,z,j) for j in range(3)]
    h[k]=(target,target)
    d=0;e=0
    for x,(a0,b0) in zip(X,h):
        da,db=a0-x,b0-x;
        d+=0 if da<=0<=db else min(da*da,db*db)
        e+=max(da*da,db*db)
    u1=b['lo']+a*(b['hi']-b['lo']);u2=b['lo']+z*(b['hi']-b['lo'])
    return dict(u=(u1,u2),span=i,displacementZm=[sqrt_unit(d)[0],sqrt_unit(e)[1]])
def order(bounds,d):
    if not all(bounds):return None
    a,b=bounds
    return a['u'][1]<b['u'][0] if d==1 else b['u'][1]<a['u'][0]
def vote(bounds,d):
    return [order((a,b),d) for a,b in zip(bounds,bounds[1:])]
def check(p):
    plane,bs=p['supports']
    no,O,B=spans(p)
    assert [sgn(q) for q in no]==[0,-1,0] and len(B) in (2,3,4)
    assert all(b['sign']!=0 and b['inV'] for b in B)
    sign=B[0]['sign']
    assert all(b['sign']==sign for b in B)
    vmin,vmax=min(-f/d for b in B for f,d in zip(b['F0'],b['D'])),max(-f/d for b in B for f,d in zip(b['F0'],b['D']))
    assert vmin==vmax and vmin in (0,1)
    assert all(not any(b['F0' if vmin==0 else 'F1']) for b in B)
    adjacent=[]
    for a,b in zip(B,B[1:]):
        s0,s1=at(F(1),a),at(F(0),b)
        v0=-a['F0'][-1]/a['D'][-1];v1=-b['F0'][0]/b['D'][0]
        assert s0==s1 and v0==v1 and a['hi']==b['lo']
        adjacent.append(True)
    raw = [V(x[0]) for x in p['vertices']]
    L = [V(p[k][1])for k in ('start','end')]
    assert [p[k][0]for k in ('start','end')]==['L','L']
    def endpoint(x):
        degrees=[]
        for b in B:
            y=[sub(b['Y'][k],sc(prod(b['D'],[F(1)]*(len(b['Y'][k])-len(b['D'])+1)),x[k]))for k in (0,2)]
            q=gcd(*[power(r) for r in y])
            degrees.append(None if q is None else len(q)-1)
        assert all(d==0 for d in degrees)
        return dict(onPlaneExactly=dot(no,sub(x,O))==0,gcdDegrees=degrees)
    E=[endpoint(x)for x in raw]
    Fp=[endpoint(x)for x in L]
    sign0=sign*s(plane['sense'])*s(bs['sense'])
    signEdge=sign0*(1 if p['edgeSense'] else -1)*s(p['finSense'])
    # Source directions and inverse tests are fixed before inspecting CHART.
    candidates=[(k,z) for k in (0,2)for z in (-1,1)if all(useful(b,k,z)for b in B)]
    tests=None
    if candidates:
        k,m=candidates[0]
        er=[bounds(x,B,k,m) for x in raw]
        lr=[bounds(x,B,k,m) for x in L]
        ch=[bounds(V(x),B,k,m) for x in p['chart']]
        def redacted(w):
            return None if w is None else {k:w[k]for k in ('span','displacementZm')}
        tests=dict(coordinate=k,coordinateMonotone=m,edgeDirectionCheck=order(er,signEdge),
                   limitDirectionCheck=order(lr,sign0),
                   chartDirections=vote(ch,sign0),edgeProxies=list(map(redacted,er)),limitProxies=list(map(redacted,lr)),chart=list(map(redacted,ch)))
    return {k:p[k]for k in ('edge','curve','sourceSpline','loop','fin','opposedFin')}|{
        'uPieces':len(B),'joinedKnots':len(adjacent),'rawWeights':'nonrational implicit ones',
        'uDomain':[name(B[0]['lo']),name(B[-1]['hi'])],
        'normalNumeratorDerivativeHull':[name(min(d for b in B for d in b['D'])),name(max(d for b in B for d in b['D']))],
        'rootSlopeSign':sign,'vBoundary':int(vmin),'rootVRange':[name(vmin),name(vmax)],'edgeEndpoints':E,'LPoints':Fp,
        'sourceCurveUDirection':sign0,'sourceFinUDirection':signEdge,'rawChartCount':len(p['chart']),'coordinateInversion':tests,'exactFiniteTrimAccepted':False}
P=json.load(sys.stdin)
rows=[check(r['packet'])for l in P['loops']for r in l['rows']if 'packet'in r]
assert set(q['edge']for q in rows)==E and len(rows)==11
print(json.dumps({k:P[k]for k in ('h','face','config','surface','body')}|{'rows':rows},sort_keys=True,separators=(',',':')))

