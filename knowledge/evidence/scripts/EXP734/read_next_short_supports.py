from bisect import bisect_right
from collections import Counter,defaultdict
import json,math,struct,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,203,226)]
from feature_nodes import inputs,candidates,features_tag,xml
from face_poses import pose

checked=json.loads(Path(sys.argv[3]).read_text())['rows']
full=json.loads(Path(sys.argv[4]).read_text())['rows']
known={(r[0],r[6]) for r in checked}
replay=json.loads(Path(sys.argv[5]).read_text())['edgeEnds']
after={r[0]:(r[3],r[8][0][0],r[8][0][1]) for r in json.loads(Path(sys.argv[6]).read_text())['rows']}
want=defaultdict(list)
traces=defaultdict(list)
for q in full:
 if (q[0],q[6]) not in known:
  want[q[0],q[1]].append(q)
for r in replay:
 if r[0]=='placementRestored':traces[r[1]].append(r)

out=[]; receivers=[]; counts=Counter()
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'],f['version']
 if d[:8] not in after:continue
 at,feature_at,owner=after[d[:8]]
 kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
 ns={(int(n.get('id')),n.get('Name')):n.tag for n in xml(kw) if n.get('id') and n.get('Name')}
 for s in f['streams']:
  i=s['id']; rows=want.get((d,i))
  if not rows:continue
  b=s['data']
  assert s['type']=='Config-N-ResolvedFeatures'
  node=[(a,x,k) for a,_,x,k in candidates(b,features_tag(b)) if (x,k) in ns]
  there=next(q for q in node if q[:2]==(feature_at,owner))
  bound=next((q[0] for q in node if q[0]>there[0]),len(b))
  cases=[r for r in traces[d[:8]] if max(q[5] for q in rows)<r[8]<bound]
  if len(cases)!=1:continue
  r=cases[0]; address=r[8]
  tag=struct.unpack_from('<H',b,address)[0]
  if not 0x8000<=tag<0xffff:continue
  o,n,_,rotation,_,translation,end=pose(b,address+2)
  expect=tuple(-sum(x*y for x,y in zip(o,rotation[j::3])) for j in range(3))
  assert math.dist(expect,translation)<=1e-12 and math.dist(n,rotation[2::3])<=1e-12
  bundle=sorted((v for v in s['parts'] if v['kind'] in ('partition','plain') and v['mode']=='frame' and
                 max(q[5] for q in rows)<v['start']<v['end']<=address),key=lambda x:x['start'])
  if not bundle:continue
  counts['shortPlanes']+=1
  state=bundle[-1]
  out.append([d,i,c,address,owner,address,feature_at,bound,s['name'],o,n,rotation,translation,
              struct.unpack_from('<4d',b,end-32),[state],end-32])
  for q in rows:
   assert q[5]<address
   receivers.append(q[:11]+[[[address,end,o,n,rotation,translation]]])
  counts['receivers']+=len(rows)
Path(sys.argv[7]).write_text(json.dumps(out)+'\n')
print(json.dumps(dict(counts=counts,rows=sorted(receivers)),indent=2,sort_keys=True))
