from pathlib import Path
import json
import lzma
import sys

S=Path(sys.argv[1])
P=S/'EXP2137/check.py'
exec(compile(P.read_text().split('prior=json.loads',1)[0],str(P),'exec'),globals())
want={tuple(row['key']):row for row in json.loads(lzma.open(S/'EXP2138/proof.json.xz').read())['results']
      if row['status']=='frameRefused' and row['group']=='CYLINDER'}
assert len(want)==11
out=[]
for f in json.load(sys.stdin):
 for q in f.get('rings',[]):
    k=f['h'],q['face'],q['edge'],q['fin']
    if k not in want: continue
    p=want.pop(k)
    assert p['frame']==f['expanded'] and p['peer']==q['peer'] and p['code']==f['code']
    G,C,T=q['geom'],q['peerGeom'],q['ring']
    O,A=words(G['pvec']),words(G['axis'])
    P,N,X=words(C['pvec']),words(C['axis']),words(C['x_axis'])
    start,U=words(T['centre']),words(T['x_axis'])
    V=cross(A,U)
    r,=words(G['radius']);c,=words(G['cos_half_angle']);s,=words(G['sin_half_angle'])
    r0,=words(C['radius']);rr,=words(T['radius'])
    assert r0>0 and rr>0 and c>0 and s and dot(A,A)==dot(U,U)==dot(V,V)==1 and dot(A,U)==0
    h=dot(sub(start,O),A); assert start==add(O,scale(A,h))
    slope=s/c
    assert r+h*slope>0 and rr!=r+h*slope
    rows=raw_affine_rows(N,X); assert rows and dot(N,N)>0
    forms=[lambda z:standard_cyl(z,P,N,r0),lambda z:raw_affine(z,P,rows,r0)]
    geometric,affine=forms
    full=lambda fun,p,rad:ring_identity(fun,p,scale(U,rad),scale(V,rad))
    centreFromCone=r+h*slope
    g=lambda d:[full(fun,start,d) for fun in forms]
    stored,sameHeight=g(rr),g(centreFromCone)
    # A nonscalar homogeneous transverse quadratic excludes every positive
    # full circle parallel to this plane, independent of centre and height.
    metrics=[lambda a,b:dot(cross(a,N),cross(b,N)),
             lambda a,b:sum(dot(a,v)*dot(b,v) for v in rows[:2])]
    H=[[m(U,U),m(U,V),m(V,V)] for m in metrics]
    anisotropic=[b!=0 or a!=d for a,b,d in H]
    parallel=not any(cross(N,A));coaxial=parallel and not any(cross(sub(P,O),A))
    rcase=dict(key=k,expanded=f['expanded'],code=f['code'],peer=q['peer'],circle=q['circle'],
            axisParallel=parallel,axisCoaxial=coaxial,normalUnit=dot(N,N)==1,
            referenceUnit=dot(X,X)==1,orthogonal=dot(N,X)==0,
            savedRing=stored,coneRingAtSavedCentre=sameHeight,transverseAnisotropy=anisotropic)
    if coaxial:
        assert dot(X,X)==1 and dot(N,X)==0 and dot(N,N)!=1
        hh=(r0-r)/slope
        pt=add(O,scale(A,hh))
        assert full(lambda z:standard_cone(z,O,A,r,c,s),pt,r0)
        assert full(geometric,pt,r0) and not full(affine,pt,r0)
        assert not anisotropic[0] and anisotropic[1]
        Y=cross(N,X); gain=dot(Y,Y)
        assert gain==dot(N,N) and gain!=1
        u,v=add(pt,scale(X,r0)),add(pt,scale(Y,r0))
        assert affine(u)[0]==affine(v)[0]==0 and geometric(u)[0]==0
        assert geometric(v)[0]==r0*r0*dot(N,N)*(gain-1)!=0
        d=abs(hh-h)
        rcase['geometricRing']=dict(sameHeight=d==0,sameRadius=r0==rr,
            axialDisplacementMetres=None if not d else to_bin(d),
            centreBinary64=all(enc(z)[1] for z in pt))
        rcase['affineSecondDirectionInsideGeometricRadius']=gain<1
    else:
        assert not parallel and anisotropic==[True,False]
        m=metrics[1]
        C0=sub(O,P)
        offsets=[m(C0,k) for k in (U,V)]
        slopes=[m(A,k) for k in (U,V)]
        roots={-a/b for a,b in zip(offsets,slopes) if b}
        flatContradiction=any(a and not b for a,b in zip(offsets,slopes))
        item=dict(allHeightsFirstHarmonics=not any(offsets+slopes))
        if flatContradiction or len(roots)>1:
            item.update(result='incompatibleLinearTerms')
        elif len(roots)==1:
            z=next(iter(roots));R=r+slope*z
            assert R<=0 or not full(affine,add(O,scale(A,z)),R)
            item.update(result='noPositiveCircleAtOnlyFirstHarmonicHeight',positiveConeRadius=R>0)
        else:
            item.update(result='unresolvedHeight')
        rcase['obliqueRawAffineHeight']=item
    out.append(rcase)
assert not want and len(out)==11 and sum(row['axisCoaxial'] for row in out)==10
print(json.dumps(out,sort_keys=True,separators=(',',':')))
