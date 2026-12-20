"""Check that both refinements cover the same certified dependency cells."""
import json
from pathlib import Path
import sys

p,q=[json.loads(Path(k).read_text())for k in sys.argv[1:3]]
assert (p['depth'],q['depth'])==(64,96)
rows=[]
for l,r in zip(p['edges'],q['edges'],strict=True):
    assert (l['h'],l['edge'])==(r['h'],r['edge'])
    for a,b in zip(l['slabs'],r['slabs'],strict=True):
        k='midpointExactCoordinateRadiusMetres'
        assert all(v==b[x]for x,v in a.items()if x!=k)
        assert 0<b[k]<=a[k]
        rows.append([a,b])
assert len(p['edges'])==len(q['edges'])==7
result=dict(edges=7,freeSlabs=len(rows),
    maxSlabChordBoundMetres=max(b['fullSlabChordErrorMetres']for a,b in rows),
    maxChordErrorSlopeMetresPerFreeUnit=max(b['chordErrorSlopeMetres']for a,b in rows),
    maxSpeedBoundMetresPerFreeUnit=max(b['speedBoundMetresPerFreeUnit']for a,b in rows),
    largestMidpointRadius64Metres=max(a['midpointExactCoordinateRadiusMetres']for a,b in rows),
    largestMidpointRadius96Metres=max(b['midpointExactCoordinateRadiusMetres']for a,b in rows))
print(json.dumps(result,separators=(',',':')))
