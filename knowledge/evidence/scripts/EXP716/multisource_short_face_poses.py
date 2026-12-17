"""Find the receiving sketch placement from an independently witnessed short tag."""
from bisect import bisect_left,bisect_right
from collections import Counter,defaultdict
import json,struct,sys
from pathlib import Path

P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,192,203,226,228)]
from arrays import inputs,arrays
from virtual import recover
from feature_nodes import candidates,features_tag,xml
from face_poses import pose,close,dot
from repeat_faces import placements

C=Counter(); W=defaultdict(list); out=[]; vertices=[]; support=[]
t=sys.argv[3];raw=json.load(open(t));R={(r[0],r[1],r[6]):r for r in raw['rows'] if not r[-1]}
for r in raw['pointRows']:
 d,i,c,name,a,z,p,k,off,xy,key,fields=r
 if (d[:8],i,p) in R:W[d,i].append(r)
BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'],f['version']
 if not any(a[0]==d for a in W):continue
 kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
 nm={(int(n.get('id')),n.get('Name')):n.tag for n in xml(kw) if n.get('id') and n.get('Name')}
 for s in f['streams']:
  i,b=s['id'],s['data']
  if (d,i) not in W:continue
  try:
   A=list(arrays(b,c));more,_=recover(b,c,A);A=sorted(A+[r[0] for r in more],key=lambda r:r[0])
   ns=sorted((a,k,nm[k,n]) for a,_,k,n in candidates(b,features_tag(b)) if (k,n) in nm)
   anchors,vv=placements(b,c)
   known={r[-1][3] for r in vv if r[1] in anchors}
   pp=[r for r in vv if r[1] in anchors or r[-1][3] in known]
  except BAD:continue
  ax=[r[0] for r in A]
  frames=sorted((r for r in s['parts'] if r['mode']=='frame' and r['kind'] in ('partition','plain')),key=lambda r:r['start'])
  fx=[r['start'] for r in frames]
  for r in W[d,i]:
   _,_,_,name,a,z,p,k,off,xy,key,_=r
   nx=bisect_right(ax,a)
   stop=ax[nx] if nx<len(ax) else len(b)
   owner=next((n for n in reversed(ns) if n[0]<a),None)
   C['receiverLocations']+=1
   Q=[]
   for pos,pa,_,pe,*rest in pp:
    if not z<=pos<pe<=stop:continue
    C['sameArrayInterval']+=1
    own=next((n for n in reversed(ns) if n[0]<pos),None)
    if owner is None or own!=owner or owner[-1] not in ('Sketch','3DProfileFeature'):continue
    O,N,_,M,_,V,E=pose(b,pa)
    if not close(N,M[2::3]) or not close(V,tuple(-dot(O,M[j::3]) for j in range(3))):continue
    Q.append([pos,pa,pe,O,N,M,V])
   C['oneExactSameSketchPlacement']+=len(Q)==1
   if len(Q)!=1:continue
   pos,pa,pe,O,N,M,V=Q[0]
   frame_index=bisect_left(fx,pos)-1
   frame=frames[frame_index] if frame_index>=0 and max(a,owner[0])<=fx[frame_index] and frames[frame_index]['end']<=pos else None
   C['independentWithinSketchFrame']+=frame is not None
   C['shortPlacement']+=pa not in anchors
   out.append([d[:8],i,c,p,a,z,k,off,owner[1],pos,pe,None if frame is None else frame['start'],pa not in anchors])
   r[11]=[[pos,pe,O,N,M,V]]
   vertices.append(r)
   if frame is not None:
    boxAt=pe-32
    support.append([d,i,c,pos,owner[1],pos,owner[0],stop,name,O,N,M,V,
                     struct.unpack_from('<4d',b,boxAt),[frame],boxAt])
print(json.dumps(dict(counts=C,rows=sorted(out),pointRows=sorted(vertices),supportRows=sorted(support)),indent=2,sort_keys=True))
