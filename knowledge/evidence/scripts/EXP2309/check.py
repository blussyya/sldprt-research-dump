from pathlib import Path
from collections import Counter
import json,lzma,sys

S=Path(sys.argv[1]); mode=sys.argv[2]
Q=S/'EXP2271'/f'{mode}.json.xz'
before={r['h']:r for r in json.load(lzma.open(Q))}
raw=json.load(sys.stdin)
counts=Counter();groups=Counter();shapes=Counter(); frames=[]; rows=[]
for f in raw:
    r=before.pop(f['h'])
    assert [r[k] for k in ('h','config','code','group','digest','streamDigest')]==[f[k] for k in ('h','config','code','group','digest','streamDigest')]
    counts.update(f['counts'])
    frames.append([f['h'],f['code'],f['config'],f['digest'],f['streamDigest'],f['counts']])
    for x in f['found']:
        why=x['fate']['class']
        groups[(f['code'],why)]+=1
        shapes[(len(x['faces']),why)]+=1
        if why in ('head-returning ring','null-terminated chain'):
            assert sorted(x['fate']['ordered'])==x['faces']
        rows.append([f['h'],f['code'],f['config'],x])
assert not before and len(frames)==(214 if mode=='original' else 1000)
print(json.dumps(dict(mode=mode,counts=counts,groups=[[*k,v] for k,v in sorted(groups.items())],shapes=[[*k,v] for k,v in sorted(shapes.items())],
                      rows=sorted(rows,key=lambda r:(r[0],r[3]['id'])),frames=sorted(frames)),sort_keys=True,separators=(',',':')))
