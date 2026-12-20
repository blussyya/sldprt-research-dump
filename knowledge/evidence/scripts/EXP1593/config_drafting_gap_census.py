"""Find outside Config-N intervals between equation and drafting records."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import coverage as atlas

subset={(h,i)for h,i,j,rows in atlas.checked(1197,'delta')if j is None and any(r[2]=='draftingExclusionList.prefixWordsUnknown' for r in rows)}
wanted={(h[:8],i):(h,c,n) for h,(c,_,_,_,streams) in atlas.read(186,'atlas').items()
        for i,(kind,n,_) in enumerate(streams) if kind=='Config-N' and (h[:8],i) in subset}
ranges={(d,i):rs for d,i,rs in atlas.read(186,'ledger') if (d,i) in wanted}
for e in atlas.ATLAS_DELTAS:
    for d,i,j,rs in atlas.checked(e,'delta'):
        if j is None and (d,i) in ranges:
            ranges[d,i]=atlas.merge(ranges[d,i],rs,wanted[d,i][-1])
rows=[]
for key,rs in sorted(ranges.items()):
    h,c,_=wanted[key]
    for j,(a,z,k,*_) in enumerate(rs):
        if k!='outside' or not (0<j<len(rs)-1):
            continue
        if (rs[j-1][2],rs[j+1][2])==('equation.managerCount','draftingExclusionList.prefixWordsUnknown'):
            rows.append([h,c,key[1],a,z])
print(json.dumps(dict(rows=rows,counts=Counter(rows=len(rows),bytes=sum(z-a for _,_,_,a,z in rows))),sort_keys=True,separators=(',',':')))
