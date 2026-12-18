from bisect import bisect_right
from collections import Counter,defaultdict
from pathlib import Path
import json,re,struct,sys
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,203)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml
want={q[3]:(q[1],q[10]) for q in json.loads(Path(sys.argv[3]).read_text())['rows']}
out=[]; C=Counter()
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 if not f['sha'].startswith('c613782b'):continue
 ss={s['type']:s for s in f['streams']}
 kw=ss.get('KeyWords') or ss.get('KeyWords__ZLB')
 names={(int(x.get('id')),x.get('Name')) for x in xml(kw) if x.get('id') and x.get('Name')}
 G=defaultdict(dict)
 for s in f['streams']:
  i,b=s['id'],s['data']
  if i not in want:continue
  cfg,cls=want[i]
  nodes=sorted((p,k) for p,z,k,n in candidates(b,features_tag(b)) if (k,n) in names)
  Nk=[p for p,k in nodes]
  used=set()
  for m in re.finditer(re.escape(struct.pack('<H',0x8000|cls)),b):
   a=m.start()
   if a+70>len(b) or b[a+6:a+68]!=bytes(62):continue
   next_class=struct.unpack_from('<H',b,a+68)[0]
   if not 0x8000<next_class<0xffff:continue
   j=bisect_right(Nk,a)-1
   if j<0:continue
   p,k=nodes[j]
   if k in used:
    C['ownerHasMultipleCandidates']+=1
    continue
   used.add(k)
   w=struct.unpack_from('<I',b,a+2)[0]
   G[k][cfg]=[a,p,w,next_class]
   C['typedZeroEntryPackets']+=1
 for key,records in sorted(G.items()):
  if len(records)<2:continue
  adj=records.get(2),records.get(3)
  v=adj[1][2]-adj[0][2] if all(adj) else None
  if v is not None:C['matched'+str(v)]+=1
  out.append([key,v,[[k,*p] for k,p in sorted(records.items())]])
print(json.dumps(dict(counts=C,rows=out),indent=2,sort_keys=True))
