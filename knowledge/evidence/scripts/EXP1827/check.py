from collections import Counter
from fractions import Fraction as Q
from itertools import pairwise
from bisect import bisect_right
from math import isqrt
from pathlib import Path
import json,lzma,sys

def eval_span(K,H,p,t):
    k=bisect_right(K,t)-1
    assert p<=k<len(H) and K[k]<t<K[k+1]
    c=[list(x) for x in H[k-p:k+1]]
    for r in range(1,p+1):
        for j in range(p,r-1,-1):
            i=k-p+j
            den=K[i+p-r+1]-K[i]
            q=(t-K[i])/den if den else Q(0)
            c[j]=[(1-q)*a+q*b for a,b in zip(c[j-1],c[j])]
    T=c[-1]
    assert T[3]>0
    return tuple(x/T[3] for x in T[:3])
def eval_ref(K,H,p,t):
    w=[Q(K[j]<=t<K[j+1]) for j in range(len(K)-1)]
    for i in range(1,p+1):
        w=[
             ((t-K[j])*w[j]/(K[j+i]-K[j]) if K[j+i]>K[j] else Q(0))+
             ((K[j+i+1]-t)*w[j+1]/(K[j+i+1]-K[j+1]) if K[j+i+1]>K[j+1] else Q(0))
             for j in range(len(w)-1)]
    assert len(w)==len(H) and sum(w)==1
    T=[sum(a*x[j] for a,x in zip(w,H)) for j in range(4)]
    assert T[3]>0
    return tuple(x/T[3] for x in T[:3])
def sq(a,b):
    return sum((x-y)**2 for x,y in zip(a,b))
def bracket(x):
    assert x>=0
    z=10**27
    s=isqrt(x.numerator*z*z//x.denominator)
    assert Q(s,z)**2<=x<Q(s+1,z)**2
    return [s,s if x==Q(s,z)**2 else s+1]
mode,known,support=sys.argv[1:]
base=json.loads(lzma.decompress(Path(known).read_bytes()))
assert mode in ('original','net')
rows=json.load(sys.stdin)
with lzma.open(support) as f:
    prior=json.loads(f.readlines()[0 if mode=='original' else 1])
assert len(rows)==len(prior)
scope={}
for r in base:
    scope[(r[0],r[1],r[2])]=r
counts=Counter()
redacted=[]
for r,oldFrame in zip(rows,prior,strict=True):
    codes=r.pop('codes')
    assert r==oldFrame
    if not codes:continue
    h,i,j=r['h'],r['stream'],r['frame']
    old=scope.pop((h,i,j))
    assert old[-2]==r['expandedDigest']
    observed=[]
    for marker in codes:
        if marker['marker']!='D':continue
        case=marker.pop('boundary')
        counts['D']+=1
        if not case['guard']:
            counts['refusedBasis']+=1
            observed.append([marker['name'],marker['surface'],marker['data'],marker['offset'],'refusedBasis'])
            continue
        if case['periodicVarying']:counts['literalCanonicalPeriodicVarying']+=1
        C=[tuple(Q(float(y)) for y in x) for x in case['rows']]
        K=[Q(float(y)) for y in case['knots']]
        p=case['p']
        n=len(C)
        assert 0<p<n and len(K)==p+n+1 and K[p]<K[n] and all(a<=b for a,b in pairwise(K))
        assert all(K[q]<K[q+p+1] for q in range(n))
        assert all(len(x)==case['dim'] for x in C)
        H=C if case['rat'] else [x+(Q(1),) for x in C]
        assert all(len(x)==4 and x[3]>0 for x in H)
        basePoint=H[0]
        const=all(all(x[k]*basePoint[3]==basePoint[k]*x[3] for k in range(3)) for x in H)
        counts['exactCollapse' if const else 'distinctActiveHomogeneousDirection']+=1
        witness=None
        bound=Q(0)
        if not const:
            projected=[tuple(y/x[3] for y in x[:3]) for x in H]
            bound=max(sq(projected[0],x) for x in projected)*4
            first=None
            for lo,hi in pairwise(K[p:n+1]):
                if lo>=hi:continue
                for j in range(1,p+2):
                    t=lo+(hi-lo)*Q(j,p+2)
                    x=eval_span(K,H,p,t)
                    assert x==eval_ref(K,H,p,t)
                    if first is None:first=x
                    if first!=x:
                        gap=sq(first,x)
                        assert 0<gap<=bound
                        witness=bracket(gap)
                        break
                if witness is not None:break
            assert witness is not None and witness[0]>0
        observed.append([marker['name'],marker['surface'],marker['data'],marker['offset'],
                         'exactCollapse' if const else 'distinctActiveHomogeneousDirection',witness,bracket(bound)])
    assert codes==old[-1]
    if observed:
        redacted.append([h,i,j,r['expandedDigest'],observed])
assert not scope
print(json.dumps(dict(counts=counts,frames=redacted),sort_keys=True,separators=(',',':')))
