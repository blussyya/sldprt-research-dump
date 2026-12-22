from fractions import Fraction as Q
from pathlib import Path
from struct import unpack

def family(s):
    p=s/'EXP1844/check.py'; x=p.read_text(); D={}
    exec(compile(x[:x.index('prior=json.load')],str(p),'exec'),D)
    return D['words'],D['basis'],D['pow2']
def inspect(g,flags,s):
    words,basis,exp=family(s)
    p,n,dim,nk,periodic,rational=flags
    assert periodic and not rational and dim==2
    K0=words(g['knots']); m=g['mult']; C=words(g['controls'])
    t=[words(w)[0] for w in g['params']]
    def diff(A,B):return [a-b for a,b in zip(A,B)]
    def dot(A,B):return sum(a*b for a,b in zip(A,B))
    def cross(A,B):return [A[i-2]*B[i-1]-A[i-1]*B[i-2] for i in range(3)]
    def band(r):return None if not r else [exp(r)//2,exp(r)//2+1]
    out=dict(periodicLiteral=True,nonrational=True,pcurveDegree=p,distinctKnotCount=nk,
             savedTrimPointsEqual=g['pts'][0][2]==g['pts'][1][2])
    if not (len(K0)==len(m)==nk and len(C)==2*n and all(0<a<=p+1 for a in m)
            and all(a<b for a,b in zip(K0,K0[1:])) and sum(m)==n+p+1):
        return dict(out,reason='literal finite basis extent refused')
    K=[v for v,k in zip(K0,m) for _ in range(k)]
    if not K[p]<=min(t)<max(t)<=K[n]:
        return dict(out,why='saved interval requires a wrap or lies outside the canonical literal basis',
                    eachEndpointInUnwrappedDomain=[K[p]<=z<=K[n] for z in t])
    def point(w):
        j=next((j for j in range(p,n) if K[j]<=w<K[j+1]),n-1)
        q=basis(K,p,j,w)
        return [sum(a*b for a,b in zip(q,C[i::2])) for i in (0,1)]
    u=[point(z) for z in t]
    O,N,X=map(words,g['plane']);Y=cross(N,X)
    if not dot(N,N) or not dot(X,X) or not dot(Y,Y):
        return dict(out,why='degenerate literal plane chart')
    q=[[o+v[0]*x+v[1]*y for o,x,y in zip(O,X,Y)] for v in u]
    A=[words(w) for w in g['pts']]
    P=[diff(x,y) for x,y in zip(q,A)];gg=diff(q[0],q[1])
    return dict(out,unwrappedExactlyIndependentlyEvaluated=True,
          endpointsEqualInUV=u[0]==u[1],endpointsEqualInRaw3D=q[0]==q[1],
          distinctEndpointSeparationMetreBin=band(dot(gg,gg)),rawEndpointVsSavedTrimMetreBins=[band(dot(v,v)) for v in P],
          exactUnitOrthogonalPlane=dot(N,N)==dot(X,X)==1 and dot(N,X)==0)

from math import comb,isqrt
def add(A,B):return tuple(a+b for a,b in zip(A,B))
def sub(A,B):return tuple(a-b for a,b in zip(A,B))
def sc(A,b):return tuple(a*b for a in A)
def dot(A,B):return sum(a*b for a,b in zip(A,B))
def cross2(A,B):return A[0]*B[1]-A[1]*B[0]
def sgn(a):return (a>0)-(a<0)

def product_coeff(a,b,op):
    p,q=len(a)-1,len(b)-1
    return [sum(Q(comb(p,i)*comb(q,k-i),comb(p+q,k))*op(a[i],b[k-i])
                for i in range(max(0,k-q),min(k,p)+1)) for k in range(p+q+1)]

def pieces(g,s):
    words,basis,exp=family(s)
    p,n,d,nk,periodic,rational=g['flags']
    assert p==2 and d==2 and not rational and periodic
    K0=words(g['knots']); m=g['mult']; C=words(g['controls'])
    t=[words(w)[0] for w in g['params']]
    assert len(K0)==len(m)==nk and sum(m)==n+p+1 and len(C)==2*n
    assert all(0<v<=p+1 for v in m) and all(a<b for a,b in zip(K0,K0[1:]))
    K=[v for v,j in zip(K0,m) for _ in range(j)]
    lo,hi=sorted(t)
    assert K[p]<=lo<hi<=K[n]
    S=[]
    for j in range(p,n):
        a,b=max(lo,K[j]),min(hi,K[j+1])
        if a>=b:continue
        def point(w):
            q=basis(K,p,j,w)
            return tuple(sum(a*b for a,b in zip(q,C[i::2])) for i in (0,1))
        A,M,B=map(point,(a,(a+b)/2,b))
        S.append((A,sub(sc(M,2),sc(add(A,B),Q(1,2))),B))
    assert S
    if t[0]>t[1]:S=[x[::-1] for x in S[::-1]]
    return S,sgn(t[1]-t[0])

def full_nesting(raw,x,s):
    if not (x['wholeTopo'] and x['fullRosters'] and x['ownEdgeCount']==len(raw)==2 and len({z['edge'] for z,g in raw})==2):
        return {'status':'complete owned two-loop sheet guard refused'}
    A=[]
    for z,g in raw:
        assert z['exactOwnLinks'] and z['dummyNoLoop'] and z['literalNoVertices'] and z['noPrimaryCircle']
        E,di=pieces(g,s)
        assert all(p[-1]==q[0] for p,q in zip(E,E[1:]+E[:1]))
        A.append((z,E,di))
    def stats(controls,centre):
        Z=[tuple(sub(t,centre) for t in q) for q in controls]
        knots=[q[0] for q in Z]
        orient=[]
        rangeBounds=[]
        for q in Z:
            derive=[sc(sub(q[1],q[0]),2),sc(sub(q[2],q[1]),2)]
            signs=product_coeff(q,derive,cross2)
            yes=sgn(signs[0])
            if not yes or any(sgn(q)!=yes for q in signs):return {'status':'strict angular derivative not certified'}
            orient.append(yes)
            if not all(dot(v,q[0])>0 for v in q):return {'status':'span half-plane guard refused'}
            rangeBounds+=product_coeff(q,q,dot)
        if len(set(orient))!=1:return {'status':'opposite angular directions within loop'}
        direction=orient[0]
        ray=next((q for q in [(Q(1),Q(i)) for i in (0,1,-1,2,-2,3,-3)] if all(cross2(q,k) for k in knots)),None)
        if ray is None:return {'status':'all tested rays meet a knot'}
        crosses=sum(sgn(cross2(ray,p))==-direction and sgn(cross2(ray,q))==direction for p,q in zip(knots,knots[1:]+knots[:1]))
        return {'status':'angular and radial bounds','orientation':direction,'rayCrossings':crosses,'pieces':len(Z),
                'positiveSquaredRadiusBounds':min(rangeBounds)>0,'_r':(min(rangeBounds),max(rangeBounds))}
    centre=[]
    for i in range(2):
        points=[p[i]for z,O,_ in A for q in O for p in q]
        centre.append((min(points)+max(points))/2)
    r=[stats(E,centre) for z,E,di in A]
    if not all(o['status']=='angular and radial bounds' for o in r):return {'status':'whole-loop guard refused','loops':r}
    bounds=[a.pop('_r') for a in r]
    outer=0 if bounds[0][0]>bounds[1][1] else 1 if bounds[1][0]>bounds[0][1] else None
    for M,(z,E,di) in zip(r,A):
        fin,peer,trim,sp=z['physicalSenses']
        assert fin in '+-' and peer in '+-' and trim in '+-' and sp in '+-' and fin!=peer
        M['storedIntervalOrderMatchesSP']=(di==1)==(sp=='+')
        M['positiveTrimSense']=trim=='+'
        M['orderedTrimMatchesSavedFINDirection']=M['orientation']*(1 if fin=='+' else -1)
    ff,pp=x['physicalFaceAndPlaneSense']; sense=1 if ff==pp else -1
    order=outer is not None and r[outer]['orderedTrimMatchesSavedFINDirection']==sense and r[1-outer]['orderedTrimMatchesSavedFINDirection']==-sense
    width=None
    if outer is not None:
        def sqrt_pm(a):
            scale=10**12
            x=isqrt(a.numerator*scale**2//a.denominator)
            return x,x+int(Q(x,scale)**2!=a)
        lo=sqrt_pm(bounds[outer][0]);hi=sqrt_pm(bounds[1-outer][1])
        width=[lo[0]-hi[1],lo[1]-hi[0]]
        assert width[0]>0
    return {'strictRadialSeparationWitnessPicometres':width,'status':'complete exact nested loops and orientation' if order and all(z['rayCrossings']==1 and z['positiveSquaredRadiusBounds'] and z['storedIntervalOrderMatchesSP'] and z['positiveTrimSense']for z in r)
            else 'nested-loop or saved orientation guard refused','loops':r,'outwardRadiusOrdering':outer,'savedFaceWindingFits':order}
