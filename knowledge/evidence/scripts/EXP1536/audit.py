"""Count native whole-branch results without inferring finite trim authority."""
from collections import Counter
import json
import lzma
import sys

p = json.load(lzma.open(sys.argv[1], 'rt'))
out = {}
for g in ('original', 'net'):
    rows = [r for r in p if r['group'] == g]
    passed = [r for r in rows if r.get('branchStatus') == 'two separated global contact branches']
    assert len(passed) == (6 if g == 'original' else 2)
    a = {'status': Counter(r.get('branchStatus', r['status']) for r in rows),
         'distinctPassingInputs':len({r['inputDigest'] for r in passed}),
         'strictlyWorseOppositeVertexDisplacement':sum(u[0]>v[1] for r in passed
             for u,v in zip(r['reversedBranchVertices'],r['vertices'],strict=True))}
    for k in ('vertices','reversedBranchVertices','boundaryLimits','spineLimits','boundaryChart','spineChart'):
        ranges = [z for r in passed for z in r[k]]
        assert all(0 <= lo <= hi for lo,hi in ranges)
        a[k] = {'count':len(ranges),'minLower':min(z[0] for z in ranges),'maxUpper':max(z[1] for z in ranges)}
    out[g]=a
print(json.dumps({'unit':'1e-21 m','groups':out},sort_keys=True,indent=1))
