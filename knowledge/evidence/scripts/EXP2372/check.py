from collections import defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
import json
import sys

P = Path(sys.argv[1])
code = (P / 'check.py').read_text().split('\nS=Path(sys.argv[1])')[0]
exec(compile(code, str(P / 'check.py'), 'exec'), globals())
prior = {r['h']: r for r in json.loads((P / 'proof.json').read_bytes())}


def add(a, b):
    return tuple(x+y for x,y in zip(a,b,strict=True))


def mul(a, c):
    return tuple(x*c for x in a)


def sum_vec(rows):
    k = (0,0,0)
    for a in rows:
        k = add(k,a)
    return k


def sign(t):
    return (t>0)-(t<0)


def sense(f):
    assert f['c']['sense'] in ('+','-')
    return 1 if f['c']['sense']=='+' else -1


def mag3(a):
    v=sq(a)
    n=math.isqrt(v.numerator)
    d=math.isqrt(v.denominator)
    assert n*n==v.numerator and d*d==v.denominator and d>0
    return Q(n,d)


def winding_sum(poly):
    a, *tail = poly
    return sum_vec(cross(dis(b,a),dis(c,a)) for b,c in zip(tail,tail[1:]))


def whole_volume(R):
    row=prior.pop(R['h'])
    assert all(R[k]==row[k] for k in R if k!='geometry')
    g={q['id']:q for q in R['geometry']}
    witnessed=run(g)
    assert all(witnessed[k]==row[k] for k in witnessed if k not in ('shellRoutes', 'finiteCarrierBounds'))
    assert json.dumps(witnessed['shellRoutes'],sort_keys=True)==json.dumps(row['shellRoutes'],sort_keys=True)
    byface=defaultdict(list)
    for l in row['orderedLoops']:
        byface[l['face']].append(l)
    point=lambda k:vec(g[k],'pvec')
    centre=lambda n:vec(n,'centre')
    radius=lambda n:vec(n,'radius')[0]
    ps=defaultdict(list)
    circles=defaultdict(list)
    wall=[]
    pl=[]
    for k, ll in sorted(byface.items()):
        f=g[k]
        s=g[ll[0]['surface']]
        assert f['p']['surface']==s['id'] and s['p']['owner']==k
        m=sense(s)*sense(f)
        supp=vec(s,'normal' if s['type']=='PLANE' else 'axis')
        origin=vec(s,'pvec')
        for l in ll:
            u=l['fins']
            assert l['surface']==s['id']
            if len(u)==1 and u[0]['curveType']=='CIRCLE':
                e=u[0];c=g[e['curve']]
                z=e['traversalParameterSign']
                N=mul(vec(c,'normal'),z)
                assert sq(N)==1 and radius(c)>0
                circles[k].append((c,N))
                if s['type']=='PLANE':
                    assert not any(cross(N,supp)) and dot(dis(centre(c),origin),supp)==0
                continue
            assert s['type']=='PLANE' and len(u)==4 and all(e['curveType']=='LINE' for e in u)
            vv=[point(e['startPoint']) for e in u]
            assert vv[1:]+vv[:1]==[point(e['endPoint']) for e in u]
            area=mul(winding_sum(vv),Q(1,2))
            assert area!= (0,0,0) and not any(cross(area,supp))
            assert sign(dot(area,supp))==m
            ps[k].append((vv,area))
        if s['type']=='CYLINDER':
            assert sq(supp)==1 and len(circles[k])==2 and not ps[k]
            cs=circles[k]
            h=abs(dot(dis(centre(cs[1][0]),centre(cs[0][0])),supp))
            assert h>0 and radius(s)==radius(cs[0][0])==radius(cs[1][0])
            assert all(not any(cross(dis(centre(c),origin),supp)) for c,_ in cs)
            assert {dot(n,supp) for _,n in cs}=={-1,1}
            wall.append((s['id'],supp,m,h,radius(s),[centre(c) for c,_ in cs]))
        else:
            assert s['type']=='PLANE'
            pl.append((s['id'],k,supp,m,origin))
    a=Q(0); b=Q(0)
    area_sum=(0,0,0); circle_area_sum=(0,0,0)
    for _,k,_,_,_ in pl:
        for vv,area in ps[k]:
            a+=dot(vv[0],area)
            area_sum=add(area_sum,area)
        for c,n in circles[k]:
            cA=mul(n,radius(c)**2)
            b+=dot(centre(c),cA)
            circle_area_sum=add(circle_area_sum,cA)
    assert not any(area_sum) and not any(circle_area_sum)
    b+=sum(2*m*r*r*h for _,_,m,h,r,_ in wall)
    return (a/3,b/3), ps, wall, pl



def physical_model(r, ps, walls, planes):
    if not walls:
        v = set(p for loops in ps.values() for vv,_ in loops for p in vv)
        assert len(v)==8 and len(planes)==6 and len(ps)==6
        G = mul(sum_vec(v), Q(1,len(v)))
        det = []
        for _,k,n,m,O in planes:
            (vv,W),=ps[k]
            h=[dot(dis(p,O),mul(n,m)) for p in v]
            assert max(h)==0 and h.count(0)==4 and dot(dis(G,O),mul(n,m))<0
            A,B,C,D=vv
            for b,c in ((B,C),(C,D)):
                x=dot(dis(A,G),cross(dis(b,G),dis(c,G)))
                assert x>0
                det.append(x)
        return (sum(det)/6,Q(0)), len(det), 'convex face fans to an interior point'
    axis=walls[0][1]
    assert sq(axis)==1 and all(not any(cross(axis,n)) for _,n,_,_,_,_ in walls)
    q=[(u,m,h,r,C) for u,_,m,h,r,C in walls]
    term=[(dot(O,axis),ps[k][0][1]) for _,k,n,m,O in planes if not any(cross(n,axis)) and ps[k]]
    if term:
        assert all(m==-1 for _,m,_,_,_ in q)
        (lo,A0),(hi,A1)=sorted(term)
        assert hi>lo and mag3(A0)==mag3(A1) and add(A0,A1)==(0,0,0)
        assert len(walls)==13
        return (mag3(A0)*(hi-lo),-sum(r*r*h for _,_,h,r,_ in q)),len(q),'rectangular prism minus disjoint bore bands'
    assert len(q)==2
    (u0,m0,h0,r0,C0),(u1,m1,h1,r1,C1)=sorted(q,key=lambda x:x[1])
    assert (m0,m1)==(-1,1) and r0<r1 and h0==h1 and set(C0)==set(C1) and h0>0
    return (Q(0), (r1*r1-r0*r0)*h0),2,'coaxial annular cross-section times axial height'


def atan_bounds(inv,n):
    t=Q(1,inv)
    S=sum((-1)**i*t**(2*i+1)/(2*i+1) for i in range(n))
    E=(-1)**n*t**(2*n+1)/(2*n+1)
    return sorted((S,S+E))


def volume_interval(A,B):
    a,b=atan_bounds(5,48)
    c,d=atan_bounds(239,48)
    pi=(16*a-4*d,16*b-4*c)
    assert Q(3141592653589793,10**15)<pi[0]<pi[1]<Q(3141592653589794,10**15)
    l,h=sorted(A+B*x for x in pi)
    assert 0<l<=h
    scale=10**15
    L=(l*scale).__floor__()
    H=(h*scale).__ceil__()
    assert H-L==1
    return [L,H]


rows=json.load(sys.stdin)
result=[]
for R in rows:
    a,ps,wall,pl=whole_volume(R)
    b,n,kind=physical_model(R,ps,wall,pl)
    assert a==b
    A,B=a
    H=volume_interval(A,B)
    coeff=sha256(json.dumps([str(x) for x in a],separators=(',',':')).encode()).hexdigest()
    changed=[A,B]
    if wall:
        _,_,orientation,length,radius,_=wall[-1]
        changed[1]-=4*orientation*length*radius*radius/3
    else:
        k=next(k for _,k,_,_,_ in pl if dot(ps[k][0][0][0],ps[k][0][1]))
        poly,W=ps[k][0]
        changed[0]-=2*dot(poly[0],W)/3
    assert tuple(changed)!=a
    result.append(dict(source=R['h'], code=R['code'], frame=R['frame'], route=R['route']['kind'],
                planeFaces=len(pl), fullCylinders=len(wall), independentCheck=kind,
                independentTerms=n, bothExactCoefficientsMatch=True, polynomialDigest=coeff,
                volumeIntervalMM3Times1e6=H, oppositeFaceChangesExactIntegral=True))
assert not prior
print(json.dumps(sorted(result,key=lambda r:r['source']),sort_keys=True,separators=(',',':')))
