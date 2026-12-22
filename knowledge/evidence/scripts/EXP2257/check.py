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
        P=[(1-t)*a+t*b if u else Q(v) for (a,b),u,v in zip(corners,w,ob)]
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

assert unit_cells((Q(-3),Q(4),Q(0)),struct.pack('>ddd',-0.6,0.8,-0.0).hex())==['interior','interior','signedZeroCompatible']
assert unit_cmp(Q(-3),Q(25),Q(-3,5))==0

def audit(raw, face):
    q=classify(None,face,raw)
    pts=sorted(dict(raw['Q']).items()); P=rational(pts[0][1])
    V=[sub(rational(h),P) for _,h in pts[1:]]
    n=rational(raw['N']); x=rational(raw['X'])
    w=next(cross(a,b) for a,b in combinations(V,2) if any(cross(a,b)))
    if q['exactlyCoplanar']:
        assert dot(w,n)
        if dot(w,n)<0:w=tuple(-a for a in w)
        cells=unit_cells(w,raw['N'])
        q.update(unitNormalCells=cells,unitAndOriginCompatible=q['tiesEvenOriginCompatible'] and pass_unit(cells),
            literalTransversePerpendicular=dot(w,x)==0, literalTransverseUnit=dot(x,x)==1)
    else:
        chosen=None
        for i,j,k in combinations(range(len(pts)),3):
            P=rational(pts[i][1]); D=sub(rational(pts[j][1]),P);E=sub(rational(pts[k][1]),P)
            n0=cross(D,E)
            if not any(n0):continue
            chosen=next(([pts[m][0],bin2(val*val/dot(n0,n0))] for m,(_,h) in enumerate(pts)
                        if (val:=dot(sub(rational(h),P),n0))),None)
            if chosen:break
        assert chosen is not None
        q['noncoplanarPointWitness']=dict(base=[pts[t][0] for t in (i,j,k)],
            off=chosen[0],distanceSquaredBinMetresSquared=chosen[1])
    return q

out=[]
for r in json.load(sys.stdin):
    t,=[t for t in r['frames'] if t['localGeometry']['faces']]
    g=t['localGeometry']
    f0={k['face']:k for k in g['faces'] if k['surfaceType']=='PLANE'}
    assert g['completeShells']
    result=[audit(a['planeRaw'],i) for i,a in f0.items()]
    assert sum(not q['literalOnPlane'] for q in result)==sum(not q['allLiteralPlanePoints'] for q in f0.values())
    opposed=[]
    for (i,a),(j,b) in combinations(f0.items(),2):
        a,b=a['planeRaw'],b['planeRaw']
        n,m=(tuple(k['faceSense']*k['surfaceSense']*x for x in rational(k['N'])) for k in (a,b))
        if not any(cross(n,m)) and dot(n,m)<0 and (not f0[i]['allLiteralPlanePoints'] or not f0[j]['allLiteralPlanePoints']):
            opposed.append([i,j])
    c={k:r[k] for k in ('h','code','scope','selection')}
    c.update(frame={k:t[k] for k in ('source','encoding','unresolved','expandedDigest','streamDigest','bytes','used') if k in t},littleEndian=g['littleEndian'],
        opposedSavedOrientedNormalFacePairs=opposed,faces=result)
    out.append(c)
print(json.dumps(out,sort_keys=True,separators=(',',':')))
