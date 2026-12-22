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
def sign(x):
    return (x>0)-(x<0)

def unit_cmp(a,n2,b):
    s=sign(a)
    if s!=sign(b):
        return sign(s-sign(b))
    return s*sign(a*a-b*b*n2)

def unit_cells(d,h):
    assert dot(d,d)>0
    n2=dot(d,d)
    result=[]
    for a,b in zip(d,words(h)):
        lo,hi=cell(b)
        L,H=unit_cmp(a,n2,lo),unit_cmp(a,n2,hi)
        status=('below' if L<0 else 'above' if H>0 else 'midpointOdd'
                if (not L or not H) and a and not bit_even(b) else
                'signedZeroCompatible' if not a and not b else
                'midpointEven' if not L or not H else 'interior')
        result.append(status)
    return result


def pass_unit(r):
    return all(x not in {'below','above','midpointOdd'} for x in r)

def directed(d,h):
    s=dot(d,rational(h))
    assert s
    return tuple(sign(s)*x for x in d)

def anchor(P,d,h):
    A=[];satisfied=True
    for p,a,v in zip(P,d,words(h)):
        L,H=cell(v)
        if a:
            l,u=sorted(((L-p)/a,(H-p)/a))
            A.append((l,u,bit_even(v)))
        else:
            satisfied &= L<=p<=H and (L<p<H or bit_even(v))
    lo=max(l for l,u,b in A);hi=min(u for l,u,b in A)
    if not satisfied or lo>hi:return 'outside'
    if lo==hi and not all(l<lo<u or b for l,u,b in A):return 'oddMidpoint'
    return 'interior' if lo<hi else 'singletonTiesEven'

assert unit_cells((Q(-3),Q(4),Q(0)),struct.pack('>ddd',-0.6,0.8,-0.0).hex())==['interior','interior','signedZeroCompatible']
assert unit_cmp(Q(-3),Q(25),Q(-3,5))==0
assert anchor((Q(0),)*3,(Q(1),Q(0),Q(0)),struct.pack('>ddd',1,0,0).hex())=='interior'
assert anchor((Q(0),)*3,(Q(1),Q(0),Q(0)),struct.pack('>ddd',1,1,0).hex())=='outside'
z,=[r for r in json.load(sys.stdin) if r['anatomy']]
assert z['rawRegionRoutesComplete'] and not z['localsAdmitted']
wanted={q['face'] for q in z['anatomy']['failures']}
assert wanted=={159,286,304,370,386,399}
planes=[]; lines=[]
for i,r in z['anatomy']['planeRaw']:
    if i not in wanted and i!=306:continue
    q=classify(z,i,r)
    assert q['exactlyCoplanar'] and q['latentPlaneCompatibleTiesEven']
    pts=sorted(dict(r['Q']).items());P=rational(pts[0][1])
    d=[sub(rational(h),P) for _,h in pts[1:]]
    w=directed(next(cross(a,b) for a,b in combinations(d,2) if any(cross(a,b))),r['N'])
    cells=unit_cells(w,r['N'])
    X=rational(r['X'])
    planes.append(dict(face=i,surface=r['surface'],literalOnPlane=q['literalOnPlane'],
        originCompatibleTiesEven=q['tiesEvenOriginCompatible'],unitNormalCells=cells,
        unitNormalAndOriginCompatible=pass_unit(cells),literalTransversePerpendicular=dot(w,X)==0,
        literalTransverseUnit=dot(X,X)==1))
for i,r in z['anatomy']['lineRaw']:
    a,b=sorted(r['Q'],key=lambda x:x[1])
    assert a[1]=='+' and b[1]=='-' and a[0]!=b[0] and a[2]!=b[2]
    P,Q1=rational(a[3]),rational(b[3]); rawD,O=rational(r['D']),rational(r['O'])
    d=directed(sub(P,Q1),r['D'])
    off=[any(cross(sub(v,O),rawD)) for v in (P,Q1)]
    cells=unit_cells(d,r['D'])
    A=anchor(P,d,r['O'])
    lines.append(dict(edge=i,line=r['line'],points=[a[2],b[2]],offLine=off,
       endpointDirectionAgreesPlusFIN=dot(d,sub(P,Q1))>0,unitDirectionCells=cells,anchor=A,
       joint=pass_unit(cells) and A in {'interior','singletonTiesEven'}))
print(json.dumps(dict(h=z['h'],frame=z['frame'],config=z['config'],code=z['code'],body=z['body'],
  planes=sorted(planes,key=lambda r:r['face']),lines=sorted(lines,key=lambda r:r['edge'])),sort_keys=True))
