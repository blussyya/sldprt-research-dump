from collections import Counter
from fractions import Fraction as Q
from math import isqrt
import json
import struct
import sys

S = 10**40
NIL = Q(-3.14158e13)


def values(s):
    return tuple(Q(v[0]) for v in struct.iter_unpack('>d',bytes.fromhex(s)))


def scalar(s):
    v, = values(s)
    return v


def dot(x,y):
    return sum(a*b for a,b in zip(x,y,strict=True))


def radial(P,V,label):
    O,A,X = map(lambda k: values(V[k]), ('pvec','axis','x_axis'))
    assert dot(A,A)==dot(X,X)==1 and dot(A,X)==0
    U = tuple(x-y for x,y in zip(P,O,strict=True))
    z = dot(U,A)
    r2 = dot(U,U)-z*z
    R = scalar(V['radius'])
    t = scalar(V['sin_half_angle'])/scalar(V['cos_half_angle'])
    if label!='stored signed axis':
        t = -t
    rho = R+t*z
    assert rho>0 and r2>=0
    return r2,rho


def signed_bin(r2,rho):
    # Integer square root gives the adjacent decimal grid points around radius.
    x = isqrt((r2*S*S).numerator//(r2*S*S).denominator)
    lo = Q(x,S)
    high = lo if lo*lo==r2 else Q(x+1,S)
    assert lo*lo<=r2<=high*high
    sg = (r2>rho*rho)-(r2<rho*rho)
    b = sorted((sg*(lo-rho),sg*(high-rho)))
    assert b[0]>=0
    lower = b[0]*S
    upper = b[1]*S
    return sg,[str(lower.__floor__()),str(upper.__ceil__())]


def state(x):
    if x is None:
        return 'missing'
    v = scalar(x)
    return 'sentinel' if v==NIL else 'positive' if v>0 else 'zero' if not v else 'negative'


def compare(r2,rho,word):
    if state(word)!='positive':
        return state(word)
    T = scalar(word)
    lo,hi = rho-T,rho+T
    return 'below' if (lo<0 or r2>lo**2) and r2<hi**2 else 'equal' if (lo>=0 and r2==lo**2) or r2==hi**2 else 'above'


def plane_exact(P,V):
    O,A,X = map(lambda k: values(V[k]), ('pvec','normal','x_axis'))
    assert dot(A,A)>0
    return (dot(tuple(x-y for x,y in zip(P,O,strict=True)),A)==0,
            dot(A,A)==dot(X,X)==1 and dot(A,X)==0)


summary = Counter()
results = []
for f in json.load(sys.stdin):
    assert f['body']==2 and f['member']==1 and len(f['key'])==5
    slots = f['slots']
    assert slots['bodyResolution']== '3e45798ee2308c3a'
    vv = [values(v) if v else None for v in f['vertices']]
    assert f['peer']['name']=='PLANE'
    pp = [values(l) for l in f['limit']]
    ps = dict(limits=[],finVertices=[])
    for role,pts in [('limits',pp),('finVertices',vv)]:
        for i,P in enumerate(pts):
            if P is None:
                ps[role].append(None)
                continue
            peer,peer_unit = plane_exact(P,f['peer'])
            summary[(role,'on exact peer plane',str(peer))]+=1
            rec = {'exactPeerPlane':peer,'exactPeerFrame':peer_unit,'sameLIMITIndices':[j for j,L in enumerate(pp) if P==L]}
            for law in ('stored signed axis','opposite signed axis'):
                r2,rho = radial(P,f['cone'],law)
                sg,bin_ = signed_bin(r2,rho)
                summary[(role,law,'residual sign',str(sg))]+=1
                measures={'bodyResolution':[slots['bodyResolution']],'edgeTolerance':[slots['edgeTolerance']],
                          'faceTolerance':slots['faceTolerance'],'vertexTolerance':slots['vertexTolerance'] if role=='finVertices' else []}
                comp={k:[compare(r2,rho,w) for w in v] for k,v in measures.items()}
                for k,v in comp.items():
                    for x in v:
                        summary[(role,law,k,x)]+=1
                rec[law]={'absoluteRadialBinMetresTimes1e40':bin_,'sign':sg,'comparisons':comp}
            ps[role].append(rec)
    results.append({**{k:f[k] for k in ('key','edge','body','frame','member')},
                    'precisionWordStates':{k:[state(w) for w in z] if isinstance(z,list) else state(z) for k,z in slots.items()},'endpoints':ps})
assert len(results)==35 and len({x['edge'] for x in results})==35
print(json.dumps({'counts':[[*k,v] for k,v in sorted(summary.items())],'rows':sorted(results,key=lambda x:x['key']),
                  'bodyResolutionWord':'3e45798ee2308c3a'},sort_keys=True,separators=(',',':')))
