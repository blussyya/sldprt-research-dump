from collections import Counter
from fractions import Fraction as F
import json
import math
import struct
import sys

def qs(x):
    b=bytes.fromhex(x[2]);assert len(b)==x[1]-x[0] and len(b)%8==0
    q=[v for v, in struct.iter_unpack('>d',b)]
    assert all(math.isfinite(v) and v!=-3.14158e13 for v in q)
    return tuple(F(v) for v in q)
def sub(a,b):return tuple(x-y for x,y in zip(a,b,strict=True))
def add(a,b):return tuple(x+y for x,y in zip(a,b,strict=True))
def scale(a,t):return tuple(t*x for x in a)
def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))
def cross(a,b):
    return a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]

def cyl(p,origin,axis,r):
    u=sub(p,origin);z=cross(u,axis);n=dot(axis,axis)
    f=dot(z,z)-n*r*r
    assert f==n*(dot(u,u)-r*r)-dot(axis,u)**2
    return f

def cone(p,origin,axis,r,s,c):
    assert dot(axis,axis)==1 and c>0 and r>=0
    q=sub(p,origin); h=dot(q,axis); w=r*c+h*s
    z=cross(q,axis)
    f=c*c*dot(z,z)-w*w
    assert f==c*c*(dot(q,q)-h*h)-w*w
    return f,w

def saved_box(span):
    out=[]
    raw=bytes.fromhex(span[2])
    for j,(x,) in enumerate(struct.iter_unpack('>d',raw)):
        q=F(x); lo=(F(math.nextafter(x,-math.inf))+q)/2; hi=(F(math.nextafter(x,math.inf))+q)/2
        if x==0:
            if raw[8*j]&128:hi=F(0)
            else:lo=F(0)
        out.append((lo,hi))
    return out

def sq(a,b):return 0 if a<=0<=b else min(a*a,b*b),max(a*a,b*b)
def affine_rows(axis,X):
    Y=cross(axis,X); d=dot(X,cross(Y,axis))
    assert d>0
    return [scale(a,1/d)for a in [cross(Y,axis),cross(axis,X),cross(X,Y)]]
def project_box(box,a):
    v=[(x*t,y*t) for (x,y),t in zip(box,a,strict=True)]
    return sum(min(x,y)for x,y in v),sum(max(x,y)for x,y in v)
def relbox(box,o):return [(x-t,y-t)for (x,y),t in zip(box,o,strict=True)]
def direct_affine(p,box,o,rows,r,s=F(0),c=F(1)):
    u,v,w=(dot(sub(p,o),a)for a in rows)
    x,y,z=(project_box(relbox(box,o),a)for a in rows)
    radii=sorted(r*c+t*s for t in z)
    pos=r*c+s*w
    res=c*c*(u*u+v*v)-pos*pos
    xa,xb=sq(*x);ya,yb=sq(*y)
    lo,hi=sq(*radii)
    return (res,pos,max(radii)<0 or c*c*(xa+ya)>hi or c*c*(xb+yb)<lo)
def axis_line_box(box,o,axis,rad):
    nx,ny,nz=axis
    arr=[(0,nz,-ny),(-nz,0,nx),(ny,-nx,0)]
    L=[sq(*project_box(relbox(box,o),a))for a in arr]
    k=rad*rad*dot(axis,axis)
    return sum(x for x,y in L)>k or sum(y for x,y in L)<k

def sgn(x):return (x>0)-(x<0)
def exponent(x):
    x=abs(x)
    if not x:return None
    e=x.numerator.bit_length()-x.denominator.bit_length();e-=x<F(2)**e
    assert F(2)**e<=x<F(2)**(e+1)
    return e

R=Counter();data=[]
source=json.load(sys.stdin)
assert len(source)==2
for frame in source:
 for r in frame['rows']:
    A=r['cone']; B=r['cyl']
    p=qs(A['pvec']);n=qs(A['axis']); ra,=qs(A['radius']);s,=qs(A['sin_half_angle']);c,=qs(A['cos_half_angle'])
    q=qs(B['pvec']);m=qs(B['axis']);rb,=qs(B['radius'])
    assert rb>0 and dot(m,m)>0
    extA=affine_rows(n,qs(A['x_axis']));extB=affine_rows(m,qs(B['x_axis']))
    R['edges']+=1
    unit=dot(n,n)==1
    R['unitConeAxes']+=unit;R['unitCylinderAxes']+=dot(m,m)==1
    parallel=not any(cross(n,m));coaxial=parallel and not any(cross(n,sub(p,q)))
    R['parallelAxes']+=parallel;R['coaxialAxes']+=coaxial
    H=None
    if unit and coaxial and s and c>0:
        H=(rb-ra)*c/s
        A0=add(p,scale(n,H))
        # Every point on the fixed circle satisfies both axial-radial laws.
        assert c*rb==ra*c+H*s and rb>=0 and not any(cross(sub(A0,q),m))
        R['onePositiveCommonRing']+=1
    points=[]
    for z in r['pts']:
        if z['point'] is None:
            R['missingPoint']+=1
            points.append([z['fin'],None])
            continue
        w=qs(z['xyz']); cylError=cyl(w,q,m,rb);R['ownedFINpoints']+=1
        box=saved_box(z['xyz'])
        coneError,branch=cone(w,p,n,ra,s,c) if unit else (None,None)
        ca,pa,ba=direct_affine(w,box,p,extA,ra,s,c)
        cb,pb,bb=direct_affine(w,box,q,extB,rb)
        iv=axis_line_box(box,q,m,rb)
        R['onRawAffineCone']+=ca==0 and pa>=0
        R['onRawAffineCylinder']+=cb==0
        R['rawAffineConeBoxMiss']+=ba
        R['rawAffineCylinderBoxMiss']+=bb
        R['axisLineCylinderBoxMiss']+=iv
        R['eitherRawAffineBoxMiss']+=ba or bb
        hitA=coneError==0 and branch>=0 if unit else None;hitB=cylError==0
        R['onLiteralCylinder']+=hitB
        if unit:
            R['onLiteralCone']+=hitA
            R['bothLiteralSupports']+=hitA and hitB
        if H is not None:R['pointAtCommonRingHeight']+=dot(sub(w,p),n)==H
        points.append([z['fin'],z['point'],z['surface'],None if coneError is None else sgn(coneError),
                       sgn(cylError),None if coneError is None else exponent(coneError),exponent(cylError),
                       None if H is None else dot(sub(w,p),n)==H,sgn(ca),sgn(cb),ba,bb,iv])
    data.append([frame['h'],frame['stream'],frame['frame'],r['curve'],r['edge'],r['body'],
                 r['carrier'],unit,parallel,coaxial,H is not None,points])
assert R['edges']==6 and R['ownedFINpoints']==R['eitherRawAffineBoxMiss']==12
print(json.dumps(dict(counts=R,records=data),sort_keys=True,separators=(',',':')))
