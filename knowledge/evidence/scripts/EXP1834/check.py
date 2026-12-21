from bisect import bisect_right
from fractions import Fraction as Q
from itertools import pairwise
from math import isqrt
from pathlib import Path
import json,lzma,sys

root,check=map(Path,sys.argv[1:])
prior=json.loads(check.read_text())['original']['frames']
bytesBefore=json.loads((root/'EXP1809/original.json').read_text())
with lzma.open(root/'EXP1776/proof.ndjson.xz') as f:typedBefore=json.loads(f.readline())
data=json.load(sys.stdin)
assert len(data)==len(typedBefore)
# Use both the weighted difference spline and independently evaluated raw profiles.
def boor(K,H,p,t):
    j=bisect_right(K,t)-1
    assert p<=j<len(H) and K[j]<t<K[j+1]
    d=[list(x) for x in H[j-p:j+1]]
    for k in range(1,p+1):
        for r in range(p,k-1,-1):
            a=j-p+r
            q=(t-K[a])/(K[a+p-k+1]-K[a])
            assert 0<=q<=1
            d[r]=[(1-q)*x+q*y for x,y in zip(d[r-1],d[r])]
    return d[-1]
def cox(K,p,t):
    w=[Q(a<=t<b) for a,b in pairwise(K)]
    for r in range(1,p+1):
        w=[((t-K[j])*w[j]/(K[j+r]-K[j]) if K[j+r]>K[j] else Q(0))+
           ((K[j+r+1]-t)*w[j+1]/(K[j+r+1]-K[j+1]) if K[j+r+1]>K[j+1] else Q(0))
           for j in range(len(w)-1)]
    assert sum(w)==1
    return w
def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))
def proj(a):
    assert a[3]>0
    return tuple(x/a[3] for x in a[:3])
def sq(a):
    return sum(x*x for x in a)
def bound(x):
    scale=10**30
    n=isqrt(x.numerator*scale**2//x.denominator)
    assert Q(n,scale)**2<=x<Q(n+1,scale)**2
    return [n,n if Q(n,scale)**2==x else n+1]
def residual(x):
    p,n=x['p'],x['n']
    assert not x['periodic']
    K=[Q(float(u)) for u in x['knots']]
    assert 0<p<n and len(K)==n+p+1 and K[p]<K[n]
    assert all(a<=b for a,b in pairwise(K)) and all(K[j]<K[j+p+1] for j in range(n))
    A,B=map(list,zip(*[[tuple(Q(int(w),1<<1074) for w in t) for t in q] for q in x['profiles']]))
    assert len(A)==len(B)==n and all(a[3]==b[3]>0 for a,b in zip(A,B))
    D=[sub(b[:3],a[:3])+(a[3],) for a,b in zip(A,B)]
    def at(t):
        w=cox(K,p,t)
        assert len(w)==n
        C=[tuple(sum(v*a[k] for a,v in zip(row,w)) for k in range(4)) for row in [A,B]]
        z=sub(proj(C[1]),proj(C[0]))
        assert proj(boor(K,D,p,t))==z
        return z
    picked=[]
    for lo,hi in pairwise(K[p:n+1]):
        if lo>=hi:continue
        for j in range(1,p+2):
            u=lo+(hi-lo)*Q(j,p+2)
            a=at(u)
            if not picked or a!=picked[0]:
                picked.append(a)
            if len(picked)==2:break
        if len(picked)==2:break
    assert len(picked)==2
    separation=sq(sub(*picked))
    # With positive weights every displacement is in the projected difference hull.
    upper=max(sq(sub(projected,picked[0])) for projected in map(proj,D))
    assert 0<separation<=upper
    return [bound(separation),bound(separation/4),bound(upper)]

oldForms=[]; oldRules=[]; report=[]
for h,old in zip(data,typedBefore,strict=True):
    codes=h.pop('codes')
    assert h==old and len(codes)==len(h['associations'])
    if not codes:continue
    key=[h[v] for v in ('h','stream','frame','expandedDigest')]
    before=[];rules=[]
    for c in codes:
        move=c.pop('sweepResidual'); rule=c.pop('ruling')
        before.append(c);rules.append([c['nurbs'],c['form'][1],rule])
        if move:report.append(key+[c['surface'],c['nurbs'],*residual(move)])
    oldForms.append(key+[before])
    oldRules.append(key+[rules])
assert oldForms==bytesBefore and oldRules==prior and len(report)==34
print(json.dumps(dict(distanceUnitMetres='1e-30',rows=report),sort_keys=True,separators=(',',':')))
