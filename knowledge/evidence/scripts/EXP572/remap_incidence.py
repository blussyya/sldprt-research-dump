"""EXP-572. Check whether old downstream IDs can be relabelled by incidence."""
import collections
import gzip
import json
import lzma
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{k}') for k in (183,203,570)]
from feature_nodes import inputs
from arrays import u32
from downstream_unique_ids import DECL, evidence, tags

def graph(faces,edges,variant):
 D={('f',i):[] for i in faces}
 for i,(_,rr) in edges.items():
  ek='e',i
  D[ek]=[]
  for j,target in enumerate(rr):
   fk='f',target
   if fk not in D:continue
   label=j if variant=='ordered' else j//2 if variant=='role' else 0
   D[ek].append((label,fk))
   D[fk].append((label,ek))
 return D
def colors(a,b):
 da={k:k[0] for k in a};db={k:k[0] for k in b}
 for i in range(30):
  code={}
  def run(g,d):
   h={}
   for k,r in g.items():
    s=d[k],tuple(sorted((label,d[t]) for label,t in r))
    h[k]=code.setdefault(s,len(code))
   return h
  na=run(a,da);nb=run(b,db)
  aa=collections.Counter(na.values());bbb=collections.Counter(nb.values())
  if aa!=bbb:return None,None,i
  same=len(aa)==len(set(da.values()))
  da,db=na,nb
  if same:return da,db,i
 return da,db,i

def links(g):
 out={}
 for key,rows in g.items():
  z=collections.defaultdict(list)
  for k,t in rows:z[t].append(k)
  out[key]={t:tuple(sorted(k)) for t,k in z.items()}
 return out

def isomorphisms(a,b,limit=10000):
 x,y,depth=colors(a,b)
 if x is None:return dict(matches=0,differAt=depth)
 a,b=links(a),links(b)
 pool=collections.defaultdict(list)
 for k,c in y.items():pool[c].append(k)
 possible={k:tuple(sorted(pool[c])) for k,c in x.items()}
 moved={}
 unavailable=set()
 seen=collections.defaultdict(set)
 probes=0; count=0
 def good(k,t):
  return all(a[k].get(q,())==b[t].get(r,()) for q,r in moved.items())
 def find():
  nonlocal probes,count
  probes+=1
  if probes>=100_000 or count>=limit:return
  if len(moved)==len(a):
   count+=1
   for x,y in moved.items():seen[x].add(y)
   return
  opts={}
  for k,choices in possible.items():
   if k not in moved:
    opts[k]=[t for t in choices if t not in unavailable and good(k,t)]
    if not opts[k]:return
  k=min(opts,key=lambda x:(len(opts[x]),-len(a[x]),x))
  for t in opts[k]:
   moved[k]=t;unavailable.add(t)
   find()
   unavailable.remove(t);del moved[k]
 find()
 return dict(matches=count,states=probes,capped=count>=limit or probes>=100_000,consensus=sum(len(a)==1 for a in seen.values()),agreed=[[k,*v] for k,v in sorted(seen.items()) if len(v)==1])


def main(root,maps,native_path):
    native=json.loads(native_path.read_text())
    disc=BASE/'EXP280'
    items=BASE/'EXP569'
    edges={}
    for sha,i,_,_,_,groups in evidence(disc/'ranges.json.gz',disc/'counts.json',gzip):
        for role,first,_,later in groups:
            if role=='edge':
                edges[sha[:8],i]=[(first[6],None),*((r[7],r[-1]) for r in later)]
    offsets={}
    for d,i,r in evidence(items/'original-ranges.json.xz',items/'original-counts.json',lzma):
        offsets[d,i,r[0][0]+30]=[a for a,_,k in r if k=='pairLocalId']
    result={}
    for f in inputs(root,maps):
        d=f['sha'][:8]
        for s in f['streams']:
            i=s['id']
            if (d,i) not in edges:
                continue
            b=s['data']
            _,parsed=tags(b,b.index(DECL))
            tables={role:{k:node for k,_,node in rows} for role,rows,_ in parsed}
            body,= [r for r in native[d] if r['stream']==s['name'].replace('DownstreamIdData','Partition')]
            assert not body['errors']
            fids={k for _,k,t in body['nodes'] if t==14}
            nedge={k:(0,[x,y,near[1],near[0]]) for k,x,y,_,_,near,_ in body['ordered']}
            if set(tables['face'].values())==fids and set(tables['edge'].values())==set(nedge):
                continue
            recorded={}
            tally=collections.Counter()
            for p,k in edges[d,i]:
                local=len(tables['face'])+1 if k is None else k+1
                names=[u32(b,j) for j in offsets[d,i,p]]
                tally['short']+=len(names)!=4
                tally['keyMissing']+=local not in tables['edge']
                tally['faceMissing']+=any(v not in tables['face'] for v in names)
                if len(names)==4 and local in tables['edge'] and all(v in tables['face'] for v in names):
                    assert local not in recorded
                    recorded[local]=(p,names)
            result[d]=dict(nativeFaces=len(fids),nativeEdges=len(nedge),recordedFaces=len(tables['face']),
                           recordedEdges=len(tables['edge']),joinedEdges=len(recorded),unjoined=tally)
            if len(recorded)!=len(nedge) or len(tables['face'])!=len(fids):
                continue
            for mode in ('ordered','role'):
                r=isomorphisms(graph(tables['face'],recorded,mode),graph(fids,nedge,mode))
                for typ,role in (('f','face'),('e','edge')):
                    pairs=[(x[1],y[1]) for x,y in r.get('agreed',[]) if x[0]==typ]
                    r[typ+'rawIdRetained']=sum(tables[role][k]==n for k,n in pairs)
                result[d][mode]=r
            k=min(recorded)
            change=list(recorded[k][1])
            options=sorted(set(tables['face'])-set(change))
            if options:
                change[3]=options[0]
                alt={**recorded,k:(recorded[k][0],change)}
                result[d]['singleChangedFace']=isomorphisms(graph(tables['face'],alt,'ordered'),
                                                           graph(fids,nedge,'ordered'))
    print(json.dumps(result,indent=2,sort_keys=True))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
