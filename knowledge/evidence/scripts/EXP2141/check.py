from collections import Counter
from math import isqrt
from pathlib import Path
import json
import lzma
import sys

S=Path(sys.argv[1])
P=S/'EXP2137/check.py'
exec(compile(P.read_text().split('prior=json.loads',1)[0],str(P),'exec'),globals())
old=json.load(lzma.open(S/'EXP2138/proof.json.xz'))
want={tuple(r['key']):r for r in old['results'] if r['group']=='CYLINDER' and r['status']=='notCoaxial'}
assert len(want)==21

def sqrt_bounds(q,bits=256):
    u=1<<bits
    t=isqrt((q.numerator*u*u)//q.denominator)
    a,b=F(t,u),F(t+1,u)
    assert a*a<=q<b*b
    return a,a if a*a==q else b

def pair_value(o,b,t,k2,rows,r):
    v,w=[dot(sub(b,o),i) for i in rows],[dot(t,i) for i in rows]
    return v[0]**2+v[1]**2+k2*(w[0]**2+w[1]**2)-r*r,2*(v[0]*w[0]+v[1]*w[1])

results=[]
C=Counter()
source=json.load(sys.stdin)
for f in source:
 for r in f.get('rings',[]):
    key=(f['h'],r['face'],r['edge'],r['fin'])
    if key not in want:continue
    prv=want.pop(key)
    assert prv['frame']==f['expanded'] and prv['peer']==r['peer'] and prv['code']==f['code']
    cn,cy,cs=r['geom'],r['peerGeom'],r['ring']
    O,A=words(cn['pvec']),words(cn['axis'])
    P,N,X=words(cy['pvec']),words(cy['axis']),words(cy['x_axis'])
    assert N in (A,scale(A,-1)) and dot(N,N)==dot(A,A)==dot(X,X)==1 and not dot(N,X)
    Q=words(cs['centre']); U=words(cs['x_axis']);V=cross(A,U)
    assert dot(U,U)==dot(V,V)==1 and not dot(U,V)
    a,=words(cn['radius']);s,=words(cn['sin_half_angle']);c,=words(cn['cos_half_angle'])
    R,=words(cy['radius']);archived,=words(cs['radius'])
    assert c>0 and s and R>0
    slope=s/c
    C['forwardCylinderAxis']+=N==A
    C['positiveConeSlope']+=slope>0
    H=dot(sub(Q,O),A)
    assert Q==add(O,scale(A,H))
    savedT=a+slope*H
    assert savedT>0 and archived>0 and savedT!=archived
    assert not ring_identity(lambda z:standard_cone(z,O,A,a,c,s),Q,scale(U,archived),scale(V,archived))
    D=sub(sub(P,O),scale(A,dot(sub(P,O),A)))
    B=cross(A,D);d2=dot(D,D)
    assert d2>0 and d2==dot(B,B) and not (dot(A,D) or dot(A,B) or dot(D,B))
    # With q=(t²+d²-R²)/(2d²), both radical branches have the same XY norm.
    b0=(d2-R*R)/(2*d2);b2=1/(2*d2)
    assert (d2*(1-2*b0),d2*(1/d2-2*b2))==(R*R,F(0))
    def terms(t):
        proj=b0+b2*t*t
        return proj,t*t/d2-proj*proj
    dlo,dhi=sqrt_bounds(d2)
    lower=max(F(0),dlo-R,R-dhi)
    lower_upper=max(abs(dlo-R),abs(dhi-R))
    upper=R+dlo
    assert 0<=lower<=lower_upper<upper
    basis=raw_affine_rows(N,X)
    for frac in (F(1,4),F(1,2),F(3,4)):
        t=lower_upper+frac*(upper-lower_upper)
        h=(t-a)/slope
        q,k2=terms(t)
        assert k2>0
        M=add(add(O,scale(A,h)),scale(D,q))
        w=sub(M,P);wu=cross(w,N);bu=cross(B,N)
        assert dot(wu,wu)+k2*dot(bu,bu)==R*R and not dot(wu,bu)
        assert pair_value(P,M,B,k2,basis,R)==(F(0),F(0))
        w=sub(M,O);wu=cross(w,A);bu=cross(B,A)
        assert (a*c+s*dot(w,A))==c*t>0 and not dot(B,A)
        assert c*c*(dot(wu,wu)+k2*dot(bu,bu))==(c*t)**2 and not dot(wu,bu)
        C['interiorRationalRadiusControls']+=1
    top=2*(R+dhi)
    assert terms(top)[1]<0
    C['outerRefusals']+=1
    if lower>0:
        assert terms(lower/2)[1]<0
        C['innerRefusals']+=1
    raw_height_status=('two' if terms(savedT)[1]>0 else 'tangent' if not terms(savedT)[1] else 'empty')
    C['savedHeight_'+raw_height_status]+=1
    C['closedPositiveCurve' if d2!=R*R else 'missingApexFromPositiveNappe']+=1
    C['records']+=1
    results.append(dict(key=key,frame=f['expanded'],peer=r['peer'],code=f['code'],origin=f['group'],
                        closedPositiveCurve=d2!=R*R,savedHeight=raw_height_status,
                        twoFrameModelsAgree=True,nonplanar=True))
assert not want and C['records']==21
print(json.dumps(dict(counts=C,saveCodes=sorted({r['code'] for r in results}),
                      origins=Counter(r['origin'] for r in results),results=results),
                 separators=(',',':'),sort_keys=True))
