"""Test whether independent binary64 bins could explain line/vertex discrepancies."""
from collections import Counter
from fractions import Fraction as F
import hashlib
import json
from math import inf,nextafter,isqrt
import struct
import sys

def number(h):return struct.unpack('<d',bytes.fromhex(h))[0]
def hx(w):return struct.pack('<d',w).hex()
def value(h):return F(number(h))
def vec(a):return list(map(value,a))
def pair(a):return [a.numerator,a.denominator]
def bins(h):
    x=number(h);a=F(x)
    if x==0:
        z=F(1,1<<1075)
        return (-z,F(0)) if h==hx(-0.) else (F(0),z)
    return (a+F(nextafter(x,-inf)))/2,(a+F(nextafter(x,inf)))/2
def sub(a,b):return a[0]-b[1],a[1]-b[0]
def mul(a,b):
    z=[x*y for x in a for y in b]
    return min(z),max(z)
def cross(a,b):
    return [sub(mul(a[j],b[k]),mul(a[k],b[j])) for j,k in [(1,2),(2,0),(0,1)]]
def exact_cross(a,b):
    return [a[j]*b[k]-a[k]*b[j] for j,k in [(1,2),(2,0),(0,1)]]
def strict_between(lo,hi,x):
    return lo<x<hi
def root_floor_m_zm(x):
    q=x*10**42
    return isqrt(q.numerator//q.denominator)
def sense(x):
    assert x in ('+','-')
    return 1 if x=='+' else -1
def order(p):
    return sense(p['sense'])*sense(p['flags'][0])*(sense(p['flags'][1]) if p['type']=='TRIMMED_CURVE' else 1)
def choose(lo,hi):
    if lo is None:return hi-1 if hi is not None else F(0)
    if hi is None:return lo+1
    return (lo+hi)/2 if lo<hi else None
def coeffs_solve(ineq):
    # Strict linear system a*t0+b*t1<c. Eliminate t1.
    lows=[];ups=[];oned=[]
    for a,b,c in ineq:
        if b==0:oned.append((a,c))
        elif b>0:ups.append((-a/b,c/b))
        else:lows.append((-a/b,c/b))
    for a,b in lows:
        for c,d in ups:oned.append((a-c,d-b))
    L,H=[],[]
    for a,b in oned:
        if not a:
            if b<=0:return None
        elif a<0:L.append(b/a)
        else:H.append(b/a)
    x=choose(max(L,default=None),min(H,default=None))
    if x is None:return None
    y=choose(max((a*x+b for a,b in lows),default=None), min((a*x+b for a,b in ups),default=None))
    if y is None:return None
    assert all(a*x+b*y<c for a,b,c in ineq)
    return x,y

def construct(words,D,orient,plane_at,plane_axis):
    B=[list(map(bins,w)) for w in words]
    raw=[vec(p)for p in words]
    # Coefficients of -d*t for each origin interval.
    ineq=[(F(orient),F(-orient),F(0))]
    for k,d in enumerate(D):
        if k==plane_axis and not d and all(q[k]==plane_at for q in raw):
            continue
        T=[(F(0),F(0)),(-d,F(0)),(F(0),-d)]
        for i,(a,b) in enumerate(T):
            for j,(c,e) in enumerate(T):
                if i!=j:ineq.append((a-c,b-e,B[j][k][1]-B[i][k][0]))
    pars=coeffs_solve(ineq)
    if pars is None:return None
    assert orient*(pars[1]-pars[0])>0
    o=[]
    for k,d in enumerate(D):
        if k==plane_axis and not d and all(q[k]==plane_at for q in raw):
            o.append(plane_at);continue
        w=[B[0][k],tuple(z-d*pars[0] for z in B[1][k]),tuple(z-d*pars[1] for z in B[2][k])]
        q=choose(max(a for a,b in w),min(b for a,b in w));assert q is not None;o.append(q)
    lat=[o]+[[a+t*d for a,d in zip(o,D)] for t in pars]
    for w,vv in zip(words,lat):
        for k,(h,x) in enumerate(zip(w,vv)):
            if k==plane_axis and x==plane_at==value(h):continue
            assert strict_between(*bins(h),x) and hx(float(x))==h
    on_plane=all(x[plane_axis]==plane_at for x in lat)
    nums=[[pair(x)for x in p]for p in lat]+[[pair(x) for x in pars]]
    dig=hashlib.sha256(json.dumps(nums,separators=(',',':')).encode()).hexdigest()
    return {'witnessDigest':dig,'fixedLiteralDirection':True,'exactOriginalPlane':on_plane,'orientationAgrees':True}

P=json.load(sys.stdin)
axis=[k for k,x in enumerate(P['plane']['n'])if x!=0]
assert len(axis)==1
k=axis[0];alt=F(P['plane']['p'][k])
rows=[]
for l in P['loops']:
 for p in l['rows']:
    if p['kind']!='LINE':continue
    q=p['line']; words=[q['p'],*p['points']]
    D=vec(q['d']);assert D[k]==0
    Dbin=list(map(bins,q['d']))
    pv=list(map(vec,words))
    B=[list(map(bins,x)) for x in words]
    dc=[('origin to first',0,1),('origin to second',0,2),('first to second',1,2)]
    exclude=[];lack=[]
    for n,i,j in dc:
        delta=[sub(b,a) for a,b in zip(B[i],B[j])]
        observed=exact_cross([b-a for a,b in zip(pv[i],pv[j])],D)
        if any(observed):lack.append(n)
        for k1,(a,b) in enumerate(cross(delta,Dbin)):
            if a>0 or b<0:exclude.append({'pair':n,'crossComponent':k1,'minMax':[pair(a),pair(b)]})
    assert 'origin to first' in lack or 'origin to second' in lack
    r={'edge':p['edge'],'loop':l['loop'],'edgeType':p['type'],'rawNonzeroCrossPairs':lack,'exclusions':exclude,'offPlaneStoredCoordinates':sum(v[k]!=alt for v in pv)}
    if exclude:
        r['status']='rounding bins incompatible'
        maxDirectionSquared=sum(max(abs(a),abs(b))**2 for a,b in Dbin)
        rhs=[min(abs(F(*z['minMax'][0])),abs(F(*z['minMax'][1]))) for z in exclude if z['pair']=='first to second']
        assert rhs
        r['endToEndTransverseLowerSquared']=pair(max(rhs)**2/maxDirectionSquared)
        r['endToEndTransverseLowerZm']=root_floor_m_zm(F(*r['endToEndTransverseLowerSquared']))
    else:
        witness=construct(words,D,order(p),alt,k)
        if witness:r.update(status='inside-bin fixed-direction witness',**witness)
        else:r['status']='unresolved bins'
    rows.append(r)
assert len(rows)==103
print(json.dumps({k:P[k]for k in ['h','face','surface','config']}|{'rows':rows},sort_keys=True,separators=(',',':')))

