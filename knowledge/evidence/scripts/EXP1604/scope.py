"""Locate unresolved subranges within already bounded RF topology components."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import coverage as P

W={(h[:8],i):(h,code,n) for h,(code,_,_,_,streams) in P.read(186,'atlas').items()
    for i,(kind,n,_) in enumerate(streams)if kind=='Config-N-ResolvedFeatures'}
Q=defaultdict(list)
for e in P.ATLAS_DELTAS:
 for h,i,j,R in P.checked(e,'delta'):
    if j is None and (h,i) in W:
        Q[h,i].append(R)
rows=[]
kinds=Counter()
code=Counter()
for h,i,R in P.read(186,'ledger'):
 if (h,i) not in W:
    continue
 full,c,n=W[h,i]
 for layer in Q[h,i]:
    R=P.merge(R,layer,n)
 for k,(a,z,l,*_) in enumerate(R):
    if l!='topologyComponent.bodyUnknown':
       continue
    left=R[k-1][2]if k else 'BOF'
    right=R[k+1][2]if k+1<len(R)else 'EOF'
    kinds[c,left,right,z-a]+=1
    code[c,z-a]+=1
    rows.append([full,i,c,a,z,left,right])
print(json.dumps(dict(rows=sorted(rows),bytes=sum(z-a for h,i,c,a,z,l,r in rows),byCode=[[*k,v]for k,v in sorted(code.items())],
    byNeighbor=[[*k,v]for k,v in sorted(kinds.items(),key=lambda kv:(-kv[1],kv[0]))]),separators=(',',':')))
