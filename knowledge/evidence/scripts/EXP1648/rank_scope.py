"""Locate remaining gaps between two already-checked font records."""
import collections
import json
from pathlib import Path
import sys

base,fast=map(Path,sys.argv[1:])
sys.path.insert(0,str(base))
sys.path.insert(0,str(fast))
import coverage as a
from check_audit_merge import incremental as fast_merge

targets={(h[:8],i):(code,size,h) for h,(code,_,_,_,streams) in a.read(186,'atlas').items()
         for i,(kind,size,_) in enumerate(streams) if kind=='Config-N'}
ledger={(h,i):r for h,i,r in a.read(186,'ledger') if (h,i) in targets}
for ex in a.ATLAS_DELTAS:
    for h,i,j,d in a.checked(ex,'delta'):
        if j is None and (h,i) in ledger:
            ledger[h,i]=fast_merge(ledger[h,i],d,targets[h,i][1])
out=[];totals=collections.Counter()
for (h,i),rs in ledger.items():
    for j,(l,r,k,*_) in enumerate(rs):
        if k!='outside' or j==0 or j+1==len(rs) or (rs[j-1][2],rs[j+1][2])!=('style.fontData','style.fontName'):
            continue
        c,_,full=targets[h,i]
        out.append([full,i,c,l,r])
        totals[r-l]+=1
print(json.dumps(dict(widths=totals,rows=sorted(out)),sort_keys=True,separators=(',',':')))
