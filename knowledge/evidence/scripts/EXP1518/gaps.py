"""Find the published CMgr header stamp to compact graph range boundaries."""
import collections as C
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1]).resolve()/'EXP1505'))
from coverage import read,checked,merge,ATLAS_DELTAS
atlas=read(186,'atlas')
w={(h[:8],i):(h,n,c) for h,(c,_,_,_,rs) in atlas.items() for i,(f,n,_) in enumerate(rs) if f=='CMgr'}
ledger={(h,i):rs for h,i,rs in read(186,'ledger') if (h,i) in w}
for n in ATLAS_DELTAS:
    for h,i,j,rs in checked(n,'delta'):
        if j is None and (h,i) in w:
            ledger[h,i]=merge(ledger[h,i],rs,w[h,i][1])
out=[]
for k,rs in ledger.items():
    h,_,c=w[k]
    for j,(a,z,t,*_) in enumerate(rs):
        if t=='outside' and j and j+1<len(rs) and rs[j-1][2]=='cmgrHeaderCopy.configurationStamp' and rs[j+1][2]=='cmgrCompactAtoms.keyCount':
            out.append([h,k[1],c,a,z])
assert len(out)==107 and sum(z-a for _,_,_,a,z in out)==41033
print(json.dumps(sorted(out),separators=(',',':')))
