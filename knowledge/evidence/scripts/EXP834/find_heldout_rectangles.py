"""EXP-834. List both candidate axes of each checked rectangular source sketch."""
import itertools,sys,struct,math,json,collections
from pathlib import Path
P=Path(__file__).resolve().parent.parent/'EXP833'
sys.path.insert(0,str(P))
from read_repeated_legacy_frames import frame,PAIR,inputs,broad,vector,features_tag,candidates,xml
T=1e-9
rows=[];stats=collections.Counter();templates=collections.Counter()
seen=set()
for f in inputs(*map(Path,sys.argv[1:3])):
 d,c=f['sha'],f['version']
 if d in seen:continue
 seen.add(d)
 for S in f['streams']:
  if S['type']!='Config-N-ResolvedFeatures':continue
  b=S['data'];C=[]
  for m in PAIR.finditer(b):
   p=m.start()-143
   E=frame(b,p)
   if E is not None:C.append((p,E))
  if not C:continue
  Q=list(broad(b,c))
  kw=next(q for q in f['streams'] if q['type'] in ('KeyWords','KeyWords__ZLB'))
  N={(int(x.get('id')),x.get('Name')):x.tag for x in xml(kw) if x.get('id') and x.get('Name')}
  F=[(p,i,N[i,n]) for p,z,i,n in candidates(b,features_tag(b)) if (i,n) in N]
  for p,(M,T0,O,N) in C:
   stats[c]+=1
   a=max((q for q in Q if q[1]<p),key=lambda q:q[1],default=None)
   if a is None:templates[c,'noArray']+=1;continue
   prev=max((q for q in F if q[0]<p),default=None)
   indexed=bool(prev and prev[0]<a[0] and prev[2]=='Sketch')
   local=[vector(b,r[3]+2,2) for r in a[2]]
   links=[]
   for j in a[3][0]:
    u,v,mask=struct.unpack_from('<3H',b,j[3])
    if mask and max(u,v)<len(local) and u!=v:
     links.append((u,v,struct.unpack_from('<I',b,j[1])[0]))
   registry=collections.defaultdict(list)
   for u,v,key in links:registry[u].append((v,key));registry[v].append((u,key))
   active=[]
   for u,v,key in links:
    for k in [u,v]:
     if math.hypot(*local[k])>T:continue
     for axis in (0,1):
      l=v if k==u else u
      if abs(local[l][1-axis])>T or abs(local[l][axis])<=T:continue
      for w,key1 in registry[l]:
       if w in (k,l) or abs(local[w][1-axis])<=T or abs(local[w][axis]-local[l][axis])>T:continue
       for z,key2 in registry[w]:
        if z in (k,l,w) or abs(local[z][1-axis]-local[w][1-axis])>T or abs(local[z][axis])>T:continue
        for e,key3 in registry[z]:
         if e!=k:continue
         active.append((k,l,w,z,axis,(key,key1,key2,key3)))
   uniq={tuple(v[:5]):v[5] for v in active}
   if uniq:templates[c,'candidateRectangles']+=len(uniq)
   else:templates[c,'noRectangle']+=1
   for (u,v,w,z,axis),keys in uniq.items():
    def world(x):
     return [sum(k*(i-j) for k,i,j in zip(t,(*x,0),T0)) for t in M]
    W=[world(local[k]) for k in (u,v,w,z)]
    rows.append(dict(file=d,save=c,stream=S['id'],offset=p,sketchStart=a[0],partial=[len(local),len(a[3][0])],
                     interval=p-a[1],normal=N,world=W,radius=abs(local[z][1-axis]),length=abs(local[v][axis]),keys=keys,axis=axis,slots=[u,v,w,z],indexed=indexed,sketchId=prev[1] if indexed else None))
print(json.dumps(dict(files=len(seen),stats=sorted(stats.items()),outcomes=[[c,k,x] for (c,k),x in sorted(templates.items())],candidates=rows),sort_keys=True))
