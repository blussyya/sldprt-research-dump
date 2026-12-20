"""Separate constructive fixed-support rounding from bin exclusions."""
from pathlib import Path
import json
import sys

q=json.loads(Path(sys.argv[1]).read_text())
d={}
for group,expected in [('original',(12,6,4,2)),('net',(17,7,0,10))]:
    s=[r for r in q if r['group']==group]
    x=[r for r in s if r['fixedAdjacentSupportsRoundToStored']['allFields']]
    y=[r for r in s if r['sourceBinsExcluded']['anyField']]
    ids=lambda z:{(v['h'],v['config'],v['edge'])for v in z}
    assert not ids(x)&ids(y)
    assert (len(s),len(x),len(y),len(s)-len(x)-len(y))==expected
    z=[a for r in y for a,_ in r['excludedBinSeparationsIn1e30Metres']if a]
    d[group]=dict(total=len(s),fixedSupportCompatible=len(x),allSourceBinsExclude=len(y),
      binUnresolved=len(s)-len(x)-len(y),positiveBinDistanceLowerTimes1e30Metres=min(z,default=None))
print(json.dumps(d,sort_keys=True,separators=(',',':')))
