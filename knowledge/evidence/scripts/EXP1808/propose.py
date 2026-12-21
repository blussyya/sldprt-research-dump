"""Propose observed literal surface-end marker slots, without assigning semantics."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,sys
original,root=map(Path,sys.argv[1:])
O=json.load(lzma.open(original))
base={(r['h'],r['stream'],r['frame']):r for r in json.load(lzma.open(root/'EXP1688/proof.json.xz'))['frames']}
prev=json.loads((root/'EXP1779/residual-proof.json').read_text())
count=Counter();byCode=defaultdict(Counter);seen=set();P=[]
names={f'{x}_{a}_{side}' for x in ('original','extended') for a in ('u','v') for side in ('start','end')}
for h,i,j,digest,fields in O:
    k=(h,i,j);p=base[k]
    assert k not in seen and digest==p['expandedDigest'];seen.add(k)
    ranges=[]
    for f in fields:
        a=f['offset'];name=f['name'];m=f['marker']
        assert name in names and m in 'BDP' and len(m)==1 and 0<=a<p['bytes'] and f['status']=='finite'
        role='SURFACE_DATA.'+name+'|c'
        count[role]+=1;byCode[str(p['code'])][role]+=1
        ranges.append([a,a+1,'localSurfaceData.'+name+'.literalMarker',1808,'plain'])
    ranges.sort()
    assert all(a[1]<=b[0] for a,b in zip(ranges,ranges[1:]))
    P.append([*k,ranges])
assert len(seen)==25 and sum(count.values())==6744
assert all(prev['remainingByDeclaredField'][k]==v for k,v in count.items())
assert all(prev['remainingBySaveCode'][c][k]==v for c,A in byCode.items() for k,v in A.items())
raw=(json.dumps(P,separators=(',',':'))+'\n').encode()
sys.stdout.buffer.write(raw)

