"""Check duplicate chart positions without proposing another position range."""
import bisect
from collections import Counter, defaultdict
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys

q,p,p2=map(Path,sys.argv[1:4])
staged=p2.read_bytes()
existing=defaultdict(list)
for h,i,j,rs in json.loads(staged):
    assert all(x[-2:]==[1744,'plain'] for x in rs)
    existing[h,i,j].extend(rs)
proof=json.loads(lzma.decompress(p.read_bytes()))
charts={}
for f in proof['frames']:
    base=f['h'],f['stream'],f['frame']
    cap=set((a,z)for a,z,name in f['candidateSpans'] if name.startswith('intersectionChart.'))
    for r in f['records']:
        charts[(*base,r['curve'])]=(r,cap)
t=Counter()
for h,i,j,c,chart,data,surface,slot,row,a,b,kind,tie,valid,d1,d2 in json.loads(q.read_bytes())['rows']:
    rec,cap=charts[h,i,j,c]
    at=rec['positionRange'][0]+24*row
    rs=existing[h[:8],i,j]
    keys=[x[0] for x in rs]
    q0=bisect.bisect_left(keys,b)
    assert not q0 or rs[q0-1][1]<=a
    t['disjointUVBytes']+=b-a
    r0=int((at,at+24) in cap)
    r1=int(any(x[0]==at and x[1]==at+24 and x[2].startswith('intersectionChart.') for x in rs))
    t[f'chartPositionPriorExact{r0}Projection{r1}']+=1
print(json.dumps({'counts':t,'projectionDeltaSHA256':sha256(staged).hexdigest()},
                 separators=(',',':'),sort_keys=True))
