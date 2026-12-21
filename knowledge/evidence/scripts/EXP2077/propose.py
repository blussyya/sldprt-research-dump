"""Check the literal and exact frame fields against the prior range ledger."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

S,I,D=map(Path,sys.argv[1:])
src=I.read_bytes()
assert sha256(src).hexdigest()=='e7f840aa0f878beecce8cdd2683be6257da8bd645356f44218d6683227834e21'
base=[r for r in json.loads(src)['rows'] if r[5:7]==['feature.tail','feature.name']]
assert base==json.load(open(D/'scope.json'))['rows']
rows=json.load(open(D/'original.json'))['rows']
recent=defaultdict(list)
for n in range(1990,2077):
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
native={r["h"]:r for r in json.loads((D/'native.json').read_bytes())}
out=[]
for r in rows:
    h,i,c,p,q=(r[k] for k in ('h','i','c','p','q'))
    if not r['gaps']:continue
    assert len(r['gaps'])==1
    a,z=r['gaps'][0]
    assert (h,i,c,a,z) in {(h,i,c,a,z) for h,i,c,a,z,*_ in base}
    assert q-p==28 and q+217==r['tail'] and z==q+219
    assert not any(r['shiftedFrame'])
    summary=native[h]['summary']
    assert summary['shiftedPointMatches']==0
    assert summary['pointCoplanarFINLinks']==0
    assert summary['matchesExactPoint']==(6 if c==15000 else 0)
    origin='nativePointCoordinateMatchXYZLE64' if c==15000 else 'frameOriginXYZLE64'
    fields=[[p,q,'absoluteRefPlane.literalClass',2077,'outside'],
            [q,q+24,'absoluteRefPlane.'+origin,2077,'outside'],
            [q+24,q+48,'absoluteRefPlane.storedBasisThirdColumnCopyXYZLE64',2077,'outside'],
            [q+49,q+121,'absoluteRefPlane.storedBasisMatrixLE64',2077,'outside'],
            [q+121,q+145,'absoluteRefPlane.storedNegativeBasisProjectionXYZLE64',2077,'outside']]
    assert all(v<=a or z<=u for a,z,*_ in fields for u,v in recent[h[:8],i])
    out.append([h[:8],i,None,fields])
assert len(out)==2 and sum(z-a for *_,ss in out for a,z,*_ in ss)==344
print(json.dumps(sorted(out),separators=(',',':')))
