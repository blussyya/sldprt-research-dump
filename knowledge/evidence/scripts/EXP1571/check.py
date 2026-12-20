from fractions import Fraction as F
from functools import lru_cache
from math import comb,gcd as igcd,lcm
import json,sys,struct,collections
from collections import Counter
E={3007,3002,2992,2987,3279,2650,2645,2615,2610,2470,2465}
def f(h):return F(struct.unpack('<d',bytes.fromhex(h))[0])
def V(x):return list(map(f,x))
def add(a,b):return [x+y for x,y in zip(a,b)]
def sub(a,b):return [x-y for x,y in zip(a,b)]
def sc(a,t):return [x*t for x in a]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def sgn(x):return (x>0)-(x<0)
def s(x):return 1 if x=='+' else -1
def name(x):return [x.numerator,x.denominator]
@lru_cache(maxsize=None)
def bernstein_coeff(d):
    X=[F(k+1,d+2) for k in range(d+1)]
    M=[[comb(d,j)*x**j*(1-x)**(d-j) for j in range(d+1)]+[F(i==j) for j in range(d+1)]for i,x in enumerate(X)]
    for j in range(d+1):
        k=next(k for k in range(j,d+1) if M[k][j]);M[k],M[j]=M[j],M[k]
        M[j]=sc(M[j],1/M[j][j])
        for i in range(d+1):
            if i!=j:M[i]=sub(M[i],sc(M[j],M[i][j]))
    return X,[q[d+1:] for q in M]
def deBoor(u,k,d,K,C):
    Y=[x[:] for x in C[k-d:k+1]]
    for r in range(1,d+1):
        for j in range(d,r-1,-1):
            i=j+k-d;z=(u-K[i])/(K[i+d-r+1]-K[i])
            Y[j]=add(sc(Y[j-1],1-z),sc(Y[j],z))
    return Y[-1]
def bez(k,d,K,C):
    X,M=bernstein_coeff(d);a,b=K[k],K[k+1]
    P=[deBoor(a+(b-a)*u,k,d,K,C) for u in X]
    return [[dot(x,y)for y in zip(*P)]for x in M]
def prod(a,b):
    d,e=len(a)-1,len(b)-1
    return [sum(a[i]*b[k-i]*F(comb(d,i)*comb(e,k-i),comb(d+e,k))
                for i in range(max(0,k-e),min(k,d)+1))for k in range(d+e+1)]
def deriv(a):
    return [(len(a)-1)*(y-x)for x,y in zip(a,a[1:])]
def power(a):
    d=len(a)-1
    return [sum(a[i]*comb(d,i)*comb(d-i,j-i)*(-1)**(j-i)for i in range(j+1)) for j in range(d+1)]
def trim(a):
    q=list(a)
    while q and not q[-1]:q.pop()
    return q
def gcd(a,b):
    a,b=trim(a),trim(b)
    while b:
        while a and len(a)>=len(b):
            k=len(a)-len(b);r=a[-1]/b[-1]
            for i,x in enumerate(b):a[i+k]-=r*x
            a=trim(a)
        a,b=b,a
    return sc(a,1/a[-1]) if a else None
def ev(a,x):
    q=a[:]
    while len(q)>1:q=[(1-x)*u+x*v for u,v in zip(q,q[1:])]
    return q[0]
def vr(x):return list(map(f,x))
def tensor(p,root_axis):
    plane,bs=p['supports'];A,O=V(plane['n']),V(plane['p'])
    if not any(A):return None,None,'invalid plane normal'
    if bs['dim']!=3 or not bs['controls']:return None,None,'invalid raw controls or dimension'
    ns=bs['grid'];ds=bs['degrees'];free=1-root_axis
    K=[]
    for (mult,word),n,d in zip(bs['countKnots'],ns,ds):
        if not mult or not word or len(mult)!=len(word) or vr(word)!=sorted(set(vr(word))) or any(m<0 or m>d+1 for m in mult):
            return None,None,'invalid knot framing'
        q=[f(x)for x,m in zip(word,mult)for _ in range(m)]
        if len(q)!=n+d+1 or n<=d or q[d]>=q[n]:return None,None,'invalid expanded domain'
        K.append(q)
    if not 1<=ds[free]<=8 or ds[root_axis]!=1:return None,None,'unsupported tensor degree'
    src=V(bs['controls'])
    if len(src)!=3*ns[0]*ns[1]:return None,None,'invalid raw control count'
    def get(i,j):
        if root_axis==1:u,v=i,j
        else:u,v=j,i
        k=3*(u*ns[1]+v);return src[k:k+3]
    strips=[(j, K[root_axis][j],K[root_axis][j+1])for j in range(1,ns[root_axis])if K[root_axis][j]<K[root_axis][j+1]]
    C=[[q for j in range(ns[root_axis])for q in get(i,j)]for i in range(ns[free])]
    du=ds[free];ku=K[free];out=[]
    for i in range(du,ns[free]):
        if ku[i]>=ku[i+1]:continue
        Q=bez(i,du,ku,C)
        # The complete clipped free piece retains the original strip rows, no extrapolation.
        bd=[]
        for j,lo,hi in strips:
            P0=[q[3*(j-1):3*j]for q in Q]
            P1=[q[3*j:3*(j+1)]for q in Q]
            F0=[dot(A,sub(x,O))for x in P0]
            F1=[dot(A,sub(x,O))for x in P1]
            D=sub(F1,F0)
            T=[sub(prod(x,D),prod(sub(y,x),F0))for x,y in zip(zip(*P0),zip(*P1))]
            bd.append(dict(i=j,lo=lo,hi=hi,P0=P0,P1=P1,F0=F0,F1=F1,D=D,Y=T))
        out.append(dict(i=i,lo=ku[i],hi=ku[i+1],strips=bd))
    assert out
    return A,O,out

import lzma,hashlib

@lru_cache(maxsize=8192)
def primitive(P):
    d=lcm(*(x.denominator for x in P))
    a=[int(x*d) for x in P]
    z=igcd(*a)
    return tuple(x//z for x in a) if z else tuple(a)
def value(P,t):
    if not P:return 0
    P=primitive(tuple(P))
    u,v=t.numerator,t.denominator
    x=P[-1];z=v
    for a in reversed(P[:-1]):
        x=x*u+a*z;z*=v
    return x
def mul(a,b):
    c=[F(0)]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):c[i+j]+=x*y
    return trim(c)
def dp(a):
    return [x*k for k,x in enumerate(a)if k]
def divrem(a,b):
    a=trim(list(a));b=trim(list(b))
    assert b
    out=[F(0)]*max(0,len(a)-len(b)+1)
    while a and len(a)>=len(b):
        t=len(a)-len(b);c=a[-1]/b[-1];out[t]=c
        for k,x in enumerate(b):a[k+t]-=c*x
        a=trim(a)
    return trim(out),a
def sf(P):
    g=gcd(P,dp(P))
    q,r=divrem(P,g)
    assert not r
    return sc(q,1/q[-1])
@lru_cache(None)
def sturm(a):
    a=list(map(F,primitive(a)))
    b=dp(a)
    if not b:return (a,)
    S=[a,b]
    while 1:
        _,r=divrem(S[-2],S[-1])
        if not r:break
        S.append(list(map(F,primitive(tuple(-x for x in r)))))
    return tuple(map(tuple,S))
def signlimit(p,x,side):
    n=0
    while p:
        z=value(p,x)
        if z:return sgn(z)*side**n
        n+=1;p=dp(p)
    return 0
@lru_cache(maxsize=8192)
def vary(seq,x,side):
    v=[signlimit(a,x,side)for a in seq]
    v=[x for x in v if x]
    return sum(x!=y for x,y in zip(v,v[1:]))
def nroots(p,a,b):
    if not p or len(p)==1 or a==b:return 0
    seq=sturm(tuple(p))
    return vary(seq,a,1)-vary(seq,b,-1)
def isol(P,a=F(0),b=F(1),precision=F(1,2**80)):
    n=nroots(P,a,b)
    if not n:return []
    if n==1 and b-a<=precision and value(P,a) and value(P,b):return [(a,b)]
    m=(a+b)/2;r=isol(P,a,m,precision)
    if not value(P,m):r.append((m,m))
    return r+isol(P,m,b,precision)
def merge_events(polys):
    Z=[]
    normalized={tuple(sf(p)) for p in polys if p and len(p)>1}
    known=[]
    for P in sorted(normalized):
        for a,b in isol(P):
            if a==b:known.append((a,a,None))
            else:known.append((a,b,P))
    def refine(a,b,p):
        if p is None:return a,b,p
        m=(a+b)/2
        if not value(p,m):return m,m,None
        return (a,m,p) if nroots(p,a,m)==1 else (m,b,p)
    def same(x,y):
        a,b,p=x;c,d,q=y
        if p is None and q is None:return a==c
        if p is None:return c<a<d and value(q,a)==0
        if q is None:return a<c<b and value(p,c)==0
        lo,hi=max(a,c),min(b,d)
        if lo>=hi:return False
        g=gcd(p,q)
        return nroots(g,lo,hi)==1
    pending=sorted(known,key=lambda x:(x[0],x[1]))
    while pending:
        x=pending.pop(0)
        if not Z:Z.append(x);continue
        z=Z[-1]
        if z[1]<x[0]:
            Z.append(x);continue
        if same(z,x):
            if z[2] is None:continue
            if x[2] is None:Z[-1]=x;continue
            Z[-1]=(max(x[0],z[0]),min(x[1],z[1]),z[2]);continue
        if z[1]==x[0] and z[2] is not None and x[2] is not None:
            Z.append(x);continue
        Z.pop()
        pending=sorted(pending+[refine(*x),refine(*z)],key=lambda a:(a[0],a[1]))
    assert all(x[1]<=y[0] for x,y in zip(Z,Z[1:]))
    return [(a,b)for a,b,p in Z],sorted(normalized)

def s_at(P,e):
    a,b=e
    if not P:return 0
    if a==b:return sgn(value(P,a))
    n=nroots(P,a,b)
    assert n in (0,1)
    if n:return 0
    return sgn(value(P,(a+b)/2))

def poly(a):
    return trim(power(a))
def curve_polys(y,s):
    return [poly(sub(s['Y'][k],sc(prod(s['D'],[F(1)]*(len(s['Y'][k])-len(s['D'])+1)),coord)))for k,coord in y]
def both_in(A,O,B):
    if any(not b['strips'] for b in B):return False,0,0
    rs=0;fs=0
    for b in B:
        for x,y in zip(b['strips'],b['strips'][1:]):
            if x['hi']!=y['lo'] or x['P1']!=y['P0']:return False,rs,fs
            rs+=1
    for a,b in zip(B,B[1:]):
        if a['hi']!=b['lo'] or any(x[k][-1]!=y[k][0] for x,y in zip(a['strips'],b['strips'])for k in ('P0','P1')):
            return False,rs,fs
        fs+=1
    return True,rs,fs
def point_cases(p,A,O):
    points=p['vertices']+[p[k][1] if p[k] else None for k in ('start','end')]
    normal=max(range(3),key=lambda i:abs(A[i]))
    N=[i for i in range(3)if i!=normal]
    X=[V(w) if w is not None else None for w in points]
    sta=['not stored' if x is None else 'off exact plane' if dot(A,sub(x,O)) else 'on exact plane' for x in X]
    return [[(k,x[k]) for k in N]if s=='on exact plane' else None for x,s in zip(X,sta)],sta

def analyze(p,axis):
    A,O,B=tensor(p,axis); assert isinstance(B,list)
    ss=[x for b in B for x in b['strips']]
    signs=[1 if min(s['D'])>0 else -1 if max(s['D'])<0 else 0 for s in ss]
    if len(set(signs))!=1 or signs[0]==0:return {'result':'strict root sign refused'}
    side=signs[0]
    C,nstrip,nfree=both_in(A,O,B)
    if not C:return {'result':'source tensor joins refused'}
    X,sta=point_cases(p,A,O)
    state=[{'state':x,'hits':set(),'unresolved':False}for x in sta]
    nodes=[];segments=[];segmentGuards=[];out=[]
    for b in B:
        st=b['strips']
        outer=[poly(sc(st[0]['F0'],-side)),poly(sc(st[-1]['F1'],side))]
        fguards=[(poly(sc(s['F0'],-side)),poly(sc(s['F1'],side)))for s in st]
        g=[]
        for x in X:
            if x is None:g.append(None);continue
            g.append([gcd(*curve_polys(x,s))for s in st])
        roots,polyset=merge_events(outer+[u for pair in fguards for u in pair]+[a for x in g if x is not None for a in x])
        pp=[(F(0),F(0)),*roots,(F(1),F(1))]
        qhash=hashlib.sha256(json.dumps([[name(x)for x in p1]for p1 in polyset],separators=(',',':')).encode()).hexdigest()
        def signs(t):
            return tuple(s_at(z,t)for z in outer)
        def good(t):
            return min(signs(t))>=0
        first=len(nodes)
        if nodes:first-=1
        gd=[good(t)for t in pp]
        mp=lambda a:b['lo']+a*(b['hi']-b['lo'])
        for i,e in enumerate(pp):
            k=first+i
            if k<len(nodes):
                assert nodes[k]['inDomain']==gd[i] and nodes[k]['outerSigns']==list(signs(e)) and nodes[k]['nativeParameterBounds']==[name(mp(v))for v in e]
            else:
                nodes.append({'nativeParameterBounds':[name(mp(v))for v in e],'inDomain':gd[i],'outerSigns':list(signs(e)),
                 'alsoOnOuterBoundary':gd[i] and 0 in signs(e)})
        for i,(u,v) in enumerate(zip(pp,pp[1:])):
            l,r=u[1],v[0]
            assert l<=r
            x=(l+r)/2;assert all(value(p1,x)!=0 for p1 in polyset)
            a=good((x,x))
            if a:assert gd[i] and gd[i+1]
            segments.append(a)
            segmentGuards.append({'nativeSample':name(mp(x)),'outerSigns':list(signs((x,x)))})
            if a:
                for j,L in enumerate(g):
                    if L is None:continue
                    for k,h in enumerate(L):
                        if h is None and all(s_at(z,(x,x))>=0 for z in fguards[k]):state[j]['unresolved']=True
        for i,e in enumerate(pp):
            if not gd[i]:continue
            for j,L in enumerate(g):
                if L is None:continue
                for k,h in enumerate(L):
                    if s_at(h,e)==0 and all(s_at(z,e)>=0 for z in fguards[k]):
                        state[j]['hits'].add(first+i)
                        if h is None:state[j]['unresolved']=True
        out.append({'nativeSpan':[name(b['lo']),name(b['hi'])],'eventIndices':[first,first+len(pp)-1],
                    'arrangementPolynomialDigest':qhash,
                    'outerZerosAtEventIndices':[[first+i for i,t in enumerate(pp) if z and s_at(z,t)==0] for z in outer],
                    'identicallyZeroOuterPolynomial':[not q for q in outer]})
    assert len(nodes)==len(segments)+1
    comp=[];j=0
    while j<len(nodes):
        if not nodes[j]['inDomain']:j+=1;continue
        a=j
        while j<len(segments) and segments[j]:j+=1
        comp.append((a,j));j+=1
    for compid,(lo,hi) in enumerate(comp):
        for j in range(lo,hi+1):nodes[j]['component']=compid
    endpoints=[]
    for x in state:
        H=sorted(x['hits'])
        if x['state']=='on exact plane':
            label=('unresolved continuum of endpoint roots' if x['unresolved'] else 'one exact point parameter' if len(H)==1 else
                   'nonunique exact point parameters' if H else 'no exact point on native section')
        else:label=x['state']
        endpoints.append({'status':label,'eventIndices':H})
    curveD=(side if axis else -side)*s(p['supports'][0]['sense'])*s(p['supports'][1]['sense'])*(1 if p['planeFirst'] else -1)
    edgeD=curveD*(1 if p['edgeSense'] else -1)
    def subset(pair,sign):
        if not all(x['status']=='one exact point parameter'for x in pair):return 'no unique exact endpoint pair'
        i,j=(x['eventIndices'][0] for x in pair)
        if nodes[i]['component']!=nodes[j]['component']:return 'anchors in different admitted components'
        if sign*(j-i)<=0:return 'exact anchors disagree with saved orientation'
        return 'unique oriented parameter subset'
    return {'result':'exact local section domain' if comp else 'no in-domain section anywhere',
            'rootAxis':'v' if axis else 'u','strictRootSign':side,'rawImplicitWeight':1,
            'rootDomain':[name(B[0]['strips'][0]['lo']),name(B[0]['strips'][-1]['hi'])],
            'strictPositiveSignedDenominatorHull':[name(min(side*z for q in ss for z in q['D'])),name(max(side*z for q in ss for z in q['D']))],
            'connectedComponents':comp,'nonPointComponents':sum(a!=b for a,b in comp),
            'freeAxisJoins':nfree,'rootAxisJoins':nstrip,'freePieces':out,'events':nodes,'eventsOpenAdjacentAdmitted':segments,'openSegmentGuards':segmentGuards,
            'sourceCurveFreeDirection':curveD,'sourceEdgeFreeDirection':edgeD,
            'actualEdgePoints':endpoints[:2],'limitPoints':endpoints[2:],
            'edgeFiniteSubset':subset(endpoints[:2],edgeD),'limitFiniteSubset':subset(endpoints[2:],curveD)}
P=json.load(sys.stdin)
prior={(p['h'],p['config'],p['edge']):(p,c)for p in json.load(lzma.open(sys.argv[1],'rt'))for c in p.get('checks',[])
       if c['result']=='root interval is not globally bracketed'}
out=[]
for p in P:
    k=(p['h'],p['config'],p['edge'])
    if k not in prior:continue
    _,a=prior.pop(k);axis=1 if a['axis']=='v' else 0
    assert p['status']=='bound same-BODY support pair'and not p['wrap'] and p['supports'][1]['degrees'][axis]==1
    out.append({k:p[k]for k in ('h','config','code','group','edge','curve','faces')}|analyze(p,axis))
assert len(out)==27 and not prior
print(json.dumps(out,sort_keys=True,separators=(',',':')))

