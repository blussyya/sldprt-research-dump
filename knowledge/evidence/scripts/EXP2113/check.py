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
assert len(out)==6 and sum(r['priorCount']for r in out)==20
assert sum(len(r['matches'])for r in out)==12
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
        for f in m['fins']:
            x=f.pop('xyz');X=V(x) if x else None
            assert X is not None
            f['ownPlane']=plane(O,N,X)
            f['actualLimitMatches']=[i for i,l in enumerate(L) if l and V(l['xyz'])==X]
            if cells is not None:
                results=[]
                for Q in cells:
                    pol=[power(u) for u in zip(*(cross(sub(q[:3],sc(X,q[3])),A) for q in Q))]
                    g=[]
                    for v in pol:g=gcd(g,v)
                    results.append(counts(g))
                assert all(x['right']==y['left'] for x,y in zip(results,results[1:]))
                f['sweptProjectionRoots']=None if any(z['all'] for z in results) else int(results[0]['left'])+sum(z['inside']+int(z['right']) for z in results)
            elif m['profile']=='CIRCLE':
                c,n,u=V(B['C']),V(B['n']),V(B['X']);rr,=V(B['r']);v=dot(n,A)
                f['literalProfileCircleFrame']=dot(n,n)==dot(u,u)==1 and not dot(n,u)
                if v and f['literalProfileCircleFrame']:
                    j=add(X,sc(A,dot(sub(c,X),n)/v));z=sub(j,c);assert not dot(z,n)
                    f['uniqueSectionPlanePointOnCircle']=dot(z,z)==rr*rr
assert sum(bool(m['attached'])for r in out for m in r['matches'])==7
direct=[m for r in out for m in r['matches'] if m['attached']]
bound=[m for m in direct if m['actualPeerSurfacesMatch']]
assert len(bound)==5 and all(m['knownMember'] for m in direct)
assert all(any(v['ownPlane']['sign'] for v in m['fins']) for m in bound)
spline=[m for m in bound if m['profile']=='B_CURVE']
assert len(spline)==4 and all(m['profileSplineCells']==1 and
     all(v['sweptProjectionRoots']==0 for v in m['fins']) and
     all(q['plane']['sign']==0 for q in m['limits']) for m in spline)
print(json.dumps(out,separators=(',',':')))
