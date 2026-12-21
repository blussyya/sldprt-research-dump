from collections import Counter
from pathlib import Path
import json
import sys

S=Path(sys.argv[1])
p=S/'EXP2156/check.py'
exec(compile(p.read_text().split('counts=Counter()',1)[0],str(p),'exec'),globals())

def orientation(s):
    assert s in ('+','-')
    return 1 if s=='+' else -1

def finite_kind(a,b,sign):
    c=a[0]*b[1]-a[1]*b[0]
    d=a[0]*b[0]+a[1]*b[1]
    if not c:
        assert d in (-1,1)
        return 'sameEndpoint' if d==1 else 'halfTurn'
    return 'shorterThanHalf' if c*sign>0 else 'longerThanHalf'

data=json.load(sys.stdin)
counts=Counter();families=Counter();out=[]
for z in data:
 if z['status']!='boundedNativeRoster':
    counts[z['status']]+=1
    continue
 counts['scopedNativeFiles']+=1
 result=[]
 for r in z['rims']:
    counts['allDirectCircleEdges']+=1
    if r['status']!='joined':
        counts[r['status']]+=1
        continue
    counts['actualReciprocalFiniteEdge']+=1
    a=r['source'];M,N,X=[v(a,k)for k in ('centre','normal','x_axis')]
    R,=v(a,'radius')
    if not ortho(N,X) or R<=0:
        counts['literalCircleFrameRefusal']+=1;continue
    U,V=mul(X,R),mul(cross(N,X),R)
    # The nine points prove polynomial inclusion, not a tessellation.
    probes=[add(M,mul(add(mul(U,1-t*t),mul(V,2*t)),F(1,1+t*t))) for t in range(-4,5)]
    rings=[]
    for u in r['uses']:
        k,d=support_on_ring(u['surface'],M,U,V,probes)
        rings.append(dict(fin=u['fin'],face=u['face'],vertex=u['vertex'],surface=u['surface']['id'],
                          type=u['surface']['type'],status=k))
    outPoints=[]
    for u in r['uses']:
        P=[F(struct.unpack('>d',bytes.fromhex(w))[0]) for w in u['point']]
        W=sub(P,M)
        outPoints.append((not dot(W,N),sq(W)==R*R,(dot(W,X)/R,dot(W,cross(N,X))/R)))
    faceKey='+'.join(sorted(q['type']for q in rings))
    goodSup=all(q['status']=='exactCompleteRing' for q in rings)
    goodPts=all(q[0] and q[1] for q in outPoints)
    angle=None;sense=None
    if goodSup and goodPts:
        A,B=(q[2]for q in outPoints)
        assert sq(A)==sq(B)==1
        u,v0=r['uses']
        sense=orientation(r['curveSense'])*orientation(u['finSense'])
        ss=orientation(r['curveSense'])*orientation(v0['finSense'])
        assert sense==-ss
        # Each FIN starts at the opposite FIN's owned vertex (EXP1992).
        angle=finite_kind(B,A,sense)
        assert angle==finite_kind(A,B,ss)
        if angle!='sameEndpoint':
            families[faceKey+' '+angle]+=1;counts['exactSimpleFiniteArc']+=1
        else:counts['coincidentSavedPositions']+=1
    if not goodSup and any(q['status']=='strictWholeLocusMismatch' for q in rings):counts['strictIncidentRingRefusal']+=1
    if not goodPts:counts['savedPointMissesCircle']+=1
    result.append(dict(edge=r['edge'],circle=r['circle'],arc=angle,directionInSavedFrame=sense,
                       uses=rings,points=[[q[0],q[1]]for q in outPoints]))
 out.append(dict(h=z['h'],group=z['group'],code=z['code'],config=z['config'],frame=z['expanded'],
                 stream=z['stream'],body=z['body'],results=result))
print(json.dumps(dict(counts=counts,families=families,sources=out),sort_keys=True,separators=(',',':')))
