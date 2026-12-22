from collections import Counter
from pathlib import Path
import json
import sys

S=Path(sys.argv[1])
p=S/'EXP2213/check.py'
exec(compile(p.read_text().split('out=[]',1)[0],str(p),'exec'),globals())
caps={r['h']:r for r in json.loads((S/'EXP2239/proof.json').read_bytes())['sources']}
peers={(r['h'],u['peerFace']):u for r in json.loads((S/'EXP2216/proof.json').read_bytes())['completeFaceEdgesWithBothSupports'] for u in r['exactHalfTurns']}

def radial(P,O,A):
    return sub(sub(P,O),mul(A,dot(sub(P,O),A)/sq(A)))

def arc(r,f,q,L,O,A,R):
    assert r['status']=='joined'
    own,=[u for u in r['uses'] if u['fin']==f['id']]
    other,=[u for u in r['uses'] if u['fin']==f['opposite']]
    assert own['face']==q['id'] and own['loop']==L['id'] and own['surface']==q['plane']
    assert own['vertex']==f['end'] and other['vertex']==f['start']
    c=r['source'];M,N,X=[v(c,k) for k in ('centre','normal','x_axis')]
    rr,=v(c,'radius')
    P,T=[decode(j['point']) for j in (other,own)]
    tests=dict(circleFrameNotUnitOrthogonal=not ortho(N,X),circleNormalNotParallelToAxis=bool(sq(cross(N,A))),
               centreOffAxis=bool(sq(radial(M,O,A))),radiusDiffers=rr!=R,
               finPointOffCircle=any(dot(sub(t,M),N) or sq(sub(t,M))!=rr*rr for t in (P,T)),
               finPointsNotAntipodal=add(P,T)!=mul(M,2))
    failed=[key for key,val in tests.items() if val]
    if failed:return None,failed
    k=sense(r['curveSense'])*sense(own['finSense'])
    Q=mul(cross(N,sub(P,M)),k)
    winding=sign(dot(N,A))*k
    return (P,T,M,Q,winding),[]

def generator(f,O,A,R):
    L=f.get('line')
    if not L:return None,['ownLineOrReciprocalFinWithheld']
    P,T=map(decode,L['points'])
    Q,D=[decode(L[k]) for k in ('org','dir')]
    k=sense(L['curveSense'])*sense(L['finSense'])
    tests=dict(identicalFinPoints=P==T,zeroLineDirection=not sq(D),lineNotParallelToAxis=bool(sq(cross(D,A))),
        lineSenseDiffers=dot(sub(T,P),D)*k<=0,finPointOffLine=any(sq(cross(sub(t,Q),D)) for t in (P,T)),
        finPointOffCylinder=any(sq(radial(t,O,A))!=R*R for t in (P,T)))
    failed=[key for key,val in tests.items() if val]
    return (None,failed) if failed else ((P,T),[])

def same_half(a,b):
    return not sq(cross(a,b)) and dot(a,b)>0

def orientations(low,high,face,surface):
    k=sense(face)*sense(surface)
    return low*k==1 and high*k==-1

out=[]; counts=Counter()
for z in json.load(sys.stdin):
    cap=caps[z['h']]
    assert z['status']=='boundedNativeRoster' and cap['orientedFinitePlanarRegion']
    assert (z['expanded'],z['body'],z['config'])==(cap['frame'],cap['body'],cap['config'])
    rims={r['edge']:r for r in z['rims']}
    for q in z['planar']:
        source=peers[z['h'],q['id']]
        assert source['peerSurface']==q['plane']['id'] and source['peerType']=='CYLINDER'
        row=dict(h=z['h'],frame=z['expanded'],config=z['config'],code=z['code'],body=z['body'],
                 face=q['id'],surface=q['plane']['id'],capFace=cap['face'],capEdge=source['edge'])
        out.append(row)
        assert all(q[k] for k in ('allLoopBacklinks','literalLoopEnd','optionalPreviousLinksAgree','shellBodyRoutesAgree'))
        L,=q['loops']
        assert L['allFinBacklinks'] and len(L['fins'])==4
        F0=L['fins']
        f=next(j for j,u in enumerate(F0) if u['typedCurve']=='CIRCLE')
        F0=F0[f:]+F0[:f]
        a,x,b,y=F0
        assert [u['typedCurve'] for u in F0]==['CIRCLE','LINE','CIRCLE','LINE']
        assert len({u['edge'] for u in F0})==len({u['start'] for u in F0})==4
        assert all(u['start'] is not None and u['end']==w['start'] for u,w in zip(F0,F0[1:]+F0[:1]))
        O,A,X=[v(q['plane'],k) for k in ('pvec','axis','x_axis')]
        R,=v(q['plane'],'radius')
        assert ortho(A,X) and R>0
        ar=[arc(rims[u['edge']],u,q,L,O,A,R) for u in (a,b)]
        ln=[generator(u,O,A,R) for u in (x,y)]
        arcs,line=[[pair[0] for pair in k] for k in (ar,ln)]
        fail={str(i['edge']):r[1] for i,r in zip((a,b,x,y),ar+ln) if r[1]}
        row.update(loop=L['id'],loopEdges=[u['edge'] for u in F0],faceSense=q['faceSense'],
            surfaceSense=q['surfaceSense'],literalUnitFrame=sq(A)==sq(X)==1,exactFiniteHalfTurns=[j is not None for j in arcs],
            exactGenerators=[j is not None for j in line],terminalVerticesJoin=False,sameRadialHalf=False,
            finiteOrientedHalfCylinder=False,failedBoundaryTests=fail)
        if any(j is None for j in arcs+line):
            counts['literalBoundaryWithheld']+=1
            continue
        P,T,M,U,k=arcs[0];Q,S0,C,V,n=arcs[1]
        axial=dot(sub(C,M),A)
        row['terminalVerticesJoin']=line==[(T,Q),(S0,P)] and bool(axial)
        row['sameRadialHalf']=same_half(U,V)
        low,high=(k,n) if axial>0 else (n,k)
        row['finiteOrientedHalfCylinder']=bool(row['terminalVerticesJoin'] and row['sameRadialHalf'] and
            orientations(low,high,q['faceSense'],q['surfaceSense']))
        if row['finiteOrientedHalfCylinder']:
            assert not same_half(U,mul(V,-1))
            assert not orientations(high,low,q['faceSense'],q['surfaceSense'])
            assert not orientations(low,high,dict(zip('+-','-+'))[q['faceSense']],q['surfaceSense'])
            counts['finiteOrientedHalfCylinder']+=1
        else:
            counts['trimOrOrientationWithheld']+=1
assert len(out)==6 and counts==dict(finiteOrientedHalfCylinder=4,literalBoundaryWithheld=2)
print(json.dumps(dict(counts=counts,sources=out),sort_keys=True,separators=(',',':')))
