"""EXP-532. Compare offset dimensions with distances between referenced sketch entities."""
from collections import defaultdict,Counter
from pathlib import Path
import json,lzma,math,struct,sys
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,192)]
from arrays import arrays,inputs,u16,u32
from virtual import recover
TOL=1e-9  # metres
def distances(b,pts,lines,arcs,slots,declared,shift):
 xy=[struct.unpack_from('<dd',b,x[3]+2) for x in pts]
 def endpoint(group,slot):
  if len(group)<=slot:return None
  row=group[slot]
  a,z=struct.unpack_from('<HH',b,row[3])
  if max(a,z)>=len(xy):return None
  return xy[a],xy[z]
 def circle(slot):
  ep=endpoint(arcs,slot)
  if not ep:return None
  j=u16(b,arcs[slot][2])
  if j>=len(xy):return None
  ctr=xy[j]
  ra,rz=[math.dist(ctr,z) for z in ep]
  if max(ra,rz)<=TOL or abs(ra-rz)>TOL:return None
  return ctr,(ra+rz)/2
 def line(slot):
  ep=endpoint(lines,slot)
  if not ep or u32(b,lines[slot][4])&1:return None
  return ep
 out={}
 u,v=slots[0],slots[1]+shift
 if all(x in (None,'sgLineHandle') for x in declared):
  A,Z=line(u),line(v)
  if A and Z:
   (x,y),(t,w)=A
   dx,dy=t-x,w-y;dist=math.hypot(dx,dy)
   if dist>TOL:
    dr=[((p-x)*dy-(q-y)*dx)/dist for p,q in Z]
    if abs(dr[0]-dr[1])<=TOL:out['line']=abs((dr[0]+dr[1])/2)
 if all(x in (None,'sgArcHandle') for x in declared):
  A,Z=circle(u),circle(v)
  if A and Z and math.dist(A[0],Z[0])<=TOL:out['arc']=abs(A[1]-Z[1])
 return out
def report(root,maps,source):
 wanted=defaultdict(list)
 for d,i,c,a,z,p,dims,rels in json.loads(lzma.decompress(source.read_bytes())):
  found={k:[] for k in (16,47)}
  for _,_,rs in dims:
   for r in rs:
    if r[10]=='offset':found[r[7]].append(r[2])
  rr=[r for _,_,arity,rs in rels if arity==2 for r in rs if r[2] in found and found[r[2]]]
  if rr:wanted[d,i].append((a,z,found,rr))
 C=defaultdict(Counter);R=[]
 for f in inputs(root,maps):
  d,c=f['sha'][:8],f['version']
  for s in f['streams']:
   b,i=s['data'],s['id']
   if not (w:=wanted.get((d,i))):continue
   aa=list(arrays(b,c));extra,_=recover(b,c,aa)
   A={(a,z):(pp,ll,rr) for a,z,pp,ll,rr,_ in aa+[u[0] for u in extra]}
   for a,z,found,rels in w:
    pts,lines,arcs=A[a,z]
    for start,end,k,off,hs in rels:
     g=C[k];g['relations']+=1
     vs=[abs(struct.unpack_from('<d',b,h)[0]) for h in found[k]]
     vsnz=[x for x in vs if x>TOL]
     g['nonzeroValue']+=bool(vsnz)
     g['oneNonzeroValue']+=len(vsnz)==1
     g['onlyZeroValues']+=not vsnz
     truth={}
     for shift in (0,1):
      geo=distances(b,pts,lines,arcs,[h[1] for h in hs],[h[2] for h in hs],shift)
      if not geo or not vsnz:continue
      g[f'geometry{shift}']+=1
      for t,u in geo.items():
       g[f'candidate{t}{shift}']+=1
       diff=min(abs(v-u) for v in vsnz)
       g[f'matched{t}{shift}']+=diff<=TOL
       truth[t,shift]=diff
      g[f'matched{shift}']+=any(v<=TOL for (t,sh),v in truth.items() if sh==shift)
     if truth:R.append([d,i,c,a,start,k,len(vsnz),[[*key,val] for key,val in sorted(truth.items())]])
 print(json.dumps(dict(byType=C,rows=sorted(R)),indent=2,sort_keys=True))
if __name__=='__main__':report(*map(Path,sys.argv[1:]))
