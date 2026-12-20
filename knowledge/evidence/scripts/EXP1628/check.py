"""Count exact torus intersections on the literal cylindrical generators."""
from fractions import Fraction as F
from math import isqrt
from dataclasses import dataclass
import json
import struct
import sys

H='678a73af7c6eca8b5e6df60905a96f437bd5d1f85a2eed19277332c25629bb8c'
TARGET={(H,3123),(H,3137)}
BOUNDS=[F(1,10**k)for k in (6,7,8,9,12,15,18)]


def as_float_word(a):
    return F(struct.unpack('<d',bytes.fromhex(a))[0])


def as_vec(ar):
    return tuple(map(as_float_word,ar))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def scale(a,b):
    return tuple(x*b for x in a)


def plain_sign(a):
    return int(a>0)-int(a<0)


@dataclass(frozen=True)
class Q:
    a:F
    b:F
    D:F

    def q(self,y):
        if isinstance(y,Q):
            assert self.D==y.D
            return y
        return Q(F(y),F(0),self.D)

    def __add__(self,y):
        y=self.q(y)
        return Q(self.a+y.a,self.b+y.b,self.D)

    __radd__=__add__

    def __neg__(self):
        return Q(-self.a,-self.b,self.D)

    def __sub__(self,y):
        return self+-self.q(y)

    def __mul__(self,y):
        y=self.q(y)
        return Q(self.a*y.a+self.b*y.b*self.D,self.b*y.a+self.a*y.b,self.D)

    __rmul__=__mul__

    def __truediv__(self,y):
        y=self.q(y)
        denom=y.a*y.a-y.b*y.b*y.D
        assert denom
        return self*Q(y.a/denom,-y.b/denom,self.D)

    def __bool__(self):
        return bool(self.a or self.b)

    def sign(self):
        a,b=plain_sign(self.a),plain_sign(self.b)
        if not a or not b or a==b:
            return a or b
        return a*plain_sign(self.a*self.a-self.b*self.b*self.D)


def scalar(x,d):
    return Q(F(x),F(0),d)


def polynomial(a):
    r=list(a)
    while len(r)>1 and not r[-1]:
        r.pop()
    return tuple(r)


def multiply(a,b):
    x=[0]*(len(a)+len(b)-1)
    for i,u in enumerate(a):
        for j,v in enumerate(b):
            x[i+j]+=u*v
    return polynomial(x)


def minus(a,b):
    return polynomial([(a[i] if i<len(a) else scalar(0,a[0].D))-(b[i] if i<len(b)else scalar(0,a[0].D))
                       for i in range(max(len(a),len(b)))])


def remainder(a,b):
    q=list(a)
    if len(b)==1:
        return (scalar(0,a[0].D),)
    while len(q)>=len(b):
        j=len(q)-len(b);scale=q[-1]/b[-1]
        for i,z in enumerate(b):
            q[i+j]=q[i+j]-scale*z
        q=list(polynomial(q))
    return tuple(q)


def derivative(a):
    return polynomial([i*x for i,x in enumerate(a)if i] or [scalar(0,a[0].D)])


def sturm(a):
    assert len(a)>=2
    seq=[a,derivative(a)]
    while any(seq[-1]):
        seq.append(polynomial([-x for x in remainder(seq[-2],seq[-1])]))
    return seq[:-1]


def value(p,t):
    r=0
    for c in reversed(p):
        r=r*t+c
    return r


def changes(s):
    s=[x for x in s if x]
    return sum(a!=b for a,b in zip(s,s[1:]))


def across(s,a,b):
    assert value(s[0],a).sign() and value(s[0],b).sign()
    return changes([value(p,a).sign()for p in s])-changes([value(p,b).sign()for p in s])


def real_all(s):
    return changes([p[-1].sign()*(-1)**(len(p)-1)for p in s])-changes([p[-1].sign()for p in s])


def isolate(s,lo,hi,quant=F(1,10**38)):
    if hi-lo<=quant:
        assert across(s,lo,hi)==1
        return [lo,hi]
    m=(lo+hi)/2
    if not value(s[0],m).sign():
        return [m,m]
    a=across(s,lo,m)
    assert a in (0,1)
    return isolate(s,lo,m,quant) if a else isolate(s,m,hi,quant)


def split_boxes(s,lo,hi):
    n=across(s,lo,hi)
    if n==0:return []
    if n==1:return [isolate(s,lo,hi)]
    m=(lo+hi)/2
    assert value(s[0],m).sign()
    return split_boxes(s,lo,m)+split_boxes(s,m,hi)


def root_bounds(x,places=70):
    assert x>=0
    S=10**places;fold=x.numerator*S*S
    a=isqrt(fold//x.denominator)
    return F(a,S),F(a+int(a*a*x.denominator!=fold),S)


def box_absolute(a,b):
    assert a<=b
    return (min(abs(a),abs(b)) if a*b>0 else F(0),max(abs(a),abs(b)))

def cylinder_generator_chart(p,cy,tor):
    C,A,r=as_vec(cy['p']),as_vec(cy['a']),as_float_word(cy['r'])
    T,B,R,s=as_vec(tor['p']),as_vec(tor['a']),as_float_word(tor['R']),as_float_word(tor['r'])
    dis=sub(p,C); A2,B2=dot(A,A),dot(B,B)
    assert A2>0 and B2>0 and r>0 and R>s>0
    par=scale(A,dot(dis,A)/A2);v=sub(dis,par);D=dot(v,v)
    assert D>0 and dot(v,A)==0
    t,u=isqrt(D.numerator),isqrt(D.denominator)
    sq=F(t,u)if t*t==D.numerator and u*u==D.denominator else None
    rootD=D if sq is None else F(0)
    constant=sub(tuple(a+b for a,b in zip(C,par)),T)
    origin=tuple(Q(x,(r/D)*y,D)if sq is None else scalar(x+(r/sq)*y,rootD)for x,y in zip(constant,v))
    w2=(dot(origin,origin),2*dot(origin,A),scalar(A2,rootD))
    zw=(dot(origin,B),scalar(dot(A,B),rootD))
    z2=tuple(x/B2 for x in multiply(zw,zw))
    w2perp=minus(w2,z2)
    term=(w2[0]+R*R-s*s,*w2[1:])
    poly=minus(multiply(term,term),tuple(x*(4*R*R)for x in w2perp))
    seq=sturm(poly)
    assert len(poly)==5
    squarefree=len(seq[-1])==1
    return seq,A2,D,r,squarefree


def check_point(role,index,p,cy,tor):
    seq,A2,D,r,squarefree=cylinder_generator_chart(p,cy,tor)
    boxes={}
    for k,b in enumerate(BOUNDS):
        boxes[str(k)]=across(seq,-b,b)
    local=split_boxes(seq,-BOUNDS[0],BOUNDS[0])
    h0,h1=box_absolute(*(x-r for x in root_bounds(D)))
    distances=[]
    for a,b in local:
        u,v=box_absolute(a,b)
        distances.append([str(root_bounds(h0*h0+A2*u*u)[0]),str(root_bounds(h1*h1+A2*v*v)[1])])
    return dict(role=role,index=index,normA2=str(A2),squarefree=squarefree,globalRoots=real_all(seq),
                originPolynomialSign=value(seq[0],0).sign(),cylinderProjectionDistanceBoundsMetres=list(map(str,(h0,h1))),
                totalByAxialExtent=boxes,isolatedWithinFirstExtent=[[str(a),str(b)]for a,b in local],
                storedPointDistanceToRootsMetres=distances)


def run(r):
    st=r['stored'];tor,= [s for s in st['supports'] if s['type']=='TORUS']
    cy,= [s for s in st['supports']if s['type']=='CYLINDER']
    samples=[]
    for k,(role,obj)in enumerate([st['start'],st['end']]):
        assert role in ('L','T') and obj
        samples.append(check_point('limit-'+role,k,as_vec(obj[0]),cy,tor))
    for k,words in enumerate(r['chart'][1:-1]):
        samples.append(check_point('interior chart',k,as_vec(words),cy,tor))
    for k,(words,tolerance)in enumerate(st['vertices']):
        assert words
        samples.append(check_point('stored EDGE vertex',k,as_vec(words),cy,tor))
    return dict(h=r['h'],edge=r['edge'],code=r['code'],curve=r['curve'],samples=samples)


if __name__=='__main__':
    d=F(2);X=scalar(1,d)
    assert Q(F(1),F(-1),d).sign()<0 and Q(F(2),F(-1),d).sign()>0
    p=sturm((scalar(-2,d),scalar(0,d),X))
    assert real_all(p)==2 and across(p,-2,-1)==1 and across(p,-1,1)==0 and across(p,1,2)==1
    r=[r for r in map(json.loads,sys.stdin)if (r['h'],r['edge']) in TARGET]
    assert len(r)==len(TARGET)
    print(json.dumps(dict(halfWidthsMetreParameter=list(map(str,BOUNDS)),
                          checked=[run(q)for q in sorted(r,key=lambda x:x['edge'])]),sort_keys=True,separators=(',',':')))
