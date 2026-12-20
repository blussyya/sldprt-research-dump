"""Locate the two allowed RF gap families in the published atlas."""
from collections import defaultdict
import json
from pathlib import Path
import sys
base=Path(sys.argv[1]).absolute()
sys.path[:0]=[str(base),str(base.parent/'EXP1641')]
import coverage as a
from check_audit_merge import incremental

F={}
for h,(code,_,_,_,streams) in a.read(186,'atlas').items():
    for i,(k,n,_) in enumerate(streams):
        if k=='Config-N-ResolvedFeatures':
            F[h[:8],i]=(h,code,n)
M={(h,i):r for h,i,r in a.read(186,'ledger') if (h,i) in F}
for e in a.ATLAS_DELTAS:
    for h,i,j,d in a.checked(e,'delta'):
        if j is None and (h,i) in M:
            M[h,i]=incremental(M[h,i],d,F[h,i][-1])
out=defaultdict(list)
for key,rs in M.items():
    for j,(p,z,k,*_) in enumerate(rs):
        if k!='outside' or j==0 or j+1==len(rs) or z-p<14:
            continue
        left,right=rs[j-1][2],rs[j+1][2]
        if right=='topologyComponent.innerTag' and left in ('checkedCopiedName.nativeWord7','copiedNamingLink.savedSecond'):
            h,code,_=F[key]
            out[left].append([h,key[1],code,p,z])
print(json.dumps([dict(k='Config-N-ResolvedFeatures',pre=x,post='topologyComponent.innerTag',rows=sorted(rows))
                  for x,rows in sorted(out.items())],sort_keys=True,separators=(',',':')))
