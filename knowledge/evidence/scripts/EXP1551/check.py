"""Compare archived ellipses with exact adjacent plane/cylinder sections."""
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
import json
import struct
import sys
from mpmath import iv
from mpmath.libmp import to_rational

iv.dps=int(sys.argv[2])
def f(x):return F(struct.unpack('<d',bytes.fromhex(x))[0])
def v(a):return list(map(f,a))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sub(a,b):return [x-y for x,y in zip(a,b)]
def add(a,b):return [x+y for x,y in zip(a,b)]
def mul(a,w):return [p*w for p in a]
def cross(a,b):return [a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3]for i in range(3)]
def val(x):return iv.mpf(x.numerator)/x.denominator
def root(x):return iv.sqrt(val(x))
def rawbounds(x):return [F(*to_rational(t))for t in x._mpi_]
def report(lo,hi):
    a=lo*10**27;b=hi*10**27
    return [a.numerator//a.denominator,-((-b.numerator)//b.denominator)]
def interval(x):return report(*rawbounds(x))
def sign(x):return (x>0)-(x<0)

def check(q):
    meta={k:q[k]for k in ('h','group','config','code','edge','ellipse','wrapper','vertexMode')}
    def stop(why):return dict(meta,status=why)
    s=q['source']
    C,N,X=map(v,(s['centre'],s['axis'],s['x']))
    Y=cross(N,X);xx,yy=dot(X,X),dot(Y,Y)
    r0,r1=map(f,s['radii'])
    if not (xx and yy and r0>=r1>0 and dot(N,X)==0):return stop('ellipse frame not exactly orthogonal')
    face={r['ownerSurface']:(r,p)for r,p in zip(q['finRoles'],s['surface'])}
    pl,P=face['PLANE'];cy,K=face['CYLINDER']
    if pl['curveOverride'] or cy['curveOverride']:return stop('FIN carrier override')
    P0,n=v(P['at']),v(P['axis']);O,A=v(K['at']),v(K['axis']);R=f(K['radius'])
    aa=dot(A,A);na=dot(n,A)
    assert aa>0 and dot(n,n)>0 and R>0
    if not na:return stop('cylinder axis parallel to plane')
    if any(dot(x,n)for x in (sub(C,P0),X,Y)):return stop('archived ellipse not exactly within plane')
    project=lambda a:sub(a,mul(A,dot(a,A)/aa))
    DX,DY=project(X),project(Y)
    ax,ay=dot(DX,DX),dot(DY,DY)
    if not (ax>0 and ay>0 and dot(DX,DY)==0):return stop('cylinder phase axes not orthogonal')
    def lift(x):return sub(x,mul(A,dot(n,x)/na))
    A0=sub(O,mul(A,dot(n,sub(O,P0))/na))
    assert not dot(n,sub(A0,P0)) and not any(project(sub(A0,O)))
    assert lift(DX)==X and lift(DY)==Y
    assert dot(n,DX)*aa== -dot(n,A)*dot(A,X)
    # The alternative radii use the exact projection factors, not fitted coordinates.
    u2=R*R*xx/ax;w2=R*R*yy/ay
    assert u2*ax==R*R*xx and w2*ay==R*R*yy
    u=root(u2);w=root(w2)
    dc2=dot(sub(A0,C),sub(A0,C))
    du=u-val(r0);dw=w-val(r1)
    mid=root(dc2)
    low=iv.sqrt(val(dc2)+(du**2+dw**2)/2)
    high=mid+abs(du)+abs(dw)
    lower=rawbounds(low)[0];upper=rawbounds(high)[1]
    assert lower>0
    assert any(a2*proj!=R*R*base for a2,proj,base in [(w2,ax,xx),(u2,ay,yy)])
    data=dict(meta,status='exact plane-cylinder section',
       supports=[pl['face'],cy['face']],archiveCentreEqualsSectionCentre=not dc2,
       archiveRadiiSquaredEquality=[u2==r0*r0,w2==r1*r1],
       centreDistanceMetresTimes1e27=interval(mid),
       sectionMinusStoredRadiusMetresTimes1e27=[interval(du),interval(dw)],
       maximumSamePhaseDistanceBoundsMetresTimes1e27=report(lower,upper),
       arcParameterWordsPresent=s['parameters'] is not None,swappedRadiiFail=True)
    if s.get('vertices'):
        P=[v(z)for z in s['vertices']]
        data['archivedVerticesWithinExactPlane']=[dot(n,sub(z,P0))==0 for z in P]
        data['archivedVerticesWithinExactCylinder']=[dot(project(sub(z,O)),project(sub(z,O)))==R*R for z in P]
    return data

raw=json.loads(Path(sys.argv[1]).read_text())
p=[check(r)for r in raw if 'source'in r and sorted(x['ownerSurface'] for x in r['finRoles'])==['CYLINDER','PLANE']]
print(json.dumps(p,sort_keys=True,separators=(',',':')))
