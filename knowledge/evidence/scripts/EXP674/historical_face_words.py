from collections import Counter
import json,struct,sys
from pathlib import Path
base=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(base/f'EXP{n}') for n in (183,203,226,268,302,567)]
from arrays import inputs
from face_poses import FACE,pose
from component_face_spans import WRAPPER,width
from topology_naming_rows import naming

obs=Counter();samples=[]
R={}
for v in json.load(open(sys.argv[3]))['rows']:
 q=[(r[1],f[0],f[1]) for r in v[9] if r[0]!='final' for f in r[3]]
 if q and not any(r[3] for r in v[9] if r[0]=='final'):
  R.setdefault((v[0],v[1]),[]).append([v[5],v[4],v[6],q])
hit=Counter();dist={}
P={}
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 for s in f['streams']:
  b=s['data'];i=s['id'];w=R.get((d,i),[])
  for here,sketch,frame,q in w:
   if b[here:here+len(FACE)]!=FACE:raise ValueError('bad plane anchor')
   _,_,_,_,_,_,end=pose(b,here+len(FACE))
   roots=[]
   for g in (23,31):
    a=end+g
    if not b.startswith(WRAPPER,a):continue
    p=a+len(WRAPPER)+width(c)+5
    if not naming(b,p+38):continue
    roots.append((p,a,g))
   obs['nameWrapperValid']+=len(roots)==1
   if len(roots)!=1:continue
   p,a,g=roots[0]
   fields=[("prefix",p,38),("beforeFace",a,len(WRAPPER)+width(c)+5),("naming",p+38,80),("afterPose",end,g)]
   R0=[]
   for k,vals in [('stage',{u[0] for u in q}),('face',{u[1] for u in q}),('body',{u[2] for u in q})]:
    if len(vals)!=1:continue
    n=next(iter(vals))
    obs['usable.'+k]+=1
    if n<4:obs['small.'+k]+=1
    for label,start,length in fields:
     for num in (2,4):
      matches=[]
      for j in range(length-num+1):
       x=int.from_bytes(b[start+j:start+j+num],'little')
       key=(label,k,num,j)
       if n>=4:
        dist.setdefault(key,Counter())[x]+=1
       if x!=n:continue
       hit[key]+=1
       if n>=4:P.setdefault(key,set()).add(n)
       matches.append(j)
      if matches:R0.append([label,k,num,matches])
   samples.append([d,i,c,here,sketch,frame,p,q,R0])
print(json.dumps(dict(obs=obs,sameOffset=sorted((v,len(P.get(k,())),*k,dist.get(k,Counter()).most_common(3)) for k,v in hit.items() if v>=2),rows=samples),indent=2))
