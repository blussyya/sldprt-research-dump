from bisect import bisect_right
from collections import Counter,defaultdict
from pathlib import Path
import json,re,struct,sys

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,192,203,226,268,312,567)]
from arrays import inputs,arrays
from virtual import recover
from vertex_wrapper_spans import prefix
from face_poses import FACE,pose
from topology_naming_rows import naming

C=Counter();W=defaultdict(list);rows=[];proofs=[]
BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)
replay=json.load(open(sys.argv[3]))
data=replay['vertices']
bounds={(r[1],r[5]):r[8] for r in replay['edgeEnds'] if r[0]=='postIceCountedVertexBoundary'}
seen={(r[0],r[2]) for r in data if r[12]==0 and (r[0],r[2]) in bounds}
data=[r for r in data if (r[0],r[2]) in seen]
for r in data:
 if r[12]==0:W[r[0],r[1]].append(r[:14])
C['diagnosticWrappers']=sum(map(len,W.values()))
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'],f['version']
 if not W.get((d[:8],c)):continue
 for s in f['streams']:
  b,i=s['data'],s['id']
  if s['type']!='Config-N-ResolvedFeatures':continue
  V=[]
  for r in W[d[:8],c]:
   _,_,tag,at,j,n,ord0,feat,time,t,bound,word,*_=r
   if not at==tag+2 or not j==at+38 or bound>len(b) or not prefix(b,at):continue
   C['topologyPrefixFound']+=1
   keys=[m for v in range(j,n-13) if (m:=naming(b,v)) and m[-2:]==(feat,time)]
   if not keys:continue
   C['knownNamingRowFound']+=1
   field=bounds[d[:8],tag]
   shift=52-field
   if bound!=n+field+16 or n+26>len(b) or struct.unpack_from('<2i',b,n+18-shift)!=(-12345,-12345):continue
   C['shortReceivers']+=field==50
   C['parentSentinelsFound']+=1
   V.append(r)
  if not V:continue
  try:
   A=list(arrays(b,c));more,_=recover(b,c,A);A=sorted(A+[r[0] for r in more],key=lambda r:r[0])
  except BAD:continue
  ix=[r[0] for r in A]
  faces=[]
  for m in re.finditer(re.escape(FACE),b):
   try:
    o,n,_,R,_,v,z=pose(b,m.end())
    if abs(sum(x*x for x in n)-1)>1e-12:continue
    faces.append((m.start(),z,o,n,R,v))
   except BAD:continue
  for _,_,tag,at,j,n,ord0,feat,time,t,bound,word,*_ in V:
   x=bisect_right(ix,tag)-1
   if x<0:continue
   a,z,points,*_=A[x]
   own=[(slot,r) for slot,r in enumerate(points) if r[1]+45<=tag<r[4]]
   if len(own)!=1:continue
   C['exactCountedPoint']+=1
   slot,p=own[0]
   off=p[3]+2
   C['parentEndsAtReceiver']+=bound==p[4]
   C['correctLocalF64Offset']+=off-bound==(21 if c==9000 else 29)
   if bound!=p[4]:continue
   C['shiftedLateBoundary']+=sum(bound+k==p[4] for k in (-2,2))
   before=A[x-1][1] if x else 0;after=A[x+1][0] if x+1<len(A) else len(b)
   options=[q for q in faces if before<=q[0]<=after]
   C['oneCheckedNearbyPlane']+=len(options)==1
   xy=struct.unpack_from('<2d',b,off)
   key=next(m for v in range(j,n-13) if (m:=naming(b,v)) and m[-2:]==(feat,time))
   rows.append([d,i,c,s['name'],a,z,at,slot,off,xy,key,options])
   proofs.append([d[:8],i,c,a,z,tag,at,j,n,ord0,feat,time,t,bound,word,off,slot])
print(json.dumps(dict(counts=C,rows=sorted(rows),proofs=sorted(proofs)),indent=2,sort_keys=True))
