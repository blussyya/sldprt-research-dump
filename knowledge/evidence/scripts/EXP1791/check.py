"""Compare owned FIN endpoints with the opposite unchanged support."""
from fractions import Fraction as Q
from math import isqrt
import json,struct,sys

def exact(w):
    b=bytes.fromhex(w)
    assert len(b) % 8 == 0
    return tuple(Q(v) for (v,) in struct.iter_unpack('>d',b))
def minus(a,b):return tuple(x-y for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def sgn(x):return (x>0)-(x<0)
def torus(rho2,z2,R,r):
    assert rho2>=0 and z2>=0 and R>r>0
    n=rho2+z2+R**2-r**2
    return -1 if n<0 else sgn(n**2-4*R**2*rho2)
def sqrt_bin(q,P):
    assert q>=0
    x=isqrt((q.numerator<<(2*P))//q.denominator)
    L=Q(x,1<<P);U=L if L**2==q else Q(x+1,1<<P)
    assert L**2<=q<=U**2
    return L,U
def torus_distance_bin(rho2,z2,R,r):
    for bits in (120,240):
        a,b=sqrt_bin(rho2,bits)
        a-=R;b-=R
        lo,hi=(Q(0) if a<=0<=b else min(a*a,b*b)),max(a*a,b*b)
        x=sqrt_bin(z2+lo,bits)[0]-r
        y=sqrt_bin(z2+hi,bits)[1]-r
        if x<=0<=y:continue
        if y<0:x,y=-y,-x
        k=x.numerator.bit_length()-x.denominator.bit_length()
        while Q(2)**k>x:k-=1
        while Q(2)**(k+1)<=x:k+=1
        if y<Q(2)**(k+1):return k
    return None
def test(p,o,a,x,v):
    w=minus(p,o); B=dot(a,a); Z=dot(w,a); M=dot(w,w)
    assert B>0
    y=cross(a,x); D=dot(x,cross(y,a))
    raw=None
    if D:
        X=dot(w,cross(y,a))/D;Y=dot(x,cross(w,a))/D;z=dot(x,cross(y,w))/D
        raw=[X**2+Y**2,z]
    z2=Z**2/B; rho2=M-z2
    assert rho2>=0
    if 'major_radius' in v:
        R,r=map(lambda k:v[k][0],('major_radius','minor_radius'))
        return dict(axisInvariantSign=torus(rho2,z2,R,r),
                    literalAffineSign=torus(raw[0],raw[1]**2,R,r) if raw else None,
                    exactTorusDistancePow2Metres=torus_distance_bin(rho2,z2,R,r))
    if 'sin_half_angle' in v:
        R,s,c=map(lambda k:v[k][0],('radius','sin_half_angle','cos_half_angle'))
        return dict(literalAffineConeSigns=[sgn(raw[0]-(R+e*raw[1]*s/c)**2) for e in (1,-1)] if raw else None)
    if 'radius' in v:
        r=v['radius'][0]
        if raw and 'axis' in v:return dict(axisInvariantCylinderSign=sgn(rho2-r**2),literalAffineCylinderSign=sgn(raw[0]-r**2),
                                          literalSphereSign=sgn(M-r**2),literalAffineSphereSign=sgn(raw[0]+raw[1]**2-r**2))
    return dict(dotSign=sgn(Z))

A=json.load(sys.stdin)
B=json.load(open(sys.argv[1]))
out=[]
for a,b in zip(A,B,strict=True):
    for f in a['finsWithAlternative']:
        q=f[-1]; p=q.pop('peerGeometry',None)
        if p is None:continue
        val=p.pop('parameters',None); pts=p.pop('point',None)
        if val:
            v={k:exact(w) for k,w in val.items()}
            o,axis,ref=[v[x] for x in ('origin','axis','reference')]
            p['literalOrthogonalUnitFrame']=dot(axis,axis)==dot(ref,ref)==1 and dot(axis,ref)==0
            p['ownedPointTests']=[test(exact(p0),o,axis,ref,v) for p0 in pts]
        out.append(dict(file=a['h'],body=a['body'],edge=f[0],trim=f[2],peer=p))
    assert a==b
assert {r['trim'] for r in out}=={603,696,1197}
print(json.dumps(out,sort_keys=True,separators=(',',':')))

