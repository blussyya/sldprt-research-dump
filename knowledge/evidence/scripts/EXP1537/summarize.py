"""Verify the redacted native trim results at both interval scales."""
from collections import Counter
from pathlib import Path
import json
import sys

f=Path(sys.argv[1])
c=[json.loads(x)for x in f.read_text().splitlines()]
groups={}
for g in ('original','net'):
    a=[r for r in c if r['group']==g]
    p=[x for x in a if 'skip'not in x]
    w=[x for x in p if x['wholeArchiveSpan']]
    groups[g]=dict(wrappers=len(a),framed=len(p),fullArchiveSpans=len(w),
        files=len({x['h']for x in w}), codes=sorted({x['code']for x in w}),
        reversedXYZ=sum(all(x['wrongOrder'])for x in w),
        bothEdgeVertices=sum(x['endpointVertexCopies']for x in w),
        supportPairs=len({tuple(x['supports'])for x in w}),
        fullBSCyl=sum(x['supports']==['B_SURFACE','CYLINDER']for x in w),
        limitTypes=dict(sorted(Counter(x['limits']for x in p).items())))
b,d=[json.loads(Path(x).read_text())for x in sys.argv[2:4]]
assert (b['bits'],d['bits'])==(100,118)
q=[]
for u,v in zip(b['records'],d['records'],strict=True):
    assert u['edge']==v['edge'] and u['archivedBounds']==v['archivedBounds']
    lo,hi=v['recurrenceMinusTrim'];l0,h0=u['recurrenceMinusTrim']
    assert l0<=lo<=hi<=h0 and lo*hi>0
    assert v['boxes']==6 and v['maxInteriorContraction']<1
    assert max(z[1]for z in v['archivePointToRootMetres'])<5e-16
    scope=[r for r in c if (r['h'],r['edge'])==(v['h'],v['edge'])]
    assert len(scope)==1 and scope[0]['wholeArchiveSpan']
    q.append(v)
assert len(q)==7
p=dict(groups=groups,strictParameterMismatches=len(q),
  chartPointBoxes=sum(x['boxes']for x in q),
  maxArchivePointToRootMetres=max(r[1]for x in q for r in x['archivePointToRootMetres']),
  maxChartParameterResidual=max(abs(r)for x in q for r in x['recurrenceMinusTrim']),
  minChartParameterResidual=min(abs(r)for x in q for r in x['recurrenceMinusTrim']),
  minChordControlResidual=min(abs(r)for x in q for r in x['unitScaleChordMinusTrim']))
print(json.dumps(p,separators=(',',':')))
