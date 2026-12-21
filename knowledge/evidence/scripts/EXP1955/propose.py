"""Cross-check physical slot boundaries against the authenticated EXP-1933 residual."""
from collections import Counter
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys

p, prior, old, aud = map(Path, sys.argv[1:])
data = lzma.open(prior).read()
assert sha256(data).hexdigest() == '676272bd3ad4bd596fb6aa339713ebd041213af279ca523ac338991f610ffe64'
L={}
for h,i,j,sp in map(json.loads,data.splitlines()):
    assert len(h)==64 and isinstance(i,int) and isinstance(j,int) and (h,i,j) not in L
    assert all(b[0]>=a[1] for a,b in zip(sp,sp[1:]))
    L[h,i,j]={(a,z) for a,z,k,v in sp if (k,v)==('ATTRIB_DEF.next','p')}
assert len(L)==289 and sum(map(len,L.values()))==3582
assert sum(z-a for rr in L.values() for a,z in rr)==7184
O={(h,i,j,a,z) for h,i,j,r in json.loads(old.read_bytes()) for a,z,*_ in r}
used=set()
seen=set()
counts=Counter()
delta=[]
for f in sorted(json.loads(p.read_bytes()), key=lambda r:(r['h'],r['stream'],r['frame'])):
    h,i,j = f['h'],f['stream'],f['frame']
    assert (h,i,j) in L and (h,i,j) not in seen
    seen.add((h,i,j))
    outstanding=L[h,i,j].copy()
    spans=[]
    for node,a,z,target,k,path,depth,incoming,rooted,role,controls in f['rows']:
        assert not any(bound for raw,bound in controls) and z-a in (2,4)
        if (a,z) not in outstanding:
            key=h,i,j,a,z
            assert key in O
            used.add(key)
            counts['prior EXP1853 pointer']+=1
            continue
        outstanding.remove((a,z))
        counts['remaining '+k]+=1
        counts['path '+path]+=1
        if k=='null':
            label='localAttribDef.nextLiteralNull'
        elif k=='typed' and path not in ('cycle','shared'):
            label='localAttribDef.nextCheckedLocalDefinition'
        else:
            continue
        counts['new '+k]+=1
        counts['new '+k+' bytes']+=z-a
        counts['new '+k+' length '+str(z-a)]+=1
        spans.append([a,z,label,1955,'plain'])
    assert not outstanding
    if not spans:continue
    spans.sort()
    assert all(z<=b for (_,z,*_),(b,*_) in zip(spans,spans[1:]))
    delta.append([h[:8],i,j,spans])
assert seen==set(L) and used==O
encoded=json.dumps(delta,separators=(',',':'))+'\n'
print(encoded,end='')
report=dict(counts=counts,deltaSHA256=sha256(encoded.encode()).hexdigest(),frames=len(delta),parts=len({r[0]for r in delta}),priorSHA256=sha256(data).hexdigest())
aud.write_text(json.dumps(report,sort_keys=True,separators=(',',':'))+'\n')
