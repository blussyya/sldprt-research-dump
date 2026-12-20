"""Read remaining component-property tails from the current atlas."""
import collections
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import coverage as a
wanted={(h[:8],i):(h,c,n) for h,(c,_,_,_,ss) in a.read(186,'atlas').items()
        for i,(kind,n,_) in enumerate(ss) if kind=='Config-N'}
ledger={(h,i):r for h,i,r in a.read(186,'ledger') if (h,i) in wanted}
for exp in a.ATLAS_DELTAS:
    for h,i,j,rs in a.checked(exp,'delta'):
        if j is None and (h,i) in ledger:
            ledger[h,i]=a.merge(ledger[h,i],rs,wanted[h,i][-1])
rows=[]
for k,rs in ledger.items():
    for j,(p,q,kind,*_) in enumerate(rs):
        if kind=='outside' and j>0 and j+1<len(rs) and rs[j-1][2]=='crossArchiveNaming.storedSecond' and rs[j+1][2]=='componentProperties.rowWordUnknown':
            h,c,_=wanted[k]
            rows.append([h,c,k[1],p,q])
print(json.dumps(dict(rows=sorted(rows),widths=collections.Counter(z-a for _,_,_,a,z in rows)),
                 sort_keys=True,separators=(',',':')))
