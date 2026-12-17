import collections,json,struct,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,203,268)]
from arrays import inputs
from topology_naming_rows import naming
from feature_nodes import candidates,features_tag,xml
W=collections.defaultdict(list)
mode=sys.argv[5]
data=json.load(open(sys.argv[3]))['rows']
for r in data:
 d,i,c=r[:3]
 if mode=='scope':
  refs={(st,stage,y[1]) for st,stage,n,hits,_ in r[9] if st!='final' for y in hits}
  W[d,i].append([r[3],r[4],r[6],refs])
 else:
  # The independently selected plane wrapper has a literal sketch node and exact historical loops.
  d,i,c,here,sketch,frame,p,hits,_=r
  refs={('main',stage,body) for stage,face,body in hits}
  W[d,i].append([p,p,frame,refs])
B=collections.defaultdict(list)
for r in json.load(open(sys.argv[4]))['rows']:
 B[r[0],r[1]].append(r)
counts=collections.Counter();rows=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
 if kw is None or not any(d==k[0] for k in W):continue
 names={(int(n.get('id')),n.get('Name')):n.tag for n in xml(kw) if n.get('id') and n.get('Name')}
 for s in f['streams']:
  i,b=s['id'],s['data']
  if not W[d,i]:continue
  try:features=[(p,k,names[k,n]) for p,q,k,n in candidates(b,features_tag(b)) if (k,n) in names]
  except (AssertionError,IndexError,KeyError,TypeError,ValueError,UnicodeError,struct.error):continue
  for off,ref,frame,states in W[d,i]:
   row=naming(b,ref+38)
   if not row:continue
   id0,clock=row[-2:]
   features0=[f for f in features if f[1]==id0 and f[0]<off]
   if len(features0)!=1:continue
   counts['earlierNamedFeatureInSameArchive']+=1
   boxes=[x for x in B[d,i] if x[4]==id0 and x[6]==features0[0][0]]
   counts['foundAnalyticBoxMatchForThatNamedFeature']+=bool(boxes)
   for r in boxes:
    h={(q[0],q[1],q[2]) for q in r[10] if q[0]!='current'}
    got=sorted((stage,body) for kind,stage,body in states for genre,t,x in h if kind=='main' and genre=='history' and stage==t and body==x)
    counts['sameHistoricalBodyAndStage']+=bool(got)
    counts['sameStageAndDirectArchiveOwner']+=bool(got) and r[14]
    rows.append([d,i,c,id0,off,frame,r[3],got,sorted(h,key=str),sorted(states,key=str),r[14]])
print(json.dumps(dict(counts=counts,rows=rows),indent=2))
