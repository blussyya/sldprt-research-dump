"""Check analytic ring and meridian circle support on direct spun faces."""
from collections import Counter
from fractions import Fraction as F
from math import isqrt
import json
import sys


def q(a):return tuple(map(F,a))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def mul(a,k):return tuple(x*k for x in a)


def valid_circle_frame(N,X):
    return dot(N,N)==1 and dot(X,X)==1 and not dot(N,X)


def sqrt_bounds(x, S=10**38):
    assert x>=0
    a=x.numerator*S*S
    k=isqrt(a//x.denominator)
    return F(k,S),F(k+int(k*k*x.denominator!=a),S)


def circle_vertex_bounds(raw,V,N,rr):
    if raw is None:
        return None
    x=sub(q(raw),V)
    axial=dot(x,N)
    radial2=dot(x,x)-axial**2
    lo,hi=sqrt_bounds(radial2)
    a,b=lo-rr,hi-rr
    lower=min(abs(a),abs(b))if a*b>0 else F(0)
    upper=max(abs(a),abs(b))
    return dict(planeOffsetMetres=str(axial),squaredRadiusDifferenceMetres2=str(radial2-rr**2),
                circleDistanceMetres=list(map(str,(sqrt_bounds(axial**2+lower**2)[0],sqrt_bounds(axial**2+upper**2)[1]))))


def result(r):
    a={k:v for k,v in r.items()if k!='evidence'}
    p=r['evidence']
    if p is None:
        a.update(status='spin frame outside exact guard',rows=[])
        return a
    S,P=p['spin'],p['majorCircle']
    O,A,C=q(S['base']),q(S['axis']),q(P['centre'])
    assert dot(A,A)==1
    T=add(O,mul(A,dot(sub(C,O),A)))
    M2=dot(sub(C,T),sub(C,T));R=F(P['radius'])
    assert R>0 and ((M2==0)==(r['kind']=='sphere support'))
    ms,ns=map(isqrt,(M2.numerator,M2.denominator))
    major=F(ms,ns) if (ms*ms,ns*ns)==(M2.numerator,M2.denominator) else None
    rows=[]
    for row in p['rows']:
        d={k:row[k]for k in ('loop','fin','edge','status')}
        if row['status']!='direct native CIRCLE':
            d['type']=row.get('type');rows.append(d);continue
        V,N,X=q(row['centre']),q(row['normal']),q(row['x'])
        rr=F(row['radius'])
        pos=valid_circle_frame(N,X) and rr>0
        w=sub(V,T)
        radial=sub(w,mul(A,dot(A,w)))
        conditions=[]
        if pos and M2==0:
            if not any(cross(N,w)):
                conditions.append(('sphere-circle',dot(w,w)+rr*rr-R*R))
        elif pos:
           if not any(cross(A,N))and not any(radial)and major is not None:
               conditions.append(('coaxial torus ring',dot(A,w)**2+(rr-major)**2-R*R))
           if not dot(A,w)and not dot(A,N)and not dot(N,w):
               conditions.append(('torus meridian centre',dot(w,w)-M2))
               conditions.append(('torus meridian radius',rr**2-R**2))
        passes=bool(conditions)and all(x==0 for _,x in conditions)
        def incidence(values):
            if values is None:
                return None
            u=sub(q(values),V)
            return not dot(N,u)and dot(u,u)==rr**2
        trim=row['trim']
        d.update(framesExact=pos,joins=passes,condition=[(x,str(y))for x,y in conditions],
                 rawVertices=[incidence(x)for x in row['points']],auxiliary=row['auxiliary'],
                 trimNode=trim['node']if trim else None,curve=row['ownedCircle'],peer=row['peer'],opposedLoop=row['otherLoop'],
                 peerInOwnBody=(row['peerBody']==row['body'])if row['other']else None,
                 vertexDistance=[circle_vertex_bounds(x,V,N,rr)if o is True else None for x,o in zip(row['points'],row['ownVertices'])]if passes else None,
                 verticesInOwnBody=row['ownVertices'] if passes else None,
                 trimAnchors=[incidence(x)for x in trim['p']]if trim else None)
        rows.append(d)
    a.update(status='face checked',rows=rows)
    return a


assert valid_circle_frame((1,0,0),(0,1,0))
assert not valid_circle_frame((1,0,0),(0,2,0))
print(json.dumps([result(r)for r in json.load(sys.stdin)],sort_keys=True,separators=(',',':')))
