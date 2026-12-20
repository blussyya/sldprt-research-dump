from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
import json
import math
import struct
import sys


def vv(span):
    if span is None:
        return None
    val=[]
    for word in span['words']:
        x=struct.unpack('>d',bytes.fromhex(word))[0]
        if not math.isfinite(x) or x==-3.14158e13:
            return None
        val.append(F(x))
    return tuple(val)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def cross(a,b):
    return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))


def sign(x):
    return (x>0)-(x<0)


def distance_bin(q):
    if not q:
        return None
    k=(q.numerator.bit_length()-q.denominator.bit_length())//2
    while F(2)**(2*k)>q:k-=1
    while F(2)**(2*k+2)<=q:k+=1
    assert F(2)**(2*k)<=q<F(2)**(2*k+2)
    return [k,k+1]


def d2(x,y):
    v=sub(x,y)
    return dot(v,v)


def audit(r):
    raw={k:v for k,v in r.items() if k not in ['slots','endpoints']}
    if r['status']!='bound':
        return raw
    spans=r['slots']
    raw['fieldOffsets']={k:[v['start'],v['end']] if v else None for k,v in spans.items()}
    raw['actualEndpointWords']=[{k:z[k] for k in ['v','p']}|{'offsets':[z['xyz']['start'],z['xyz']['end']]} for z in r['endpoints']]
    S={k:vv(v) for k,v in spans.items()}
    V=[vv(z['xyz']) for z in r['endpoints']]
    needed=['lineOrigin','lineDirection','param1','param2']
    if any(S[k] is None for k in needed):
        return {**raw,'status':'missing or null affine input'}
    if any(p is None for p in V):
        return {**raw,'status':'missing or null native endpoint'}
    o,d=S['lineOrigin'],S['lineDirection']
    q=dot(d,d)
    if not q:
        return {**raw,'status':'zero literal LINE direction'}
    t,u=S['param1'][0],S['param2'][0]
    if t==u:
        return {**raw,'status':'zero literal parameter interval'}
    if any(r[k] not in ('+','-') for k in ('trimSense','lineSense')):
        return {**raw,'status':'unverified stored sense words'}
    expect=(1 if r['trimSense']==r['lineSense'] else -1)
    T=[S['trim1'],S['trim2']]
    P=[tuple(x+v*y for x,y in zip(o,d)) for v in (t,u)]
    D=[dot(sub(v,o),d) for v in V]
    geom=sign(D[1]-D[0])
    bins=lambda rows:[None if x is None else distance_bin(d2(p,x)) for p,x in zip(P,rows)]
    tested={
        'directionExactlyUnit':q==1,
        'sourceParameterOrderSign':sign(u-t),
        'parameterOrderAgreesSenses':sign(u-t)==expect,
        'actualVertexOrderSign':geom,
        'actualVertexOrderAgreesSenses':geom==expect,
        'trimPointsPresent':[p is not None for p in T],
        'rawAffinePointEqualsTrim':[p==q for p,q in zip(P,T)],
        'rawAffinePointEqualsFinVertex':[p==q for p,q in zip(P,V)],
        'rawAffinePointEqualsReversedFinVertex':[p==q for p,q in zip(P,V[::-1])],
        'trimPointEqualsActualVertex':[p==q for p,q in zip(T,V)],
        'finVertexOnLiteralInfiniteLine':[not any(cross(sub(x,o),d)) for x in V],
        'trimPointOnLiteralInfiniteLine':[None if x is None else not any(cross(sub(x,o),d)) for x in T],
        'rawAffineToTrimGapPow2Metres':bins(T),'rawAffineToFinGapPow2Metres':bins(V)}
    passing=(q==1 and tested['parameterOrderAgreesSenses'] and tested['actualVertexOrderAgreesSenses'] and
             all(tested['rawAffinePointEqualsTrim']) and all(tested['rawAffinePointEqualsFinVertex']))
    if passing:
        assert t!=u and P[0]!=P[1] and P==V==T and not any(tested['rawAffinePointEqualsReversedFinVertex'])
        ordered=sorted(V)
        canonical=[[(x.numerator,x.denominator) for x in v] for v in ordered]
        tested['unorderedExactSegmentDigest']=sha256(json.dumps(canonical,separators=(',',':')).encode()).hexdigest()
        tested['finiteLengthPow2Metres']=distance_bin((u-t)**2)
    return {**raw,'status':'exact finite LINE cut' if passing else 'finite trim not certified',**tested}


frames=[]
counts=Counter()
for f in json.load(sys.stdin):
    rows=[audit(r) for r in f['data']]
    for r in rows:
        counts[r['status']]+=1
    fields={k:f[k] for k in ['h','code','config','stream','frame','offsets','bytes','streamDigest','expandedDigest']}
    frames.append({**fields,'rows':rows})
P=[(f,r) for f in frames for r in f['rows'] if r['status']=='exact finite LINE cut']
summary={
 'matchingFrameRecords':len(P),
 'digestDistinctFrameRecords':len({(f['expandedDigest'],r['edge']) for f,r in P}),
 'exactSegmentSignatures':len({r['unorderedExactSegmentDigest'] for f,r in P}),
 'savedFileConfigEdgeIdKeys':len({(f['h'],f['config'],r['edgeId']) for f,r in P}),
 'distinctExpandedFrames':len({f['expandedDigest'] for f,r in P})}
print(json.dumps({'counts':counts,'summary':summary,'frames':frames},sort_keys=True,separators=(',',':')))
