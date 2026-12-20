"""Compare the outward bounds at both native chart join box scales."""
from pathlib import Path
import json
import sys

p,q=[json.loads(Path(s).read_text())for s in sys.argv[1:]]
assert p['halfWidthBits']==96 and q['halfWidthBits']==118
g=[]
for a,b in zip(p['edges'],q['edges'],strict=True):
    assert (a['h'],a['edge'])==(b['h'],b['edge'])
    for x,y in zip(a['joins'],b['joins'],strict=True):
        assert x['disjoint'] and y['disjoint'] and x['chartIndex']==y['chartIndex']
        assert y['sourcePlanesDistinct'] and not y['scaledPlaneControlHasGap']
        for k in ('rootDistanceMetres','rightMinusLeftU','rightMinusLeftV'):
            l,h=x[k];L,H=y[k];assert l<=L<=H<=h
        g.append(y)
assert len(g)==28 and len(q['edges'])==7
print(json.dumps(dict(
    edges=len(q['edges']),joins=len(g),disjoint=len(g),controlMismatch=0,
    distanceMetres=[min(r['rootDistanceMetres'][0]for r in g),max(r['rootDistanceMetres'][1]for r in g)],
    maxContractionUpper=max(r['contractionUpper']for r in g)),separators=(',',':')))
