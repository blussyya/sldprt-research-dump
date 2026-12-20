"""Bind five raw surface array pointers to EXP1688 frame identities."""
from collections import Counter
import json
import lzma
from pathlib import Path
import sys

p,scope=map(Path,sys.argv[1:])
frames={(x['h'],x['stream'],x['frame']):x for x in json.load(lzma.open(scope))['frames']}
with p.open() as f:
    proof=json.loads(f.readline())
rows=[]; counts=Counter()
for fr in proof:
    k=fr['h'],fr['stream'],fr['frame']
    prior=frames.pop(k)
    assert all(prior[x]==fr[x] for x in ('bytes','offsets','streamDigest','expandedDigest','code','config'))
    spans=fr['roles']
    assert len(spans)==5*len(fr['associations'])
    assert not fr['counts'].get('shifted complete sequence',0)
    assert spans==sorted(spans) and all(x[1]<=y[0] for x,y in zip(spans,spans[1:]))
    for a,z,label,n,tag in spans:
        assert 0<=a<z<=fr['bytes'] and z-a in (2,4) and n==1776 and tag=='plain'
        counts[label]+=z-a
    if spans:
        rows.append([*k,spans])
assert not frames and len(counts)==5
print(json.dumps(rows,separators=(',',':')))
print(json.dumps(counts,sort_keys=True),file=sys.stderr)
