from collections import Counter,defaultdict
import json,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'EXP183'))
from arrays import inputs
K=defaultdict(list)
for d,i,c,label,a,z,L,R in json.load(open(sys.argv[3]))['rows']:
 if L=='copiedNamingLink.savedSecond' and R in ('topologyReference.shortTag','topologyComponent.innerTag') and z-a<=120:
  K[d,i].append([d,i,c,a,z,R])
X=defaultdict(Counter);R=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d=f['sha'][:8]; c=f['version']
 for s in f['streams']:
  i=s['id'];b=s['data']
  for _,_,_,a,z,kind in K.get((d,i),()):
   t,q=struct.unpack_from('<HH',b,a-16);fid,timestamp=struct.unpack_from('<II',b,a-8)
   start=tuple(struct.unpack_from('<H',b,k)[0] for k in range(a,z-1,2))
   n=next((i for i,x in enumerate(start) if x),None)
   X[kind,z-a][(start[:6],n)]+=1
   R.append([d,i,c,a,z,kind,t,q,fid,timestamp,start])
print(json.dumps(dict(groups=[[list(k),[[list(w[0]),w[1],n] for w,n in v.most_common(8)]]
                             for k,v in sorted(X.items(),key=lambda kv:-sum(kv[1].values()))],rows=R),indent=2,sort_keys=True))
