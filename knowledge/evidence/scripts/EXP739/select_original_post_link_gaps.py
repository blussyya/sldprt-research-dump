from collections import Counter,defaultdict
from pathlib import Path
import json,sys
P=Path(__file__).resolve().parents[1];sys.path[:0]=[str(P/f'EXP{n}') for n in (200,735)]
from coverage import ATLAS_DELTAS,checked,read,merge
D=defaultdict(list)
for n in ATLAS_DELTAS:
 for d,i,j,r in checked(n,'delta'):
  if j is None:D[d,i].append(r)
ledger={(d,i):r for d,i,r in read(186,'ledger')}
C=Counter();R=[]
for sha,(code,_,_,_,ss) in read(186,'atlas').items():
 d=sha[:8]
 for i,(k,size,parts) in enumerate(ss):
  if k!='Config-N-ResolvedFeatures':continue
  spans=ledger[d,i]
  for v in D[d,i]:spans=merge(spans,v,size)
  for idx,(a,z,h,*_) in enumerate(spans):
   if h!='outside':continue
   l=spans[idx-1][2] if idx else None
   r=spans[idx+1][2] if idx+1<len(spans) else None
   if l=='copiedNamingLink.savedSecond' and r=='topologyReference.shortTag' and z-a in (8,12,16,20):
    C[k,l,r,z-a]+=1
    R.append([d,i,code,k,a,z,l,r])
print(json.dumps(dict(groups=[[list(k),v] for k,v in C.most_common()],rows=sorted(R)),indent=2))
