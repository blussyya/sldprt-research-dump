"""Prove finite literal-line width against independent stored endpoint pairs."""
from fractions import Fraction as F
from functools import total_ordering
import json
import math
import sys

def vec(x):
    assert len(x)==3 and all(math.isfinite(a) for a in x)
    return [F(a) for a in x]
def sub(a,b):return [x-y for x,y in zip(a,b)]
def add(a,b):return [x+y for x,y in zip(a,b)]
def scale(a,t):return [x*t for x in a]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def norm(a):return dot(a,a)
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def zero(a):return not any(a)
def sign(x):return (x>0)-(x<0)
def sense(x):return {'+':1,'-':-1}[x]
@total_ordering
class QRoot:
    """A rational plus a rational multiple of one positive square root."""
    def __init__(self,a,b,s):
        self.a,self.b,self.s=F(a),F(b),s
    def coerce(self,v):
        if isinstance(v,QRoot):
            assert self.s==v.s
            return v
        return QRoot(v,0,self.s)
    def __neg__(self):return QRoot(-self.a,-self.b,self.s)
    def __add__(self,v):
        v=self.coerce(v)
        return QRoot(self.a+v.a,self.b+v.b,self.s)
    __radd__=__add__
    def __sub__(self,v):return self+-self.coerce(v)
    def __rsub__(self,v):return self.coerce(v)+-self
    def __mul__(self,v):
        v=self.coerce(v)
        return QRoot(self.a*v.a+self.b*v.b*self.s,self.a*v.b+self.b*v.a,self.s)
    __rmul__=__mul__
    def __truediv__(self,v):
        v=self.coerce(v)
        q=v.a*v.a-v.b*v.b*self.s
        assert q
        return self*QRoot(v.a/q,-v.b/q,self.s)
    def __rtruediv__(self,v):return self.coerce(v)/self
    def position(self):
        a,b=sign(self.a),sign(self.b)
        if not a:return b
        if not b or a==b:return a
        return a*sign(self.a*self.a-self.b*self.b*self.s)
    def __bool__(self):return bool(self.position())
    def __eq__(self,v):return not bool(self-v)
    def __lt__(self,v):return (self-v).position()<0

def fraction(x):return [x.numerator,x.denominator]
def number(x):
    if isinstance(x,QRoot):
        if not x.b:return fraction(x.a)
        return dict(rational=fraction(x.a),radicalCoefficient=fraction(x.b),radicand=fraction(x.s))
    return fraction(x)
def power(v):
    if not v:return None
    if isinstance(v,QRoot):
        low,high=-1074,1025
        assert F(2)**(2*low)<=v<F(2)**(2*high)
        while low+1<high:
            m=(low+high)//2
            if F(2)**(2*m)<=v:low=m
            else:high=m
        return [low,high]
    k=(v.numerator.bit_length()-v.denominator.bit_length())//2
    while F(2)**(2*k)>v:k-=1
    while F(2)**(2*k+2)<=v:k+=1
    return [k,k+1]
def report_squared(x):
    return dict(squared=number(x),pow2Metres=power(x))
def project_point(x,a,b):
    d=sub(b,a)
    if not norm(d):return F(0),norm(sub(x,a))
    t=max(F(0),min(F(1),dot(sub(x,a),d)/norm(d)))
    return t,norm(sub(x,add(a,scale(d,t))))
def width(A,B):
    leads=[project_point(x,*B) for x in A]
    follows=[project_point(x,*A) for x in B]
    forward,reverse=max(t for p,t in leads),max(t for p,t in follows)
    pointwise=max(norm(sub(a,b)) for a,b in zip(A,B))
    return dict(literalToOther=report_squared(forward),otherToLiteral=report_squared(reverse),
                hausdorff=report_squared(max(forward,reverse)),sameLinearPhase=report_squared(pointwise),
                literalEndpointClosest=[number(t)for t,d in leads],otherEndpointClosest=[number(t)for t,d in follows],
                endpointDistances=[report_squared(norm(sub(a,b)))for a,b in zip(A,B)])
def support(s,origin,d):
    r={k:v for k,v in s.items()if k!='params'}
    if s['kind'] not in ('PLANE','CYLINDER'):return {**r,'status':'outside analytic scope'}
    z=s['params'];p,n=vec(z['p']),vec(z['n']);V=sub(origin,p)
    if zero(n):return {**r,'status':'zero support direction'}
    if s['kind']=='PLANE':
        position=dot(n,V)==0
        direction=dot(n,d)==0
    else:
        radius=F(z['r']);X=cross(V,n)
        position=radius>0 and norm(X)==radius*radius*norm(n)
        direction=zero(cross(n,d))
    return {**r,'position':position,'direction':direction,'entireLine':position and direction}
def examine(r):
    base={k:r[k]for k in ('edge','edgeId','trim','line','body','auxiliary','ownership')}
    if 'reason'in r:return {**base,'status':r['reason']}
    C=r['lineData']
    try:O,D=vec(C['p']),vec(C['d'])
    except (AssertionError,ValueError,TypeError):return {**base,'status':'invalid literal LINE words'}
    FS=[support(s,O,D) for s in r['FS']]
    base['supports']=FS
    if not all(s.get('entireLine') for s in FS):return {**base,'status':'both literal supports not proved'}
    if all(s['kind']=='CYLINDER' for s in FS):
        sa,sb=[s['params'] for s in r['FS']]
        delta=sub(vec(sa['p']),vec(sb['p']))
        dd=norm(cross(delta,D))/norm(D)
        r1,r2=F(sa['r']),F(sb['r'])
        relation='distinct axes, both supports contain the line'
        if not dd and r1==r2:relation='coincident nominal cylinders'
        elif dd==(r1+r2)**2:relation='externally tangent distinct cylinders'
        elif dd==(r1-r2)**2:relation='internally tangent distinct cylinders'
        base['cylinderRelation']=dict(kind=relation,axisSeparationSquared=fraction(dd),
                      radiusDifferenceSquared=fraction((r1-r2)**2),radiusSumSquared=fraction((r1+r2)**2))
    if all(s['kind']=='PLANE' for s in FS):
        if zero(cross(*(vec(s['params']['n'])for s in r['FS']))):
            return {**base,'status':'both planes coincide, no unique dual line'}
    if {s['kind']for s in FS}=={'PLANE','CYLINDER'}:
        P,CY=(next(s['params']for s in r['FS'] if s['kind']==k)for k in ('PLANE','CYLINDER'))
        A=vec(P['n'])
        d2=dot(A,sub(vec(CY['p']),vec(P['p'])))**2/norm(A)
        r2=F(CY['r'])**2
        base['planeCylinderRelation']=dict(axisPlaneDistanceSquared=fraction(d2),radiusSquared=fraction(r2),
                infiniteCommonGeneratorCount=1 if d2==r2 else 2 if d2<r2 else 0)
    if not r['ownership']['trimOwnedByEdge']:return {**base,'status':'wrapper owner not linked to this EDGE'}
    if r['auxiliary']:return {**base,'status':'independent FIN curve retained'}
    dd=norm(D)
    if not dd:return {**base,'status':'literal zero direction'}
    if dd==1:inv=F(1)
    else:
        sn,sd=math.isqrt(dd.numerator),math.isqrt(dd.denominator)
        inv=F(sd,sn) if sn*sn==dd.numerator and sd*sd==dd.denominator else QRoot(0,1/dd,dd)
    T=r['trimData'];V=r['vertices']
    if T['u1'] is None or T['u2'] is None or not all(V) or V[0]['id']==V[1]['id']:
        return {**base,'status':'direct finite parameters or two distinct vertices unavailable'}
    t,u=F(T['u1']),F(T['u2'])
    if t==u:return {**base,'status':'zero span'}
    if sign(u-t)!=sense(T['sense'])*sense(C['sense']):
        return {**base,'status':'recorded span direction not established'}
    A=[add(O,scale(D,x*inv))for x in (t,u)]
    B=[vec(x['p']) for x in V]
    U=[vec(T['p1']),vec(T['p2'])]
    if norm(sub(B[1],B[0]))==0:return {**base,'status':'coincident actual vertices'}
    # Parameters measure physical distance on the unchanged literal LINE.
    actualParameters=[dot(sub(x,O),D)*inv for x in B]
    offsets=[norm(cross(sub(x,O),D))/dd for x in B]
    cutSpread=sorted([t,u])
    actualOutside=[z<cutSpread[0]or z>cutSpread[1]for z in actualParameters]
    return {**base,'status':'exact literal finite segment on both supports',
            'vertexIds':[p['id']for p in V],'parameterDirection':sign(u-t),'directionNormSquared':fraction(dd),
            'parameterField':'quadratic exact' if isinstance(inv,QRoot) else 'rational exact',
            'vertexMissToUnboundedLine':[report_squared(x)for x in offsets],
            'vertexProjectedOutsideLiteralCut':actualOutside,
            'projectedParameterDifference':[number(x-y) for x,y in zip(actualParameters,(t,u))],
            'wrapper':width(A,U),'vertices':width(A,B),'oppositeOrderedVertexDistance':width(A,B[::-1])['sameLinearPhase'],
            'wrapperVsVertices':width(U,B)}
# Close signs and inverses against integer identities before reading source data.
a=QRoot(0,1,F(2))
assert a*a==2 and 7-5*a<0 and 3-2*a>0 and (1+a)*(1/(1+a))==1
assert power((3-2*a)*(3-2*a))==[-3,-2]
out=[]
for f in json.load(sys.stdin):
    out.append({k:v for k,v in f.items()if k!='rows'}|{'rows':[examine(r)for r in f['rows']]})
print(json.dumps(out,sort_keys=True,separators=(',',':')))
