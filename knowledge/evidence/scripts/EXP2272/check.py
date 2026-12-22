from pathlib import Path
import json
import sys
S=Path(sys.argv[1])
p=S/'EXP2192/check.py'
exec(compile(p.read_text().split('exec(compile(Path(__file__)',1)[0],str(p),'exec'),globals())
cohort={r['h']:r for r in json.loads(Path(sys.argv[2]).read_bytes())}
def sq(v):return inner(v,v)
def plus_scaled(O,D,t):return tuple(o+t*d for o,d in zip(O,D))
def radial(P,O,A):
    v=diff(P,O);return plus_scaled(v,A,-inner(v,A)/sq(A))
def compare(P,Y,W):
    d=d2(P,Y)
    return cmp(d,word(W)**2) if W[0]=='positive' else None
def orthogonal(N,X):
    return sq(N)==sq(X)==1 and inner(N,X)==0
def on(G,T):
    O,N=map(F,G['plane'])
    assert sq(N)>0
    return inner(diff(T,O),N)==0
def on_cyl(G,T):
    O,N,X,(R,)=map(F,G['cylinder'])
    assert sq(N)>0 and R>0
    return sq(radial(T,O,N))==R*R

out=[]
for r in json.load(sys.stdin):
    c=cohort[r['h']]
    old,=[x for x in c['targets'] if x[0]==r['edge']]
    assert r['frame']==c['frame'] and r['edgeWord'][0]=='nativeNull'
    sides=r['sides']
    f,=[x for x in sides if x['fin']==old[1]]
    assert [f['face'],f['vertex']]==old[2:4] and f['tolerance'][0]=='positive'
    V=[F(x['finPoint']) for x in sides]; T=list(map(F,r['xyz'])); t=[F(x)[0] for x in r['par']]
    assert None not in t and t[0]!=t[1]
    ordered=[compare(x,y,z['tolerance']) for x,y,z in zip(T,V,sides)]
    reversedV=[compare(x,y,z['tolerance']) for x,y,z in zip(T,V[::-1],sides[::-1])]
    P=dict(h=r['h'],frame=r['frame'],config=c['config'],body=r['body'],edge=r['edge'],edgeWord=r['edgeWord'],
        trim=r['trim'],basis=r['basis'],basisKind=r['basisKind'],sense=[r['trimSense'],r['basisSense']],
        parm=[x[2] for x in r['par']],parameterOrder=cmp(t[1],t[0]),trimXYZsEqual=T[0]==T[1],
        sameVertex=sides[0]['vertex']==sides[1]['vertex'],
        savedTrimMatchesOwnVertex=[x==y for x,y in zip(T,V)],savedTrimMatchesReverseVertex=[x==y for x,y in zip(T,V[::-1])],
        savedTrimVsOwnVertexWord=ordered,savedTrimVsReverseVertexWord=reversedV,
        supports=[{k:x[k] for k in ('fin','face','vertex','point','support','surface','tolerance')} for x in sides])
    pl,=[x for x in sides if x['support']=='PLANE']
    P['planeSavedTrimOnPlane']=[on(pl,x) for x in T]
    out.append(P)
    if r['basisKind']=='LINE':
        cy,=[x for x in sides if x['support']=='CYLINDER']
        O,D=map(F,r['line']); norm=sq(D)
        assert norm>0
        P['exactUnitLineDirection']=norm==1
        pts=[plus_scaled(O,D,z) for z in t]
        P['rawAffineEvaluatedMatchesTrim']=[x==y for x,y in zip(pts,T)]
        P['rawAffineEvaluatedMatchesOwnV']=[x==y for x,y in zip(pts,V)]
        P['rawAffineEndsVsOwnVertexWord']=[compare(x,y,z['tolerance']) for x,y,z in zip(pts,V,sides)]
        P['ownExactLiteralLinePoints']=[not any(cross(diff(x,O),D)) for x in V]
        P['sourceParameterOrderConsistentWithBasisAndTrimSenses']= (t[1]>t[0])==(r['trimSense']==r['basisSense'])
        P['reverseParameterOrderMatchesBothTrimXYZ']=pts[::-1]==T
        P['positiveFinDirectionAgreesWithOrderedEvaluatedSegment']=inner(diff(V[1],V[0]),diff(pts[1],pts[0]))>0
        P['rawEvaluatedEndsOnAxisLineCylinder']=[on_cyl(cy,x) for x in pts]
        P['rawEvaluatedEndsOnPlane']=[on(pl,x) for x in pts]
        P['wholeLiteralAffineSegmentOnPlane']=all(on(pl,x) for x in pts)
        C,N,X,(radius,)=map(F,cy['cylinder'])
        P['cylinderFrameExactUnitOrthogonal']=orthogonal(N,X)
        P['wholeLiteralAffineSegmentOnAxisLineCylinder']=all(on_cyl(cy,x) for x in pts) and not any(cross(D,N))
        B0,B1=sqrt_iv(norm)
        hi=[]
        for w,Y,f in zip(t,V,sides):
            if f['tolerance'][0]!='positive':hi.append(None);continue
            d=Q(0)
            for a,b,y in zip(O,D,Y):
                l,h=sorted((a+w*b/B0-y,a+w*b/B1-y))
                d+=max(l*l,h*h)
            hi.append(d<word(f['tolerance'])**2)
        P['symbolicallyUnitLineEndsBelowOwnVertexWord']=hi
    elif r['basisKind']=='CIRCLE':
        M,N,X,(radius,)=map(F,r['circle'])
        P['exactCircleFrame']=orthogonal(N,X)
        P['savedTrimPointsOnCircle']=[inner(diff(x,M),N)==0 and sq(diff(x,M))==radius**2 for x in T]
        P['actualVertexPointsOnCircle']=[inner(diff(x,M),N)==0 and sq(diff(x,M))==radius**2 for x in V]
        P['wholeCircleOnPeerPlane']=not any(cross(N,F(pl['plane'][1]))) and on(pl,M)
        cy,=[x for x in sides if x['support']=='CYLINDER']
        O,A,C,(R,)=map(F,cy['cylinder'])
        P['cylinderFrameExactUnitOrthogonal']=orthogonal(A,C)
        P['wholeCircleOnAxisLineCylinder']=not any(cross(A,N)) and not any(radial(M,O,A)) and radius==R
        P['turnNotInferredFromCoincidentEnds']=True
    else:
        assert r['basisKind']=='INTERSECTION'
        P['declaredBasisSupportLinks']=r['peerBasisSupportFields']
        P['basisLinksMatchActualFinFaces']=set(map(tuple,r['peerBasisSupportFields']))=={(x['surface'],x['support']) for x in sides}
        ((other,Oraw),)=r['basisPlane'];O,N=map(F,Oraw);A,B=map(F,pl['plane']);gap=inner(diff(O,A),B)
        parallel=not any(cross(N,B))
        P['basisPlaneVsPeerPlane']=dict(basis=other,peer=pl['surface'],parallel=parallel,samePlane=parallel and not gap,
            parallelDistanceMetreBin=floorbin(gap*gap/sq(B)) if parallel and gap else None)
        P['parameterLawNotAdmitted']=True
assert len(out)==9
print(json.dumps(out,sort_keys=True,separators=(',',':')))
