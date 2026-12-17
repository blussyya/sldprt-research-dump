from collections import Counter,defaultdict
import json,struct,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,203,226,268,567)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml
from topology_naming_rows import indexed_seconds,naming

V=defaultdict(list);F={};B=defaultdict(list)
for r in json.load(open(sys.argv[3]))['rows']:
 if any(x[3] for x in r[12]):V[r[0],r[1]].append(r)
for r in json.load(open(sys.argv[4]))['rows']:
 d,i,c,loc,sketch,frame,p,*_=r;F[d,i,loc]=p
for r in json.load(open(sys.argv[5]))['rows']:B[r[0],r[1],r[4]].append(r)
K=Counter();out=[]
BAD=(AssertionError,IndexError,KeyError,TypeError,ValueError,UnicodeError,struct.error)
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
 if not kw or not any(k[0]==d for k in V):continue
 names={(int(n.get('id')),n.get('Name')):n.tag for n in xml(kw) if n.get('id') and n.get('Name')}
 for s in f['streams']:
  b,i=s['data'],s['id']
  if not V[d,i]:continue
  try:
   features=[(p,k,names[k,n]) for p,_,k,n in candidates(b,features_tag(b)) if (k,n) in names]
   clock=indexed_seconds(b,c,set(names))
  except BAD:continue
  for r in V[d,i]:
   K['confirmedGeometry']+=1
   key=r[10]
   if key is None:continue
   ident,stamp=key[-2:]
   own=[x for x in features if x[1]==ident and x[0]<r[4]]
   K['namedEarlierIndexedFeature']+=len(own)==1
   K['clockMatched']+=stamp in clock.get(ident,())
   p=F.get((d,i,r[8]))
   q=naming(b,p+38) if p is not None else None
   xy={(st,stage,y[2]) for st,stage,x,same in r[12] for y in same}
   boxes=[]
   for other in B[d,i,ident] if len(own)==1 else []:
    witness=sorted((st,stage,body) for st,stage,body,_,_,_ in other[10]
                   if ('main' if st=='history' else st,stage,body) in xy)
    if witness:boxes.append([other[3],other[4],witness,other[14]])
   if q:
    K['alsoSupportPlaneNamed']+=1
    K['bothNamesSame']+=tuple(q[-2:])==(ident,stamp)
    K['planeIdPlusOne']+=(q[-2]+1,q[-1])==(ident,stamp)
   K['exactVertexAndNamedBoxState']+=bool(boxes)
   K['exactVertexAndDirectlyOwnedBoxState']+=any(x[-1] for x in boxes)
   out.append([d,i,c,r[5],r[8],ident,stamp,own,stamp in clock.get(ident,()),q,boxes])
print(json.dumps(dict(counts=K,rows=sorted(out)),indent=2))
