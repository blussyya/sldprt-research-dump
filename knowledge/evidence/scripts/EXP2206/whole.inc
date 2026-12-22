from functools import cache

Cfirst,Cleft,Cright=P
plane,=[f for f in row['sides'] if 'input' in f]
p0=plane['input']
assert not any(p0['flags']) and not h['uv']['rational'] and not h['uv']['periodic']
assert plane['points']==peer['points'][::-1] and plane['vertexWords']==peer['vertexWords'][::-1]
V=list(map(F,p0['fin'])); assert V==[F(q) for q in h['fin']][::-1]
D=diff(V[1],V[0]); DD=inner(D,D); assert DD>0
AA,uvplane,(O,N,X,Y,J)=plane_inputs(p0);assert X==J
pl,ph=[F(t)[0] for t in p0['p']]
assert pl<ph
D0=word(row['edgeWord'])
PF={Q(0),Q(1)}
for q,m in Counter(AA[2]).items():
    if pl<q<ph:
        assert m<=AA[0];PF.add((q-pl)/(ph-pl))
PF=sorted(PF)

def actual_plane(t):
    u,v=uvplane(pl+t*(ph-pl))
    return (*(o+u*x+v*y for o,x,y in zip(O,X,Y)),Q(1))

PC=controls_for(actual_plane,PF,AA[0]);assert all(progress_positive(p,D) for p in PC)
PP=[(p,q,C,None) for p,q,C in zip(PF,PF[1:],PC)]

def r(t):return (hi-t)/(hi-lo)

# The two math extensions are candidates only within their own actual support cells.
BP=sorted([(r(v),r(u),C[::-1],branch) for u,v,C,branch in [
    (cut[0],cut[1],Cfirst,None),(cut[1],lA,Cleft,None),(rA,hi,Cright,None),
    (lA,rA,extend[0],Ls[1]),(lA,rA,extend[1],Rs[1])]],key=lambda q:(q[0],q[1],q[3] or 0))
assert all(progress_positive(q,D) for _,_,q,_ in BP)
assert derivative_test(Cleft)['negative'] and derivative_test(Cright)['negative']
assert all(derivative_test(C)['negative'] for C in extend)


def projection(P):return inner(P[:3],D)/P[3]

def power(A):
    d=len(A)-1
    return tuple(sum(A[i]*comb(d,i)*comb(d-i,j-i)*(-1)**(j-i) for i in range(j+1)) for j in range(d+1))

def hpoly(A,t):
    x=Q(0)
    for v in reversed(A):x=x*t+v
    return x


def on_actual_peer(t):
    u=hi-t*(hi-lo)
    return hym(G,*uv(u))


def project_factory(P,peerflag):
    Z=[(p,q,branch,power([inner(h[:3],D) for h in C]),power([h[3] for h in C])) for p,q,C,branch in P]
    def proj(t):
        for a,b,k,A,B in Z:
            if not a<=t<=b:continue
            if k is not None and slots(hi-t*(hi-lo))[1]!=k:continue
            u=(t-a)/(b-a);w=hpoly(B,u);assert w>0
            return hpoly(A,u)/w
        raise AssertionError('uncovered parameter')
    for a,b,C,k in P:
        for f in (Q(0),Q(1,11),Q(3,11),Q(1)):
            t=a+(b-a)*f
            if k is not None and slots(hi-t*(hi-lo))[1]!=k:continue
            actual=on_actual_peer(t) if peerflag else actual_plane(t)
            assert projection(exact_polynomial(C,f))==proj(t)==projection(actual)
    return proj


def factory(P,peerflag):
    query=project_factory(P,peerflag);y0,y1=query(Q(0)),query(Q(1));assert y0<y1
    @cache
    def inverse(q):
        if q==0:return Q(0),Q(0)
        if q==1:return Q(1),Q(1)
        v=y0+q*(y1-y0);a,b=Q(0),Q(1)
        for _ in range(25):
            m=(a+b)/2;z=query(m)
            if z==v:return m,m
            if z<v:a=m
            else:b=m
        assert query(a)<=v<=query(b)
        return a,b
    def perp(c):
        p=projection(c)/DD
        return tuple(u/c[3]-p*x for u,x in zip(c[:3],D))
    @cache
    def bounds(a,b):
        l=inverse(a)[0];h=inverse(b)[1];states=[]
        for u,v,C,_ in P:
            p,q=max(l,u),min(h,v)
            if p>q:continue
            R=restrict(C,(p-u)/(v-u),(q-u)/(v-u))
            assert all(z[3]>0 for z in R)
            states.extend(perp(z) for z in R)
        assert states
        return tuple((min(q),max(q)) for q in zip(*states))
    return (y0,y1),bounds,inverse

F0,A,i0=factory(PP,False);F1,B,i1=factory(BP,True)

def linear(y,t):return y[0]+t*(y[1]-y[0])
def squares(l,h):return ((min(l*l,h*h) if l*h>0 else Q(0)),max(l*l,h*h))

def distance(a,b):
    S=sorted([linear(F0,a)-linear(F1,a),linear(F0,b)-linear(F1,b)])
    R=squares(*S)
    out=[R[0]/DD,R[1]/DD]
    for x,y in zip(A(a,b),B(a,b)):
        p,q=squares(x[0]-y[1],x[1]-y[0]);out[0]+=p;out[1]+=q
    return out

stack=[(Q(0),Q(1),0)];upper=Q(0);ok=0;seen=0;unproved=0;maxDepth=0;bad=None
while stack:
    a,b,k=stack.pop();seen+=1
    l,h=distance(a,b)
    if h<D0*D0:
        ok+=1;upper=max(upper,h);maxDepth=max(maxDepth,k);continue
    m=(a+b)/2;lo2,hi2=distance(m,m)
    if lo2>D0*D0:
        bad=dict(fraction=str(m),lowerDistancePicometres=isqrt(lo2.numerator*10**24//lo2.denominator));break
    if k>=13:unproved+=1
    else:stack.extend(((m,b,k+1),(a,m,k+1)))

out=dict(edge=row['edge'],source=row['hash'],frame=row['frame'],planePieces=len(PP),copiedPeerAlternatives=len(BP),
         hasIrrationalPeerKnot=True,monotonePlaneProgress=True,monotonePeerProgress=True,progressIntervals=ok,
         maxDepth=maxDepth,checkedIntervals=seen,unprovedIntervals=unproved,unprocessedIntervals=len(stack)+int(bad is not None),failedPointAt=bad)
out['allIntervalsBelowEdgeWord']=not unproved and bad is None
if out['allIntervalsBelowEdgeWord']:out['upperDistancePicometreCeiling']=isqrt(upper.numerator*10**24//upper.denominator)+1
else:
    q=Q(bad['fraction'])
    a,b=i1(q);t=(a+b)/2
    P0=on_actual_peer(t);P=tuple(v/P0[3] for v in P0[:3])
    val=inner(diff(P,O),N);planeGap=val*val/inner(N,N)
    out['literalPeerPoint']={'parameterFraction':str(t),'distanceToWholePlaneVsEdgeWord':cmp(planeGap,D0**2),
                             'planeGapLowerPicometres':isqrt(planeGap.numerator*10**24//planeGap.denominator)}
    # Compare one actual peer point to all positions of the saved planar affine curve.
    phi=[]
    for u,v,C,_ in PP:
        assert all(w[3]==1 for w in C)
        T=[tuple(w[k]-P[k] for k in range(3)) for w in C];K=[]
        for k in range(3):
            V0=[w[k] for w in T];K.append(product(V0,V0))
        phi.append((u,v,[(sum(z),) for z in zip(*K)],0))
    lower_leaf=[];pending=0;near=None
    while phi:
        a,b,C,k=phi.pop();R=[w[0] for w in C]
        if min(R)>D0**2:lower_leaf.append(min(R));continue
        c=(a+b)/2;x=exact_polynomial(C,Q(1,2))[0]
        if x<D0**2:
            assert x==d2(tuple(actual_plane(c)[:3]),P)
            near={'parameterFraction':str(c),'upperDistancePicometres':isqrt(x.numerator*10**24//x.denominator)+1};break
        if k==16:pending+=1;continue
        L,R=split(C);phi.extend(((c,b,R,k+1),(a,c,L,k+1)))
    if near:out['literalPeerPoint']['closerPlanarWitness']=near
    elif not pending:
        z=min(lower_leaf)
        lower_pm=isqrt(z.numerator*10**24//z.denominator)
        out['literalPeerPoint']['wholePlanarTraceLowerPicometres']=lower_pm
        U=F(p0['C']);assert len(U)%2==0 and inner(N,X)==0
        uv_abs=[max(map(abs,U[k::2])) for k in range(2)]
        shift=Q(0)
        for m,E in zip(uv_abs,(X,Y)):
            l,h=sqrt_iv(inner(E,E));shift+=m*max(abs(l-1),abs(h-1))
        assert Q(lower_pm,10**12)-shift>D0
        shift_pm=shift*10**12;small=Q(lower_pm)-shift_pm
        out['literalPeerPoint']['wholeUnitPlanarTraceLowerPicometres']=small.numerator//small.denominator
        out['literalPeerPoint']['strictUnderBothTestedPlaneCharts']=z>(D0+shift)**2
        fm=shift*10**15
        out['literalPeerPoint']['maxChartDisplacementFemtometreCeiling']=-((-fm.numerator)//fm.denominator)
    else:out['literalPeerPoint']['unresolvedPlanarPieces']=pending
print(json.dumps(out,sort_keys=True,separators=(',',':')))
