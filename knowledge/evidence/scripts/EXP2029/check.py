from fractions import Fraction as Q
from itertools import permutations
from math import isfinite, isqrt, nextafter, inf
from pathlib import Path
import json
import struct
import sys

mode, source=sys.argv[1:]
f=Q.from_float
words=lambda v: tuple(struct.pack('>d',x) for x in v)
v3=lambda p,k: tuple(map(f,p[k]))
dot=lambda a,b: sum(x*y for x,y in zip(a,b))
cross=lambda a,b: tuple(a[i]*b[j]-a[j]*b[i] for i,j in ((1,2),(2,0),(0,1)))
minus=lambda a,b: tuple(x-y for x,y in zip(a,b))
sign=lambda q: (q>0)-(q<0)
def square_root(q):
    p=256
    i=isqrt((q.numerator << (2*p)) // q.denominator)
    return Q(i,1<<p),Q(i+1,1<<p)

def rounded(lo,hi,x):
    a=(f(nextafter(x,-inf))+f(x))/2
    b=(f(nextafter(x,inf))+f(x))/2
    even=not(int.from_bytes(struct.pack('>d',x),'big')&1)
    return (a<lo or a==lo and even) and (hi<b or hi==b and even)

def same(f0,f1,keys):
    return all(words(f0[k] if isinstance(f0[k],list) else [f0[k]])==
               words(f1[k] if isinstance(f1[k],list) else [f1[k]]) for k in keys)

def pair(s,t,raw):
    a,k,x=s;b,j,y=t
    if k!=j or raw is None or not isfinite(raw) or x.get('sense') not in ('+','-'):
        return None
    d=f(raw)*(1 if x['sense']=='+' else -1)
    out={'from':a,'to':b,'kind':k,'signedOffset':sign(d)}
    if k=='CYLINDER' and same(x,y,('pvec','axis','x_axis')):
        expected=f(x['radius'])+d
        return dict(out,exact=f(y['radius'])==expected,
                    rounded=rounded(expected,expected,y['radius']),
                    observedRadiusChange=sign(f(y['radius'])-f(x['radius'])))
    if k=='PLANE' and same(x,y,('normal','x_axis')):
        n=v3(x,'normal');p=v3(x,'pvec')
        m=dot(n,n)
        if m<=0:return None
        lo,hi=(Q(1),Q(1))if m==1 else square_root(m)
        if lo<=0:return None
        bounds=[sorted((a+d*b/lo,a+d*b/hi))for a,b in zip(p,n)]
        return dict(out,exact=all(a==b==f(v) for (a,b),v in zip(bounds,y['pvec'])),
                    rounded=all(rounded(a,b,v)for (a,b),v in zip(bounds,y['pvec'])),
                    observedNormalChange=sign(dot(n,minus(v3(y,'pvec'),p))))
    if k=='CONE' and same(x,y,('axis','x_axis','sin_half_angle','cos_half_angle')):
        axis=v3(x,'axis');p=v3(x,'pvec');q=v3(y,'pvec')
        az=minus(q,p)
        s0,c0=f(x['sin_half_angle']),f(x['cos_half_angle'])
        r0=f(x['radius'])+d*c0
        l=m=dot(axis,axis)
        if m<=0 or s0<=0 or c0<=0:return None
        norm0,norm1=square_root(s0*s0+c0*c0)
        ax0,ax1=square_root(m)
        if not norm0 or not ax0:return None
        rb=sorted((f(x['radius'])+d*c0/norm0,f(x['radius'])+d*c0/norm1))
        qp=[a-d*s0*b for a,b in zip(p,axis)]
        qb=[sorted((a-d*s0*b/(norm0*ax0),a-d*s0*b/(norm1*ax1)))for a,b in zip(p,axis)]
        rc=sign(f(y['radius'])-f(x['radius']))
        zc=sign(dot(az,axis))
        return dict(out,exact=False,rounded=False,
                    literalFrameAxisLineDifferent=any(cross(az,axis)),
                    observedRadiusChange=rc,observedAxisShift=zc,
                    agreesWithOffsetDirection=bool(d) and rc==sign(d) and zc==-sign(d),
                    literalPredictionRounding=[rounded(r0,r0,y['radius']),*[rounded(a,a,b)for a,b in zip(qp,y['pvec'])]],
                    normalizedPredictionRounding=[rounded(*rb,y['radius']),*[rounded(*b,a)for b,a in zip(qb,y['pvec'])]])
    return None

def one(x):
    u=x['supports']; t=x['spineSurfaces']; d=x['offsets']
    assert len(u)==len(d)==2
    out={k:x[k] for k in ('i','a','z','spine','contexts','type')}
    out.update(nonzeroSlots=sum(bool(a)for a in d),pairMagnitudeEqual=abs(d[0])==abs(d[1]),
               distinctOffsets=d[0]!=d[1])
    if x['type']!='R' or not x['contexts'] or len(t)!=2:
        return dict(out,eligible=False)
    ties=[]
    for perm in permutations(range(2)):
        r=[pair(u[i],t[j],d[i])for i,j in enumerate(perm)]
        good=sum(a is not None and (a['rounded'] or a.get('agreesWithOffsetDirection',False))for a in r)
        ties.append((good,perm,r))
    ties.sort(key=lambda x:(-x[0],x[1]))
    n,p,a=ties[0]
    def control(dd):
        return [bool(a and (a['rounded'] or a.get('agreesWithOffsetDirection',False)))
                for i,j in enumerate(p) for a in [pair(u[i],t[j],dd[i])]]
    return dict(out,eligible=True,uniqueBest=n>ties[1][0],pairs=a,perm=p,count=n,
                reverseSign=control([-y for y in d]),swapOffsets=control(d[::-1]),
                displaced=[control(s) for s in x['shift']])

raw=json.loads(Path(source).read_bytes())
result=[]
for frame in raw:
    if not frame['rangeCases']:continue
    result.append(dict(h=frame['h'],code=frame['code'],config=frame['config'],stream=frame['stream'],frame=frame['frame'],
                       streamDigest=frame['streamDigest'],expandedDigest=frame['expandedDigest'],
                       rows=[one(row)for row in frame['rangeCases']]))
if mode=='original':
    q,=result
    assert q['h'].startswith('3c4752f1') and q['code']==15000 and q['config']==0 and q['frame']==0
    assert {(r['i'],r['a'],r['z'])for r in q['rows']}=={(1127,35052,35068),(1159,36003,36019)}
    for r in q['rows']:
        assert r['uniqueBest'] and r['count']==2 and not r['distinctOffsets']
        a,b=r['pairs']
        assert a['kind']=='CONE' and a['literalFrameAxisLineDifferent'] and a['signedOffset']==-1
        assert a['literalPredictionRounding']==a['normalizedPredictionRounding']==[False,True,True,False]
        assert b['kind']=='CYLINDER' and b['exact'] and b['signedOffset']==1
        assert not any(r['reverseSign'])
    assert [r['perm']for r in q['rows']]==[(0,1),(1,0)]
print(json.dumps(result,sort_keys=True,separators=(',',':')))
