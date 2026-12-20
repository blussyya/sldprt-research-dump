"""Read the target CMgr intervals from the checked earlier atlas."""
import sys,json,collections as C
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1]).resolve()/'EXP1505'))
from coverage import read,checked,merge,ATLAS_DELTAS
A=read(186,'atlas')
W={(h[:8],i):(h,n,code) for h,(code,_,_,_,rs) in A.items() for i,(f,n,_) in enumerate(rs) if f=='CMgr'}
L={(h,i):rs for h,i,rs in read(186,'ledger') if (h,i) in W}
for k in ATLAS_DELTAS:
 for h,i,j,ds in checked(k,'delta'):
  if j is None and (h,i) in W:L[h,i]=merge(L[h,i],ds,W[h,i][1])
O=C.defaultdict(list)
for (h,i),rs in L.items():
 full,n,c=W[h,i]
 for j,(a,z,typ,*_) in enumerate(rs):
  if typ=='outside':
   left=rs[j-1][2] if j else 'BOF'
   right=rs[j+1][2] if j+1<len(rs) else 'EOF'
   O[left,right].append([full,i,c,a,z])
print(json.dumps(sorted([[sum(z-a for _,_,_,a,z in q),l,r,q] for (l,r),q in O.items() if (l,r)==('managerObjects.configurationString','managerCreationList.creationListClass')],reverse=True),separators=(',',':')))


