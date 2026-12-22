from pathlib import Path
from collections import Counter
from math import factorial
import json,sys

S=Path(sys.argv[1])
p=S/'EXP2192/check.py'
t=p.read_text();exec(compile(t[:t.index('exec(compile(Path(__file__)')],str(p),'exec'),globals())
p=S/'EXP1844/check.py'
t=p.read_text();exec(compile(t[t.index('def add(A,B)'):t.index('def norm_bands(d)')],str(p),'exec'),globals())
NULL=bytes.fromhex('c2bc928f996e0000')

def uv_curve(s):
    k=s['nKnots'];raw=bits(s['knots']); M=s['mult']
    assert len(raw)==len(M)==k+2 and raw[k:]==[NULL,NULL] and M[k:]==[0,0]
    assert not s['periodic']
    q=s['knots'][0]; raw=raw[:k]
    t=dict(s,knots=[q,q+8*k,b''.join(raw).hex()],mult=M[:k])
    return curve(t)

def direct_uv(l,s,x):
    d,n,K,_,_=l
    j,_=boor(l,x); j+=d
    dim=s['dim']; vals=F(s['c'])
    pts=[list(vals[i*dim:i*dim+dim])+([] if s['rational'] else [Q(1)]) for i in range(j-d,j+1)]
    for r in range(1,d+1):
        for a in range(d,r-1,-1):
            h=j-d+a
            q=(x-K[h])/(K[h+d+1-r]-K[h])
            pts[a]=[(1-q)*u+q*v for u,v in zip(pts[a-1],pts[a])]
    assert pts[-1][-1]>0
    return tuple(q/pts[-1][-1] for q in pts[-1][:-1])

def exact_cyl_endpoint(u,v,O,A,X,Y,R,P):
    if u==0:
        q=tuple(o+a*v+x*R for o,a,x in zip(O,A,X))
        return 'exact' if q==P else 'strictMiss'
    if abs(u)>16:return 'longitude outside certified Taylor interval'
    xyz=point_boxes(u,v,O,A,X,Y,R)
    return 'strictMiss' if box_dist2(xyz,P)[0]>0 else 'notExcludedByEnclosure'

def evaluate(raw):
    s=raw['uv']
    L,V=uv_curve(s)
    t=[F(v)[0] for v in raw['par']]
    if any(x is None for x in t) or not(L[3][0]<=min(t)<max(t)<=L[3][1]):
        return dict(status='stored interval outside canonical knot domain')
    d,n,K,_,_=L
    if any(K.count(k)>d for k in set(K) if min(t)<k<max(t)):
        return dict(status='occupied interior knot continuity refused')
    W=[V(v) for v in t]
    assert all(x is not None and x==direct_uv(L,s,v) for x,v in zip(W,t))
    A=list(map(F,raw['trim']));B=list(map(F,raw['fin']))
    R=dict(degree=d,rational=s['rational'],parameterDirection=cmp(t[1],t[0]),insideCanonical=True,
           pieces=1+len({k for k in K if min(t)<k<max(t)}))
    if 'plane'in raw:
        O,N,X=map(F,raw['plane'])
        pq=inner(N,X)
        Y=cross(N,X)
        R['rawPerpendicular']=pq==0
        R['exactOrthonormal']=inner(N,N)==inner(X,X)==1 and pq==0
        if not R['rawPerpendicular'] or not inner(N,N) or not inner(X,X):
            return R|dict(status='literal plane frame refused')
        def plane(u,v):return tuple(o+u*x+v*y for o,x,y in zip(O,X,Y))
        P=[plane(*x) for x in W]
        def scaled(K):
            ans=[]
            for (u,v),q in zip(W,K):
                if inner(N,tuple(y-x for x,y in zip(O,q)))!=0:
                    ans.append('strictly off literal plane')
                    continue
                lo,hi=normalized_gap(u,v,O,X,Y,q)
                ans.append('exact' if hi==0 else 'strictMiss' if lo>0 else 'notExcludedByEnclosure')
            return ans
        return R|dict(status='literal and separate scaled planar endpoint comparison',
              trimExact=[x==y for x,y in zip(P,A)],finExact=[x==y for x,y in zip(P,B)],
              unitScaledTrim=scaled(A),unitScaledFIN=scaled(B),
              reversedTrimExact=[x==y for x,y in zip(P,A[::-1])],
              swappedUVExact=[plane(v,u)==q for (u,v),q in zip(W,A)])
    if 'cylinder'in raw:
        O,N,X,T=map(F,raw['cylinder']);R0,=T
        Y=cross(N,X)
        R['rawPerpendicular']=inner(N,X)==0
        R['exactOrthonormal']=inner(N,N)==inner(X,X)==inner(Y,Y)==1 and R['rawPerpendicular']
        if not R['exactOrthonormal'] or R0<=0:return R|dict(status='literal cylinder frame or radius refused')
        def check(T,flip=False,swap=False):
            a=[(v,u) for u,v in W] if swap else W
            return [exact_cyl_endpoint(-u if flip else u,v,O,N,X,Y,R0,q) for (u,v),q in zip(a,T)]
        return R|dict(status='cylinder endpoint exact or bounded comparison',
                zeroLongitude=[u==0 for u,v in W],trim=check(A),fin=check(B),
                reversed=check(A[::-1]),oppositeLongitude=check(A,flip=True),swapped=check(A,swap=True))
    return R|dict(status='offset support not evaluated')

rows=json.load(sys.stdin)
C=Counter()
for r in rows:
    C['support '+str(r['supportType'])]+=1
    C['wrapperCount']+=len(r['uses'])
    C['noTypedWrapper']+=not r['uses']
    for x in r['uses']:
        C[x.get('reason',x.get('caseStatus'))]+=1
        if 'input'in x:
            data=x.pop('input')
            C['member '+str(x['member'])]+=1
            if x['member']==1 and r['supportType'] in ('PLANE','CYLINDER'):
                x['endpoint']=evaluate(data)
                C[x['endpoint']['status']]+=1
print(json.dumps(dict(counts=C,rows=rows),sort_keys=True,separators=(',',':')))
