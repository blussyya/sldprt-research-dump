"""Check the one literal declaration against the prior range ledger."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

S,I,D=map(Path,sys.argv[1:])
src=I.read_bytes()
assert sha256(src).hexdigest()=='e7f840aa0f878beecce8cdd2683be6257da8bd645356f44218d6683227834e21'
base=[r for r in json.loads(src)['rows'] if r[5:7]==['feature.tail','topologyReference.shortTag']]
assert base==json.load(open(D/'scope.json'))['rows']
rows=json.load(open(D/'original.json'))['rows']
recent=defaultdict(list)
for n in range(1990,2057):
    opts=[]
    for name in ('delta.json','delta.json.xz'):
        f=S/f'EXP{n}'/name
        if f.exists():
            p=f.read_bytes()
            opts.append(json.loads(lzma.decompress(p) if f.suffix=='.xz' else p))
    if opts:
        assert all(e==opts[0] for e in opts)
        for h,i,j,*v in opts[0]:
            if j is None:
                assert len(v)==1
                recent[h[:8],i].extend((x,y)for x,y,*_ in v[0])
out=[]
for r in rows:
    h,i,c,p,q=(r[k] for k in ('h','stream','code','start','data'))
    if not any(h==k and i==j and c==v and a<=p<q<=z for k,j,v,a,z,*_ in base):
        continue
    assert q-p==21 and r['prefix'] and r['repeatedPair']
    assert all(v<=p or q<=u for u,v in recent[h[:8],i])
    out.append([h[:8],i,None,[[p,q,'deleteFaceData.literalDeclaration',2057,'outside']]])
assert len(out)==1
print(json.dumps(out,separators=(',',':')))
