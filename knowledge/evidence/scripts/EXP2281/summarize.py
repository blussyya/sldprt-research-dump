from collections import Counter
from pathlib import Path
import json
import lzma
import sys
S,D=map(Path,sys.argv[1:])
out={}
for mode in ('original','net'):
    q={r['h']:r for r in json.load(lzma.open(S/'EXP2271'/f'{mode}.json.xz'))}
    v=json.load(lzma.open(D/f'{mode}.json.xz'))
    assert set(q)=={r['h'] for r in v} and len(q)==len(v)
    for r in v:
        z=q[r['h']]
        assert all(r[k]==z[k] for k in ('group','config','code','status','digest','streamDigest'))
    counts=Counter()
    checks=[]
    for r in v:
        counts.update(r['counts'])
        for x in r['rows']:
            if not x.get('planeTests'):continue
            checks.append(dict(h=r['h'],code=r['code'],edge=x['edge'],
               referenced=x['planeTests'],actual=x['actualPlaneTests'],ownedPoints=x['actualFinPointMatches'],
               ownedTrimReferences=x['reciprocalOwnedTrimXYZMatches']))
    out[mode]=dict(frames=len(v),counts=counts,planeChecks=checks)
print(json.dumps(out,sort_keys=True,separators=(',',':')))
