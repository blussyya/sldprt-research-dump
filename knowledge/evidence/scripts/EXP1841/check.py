from fractions import Fraction as Q
from itertools import pairwise
from math import isfinite,isqrt
from struct import unpack
from collections import Counter
from hashlib import sha256
import json,lzma,sys

def bits(w): return unpack('>'+('d'*((w[1]-w[0])//8)),bytes.fromhex(w[2]))
def numbers(w):
    if w is None:return None
    v=bits(w)
    assert all(isfinite(x) and x!=-3.14158e13 for x in v)
    return tuple(map(Q,v))
def cross(a,b):
    return tuple(a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def sg(v):return (v>0)-(v<0)
def exponent(x):
    assert x>0
    a=x.numerator.bit_length()-x.denominator.bit_length()
    a-=x<Q(2)**a
    assert Q(2)**a<=x<Q(2)**(a+1)
    return a
def sqrt_box(q):
    scale=2**192
    k=isqrt(q.numerator*scale**2//q.denominator)
    lo,hi=Q(k,scale),Q(k+1,scale)
    return (lo,lo) if lo*lo==q else (lo,hi)
def distance(q,r):
    d=abs(q-r*r)
    if not d:return 0,0
    a,b=sqrt_box(q)
    return d/(r+b),d/(r+a)
def tolerance(d,v):
    if v is None or v['kind']!='positive':return None
    x=Q(unpack('>d',bytes.fromhex(v['bits']))[0])
    return 'below' if d[1]<x else 'above' if d[0]>x else 'equal-or-unresolved'
def zero_generator(w,exact,O,A,X,r,xyz,fin):
    if w is None:return 'no typed UV basis'
    p,dim,n,nk=w['shape']
    if w['flags']!=[False,False] or p!=1 or dim!=2:return 'not nonperiodic polynomial degree-one UV'
    K=numbers(w['knots']); m=w['mult'];raw=numbers(w['controls'])
    if len(K)!=len(m) or len(K)!=nk or len(raw)!=2*n or len(K)<2 or not all(a<b for a,b in pairwise(K)) or m[0]!=2 or m[-1]!=2 or any(t!=1 for t in m[1:-1]):
        return 'unproved UV knot domain'
    U=raw[::2]; V=raw[1::2]
    if not all(u==0 for u in U):return 'not identically zero longitude'
    if not exact:return 'zero longitude but frame refused'
    k=[v for v,m in zip(K,m) for _ in range(m)]
    assert len(k)==n+2
    ts=[numbers(v)[0] for v in w['params']]
    if not k[1]<=min(ts)<max(ts)<=k[n]:return 'trim outside literal UV domain'
    def point(t):
        j=next(i for i in range(1,n) if k[i]<=t<=k[i+1] and k[i]<k[i+1])
        a=(t-k[j])/(k[j+1]-k[j]);v=(1-a)*V[j-1]+a*V[j]
        return tuple(o+r*x+v*y for o,x,y in zip(O,X,A))
    P=list(map(point,ts))
    return {'ownStoredTrim':[a==b for a,b in zip(P,xyz)],'orderedFIN':[a==b if b is not None else None for a,b in zip(P,fin)],
            'reverseFIN':[a==b if b is not None else None for a,b in zip(P,fin[::-1])]}
base=json.load(lzma.open(sys.argv[1])); a=json.load(sys.stdin)
D=json.load(open(sys.argv[2])); expected={(h,w['edge']['id']):w for h,c,d,w in D['records']}
C=Counter();result=[]
for f,b in zip(a,base,strict=True):
    h=f['h'];code=f['code'];digest=f['expandedDigest']
    for e,body,_,trims in f['edges']:
        for t in trims:
            x=t.pop()
            if x is None:
                assert t[6]!='CYLINDER';continue
            assert t[6]=='CYLINDER'
            prior=expected[h,e]
            assert x['edge']==prior['edge']
            vertices={v['fin']:v['precision'] for v in prior['vertices']}
            assert [vertices[t[1]],vertices[t[0]]]==x['vertices']
            O,A,X,R=[numbers(z) for z in x['host']]
            r,=R
            Y=cross(A,X); aa,xx,yy,ax=dot(A,A),dot(X,X),dot(Y,Y),dot(A,X)
            assert aa>0 and xx>0 and yy>0 and r>0
            exact=aa==xx==1 and ax==0
            xyz=[numbers(z) for z in x['xyz']]; fin=[numbers(z) for z in x['fin']]
            C[(code,'exact-frame' if exact else 'raw-affine-only')]+=1
            out=[]
            for j,P in enumerate(xyz+fin):
                if P is None:out.append(None);continue
                D=sub(P,O)
                # Dual coordinates in the literal [X,A×X,A] frame.
                alpha=dot(D,cross(Y,A))/yy
                beta=dot(D,Y)/yy
                gamma=dot(D,cross(X,Y))/yy
                assert D==tuple(alpha*x+beta*y+gamma*a for x,y,a in zip(X,Y,A))
                q=alpha**2+beta**2
                if exact:assert q==dot(D,D)-dot(D,A)**2
                d=distance(q,r)
                bnd=None if d==(0,0) else [exponent(d[0]),exponent(d[1])+1]
                out.append({'sign':sg(q-r*r),'magnitudeExponentBounds':bnd,'zeroAxisCoordinate':gamma==0,
                    'edgeToleranceComparison':tolerance(d,x['edge']) if exact else None,
                    'vertexToleranceComparison':tolerance(d,x['vertices'][j-2]) if exact and j>=2 else None})
            case=zero_generator(x['uv'],exact,O,A,X,r,xyz,fin)
            result.append([h,code,digest,e,t[0],t[2],t[5],exact,[sg(aa-1),sg(xx-1),sg(ax)],out,case])
    assert f==b
assert len(result)==19
print(json.dumps({'byCode':[[*k,n] for k,n in sorted(C.items())],
                  'rows':result,'priorSourceSHA256':sha256(json.dumps(a,separators=(',',':'),sort_keys=True).encode()).hexdigest()},
                 separators=(',',':')))
