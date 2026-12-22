from collections import Counter
from pathlib import Path
import json
import sys

S=Path(sys.argv[1])
p=S/'EXP2213/check.py'
exec(compile(p.read_text().split('out=[]',1)[0],str(p),'exec'),globals())
prior={r['h']:r for r in json.loads((S/'EXP2214/proof.json').read_bytes())['sources']}
finite={(r['h'],r['face']):r for r in json.loads((S/'EXP2216/proof.json').read_bytes())['completeFaceEdgesWithBothSupports']}

def normal_chart(n,x):
    r=cross(x,cross(n,x))
    return sq(n)>0 and sq(x)>0 and not dot(n,x) and not sq(cross(n,r)) and dot(n,r)>0

def material_side(f,s,outer,*holes):
    k=sense(f)*sense(s)
    return outer*k==1 and len(holes)>0 and all(j*k==-1 for j in holes)

def flip(s):
    return dict(zip('+-','-+'))[s]

rows=[]; counts=Counter()
for z in json.load(sys.stdin):
    a=prior[z['h']]
    assert z['status']=='boundedNativeRoster'
    assert (z['expanded'],z['body'],z['config'],z['code'])==(a['frame'],a['body'],a['config'],a['code'])
    q,=z['planar']
    Q,=[u for u in a['faces'] if u['id']==q['id']]
    assert Q['result'] in ('completeRoundFaceBoundary','completeConvexPolygonOutline')
    assert q['plane']['id']==Q['surface'] and q['faceSense']==Q['faceSense']
    assert all(q[k] and Q[k] for k in ('allLoopBacklinks','literalLoopEnd','optionalPreviousLinksAgree','shellBodyRoutesAgree'))
    J={l['id']:l for l in q['loops']}
    K={l['id']:l for l in Q['loops']}
    o=Q['outerLoop']; holes=Q['innerLoops']
    assert len(holes)==1 and set(J)==set(K)=={o,*holes} and all(l['allFinBacklinks'] for l in q['loops']+Q['loops'])
    for i,L0 in K.items():
        F0=J[i]['fins']
        assert len(F0)==L0['count'] and sorted(f['typedCurve'] for f in F0)==L0['edgeTypes']
        assert len({f['edge'] for f in F0})==len(F0)==len(L0['orderedVertices'])
        tv={f['start']:f['end'] for f in F0}
        v0=L0['orderedVertices']
        assert tv==dict(zip(v0,v0[1:]+v0[:1]))
    exact=finite[z['h'],q['id']]
    assert exact['frame']==z['expanded']
    lines={f['edge'] for l in J.values() for f in l['fins'] if f['typedCurve']=='LINE'}
    arcs={f['edge'] for l in J.values() for f in l['fins'] if f['typedCurve']=='CIRCLE'}
    assert lines==set(exact['exactLineEdges']) and arcs=={f['edge'] for f in exact['exactHalfTurns']}
    N,X=[v(q['plane'],k) for k in ('normal','x_axis')]
    chart=normal_chart(N,X)
    f,s=q['faceSense'],q['surfaceSense']
    a0=K[o]['orientation']; b0,=[K[i]['orientation'] for i in holes]
    k=sense(f)*sense(s)
    ok=chart and material_side(f,s,a0,b0)
    controls=dict(invertFace=material_side(flip(f),s,a0,b0),
                  invertSurface=material_side(f,flip(s),a0,b0),
                  swapOuterAndHole=material_side(f,s,b0,a0),
                  invertOuterTraversal=material_side(f,s,-a0,b0),
                  invertHoleTraversal=material_side(f,s,a0,-b0),
                  nonorthogonalChart=normal_chart(N,add(X,N)))
    assert not any(controls.values()) and material_side(flip(f),flip(s),a0,b0)==ok
    rows.append(dict(h=z['h'],frame=z['expanded'],config=z['config'],code=z['code'],body=z['body'],
        face=q['id'],surface=q['plane']['id'],faceSense=f,surfaceSense=s,literalRightHandedPlaneChart=chart,
        literalUnitAxes=sq(N)==sq(X)==1,outerLoop=o,innerLoop=holes[0],outerOrientationAboutFaceNormal=a0*k,innerOrientationAboutFaceNormal=b0*k,
        exactLines=len(lines),exactHalfTurns=len(arcs),orientedFinitePlanarRegion=ok,falseControls=controls))
    counts.update(regions=int(ok),literalUnitCharts=int(sq(N)==sq(X)==1),loops=2,lines=len(lines),halfTurns=len(arcs),controls=len(controls))
assert counts==dict(regions=2,literalUnitCharts=1,loops=4,lines=10,halfTurns=6,controls=12)
print(json.dumps(dict(counts=counts,sources=rows),sort_keys=True,separators=(',',':')))
