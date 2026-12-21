from pathlib import Path
from fractions import Fraction as Q
from struct import unpack
import json,sys
p=Path(sys.argv[1]);s=(p/'EXP1552/check.py').read_text();exec(s[:s.index('def examine')])
s=(p/'EXP1982/check.py').read_text();exec(s[s.index('def noempty'):s.index('def audit')])

def words(h):
    b=bytes.fromhex(h)
    return tuple(b[i:i+8] for i in range(0,len(b),8))
def V(h):
    return [F(unpack('>d',a)[0]) for a in words(h)]
def sg(x):return (x>0)-(x<0)
def powerbin(x):
    if not x:return None
    n,d=abs(x).numerator,x.denominator
    k=n.bit_length()-d.bit_length()
    if abs(x)<F(2)**k:k-=1
    return [k,k+1]
def plane(P,N,X):
    d=dot(sub(X,P),N)
    if not d:return {'sign':0,'distanceMetresPower':None}
    k=powerbin(d*d/dot(N,N))[0]//2
    return dict(sign=sg(d),distanceMetresPower=[k,k+1])
a=json.load(sys.stdin);assert len(a)==1
h=a[0];out=[]
for r in h.pop('list'):
    b=r['bound'];assert b and r['owners']['kind']=='EDGE' and b['edge']==r['owners']['node']
    assert {f['surface'] for f in b['ordered']}=={r['plane']['id'],r['swept']['id']} and all(q['aux'] is None for q in b['ordered'])
    N,O=V(r['plane']['N']),V(r['plane']['O'])
    s=r['swept'];A=V(s['A']);w=dot(A,N)
    assert dot(A,A)==1 and w
    K0=V(s['K']);m=s['ms']; n=s['count'];d=s['degree'];kc=s['kCount'];c=V(s['c'])
    assert len(K0)==len(m) and len(c)==4*n and kc<=len(K0) and all(not j for j in K0[kc:]) and all(not j for j in m[kc:])
    K=[x for x,k in zip(K0[:kc],m[:kc]) for _ in range(k)]
    C=[c[i:i+4] for i in range(0,len(c),4)]
    assert len(K)==n+d+1 and K==sorted(K) and all(q[3]>0 for q in C)
    assert K[:d+1]==[K[d]]*(d+1) and K[-d-1:]==[K[n]]*(d+1)
    raw=words(r['X']);pos=[V(''.join(x.hex() for x in raw[i:i+3]))for i in range(0,len(raw),3)]
    uv=V(r['uv']);path=2*r['surfaceOrder'];assert len(uv)==len(pos)*4
    end=[]
    for j,x in [(0,pos[0]),(len(pos)-1,pos[-1])]:
        u,t=uv[4*j+path:4*j+path+2]
        if K[d]<=u<=K[n]:
            k=n-1 if u==K[n] else next(k for k in range(d,n) if K[k]<=u<K[k+1])
            S=project(de_boor(u,k,d,K,C))
            Y=add(S,sc(A,t))
            pe=plane(O,N,Y)
            P0=plane(O,N,x)
        else:Y=None;pe=None;P0=plane(O,N,x)
        echos=[k for k,l in enumerate(r['limits']) if l and V(l['xyz'])==x]
        end.append(dict(row=j,positionExact=Y==x,sweptEvaluationInPlane=pe,storedChartInPlane=P0,
                        limitEchoes=echos))
    Qs=[bezier(K[k],K[k+1],k,d,K,C) for k in range(d,n) if K[k]<K[k+1]]
    def lift(v):
        return add(v,sc(A,dot(sub(O,v),N)/w))
    def de_sign(q,J):
        z=[dot(H[:3],J) for H in q];wt=[H[3] for H in q]
        dz=[d*(y-x) for x,y in zip(z,z[1:])];dw=[d*(y-x) for x,y in zip(wt,wt[1:])]
        return [x-y for x,y in zip(product(dz,wt),product(z,dw))]
    def split(p):
        r=p[:];a=[r[0]];b=[r[-1]]
        while len(r)>1:
            r=[(x+y)/2 for x,y in zip(r,r[1:])];a.append(r[0]);b.append(r[-1])
        return a,b[::-1]
    def strict_nonnegative(p,depth=0):
        if min(p)>=0 and max(p)>0:return depth
        if depth>=9 or max(p)<=0:return None
        a,b=split(p);j=strict_nonnegative(a,depth+1)
        k=strict_nonnegative(b,depth+1)
        return None if j is None or k is None else max(j,k)
    ends=[lift(project(Qs[0][0])),lift(project(Qs[-1][-1]))]
    assert all(lift(project(a[-1]))==lift(project(b[0])) for a,b in zip(Qs,Qs[1:]))
    D=sub(ends[1],ends[0])
    Proj=sub(D,sc(A,dot(D,A)))
    choices=[('end chord projection',Proj)]+[(f'axis {j} projection',sub([F(i==j) for i in range(3)],sc(A,A[j]))) for j in range(3)]
    monotone=[]
    for role,J in choices:
        if dot(J,A) or not dot(D,J):continue
        if dot(D,J)<0:J=sc(J,-1)
        checks=[strict_nonnegative(de_sign(q,J)) for q in Qs]
        if all(x is not None for x in checks):monotone.append([role,max(checks)])
    def bisect(H):
        r=H[:];a=[r[0]];b=[r[-1]]
        while len(r)>1:
            r=[sc(add(x,y),F(1,2)) for x,y in zip(r,r[1:])];a.append(r[0]);b.append(r[-1])
        return a,b[::-1]
    def perpendicular(v):return sub(v,sc(A,dot(A,v)))
    def simple_proof(Qs):
        baseaxis=[J for _,J in choices if any(J)]
        def dir(q):
            return perpendicular(sub(project(q[-1]),project(q[0])))
        def ordered(q,J):
            return strict_nonnegative(de_sign(q,J)) is not None
        def bound(q,J):
            lo=[dot(project(H),J) for H in q];return min(lo),max(lo)
        def SAT(a,b,J):
            aa,bb=bound(a,J),bound(b,J)
            return aa[1]<bb[0] or bb[1]<aa[0]
        last=None
        for depth in range(3):
            dirs=[dir(q) for q in Qs];wrongOpen=0;badAdj=0;badSep=0;npairs=0
            for i,(q,u) in enumerate(zip(Qs,dirs)):
                bands=baseaxis+[u]
                wrongOpen+=not any(any(J) and (ordered(q,J) or ordered(q,sc(J,-1))) for J in bands)
                for j in range(i+1,len(Qs)):
                    p,v=Qs[j],dirs[j]
                    if j==i+1:
                        assert q[-1]==p[0]
                        tests=baseaxis+[u,v,add(u,v)]
                        badAdj+=not any(any(J) and ((ordered(q,J) and ordered(p,J))or
                             (ordered(q,sc(J,-1)) and ordered(p,sc(J,-1)))) for J in tests)
                    else:
                        npairs+=1
                        delta=perpendicular(sub(project(p[0]),project(q[0])))
                        tests=baseaxis+[u,v,delta,cross(A,u),cross(A,v)]
                        badSep+=not any(any(J) and SAT(q,p,J) for J in tests)
            last=dict(depth=depth,spans=len(Qs),badWithin=wrongOpen,badAdjacent=badAdj,badNonAdjacent=badSep,nonAdjacentChecks=npairs)
            if not wrongOpen+badAdj+badSep:return last
            Qs=[p for q in Qs for p in bisect(q)]
        return last
    simple=simple_proof(Qs) if r['curve']==5734 else None
    order=[sg(dot(N,sub(z,O))) for z in ends];assert order==[0,0]
    endpoints=[]
    for f in b['ordered']:
        Z=V(f['xyz'])
        pd=plane(O,N,Z)
        cells=[]
        for q in Qs:
            pol=[power(v) for v in zip(*(cross(sub(H[:3],sc(Z,H[3])),A) for H in q))]
            g=[]
            for f0 in pol:g=gcd(g,f0)
            cells.append(counts(g))
        # Preserve any equal root at two adjacent cells as a single candidate.
        assert all(x['right']==y['left'] for x,y in zip(cells,cells[1:]))
        roots=None if any(v['all'] for v in cells) else int(cells[0]['left'])+sum(v['inside']+int(v['right']) for v in cells)
        term=[j for j,l in enumerate(r['limits']) if l and V(l['xyz'])==Z]
        endpoints.append({k:v for k,v in f.items() if k!='xyz'} |
                         dict(plane=pd,exactSweptProjectionRoots=roots,projectedCells=cells,matchingOwnLimit=term))
    finPositions=[V(f['xyz']) for f in b['ordered']]
    finiteOrder=[ends.index(Z) if Z in ends else None for Z in finPositions]
    assert r['storedCurveSense'] in ('+','-')
    expectedOrder=[0,1] if r['storedCurveSense']=='+' else [1,0]
    archiveExact=finiteOrder==expectedOrder and all(v['matchingOwnLimit']==[j] for j,v in enumerate(endpoints))
    lims=[{'kind':z['type'],'id':z['id'],'plane':plane(O,N,V(z['xyz']))} if z else None for z in r['limits']]
    out.append(dict(curve=r['curve'],body=b['body'],edge=b['edge'],section=s['section'],spline=s['d'],
                         plane=r['plane']['id'],sweep=s['id'],signedSweepPlaneDotSign=sg(w),
                         limits=lims,terminalChart=end,actualFIN=endpoints,
                         checkedSweepPlaneSplineCells=len(Qs),strictMonotoneProfileWitness=monotone,
                         storedCurveSense=r['storedCurveSense'],actualFINProfileEnds=finiteOrder,
                         assumedCurveSenseVsUOrderControl=finiteOrder==expectedOrder,reverseUOrderControl=finiteOrder==expectedOrder[::-1],
                         bothLiteralsAndFINAgree=archiveExact,piecewiseSimpleProfile=simple,
                         exactSimpleFullProfileBetweenActualFIN=bool(monotone or simple and not any(simple[k] for k in
                           ('badWithin','badAdjacent','badNonAdjacent'))) and finiteOrder==expectedOrder))
print(json.dumps({**h,'rows':out},separators=(',',':')))
