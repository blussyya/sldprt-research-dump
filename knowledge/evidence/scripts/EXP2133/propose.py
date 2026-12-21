from collections import defaultdict
from pathlib import Path
import json,lzma,sys

S,D=map(Path,sys.argv[1:]);recent=defaultdict(list)
for n in range(2094,2133):
    for name in ('delta.json','delta.json.xz'):
        p=S/f'EXP{n}'/name
        if not p.exists():
            continue
        raw=p.read_bytes()
        for h,i,j,*rows in json.loads(lzma.decompress(raw) if p.suffix=='.xz' else raw):
            if j is None and len(rows)==1:
                recent[h[:8],i].extend((a,z) for a,z,*_ in rows[0])
out=defaultdict(list)
target={(r['h'],r['i'],r['at']) for r in json.loads((D/'native.json').read_bytes())}
for h,i,c,a,z,p,q,k,ct in json.loads((D/'original.json').read_bytes())['rows']:
    if (h,i,p) not in target:
        continue
    assert a<=p<q<=z and q-p==6+len(k) and q==z-2
    assert all(y<=p or q<=x for x,y in recent[h[:8],i])
    out[h[:8],i].append([p,q,'namingWrapper.'+k+'.literalClass',2133,'outside'])
assert sum(z-a for rr in out.values() for a,z,*_ in rr)==119
print(json.dumps([[h,i,None,sorted(rr)] for (h,i),rr in sorted(out.items())],separators=(',',':')))
