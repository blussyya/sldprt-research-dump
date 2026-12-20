import collections
import fractions
import json
import math
import struct
import sys

F = fractions.Fraction


def word(x):
    return F(struct.unpack('>d', bytes.fromhex(x))[0])


def vec(x):
    return tuple(map(word, x))


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def cross(a, b):
    return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))


def radical_sign(a, b, s):
    if not b or not a or (a > 0) == (b > 0):
        x = a or b
        return (x > 0)-(x < 0)
    x = a*a-b*b*s
    return ((x > 0)-(x < 0))*(1 if a > 0 else -1)


def supports(item, p, d, pts):
    kind, origin, axis, radius, angles = item
    p, a, r = sub(p, vec(origin)), vec(axis), word(radius)
    pts = [sub(x, vec(origin)) for x in pts]
    n = dot(a, a)
    if not n or r <= 0:
        return {'status':'invalid frame or radius'}
    s, c = map(word, angles) if angles else (F(0), F(1))
    if c <= 0 or (kind == 'CONE' and not s):
        return {'status':'invalid cone slope'}
    k = s/c
    def pair(x, y, include_r):
        ax, ay = dot(a,x), dot(a,y)
        return (n*dot(x,y)-(1+k*k)*ax*ay-(n*r*r if include_r else 0), -r*k*(ax+ay) if include_r else 0)
    pp=pair(p,p,True)
    pd=(n*dot(p,d)-(1+k*k)*dot(a,p)*dot(a,d), -r*k*dot(a,d))
    dd=pair(d,d,False)
    coeff=tuple(radical_sign(*x,n) for x in (pp,pd,dd))
    vertices=[radical_sign(*pair(x,x,True),n) for x in pts]
    radial=[radical_sign(k*dot(a,x),r,n)>0 for x in pts]
    out={'status':'checked','lineCoefficientSigns':coeff,'vertexSigns':vertices,'positiveVertexRadii':radial}
    if kind=='CYLINDER':
        a0,a1,a2=(v[0] for v in (pp,pd,dd))
        discr=a1*a1-a0*a2
        out['lineRealRoots']='none' if (not a2 and a0) or discr<0 else (
            'whole' if not a2 else 'one' if not discr else 'two')
    return out


def ring_support(item, centre, normal, radius):
    kind, origin, axis, raw_radius, angles = item
    a, p, r = vec(axis), sub(centre,vec(origin)), word(raw_radius)
    n = dot(a,a)
    if not n or not any(normal) or any(cross(normal,a)) or any(cross(p,a)):
        return {'status':'ring is not exactly coaxial'}
    if not angles:
        return {'status':'coaxial','radiusDifferenceSign':(radius>r)-(radius<r)}
    s,c=map(word,angles)
    if c<=0 or not s:
        return {'status':'invalid cone slope'}
    slope=s/c
    z=dot(p,a)
    positive=radical_sign(slope*z,r,n)>0
    return {'status':'coaxial','positiveConeRadius':positive,
            'radiusDifferenceSign':radical_sign(-slope*z,radius-r,n)}


SCALE=10**40


def sqrt_bounds(x):
    assert x>=0
    k=math.isqrt((x.numerator*SCALE*SCALE)//x.denominator)
    a,b=F(k,SCALE),F(k+1,SCALE)
    assert a*a<=x<b*b
    return a,b


def point_ring_distance(p,normal,r):
    axial=dot(p,normal)**2
    l,h=sqrt_bounds(dot(p,p)-axial)
    radial_lower=0 if l<=r<=h else min(abs(l-r),abs(h-r))
    radial_upper=max(abs(l-r),abs(h-r))
    a,_=sqrt_bounds(axial+radial_lower**2)
    _,b=sqrt_bounds(axial+radial_upper**2)
    return [int(a*SCALE),int(b*SCALE)]


def circle(row,raw):
    centre,normal,x=map(vec,raw['circle'][:3])
    radius=word(raw['circle'][3])
    ends=list(map(vec,raw['trim'][:2]))
    vertices=list(map(vec,raw['vertices']))
    delta=abs(word(raw['trim'][2])-word(raw['trim'][3]))
    row['signedAngularRange']={'nonzero':bool(delta),'belowSixRad':delta<6}
    row['orthogonalUnitRawFrame']=dot(normal,normal)==dot(x,x)==1 and dot(normal,x)==0
    def on_circle(a):
        p=sub(a,centre)
        return dot(p,normal)==0 and dot(p,p)==radius*radius
    row['trimPointOnCircle']=[on_circle(a) for a in ends]
    row['vertexOnCircle']=[on_circle(a) for a in vertices]
    row['trimPointsEqualVerticesForward']=ends==vertices
    row['trimPointsEqualVerticesReverse']=ends==vertices[::-1]
    row['supportRings']={v[0]:ring_support(v,centre,normal,radius) for v in raw['surfaces']}
    if row['orthogonalUnitRawFrame'] and all(v.get('radiusDifferenceSign')==0 and
            v.get('positiveConeRadius',True) for v in row['supportRings'].values()):
        assert all(ring_support(v,centre,normal,radius+F(1,10**6)).get('radiusDifferenceSign')==1
                   for v in raw['surfaces'])
        row['plusOneMicrometreControlRejected']=True
        output=[point_ring_distance(sub(p,centre),normal,radius) for p in vertices+ends]
        assert all(a>0 for a,_ in output)
        row['distanceBoundsTimes1e40Metres']={'vertices':output[:2],'trimPoints':output[2:]}


rows=json.load(sys.stdin)
hist=collections.Counter()
proof=[]
for file in rows:
    for raw in file['rows']:
        row={k:file[k] for k in ('h','group','code','config')}
        for k in ('edge','kind','faces','status'):row[k]=raw[k]
        if raw['status']=='read':
            p,d=map(vec,raw['line'][:2])
            pts=list(map(vec,raw['vertices']))
            assert any(d)
            row['vertexOnLine']=[not any(cross(sub(x,p),d)) for x in pts]
            t=dot(sub(pts[0],pts[1]),d)
            row['distinctOrderedVertexParameters']=bool(t)
            row['positiveFINTraversalAgreesWithLineSense']=(t>0)==(raw['line'][2]=='+') if t else None
            row['supports']={x[0]:supports(x,p,d,pts) for x in raw['surfaces']}
            row['strictCommonFiniteLine']=all(row['vertexOnLine']) and bool(t) and all(
                x['status']=='checked' and not any(x['lineCoefficientSigns']) and not any(x['vertexSigns']) and
                all(x['positiveVertexRadii']) for x in row['supports'].values())
        if 'refs' in raw:row['refs']=raw['refs']
        if raw['status']=='read circle':circle(row,raw)
        hist[(row['group'],row['kind'],row['status'])]+=1
        proof.append(row)
out={'counts':[[*k,v] for k,v in sorted(hist.items())],'rows':proof}
print(json.dumps(out,sort_keys=True,separators=(',',':')))
