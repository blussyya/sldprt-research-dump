from fractions import Fraction as Q
from itertools import product
from math import inf,isfinite,nextafter
from struct import unpack
import json,sys

null=bytes.fromhex('c2bc928f996e0000')
def bits(s):
    b=bytes.fromhex(s)
    return tuple(b[i:i+8] for i in range(0,len(b),8))
def word(a):
    x=unpack('>d',a)[0]
    return Q(x) if a!=null and isfinite(x) else None
def vals(s):
    return tuple(map(word,bits(s)))
def cell(p):
    x=unpack('>d',p)[0]
    if word(p) is None:return None
    a,b=nextafter(x,-inf),nextafter(x,inf)
    return ((Q(a)+Q(x))/2,(Q(b)+Q(x))/2) if isfinite(a) and isfinite(b) else None
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def mul(a,k):return tuple(k*x for x in a)
def ia(T):return sum(a for a,b in T),sum(b for a,b in T)
def im(a,b):
    p=[x*y for x in a for y in b]
    return min(p),max(p)
def sq(a):
    p=[a[0]**2,a[1]**2];return (0 if a[0]<=0<=a[1] else min(p),max(p))
def strict(b):return (b[0]>0)-(b[1]<0)
def box_affine(O,V,B):
    return ia([im((v,v),(b[0]-o,b[1]-o)) for o,v,b in zip(O,V,B)])
def bin(v):
    assert v>0
    k=v.numerator.bit_length()-v.denominator.bit_length()
    return k-(v<Q(2)**k)
def slice_vertices(B,O,N):
    for omit,n in enumerate(N):
        if not n:continue
        ij=[i for i in range(3) if i!=omit]
        for v in product(*(B[i] for i in ij)):
            x=list(O)
            for i,z in zip(ij,v):x[i]=z
            x[omit]=O[omit]-dot(N,sub(x,O))/n
            if B[omit][0]<=x[omit]<=B[omit][1]:
                assert dot(N,sub(x,O))==0
                yield tuple(x)
def band(B,V,O,A,R,s,F):
    if not V:return None
    # The plane clipped box is a convex polygon. Linear extrema occur at its vertices.
    z0,z1=min(dot(sub(v,O),A) for v in V),max(dot(sub(v,O),A) for v in V)
    rl=sorted((R+s*z0,R+s*z1))
    if rl[0]<=0:return None
    # Enclose the restricted quadratic via its affine derivative and exact second order terms.
    C=tuple(sum(v[i] for v in V)/len(V) for i in range(3))
    W=sub(C,O);az=dot(W,A);radius=R+s*az
    G=sub(mul(W,2),mul(A,2*(az+s*radius)))
    dxyz=[(min(v[i]-C[i] for v in V),max(v[i]-C[i] for v in V)) for i in range(3)]
    LN=(min(dot(sub(v,C),G) for v in V),max(dot(sub(v,C),G) for v in V))
    DW=(z0-az,z1-az)
    tail=ia([*(sq(z) for z in dxyz),im((-(1+s*s),-(1+s*s)),sq(DW))])
    E=ia([(F(C),F(C)),LN,tail])
    assert all(E[0]<=F(v)<=E[1] for v in V)
    return E
# Fixed synthetic plane x=0 cuts a positive circular cone section at z=0.
B0=((Q(-1,4),Q(1,4)),(Q(3,4),Q(5,4)),(Q(-1,4),Q(1,4)))
O0=(Q(0),)*3;N0=(Q(1),Q(0),Q(0));A0=(Q(0),Q(0),Q(1))
def F0(v):
    x,y,z=v
    return x*x+y*y-(1+z/2)**2
V0=sorted(set(slice_vertices(B0,O0,N0)))
assert min(map(F0,V0))<0<max(map(F0,V0))
assert strict(band(B0,V0,O0,A0,Q(1),Q(1,2),F0))==0
B1=(B0[0],(Q(2),Q(3)),B0[2])
assert strict(band(B1,sorted(set(slice_vertices(B1,O0,N0))),O0,A0,Q(1),Q(1,2),F0))==1
assert not list(slice_vertices(B0,(Q(2),Q(0),Q(0)),N0))
rows=[]
uniqueJointXYZ=set();uniqueJointGeometry=set()
for r in json.load(sys.stdin):
 for b in r.pop('list'):
    P,N=vals(b['plane']['O']), vals(b['plane']['N'])
    O,A=vals(b['cone']['O']), vals(b['cone']['A'])
    R,=vals(b['cone']['R']);ss,=vals(b['cone']['sin']);cc,=vals(b['cone']['cos'])
    entry={'curve':b['curve'],'companion':b['companion'],'chart':b['chart'],'bytes':b['bytes'],
           'plane':b['plane']['index'],'cone':b['cone']['index'],'signedHalfAngleSign':(ss>0)-(ss<0) if ss is not None else None}
    raw=bits(b['xyz']);assert len(raw)%3==0
    assert all(0<=x<len(raw)//3 for x in b['hasCoarse'])
    if None in (*P,*N,*O,*A,R,ss,cc) or not dot(N,N) or dot(A,A)!=1 or cc<=0 or R<0 or not ss:
        rows.append({**r,**entry,'withheld':'nonunit cone axis' if None not in A and dot(A,A)!=1 else 'literal signed support guard',
                     'samples':len(raw)//3});continue
    slope=ss/cc
    def F(X,s=slope):
        W=sub(X,O);z=dot(W,A)
        cross=(W[1]*A[2]-W[2]*A[1],W[2]*A[0]-W[0]*A[2],W[0]*A[1]-W[1]*A[0])
        q=dot(cross,cross)
        assert q==dot(W,W)-z*z
        return q-(R+s*z)**2
    out=[]
    for j in range(0,len(raw),3):
        rr=raw[j:j+3];B=tuple(map(cell,rr));X=tuple(map(word,rr))
        if any(x is None for x in B):out.append({'withheld':'missing coordinate'});continue
        plane=box_affine(P,N,B);proj=box_affine(O,A,B)
        radius=ia([(R,R),im((slope,slope),proj)])
        checkE=ia([*(sq((w[0]-o,w[1]-o)) for w,o in zip(B,O)),
                   im((-1,-1),sq(proj)),im((-1,-1),sq(radius))])
        assert plane[0]<=dot(sub(X,P),N)<=plane[1] and checkE[0]<=F(X)<=checkE[1]
        V=sorted(set(slice_vertices(B,P,N)));assert bool(V)==(strict(plane)==0)
        J=band(B,V,O,A,R,slope,F)
        item={'planeLiteral':(dot(sub(X,P),N)>0)-(dot(sub(X,P),N)<0),
              'coneLiteral':(F(X)>0)-(F(X)<0),'planeExcludes':strict(plane),
              'coneExcludes':strict(checkE) if radius[0]>0 else None,
              'radiusEntireBoxPositive':radius[0]>0,'jointExcludes':strict(J) if J else None}
        if J:
            assert V
            signs=[F(v) for v in V]
            adv=[R+slope*dot(sub(v,O),A) for v in V]
            assert min(adv)>0
            if min(signs)<0<max(signs):
                m=tuple(sum(v[k] for v in V)/len(V) for k in range(3))
                lo=V[signs.index(min(signs))];hi=V[signs.index(max(signs))]
                H=[mul(add(mul(v,255),m),Q(1,256)) for v in (lo,hi)]
                item['jointExistsFromPlaneSignBracket']=True
                item['interiorJointBracket']=all(all(b[0]<v<b[1] for v,b in zip(h,B)) for h in H) and F(H[0])<0<F(H[1])
                assert not item['jointExcludes'] and not item['coneExcludes']
        item['limitEcho']=[[l['side'],l['type']] for l in b['limits'] if l and bits(l['xyz'])==rr]
        radiusReversed=ia([(R,R),im((-slope,-slope),proj)])
        reverseE=ia([*(sq((w[0]-o,w[1]-o)) for w,o in zip(B,O)),
                     im((-1,-1),sq(proj)),im((-1,-1),sq(radiusReversed))])
        item['reverseSlopeExcludes']=strict(reverseE) if radiusReversed[0]>0 else None
        item['ownsCoarseWord']=j//3 in b['hasCoarse']
        if item['interiorJointBracket'] if 'interiorJointBracket' in item else False:
            if item['ownsCoarseWord']:
                uniqueJointXYZ.add(rr)
                uniqueJointGeometry.add((rr,P,N,O,A,R,slope))
        if item['planeExcludes']:
            item['planeDistanceLowerPower']=bin(min(abs(v) for v in plane)**2/dot(N,N))//2
        out.append(item)
    rows.append({**r,**entry,'rows':out})
assert len(rows)==42 and sum(r['bytes'] for r in rows)==4872
print(json.dumps({'rows':rows,'distinctStrictJointXYZ':len(uniqueJointXYZ),
 'distinctStrictJointXYZAndSupportWords':len(uniqueJointGeometry),
 'syntheticControls':['single-plane strict exclusion','positive cone residual on entire plane slice','opposite signed residuals on one plane slice']},separators=(',',':')))
