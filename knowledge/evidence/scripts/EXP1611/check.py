"""Classify exact revolved profile support and check stored pole records."""
from fractions import Fraction as F
import hashlib
import json
from math import isqrt
import struct
import sys


def num(x):
    return F(struct.unpack('>d',bytes.fromhex(x))[0])


def vec(v):
    return tuple(map(num,v))


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def mul(a,s):
    return tuple(x*s for x in a)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def nz(x):
    return any(x)


def norm(a):
    return dot(a,a)


def poles(r,A,C,P,N,X,R):
    rows=[]
    for k,q,s in zip(('low','high'),(r['start'],r['end']),r['params']):
        if s is None:
            rows.append(dict(ordinal=k,parameter='null',pointVectorZero=not nz(vec(q))))
            continue
        V=vec(q)
        U=sub(V,P)
        E=sub(V,C)
        normal=dot(N,U)==0
        onCircle=normal and norm(U)==R*R
        onAxis=not nz(cross(A,E))
        radial=not nz(cross(U,X))
        q0=dot(U,X)>0
        rows.append(dict(ordinal=k,parameter=('zero' if num(s)==0 else 'binary64 pi'if s=='400921fb54442d18'else 'other'),
            onExactCircle=onCircle,onExactSpinAxis=onAxis,onExactXLine=radial,
            towardX=q0,exactCircleResidualSquaredMetres=str(norm(U)-R*R),
            axisDistanceSquaredMetres=str(norm(cross(A,E))/norm(A))))
    return rows


def check(r):
    q={k:r[k]for k in ('h','group','code','config','rawSurface','faceIndices')}
    q['inputDigest']=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    A,C=vec(r['axis']),vec(r['centre'])
    f=r['profile']
    q['axisUnitExactly']=norm(A)==1
    q['storedFrameOrthogonal']=not nz(vec(r['x']))or dot(A,vec(r['x']))==0
    q['literalParamNulls']=[t is None for t in r['params']]
    if not nz(A)or not f:
        q['status']='missing profile or spin axis'
        return q
    q['profileKind']=f['kind']
    if f['kind']=='CIRCLE':
        N,X,P=vec(f['a']),vec(f['x']),vec(f['p'])
        R=num(f['radius'][0])
        if not nz(N)or not nz(X)or dot(N,X)!=0 or R<=0:
            q['status']='invalid exact circle frame'
            return q
        W=sub(P,C)
        H=norm(cross(W,A))
        D=norm(A)
        if not nz(cross(A,N)):
            q['status']='axis-coaxial rotating circle has rank at most one' if H==0 else 'off-centre planar circle profile'
        elif dot(A,N)==0 and dot(W,N)==0:
            q['status']='sphere support' if H==0 else 'ring torus support' if H>R*R*D else 'horn torus support'if H==R*R*D else 'spindle torus support'
        else:
            q['status']='no tested exact circle reduction'
        q['profileCentreRadiallyOnAxis']=H==0
        if q['status']=='ring torus support':
            radial2=H/D
            a,b=isqrt(radial2.numerator),isqrt(radial2.denominator)
            if a*a==radial2.numerator and b*b==radial2.denominator:
                v=F(a,b)
                nearest=F(float(v))
                q['radiusRepresentation']='exact binary64'if nearest==v else 'rational not binary64'
                if nearest!=v:
                    q['majorRadiusNearestBinary64DifferenceMetres']=str(abs(nearest-v))
                    q['majorRadiusNumeratorBits']=v.numerator.bit_length()
                    q['majorRadiusDenominatorIsBinary']=v.denominator&(v.denominator-1)==0
            else:
                q['radiusRepresentation']='irrational square root'
            middle=tuple(x+y for x,y in zip(C,mul(A,dot(W,A)/D)))
            q['axisProjectionBinary64']=all(F(float(v))==v for v in middle)
        q['poleRecords']=poles(r,A,C,P,N,X,R)
        return q
    if f['kind']=='B_CURVE':
        J=f['dims']
        R=vec(f['ctrl'])
        if not (J==4 if f['rat']else J==3)or len(R)!=J*f['n']:
            q['status']='unrecognized raw B-curve controls'
            return q
        P=[]
        for i in range(0,len(R),J):
            row=R[i:i+J]
            w=row[3]if J==4 else F(1)
            if w<=0:
                q['status']='nonpositive raw weight'
                return q
            P.append(sub(row[:3],mul(C,w)))
        normal=next((cross(A,x)for x in P if nz(cross(A,x))),None)
        q['status']='B-curve lies on spin axis'if normal is None else 'exact meridian-plane B-curve support'if all(dot(normal,x)==0 for x in P)else'B-curve not in one exact axial plane'
        return q
    q['status']='unsupported profile family'
    return q


def encoded(v):
    return struct.pack('>d',float(v)).hex()


Z=(0,0,1)
V=tuple(map(encoded,(0,0,0)))
A=dict(h='synthetic',group='test',code=0,config=0,rawSurface=0,faceIndices=[],
    params=[None,None],axis=list(map(encoded,Z)),centre=V,x=V,start=V,end=V)
A['profile']=dict(kind='CIRCLE',a=list(map(encoded,(1,-1,0))),x=list(map(encoded,Z)),
    p=list(map(encoded,(F(1,4),F(1,4),0))),radius=[encoded(F(1,8))])
assert check(A)['status']=='ring torus support'
assert check(A)['radiusRepresentation']=='irrational square root'
A['profile']['p']=V
assert check(A)['status']=='sphere support'
A['profile']['a']=list(map(encoded,Z))
A['profile']['x']=list(map(encoded,(1,0,0)))
assert check(A)['status']=='axis-coaxial rotating circle has rank at most one'
p=json.load(sys.stdin)
assert len(p)==295
print(json.dumps([check(r)for r in p],sort_keys=True,separators=(',',':')))
