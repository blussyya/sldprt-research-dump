from pathlib import Path
from hashlib import sha256
from collections import Counter
import importlib.util,json,lzma,sys

p=Path(sys.argv[1]).resolve()
spec=importlib.util.spec_from_file_location('fixed_atlas',p/'EXP1702/coverage.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
assert Path(m.__file__).resolve()==p/'EXP1702/coverage.py'
head=(p/'EXP2112/rank.py').read_text()
exec(head[head.index('later=('):head.index('for serial')])
later=(*later,2114,2115,2120,2122,2128)
rows=[r[:5]+r[7:8] for r in json.load(lzma.open(sys.argv[2]))['rows']]
A={(h[:8],i):n for h,i,c,a,z,n,*_ in rows}
base={(h,i):rs for h,i,rs in m.read(186,'ledger') if (h,i) in A}
assert A.keys()==base.keys()
for exp in (*m.ATLAS_DELTAS,*later):
    for h,i,j,rs in new_delta(exp):
        if j is None and (h,i) in A:base[h,i]=m.merge(base[h,i],rs,A[h,i])
C=Counter()
for h,i,c,a,z,n,*_ in rows:
    rr=base[h[:8],i]
    [j]=[j for j,b in enumerate(rr) if b[:3]==[a,z,'outside']]
    assert rr[j-1][2]=='style.line' and rr[j+1][2]=='dimensionStyleTail.firstF64Unknown'
    C['outsideBytes']+=z-a
    C['exactGaps']+=1
assert C=={'outsideBytes':47548,'exactGaps':1398} and 2120 in later
print(json.dumps(C,sort_keys=True,separators=(',',':')))
