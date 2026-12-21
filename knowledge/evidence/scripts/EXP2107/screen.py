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
    assert dim==4 and len(V)==dim*n and b['rational'] and b['sense']=='+'
    assert len(M)==len(Q)>=z and sorted(set(Q[:z]))==Q[:z] and all(0<x<=d+1 for x in M[:z])
    U=tuple(y for a,m in zip(Q[:z],M[:z],strict=True) for y in [a]*m)
    if len(U)!=n+d+1:return None
    C=tuple(tuple(V[i:i+dim]) for i in range(0,len(V),dim))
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

src=json.load(sys.stdin)
proof=[]
C=collections.Counter()
controls=collections.defaultdict(collections.Counter)
for frame in src:
 key=(frame['h'],frame['stream'],frame['frame'])
 for r in frame['supportRows']:
    b=r['B']; n=r['rows']; A=qs(r['axis']); sc,=qs(r['scale']);O=qs(r['p']);N=qs(r['n'])
    assert dot(A,A)==1 and dot(N,A)!=0 and sc!=0
    assert r['kind']=='B_CURVE'
    X=form(b); assert X; j0=2*r['path']
    U=qs(r['uvw']); H=values(r['xyz'])
    C['records']+=1; C['periodicProfiles']+=bool(b['periodic'])
    for j in range(n):
        u,v=U[4*j+j0:4*j+j0+2];rawXYZ=H[3*j:3*j+3]; xyz=tuple(t[1] for t in rawXYZ)
        assert u is not None and v is not None and all(t is not None for t in xyz)
        xyzBox=tuple(cell(*point) for point in rawXYZ)
        C['rows']+=1
        Q=evaluate(X,u)
        assert Q is not None
        for name, (u0,v0) in zip(('literal','swap','negV','timesScale','divScale','negTimesScale','negDivScale'),((u,v),(v,u),(u,-v),(u,v*sc),(u,v/sc),(u,-v*sc),(u,-v/sc)),strict=True):
            T=evaluate(X,u0)
            Z=controls[name]
            if T is None:Z['outOfDomain']+=1;continue
            Y=add(T,scale(A,v0))
            same=Y==xyz
            box=all(lo<s<hi for s,(lo,hi) in zip(Y,xyzBox,strict=True))
            plane=dot(N,sub(Y,O))==0
            Z['exactXYZ']+=same;Z['strictXYZ']+=box;Z['exactPlane']+=plane;Z['jointCellPlane']+=box and plane
        root=-dot(N,sub(Q,O))/dot(N,A)
        C['storedVExactPlaneRoot']+=root==v
        C['storedVNearestFloatPlaneRoot']+=float(root)==float(v)
        C['savedXYZOnPlane']+=dot(N,sub(xyz,O))==0
        if add(Q,scale(A,v))!=xyz or root!=v:continue
        assert basis_sum(X,u)==Q and not b['periodic']
        matches=[(isEnd,q['id']) for isEnd,q in enumerate(r['limits']) if q and q['flag']=='L' and q['kind']=='LIMIT' and tuple(qs(q['p']))==xyz]
        [limit]=matches
        assert (j==0 and limit[0]==0) or (j==n-1 and limit[0]==1)
        at=r['uvw'][0]+8*(4*j+j0)
        shifted=[]
        for shift in (-4,-2,2,4):
            sv=shifted_values(r['uvw'],at+shift)
            if sv is None:shifted.append((shift,'spanOrFiniteRefused'));continue
            a,d=sv; W=evaluate(X,a)
            if W is None:shifted.append((shift,'basisRefused'));continue
            assert add(W,scale(A,d))!=xyz
            shifted.append((shift,'distinctXYZ'))
        proof.append(dict(key=key,expandedDigest=frame['expandedDigest'],curve=r['edge'],row=j,
             surfaceOrder=r['path'],sweep=r['sw'],plane=r['plane'],section=r['section'],
             spline=b['n'],splineDegree=b['degree'],chart=r['chart'],companion=r['companion'],
             chartRowOffset=r['xyz'][0]+24*j,uOffset=at,typeL=limit,negativeByteShifts=shifted))
assert C['records']==8 and C['rows']==152
assert [(q['key'][2],q['curve'],q['row'],q['uOffset']) for q in proof]==[
     (24,5734,0,198370),(24,5738,0,515666),(24,5841,0,205305),(24,23,21,207234)]
assert all(controls[n]['exactXYZ']==0 for n in controls if n!='literal')
print(json.dumps(dict(scope=[[f['h'],f['stream'],f['frame'],f['expandedDigest']] for f in src], counts=C,
     controls=controls,witnesses=proof),sort_keys=True,separators=(',',':')))
