from collections import Counter
import json
import lzma
from pathlib import Path
import sys

p=Path(sys.argv[1])
old=json.load(lzma.open(sys.argv[2]))
frames={(f['h'],f['stream'],f['frame']):f for f in old['frames']}
with p.open() as fio:
    proof=json.loads(fio.readline())
out=[]
counts=Counter()
for f in proof:
    k=(f['h'],f['stream'],f['frame'])
    b=frames.pop(k)
    assert all(f[u]==b[u] for u in ('config','code','offsets','bytes','streamDigest','expandedDigest'))
    rr=[r for r in f['roles'] if r[2]=='localAttribDef.literalNullFieldNames']
    assert len(rr)==f['counts']['independent field_names null witness'] and rr==sorted(rr)
    assert len(rr)==f['counts']['defs']
    assert all(0<=a<a+2==b<=f['bytes'] and n==1763 and l=='plain' for a,b,s,n,l in rr)
    assert not f['controls']['contextMatches']
    counts['slots']+=len(rr)
    out.append([*k,rr])
assert not frames and counts['slots']==3583
print(json.dumps(out,separators=(',',':')))
