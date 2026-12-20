from fractions import Fraction as F
from functools import lru_cache
from math import comb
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
    q=a[:]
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

def root_at(s,t):
    den=ev(s['D'],t)
    if den==0:return None
    lam=-ev(s['F0'],t)/den
    if not 0<=lam<=1:return None
    return [ev(k,t)/den for k in s['Y']],s['lo']+(s['hi']-s['lo'])*lam

def divide(a):
    q=[a]
    while len(q[-1])>1:q.append([(x+y)/2 for x,y in zip(q[-1],q[-1][1:])])
    return [z[0]for z in q],[z[-1]for z in reversed(q)]
def nonnegative(a,depth,lo=F(0),hi=F(1)):
    if min(a)>=0:return True,None
    for t,v in [(lo,a[0]),(hi,a[-1]),((lo+hi)/2,ev(a,F(1,2)))]:
        if v<0:return False,(t,v)
    if depth==0:return False,None
    q,r=divide(a);mid=(lo+hi)/2
    b,u=nonnegative(q,depth-1,lo,mid)
    c,v=nonnegative(r,depth-1,mid,hi)
    return b and c,u or v
def check(p,axis):
    data=p['supports'][1]
    A,O,B=tensor(p,axis)
    r={'axis':'v' if axis else 'u'}
    if not isinstance(B,list):return {**r,'result':B}
    cells=[x for b in B for x in b['strips']]
    sf=[1 if min(s['D'])>0 else -1 if max(s['D'])<0 else 0 for s in cells]
    info={**r,'freeSpans':len(B),'rootStrips':len(B[0]['strips']),
          'freeDomain':[name(B[0]['lo']),name(B[-1]['hi'])],
          'rootDomain':[name(cells[0]['lo']),name(B[0]['strips'][-1]['hi'])]}
    if len(set(sf))!=1 or not sf[0]:return {**info,'result':'global strict root monotonicity unproved'}
    sg=sf[0]
    guards=[]
    for j,b in enumerate(B):
        for end,a in [('low',sc(b['strips'][0]['F0'],-sg)),('high',sc(b['strips'][-1]['F1'],sg))]:
            good,witness=nonnegative(a,10)
            if not good:guards.append({'freeSpan':j,'rootEnd':end,'negativeWitness':None if witness is None else
                  [name(b['lo']+witness[0]*(b['hi']-b['lo'])),name(witness[1])]})
    if guards:
        return {**info,'result':'root interval is not globally bracketed','bracketRefusals':guards}
    for b in B:
        for x,y in zip(b['strips'],b['strips'][1:]):
            if x['hi']!=y['lo'] or x['P1']!=y['P0']:
                return {**info,'result':'root-axis knot join unproved'}
    for a,b in zip(B,B[1:]):
        if a['hi']!=b['lo'] or any(x[k][-1]!=y[k][0] for x,y in zip(a['strips'],b['strips'])for k in ('P0','P1')):
            return {**info,'result':'free-axis source knot join unproved'}
    low=[q for b in B for q in b['strips'][0]['F0']]
    high=[q for b in B for q in b['strips'][-1]['F1']]
    form='lower boundary' if not any(low) else 'upper boundary' if not any(high) else 'strict interior' if all(low) and all(high) else 'mixed boundary or interior'
    used=[i for i in range(3)if i!=max(range(3),key=lambda j:abs(A[j]))]
    def point(w):
        if w is None:return {'result':'not stored'}
        X=V(w)
        if dot(A,sub(X,O))!=0:return {'result':'off plane'}
        anchors=set();codes=Counter()
        for b in B:
          for st in b['strips']:
            raw=[sub(st['Y'][k],sc(prod(st['D'],[F(1)]*(len(st['Y'][k])-len(st['D'])+1)),X[k]))for k in used]
            g=gcd(*[power(q) for q in raw])
            if g is None:codes['identically matching pair']+=1;continue
            deg=len(g)-1
            if deg==0:codes['constant gcd']+=1;continue
            if deg>1:codes['nonlinear gcd not isolated']+=1
            t=[F(0),F(1)] if deg>1 else [-g[0]/g[1]]
            if deg==1:codes['linear gcd']+=1
            for u in t:
                if not 0<=u<=1:continue
                q=root_at(st,u)
                if q is not None and q[0]==X:anchors.add(b['lo']+(b['hi']-b['lo'])*u)
        pending=codes['identically matching pair']+codes['nonlinear gcd not isolated']
        if anchors:
            rv={'result':'exact unique anchor' if len(anchors)==1 and not pending else 'exact anchor, uniqueness not proven',
                'parameter':[name(x)for x in sorted(anchors)],'witnessKinds':codes}
            return rv
        return {'result':'unresolved high-degree common root' if pending else 'excluded by exact elimination',
                'witnessKinds':codes}
    raw=[point(w)for w in p['vertices']]
    lim=[point(p[k][1] if p[k] else None)for k in ('start','end')]
    signs=(sg if axis else -sg)*s(plane_sense(p))*s(data['sense'])*(1 if p['planeFirst'] else -1)
    edgeSign=signs*(1 if p['edgeSense'] else -1)
    order=lambda pairs,d: (d*(F(*pairs[1]['parameter'][0])-F(*pairs[0]['parameter'][0]))>0
        if all(x['result']=='exact unique anchor'for x in pairs)else None)
    return {**info,'result':'exact continuous section','boundaryClass':form,
            'rootStripNumeratorSign':sg,'implicitNonrationalWeight':1,'signedDenominatorBounds':[name(min(sg*d for x in cells for d in x['D'])),name(max(sg*d for x in cells for d in x['D']))],'sourceCurveFreeDirection':signs,'sourceEdgeFreeDirection':edgeSign,
            'vertices':raw,'limits':lim,'orderedExactVertexAnchors':order(raw,edgeSign),'orderedExactLimitAnchors':order(lim,signs)}

def vr(x):return [f(y) for y in x]
def plane_sense(p):return p['supports'][0]['sense']
def inspect(p):
    r={k:p[k]for k in ('h','group','code','config','edge','curve','wrap','status')}
    if p['status']!='bound same-BODY support pair':return r
    b=p['supports'][1]
    info={**r,'degrees':b['degrees'],'grid':b['grid'],'closedOrPeriodic':any(b['closure']),
          'rational':b['rational'],'faces':p['faces'],'knownFACE3548':p['h'].startswith('c292e7e2') and any(x['face']==3548 for x in p['faces'])}
    if p['wrap']:return {**info,'scope':'wrapped raw EDGE excluded'}
    if b['rational']:return {**info,'scope':'rational tensor excluded'}
    if any(b['closure']) or p['vertexMode']!='two distinct vertices':return {**info,'scope':'closed chart or periodic basis excluded'}
    if p['start'] is not None and p['end'] is not None and (p['start'][0],p['end'][0])==('H','H'):
        return {**info,'scope':'closed H/H LIMIT scope excluded'}
    controls=[i for i,d in enumerate(b['degrees']) if d==1]
    if not controls:return {**info,'scope':'no linear root axis'}
    return {**info,'scope':'tested','checks':[check(p,i)for i in reversed(controls)]}
P=json.load(sys.stdin)
out=[inspect(p)for p in P]
assert len(P)==444
print(json.dumps(out,sort_keys=True,separators=(',',':')))

