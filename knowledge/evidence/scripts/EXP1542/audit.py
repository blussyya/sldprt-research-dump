"""Count parameter order, phase cells, explicit-frame limits and source error."""
from collections import Counter
import json
import lzma
import sys

P=json.load(lzma.open(sys.argv[1],'rt'))
assert len(P)==len({(p['h'],p['config'],p['edge']) for p in P})==1235
out={}
for g in ('original','net'):
    a=[p for p in P if p['group']==g]
    b=[p for p in a if p['status']=='typed direct circle trim']
    c=[p for p in b if p['vertexMode']=='two distinct vertices']
    full=[p for p in b if p['vertexMode']!='two distinct vertices']
    assert all(r['fullTurnsBelowSpan']==0 for r in c)
    assert all(r['spanToOnePeriodFemtord'][1]<=2 for r in full)
    k=[p for p in c if p['exactCircFrame']]
    for p in k:
        for l,h in [('wrapperEvaluationZm','swappedWrapperZm'),('vertexEvaluationZm','swappedVertexZm')]:
            assert max(a[1] for a in p[l])<max(b[0] for b in p[h])
    out[g]={
        'status':Counter(p['status'] for p in a),
        'partsWithDirectBindings':len({p['h'] for p in b}),
        'saveCodes':sorted({p['code'] for p in b}),
        'exactCircularFrames':sum(p['exactCircFrame'] for p in b),
        'distinctVertexEdges':len(c),
        'distinctVertexExactFrameEdges':len(k),
        'phaseCellChangesWithinDistinctVertexEdges':sum(p['endpointPhaseFloors'][0]!=p['endpointPhaseFloors'][1] for p in c),
        'descendingDistinctVertexParameters':sum(p['signedDirection']<0 for p in c),
        'rings':len(full),'ringsAbovePeriod':sum(p['fullTurnsBelowSpan']==1 for p in full),
        'exactParameterWrapperPointsAtZero':sum(x for p in b for x in p.get('exactParameterPointAtZero',[])),
        'exactParameterVerticesAtZero':sum(x for p in b for x in p.get('exactParameterVertexAtZero',[])),
    }
    for field in ('wrapperEvaluationZm','vertexEvaluationZm','rawVertexWrapperZm'):
        points=[x for p in b for x in p.get(field,[])]
        out[g][field]={'count':len(points),'positiveLower':sum(x[0]>0 for x in points),'maxUpper':max(x[1] for x in points)}
print(json.dumps(out,sort_keys=True,indent=1))
