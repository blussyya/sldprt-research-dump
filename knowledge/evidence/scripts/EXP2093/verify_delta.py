"""Check mapped embedded-header fields against the accumulated extracted ledger."""
from collections import defaultdict
import importlib.util
import json
import lzma
from pathlib import Path
import sys

s,p=map(Path,sys.argv[1:])
v=json.loads(p.read_text())
w=defaultdict(list)
for h,i,a,z,name in v['rows']:
    assert 0<=a<z and name.startswith('embeddedConfigHeader.')
    w[h[:8],i].append([a,z,name,2093,'outside'])
assert len(w)==12 and sum(map(len,w.values()))==24
assert sum(z-a for r in w.values() for a,z,*_ in r)==300
x=importlib.util.spec_from_file_location('coverage_at_1702',s/'EXP1702/coverage.py')
m=importlib.util.module_from_spec(x)
x.loader.exec_module(m)
ledger={(h,i):v for h,i,v in m.read(186,'ledger') if (h,i) in w}
sizes={(h[:8],i):n for h,(_,_,_,_,items) in m.read(186,'atlas').items()
       for i,(kind,n,_) in enumerate(items) if (h[:8],i) in w and kind=='Config-N'}
assert ledger.keys()==sizes.keys()==w.keys()
for n in m.ATLAS_DELTAS:
    for h,i,j,patch in m.checked(n,'delta'):
        if j is None and (h,i) in ledger:
            ledger[h,i]=m.merge(ledger[h,i],patch,sizes[h,i])
for n in range(1703,2093):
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
