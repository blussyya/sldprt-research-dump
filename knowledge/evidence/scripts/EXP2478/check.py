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

def radial_span(K,P,p,a,b,original,C,D,R):
    O,N,X=original;Y=cross(N,X);dd=sq(D);m=2*p
    def eval_res(t):
        u,v=curve(K,P,p,t)
        r=tuple(o+u*x+v*y-c for o,x,y,c in zip(O,X,Y,C,strict=True))
        return sq(r)-dot(r,D)**2/dd-R*R
    V=[eval_res(a+(b-a)*F(i,m)) for i in range(m+1)]
    W=bernstein(m,V)
    def eval_poly(t):return sum(w*comb(m,j)*t**j*(1-t)**(m-j) for j,w in enumerate(W))
    t=F(1,2*m+1);assert eval_poly(t)==eval_res(a+(b-a)*t)
    if not any(W):return dict(a=str(a),b=str(b),state='exact complete carrier identity',rangeSigns=[0,0])
    for j in range(1,m+2):
        t=F(j,m+2);q=a+(b-a)*t;w=eval_poly(t)
        if w:
            assert w==eval_res(q)
            return dict(a=str(a),b=str(b),state='strict nonidentity on open span',witness=str(q),witnessSign=sgn(w),
                        residualSquaredMetresPowerBin=powbin(abs(w)),rangeSigns=[sgn(min(W)),sgn(max(W))])
    raise AssertionError('nonzero degree bound contradicted')

def powbin(x):
    k=x.numerator.bit_length()-x.denominator.bit_length()
    return k-int(x<F(2)**k)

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
            Rknots=v(D['knots']);M=D['multiplicity'];K=[x for x,m in zip(Rknots,M,strict=True) for _ in range(m)]
            T=[num(k['word']) for k in t['parameters']]
            if any(min(T)<=u<=max(T) and m>=p+1 for u,m in zip(Rknots[1:-1],M[1:-1],strict=True)):
                row['state']='full-multiplicity discontinuity in literal interval';C[row['state']]+=1;continue
            e0=endpoint.pop((r['h'],e['edge'],t['fin']))
            assert e0['expandedDigest']==r['expandedDigest'] and e0['host']==t['host'] and e0['parameters']==t['parameters']
            H=D['peerCylinder']
            if H is None:
                C['noncylinder peer not examined']+=1
                out.pop();continue
            O,N,X=map(v,D['rawChart']);Y=cross(N,X)
            Z,A,R0=map(v,H['chart']);R,=R0
            row.update(peerFace=H['face'],peerLoop=H['loop'],actualCylinder=H['id'],body=H['body'],peerTrimHost=H['peerStoredHost'])
            if not sq(N) or not sq(Y) or not sq(A) or R<=0:
                row['state']='degenerate carrier withheld';C[row['state']]+=1;continue
            h0,h1=sorted(T)
            split=sorted({h0,h1,*(q for q in Rknots if h0<q<h1)})
            rows=[radial_span(K,P,p,a,b,(O,N,X),Z,A,R) for a,b in zip(split,split[1:])]
            rejects=sum(x['state']!='exact complete carrier identity' for x in rows)
            row.update(state='all occupied spans on actual peer cylinder' if not rejects else 'actual peer cylinder nonidentity',
                       storedNormalDotReferenceSign=sgn(dot(N,X)),exactUnitCylinderAxis=sq(A)==1,spans=rows)
            C['occupied pieces']+=len(rows);C['nonidentity pieces']+=rejects
            C[row['state']]+=1

assert not prior and not endpoint
print(json.dumps(dict(counts=C,rows=out),sort_keys=True,separators=(',',':')))
