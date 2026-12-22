from collections import Counter
import json,lzma
from pathlib import Path
import sys

S=Path(sys.argv[1]); mode=sys.argv[2]
old={r['h']:r for r in json.load(lzma.open(S/'EXP2271'/f'{mode}.json.xz'))}
all_count=Counter();types=Counter();extreme=[]
for r in json.load(sys.stdin):
    p=old.pop(r['h'])
    for k in ('group','code','config','status','digest','streamDigest'):
        assert r.get(k)==p.get(k)
    all_count.update(r.get('counts',{}))
    for name,n in r.get('cases',{}).items():
        types[name]+=n
    for k,x in sorted(r.get('examples',{}).items()):
        extreme.append([r['h'],r['code'],r['config'],k,x])
assert not old and sum(types.values())==2*all_count.get('typed chart extents',0)
print(json.dumps(dict(mode=mode,counts=all_count,types=types,firstRefusals=extreme),
                 sort_keys=True,separators=(',',':')))
