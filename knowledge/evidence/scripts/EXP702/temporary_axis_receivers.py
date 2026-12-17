"""Find the receiving sketch entity and independently stored placement."""
from bisect import bisect_right
from collections import Counter,defaultdict
from pathlib import Path
import json,struct,sys

P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,188,192,203,225,226,228)]
from arrays import inputs,arrays
from face_poses import pose,close,dot,FACE
from feature_nodes import xml,candidates,features_tag
from virtual import recover
from repeat_faces import placements

W=defaultdict(list);C=Counter();out=[]
for r in json.load(open(sys.argv[3]))['rows']:W[r[0],r[1]].append(r)
BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'],f['version']
 kw=next((q for q in f['streams'] if q['type'] in ('KeyWords','KeyWords__ZLB')),None)
 keys={(int(x.get('id')),x.get('Name')) for x in xml(kw) if x.get('id') and x.get('Name')}
 for s in f['streams']:
  b,i=s['data'],s['id'];R=W[d,i]
  if not R:continue
  try:
   A=list(arrays(b,c));more,_=recover(b,c,A);A=sorted(A+[x[0] for x in more],key=lambda u:u[0])
  except BAD:
   C['unreadSketchArrays']+=len(R)
   continue
  ax=[u[0] for u in A]
  try:
   anchors,repeats=placements(b,c)
   known={r[-1][3] for r in repeats if r[1] in anchors}
   plane=[(r[0],pose(b,r[1])) for r in repeats if r[1] in anchors or r[-1][3] in known]
  except BAD:plane=[]
  try:
   nodes=sorted((a,k) for a,_,k,n in candidates(b,features_tag(b)) if (k,n) in keys)
  except BAD:nodes=[]
  for r in R:
   at=r[4]
   j=bisect_right(ax,at)-1
   if j<0:continue
   a,z,points,lines,arcs,*_=A[j]
   positions=[struct.unpack_from('<2d',b,p[3]+2) for p in points]
   entities=[]
   for group in (points,lines,arcs):
    for h,v in enumerate(group):
     ptr=v[1]+(45 if group is points else 43)
     if not ptr<=at<v[4]:continue
     try:
      inds=[h] if group is points else list(struct.unpack_from('<HH',b,v[3]))
      if group is arcs:inds.append(struct.unpack_from('<H',b,v[2])[0])
      pts=[positions[k] for k in inds]
     except BAD:continue
     entities.append(['point' if group is points else 'line' if group is lines else 'arc',ptr,v[4],h,inds,pts])
   C['inOneReceivingEntity']+=len(entities)==1
   if len(entities)!=1:continue
   kind,ptr,refEnd,h,indices,pts=entities[0]
   C[kind]+=1
   after=A[j+1][0] if j+1<len(A) else len(b)
   own=[]
   for at0,q in plane:
    o,n,flag,R0,u,t,E=q
    if not z<=at0<E<=after:continue
    if not close(R0[2::3],n) or not close(tuple(-dot(o,R0[k::3]) for k in range(3)),t):continue
    own.append([at0,o,n,R0,t])
   C['exactPoseCandidate']+=len(own)==1
   idx=next((x for x,_ in reversed(nodes) if x<=a),None)
   out.append([d,i,c,s['name'],at,a,z,kind,ptr,refEnd,h,indices,pts,own,r[6],idx])
print(json.dumps(dict(counts=C,rows=sorted(out)),indent=2))
