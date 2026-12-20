"""Compare bounded pcurves with both saved rectangles and exact vertex witnesses."""
from fractions import Fraction as F
from itertools import permutations
import json
import sys


def q(x):
    return tuple(map(F,x))


def off(x,span):
    a,b=span
    if x<a:
        return x-a
    if x>b:
        return x-b
    return F(0)


def exact_dist2(a,b):
    return sum((x-y)**2 for x,y in zip(a,b))


def pair(a,b):
    matches = [[exact_dist2(v,w) for w in b] for v in a]
    same=sum(all(matches[i][p[i]]==0 for i in range(2))for p in permutations(range(2)))
    return dict(ordered=[[x==0 for x in row]for row in matches],
                exactBijections=same,closestSquaredLengths=[str(min(row))for row in matches])


def run(r):
    out={k:r[k]for k in ('h','face','edge','fin','peer','peerFace','peerBasis','ownTrim','ownSp','ownCurve','peerTrim','peerSp','bits')}
    a=tuple(map(F,r.pop('knots')))
    controls=[q(r['uv'][i:i+2])for i in range(0,len(r['uv']),2)]
    a0,a1=q(r['params'])
    assert a0!=a1 and sorted((a0,a1))==[a[0],a[-1]]
    ends=controls[::len(controls)-1]
    if a0>a1:
        ends=ends[::-1]
    out['trimFullDomain']=True
    out['trimDirection']=+1 if a1>a0 else -1
    for k in ('original','extended'):
        box=[q(s)for s in r[k]]
        def blocked(c):
            return [off(v,r)for v,r in zip(c,box)]
        out[k]=dict(endExcess=[[str(x)for x in blocked(c)]for c in ends],
                    allHullPointsInside=all(not any(blocked(c))for c in controls),
                    outsideEndpoints=sum(any(blocked(c))for c in ends),
                    outsideControls=sum(any(blocked(c))for c in controls))
    own,peer,nv=([q(s)for s in r[k]]for k in ('ownPts','peerPts','nv'))
    out['ownPeer']=pair(own,peer)
    out['ownVertices']=pair(own,nv)
    out['peerVertices']=pair(peer,nv)
    return out


print(json.dumps([run(r)for r in json.load(sys.stdin)],sort_keys=True,separators=(',',':')))
