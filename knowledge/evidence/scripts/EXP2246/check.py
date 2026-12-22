import math,struct,json,sys,hashlib
from fractions import Fraction as Q
from itertools import combinations
def words(h):return [x[0] for x in struct.iter_unpack('>d',bytes.fromhex(h))]
def rational(h):return tuple(map(Q,words(h)))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def cross(a,b):return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))
def cell(x):
    q=Q(x)
    if x==0:
        z=Q(1,2**1075)
        return (-z,Q(0)) if math.copysign(1,x)<0 else (Q(0),z)
    return ((Q(math.nextafter(x,-math.inf))+q)/2,(Q(math.nextafter(x,math.inf))+q)/2)
def bit_even(x):
    return not (int.from_bytes(struct.pack('>d',x),'big')&1)
def bin2(x):
    assert x
    x=abs(x);k=x.numerator.bit_length()-x.denominator.bit_length()
    return k-(x<Q(2)**k)
def classify(z,face,raw):
    pts={k:rational(h) for k,h in raw['Q']}; keys=sorted(pts);q0=pts[keys[0]]
    vec=[sub(pts[k],q0)for k in keys[1:]]
    w=next((cross(a,b) for a,b in combinations(vec,2) if any(cross(a,b))),None)
    assert w is not None
    N=rational(raw['N']);O=rational(raw['O'])
    if dot(w,N)<0:w=tuple(-u for u in w)
    fail=[(k,dot(w,sub(pts[k],q0))) for k in keys if dot(w,sub(pts[k],q0))]
    out=dict(face=face,surface=raw['surface'],distinctPoints=len(keys),literalOnPlane=all(not dot(N,sub(P,O)) for P in pts.values()),
             exactlyCoplanar=not fail,noncoplanarPointCount=len(fail))
    if fail:
        ww=dot(w,w)
        out['offReferenceTripletDistanceSquaredLog2BinsMetresSquared']=[bin2(d*d/ww) for _,d in fail]
        out['offReferenceTripletPoints']=[k for k,d in fail]
        return out
    n=words(raw['N']);ob=words(raw['O'])
    bounds=[]; impossible=False
    for a,b in zip(w,n):
        l,h=cell(b)
        if not a:
            impossible|=not l<=0<=h
            continue
        x,y=sorted((l/a,h/a))
        bounds.append((x,y,bit_even(b)))
    lo=max(z[0] for z in bounds);hi=min(z[1] for z in bounds)
    feasible=not impossible and max(Q(0),lo)<=hi and hi>0
    ties=feasible and (hi>max(Q(0),lo) or all(a<lo<b or even for a,b,even in bounds))
    if feasible:
        s=(max(Q(0),lo)+hi)/2
        assert s>0 and all(cell(v)[0]<=s*a<=cell(v)[1] for a,v in zip(w,n))
        Nw=[s*a for a in w]
    target=dot(w,q0)
    A=[sorted((u*a,u*b)) for u,(a,b) in zip(w,map(cell,ob))]
    L=sum(a for a,b in A);H=sum(b for a,b in A)
    origin=L<=target<=H
    origin_ties=origin and (L<target<H or all(not u or bit_even(v) for u,v in zip(w,ob)))
    if origin:
        t=(target-L)/(H-L);assert 0<=t<=1
        corners=[cell(v)[::-1] if u<0 else cell(v) for u,v in zip(w,ob)]
        P=[(1-t)*a+t*b for a,b in corners]
        assert dot(P,w)==target
    if ties and origin_ties:
        def rounds(y,x):
            if y==0:return x==0
            return struct.pack('>d',float(y))==struct.pack('>d',x)
        assert all(rounds(y,x) for y,x in zip(Nw,n))
        assert all(rounds(y,x) for y,x in zip(P,ob))
        out['witnessRetainsAllWords']=True
        out['signedZeroOneSidedWithZeroCompatible']=True
        out['witnessSHA256']=hashlib.sha256(json.dumps([[str(v) for v in k] for k in (Nw,P)],separators=(',',':')).encode()).hexdigest()
    out.update(storedNormalParallel=not any(cross(w,N)),
        closedNormalCellHasPositiveScalar=bool(feasible),tiesEvenNormalScalarCompatible=bool(ties),
        closedOriginCellReachesPlaneOffset=origin,tiesEvenOriginCompatible=origin_ties,
        latentPlaneCompatibleClosed=bool(feasible and origin),
        latentPlaneCompatibleTiesEven=bool(ties and origin_ties))
    return out
z,=[r for r in json.load(sys.stdin) if r['anatomy']]
wanted={q['face'] for q in z['anatomy']['failures']}
assert wanted=={159,286,304,370,386,399}
allQ=[classify(z,i,r) for i,r in z['anatomy']['planeRaw']]
bad=[r for r in allQ if r['face'] in wanted]
controls=[r for r in allQ if r['face'] not in wanted and r['literalOnPlane']]
assert len(bad)==6 and len(controls)==8
print(json.dumps(dict(h=z['h'],frame=z['frame'],config=z['config'],code=z['code'],cases=bad,control=controls[0]),sort_keys=True))
