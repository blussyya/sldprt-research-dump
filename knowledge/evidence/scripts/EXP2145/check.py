from collections import Counter
from pathlib import Path
import json
import lzma
import sys

S=Path(sys.argv[1])
P=S/'EXP2137/check.py'
exec(compile(P.read_text().split('prior=json.loads',1)[0],str(P),'exec'),globals())
old=json.load(lzma.open(S/'EXP2138/proof.json.xz'))
want={tuple(r['key']):r for r in old['results'] if r['group']=='CYLINDER' and r['status']=='frameRefused'}
assert len(want)==11

def annulus_sample(centre,radial,axial,base,cone,cyl):
    O,A,a,c,s=cone
    P,W,R=cyl
    # The variable square root occurs only in the cone-axis displacement.
    co=sub(add(centre,radial),O)
    p,q=dot(co,A),dot(axial,A)
    v,w=cross(co,A),cross(axial,A)
    assert (a*c+s*p,s*q,dot(w,w))==(F(0),c,F(0))
    assert dot(v,v)==base
    dx=sub(add(centre,radial),P)
    d0=[dot(dx,i) for i in W]
    d1=[dot(axial,i) for i in W]
    assert d0[0]**2+d0[1]**2==R**2 and not (d1[0] or d1[1])
    return True

counts=Counter()
result=[]
for f in json.load(sys.stdin):
 for row in f.get('rings',[]):
    key=(f['h'],row['face'],row['edge'],row['fin'])
    if key not in want:continue
    prev=want.pop(key)
    assert prev['frame']==f['expanded'] and prev['peer']==row['peer']
    cn,cy,cs=row['geom'],row['peerGeom'],row['ring']
    O,A=words(cn['pvec']),words(cn['axis'])
    P,N,X=words(cy['pvec']),words(cy['axis']),words(cy['x_axis'])
    assert dot(A,A)==1 and dot(N,N)>0
    a,=words(cn['radius']);s,=words(cn['sin_half_angle']);c,=words(cn['cos_half_angle'])
    R,=words(cy['radius']);archived,=words(cs['radius'])
    Q=words(cs['centre']);U=words(cs['x_axis']);V=cross(A,U)
    assert c>0 and s and R>0 and dot(U,U)==dot(V,V)==1 and not dot(U,V)
    label=dict(key=key,frame=f['expanded'],peer=row['peer'],code=f['code'],origin=f['group'])
    W=raw_affine_rows(N,X)
    assert W
    if any(cross(N,A)) or any(cross(sub(P,O),A)):
        counts['notCoaxial']+=1;result.append(dict(label,status='noncoaxial'));continue
    assert dot(X,X)==1 and not dot(X,N) and dot(N,N)!=1
    Y=cross(N,X)
    assert not (dot(Y,X) or dot(Y,A) or dot(X,A))
    n2=dot(N,N)
    assert dot(Y,Y)==n2
    hP=dot(sub(P,O),A)
    slope=s/c
    assert P==add(O,scale(A,hP))
    assert dot(X,W[0])==dot(Y,W[1])==1 and not (dot(Y,W[0]) or dot(X,W[1]))
    assert not (dot(A,W[0]) or dot(A,W[1]))
    centre=sub(O,scale(A,a/slope))
    axial=scale(A,1/slope)
    for u,v in ((F(1),F(0)),(F(0),F(1)),(F(3,5),F(4,5)),(F(-12,13),F(5,13))):
        assert u*u+v*v==1
        radial=scale(add(scale(X,u),scale(Y,v)),R)
        base=R*R*(u*u+n2*v*v)
        assert base>0 and annulus_sample(centre,radial,axial,base,(O,A,a,c,s),(P,W,R))
        counts['radicalSamples']+=1
    rbranch='belowAxisLine' if n2<1 else 'aboveAxisLine'
    counts[rbranch]+=1
    h0=dot(sub(Q,O),A)
    assert Q==add(O,scale(A,h0)) and archived==R and a+h0*slope!=archived
    hAxis=(R-a)/slope
    centreAxis=add(O,scale(A,hAxis))
    assert ring_identity(lambda z:standard_cone(z,O,A,a,c,s),centreAxis,scale(U,R),scale(V,R))
    assert ring_identity(lambda z:standard_cyl(z,P,N,R),centreAxis,scale(U,R),scale(V,R))
    assert not ring_identity(lambda z:raw_affine(z,P,W,R),centreAxis,scale(U,R),scale(V,R))
    t=a+h0*slope
    assert t>0
    limits=sorted((R*R,R*R*n2))
    count_at_saved_height=0 if not limits[0]<=t*t<=limits[1] else 2 if t*t in limits else 4
    counts['savedHeight_'+str(count_at_saved_height)]+=1
    counts['coaxial']+=1
    result.append(dict(label,status='rawAffineNonplanarLoop',axisLineIsRing=True,
                        nonUnitAxisSquaredAboveOne=n2>1,archivedRadiusMatchesAxisLine=True,
                        sharedAxisLineRingPoints=2,rawAffineAtSavedHeight=count_at_saved_height))
assert not want and counts['coaxial']==10 and counts['notCoaxial']==1
print(json.dumps(dict(counts=counts,codes=sorted({r['code'] for r in result if r['status']!='noncoaxial'}),
                      origins=Counter(r['origin'] for r in result if r['status']!='noncoaxial'),results=result),
                 sort_keys=True,separators=(',',':')))
