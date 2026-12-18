from bisect import bisect_right
from collections import Counter,defaultdict
import json,lzma,math,re,struct,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,195,203)]
from arrays import inputs
from parameters import short
from feature_nodes import candidates,features_tag,xml
W=defaultdict(list)
for d,i,c,a,p,z,*_ in json.load(lzma.open(P/'EXP751'/'net-display-points.json.xz'))['rows']:
 if 15000<=c<=17000 and z-a==310:
  W[d,i].append((c,a))
digests={d for d,_ in W}
C=Counter();O=[];By=defaultdict(Counter)
number=re.compile(r'^-?\d+(?:[.,]\d+)?$')
for f in inputs(*map(Path,sys.argv[1:3])):
 d=f['sha'][:8];c=f['version']
 if d not in digests:continue
 key=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
 if not key:continue
 N={(int(n.get('id')), n.get('Name')):n for n in xml(key) if n.get('id') and n.get('Name')}
 for s in f['streams']:
  i=s['id']; b=s['data']
  if not W.get((d,i)):continue
  tag=features_tag(b)
  nodes=sorted((p,k) for p,_,j,n in candidates(b,tag) if (k:=(j,n)) in N)
  starts=[k[0] for k in nodes]
  def near(a):
   j=bisect_right(starts,a)-1
   return nodes[j][1] if j>=0 else None
  A={v:(a,n,near(a)) for a,_,v,n in short(b,tag,c)}
  for code,a in W.pop((d,i)):
   assert code==c
   C['tested']+=1
   group=near(a)
   j=[a-k for k in (213,285) if a-k in A and A[a-k][2]==group]
   if len(j)!=1:continue
   v=j[0]; p,n,_=A[v]
   x=struct.unpack_from('<d',b,v)[0]
   C['sameOwnerParameterAtOffset']+=1
   if not math.isfinite(x) or x<=1e-9:continue
   vals={e.text for e in N[group].findall('Dimension') if e.get('Name')==n and e.text and number.fullmatch(e.text)}
   if len(vals)!=1:continue
   txt=next(iter(vals)).replace(',','.')
   tol=0.5*10**(-len(txt.partition('.')[2]))+1e-10
   printed=float(txt)
   ok=[k for k in (.001,.0254,.01,1.) if abs(x-printed*k)<=tol*k]
   if len(ok)!=1:continue
   C['keywordAgreesWithScalar']+=1
   u=struct.unpack_from('<3d',b,a)
   A0=struct.unpack_from('<3d',b,a+56)
   B0=struct.unpack_from('<3d',b,a+104)
   dx,dy,_= [q-p for p,q in zip(A0,B0)]
   error=abs(abs(-dx*u[1]+dy*u[0])-x)
   length=math.dist(A0,B0)
   eq0=b[a+56:a+80]==b[a+80:a+104]
   eq1=b[a+104:a+128]==b[a+128:a+152]
   C['bothAnchorCopies']+=eq0 and eq1
   C['sameProjectedLength']+=error<=1e-9
   C['sameDirectLength']+=abs(length-x)<=1e-9
   C['wrongProjection']+=abs(abs(dx*u[0]+dy*u[1])-x)<=1e-9
   By[c,a-v]['attempts']+=1
   By[c,a-v]['match']+=error<=1e-9
   O.append([d,i,c,group[0],p,v,a,error,eq0,eq1])
assert not W and C['sameProjectedLength'] == C['sameOwnerParameterAtOffset'] == 46
assert C['wrongProjection'] == 0 and C['bothAnchorCopies'] == 46
print(json.dumps(dict(counts=C, rows=sorted(O), by=[[list(k),v] for k,v in sorted(By.items())]),indent=2))
