from collections import Counter
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys

proof,base=map(Path,sys.argv[1:3])
with proof.open() as f:
    original=json.loads(f.readline())
frames={(f['h'],f['stream'],f['frame']):f for f in json.load(lzma.open(base))['frames']}
rows=[]; totals=Counter(); widths=Counter()
for fr in original['frames']:
    h,i,j=k=fr['h'],fr['stream'],fr['frame']
    q=frames[k]
    assert all(fr[x]==q[x] for x in ('bytes','code','config','streamDigest','expandedDigest'))
    out=[]
    for row in fr['records']:
        assert row['face'] and row['surface'] and len(row['keys'])==2
        assert not row['controls']['pairMatches']
        assert [x['type'] for x in row['keys']]==['NURBS_SURF','SURFACE_DATA']
        for s in row['keys']:
            a,z=s['slot']; w=z-a
            assert w in (2,4) and 0<=a<z<=q['bytes'] and s['recordSpan'][0]<s['recordSpan'][1]
            totals[s['role']]+=w;widths[(s['role'],w)]+=1
            out.append([a,z,s['role'],1781,'plain'])
    out.sort()
    assert all(a[1]<=b[0] for a,b in zip(out,out[1:]))
    rows.append([*k,out])
assert len(rows)==25 and sum(len(r[-1]) for r in rows)==2*843
out=json.dumps(rows,separators=(',',':'))
print(out)
print(json.dumps({'bytes':totals,'widths':[[*k,v] for k,v in sorted(widths.items())]},sort_keys=True),file=sys.stderr)
