from pathlib import Path
from math import factorial,isqrt
import json
import sys

S=Path(sys.argv[1])
p=S/'EXP2192/check.py'
exec(compile(p.read_text().split('exec(compile(Path(__file__)',1)[0],str(p),'exec'),globals())
d=Path(sys.argv[2]).parent
p=d/'logical.inc'
exec(compile(p.read_text(),str(p),'exec'),globals())
p=S/'EXP1844/check.py'
s=p.read_text()
def funcs():
    text=s[s.index('def add(A,B):'):s.index('def norm_bands(d):')]
    text=text.replace('n=127','n=31 if abs(u)<=1 else 63 if abs(u)<=4 else 95 if abs(u)<=12 else 127')
    text=text.replace('range(64)','range((n+1)//2)').replace('Q(2)**-192','Q(2)**-100')
    return text
exec(compile(funcs(),str(p),'exec'),globals())

r,=json.load(sys.stdin)
prior=json.loads(Path(sys.argv[2]).read_bytes())
assert (r['hash'],r['frame'],r['edge'])==(prior['h'],prior['frame'],prior['prior']['edge'])
p,=[f for f in r['sides'] if f['kind']=='B_SURFACE']
c,=[f for f in r['sides'] if f['kind']=='CYLINDER']
assert (p['fin'],c['fin'],p['trim'])==tuple(prior['prior'][k] for k in ('fin','peer','trim'))
assert p['points']==c['points'][::-1] and p['vertices']==c['vertices'][::-1] and p['vertexWords']==c['vertexWords'][::-1]
s=p['peerInput'];t=c['input']
a0=s['grid']
axis_rows=[logical_axis(a) for a in a0['axis']]
assert [k for k,(_,m) in zip('uv',axis_rows) if m['tailIndices']]==['v'] and shape(a0)==('declaredKnotLayout',None)
err,G=shape(dict(a0,axis=[a for a,m in axis_rows]));assert err is None and G
A,U=curve(s['uv'])
assert t['flags']==[False,False] and not s['uv']['periodic'] and not s['uv']['rational']
B,V=curve(dict(d=t['n'][0],dim=t['n'][1],n=t['n'][2],mult=t['M'],c=t['C'],knots=t['K'],rational=False))
a,b=[[F(x)[0] for x in q] for q in (s['par'],t['p'])]
assert A[0]==B[0]==1
assert all(L[3][0]<=min(q)<max(q)<=L[3][1] and not any(min(q)<k<max(q) for k in L[2]) for L,q in ((A,a),(B,b)))
uv=[U(q) for q in a]
assert all(max(K[k],O0[0],E0[0])<=v<=min(K[n],O0[1],E0[1]) for x in uv for v,(k,n,K,O0,E0) in zip(x,G[0]))
P=[eval_grid(G,*x) for x in uv]
assert all(z==eval_grid(G,*x,alternate=True)==direct(G,*x) for z,x in zip(P,uv))
fp=[F(x) for x in s['fin']];fc=[F(x) for x in t['fin']];assert fp==fc[::-1]
tp=[F(x) for x in s['trim']];tc=[F(x) for x in t['xyz']]
vertex=[word(z) for z in p['vertexWords']];edge=word(r['edgeWord'])
def control(X,Y,W):
    return [[dict(vsWord=cmp(d2(x,v),w*w),distanceMetresBin=floorbin(d2(x,v)) if x!=v else None)
             for v,w in zip(Y,W)] for x in X]
sp_result=control(P,fp,vertex)
assert [P[j]==tp[j] for j in range(2)]==prior['prior']['savedTrimExact']
assert [P[j]==fp[j] for j in range(2)]==prior['prior']['unchangedFinExact']
O,N,X=map(F,t['cylinder']);R,=F(t['radius']);Y=cross(N,X)
assert inner(N,N)>0 and inner(X,X)>0 and inner(Y,Y)>0 and R>0
frame=inner(N,N)==inner(X,X)==1 and inner(N,X)==0
ang=[V(q) for q in b]
def state(d,w):
    return 'below' if d[1]<w*w else 'above' if d[0]>w*w else 'inconclusive'
Cb=[]
if frame and all(abs(x[0])<=16 for x in ang):
    Bx=[point_boxes(u,v,O,N,X,Y,R) for u,v in ang]
    Cb=[[state(box_dist2(T,Q0),W) for Q0,W in zip(fc,vertex[::-1])] for T in Bx]
else:
    Bx=[]
def box_gap(E0,Q0):
    return box_dist2(E0,Q0)
radial=[]
for v in P:
    D=diff(v,O);rho2=inner(D,D)-inner(D,N)**2/inner(N,N)
    verdict=rho2>(R+edge)**2 or R>edge and rho2<(R-edge)**2
    radial.append(verdict)
out=dict(h=r['hash'],frame=r['frame'],config=prior['config'],edge=r['edge'],edgeWord=r['edgeWord'],
   splineFin=p['fin'],cylinderFin=c['fin'],faces=[p['face'],c['face']],surfaces=[p['surface'],c['surface']],
   finVertices=[p['vertices'],c['vertices']],faceWords=[p['faceWord'],c['faceWord']],vertexWords=p['vertexWords'],
   splineTrimAndSPPrecision=[p['trimPrecision'],p['spPrecision']],cylinderTrimAndSPPrecision=[c['trimPrecision'],c['spPrecision']],
   senses=[[q['finSense'],q['trimSense'],q['spSense']] for q in (p,c)],positiveUnitCylinder=frame,
   pcurveIntervals=[[str(x) for x in a],[str(x) for x in b]],splineExactSaved=[x==y for x,y in zip(P,tp)],
   splineEvaluatedToVertexWordMatrix=sp_result,splineSavedTrimToVertexWordMatrix=control(tp,fp,vertex),
   cylinderSavedTrimToVertexWordMatrix=control(tc,fc,vertex[::-1]),cylinderEvaluatedToVertexWordMatrix=Cb,
   splineEndsOutsideEntireGeometricCylinderByEdgeWord=radial,
   splineToCylinderTrimEndpointWordMatrix=[[state(box_gap(E0,Q0),edge) for E0 in Bx] for Q0 in P],
   paddedAxes=[m for _,m in axis_rows],cylinderConstantUV=[ang[0][i]==ang[1][i] for i in (0,1)])

p=S/'EXP2192/curve_bound.inc'
exec(compile(p.read_text(),str(p),'exec'),globals())
from functools import cache

def pair_whole():
    assert frame and all(abs(q[0])<=16 for q in ang)
    assert [sp_result[i][i]['vsWord'] for i in range(2)]==[-1,-1]
    assert [sp_result[i][1-i]['vsWord'] for i in range(2)]==[1,1]
    assert Cb==[['below','above'],['above','below']]
    Q0,Q1=uv
    cuts={Q(0),Q(1)}
    for i,(d,n,K,_,_) in enumerate(G[0]):
        l,h=sorted((Q0[i],Q1[i]))
        if l<h:
            for k in set(K):
                if K[d]<k<K[n] and l<=k<=h:
                    assert K.count(k)<=d
                if l<k<h:
                    t=(k-Q0[i])/(Q1[i]-Q0[i]);assert U(a[0]+t*(a[1]-a[0]))[i]==k
                    cuts.add(t)
    cuts=sorted(cuts)
    deg=sum(D[0] for D in G[0])
    affine=lambda l,r,t:l+t*(r-l)
    def Sp(t):
        return hym(G,*U(affine(*a,t)))
    alpha=ang[0][0]-ang[1][0]
    @cache
    def Cy(t):
        u,v=V(affine(*b,1-t))
        iv=point_boxes(u,v,O,N,X,Y,R)
        return [(Q((lo*2**150).__floor__(),2**150),Q((hi*2**150).__ceil__(),2**150)) for lo,hi in iv]
    controls=[]
    for i in range(1,8):
        t=Q(i,8);Z=Sp(t);v=tuple(r/Z[3] for r in Z[:3]);D=box_dist2(Cy(t),v)
        if D[0]>edge**2:
            lo=isqrt(D[0].numerator*10**24//D[0].denominator)
            assert Q(lo*lo,10**24)<=D[0]
            D0=diff(v,O);rho2=inner(D0,D0)-inner(D0,N)**2
            rho_lo,rho_hi=sqrt_iv(rho2)
            L=max(Q(0),rho_lo-R,R-rho_hi)
            controls.append(dict(fraction=str(t),certifiedLowerPicometres=lo,
                entireCylinderLowerPicometres=(L*10**12).__floor__(),
                excludesEntireCylinder=L>edge))
    assert len(controls)==4 and not any(x['excludesEntireCylinder'] for x in controls)
    return dict(occupiedSplinePieces=len(cuts)-1,homogeneousPullbackDegreeUpper=deg,
        wholeBelowStoredEdgeWord=False,strictFailingProposedPairs=controls,wholeDirectedExclusion=False)
out['wholeAffineFractionCorrespondence']=pair_whole()
old=json.loads((d/'prior.json').read_bytes())
assert out==old

def peer_coverage(fractions=None):
    assert frame and a[0]!=a[1] and b[0]!=b[1] and all(abs(uv[0])<=16 for uv in ang)
    x0,z0=ang[0];x1,z1=ang[1];dx=x1-x0;dz=z1-z0
    assert dz
    @cache
    def near(t):
        return point_boxes(x0+t*dx,z0+t*dz,O,N,X,Y,R)
    def box_on_interval(l,h):
        t=(l+h)/2
        r=(h-l)/2
        # Component-wise derivative bound, in metres per unit trim fraction.
        L=[abs(dz*n)+R*abs(dx)*(abs(x)+abs(y)) for n,x,y in zip(N,X,Y)]
        return [(a-r*c,b+r*c) for (a,b),c in zip(near(t),L)]
    def pcm(w):
        return isqrt(w.numerator*10**24//w.denominator)
    results=[]
    if fractions is None:
        fractions=[item['fraction'] for item in out['wholeAffineFractionCorrespondence']['strictFailingProposedPairs']]
        prior_order_control=True
    else:
        prior_order_control=False
    for fraction in fractions:
        f=Q(fraction);par=a[0]+f*(a[1]-a[0]);k=U(par)
        P=eval_grid(G,*k)
        assert P==direct(G,*k)==eval_grid(G,*k,alternate=True)
        z=inner(diff(P,O),N)
        L,H=sorted(((z-edge-z0)/dz,(z+edge-z0)/dz))
        l=max(Q(0),L);h=min(Q(1),H)
        result=dict(splineFraction=str(f),axialCutsEntireInterval=l>h,
            axialWindowFractionWidth=str(max(Q(0),h-l)),strictOutsideClippedAxialWindow=True)
        results.append(result)
        if l>h:
            result['status']='axial slab excludes entire finite trim'
            continue
        t0=min(h,max(l,(z-z0)/dz))
        queue=[(l,h,0)];excluded=0;unresolved=0;found=None;least=None
        for t in [t0,(l+h)/2,l,h]:
            D=box_dist2(near(t),P)
            if D[1]<edge**2:
                found=(t,D);break
        while not found and queue:
            lo,hi,depth=queue.pop();t=(lo+hi)/2
            R0=box_dist2(box_on_interval(lo,hi),P)[0]
            if R0>edge**2:
                excluded+=1
                least=R0 if least is None else min(least,R0)
                continue
            D=box_dist2(near(t),P)
            if D[1]<edge**2:
                found=(t,D);break
            if lo==hi or depth==8:
                unresolved+=1
            else:
                queue.extend(((lo,t,depth+1),(t,hi,depth+1)))
        if found:
            t,D=found
            assert 0<=t<=1 and l<=t<=h
            result.update(status='actual finite cylindrical point strictly below word',targetFraction=str(t),atExactMatchedAxialCoordinate=(z0+t*dz==z),
                distanceLowerPicometres=pcm(D[0]),distanceUpperPicometres=pcm(D[1])+1)
        else:
            result.update(status='whole finite trim excluded' if not unresolved else 'clipped interval unresolved',
                excludedSubintervals=excluded,unresolvedSubintervals=unresolved,
                minimumExcludedLowerPicometres=pcm(least) if least else None)
    found=[Q(r['targetFraction']) for r in results if 'targetFraction' in r]
    if prior_order_control:
        assert len(found)==4 and all(a>b for a,b in zip(found,found[1:]))
    return results

out['directedSplineWitnessesVsActualCylinder']=peer_coverage()

previous=json.loads((d/'directed-prior.json').read_bytes())
assert out==previous
C=previous['directedSplineWitnessesVsActualCylinder']
anchors=[(Q(0),Q(1)),*((Q(x['splineFraction']),Q(x['targetFraction'])) for x in C),(Q(1),Q(0))]
assert all(a<b and u>v for (a,u),(b,v) in zip(anchors,anchors[1:]))
def target(f):
    for (x,a0),(y,b0) in zip(anchors,anchors[1:]):
        if x<=f<=y:return a0+(b0-a0)*(f-x)/(y-x)
    raise AssertionError(f)
tests={Q(i,8):'uniform fixed probe' for i in range(9)}
for i,(degree,n,K,_,_) in enumerate(G[0]):
    l,h=[uv[j][i] for j in range(2)]
    for k in set(K):
        if min(l,h)<k<max(l,h):
            assert K.count(k)<=degree
            f=(k-l)/(h-l);assert U(a[0]+f*(a[1]-a[0]))[i]==k
            tests[f]='literal support knot crossing'
rows=[]
for f,kind in sorted(tests.items()):
    T=target(f)
    assert 0<=f<=1 and 0<=T<=1
    x=U(a[0]+f*(a[1]-a[0]));P=eval_grid(G,*x)
    assert P==eval_grid(G,*x,alternate=True)==direct(G,*x)
    u,v=V(b[0]+T*(b[1]-b[0]));assert frame and abs(u)<=16
    D=box_dist2(point_boxes(u,v,O,N,X,Y,R),P)
    lo=isqrt(D[0].numerator*10**24//D[0].denominator)
    hi=isqrt(D[1].numerator*10**24//D[1].denominator)+1
    rows.append(dict(splineFraction=str(f),cylinderFraction=str(T),kind=kind,
        lowerPicometres=lo,upperPicometres=hi,wordComparison=state(D,edge)))
out['piecewiseAffineAnchorTest']=dict(anchors=[[str(x),str(y)] for x,y in anchors],tests=rows)
assert all(r['wordComparison']=='below' for r in rows if (Q(r['splineFraction']),Q(r['cylinderFraction'])) in anchors)
assert any(r['wordComparison']=='above' for r in rows)
anchor_prior=json.loads((d/'anchor-prior.json').read_bytes())
assert out==anchor_prior
fractions=[r['splineFraction'] for r in out['piecewiseAffineAnchorTest']['tests']
    if r['kind']=='literal support knot crossing' and r['wordComparison']=='above']
assert len(fractions)==4
checks=peer_coverage(fractions)
found=[Q(q['targetFraction']) for q in checks if 'targetFraction' in q]
out['directedKnotWitnessesVsActualCylinder']=dict(rows=checks,
    allFourHaveFiniteBelowWord=len(found)==4,
    fourChosenFractionsStrictOppositeOrder=len(found)==4 and all(a>b for a,b in zip(found,found[1:])))
print(json.dumps(out,sort_keys=True,separators=(',',':')))
