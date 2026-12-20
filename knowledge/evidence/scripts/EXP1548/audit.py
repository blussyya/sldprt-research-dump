"""Audit polynomial carrier scope and orientation refusals."""
from collections import Counter
import json
import lzma
import sys

P=json.load(lzma.open(sys.argv[1],'rt'))
assert len(P)==len({(p['h'],p['config'],p['edge'],p['fin']) for p in P})==48
assert all(p['topo'] and p['sameSurface'] and not p['joinOriginal'] and p['originalType'] is None for p in P)
A=[p for p in P if p['status']=='bounded polynomial carrier']
assert len(A)==44 and sum(p['spans'] for p in A)==236
assert all(p['axisExactParallel'] and p['exactCenterMember'] and all(p['perSpanContainedInHalfPlane']) for p in A)
assert all(p['maxWitnessLocusDistanceLowerZm']>0 and p['wholeLocusDistanceUpperZm']>=p['maxWitnessLocusDistanceLowerZm'] for p in A)
out={'allStatus':Counter(p['status'] for p in P)}
for direction in (True,False):
    R=[p for p in A if p['sameEdgeAngularDirection']==direction]
    assert len(R)==(40 if direction else 4)
    out['direction agrees' if direction else 'direction disagrees']={
       'count':len(R),'parts':len({p['h'] for p in R}),
       'wholeDistanceUpperMaxZm':max(p['wholeLocusDistanceUpperZm'] for p in R),
       'positiveWitnessLowerMinZm':min(p['maxWitnessLocusDistanceLowerZm'] for p in R),
       'vertexCompare':{k:[min(z[0] for p in R for z in p[k]),max(z[1] for p in R for z in p[k])]
                         for k in ('edgeEndpoints','oppositeVertexOrder','wrapperEndpoints')}}
print(json.dumps(out,sort_keys=True,indent=1))
