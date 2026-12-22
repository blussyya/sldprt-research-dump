from pathlib import Path
from collections import Counter
import json,lzma,sys

S=Path(sys.argv[1])
key=lambda r: tuple(r[k] for k in ('h','stream','frame'))
before={key(r):r for r in json.load(lzma.open(S/'EXP1688/proof.json.xz'))['frames']}
counts=Counter();codes=Counter();shapes=Counter(); frames=[]; rows=[]
for f in json.load(sys.stdin):
    k=key(f);r=before.pop(k)
    assert not f.get('refusal')
    assert all(f[z]==r[z] for z in ('h','config','code','expandedDigest','streamDigest','bytes'))
    counts.update(f['counts'])
    frames.append([*k,f['code'],f['config'],f['expandedDigest'],f['streamDigest'],f['counts']])
    for x in f['found']:
        why=x['fate']['class']
        codes[(f['code'],why)]+=1
        shapes[(len(x['faces']),why)]+=1
        if why in ('head-returning ring','null-terminated chain'):
            assert sorted(x['fate']['ordered'])==x['faces']
        rows.append([*k,f['code'],f['config'],x])
assert not before and len(frames)==289
print(json.dumps(dict(counts=counts,groups=[[*k,v] for k,v in sorted(codes.items())],shapes=[[*k,v] for k,v in sorted(shapes.items())],
                      rows=sorted(rows,key=lambda r:(r[0],r[1],r[2],r[5]['id'])),frames=sorted(frames)),sort_keys=True,separators=(',',':')))
