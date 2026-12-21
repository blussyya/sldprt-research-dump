"""Check both counted-string intervals against the accumulated extracted ledger."""
from collections import defaultdict
import importlib.util
import json
import lzma
from pathlib import Path
import sys

s,p=map(Path,sys.argv[1:])
r=json.loads(p.read_text())['rows']
w=defaultdict(list)
for g,h,i,c,a,z,first,_,_,shifts in r:
    if g!='original':continue
    assert a+144==first and first+8<z and not shifts
    w[h[:8],i].extend([[first,first+4,'clockTail.firstEmptyCString',2076,'outside'],
                      [first+4,first+8,'clockTail.secondEmptyCString',2076,'outside']])
assert len(w)==3 and sum(map(len,w.values()))==114
x=importlib.util.spec_from_file_location('coverage_at_1702',s/'EXP1702/coverage.py')
m=importlib.util.module_from_spec(x)
x.loader.exec_module(m)
ledger={(h,i):v for h,i,v in m.read(186,'ledger') if (h,i) in w}
sizes={(h[:8],i):n for h,(_,_,_,_,items) in m.read(186,'atlas').items()
       for i,(kind,n,_) in enumerate(items) if (h[:8],i) in w and kind=='CMgr'}
assert ledger.keys()==sizes.keys()==w.keys()
for n in m.ATLAS_DELTAS:
    for h,i,j,patch in m.checked(n,'delta'):
        if j is None and (h,i) in ledger:
            ledger[h,i]=m.merge(ledger[h,i],patch,sizes[h,i])
for n in range(1703,2076):
    for ext in ('json','json.xz'):
        f=s/f'EXP{n}'/f'delta.{ext}'
        if not f.exists():continue
        raw=f.read_bytes()
        for h,i,j,*tail in json.loads(lzma.decompress(raw) if ext.endswith('.xz') else raw):
            if j is not None or (h[:8],i) not in w:continue
            patch,=tail
            assert all(y<=a or z<=x for a,z,*_ in w[h[:8],i] for x,y,*_ in patch),(n,h,i)
for k,v in w.items():
    m.merge(ledger[k],sorted(v),sizes[k])
print(json.dumps([[h,i,None,sorted(w[h,i])] for h,i in sorted(w)],separators=(',',':')))
