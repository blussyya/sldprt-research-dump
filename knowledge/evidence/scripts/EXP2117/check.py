import json,sys
from pathlib import Path
from struct import unpack
p=Path(sys.argv[1])
s=(p/'EXP1552/check.py').read_text();exec(s[:s.index('def examine')])
s=(p/'EXP1982/check.py').read_text();exec(s[s.index('def noempty'):s.index('def audit')])
null=bytes.fromhex('c2bc928f996e0000')
def V(h):
    b=bytes.fromhex(h)
    w=[b[i:i+8] for i in range(0,len(b),8)]
    if null in w:return None
    return list(map(F,unpack('>'+'d'*len(w),b)))
def sg(x):return (x>0)-(x<0)
def ordinal(v):
    n,d=v.numerator,v.denominator
    k=n.bit_length()-d.bit_length()
    return k-(v<F(2)**k)
def plane(P,N,X):
    x=dot(sub(X,P),N)
    if not x:return {'sign':0,'distanceMetresPower':None}
    k=ordinal(x*x/dot(N,N))//2
    return dict(sign=sg(x),distanceMetresPower=[k,k+1])
out=json.load(sys.stdin)
assert len(out)==2 and sum(r['priorCount']for r in out)==5
assert sum(len(r['matches'])for r in out)==5
for r in out:
    for m in r['matches']:
        sup=m.pop('rawSupport');L=m.pop('rawLimits')
        B=m.pop('rawProfile',None)
        if not m['attached']:continue
        O,N,A=V(sup['p']),V(sup['n']),V(sup['axis'])
        assert O is not None and N is not None and A is not None and dot(N,N)>0 and dot(A,A)>0
        m['unitSweep']=dot(A,A)==1
        m['planeCrossesSweep']=bool(dot(A,N))
        m['actualPeerSurfacesMatch']={x['surface']for x in m['fins']}=={m['plane'],m['sweep']}
        m['limits']=[dict(type=l['type'],id=l['id'],plane=plane(O,N,V(l['xyz']))) if l and V(l['xyz']) is not None else None for l in L]
        cells=None
        if m['profile']=='B_CURVE' and not B['periodic']:
            K0=V(B['knots']);M=B['mult'];n=B['count'];k=B['kCount'];d=B['degree'];dim=B['dim'];v=V(B['controls'])
            if K0 is not None and v is not None and len(K0)==len(M) and k<=len(K0) and dim==(4 if B['rational'] else 3):
                assert all(not x for x in K0[k:]) and all(not x for x in M[k:]) and len(v)==n*dim
                K=[x for x,y in zip(K0[:k],M[:k]) for _ in range(y)]
                C=[v[i:i+dim]+([] if dim==4 else [F(1)])for i in range(0,len(v),dim)]
                if len(K)==n+d+1 and K==sorted(K) and all(x[3]>0 for x in C):
                    cells=[bezier(K[i],K[i+1],i,d,K,C)for i in range(d,n)if K[i]<K[i+1]]
            m['profileSplineCells']=None if cells is None else len(cells)
        def comparable(X):
            if X is None:return None
            if cells is not None:
                results=[]
                for Q in cells:
                    pol=[power(u) for u in zip(*(cross(sub(q[:3],sc(X,q[3])),A) for q in Q))]
                    g=[]
                    for v in pol:g=gcd(g,v)
                    results.append(counts(g))
                assert all(x['right']==y['left'] for x,y in zip(results,results[1:]))
                n=None if any(z['all'] for z in results) else int(results[0]['left'])+sum(z['inside']+int(z['right']) for z in results)
                return {'sweptProjectionRoots':n}
            if m['profile']=='CIRCLE':
                c,n,u=V(B['C']),V(B['n']),V(B['X']);rr,=V(B['r']);v=dot(n,A)
                frame=dot(n,n)==dot(u,u)==1 and not dot(n,u)
                if v and frame:
                    j=add(X,sc(A,dot(sub(c,X),n)/v));z=sub(j,c);assert not dot(z,n)
                    val=dot(z,z)-rr*rr
                    return {'literalProfileCircleFrame':frame,'uniqueSectionPlanePointOnCircle':not val,
                            'squaredRadialResidualSign':sg(val),
                            'squaredRadialResidualMetres2Power':None if not val else [ordinal(abs(val)),ordinal(abs(val))+1]}
                return {'literalProfileCircleFrame':frame,'unprovedUniqueCircleSectionCrossing':True}
            return None
        wp=[V(q) for q in m['wrap'].pop('rawPoints')]
        u,v=[V(q)for q in m['wrap'].pop('rawParameters')]
        m['wrap']['bothParametersFinite']=u is not None and v is not None
        m['wrap']['parameterOrder']=sg(v[0]-u[0]) if u is not None and v is not None else None
        m['wrap']['savedPointPlane']=[None if x is None else plane(O,N,x) for x in wp]
        m['wrap']['savedPointEqualsLIMIT']=[[i for i,z in enumerate(L)if z and V(z['xyz'])==x] if x is not None else [] for x in wp]
        m['wrap']['savedPointSweepTests']=[comparable(x) for x in wp]
        for i,q in enumerate(m['limits']):
            if q is not None:q['sweepTest']=comparable(V(L[i]['xyz']))
        for j,f in enumerate(m['fins']):
            x=f.pop('xyz');X=V(x) if x else None
            assert X is not None
            f['ownPlane']=plane(O,N,X)
            f['matchesOwnWrapperPoint']=X==wp[j]
            f['matchesReversedWrapperPoint']=X==wp[1-j]
            f['actualLimitMatches']=[i for i,l in enumerate(L) if l and V(l['xyz'])==X]
            f.update(comparable(X) or {})
assert len([m for r in out for m in r['matches']])==5
assert all(m['wrap']['bothParametersFinite'] and m['wrap']['parameterOrder']==1 and
           all(f.get('sweptProjectionRoots')==0 or f.get('uniqueSectionPlanePointOnCircle') is False for f in m['fins'])
           for r in out for m in r['matches'])
print(json.dumps(out,separators=(',',':')))
