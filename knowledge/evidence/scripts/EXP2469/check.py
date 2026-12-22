from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from math import isqrt,comb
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
def bernstein(p,values):
    A=[]
    for i,y in enumerate(values):
        t=F(i,p)
        A.append([F(comb(p,j))*t**j*(1-t)**(p-j) for j in range(p+1)]+[y])
    for j in range(p+1):
        k=next(i for i in range(j,p+1) if A[i][j])
        A[k],A[j]=A[j],A[k]
        u=A[j][j];A[j]=[x/u for x in A[j]]
        for i in range(p+1):
            if i==j:continue
            q=A[i][j];A[i]=[x-q*y for x,y in zip(A[i],A[j],strict=True)]
    return [r[-1] for r in A]

def scalar_span(K,P,p,a,b,nx,nn):
    V=[curve(K,P,p,a+(b-a)*F(i,p))[0]*nx for i in range(p+1)]
    W=bernstein(p,V)
    # One independent interior rational checkpoint beyond the interpolation samples.
    t=F(1,2*p+1);q=a+(b-a)*t
    w=sum(c*comb(p,j)*t**j*(1-t)**(p-j) for j,c in enumerate(W))
    assert w==curve(K,P,p,q)[0]*nx
    h=max(abs(c) for c in W)
    if all(x==0 for x in W):
        return dict(a=str(a),b=str(b),state='identically on own plane',nonzeroWitness=None,signHull=[0,0])
    for j in range(1,p+2):
        t=F(j,p+2);q=a+(b-a)*t
        w=sum(c*comb(p,i)*t**i*(1-t)**(p-i) for i,c in enumerate(W))
        if w:
            assert w==curve(K,P,p,q)[0]*nx
            return dict(a=str(a),b=str(b),state='nonzero strict interior witness',nonzeroWitness=str(q),witnessSign=sgn(w),
                witnessDistanceIn1eMinus24Metres=bounds(w*w/nn),controlHullDistanceUpperIn1eMinus24Metres=bounds(h*h/nn)[1],
                signHull=[sgn(min(W)),sgn(max(W))])
    raise AssertionError('nonzero degree-p polynomial failed p+1 interior probes')

endpoint={(r['h'],r['edge'],r['fin']):r for r in json.load(open(sys.argv[2]))['rows']}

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
                assert endpoint.pop((r['h'],e['edge'],t['fin']))['state']=='periodic held out'
                row['state']='periodic held out';C[row['state']]+=1;continue
            p=t['degree'];P=v(D['controls']);P=list(zip(P[::2],P[1::2],strict=True))
            R=v(D['knots']);M=D['multiplicity'];K=[x for x,m in zip(R,M,strict=True) for _ in range(m)]
            T=[num(k['word']) for k in t['parameters']]
            if any(min(T)<=u<=max(T) and m>=p+1 for u,m in zip(R[1:-1],M[1:-1],strict=True)):
                row['state']='full-multiplicity discontinuity in literal interval';C[row['state']]+=1;continue
            e0=endpoint.pop((r['h'],e['edge'],t['fin']))
            assert e0['expandedDigest']==r['expandedDigest'] and e0['host']==t['host'] and e0['parameters']==t['parameters']
            O,N,X=map(v,D['rawChart']);Y=cross(N,X);nn=sq(N);nx=dot(N,X)
            assert nn>0 and sq(Y)>0 and dot(N,Y)==0
            h0,h1=sorted(T)
            split=sorted({h0,h1,*(q for q in R if h0<q<h1)})
            rows=[scalar_span(K,P,p,a,b,nx,nn) for a,b in zip(split,split[1:])]
            eps=[sgn(curve(K,P,p,t)[0]*nx) for t in T]
            assert eps==e0['rawOwnPlaneSigns']
            off=sum(x['state']!='identically on own plane' for x in rows)
            row.update(state='whole raw chart trace on own plane' if not off else 'off-plane interior',
                       rawOwnPlaneSigns=eps,storedNormalDotReferenceSign=sgn(nx),spans=rows)
            C['occupied pieces']+=len(rows);C['off-plane pieces']+=off
            C['both endpoints exact, interior off']+=bool(off and eps==[0,0])
            C[row['state']]+=1

assert not prior and not endpoint
print(json.dumps(dict(counts=C,rows=out),sort_keys=True,separators=(',',':')))
