from collections import Counter
from pathlib import Path
import json
import lzma
import sys

S=Path(sys.argv[1])
P=S/'EXP2137/check.py'
exec(compile(P.read_text().split('prior=json.loads',1)[0],str(P),'exec'),globals())
prior=json.loads(lzma.open(S/'EXP2136/proof.json.xz').read())
same=json.loads(lzma.open(S/'EXP2137/proof.json.xz').read())
samePlane={tuple(r[:4])for r in same['typedCases'] if r[5][1]=='PLANE' and r[8][0][1]}
assert len(samePlane)==257
want={(r['source'][0],r['face'],r['edge'],r['fin']):r for r in prior['rows']
      if r['status']=='positiveCoaxialCircleRadius' and not r['exactSavedRadius']}
for k in samePlane: want.pop(k)
assert len(want)==439
source=json.load(sys.stdin)
C=Counter();R={};results=[]
for f in source:
 for a in f.get('rings',[]):
    key=f['h'],a['face'],a['edge'],a['fin']
    if key not in want:continue
    prev=want.pop(key)
    assert prev['source'][4]==f['expanded'] and prev['peer']==a['peer']
    cn=a['geom'];peer=a['peerGeom'];cr=a['ring']
    cls=a['peer'][1]; g=R.setdefault(cls,Counter());g['records']+=1
    O=words(cn['pvec']);A=words(cn['axis'])
    P1=words(peer['pvec']);N=words(peer['normal'] if cls=='PLANE' else peer['axis'])
    X=words(peer['x_axis'])
    start=words(cr['centre'])
    r,=words(cn['radius']);s,=words(cn['sin_half_angle']);c,=words(cn['cos_half_angle'])
    stored,=words(cr['radius'])
    h=dot(sub(start,O),A)
    assert dot(A,A)==1 and add(O,scale(A,h))==start and c>0
    base=dict(key=key,frame=f['expanded'],group=cls,peer=a['peer'],code=f['code'])
    if cls!='PLANE':
        other,=words(peer['radius'])
        if dot(N,N)!=1 or dot(X,X)!=1 or dot(N,X)!=0:
            g['nonUnitOrNonOrthogonalPeer']+=1;results.append(dict(base,status='frameRefused'));continue
        if any(cross(N,A)) or any(cross(sub(P1,O),A)):
            g['notCoaxial']+=1;results.append(dict(base,status='notCoaxial'));continue
    slope=s/c
    if cls=='PLANE':
        if not any(N) or any(cross(N,A)):
            g['notParallelPlane']+=1;results.append(dict(base,status='notParallelPlane'));continue
        h0=dot(sub(P1,O),N)/dot(A,N)
        shared=r+slope*h0
        other_rigid=lambda z:plane(z,P1,N)
        other_direct=other_rigid
    elif cls=='CYLINDER':
        if not slope:
            g['noUniqueAnalyticHeight']+=1;results.append(dict(base,status='sweepConstantRadius'));continue
        h0=(other-r)/slope
        shared=other
        other_rigid=lambda z:standard_cyl(z,P1,N,other)
        other_direct=lambda z:raw_affine(z,P1,raw_affine_rows(N,X),other)
    else:
        rr,=words(peer['sin_half_angle']);ss,=words(peer['cos_half_angle'])
        assert ss>0
        t0=rr/ss
        slope2=t0*dot(A,N)
        intercept=other+t0*dot(sub(O,P1),N)
        if slope2==slope:
            g['noUniqueAnalyticHeight']+=1;results.append(dict(base,status='parallelRadiusLaws',sameIntercept=r==intercept));continue
        h0=(intercept-r)/(slope-slope2)
        shared=r+slope*h0
        assert shared==intercept+slope2*h0
        other_rigid=lambda z:standard_cone(z,P1,N,other,ss,rr)
        other_direct=lambda z:raw_affine(z,P1,raw_affine_rows(N,X),other,ss,rr)
    if shared<=0:
        g['noPositiveRing']+=1;results.append(dict(base,status='nonpositiveBranch'));continue
    Q=add(O,scale(A,h0));U=words(cr['x_axis']);V=cross(A,U)
    assert dot(U,U)==dot(V,V)==1 and dot(U,V)==0
    u,v=scale(U,shared),scale(V,shared)
    assert ring_identity(lambda z:standard_cone(z,O,A,r,c,s),Q,u,v)
    assert ring_identity(other_rigid,Q,u,v) and ring_identity(other_direct,Q,u,v)
    g['uniquePositiveCommonRing']+=1
    g['differentSavedHeight']+=h0!=h
    g['sameSavedRadius']+=stored==shared
    g['bothSavedCentreAndRadius']+=(h0==h and stored==shared)
    requireR=enc(shared)[1];requireCentre=all(enc(z)[1] for z in Q)
    g['sharedRadiusBinary64']+=requireR
    g['sharedCentreBinary64']+=requireCentre
    if h0!=h:
        d=abs(h0-h);e=to_bin(d)
        results.append(dict(base,status='positiveRing',sameHeight=False,sameRadius=stored==shared,
                            deltaHeightBinMetres=e,centreBinary64=requireCentre,radiusBinary64=requireR))
    else:
        results.append(dict(base,status='positiveRing',sameHeight=True,sameRadius=stored==shared,
                            deltaHeightBinMetres=None,centreBinary64=requireCentre,radiusBinary64=requireR))
assert not want and len(results)==439
for r in R.values():C.update(r)
assert not C['bothSavedCentreAndRadius']
print(json.dumps(dict(counts=C,byPeer=R,results=results),sort_keys=True,separators=(',',':')))
