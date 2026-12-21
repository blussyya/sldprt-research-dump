"""Check the four independently corroborated feature-and-second pairs against the prior range ledger."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

S,I,D=map(Path,sys.argv[1:])
src=I.read_bytes()
assert sha256(src).hexdigest()=='e7f840aa0f878beecce8cdd2683be6257da8bd645356f44218d6683227834e21'
base=[r for r in json.loads(src)['rows'] if r[5:7]==['topologyReference.zeroWordUnknown','key.string']]
assert base==json.load(open(D/'scope2.json'))['rows']
rows=json.load(open(D/'original.json'))['rows']
recent=defaultdict(list)
for n in range(1990,2083):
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
native={r['at']:r for r in json.loads((D/'native.json').read_bytes())}
found=[]
for r in rows:
    h,i,c,a,z=(r[k] for k in ('h','i','c','a','z'))
    assert (h,i,c,a,z) in {(h,i,c,a,z) for h,i,c,a,z,*_ in base}
    q=native[a]
    assert (q['h'],q['i'],q['code'])==(h,i,c)
    assert not q['summary']['faceOneWordMatches'] and not q['summary']['edgeOneWordMatches']
    valid=[(p,n,b)for p,n,b in zip(r['refs'],r['independentNames'],q['bySlot']) if n[0] and b['exactScopeStates']]
    assert len(valid)==1 and valid[0][1]==[95,0,0,0]
    p,_,slot=valid[0]
    assert slot['p']==p and slot['exactScopeStates']==54
    fields=[[p+8,p+12,'historicalNameItem.nativeScopedFeatureId',2083,'outside'],
            [p+12,p+16,'historicalNameItem.nativeScopedSavedSecond',2083,'outside']]
    assert all(v<=x or y<=u for x,y,*_ in fields for u,v in recent[h[:8],i])
    found.extend(fields)
assert len(found)==8 and sum(z-a for a,z,*_ in found)==32
assert len({r['h'] for r in rows})==len({r['i']for r in rows})==1
print(json.dumps([[rows[0]['h'][:8],rows[0]['i'],None,sorted(found)]],separators=(',',':')))
