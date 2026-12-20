from collections import defaultdict
import sys,json
from pathlib import Path
sys.path.insert(0,str((Path(sys.argv[1])/'EXP1527').resolve()))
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
g={k:v for k,v in g.items() if k==('copiedNamingLink.savedSecond','parameterRelease.savedRelease')}
print(json.dumps([{'left':l,'right':r,'n':len(rows),'bytes':sum(b-a for _,_,_,a,b in rows),'rows':sorted(rows)} for (l,r),rows in sorted(g.items(),key=lambda q:(-sum(b-a for _,_,_,a,b in q[1]),q[0]))],separators=(',',':')))
