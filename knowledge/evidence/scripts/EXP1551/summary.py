"""Keep the supported section census separate from the archived trim census."""
from collections import Counter
from pathlib import Path
import json
import sys

cases=json.loads(Path(sys.argv[1]).read_text())
r={}
for group,all_count,ok_count in (('original',257,12),('net',748,17)):
    a=[v for v in cases if v['group']==group]
    b=[v for v in a if v['status']=='exact plane-cylinder section']
    assert len(a)==all_count and len(b)==ok_count
    k='maximumSamePhaseDistanceBoundsMetresTimes1e27'
    assert all(v[k][0]>0 and v['swappedRadiiFail'] and v['archiveRadiiSquaredEquality']==[False,True] for v in b)
    r[group]=dict(allEdges=len(a),status=dict(Counter(v['status']for v in a)),
        sourceFiles=len({v['h']for v in b}),sourceCodes=sorted({v['code']for v in b}),
        exactArchivedCentre=sum(v['archiveCentreEqualsSectionCentre']for v in b),
        explicitWrap=sum(v['arcParameterWordsPresent']for v in b),
        vertexCount=sum(len(v.get('archivedVerticesWithinExactPlane',[]))for v in b),
        vertexPlane=sum(sum(v.get('archivedVerticesWithinExactPlane',[]))for v in b),
        vertexCylinder=sum(sum(v.get('archivedVerticesWithinExactCylinder',[]))for v in b),
        minLowerBound=min(v[k][0]for v in b),maxUpperBound=max(v[k][1]for v in b))
print(json.dumps(r,sort_keys=True,separators=(',',':')))
