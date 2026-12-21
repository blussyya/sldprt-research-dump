"""Check the fixed Original gaps against later extracted atlas edits."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

s,scope=map(Path,sys.argv[1:])
source=scope.read_bytes()
want=defaultdict(list)
a=json.loads(source)['rows']
for h,i,c,x,z,l,r,n,k in a:
    assert l=='style.fontData' and r=='style.fontName' and k=='Config-N'
    want[h[:8],i].append((x,z))
assert len(a)==1530 and sum(z-x for *_,rs in [(k,v) for k,v in want.items()] for x,z in rs)==60641
counts=Counter(); checked=set(); files={}
for exp in range(1703,2046):
    variants=[]
    for name in ('delta.json','delta.json.xz'):
        f=s/f'EXP{exp}'/name
        if not f.exists():continue
        raw=f.read_bytes()
        files[f'EXP{exp}/{name}']=sha256(raw).hexdigest()
        r=json.loads(lzma.decompress(raw) if f.suffix=='.xz' else raw)
        variants.append(r)
    if not variants:continue
    assert all(r==variants[0] for r in variants)
    counts['laterDeltaGroups']+=1
    for h,i,j,*rs in variants[0]:
        if j is not None:continue
        assert len(rs)==1
        checked.add(exp)
        for x,z,*_ in rs[0]:
            for a,b in want.get((h[:8],i),[]):counts['intersectingBytes']+=max(0,min(z,b)-max(x,a))
counts['laterExtractedDeltaGroups']=len(checked)
assert counts['intersectingBytes']==0
print(json.dumps(dict(counts=counts,inputs=files,scopeDigest=sha256(source).hexdigest()),sort_keys=True,separators=(',',':')))
