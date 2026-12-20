"""Count native FIN carriers without calling the EDGE stitchable."""
from collections import Counter
import json
from pathlib import Path
import sys

p=sys.argv[1]
rows=json.loads(sys.stdin.read()if p=='-'else Path(p).read_text())
if len(sys.argv)>2:
    keep=sys.argv[2]
    assert keep in ('primary','local')
    print(json.dumps([r for r in rows if r['primary']==(keep=='primary')],separators=(',',':')))
    raise SystemExit

fins=[f for r in rows for f in r['fins'] if f['rawCurve']is not None]
verts=[f['vertexTol']for r in rows for f in r['fins']]
ends=[r for r in rows if r['endCheck'] and max(r['endCheck'])<=r['edgeTol']]
assert len(rows)==2179 and len(fins)==4318 and len(ends)==17
assert all(f['type']=='SP_CURVE' and f['uvDim']==2 and len(f['wraps'])==1 for f in fins)
assert all(r['edgeTol']>0 and r['bodyRes']==1e-8 for r in rows)
assert not any(r['sameDefinition']or r['planeControl']for r in rows)
print(json.dumps(dict(edges=len(rows),parts=len({r['h']for r in rows}),saveCodes=sorted({r['c']for r in rows}),
    primary=sum(r['primary']for r in rows),local=sum(not r['primary']for r in rows),
    noTrack=Counter(sum(f['rawCurve']is not None for f in r['fins'])for r in rows),
    wrapperSenses=Counter(f['curveSense']for f in fins),basisSenses=Counter(f['basisSense']for f in fins),
    rawSupportMismatches=[[r['h'],r['id'],f['finSense']]for r in rows for f in r['fins']if f['rawSameSurface']is False],
    storedEdgeToleranceRange=[min(r['edgeTol']for r in rows),max(r['edgeTol']for r in rows)],
    storedVertexToleranceRange=[min(x for x in verts if x is not None),max(x for x in verts if x is not None)],
    missingVertexTolerance=sum(v is None for v in verts),planeEndpointChecks=len(ends),
    planeEndpointCheckMaxError=max(max(r['endCheck'])for r in ends)),sort_keys=True,separators=(',',':')))
