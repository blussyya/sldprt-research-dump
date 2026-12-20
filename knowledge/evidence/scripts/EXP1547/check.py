"""Check literal ellipse adjacency and native wrapped parameter order."""
from fractions import Fraction as F
from collections import Counter
from pathlib import Path
import json
import struct
import sys
from mpmath import iv
from mpmath.libmp import to_rational

iv.dps=int(sys.argv[2])
def f(v):return F(struct.unpack('<d',bytes.fromhex(v))[0])
def vec(w):return list(map(f,w))
def add(a,b):return [x+y for x,y in zip(a,b)]
def sub(a,b):return [x-y for x,y in zip(a,b)]
def mul(a,t):return [x*t for x in a]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return [a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3)]
def sf(x):return iv.mpf(x.numerator)/x.denominator
def box(x):return [F(*to_rational(t)) for t in x._mpi_]
def sqrt(x):return iv.sqrt(sf(x))
def norm(a):return iv.sqrt(sum(x**2 for x in a))
def intervals(x,scale=10**27):
    a,b=box(x)
    a*=scale;b*=scale
    return [a.numerator//a.denominator,-((-b.numerator)//b.denominator)]
def floor(x):
    a,b=box(x);v=a.numerator//a.denominator;assert v==b.numerator//b.denominator
    return v
def bound_max(coeffs,denom,upperdenom):
    t=[box(abs(v))for v in coeffs]
    min_max=max(t[0][0],*(v[0]/2 for v in t[1:]))/box(upperdenom)[1]
    max_max=sum(v[1]for v in t)/box(denom)[0]
    n=10**27
    a=min_max*n;b=max_max*n
    return [a.numerator//a.denominator,-((-b.numerator)//b.denominator)]

def check(l):
    out={k:v for k,v in l.items()if k!='source'}
    if 'source' not in l:return out
    s=l['source']
    C,N,X=map(vec,(s['centre'],s['axis'],s['x']))
    a,b=map(f,s['radii'])
    Y=cross(N,X);xx,yy=dot(X,X),dot(Y,Y)
    valid=bool(xx and yy and dot(N,X)==0 and a>=b>0)
    out['guardedOrthogonalFrame']=valid
    out['literalEqualRadii']=a==b
    if s['parameters']:
        L,H=map(f,s['parameters']);d=(H>L)-(H<L)
        t,u=map(sf,(L,H));tau=iv.pi*2
        out['senseOrderOK']=d!=0 and (d>0)==l['edgeSense']==(l['rawSense'][0]==l['rawSense'][1])
        out['wrappedPhaseFloors']=[floor(t/tau),floor(u/tau)]
        out['literalWholeTurnsBelowSpan']=floor(abs(u-t)/tau)
    if not valid:return out
    a0=sf(a)/sqrt(xx);b0=sf(b)/sqrt(yy)
    def ev(t):
        return [sf(c)+sf(x)*a0*iv.cos(t)+sf(y)*b0*iv.sin(t)for c,x,y in zip(C,X,Y)]
    def distance(p,q):return intervals(norm(sub(p,list(map(sf,vec(q))))))
    P=[ev(t),ev(u)]if s['parameters'] else []
    if P:
        for k in ('points','vertices'):
            if s[k] is None:continue
            out[k+'DirectBounds']=[distance(q,z)for q,z in zip(P,s[k])]
            out[k+'SwappedBounds']=[distance(q,z)for q,z in zip(reversed(P),s[k])]
    owned=[]
    for role,w in zip(l['finRoles'],s['surface']):
        if w is None:continue
        S,D=vec(w['at']),vec(w['axis'])
        d=dot(D,D)
        assert d>0
        M=sub(C,S)
        if role['ownerSurface']=='PLANE':
            q=[dot(M,D),dot(X,D),dot(Y,D)]
            den=sqrt(d)
            c=[sf(q[0]),sf(q[1])*a0,sf(q[2])*b0]
            Q=[q[0]==0,q[1]==0,q[2]==0]
            z=bound_max(c,den,den)
        else:
            assert role['ownerSurface']=='CYLINDER'
            pr=lambda x:sub(x,mul(D,dot(x,D)/d))
            A,B,K=map(pr,(X,Y,M))
            R=f(w['radius']);assert R>0
            aa,bb=dot(A,A)*a*a/xx,dot(B,B)*b*b/yy
            p0=dot(K,K)+(aa+bb)/2-R*R
            p1,p2=dot(K,A),dot(K,B)
            p3=(aa-bb)/2
            p4=dot(A,B)
            Q=[z==0 for z in (p0,p1,p2,p3,p4)]
            c=[sf(p0),2*sf(p1)*a0,2*sf(p2)*b0,sf(p3),sf(p4)*a0*b0]
            z=bound_max(c,sf(R),sf(R)+sqrt(dot(K,K))+sqrt(aa)+sqrt(bb))
        assert all(Q)==(z==[0,0])
        owned.append(dict(face=role['face'],support=w['id'],kind=role['ownerSurface'],
          coefficientZeros=Q,exactWholeEllipse=all(Q),maximumWholeEllipseMissBoundsMetresTimes1e27=z))
    out['testedOwnedSupports']=owned
    return out

p=[check(x)for x in json.loads(Path(sys.argv[1]).read_text())]
print(json.dumps(p,sort_keys=True,separators=(',',':')))
