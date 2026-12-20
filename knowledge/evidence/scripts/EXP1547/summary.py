"""Count only source-bound ellipse supports and directed stored trims."""
from collections import Counter
import json
from pathlib import Path
import sys

a=json.loads(Path(sys.argv[1]).read_text())
assert len(a)==len({(r['h'],r['config'],r['edge'])for r in a})
out={}
for group,raw,frames in (('original',499,146),('net',3189,358)):
    k=[r for r in a if r['group']==group]
    m=[r for r in k if r['guardedOrthogonalFrame']]
    t=[r for r in k if 'senseOrderOK'in r]
    w=[r for r in m if 'senseOrderOK'in r]
    assert len(k)==raw and len(m)==frames
    assert all(r['senseOrderOK'] and r['literalWholeTurnsBelowSpan']==0 for r in t)
    assert not any(r['literalEqualRadii'] for r in k)
    supports={}
    for kind in ('PLANE','CYLINDER'):
        joined=[s for r in m for s in r['testedOwnedSupports']if s['kind']==kind]
        exact=[s for s in joined if s['exactWholeEllipse']]
        bad=[s['maximumWholeEllipseMissBoundsMetresTimes1e27']for s in joined if not s['exactWholeEllipse']]
        assert all(lo>0 for lo,hi in bad)
        supports[kind]=dict(tested=len(joined),exact=len(exact),
            maximumDistanceAmongNonmatches=dict(lowestLower=min(l for l,u in bad),highestUpper=max(u for l,u in bad)))
    for field in ('points','vertices'):
        assert all(max(y for x,y in r[field+'DirectBounds'])<max(x for x,y in r[field+'SwappedBounds'])for r in w)
    out[group]=dict(edges=len(k),parts=len({r['h'] for r in k}),orthogonal=len(m),wrapped=len(t),wrappedWithOrthogonalAxes=len(w),
        groupsBySaveCode=Counter(r['code']for r in k),
        wrappedPhaseCrossings=sum(r['wrappedPhaseFloors'][0]!=r['wrappedPhaseFloors'][1]for r in t),
        unwrapped=len(k)-len(t),
        wrappedWithExactIncidentPlane=sum(any(s['exactWholeEllipse']for s in r['testedOwnedSupports'])for r in w),
        testsWithOverrides=sum(any(t['curveOverride']for t in r['finRoles'])for r in m),
        supports=supports,wrappedLargestIntervalEnds=dict(
            toWrapper=max(u for r in w for l,u in r['pointsDirectBounds']),
            toVertex=max(u for r in w for l,u in r['verticesDirectBounds'])))
print(json.dumps(out,sort_keys=True,separators=(',',':')))
