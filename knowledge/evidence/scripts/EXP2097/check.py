from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
from math import comb
import json
import struct
import sys

S=Path(sys.argv[1]).resolve()
src=S/'EXP2079/exact.py'
t=src.read_text()
exec(compile(t[:t.index('ref={}')] + t[t.index('ctx={}'):t.index('out=[]')],str(src),'exec'))
prior={(tuple(x['key']),x['curve']):x for x in json.load(open(S/'EXP2084/controls.json'))}
p2090=json.load(open(S/'EXP2090/proof.json'))
past={x['intersection']:x for x in p2090['rows']}

def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))

def bern(B,x):
    n=len(B)-1
    return sum(v*comb(n,j)*x**j*(1-x)**(n-j) for j,v in enumerate(B))

def solve(A,y):
    m=[list(row)+[v]for row,v in zip(A,y,strict=True)]; n=len(y)
    for i in range(n):
        w=next(j for j in range(i,n) if m[j][i])
        m[i],m[w]=m[w],m[i]
        w=m[i][i]
        m[i]=[x/w for x in m[i]]
        for j in range(n):
            if j!=i:
                a=m[j][i]
                m[j]=[x-a*y for x,y in zip(m[j],m[i],strict=True)]
    return [r[-1]for r in m]

def classify(coefficients):
    z=[(x>0)-(x<0)for x in coefficients]
    if not any(z):return 'identically zero'
    if min(z)>=0 or max(z)<=0:
        return 'strictly nonzero interior'
    return 'nonzero polynomial'

def interval_case(P,I,U,d,n,mode,a0,b0):
    G=[]
    for j in range(d,n):
        a,b=max(U[j],a0),min(U[j+1],b0)
        if not a<b:continue
        C=[(v,) for v in P[j-d:j+1]]
        pts=[F(i,d) for i in range(d+1)]
        values=[[F(comb(d,k))*x**k*(1-x)**(d-k) for k in range(d+1)]for x in pts]
        def value(v):
            u=a+v*(b-a)
            p=deboor(U,d,j,u,C)[0]
            g,_=basis(U,d,j,u)
            assert p==sum(k*z[0] for k,z in zip(g,C,strict=True))
            return p
        B=solve(values,[value(x)for x in pts])
        for x in (F(1,7),F(1,2),F(6,7)):
            assert bern(B,x)==value(x)
        state=classify(B)
        atSample=(mode=='extended' and a<=I<=b)
        if atSample:
            w=(I-a)/(b-a)
            assert bern(B,w)==0 and value(w)==0
        G.append([j,a==U[j],b==U[j+1],[(x>0)-(x<0)for x in B],state,atSample])
    return G

raw=json.load(sys.stdin)
out=[]
for f in raw:
    key=tuple(f[k]for k in ('h','stream','frame'))
    for r in f.get('rows',[]):
        a=prior.pop((key,r['curve']),None)
        if a is None:continue
        old=past[r['curve']]
        assert [f[k]for k in ('h','stream','frame','expandedDigest','streamDigest')]==[p2090[k]for k in ('h','stream','frame','expandedDigest','streamDigest')]
        assert old['plane']==r['support'][0][0]==5777 and old['spline']==r['surface']==r['support'][1][0]
        assert old['chart']==r['chart'] and old['data']==r['id']
        assert a['row']==0 and a['nativeFirstLimitEcho'] and a['solvedEndpoint'] and a['at']==r['data'][0]+16
        (U,d,n,I,E),(V,p,m,J,W)=map(axis,r['axes'])
        assert d==3 and p==1 and m==2 and V[0]==V[1]<V[2]==V[3]
        assert U[d]<=I[0]<I[1]<=U[n] and E==(U[d],U[n]) and E[0]<=I[0]<I[1]<=E[1]
        assert not any(q['periodic'] for q in r['axes']) and not r['rat']
        us,vs=words(r['data'])[2:4]
        assert E[0]<=us<=E[1] and U[d]<=us<=U[n] and not I[0]<=us<=I[1]
        assert J==W==(V[p],V[m]) and V[p]<=vs<=V[m]
        slot=0 if vs==V[p]else 1
        assert (vs==V[p]) != (vs==V[m]) and vs==V[p+slot]
        _,C=surface(r)
        O,N=map(words,r['plane'])
        assert any(N)
        pol=[]
        wrong=[]
        D=dot(N,O)
        for k in range(n):
            v=C[2*k+slot]
            w=C[2*k+1-slot]
            pol.append(dot(N,v[:3])-D*v[3])
            wrong.append(dot(N,w[:3])-D*w[3])
        jr=min(n-1,max(d,bisect_right(U,us)-1))
        def direct(c):
            cs=[(v,)for v in c[jr-d:jr+1]]
            return deboor(U,d,jr,us,cs)[0]
        assert direct(pol)==0
        modes={}
        for mode,interval in (('original',I),('extended',E)):
            assert len(interval)==2 and interval[0]<interval[1]
            lo,hi=max(U[d],interval[0]),min(U[n],interval[1])
            modes[mode]=interval_case(pol,us,U,d,n,mode,lo,hi)
        assert any(x[-1]for x in modes['extended'])
        by=[q[0]for q in modes['original']]
        assert all(q[1] and q[2] for z in modes.values() for q in z)
        assert set(by).issubset({q[0]for q in modes['extended']})
        opposite=interval_case(wrong,us,U,d,n,'opposite',*E)
        assert [q[:3]for q in opposite]==[q[:3]for q in modes['extended']]
        assert direct(wrong)!=0

        out.append(dict(key=key,source=f['expandedDigest'],streamHash=f['streamDigest'],curve=r['curve'],
            edge=old['owner'],chart=r['chart'],data=r['id'],spline=r['surface'],plane=5777,coarseStart=a['at'],
            originalUFullKnotRange=I==(U[d],U[n]),extendedUFullKnotRange=E==(U[d],U[n]),vBoundary=slot,
            otherVBoundarySameStartOnPlane=direct(wrong)==0,
            sampledCell=jr,original=modes['original'],extended=modes['extended'],opposite=opposite))
assert not prior and len(out)==7
assert sum(len(r['original'])for r in out)==10 and sum(len(r['extended'])for r in out)==23
assert all(all(not any(x[3])for x in r['extended']) and
           all(x[3]==[-1,-1,-1,-1]for x in r['opposite']) for r in out)
print(json.dumps(out,sort_keys=True,separators=(',',':')))
