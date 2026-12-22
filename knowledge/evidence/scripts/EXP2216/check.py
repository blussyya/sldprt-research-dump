from collections import Counter,defaultdict
from pathlib import Path
import json
import sys

S=Path(sys.argv[1])
p=S/'EXP2213/check.py'
exec(compile(p.read_text().split('out=[]',1)[0],str(p),'exec'),globals())

def distance_bin(q):
    assert q>0
    n=(q.numerator.bit_length()-q.denominator.bit_length())//2
    while q<F(2)**(2*n):n-=1
    while q>=F(2)**(2*n+2):n+=1
    return n


def carrier(S,P,T):
    if S['type']!='PLANE':return 'otherSupport',None
    O,N=[v(S,k) for k in ('pvec','normal')]
    if not sq(N):return 'zeroPlaneNormal',None
    h=[dot(sub(U,O),N) for U in (P,T)]
    if not any(h):return 'exactWholeLineOnPlane',None
    return 'literalPlaneMismatch',[distance_bin(k*k/sq(N)) if k else None for k in h]

A={r['h']:r for r in json.loads((S/'EXP2214/proof.json').read_bytes())['sources']}
counts=Counter();out=[];facejoins=[]
for r in json.load(sys.stdin):
    assert r['status']=='boundedNativeRoster'
    prev=A[r['h']]
    assert r['expanded']==prev['frame'] and r['body']==prev['body'] and r['config']==prev['config']
    fs={a['id']:a for a in prev['faces']}; rows=[]
    for f in r['planar']:
        p0=fs[f['id']]
        assert p0['surface']==f['plane']['id']
        ls={i['id']:i for i in p0['loops']}
        O,N=[v(f['plane'],k) for k in ('pvec','normal')]
        assert sq(N)>0
        for L in f['loops']:
            g=ls[L['id']]
            if g['result'] not in ('completeStadiumLoop','completeStrictConvexPolygonLoop'):continue
            assert L['allFinBacklinks']
            for i in L['fins']:
                if i['typedCurve']!='LINE':continue
                if g['result']=='completeStadiumLoop':assert i['edge'] in g['lineEdges']
                P,T=line(i,O,N)
                assert P!=T
                row=dict(face=f['id'],loop=L['id'],fin=i['id'],edge=i['edge'],wholeFaceBoundary=p0['result'] in
                         ('completeRoundFaceBoundary','completeConvexPolygonOutline'),vertexIDs=[i['start'],i['end']])
                rows.append(row)
                u=i.get('peer')
                if not u:
                    row['result']='oppositeLoopOrSupportNotAdmitted'
                else:
                    assert u['sameLiveBody'] and u['currentIsCurveOwner']
                    assert u['id']==i['opposite'] and u['face']!=f['id'] and u['finSense']!=i['line']['finSense']
                    b=u['surface'];status,lo=carrier(b,P,T)
                    row.update(peer=u['id'],peerFace=u['face'],peerLoop=u['loop'],peerSurface=b['id'],
                               peerType=b['type'],result=status)
                    if lo is not None:row['ownEndpointDistanceMetreExponentsOnOppositePlane']=lo
                counts[row['result']]+=1
    circles={i['edge']:i for i in old[r['h']]['results'] if i['arc']=='halfTurn'}
    for f in prev['faces']:
        if f['result'] not in ('completeRoundFaceBoundary','completeConvexPolygonOutline'):continue
        X=[i for i in rows if i['face']==f['id']]
        assert len(X)==sum(2 if i['result']=='completeStadiumLoop' else i['count'] for i in f['loops'])
        assert all(i['result']=='exactWholeLineOnPlane' for i in X)
        B=[]
        for l in f['loops']:
            for e in l.get('halfTurnEdges',[]):
                z=circles[e]
                a,b=sorted(z['uses'],key=lambda i:i['face']!=f['id'])
                assert a['face']==f['id'] and b['face']!=f['id']
                assert a['status']==b['status']=='exactCompleteRing'
                B.append(dict(edge=e,peerFace=b['face'],peerSurface=b['surface'],peerType=b['type']))
        assert len(X)+len(B)==sum(i['count'] for i in f['loops'])
        facejoins.append(dict(h=r['h'],frame=r['expanded'],face=f['id'],
                              exactLineEdges=[i['edge'] for i in X],exactHalfTurns=B))
    if rows:out.append(dict(h=r['h'],code=r['code'],frame=r['expanded'],group=r['group'],config=r['config'],body=r['body'],results=rows))
print(json.dumps(dict(counts=counts,sources=out,completeFaceEdgesWithBothSupports=facejoins),sort_keys=True,separators=(',',':')))
