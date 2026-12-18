import pathlib,sys,struct,collections,re,json,math
P=pathlib.Path
sys.path[:0]=[str(P(__file__).resolve().parents[1]/f'EXP{i}') for i in (183,192,199,203,210,213,225,330,458)]
from arrays import arrays,u32,u16
from virtual import recover
from feature_nodes import candidates,features_tag,inputs,xml
from placements import planes,pose
root,maps,report=map(P,sys.argv[1:])
wanted={'118a3cb0','09d353a9','069cc82c','02646c4d','096c6b59','0db9f445','1ee60868','14f9214b'}
J=collections.defaultdict(list)
for x in json.loads(report.read_text()):
 if x['file'][:8] in wanted and x.get('variants'):J[x['file']].append(x)
out=[]
for f in inputs(root,maps):
 h=f['sha'];Q=J.pop(h,[])
 if not Q:continue
 K={(int(e.get('id')),e.get('Name')):e.tag for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB') for e in xml(s) if e.get('id') and e.get('Name')}
 for q in Q:
  id=q['stream'];S=f['streams'][id];b=S['data'];code=q['code'];v,=q['variants'];sk,n,p=v['feature'],v['segment'],q['body']
  N=[(a,j,K[j,name]) for a,_,j,name in candidates(b,features_tag(b)) if (j,name) in K]
  # The first following extrusion is a candidate owner, not an inferred link.
  E=[(a,j) for a,j,t in N if a>p and t=='Extrusion'][:1]
  if not E:continue
  limit,extrude=E[0]
  spans=[(a,N[k+1][0] if k+1<len(N) else len(b)) for k,(a,j,t) in enumerate(N) if j==sk]
  D=list(arrays(b,code));V,_=recover(b,code,D)
  for G in D+[q[0] for q in V]:
   if not any(a<G[0]<G[1]<=z for a,z in spans):continue
   X=[struct.unpack_from('<dd',b,k[3]+2) for k in G[2]]
   def point(i):return [*X[i],0]
   candidates0=[]
   for i,r in enumerate(G[3]):
    p0=u32(b,r[1]);s0=u32(b,r[1]+4)
    if n not in (p0,s0):continue
    i0,i1=struct.unpack_from('<HH',b,r[3])
    candidates0.append([i,p0,s0,[point(i0),point(i1)]])
   if len(candidates0)<2:continue
   out.append(dict(file=h,stream=id,code=code,sketch=sk,reference=p,segment=n,extrude=extrude,
                   role=q['className'],choices=candidates0))
pairs=[]
for i,a in enumerate(out):
 if 'Right' not in a['role']:continue
 L=[b for b in out[i+1:] if b['file']==a['file'] and b['stream']==a['stream'] and b['sketch']==a['sketch'] and b['extrude']==a['extrude'] and 'Left' in b['role'] and 0<b['reference']-a['reference']<600]
 if L:pairs.append([a,L[0]])
print(json.dumps(pairs))
