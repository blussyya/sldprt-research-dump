from collections import defaultdict
import sys,json
from pathlib import Path
sys.path.insert(0,str((Path(sys.argv[1])/'EXP1482').resolve()))
import coverage as P
atlas=P.read(186,'atlas')
lookup={(h[:8],i):(h,fam,size) for h,(_,_,_,_,ss) in atlas.items() for i,(fam,size,_) in enumerate(ss) if fam=='Config-N-ResolvedFeatures'}
led={(h,i):r for h,i,r in P.read(186,'ledger') if (h,i) in lookup}
for exp in P.ATLAS_DELTAS:
 for h,i,j,d in P.checked(exp,'delta'):
  if j is None and (h,i) in lookup: led[h,i]=P.merge(led[h,i],d,lookup[h,i][2])
g=defaultdict(list)
for (h,i),chain in led.items():
 full=lookup[h,i][0]
 for j,(a,b,tag,*_) in enumerate(chain):
  if tag=='outside':g[chain[j-1][2] if j else 'BOF',chain[j+1][2] if j+1<len(chain) else 'EOF'].append([full,i,atlas[full][0],a,b])
assert sum(b-a for rows in g.values() for _,_,_,a,b in rows)==3751884
rows=sorted(g['feature.tail','featureFolder.declaration'])
assert len(rows)==236
assert sum(z-a for _,_,_,a,z in rows)==32358
print(json.dumps(rows,separators=(',',':')))
