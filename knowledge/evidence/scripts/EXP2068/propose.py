"""Check the literal declarations against the prior range ledger."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

S,I,D=map(Path,sys.argv[1:])
src=I.read_bytes()
assert sha256(src).hexdigest()=='e7f840aa0f878beecce8cdd2683be6257da8bd645356f44218d6683227834e21'
base=[r for r in json.loads(src)['rows'] if r[5:7]==['parameterDisplayTail.emptyCString','parameterRelease.savedRelease']]
assert base==json.load(open(D/'scope.json'))['rows']
rows=json.load(open(D/'original.json'))['rows']
recent=defaultdict(list)
for n in range(1990,2068):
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
    h,i,c,p,q,z=(r[k] for k in ('h','i','c','p','q','releaseAt'))
    if not r['outer']:continue
    assert len(r['outer'])==1 and (h,i,c,r['outer'][0],z) in {(h,i,c,a,z) for h,i,c,a,z,*_ in base}
    assert q-p==18
    fields=[[p,q,'thinSpec.literalClass',2068,'outside']]
    if r['endSpec'] is not None:
        a=r['endSpec']
        fields.insert(0,[a,a+21,'oldFromEndSpec.literalClass',2068,'outside'])
    assert all(v<=a or z<=u for a,z,*_ in fields for u,v in recent[h[:8],i])
    out.append([h[:8],i,None,fields])
assert len(out)==2 and sum(z-a for *_,ss in out for a,z,*_ in ss)==57
print(json.dumps(sorted(out),separators=(',',':')))
