from fractions import Fraction as Q
from hashlib import sha256
from math import isqrt
from pathlib import Path
import json
import struct
import sys

S = Path(sys.argv[1])
p = S/'EXP1745/check.py'
s = p.read_text()
g = {}
exec(compile(s[:s.index('def evaluate(')], str(p), 'exec'), g)
readbits, num, boor, cox = (g[k] for k in ('bits','num','boor_coeff','independent_basis'))

def words(x): return tuple(map(num,readbits(x)))
def dot(a,b): return sum(u*v for u,v in zip(a,b))
def sub(a,b): return tuple(u-v for u,v in zip(a,b))
def cross(a,b): return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))
def dist(a,b): return dot(sub(a,b),sub(a,b))
def sgn(x): return (x>0)-(x<0)
def predicate(d,t): return sgn(d-t*t)
def value(k):
    assert k[0]=='positive'
    return Q(struct.unpack('>d',bytes.fromhex(k[2]))[0])

def sqrtbin(q,precision=180):
    assert q>0
    D=2**precision
    a=isqrt((q.numerator*D*D)//q.denominator)
    lo,hi=Q(a,D),Q(a+1,D)
    assert lo>0 and lo*lo<=q<hi*hi
    return lo,hi

def minmax(a,b):return (a,b) if a<=b else (b,a)
def plus(a,b):return a[0]+b[0],a[1]+b[1]

def scaled(v,q):
    lo,hi=sqrtbin(q)
    return minmax(v/lo,v/hi)

def sqi(a):
    l,h=a
    m=max(l*l,h*h)
    return (Q(0) if l<=0<=h else min(l*l,h*h),m)

def signed_interval(j):
    return -1 if j[1]<0 else 1 if j[0]>0 else 0

def floorbin(q):
    assert q>0
    n=(q.numerator.bit_length()-q.denominator.bit_length())//2
    while q<Q(2)**(2*n):n-=1
    while q>=Q(2)**(2*(n+1)):n+=1
    return n

def rangebin(a,b):
    assert 0<a<=b
    return [floorbin(a),floorbin(b)]

def normalized_ds(O,X,Y,u,v,P):
    return tuple(sum(t) for t in zip(*[sqi(plus((o-p,o-p),plus(scaled(u*x,dot(X,X)),scaled(v*y,dot(Y,Y))))) for o,x,y,p in zip(O,X,Y,P)]))

results=[]
for r in json.load(sys.stdin):
    for side in r['sides']:
        y=side.get('input')
        if not y: continue
        periodic,rational=y['flags'];d,dim,n,k=y['n']
        assert periodic and dim==2+int(rational) and 1<=d<n
        C=words(y['C']); Z=words(y['K']); M=y['M']
        assert len(C)==dim*n and len(Z)==k==len(M) and all(a<b for a,b in zip(Z,Z[1:]))
        assert all(1<=m<=d+1 for m in M)
        U=tuple(z for z,m in zip(Z,M) for _ in range(m))
        assert len(U)==n+d+1
        K=[C[i:i+dim] if rational else C[i:i+dim]+(Q(1),) for i in range(0,len(C),dim)]
        assert all(c[2]>0 for c in K)
        a,b=[words(t)[0] for t in y['p']]
        assert U[d]<=a<b<=U[n] and all(m<=d for z,m in zip(Z,M) if a<z<b)
        V=[words(t) for t in y['fin']];T=[words(t) for t in y['xyz']]
        O,A,X=map(words,y['plane']);Y=cross(A,X)
        assert dot(A,A)>0 and dot(X,X)>0 and dot(Y,Y)>0
        normal=dot(A,X)
        J=tuple(x-normal*u/dot(A,A) for x,u in zip(X,A))
        assert dot(A,J)==0 and dot(A,Y)==0 and dot(J,Y)==0
        domain=(d,n,U,(U[d],U[n]),(U[d],U[n]))
        def one(t):
            F=boor(domain,t);G=cox(domain,t);assert F==G
            j,w=F
            P=tuple(sum(c*v[i] for v,c in zip(K[j:j+len(w)],w)) for i in range(3))
            assert P[2]>0
            return P[0]/P[2],P[1]/P[2]
        ends=[one(t) for t in (a,b)]
        edge=value(r['edgeWord']); vertex=[value(v) for v in side['vertexWords']]
        H={}
        for name,W in [('rawAffine',X),('orthogonalAffine',J)]:
            out=[tuple(o+u*x+v*y for o,x,y in zip(O,W,Y)) for u,v in ends]
            H[name]={'sameTrimXYZ':[p==q for p,q in zip(out,T)],'sameVertex':[p==q for p,q in zip(out,V)],
                'sameReversedVertex':[p==q for p,q in zip(out,V[::-1])],
                'vertexLimit':[predicate(dist(p,q),t) for p,q,t in zip(out,V,vertex)],
                'edgeLimit':[predicate(dist(p,q),edge) for p,q in zip(out,V)],
                'ownPlane':[sgn(dot(sub(p,O),A)) for p in out],
                'vertexDistanceBinsMetres':[floorbin(dist(p,q)) for p,q in zip(out,V)],
                'reversedVertexLimit':[predicate(dist(p,q),t) for p,q,t in zip(out,V[::-1],vertex[::-1])]}
        for name,W in [('normalizedGeometric',J)]:
            iv=[normalized_ds(O,W,Y,u,v,q) for (u,v),q in zip(ends,V)]
            jt=[normalized_ds(O,W,Y,u,v,q) for (u,v),q in zip(ends,T)]
            iw=[normalized_ds(O,W,Y,u,v,q) for (u,v),q in zip(ends,V[::-1])]
            H[name]={'vertexLimit':[signed_interval((l-t*t,h-t*t)) for (l,h),t in zip(iv,vertex)],
                'edgeLimit':[signed_interval((l-edge*edge,h-edge*edge)) for l,h in iv],
                'squaredDistanceToTrimProvesNonzero':[l>0 for l,h in jt],
                'vertexDistanceBinsMetres':[rangebin(l,h) for l,h in iv],
                'reversedVertexLimit':[signed_interval((l-t*t,h-t*t)) for (l,h),t in zip(iw,vertex[::-1])]}
        results.append({'edge':r['edge'],'fin':side['fin'],'face':side['face'],'plane':side['surface'],
            'frame':r['frame'],'degree':d,'rational':rational,'controlCount':n,
            'knotsInTrim':sum(a<t<b for t in Z),'rawXInOwnPlane':normal==0,
            'results':H,'rawSlotsSHA256':sha256(json.dumps(y,sort_keys=True,separators=(',',':')).encode()).hexdigest()})
assert len(results)==2
print(json.dumps(dict(results=results),sort_keys=True,separators=(',',':')))
