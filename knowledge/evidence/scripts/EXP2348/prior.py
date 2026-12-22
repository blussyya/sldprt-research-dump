from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import json,sys
s=Path(sys.argv[1]).resolve()
p=s/'EXP1702/coverage.py'
spec=spec_from_file_location('fixed_atlas',p);mod=module_from_spec(spec);spec.loader.exec_module(mod)
assert Path(mod.__file__).resolve()==p
H='0739c559259803a1fcaa83be72e5af51e634eb228517e153e2df73b5eb48c61b';P=(H[:8],7)
n=mod.read(186,'atlas')[H][-1][7][1]
a,=[r for h,i,r in mod.read(186,'ledger') if (h,i)==P]
for k in mod.ATLAS_DELTAS:
    for h,i,j,r in mod.checked(k,'delta'):
        if j is None and (h,i)==P:a=mod.merge(a,r,n)
def lookup(x,z):
    return [q[:4] for q in a if q[0]<z and q[1]>x]
out=[]
for loc in [228092,228204,263739,263985,285206,285676]:
    out.append([loc,lookup(loc+11,loc+15),lookup(loc+15,loc+19)])
print(json.dumps(out,separators=(',',':')))
