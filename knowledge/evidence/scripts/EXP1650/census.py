"""Locate exact vertexless ellipse caps in the two saved native inventories."""
from collections import Counter
from pathlib import Path
import json
import lzma
import sys

S=Path(sys.argv[1])
def decode(n):
    parts=(S/n).glob('proof.part*.xz')
    return json.loads(lzma.decompress(b''.join(p.read_bytes()for p in sorted(parts))))
ellipses=decode('EXP1547')
loops=decode('EXP1516')
rows=[]
for r in ellipses:
    if r['vertexMode']!='vertexless':continue
    p=[s for s in r.get('testedOwnedSupports',[]) if s['kind']=='PLANE']
    rows.append(dict(file=r['h'],group=r['group'],config=r['config'],save=r['code'],edge=r['edge'],
                     carrier=r['ellipse'],wrapper=r['wrapper'],frameExact=r['guardedOrthogonalFrame'],
                     incident=[(x['ownerSurface'],x['face'],x['loop'])for x in r['finRoles']],
                     exactOwnedPlane=sum(x['exactWholeEllipse']for x in p),
                     testedOwnedPlanes=len(p),
                     planeCoefficients=[x['coefficientZeros']for x in p]))
excluded=[]
for q in loops:
    for r in q['rows']:
        if r['contain']['status']!='noncircular hole outside scope':continue
        excluded.append([q['h'],q['config'],q['code'],r['face'],r['outerOrdinal'],len(r['chainDigests'])])
assert len(ellipses)==3688 and len(rows)==20 and len(excluded)==20
assert sum(p['testedOwnedPlanes']for p in rows)==6 and sum(p['exactOwnedPlane']for p in rows)==0
assert not any(p['wrapper'] for p in rows)
assert all(any(k=='PLANE'for k,_,_ in p['incident'])for p in rows)
swept=sum(any(s['ownerSurface']=='SWEPT_SURF'for s in r['finRoles'])for r in ellipses)
assert not swept
exclude_overlap=len({(r['file'],r['config'])for r in rows}&{(h,c)for h,c,*_ in excluded})
print(json.dumps(dict(scopedEdges=len(ellipses),fullSingleEdgeCandidatesWithExactPlane=0,
                      vertexless=rows,sweptAdjacentEllipses=swept,
                      noncircularPolygonalExclusions=excluded,sameFileAndConfigOverlap=exclude_overlap,
                      scopedOtherSupportCounts=Counter(k for p in rows for k,_,_ in p['incident']if k!='PLANE')),
                 sort_keys=True,separators=(',',':')))
