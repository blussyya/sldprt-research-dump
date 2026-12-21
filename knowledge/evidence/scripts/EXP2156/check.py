from collections import Counter,defaultdict
from fractions import Fraction as F
import json
import struct
import sys

def v(a,k):
    return [F(struct.unpack('>d',bytes.fromhex(w))[0])for w in a['vals'][k]]
def dot(a,b):return sum(p*q for p,q in zip(a,b))
def sq(a):return dot(a,a)
def mul(a,t):return [p*t for p in a]
def add(a,b):return [p+q for p,q in zip(a,b)]
def sub(a,b):return [p-q for p,q in zip(a,b)]
def cross(a,b):return [a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3]for i in range(3)]
def ortho(N,X):return sq(N)==sq(X)==1 and not dot(N,X)
def sign(z):return int(z>0)-int(z<0)

def support_on_ring(S,M,U,V,points):
    role=S['type']
    if role not in ('PLANE','CYLINDER','CONE','TORUS','SPHERE'):return ('supportNotChecked',None)
    K=v(S,'normal' if role=='PLANE' else 'axis')
    J=v(S,'x_axis')
    O=v(S,'pvec' if role in ('PLANE','CYLINDER','CONE') else 'centre')
    if role=='PLANE':
        if not sq(K):return ('nonzeroPlaneGuard',None)
        fn=lambda P:dot(sub(P,O),K)
        has_positive_branch=True
    elif not ortho(K,J):
        return ('exactSupportFrameGuard',None)
    elif role=='CYLINDER':
        R,=v(S,'radius')
        assert R>0
        fn=lambda P:sq(cross(sub(P,O),K))-R*R
        has_positive_branch=True
    elif role=='CONE':
        R,=v(S,'radius');s,=v(S,'sin_half_angle');c,=v(S,'cos_half_angle')
        assert R>=0 and c>0
        fn=lambda P:c*c*sq(cross(sub(P,O),K))-(R*c+s*dot(sub(P,O),K))**2
        z=R*c+s*dot(sub(M,O),K)
        has_positive_branch=z>0 and z*z>s*s*(dot(U,K)**2+dot(V,K)**2)
    elif role=='SPHERE':
        R,=v(S,'radius')
        assert R>0
        fn=lambda P:sq(sub(P,O))-R*R
        has_positive_branch=True
    else:
        R,=v(S,'major_radius');r,=v(S,'minor_radius')
        if not R>r>0:return ('ringTorusGuard',None)
        fn=lambda P:(sq(sub(P,O))+R*R-r*r)**2-4*R*R*sq(cross(sub(P,O),K))
        has_positive_branch=True
    samples=tuple(map(fn,points))
    k=sum(bool(p) for p in samples)
    if k:
        return ('strictWholeLocusMismatch',[k,sum(p>0 for p in samples),sum(p<0 for p in samples)])
    if not has_positive_branch:return ('positiveConeBranchUnproved',None)
    if role=='PLANE':assert not (fn(M) or dot(K,U) or dot(K,V))
    return ('exactCompleteRing',None)

counts=Counter();types=defaultdict(Counter);sources=[]
data=json.load(sys.stdin)
for z in data:
    results=[];c=Counter()
    for r in sorted(z['rims'],key=lambda q:q['edge']):
        assert r['status']=='joined'
        a=r['source'];M,N,X=[v(a,k)for k in ('centre','normal','x_axis')]
        R,=v(a,'radius')
        assert R>0
        # Nine exact tan-half-angle samples exhaust the degree-eight numerator.
        if not ortho(N,X):
            c['edgeExactCircleFrameGuard']+=1
            results.append(dict(edge=r['edge'],circle=r['circle'],status='exactCircleFrameGuard'))
            continue
        U=mul(X,R);V=mul(cross(N,X),R)
        assert sq(U)==sq(V)==R*R and not dot(U,V)
        points=[add(M,mul(add(mul(U,1-t*t),mul(V,2*t)),F(1,1+t*t))) for t in range(-4,5)]
        assert len({tuple(p)for p in points})==9
        uses=[]
        for u in r['uses']:
            surf=u['surface']
            status,diag=support_on_ring(surf,M,U,V,points)
            c['use_'+status]+=1;types[surf['type']][status]+=1
            uses.append(dict(fin=u['fin'],face=u['face'],surface=surf['id'],type=surf['type'],
                             ownerSameFace=u['owner']==u['face'],status=status,witnessSigns=diag))
        verdict='twoExact' if all(u['status']=='exactCompleteRing' for u in uses) else (
            'oneOrMoreStrict' if any(u['status']=='strictWholeLocusMismatch' for u in uses) else 'notCertified')
        c['edge_'+verdict]+=1
        results.append(dict(edge=r['edge'],circle=r['circle'],status=verdict,uses=uses))
    body0=(z['vertexless'] and z['edges']=={'CIRCLE':z['previous'][2]} and len(results)==z['previous'][2])
    c['fullBodyCircleRoster']=int(body0)
    if body0 and c['edge_twoExact']==z['previous'][2]:c['fullRingIncidenceOnly']=1
    if body0 and c['edge_oneOrMoreStrict']:c['fullRingRosterStrictRefusal']=1
    counts.update(c)
    sources.append(dict(h=z['h'],group=z['group'],code=z['code'],config=z['config'],body=z['body'],
                        frame=z['expanded'],stream=z['stream'],counts=c,roster=z['previous'],results=results))
assert len(sources)==121 and sum(len(z['results'])for z in sources)==974
print(json.dumps(dict(counts=counts,byType=types,sources=sources),sort_keys=True,separators=(',',':')))
