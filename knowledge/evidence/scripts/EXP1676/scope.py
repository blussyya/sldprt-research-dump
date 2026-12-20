"""Count uncovered gaps between already classified extracted records."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import sys

root=Path(sys.argv[1]).absolute()
sys.path.insert(0,str(root))
sys.path.insert(0,str(root.parent/'EXP1641'))
from importlib.util import spec_from_file_location,module_from_spec
spec=spec_from_file_location('selected_coverage',root/'coverage.py')
c=module_from_spec(spec)
spec.loader.exec_module(c)
assert Path(c.__file__).absolute()==root/'coverage.py'
assert c.ATLAS_DELTAS[-1]==1673 if root.name=='EXP1673' else c.ATLAS_DELTAS[-1]==1669
from check_audit_merge import incremental

target={'Config-N-ResolvedFeatures'}
F={}
for h,(code,_,_,_,streams) in c.read(186,'atlas').items():
    for i,(k,n,_) in enumerate(streams):
        if k in target:F[h[:8],i]=(h,code,k,n)
M={(h,i):r for h,i,r in c.read(186,'ledger') if (h,i) in F}
for e in c.ATLAS_DELTAS:
    for h,i,j,d in c.checked(e,'delta'):
        if j is None and (h,i) in M:M[h,i]=incremental(M[h,i],d,F[h,i][-1])
out=defaultdict(list)
for (h,i),rs in M.items():
    d,c,k,_=F[h,i]
    for j,(a,b,q,*_) in enumerate(rs):
        if q!='outside':continue
        pre=rs[j-1][2] if j else '<start>'
        post=rs[j+1][2] if j+1<len(rs) else '<end>'
        if (pre,post)==('copiedNamingLink.savedSecond','parameterRelease.savedRelease'):out[k,pre,post].append([d,i,c,a,b])
J=[dict(k=k,pre=l,post=r,count=len(rs),bytes=sum(b-a for _,_,_,a,b in rs),
        max=max(b-a for _,_,_,a,b in rs),rows=sorted(rs)) for (k,l,r),rs in out.items()]
print(json.dumps(sorted(J,key=lambda f:(-f['bytes'],f['k'],f['pre'],f['post'])),sort_keys=True,separators=(',',':')))
