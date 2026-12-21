from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

S=Path(sys.argv[1])
p=S/'EXP2156/check.py'
exec(compile(p.read_text().split('counts=Counter()',1)[0],str(p),'exec'),globals())
prior=json.load(lzma.open(S/'EXP2176/proof.json.xz'))
selected={(r['h'],r['edge']):r for r in prior['results']
          if r['status']=='tested' and not r['miterControl'] and r['actualGeometricPointMembership']==[True,True]}
assert len(selected)==3
counts=Counter()
out=[];shapes=set()
def exponent(q):
    assert q>0
    k=q.numerator.bit_length()-q.denominator.bit_length()
    while F(2)**k>q:k-=1
    while F(2)**(k+1)<=q:k+=1
    return k
for z in json.load(sys.stdin):
 for r in z['rims']:
    key=(z['h'],r['edge'])
    if key not in selected:continue
    prev=selected.pop(key)
    assert prev['frame']==z['expanded'] and prev['stream']==z['stream'] and prev['ellipse']==r['ellipse']
    u,w=r['uses'];a,b=u['surface'],w['surface']
    assert a['type']==b['type']=='CYLINDER'
    P,Q=v(a,'pvec'),v(b,'pvec')
    A,B=v(a,'axis'),v(b,'axis')
    assert ortho(A,v(a,'x_axis')) and ortho(B,v(b,'x_axis')) and not dot(A,B)
    T=cross(A,B)
    assert sq(T)==1 and not dot(A,T) and not dot(B,T)
    H=sub(Q,P);P0=add(P,mul(A,dot(H,A)));Q0=sub(Q,mul(B,dot(H,B)))
    h=dot(sub(Q0,P0),T)
    assert h!=0 and Q0==add(P0,mul(T,h))
    ra,=v(a,'radius');rb,=v(b,'radius')
    assert ra>0 and rb>0 and ra!=rb
    A0,A1=-ra,ra
    B0,B1=h-rb,h+rb
    lo,hi=max(A0,B0),min(A1,B1)
    assert lo<hi
    a0,a1=ra*ra-lo*lo,ra*ra-hi*hi
    b0,b1=rb*rb-(lo-h)**2,rb*rb-(hi-h)**2
    assert all(q>=0 for q in (a0,a1,b0,b1)) and (not a0 or not b0) and (not a1 or not b1)
    if not a0 and not a1 and b0>0 and b1>0:
        status='twoComponentsSignA'
    elif not b0 and not b1 and a0>0 and a1>0:
        status='twoComponentsSignB'
    elif (not a0 and b0>0 and a1>0 and not b1) or (a0>0 and not b0 and not a1 and b1>0):
        status='oneFourBranchComponent'
    else:status='sharedBoundaryDegeneracy'
    for c in (F(1,5),F(1,2),F(4,5)):
        z0=lo+c*(hi-lo)
        x2=rb*rb-(z0-h)**2;y2=ra*ra-z0*z0
        assert x2>0 and y2>0
        assert y2+z0*z0==ra*ra and x2+(z0-h)**2==rb*rb
        counts['interiorExactBranchSquareControls']+=1
    rawPoints=[[F(struct.unpack('>d',bytes.fromhex(q))[0])for q in f['point']]for f in r['uses']]
    pointPred=[]
    for q in rawPoints:
        W=sub(q,P0);x,y,s0=(dot(W,ax)for ax in (A,B,T))
        assert add(add(mul(A,x),mul(B,y)),mul(T,s0))==W
        e0=y*y+s0*s0-ra*ra
        e1=x*x+(s0-h)**2-rb*rb
        assert e0==sq(cross(sub(q,P),A))-ra*ra and e1==sq(cross(sub(q,Q),B))-rb*rb
        assert e0 and e1
        pointPred.append([exponent(abs(e0)),exponent(abs(e1))])
        counts['savedPointOffBothCylinders']+=1
    counts[status]+=1
    shape=sha256(json.dumps(sorted([str(ra),str(rb)])+[str(abs(h))]).encode()).hexdigest()
    shapes.add(shape)
    out.append(dict(key=key,frame=z['expanded'],code=z['code'],stream=z['stream'],
                    typedFins=[u['fin'],w['fin']],faces=[u['face'],w['face']],
                    supportGeometrySignature=shape,axisSeparationBinMetres=exponent(abs(h)),
                    twoCylinderLocus=status,endpointSquaredResidualBinsMetres2=pointPred))
assert not selected and len(out)==3
print(json.dumps(dict(counts=counts,distinctIntrinsicSupportSignatures=len(shapes),results=out),
                 sort_keys=True,separators=(',',':')))
