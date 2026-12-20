"""Audit literal CIRCLE trim parameters without applying modulo or reprojecting vertices."""
from fractions import Fraction as F
import json
from math import isqrt
import struct
import sys
from mpmath import iv
from mpmath.libmp import to_rational

iv.dps=int(sys.argv[1])

def f(w):
    return F(struct.unpack('<d',bytes.fromhex(w))[0])

def v(w):
    return list(map(f,w))

def vi(q):
    return [iv.mpf(x.numerator)/x.denominator for x in q]

def sub(a,b):
    return [x-y for x,y in zip(a,b)]

def cross(a,b):
    return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def norm(a):
    return iv.sqrt(sum(x**2 for x in a))

def floor(x):
    a,b=(F(*to_rational(q)) for q in x._mpi_)
    aa,bb=a.numerator//a.denominator,b.numerator//b.denominator
    assert aa==bb
    return aa

def bounds(x,scale):
    a,b=(F(*to_rational(q))*scale for q in x._mpi_)
    return [a.numerator//a.denominator,-((-b.numerator)//b.denominator)]

def rational_sqrt(x):
    n,d=isqrt(x.numerator),isqrt(x.denominator)
    return F(n,d) if n*n==x.numerator and d*d==x.denominator else None

def sign(x):
    return (x>0)-(x<0)

def examine(p):
    r={k:q for k,q in p.items() if k!='source'}
    if 'source' not in p:return r
    q=p['source']
    A,X,O=map(v,[q['axis'],q['x'],q['centre']])
    R=f(q['radius'])
    a,b=map(f,q['parameters'])
    d=sign(b-a)
    assert d
    predicted=(p['rawSense'][0]==p['rawSense'][1])
    assert predicted==p['edgeSense']==(d>0)
    t,u=vi([a,b])
    tau=2*iv.pi
    span=abs(u-t)
    wrap=[floor(z/tau) for z in (t,u)]
    periodic=abs(span-tau)
    floor_turns=floor(span/tau)
    P=list(map(v,q['points']))
    V=list(map(v,q['vertices'])) if q['vertices'] else None
    def exact_on(z):
        d=sub(z,O)
        return dot(d,A)==0 and dot(d,d)==R*R
    r.update(signedDirection=d,endpointPhaseFloors=wrap,fullTurnsBelowSpan=floor_turns,
             spanToOnePeriodFemtord=bounds(periodic,10**15),
             exactCircFrame=bool(any(A) and any(X) and dot(A,X)==0 and R>0),
             wrapperPointOnCircle=[exact_on(z) for z in P],
             vertexOnCircle=[exact_on(z) for z in V] if V is not None else None,
             wrapperPointEqualsVertexWords=[x==y for x,y in zip(q['points'],q['vertices'])] if V is not None else None,
             wrapperPointEqualsVertexDyadic=[x==y for x,y in zip(P,V)] if V is not None else None)
    if not r['exactCircFrame']:
        return r
    no,xx=vi(A),vi(X)
    no=[z/norm(no) for z in no]
    xx=[z/norm(xx) for z in xx]
    yy=cross(no,xx)
    centre=vi(O)
    rr,=vi([R])
    def ev(t):
        a,b=rr*iv.cos(t),rr*iv.sin(t)
        return [p+a*x+b*y for p,x,y in zip(centre,xx,yy)]
    def ds(U,V):
        return [bounds(norm(sub(x,vi(y))),10**21) for x,y in zip(U,V)]
    direct=list(map(ev,[t,u]))
    normalXSqrt=rational_sqrt(dot(X,X))
    exactAtZero=[a==0 and normalXSqrt is not None and
                 Z==[w+R*x/normalXSqrt for w,x in zip(O,X)]
                 for a,Z in zip((a,b),P)]
    r.update(wrapperEvaluationZm=ds(direct,P),swappedWrapperZm=ds(direct[::-1],P),
             negativePhaseWrapperZm=ds([ev(-t),ev(-u)],P),exactParameterPointAtZero=exactAtZero)
    if V is not None:
        r.update(vertexEvaluationZm=ds(direct,V),swappedVertexZm=ds(direct[::-1],V),
                 rawVertexWrapperZm=ds(list(map(vi,P)),V),
                 exactParameterVertexAtZero=[x and z==w for x,z,w in zip(exactAtZero,P,V)])
    return r

P=json.load(sys.stdin)
out=[examine(x) for x in P]
assert len(out)==1235
print(json.dumps(out,sort_keys=True,separators=(',',':')))
