"""Emit only scoped pointers that remain in a verified declared next interval."""
import bisect
from collections import Counter
import json
import lzma
from pathlib import Path
import sys

proof,source=map(Path,sys.argv[1:3])
a=json.load(lzma.open(proof))
expected=sys.argv[3]
from hashlib import file_digest
with source.open('rb') as f:
    assert file_digest(f,'sha256').hexdigest()==expected
prior={}
for line in source.open():
    h,i,j,rs=json.loads(line)
    k=h,i,j
    assert k not in prior
    prior[k]=[(x,z) for x,z,slot,kind in rs if slot=='ATTRIB_DEF.next' and kind=='p']
assert len(prior)==289
frames=[]; C=Counter()
for q in a['frames']:
    k=tuple(q[f] for f in ('h','stream','frame'))
    R=prior.pop(k)
    starts=[x for x,_ in R]
    spans=[]
    for _,x,z,t,kind,match,label,shifts in q['rows']:
        if not label:continue
        assert not any(shifts) and z-x in (2,4)
        i=bisect.bisect_right(starts,x)-1
        assert i>=0 and R[i][0]<=x<z<=R[i][1],(k,x,z)
        spans.append([x,z,label,1853,'plain'])
        C[label]+=z-x
    spans.sort()
    assert all(x[1]<=y[0] for x,y in zip(spans,spans[1:]))
    if spans:frames.append([*k,spans])
assert not prior
print(json.dumps(frames,separators=(',',':')))
print(json.dumps(C,sort_keys=True),file=sys.stderr)
