"""Verify embedded planar loops of direct LINE and CIRCLE trims."""
from functools import cmp_to_key
from fractions import Fraction as F
from itertools import combinations, product
import json
import sys


def sign(x):
    return (x > 0) - (x < 0)


class R:
    """A rational plus one signed rational multiple of a square root."""

    def __init__(self, a=0, b=0, d=0):
        self.a, self.b, self.d = F(a), F(b) if d else F(0), F(d)
        assert self.d >= 0

    def __neg__(self):
        return R(-self.a, -self.b, self.d)

    def __add__(self, x):
        x = x if isinstance(x, R) else R(x)
        assert not self.b or not x.b or self.d == x.d
        return R(self.a + x.a, self.b + x.b, self.d if self.b else x.d)

    __radd__ = __add__

    def __sub__(self, x):
        return self + -x

    def __rsub__(self, x):
        return -self + x

    def __mul__(self, x):
        assert not isinstance(x, R)
        return R(self.a*x, self.b*x, self.d)

    __rmul__ = __mul__

    def sign(self):
        a,b = sign(self.a),sign(self.b)
        if not a or not b or a == b:
            return a or b
        return a*sign(self.a*self.a-self.b*self.b*self.d)

    def cmp(self, x):
        a=R(self.a-x.a,self.b,self.d)
        t,u=a.sign(),sign(x.b)
        if not t or not u or t!=u:
            return sign(t-u)
        w=R(a.a*a.a+a.b*a.b*a.d-x.b*x.b*x.d,2*a.a*a.b,a.d)
        return t*w.sign()


def S(x):
    return x.sign() if isinstance(x,R) else sign(x)


def cross(a,b):
    return a[0]*b[1]-a[1]*b[0]


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def pt(o,d,t):
    return tuple(x+y*t for x,y in zip(o,d))


def equal(p,q):
    return not any(S(x) for x in sub(p,q))


def quadratic(a,b,c):
    D=b*b-4*a*c
    assert a>0
    if D<0:return []
    if D==0:return [(R(-b/(2*a)),0)]
    return [(R(-b/(2*a),F(-1)/(2*a),D),-1),(R(-b/(2*a),F(1)/(2*a),D),1)]


class Profile:
    def __init__(self,r):
        A=tuple(map(F,r['normal']))
        k=max(range(3),key=lambda i:abs(A[i]))
        i,j=(k+1)%3,(k+2)%3
        self.face=r['faceSense']*sign(A[k])
        def project(p):return F(p[i]),F(p[j])
        t,u=A[i]/A[k],A[j]/A[k]
        self.g=(1+t*t,t*u,1+u*u)
        self.loops=[]
        for w in r['loops']:
            loop=[]
            for e in w['loop']:
                p=dict(e)
                p['ends']=[(n,project(x))for n,x in (z for z in e['points']if z)]
                p['kind']=e['kind']
                if p['kind']!='line':
                    p['c']=project(e['center'])
                    p['r']=F(e['radius'])
                    p['s']=e['sense']*sign(e['axis'][k])
                    assert p['r']>0 and p['s'] in (-1,1)
                loop.append(p)
            self.loops.append(loop)

    def dot(self,x,y):
        a,b,c=self.g
        return a*x[0]*y[0]+b*(x[0]*y[1]+x[1]*y[0])+c*x[1]*y[1]

    def hits(self,o,d,circle):
        x=sub(o,circle['c'])
        return quadratic(self.dot(d,d),2*self.dot(x,d),self.dot(x,x)-circle['r']**2)

    def on_arc(self,e,p,strict=False):
        if e['kind']=='ring':
            return True
        (_,a),(_,b)=e['ends']
        if equal(a,p) or equal(b,p):
            return not strict
        c=e['c']
        a,b,x=sub(a,c),sub(b,c),sub(p,c)
        s=e['s']
        A,B,K=S(s*cross(a,x)),S(s*cross(x,b)),S(s*cross(a,b))
        if K>=0:
            return A>=0 and B>=0
        return A>=0 or B>=0

    def equal_circle_hits(self,e,f):
        if any(z['kind']=='ring' for z in (e,f)):
            return None
        e0,e1=(x for _,x in e['ends'])
        f0,f1=(x for _,x in f['ends'])
        if any(self.on_arc(f,x,True)for x in (e0,e1)) or any(self.on_arc(e,x,True)for x in (f0,f1)):
            return None
        same=equal(e0,f0) and equal(e1,f1)
        rev=equal(e0,f1) and equal(e1,f0)
        if (same and e['s']==f['s'])or(rev and e['s']==-f['s']):
            return None
        return [x for x in (e0,e1)if equal(x,f0)or equal(x,f1)]

    def intersections(self,e,f):
        if e['kind']=='line':
            (_,o),(_,x)=e['ends']
            d=sub(x,o)
            if f['kind']=='line':
                (_,p),(_,y)=f['ends']
                v=sub(y,p)
                n=cross(d,v)
                w=sub(p,o)
                if n:
                    a,b=cross(w,v)/n,cross(w,d)/n
                    return [pt(o,d,a)] if 0<=a<=1 and 0<=b<=1 else []
                if cross(w,d):
                    return []
                k=0 if d[0] else 1
                a,b=sorted(((p[k]-o[k])/d[k],(y[k]-o[k])/d[k]))
                a,b=max(a,F(0)),min(b,F(1))
                return None if a<b else [pt(o,d,a)] if a==b else []
            return [p for t,_ in self.hits(o,d,f)
                if S(t)>=0 and S(t-1)<=0 and self.on_arc(f,p:=pt(o,d,t))]
        if f['kind']=='line':
            return self.intersections(f,e)
        u=sub(f['c'],e['c'])
        if u==(0,0):
            return self.equal_circle_hits(e,f) if e['r']==f['r'] else []
        # In coordinates relative to the first centre, subtract the
        # two circle equations to obtain the exact radical axis.
        m=(2*self.dot(u,(1,0)),2*self.dot(u,(0,1)))
        k=self.dot(u,u)+e['r']**2-f['r']**2
        o=pt(e['c'],(1,0),k/m[0]) if m[0] else pt(e['c'],(0,1),k/m[1])
        d=(-m[1],m[0])
        return [p for t,_ in self.hits(o,d,e)
            if self.on_arc(e,p:=pt(o,d,t)) and self.on_arc(f,p)]

    def ray(self,loop,o,d):
        events=[]
        for e in loop:
            if e['kind']=='line':
                (_,a),(_,b)=e['ends']
                v=sub(b,a)
                w=sub(a,o)
                n=cross(d,v)
                if not n:
                    if not cross(w,d):
                        return None
                    continue
                t,p=cross(w,v)/n,cross(w,d)/n
                if t<0 or p<0 or p>1:
                    continue
                if not t or p in (0,1):
                    return None
                events.append((R(t),sign(n)))
                continue
            for t,s in self.hits(o,d,e):
                if S(t)<0:
                    continue
                p=pt(o,d,t)
                if not self.on_arc(e,p):
                    continue
                if not s or not S(t) or any(equal(p,x)for _,x in e['ends']):
                    return None
                events.append((t,s*e['s']))
        return events

    def boundary_winding(self,loop):
        if len(loop)==1 and loop[0]['kind']=='ring':
            return loop[0]['s']
        points=[p for e in loop for _,p in e['ends']]
        arcs=[e for e in loop if e['kind']=='arc']
        # Each projected world-coordinate radius is at most the raw
        # circle radius. The ray starts outside that enclosing box.
        x=min([p[0]for p in points]+[e['c'][0]-e['r']for e in arcs])-1
        levels=sorted({p[1]for p in points}|{e['c'][1]+F(m,2)*e['r']for e in arcs for m in (-2,-1,0,1,2)})
        tries=levels+[(a+b)/2 for a,b in zip(levels,levels[1:])]
        for y in tries:
            t=self.ray(loop,(x,y),(F(1),F(0)))
            if not t:
                continue
            t.sort(key=cmp_to_key(lambda a,b:a[0].cmp(b[0])))
            if len(t)%2 or sum(s for _,s in t):
                raise ValueError('winding events fail closure')
            v=-t[0][1]
            if any(s!=v*(-1 if j%2==0 else 1)for j,(_,s)in enumerate(t)):
                raise ValueError('winding events fail alternation')
            return v
        raise ValueError('no guarded winding ray')

    def winding(self,loop,p):
        for j in range(33):
            t=self.ray(loop,p,(F(1),F(j)))
            if t is not None:
                w=sum(s for _,s in t)
                if abs(w)>1:
                    raise ValueError('winding outside simple-loop range')
                return w
        raise ValueError('no guarded containment ray')

    @staticmethod
    def ring(loop):
        return loop[0] if len(loop)==1 and loop[0]['kind']=='ring' else None

    def contains(self,a,b):
        ra,rb=self.ring(a),self.ring(b)
        first=lambda l:next(x for e in l for _,x in e['ends'])
        if ra and rb:
            # Intersection of the boundaries has already been refused.
            return rb['r']<ra['r'] and bool(self.winding(a,rb['c']))
        if not rb:
            return bool(self.winding(a,first(b)))
        if self.winding(b,first(a)):
            return False
        # A's boundary is all outside B's disk because there are no
        # contacts and one point is outside. The centre is a valid
        # containment witness for B in A.
        return bool(self.winding(a,rb['c']))

    def check(self):
        comparisons=0
        contacts=0
        for i,L in enumerate(self.loops):
            for j,M in enumerate(self.loops[i:],i):
                pairs=combinations(range(len(L)),2) if i==j else ((k,l)for k in range(len(L))for l in range(len(M)))
                for k,l in pairs:
                    comparisons+=1
                    a,b=L[k],M[l]
                    v=self.intersections(a,b)
                    if v is None:
                        raise ValueError('overlapping boundary supports')
                    adj=i==j and ((k+1)%len(L)==l or (l+1)%len(L)==k)
                    allowed=[x for q,x in a['ends']for p,y in b['ends']if q==p and equal(x,y)] if adj else []
                    if not all(any(equal(p,q)for q in allowed)for p in v) or not all(any(equal(p,q)for q in v)for p in allowed):
                        raise ValueError('boundary contact other than adjacent raw vertex')
                    contacts+=len(v)
        I=[self.boundary_winding(x)*self.face for x in self.loops]
        outer=[i for i,s in enumerate(I)if s==1]
        if len(outer)!=1:
            raise ValueError('not one outward loop')
        lies=[[i,j]for i,a in enumerate(self.loops)for j,b in enumerate(self.loops)if i!=j and self.contains(a,b)]
        o=outer[0]
        if lies!=[[o,j]for j in range(len(self.loops))if j!=o]:
            raise ValueError('incomplete or nested outer/inner containment')
        return dict(status='embedded simple-sweep plane loops',outer=o,orientation=I,
            contacts=contacts,pairChecks=comparisons,containments=lies)


def controls():
    assert R(0,1,2).cmp(R(0,1,3))<0
    assert R(0,1,2).cmp(R(0,F(1,2),8))==0
    assert R(2,-1,2).cmp(R(0,1,F(1,9)))>0
    f=Profile(dict(normal=[0,0,1],faceSense=1,loops=[]))
    F2=lambda a,b:(F(a),F(b))
    arc=lambda p,q,s:dict(kind='arc',c=F2(0,0),r=F(1),s=s,ends=[(0,p),(1,q)])
    p,q=F2(1,0),F2(-1,0)
    a,b=arc(p,q,1),arc(q,p,1)
    assert len(f.intersections(a,b))==2
    assert f.intersections(a,arc(q,p,-1))is None
    line=dict(kind='line',ends=[(2,F2(-2,1)),(3,F2(2,1))])
    assert len(f.intersections(a,line))==1 and not f.intersections(b,line)
    line=dict(kind='line',ends=[(2,F2(0,-2)),(3,F2(0,2))])
    assert len(f.intersections(a,line))==len(f.intersections(b,line))==1
    assert f.boundary_winding([a,b])==1
    assert f.winding([a,b],F2(0,0))==1 and f.winding([a,b],F2(0,3))==0
    corners=[[-1,-1,0],[1,-1,0],[1,1,0],[-1,1,0]]
    shell=[dict(kind='line',points=[[i,corners[i]],[(i+1)%4,corners[(i+1)%4]]])for i in range(4)]
    shell[1].update(kind='arc',center=[1,0,0],radius=1,axis=[0,0,1],sense=1)
    hole=dict(kind='ring',points=[None,None],center=[0,0,0],radius=0.5,axis=[0,0,1],sense=-1)
    s=dict(normal=[0,0,1],faceSense=1,loops=[dict(loop=shell),dict(loop=[hole])])
    assert Profile(s).check()['containments']==[[0,1]]
    hole['radius']=1
    try:
        Profile(s).check()
    except ValueError as e:
        assert str(e)=='boundary contact other than adjacent raw vertex'
    else:
        raise AssertionError('tangent hole admitted')
    g=Profile(dict(normal=[3,4,0],faceSense=1,loops=[]))
    assert g.g==(1,0,F(25,16))


controls()
out=[]
for line in sys.stdin:
    r=json.loads(line)
    q={k:r[k]for k in ('h','group','code','config','face')}
    q['loopDigests']=[x['chainDigest']for x in r['loops']]
    q['primitiveCounts']=[[sum(e['kind']==k for e in x['loop'])for k in ('line','arc','ring')]for x in r['loops']]
    profile=Profile(r)
    try:
        q.update(profile.check())
    except ValueError as e:
        q['status']=str(e)
    # This is a control, not a replacement rule. Complement each
    # finite arc independently without changing endpoint or FIN order.
    arcs=[e for loop in profile.loops for e in loop if e['kind']=='arc']
    initial=[e['s']for e in arcs]
    assert 1<=len(arcs)<=4
    accepts=[]
    for signs in product((1,-1),repeat=len(arcs)):
        for e,s,m in zip(arcs,initial,signs):
            e['s']=s*m
        try:
            profile.check()
        except ValueError:
            continue
        accepts.append([i for i,v in enumerate(signs)if v==-1])
    assert ([] in accepts)==(q['status']=='embedded simple-sweep plane loops')
    q['passingComplementControls']=accepts
    out.append(q)
assert len(out)==38
print(json.dumps(sorted(out,key=lambda q:(q['h'],q['face'])),sort_keys=True,separators=(',',':')))
