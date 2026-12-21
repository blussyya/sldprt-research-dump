"""Map the two declarations and directly corroborated atom words only."""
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
P={(h,i,c,a,z)for h,i,c,a,z,*_ in base}
rows=json.load(open(D/'original-probes.json'))['rows']
native={(r['h'],r['i'],r['data']):r for r in json.load(open(D/'native-certified.json'))}
assert len(rows)==len(native)==2
recent=defaultdict(list)
for n in range(1990,2051):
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
    h,i,c,p,q,z=(r[k]for k in ('h','stream','code','start','data','right'))
    a,y=r['outer']
    assert (h,i,c,a,y) in P and z==y and q-p==24 and q+17<=z
    n=native[h,i,q]
    assert n['cfg']==r['cfg'] and n['code']==c and n['at']==q+13
    assert not any(r['bodyShiftControls'])
    assert n['summary']['uniqueAtoms'] and not n['summary']['ambiguousAtoms']
    assert n['summary']['shiftedAtoms']==n['summary']['adjacentSecondWordAtoms']
    assert all(not any(s[:3]) and s[3]==len(adj) for *_,adj,s in n['rows'])
    assert all(not hits or not adj for j,k,f,d,hits,adj,s in n['rows'])
    assert n['summary']['adjacentSecondWordAtoms']==(c==16000)
    fields=[[p,q,'deleteBodyData.literalDeclaration',2051,'outside'],
            [q+13,q+17,'deleteBodyData.bodyAtomMatch',2051,'outside']]
    assert all(v<=x or y<=u for x,y,*_ in fields for u,v in recent[h[:8],i])
    out.append([h[:8],i,None,fields])
assert sum(y-x for *_,fields in out for x,y,*_ in fields)==56
print(json.dumps(sorted(out),separators=(',',':')))
