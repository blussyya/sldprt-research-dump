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

def bin2(q):
    k=q.numerator.bit_length()-q.denominator.bit_length()
    return k-int(q<F(2)**k)
def analyze(K,P,p,l,r,A,B,C,D,normal2):
    # Each UV coordinate is a degree-at-most-p polynomial on this clipped piece.
    knots=[l+(r-l)*F(i,p) for i in range(p+1)]
    uv=[curve(K,P,p,t) for t in knots]
    U0,V0=uv[0]
    constU=all(u==U0 for u,v in uv);constV=all(v==V0 for u,v in uv)
    ident=(A==B==0 and all(C+D*v==0 for u,v in uv)) or (constU and U0==0 and all(C+A+D*v==0 for u,v in uv))
    proof= 'exact constant-angle or zero-harmonic identity' if ident else (
          'nonconstant polynomial angle with nonzero harmonic' if not constU and (A or B) else
          'nonconstant axial polynomial with constant harmonic' if (constU or A==B==0) and D and not constV else None)
    if ident:return dict(a=str(l),b=str(r),constantU=constU,constantV=constV,status=proof)
    candidates=[F(1,2),F(1,3),F(2,3),F(1,5),F(4,5),F(1,7),F(6,7)]
    skips=0
    for z in candidates:
        t=l+(r-l)*z;u,v=curve(K,P,p,t)
        if abs(u)>16*(1<<32):
            skips+=1;continue
        co,si=trig(u)
        x=plus((C+D*v,C+D*v),plus(times((A,A),co),times((B,B),si)))
        low,high=x
        if low>0 or high<0:
            d=min(abs(low),abs(high))
            return dict(a=str(l),b=str(r),constantU=constU,constantV=constV,status='strict actual plane counterwitness',
                        analyticNonidentity=proof,probe=str(t),sign=sgn(low),squaredDistanceLowerExponentMetresSquared=bin2(d*d/normal2))
    return dict(a=str(l),b=str(r),constantU=constU,constantV=constV,
                status=proof or 'no strict conclusion',wideAngleSkips=skips)

mixed={(r['h'],r['edge'],r['other']):r for r in json.load(open(sys.argv[3]))['rows'] if 'actualCylinder' in r}
assert len(mixed)==21
prior={(r['h'],e['edge'],t['fin']):(r,t) for r in json.load(open(sys.argv[1])) for e in r['edges'] for t in e['terms'] if (r['h'],e['edge'],t['fin']) in mixed}
out=[];C=Counter()
for r in json.load(sys.stdin):
    for e in r['edges']:
        for t in e['terms']:
            key=(r['h'],e['edge'],t['fin']);z=mixed.pop(key,None)
            if z is None:continue
            a,b=prior.pop(key)
            assert z['expandedDigest']==a['expandedDigest']==r['expandedDigest'] and a['cfg']==r['cfg'] and a['stream']==r['stream']
            D=t.pop('checkInput',None);assert t==b and t['host']==z['actualCylinder']
            row={k:r[k] for k in ('h','cfg','code','expandedDigest','stream')}|{k:t[k] for k in ('fin','other','face','host','trim')}
            row['edge']=e['edge'];out.append(row)
            if t['periodic']:
                row['state']='periodic held out';C[row['state']]+=1;continue
            peer=D['peerPlane'];assert peer and peer['id']==z['host'] and peer['face']==z['face'] and peer['fin']==z['fin']
            row['actualOppositePlane']=peer['id'];row['actualOppositeFace']=peer['face']
            p=t['degree'];P=v(D['controls']);P=list(zip(P[::2],P[1::2],strict=True))
            H=v(D['knots']);M=D['multiplicity'];K=[x for x,m in zip(H,M,strict=True) for _ in range(m)]
            T=[num(k['word']) for k in t['parameters']]
            if any(min(T)<=u<=max(T) and m>=p+1 for u,m in zip(H[1:-1],M[1:-1],strict=True)):
                row['state']='full-multiplicity discontinuity';C[row['state']]+=1;continue
            O,F0,X,R0=map(v,D['rawChart']);R,=R0
            B,N=map(v,peer['chart'])
            if R<=0 or not sq(N) or not sq(F0) or not sq(cross(F0,X)) or not t['actualHostIdentity']:
                row['state']='degenerate chart or actual host mismatch';C[row['state']]+=1;continue
            unit=sq(F0)==sq(X)==1 and not dot(F0,X)
            a,b,c,d=R*dot(N,X),R*dot(N,cross(F0,X)),dot(N,sub(O,B)),dot(N,F0)
            l,h=sorted(T)
            cut=sorted({l,h,*(x for x in H if l<x<h)})
            pieces=[analyze(K,P,p,u,v,a,b,c,d,sq(N)) for u,v in zip(cut,cut[1:])]
            row.update(state='literal unit chart' if unit else 'explicit raw nonunit chart only',
                       coefficientSigns=[sgn(x) for x in (a,b,c,d)],pieces=pieces)
            C[row['state']]+=1
            C.update(q['status'] for q in pieces)
assert not prior and not mixed
print(json.dumps(dict(counts=C,rows=out),sort_keys=True,separators=(',',':')))
