"""Add only counts and literal declarations in confirmed outside windows."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

S,G,I,F=map(Path,sys.argv[1:])
a=json.loads(G.read_bytes())['rows']
raw=I.read_bytes()
assert sha256(raw).hexdigest()=='e7f840aa0f878beecce8cdd2683be6257da8bd645356f44218d6683227834e21'
b=[r for r in json.loads(raw)['rows'] if r[5:7]==['dimensionTail.emptyCString','sketchRegion.outerListTag']]
assert a==b and len(b)==94 and sum(r[4]-r[3] for r in b)==21629
base={(h,i,c,x,z)for h,i,c,x,z,*_ in b}
extra=defaultdict(list)
for n in (2033,2034,2036,2038,2040):
    f=next((S/f'EXP{n}').glob('delta.json*'))
    p=f.read_bytes()
    if f.suffix=='.xz':p=lzma.decompress(p)
    for h,i,j,rows in json.loads(p):
        if j is None:extra[h,i].extend((x,y)for x,y,*_ in rows)
proof=json.loads(F.read_bytes())
assert proof['mode']=='original'
out=defaultdict(list)
def mark(h,i,c,a,z,x,y,role):
    assert (h,i,c,a,z) in base and a<=x<y<=z
    assert all(v<=x or y<=u for u,v in extra[h[:8],i])
    out[h[:8],i].append([x,y,'sketchExtensionIndicator.'+role,2042,'outside'])
for h,i,c,a,z,k,p,stop,count,ctrl,shift,*_ in proof['rows']:
    assert p-k==4 and not any(shift)
    mark(h,i,c,a,z,k,p,'count')
    mark(h,i,c,a,z,p,p+6+len('moExtensionLineIndicator_c'),'literalClassDeclaration')
for h,i,c,a,z,p,count,seeds,shift,wrong,*_ in proof['reuse']:
    assert not any(shift+wrong) and seeds and all(end<=a for _,end,_ in seeds)
    mark(h,i,c,a,z,p-4,p,'count')
delta=[]
for (h,i),r in sorted(out.items()):
    r.sort()
    assert all(x[1]<=y[0]for x,y in zip(r,r[1:]))
    delta.append([h,i,None,r])
assert sum(y-x for *_,r in delta for x,y,*_ in r)==704
print(json.dumps(delta,separators=(',',':')))
