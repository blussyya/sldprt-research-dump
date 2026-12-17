from collections import Counter
import json,re,struct,sys
from bisect import bisect_right
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,192,203,226,268,312,567)]
from arrays import inputs,arrays,u16
from virtual import recover
from vertex_wrapper_spans import WRAPPER,VERTEX,prefix
from face_poses import FACE,pose,dot
from topology_naming_rows import naming

BAD=(AssertionError,IndexError,KeyError,TypeError,ValueError,UnicodeError,struct.error)
rows=[];C=Counter()
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'],f['version']
 for s in f['streams']:
  b,i=s['data'],s['id']
  if s['type']!='Config-N-ResolvedFeatures' or VERTEX not in b:continue
  try:
   A=list(arrays(b,c));res,_=recover(b,c,A);A=sorted(A+[x[0] for x in res],key=lambda q:q[0])
  except BAD:continue
  marks=[p[0] for p in A]
  faces=[]
  for m in re.finditer(re.escape(FACE),b):
   try:
    o,n,_,R,_,v,z=pose(b,m.end())
    if abs(sum(x*x for x in n)-1)>1e-12:continue
    faces.append((m.start(),z,o,n,R,v))
   except BAD:continue
  for m in re.finditer(re.escape(VERTEX),b):
   at=m.end();tail=at+38
   try:
    if not prefix(b,at):continue
    row=naming(b,tail)
   except BAD:continue
   C['declaredPrefix']+=1
   if row:C['firstNamedSource']+=1
   j=bisect_right(marks,at)-1
   if j<0:continue
   a,z,points,*_=A[j]
   local=[(k,p) for k,p in enumerate(points) if p[1]+45<=m.start()<p[4]]
   if len(local)!=1:continue
   slot,q=local[0];C['ownReceivingPoint']+=1
   before=A[j-1][1] if j else 0;after=A[j+1][0] if j+1<len(A) else len(b)
   options=[q for q in faces if before<=q[0]<=after]
   C['hadSingleFacePlaneInAdjacentSketchInterval']+=len(options)==1
   xy=struct.unpack_from('<2d',b,q[3]+2)
   rows.append([d,i,c,s['name'],a,z,at,slot,q[3]+2,xy,row,options])
print(json.dumps(dict(counts=C,rows=rows),indent=2))
