from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from math import isqrt,factorial
import json,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[2])/'EXP2389'))
from box import cell,plus,minus,times,square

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
def boxd2(B,P):
    assert len(B)==len(P)==3
    lo=hi=F(0)
    for (a,b),u in zip(B,P,strict=True):
        a-=u;b-=u
        lo+=0 if a<=0<=b else min(a*a,b*b)
        hi+=max(a*a,b*b)
    return lo,hi
def norm_range(q):
    return [bounds(q[0])[0],bounds(q[1])[1]]
def cell_state(B,bits):
    C=list(map(cell,bits))
    if any(b<c or d<a for (a,b),(c,d) in zip(B,C,strict=True)):return 'strict separation'
    if all(c<=a<=b<=d for (a,b),(c,d) in zip(B,C,strict=True)):return 'inside closed stored cells'
    return 'inconclusive overlap'
def compare(B,P):
    d=boxd2(B,v(P))
    return dict(literalExact=d[1]==0,strictLiteralDifference=d[0]>0,distanceIn1eMinus24Metres=norm_range(d),
                closedBinary64CellRelation=cell_state(B,P))
def fin(B,Q):
    out=dict(vertex=Q['vertex'],point=Q.get('point'),word=Q.get('word'))
    if not Q.get('xyz'):return out|dict(state='missing actual FIN POINT')
    d=boxd2(B,v(Q['xyz']));w=Q.get('word')
    out.update(compare(B,Q['xyz']))
    if w is None:out['wordKind']='omitted'
    elif w=='c2bc928f996e0000':out['wordKind']='literal null'
    elif num(w)<=0:out['wordKind']='nonpositive'
    else:out.update(wordKind='positive',distanceVsOwnPositiveVertexWord=-1 if d[1]<num(w)**2 else 1 if d[0]>num(w)**2 else 0)
    return out

@lru_cache(None)
def trig(t):
    # Analytic angle doubling controls series size without choosing a wrap.
    halves=0
    while abs(t)>16:
        t/=2;halves+=1
    assert halves<=32
    u=t*t;s=t;c=F(1);ss=t;cc=F(1)
    for n in range(1,64):
        ss*= -u/((2*n)*(2*n+1))
        cc*= -u/((2*n-1)*(2*n))
        s+=ss;c+=cc
    r=abs(t)**128/factorial(128)
    assert r<F(2)**-192
    C=(c-r,c+r);S=(s-r,s+r)
    if halves:
        B=1<<240
        def dyad(x):
           a,b=x
           return (F((a*B).__floor__(),B),F((b*B).__ceil__(),B))
        C,S=dyad(C),dyad(S)
        for _ in range(halves):
           CS=times(C,S)
           C,S=dyad(minus(square(C),square(S))),dyad(plus(CS,CS))
    return C,S

def world(q,O,A,X,Y,R):
    u,v=q
    C,S=trig(u)
    B=[]
    for o,a,x,y in zip(O,A,X,Y,strict=True):
        c=sorted(t*R*x for t in C);s=sorted(t*R*y for t in S)
        B.append((o+v*a+c[0]+s[0],o+v*a+c[1]+s[1]))
    return B

prior={(r['h'],e['edge'],t['fin']):(r,t) for r in json.load(open(sys.argv[1])) for e in r['edges'] for t in e['terms'] if t['hostType']=='CYLINDER'}
assert len(prior)==420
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
            if not t['actualHostIdentity']:
                row['state']='different saved host identity held out';C[row['state']]+=1;continue
            O,A,X,R0=map(v,D['rawChart']);R,=R0
            unit=[sq(A)==1,sq(X)==1,dot(A,X)==0]
            row['frameGuards']=unit
            if not all(unit) or R<=0:
                row['state']='literal unit frame or radius withheld';C[row['state']]+=1;continue
            Q=[curve(K,P,p,q) for q in T]
            if any(abs(z[0])>16*(1<<32) for z in Q):
                row['state']='angle outside fixed Taylor guard';C[row['state']]+=1;continue
            P3=[world(q,O,A,X,cross(A,X),R) for q in Q]
            row.update(state='dual exact UV endpoint and interval cylinder evaluation',
                usedAnalyticAngleDoubling=any(abs(v[0])>16 for v in Q),
                savedTrimXYZ=[compare(P,b) for P,b in zip(P3,D['savedTrim'],strict=True)],
                direct=[fin(p,q) for p,q in zip(P3,D['finPoints'],strict=True)],
                reverse=[fin(p,q) for p,q in zip(P3,D['finPoints'][::-1],strict=True)])
            C[row['state']]+=1

assert not prior
print(json.dumps(dict(counts=C,rows=out),sort_keys=True,separators=(',',':')))
