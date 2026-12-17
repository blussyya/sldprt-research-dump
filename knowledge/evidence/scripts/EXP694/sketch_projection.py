"""Transform the saved line through the receiving sketch placement."""
from collections import Counter,defaultdict
from math import dist,hypot
from pathlib import Path
import json,re,struct,sys

P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,203,225,226,228)]
from arrays import inputs
from face_poses import FACE,pose,dot,close
from repeat_faces import placements

W=defaultdict(list);H=Counter();out=[]
for r in json.load(open(sys.argv[3]))['rows']:W[r[0],r[1]].append(r)
N={(r[0],r[1],r[3]):r[5:7] for r in json.load(open(sys.argv[4]))['rows']}
BAD=(AssertionError,IndexError,KeyError,TypeError,ValueError,UnicodeError,struct.error)
tol=1e-9
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 for s in f['streams']:
  b,i=s['data'],s['id']
  if not W[d,i]:continue
  own={}
  for m in re.finditer(re.escape(FACE),b):
   try:own[m.start()]=pose(b,m.end())
   except BAD:continue
  try:
   anchors,repeats=placements(b,c)
   defaults={q[-1][3] for q in repeats if q[1] in anchors}
   for q in repeats:
    a,p=q[:2]
    if p in anchors or q[-1][3] in defaults:
     own.setdefault(a,pose(b,p))
  except BAD:pass
  for r in W[d,i]:
   at,j=r[3:5]
   if (d,i,at) not in N:continue
   prev,nxt=N[d,i,at]
   S,D=r[9];P0=r[10];V=r[11];length=r[12]
   P1=tuple(x+v*length for x,v in zip(P0,V))
   local=[]
   H['all']+=1
   if prev is None:continue
   a=prev[0];z=nxt[0] if nxt else len(b)
   for p,(o,n,flag,R,_,t,E) in sorted(own.items()):
    if not a<=p<E<=z:continue
    if not close(R[2::3],n) or not close(tuple(-dot(o,R[h::3]) for h in range(3)),t):continue
    def apply(x):
     return tuple(dot(x,R[h::3])+t[h] for h in range(3))
    p0,p1=apply(P0),apply(P1)
    diff=lambda q,v: dist(q,v)
    full=max(diff(p0,S),diff(p1,D))
    projected=max(diff(p0[:2],S[:2]),diff(p1[:2],D[:2]))
    shift=max(diff((p0[0],p0[1]+1e-6),S[:2]),diff((p1[0],p1[1]+1e-6),D[:2]))
    local.append([p,full,projected,shift,p0[2],p1[2],flag])
   H['hasSameSketchPlane']+=bool(local)
   H['oneSameSketchPlane']+=len(local)==1
   H['matchesFull']+=any(x[1]<=tol for x in local)
   H['matchesProjected']+=any(x[2]<=tol for x in local)
   H['shiftedXY']+=any(x[3]<=tol for x in local)
   out.append([d,i,c,at,j,prev,nxt,local])
print(json.dumps(dict(counts=H,rows=sorted(out)),indent=2,sort_keys=True))
