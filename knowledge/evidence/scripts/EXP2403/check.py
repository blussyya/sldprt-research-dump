from fractions import Fraction as Q
from pathlib import Path
import json
import struct
import sys

S,E,F=map(Path,sys.argv[1:4])
sys.path.insert(0,str(E))
from box import bounds,clip,into,minus,plus,project,signed_root,square,times
old=json.loads((F/'proof.json').read_bytes())
r,=json.load(sys.stdin)
a,=[n for n in r['hit'] if n['edge']==149]
assert a['reason']=='verified pair' and a['curve']==161
p0=[q for q in old['rows'] if q['h']==r['h'] and q['digest']==r['digest'] and q['edge']==149]
assert len(p0)==2 and all(q['triple']['status']=='strict triple-support witness' for q in p0)

def dec(bits):return tuple(Q(x[0]) for x in struct.iter_unpack('>d',bytes.fromhex(bits)))
def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))
def cross(u,v):return tuple(u[i-2]*v[i-1]-u[i-1]*v[i-2] for i in range(3))
def sub(a,b):return tuple(x-y for x,y in zip(a,b,strict=True))
def mul(a,c):return tuple(c*x for x in a)
def hyp(a):return dot(a,a)
def sg(x):return (x>0)-(x<0)
def bin(q):
    assert q>0
    b=q.numerator.bit_length()-q.denominator.bit_length()
    return b-(q<Q(2)**b)

C,T=sorted(zip(a['ordered'],a['sv']),key=lambda p:p[0][1]=='CONE')
O,A,(R,)=map(dec,C[1])
P,D,(B,),(si,),(co,)=map(dec,T[1])
q0,q1=a['incident']
assert q0['refusal'] is None and q1['refusal'] is None
c0,=q0['circle']; c1,=q1['circle']
assert c0[:2]==c1[:2]==[159,165] and c0[3:]==c1[3:] and c0[2]==c1[2][::-1]
U,N,X,(r0,)=map(dec,c0[3:])
assert hyp(N)==hyp(X)==1 and not dot(N,X) and r0>0
W=cross(N,X)
assert hyp(W)==1 and hyp(D)==hyp(A)==1 and not any(cross(N,D))
extra=[]
for q in (q0,q1):
    c,=[v for v in q['surface'] if v[1] not in (289,297)]
    assert c[:3]==[162,288,'CYLINDER']
    C0,A0,(R0,)=map(dec,c[3:6])
    extra.append((C0,A0,R0))
assert extra[0]==extra[1]
C0,A0,R0=extra[0]
assert hyp(A0)==1 and not any(cross(A0,D))
rho=B+si/co*dot(sub(U,P),D)
assert rho>0
def restrict(base,axis,R0):
    t=sub(U,base)
    v=sub(t,mul(axis,dot(t,axis)))
    c=hyp(v)+r0*r0-R0*R0
    u=2*r0*dot(v,X)
    w=2*r0*dot(v,W)
    h=u*u+w*w
    d=c*c-h
    return dict(c0Sign=sg(c),harmonicIsZero=not h,allCircle=(c,u,w)==(0,0,0),
                wholeCircleExcluded=d>0,radialSquaredGapBin=bin(abs(c)) if not h and c else None,
                comparisonSign=sg(d)),(c,u,w)
cone,cr=restrict(P,D,rho)
third,ts=restrict(C0,A0,R0)

assert cone['allCircle'] and third['allCircle']
assert not any(cross(sub(U,P),D)) and not any(cross(sub(U,C0),D))
assert si and co>0
E0=cross(A,D)
frame=D,E0,A
assert all(hyp(x)==1 and all(u in (-1,0,1) for u in x) for x in frame)
x0,Y0,Z0=[dot(sub(U,O),t) for t in frame]
assert R*R>x0*x0
yr=bounds(R*R-x0*x0)
possible=[]
for ysign in (-1,1):
    y=times((ysign,ysign),yr)
    rad=minus((r0*r0,r0*r0),square(minus(y,(Y0,Y0))))
    for zsign in (-1,1):
        z=signed_root(rad,zsign)
        if z is not None:possible.append((ysign,zsign,[(x0,x0),y,plus(z,(Z0,Z0))]))
test=[]
for f in a['fins']:
    xyz=project(f[-1],O,frame)
    fits=[];refused=0
    for ys,zs,q in possible:
        if any(clip(e,j) is None for e,j in zip(q,xyz,strict=True)):
            refused+=1
        elif all(into(e,j) for e,j in zip(q,xyz,strict=True)):
            fits.append([ys,zs])
        else:raise AssertionError('candidate touches a coordinate limit')
    assert len(fits)==1 and refused+1==len(possible)
    test.append(dict(fin=f[0],vertex=f[4],strictSharedPoint= fits[0],
                     otherRealCircleIntersectionsExcluded=refused))
assert len(possible)==4 and test[0]['strictSharedPoint'][0]==test[1]['strictSharedPoint'][0]
assert test[0]['strictSharedPoint'][1]==-test[1]['strictSharedPoint'][1]
l0,=[z for z in q0['loops'] if z[0]==156]
l1,=[z for z in q1['loops'] if z[0]==156]
assert l0==l1 and l0[1:3]==[158,297] and len(l0[3])==2 and {x[1] for x in l0[3]}=={149,159}
assert [158,[156]] in q0['faceLoops'] and [158,[156]] in q1['faceLoops']
candidate,=[u for u in json.loads((E/'net.json').read_bytes())['rows'] if u['h']==r['h'] and u['edge']==149]
arc=candidate['finiteCellArc']
assert all(v[:2]!=[0,0] for v in candidate['literal'])
assert arc['verdict']=='simple arc through one radical join' and arc['endIntervals']==[0,0]
assert arc['transverseHalf']==1 and arc['joinOrdinal']==0 and arc['rootsByFactor'][0]==0 and arc['nappeSigns'][:2]==[1,1]
L1=Y0
assert L1<0
# Point coordinates along E0 vary as R*2t/(1+t*t), with O as support origin.
# Since the cone origin equals the circle centre transversely, L0=-Y0.
L0=dot(sub(O,P),E0)
assert L0==-L1 and L0>0
assert yr[0]+L0>0 and sg(dot(N,D))==1
assert [f['strictSharedPoint'][1] for f in test]==[-1,1]
assert l0[3]==[[157,159,165,'+','+','-','+'],[147,149,161,'+','+','-','+']]
assert a['fins'][0][0]==147 and a['fins'][1][0]==145
assert cross(E0,A)==D
finite=dict(onlyConeLoop=156,transverseHalf=1,
            circleShortArcFromNegativeToPositiveAzimuth=True,
            intersectionArmsStayOnTheLowerAxialSide=True,
            regularPositiveConeChart=True,
            circleAndIntersectionShareOnlyTheTwoCandidateEndpoints=True,
            orientedWinding=1,matchesSignedInwardFace=True)
print(json.dumps(dict(h=r['h'],code=r['code'],config=r['config'],frame=r['digest'],actualEdge=a['edge'],circleEdge=159,circle=165,
                      sameActualCircleInBothVertexChains=True,ownSupportingCylinder=third,ownSupportingCone=cone,
                      exactRealIntersectionCandidates=len(possible),twoEdgeActualConeLoop=l0,
                      checkedSharedCarrierPointCells=test,finiteConeFaceCompatibility=finite),sort_keys=True,separators=(',',':')))
