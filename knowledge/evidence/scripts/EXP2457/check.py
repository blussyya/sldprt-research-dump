from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from math import isqrt
import json,struct,sys

def num(h):
    x=struct.unpack('>d',bytes.fromhex(h))[0]
    return F(x)
def v(h):return tuple(map(num,h))
def sub(a,b):return tuple(x-y for x,y in zip(a,b,strict=True))
def sq(a):return sum(x*x for x in a)
def cross(a,b):return tuple(a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3))
def sgn(a):return (a>0)-(a<0)
def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))
def curve(K,P,p,t):
    n=len(P)
    k=n-1 if t==K[n] else next(i for i in range(p,n) if K[i]<=t<K[i+1])
    assert K[k]<K[k+1]
    V=[P[i] for i in range(k-p,k+1)]
    for r in range(1,p+1):
        for j in range(p,r-1,-1):
            i=k-p+j
            d=K[i+p-r+1]-K[i]
            assert d>0
            a=(t-K[i])/d
            V[j]=tuple((1-a)*x+a*y for x,y in zip(V[j-1],V[j],strict=True))
    @lru_cache(None)
    def B(i,d):
        if d==0:return F(i==k)
        u=K[i+d]-K[i];v=K[i+d+1]-K[i+1]
        return ((t-K[i])/u*B(i,d-1) if u else 0)+((K[i+d+1]-t)/v*B(i+1,d-1) if v else 0)
    W=[B(i,p) for i in range(n)]
    assert sum(W)==1 and all(w>=0 for w in W)
    q=tuple(sum(w*c[j] for w,c in zip(W,P,strict=True)) for j in (0,1))
    assert q==V[-1]
    return q
def bounds(q):
    M=10**24
    k=isqrt(q.numerator*M*M//q.denominator)
    return [k,k if F(k,M)**2==q else k+1]
def fin(P,Q):
    out=dict(vertex=Q['vertex'],point=Q.get('point'),word=Q.get('word'))
    if not Q.get('xyz'):return out|dict(state='missing actual FIN POINT')
    d=sq(sub(P,v(Q['xyz'])));w=Q.get('word')
    out.update(literalEqual=not d,distanceIn1eMinus24Metres=bounds(d))
    if w is None:out['wordKind']='omitted'
    elif w=='c2bc928f996e0000':out['wordKind']='literal null'
    elif num(w)<=0:out['wordKind']='nonpositive'
    else:out.update(wordKind='positive',distanceVsOwnPositiveVertexWord=sgn(d-num(w)**2))
    return out

prior={(r['h'],e['edge'],t['fin']):(r,t) for r in json.load(open(sys.argv[1])) for e in r['edges'] for t in e['terms'] if t['hostType']=='PLANE'}
assert len(prior)==298
out=[];C=Counter()
for r in json.load(sys.stdin):
    for e in r['edges']:
        for t in e['terms']:
            a,b=prior.pop((r['h'],e['edge'],t['fin']))
            assert a['expandedDigest']==r['expandedDigest'] and a['cfg']==r['cfg'] and a['stream']==r['stream']
            D=t.pop('checkInput',None);assert t==b
            row={k:r[k] for k in ('h','group','cfg','code','expandedDigest','stream')}|{k:t[k] for k in ('fin','other','face','host','actualHostIdentity','trim','parameters','position')}
            row['edge']=e['edge'];out.append(row)
            if t['periodic']:
                row['state']='periodic held out';C[row['state']]+=1;continue
            p=t['degree'];P=v(D['controls']);P=list(zip(P[::2],P[1::2],strict=True))
            R=v(D['knots']);M=D['multiplicity'];K=[x for x,m in zip(R,M,strict=True) for _ in range(m)]
            T=[num(k['word']) for k in t['parameters']]
            if any(min(T)<=u<=max(T) and m>=p+1 for u,m in zip(R[1:-1],M[1:-1],strict=True)):
                row['state']='full-multiplicity discontinuity in literal interval';C[row['state']]+=1;continue
            Q=[curve(K,P,p,q) for q in T]
            O,N,X=map(v,D['rawChart']);Y=cross(N,X)
            assert sq(N)>0 and sq(Y)>0
            V=[tuple(a+u*x+w*y for a,x,y in zip(O,X,Y,strict=True)) for u,w in Q]
            row.update(state='dual exact endpoint evaluation',rawOwnPlaneSigns=[sgn(dot(sub(p,O),N)) for p in V],unitChart=sq(N)==sq(X)==1 and dot(N,X)==0,
                savedTrimXYZ=[dict(literalEqual=p==v(q),distanceIn1eMinus24Metres=bounds(sq(sub(p,v(q))))) for p,q in zip(V,D['savedTrim'],strict=True)],
                direct=[fin(p,q) for p,q in zip(V,D['finPoints'],strict=True)],
                reverse=[fin(p,q) for p,q in zip(V,D['finPoints'][::-1],strict=True)])
            C[row['state']]+=1

assert not prior
print(json.dumps(dict(counts=C,rows=out),sort_keys=True,separators=(',',':')))
