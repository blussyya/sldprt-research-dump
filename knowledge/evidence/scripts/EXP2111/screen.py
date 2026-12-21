import collections,json,struct,sys,math
from fractions import Fraction as F
from bisect import bisect_right

def values(a):
    b=bytes.fromhex(a[2]);assert len(b)==a[1]-a[0] and len(b)%8==0
    return [(x, F(x) if math.isfinite(x) and x!=-3.14158e13 else None, b[i]&128!=0)
            for i in range(0,len(b),8) for x in (struct.unpack_from('>d',b,i)[0],)]
def qs(a): return [q for _,q,_ in values(a)]
def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))
def add(a,b):return tuple(x+y for x,y in zip(a,b,strict=True))
def sub(a,b):return tuple(x-y for x,y in zip(a,b,strict=True))
def scale(a,x):return tuple(y*x for y in a)
def form(b):
    d,n,dim,z=(b[k] for k in ('degree','n_vertices','vertex_dim','n_knots'))
    M=b['ms'];Q=qs(b['ks']);V=qs(b['cs'])
    assert dim==(4 if b['rational'] else 3) and len(V)==dim*n and b['sense']=='+'
    assert len(M)==len(Q)>=z and sorted(set(Q[:z]))==Q[:z] and all(0<x<=d+1 for x in M[:z])
    U=tuple(y for a,m in zip(Q[:z],M[:z],strict=True) for y in [a]*m)
    if len(U)!=n+d+1:return None
    C=tuple(tuple(V[i:i+dim])+(() if dim==4 else (F(1),)) for i in range(0,len(V),dim))
    assert all(x[-1]>0 for x in C)
    return U,C,d,n
def evaluate(d,u):
    K,C,z,n=d
    if not K[z]<=u<=K[n]:return None
    i=min(n-1,bisect_right(K,u)-1)
    q=list(C[i-z:i+1])
    for k in range(1,z+1):
        for j in range(z,k-1,-1):
            a=i-z+j; b=i+j-k+1
            s=F(0) if K[b]==K[a] else (u-K[a])/(K[b]-K[a])
            q[j]=add(scale(q[j-1],1-s),scale(q[j],s))
    points=q[-1]
    assert points[-1]>0
    return tuple(x/points[-1] for x in points[:3])
def cell(x,q,sign):
    a=(F(math.nextafter(x,-math.inf))+q)/2;b=(F(math.nextafter(x,math.inf))+q)/2
    if x==0: return (a,F(0)) if sign else (F(0),b)
    return a,b
def basis_sum(d,u):
    """Evaluate the same homogeneous spline by the Cox basis recurrence."""
    K,C,z,n=d
    assert K[z]<=u<=K[n]
    if u==K[n]:
        assert K[n:]==(u,)*(z+1)
        weights=[F(0)]*(n-1)+[F(1)]
    else:
        weights=[F(a<=u<b) for a,b in zip(K,K[1:])]
        for j in range(1,z+1):
            weights=[
                (weights[i]*(u-K[i])/(K[i+j]-K[i]) if K[i+j]!=K[i] else 0)
                +(weights[i+1]*(K[i+j+1]-u)/(K[i+j+1]-K[i+1]) if K[i+j+1]!=K[i+1] else 0)
                for i in range(len(weights)-1)]
        assert len(weights)==n and sum(weights)==1
    H=[sum(q*x for q,x in zip(weights,c,strict=True)) for c in zip(*C,strict=True)]
    assert H[3]>0
    return tuple(x/H[3] for x in H[:3])

def shifted_values(field, at):
    buf=bytes.fromhex(field[2]); start=at-field[0]
    if start<0 or start+16>len(buf):return None
    a,b=struct.unpack_from('>2d',buf,start)
    if not all(math.isfinite(x) for x in (a,b)):return None
    return F(a),F(b)

def norm2(x):return dot(x,x)
def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def radial(p,o,n,r):
    d=sub(p,o); n2=norm2(n)
    x=norm2(cross(d,n))-r*r*n2
    assert x==norm2(d)*n2-dot(d,n)**2-r*r*n2
    return x
def sq(a,b):
    return (0 if a<=0<=b else min(a*a,b*b),max(a*a,b*b))
def cyl_box(p,o,n,r):
    """Enclose the squared cross product over the unchanged XYZ box."""
    cells=[cell(*x) for x in p]
    basis=((0,n[2],-n[1]),(-n[2],0,n[0]),(n[1],-n[0],0))
    sqs=[]
    for a in basis:
        lo=hi=F(0)
        for k,t,(u,v) in zip(a,o,cells,strict=True):
            r0,r1=(u-t)*k,(v-t)*k
            lo+=min(r0,r1);hi+=max(r0,r1)
        sqs.append(sq(lo,hi))
    target=r*r*norm2(n)
    outside=sum(x[0] for x in sqs)>target or sum(x[1] for x in sqs)<target
    [axis]=[j for j,a in enumerate(n) if a]
    assert abs(n[axis])==1
    active=[j for j in range(3) if j!=axis]
    hs=[(u-t,v-t) for (u,v),t in zip(cells,o,strict=True)]
    sqr=[sq(*hs[j]) for j in active]
    lower=sum(a for a,b in sqr);upper=sum(b for a,b in sqr)
    assert outside==(upper<target or lower>target)
    if outside:return 'excluded'
    if lower==target or upper==target:return 'boundaryUndecided'
    assert lower<target<upper
    mid=tuple((a+b)/2 for a,b in hs)
    lo=tuple(min(max(F(0),a),b) if j in active else mid[j] for j,(a,b) in enumerate(hs))
    hi=tuple((a if a*a>b*b else b) if j in active else mid[j] for j,(a,b) in enumerate(hs))
    for sign, tip in ((-1,lo),(1,hi)):
        for k in range(2,200):
            weight=F(1,2**k)
            pt=add(scale(tip,1-weight),scale(mid,weight))
            assert all(a<x<b for x,(a,b) in zip(pt,hs,strict=True))
            if sign*(sum(pt[j]**2 for j in active)-target)>0:
                assert sign*radial(add(o,pt),o,n,r)>0
                break
        else:raise AssertionError('no constructive interior point')
    return 'interiorExists'
def gap_exponent(p,o,n,r):
    assert norm2(n)==1
    residual=radial(p,o,n,r)
    assert residual!=0
    squared=r*r+residual
    def smaller(t):
        if residual>0:return squared<(r+t)**2
        if t>r:return True
        return squared>(r-t)**2
    guess=residual.numerator.bit_length()-residual.denominator.bit_length()
    while smaller(F(2)**guess):guess-=1
    while not smaller(F(2)**(guess+1)):guess+=1
    return guess

src,=json.load(sys.stdin)
C=collections.Counter()
rows=[]
for q in src['supportRows']:
    b=q['B']; X=form(b); assert X
    A=qs(q['axis']);o=qs(q['cyl']['p']);n=qs(q['cyl']['n']);r,=qs(q['cyl']['r'])
    assert norm2(A)==1 and any(n) and r>0
    C['records']+=1
    C['unitCylinderAxis']+=norm2(n)==1
    C['parallelSweepAxis']+=not any(cross(A,n))
    C['perpendicularSweepAxis']+=dot(A,n)==0
    C['typeLocks']+=q['peer']=='CYLINDER' and q['ownerType']=='EDGE'
    H=values(q['xyz']); U=qs(q['uvw']); j0=2*q['path']
    hd=[];bins=[]; chartBins=[]; finite=[]
    for t in q['actualEnds']:
        assert t is not None and not t['curve']
        C['directSurfaceOwnerBacklink']+=t['rawSurfaceOwner']==t['face']
        p=qs(t['point']);ok=radial(p,o,n,r)==0
        C['exactActualFIN']+=ok
        C['actualFIN']+=1
        box=cyl_box(values(t['point']),o,n,r)
        C['finBox_'+box]+=1
        bins.append(gap_exponent(p,o,n,r))
        finite.append([t['fin'],t['id'],t['face'],box,bins[-1]])
        hd.append(ok)
    C['edgesWithExcludedFINBox']+=any(v[-2]=='excluded' for v in finite)
    C['bothActualFINsOnCylinder']+=all(hd)
    assert sorted(t['surface'] for t in q['actualEnds'])==sorted([q['peerId'],q['sw']])
    observations=[]
    for j in range(q['rows']):
        u,v=U[4*j+j0:4*j+j0+2]
        raw=H[3*j:3*j+3];xyz=tuple(t[1] for t in raw)
        assert all(x is not None for x in (*xyz,u,v))
        C['chartRows']+=1
        C['literalXYZOnCylinder']+=radial(xyz,o,n,r)==0
        chartBins.append(gap_exponent(xyz,o,n,r))
        C['chartBox_'+cyl_box(raw,o,n,r)]+=1
        P=evaluate(X,u)
        if P is None:C['uOutside']+=1;continue
        Y=add(P,scale(A,v));xyzcell=[cell(*p) for p in raw]
        strict=all(lo<a<hi for a,(lo,hi) in zip(Y,xyzcell,strict=True))
        literal=Y==xyz
        peer=radial(Y,o,n,r)==0
        if literal:
            assert basis_sum(X,u)==P
            C['literalSupportBasisRepeat']+=1
        C['evalCylinder']+=peer
        C['evalCell']+=strict
        C['evalLiteral']+=literal
        C['evalCylinderCell']+=peer and strict
        C['evalCylinderLiteral']+=peer and literal
        if peer or literal:observations.append([j,peer,literal,strict])
    native=[tuple(qs(t['point'])) for t in q['actualEnds']]
    limits=[tuple(qs(l['p'])) for l in q['limits'] if l and l['kind']=='LIMIT' and l['flag']=='L']
    assert len(limits)==2
    C['literalLimitCylinder']+=sum(radial(p,o,n,r)==0 for p in limits)
    C['limitMatchesAnyFIN']+=sum(p in native for p in limits)
    first=[tuple(t[1] for t in H[3*j:3*j+3]) for j in (0,q['rows']-1)]
    C['chartEndsEqualOrderedLimits']+=sum(p==z for p,z in zip(first,limits,strict=True))
    rows.append(dict(curve=q['edge'],edge=q['owner'],cylinder=q['peerId'],swept=q['sw'],
                     body=q['body'],finite=finite,pointGapBin=[min(chartBins),max(chartBins)],
                     exactSweepWitnesses=observations))
assert C['records']==150 and C['actualFIN']==300 and C['chartRows']==600
assert C['evalLiteral']==C['literalSupportBasisRepeat']==110 and not C['evalCylinder']
finiteByPoint={}
for r in rows:
    for fn,p,face,box,bin in r['finite']:
        finiteByPoint.setdefault(p,set()).add((box,bin))
distinct=(len(finiteByPoint),sum(any(box=='excluded' for box,k in outcomes) for outcomes in finiteByPoint.values()))
print(json.dumps(dict(distinctActualPointCounts=distinct,source=[src['h'],src['code'],src['config'],src['stream'],src['streamDigest'],src['expandedDigest']],
                counts=C,rows=rows),sort_keys=True,separators=(',',':')))
