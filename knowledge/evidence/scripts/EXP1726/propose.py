"""Verify stored SP_CURVE precision null spans against complete frame digests."""
from collections import Counter
import json
import lzma
from pathlib import Path
import sys

observed=json.loads(Path(sys.argv[1]).read_bytes())
frames={(q['h'],q['stream'],q['frame']):q for q in
        json.loads(lzma.decompress(Path(sys.argv[2]).read_bytes()))['frames']}
out=[]
for f in observed:
    h,i,j=f['h'],f['stream'],f['frame']
    p=frames[h,i,j]
    assert all(p[k]==f[k] for k in ('streamDigest','expandedDigest','bytes','code','config'))
    q=[]
    for r in f['records']:
        a,z=r['range']
        assert z-a==8 and 0<=a<z<=p['bytes']
        assert r['kind']=='literalNull' and r['types'][-1]==['original','literalNull']
        assert len(r['shifted'])==2 and not any(x[1] for x in r['shifted'])
        assert not r['sameLinear'] and not r['oppositeEndian']
        q.append([a,z,'spCurvePrecision.toleranceToOriginal.literalNullSentinel',1726,'plain'])
    if q:out.append([h[:8],i,j,sorted(q)])
assert len(out)==33 and sum(len(q)for *_,q in out)==2462
assert all(all(x[1]<=y[0] for x,y in zip(q,q[1:]))for *_,q in out)
print(json.dumps(sorted(out),separators=(',',':')))
