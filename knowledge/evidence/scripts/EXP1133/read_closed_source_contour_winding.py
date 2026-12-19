"""Check whether the source line loops can choose outward winding."""
from collections import Counter,defaultdict
import json,math,struct,sys
from pathlib import Path
B=Path(__file__).resolve().parents[1];sys.path[:0]=[str(B/f'EXP{i}')for i in (183,192)]
from arrays import arrays,inputs,u32,u16
from virtual import recover

def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def minus(a,b):return [u-v for u,v in zip(a,b)]

def winding(Ps,z):
    w=0
    for i,x in enumerate(Ps):
        y=Ps[(i+1)%len(Ps)]
        t=cross(minus(y,x),minus(z,x))
        if x[1]<=z[1]<y[1] and t>0:w+=1
        elif y[1]<=z[1]<x[1] and t<0:w-=1
    return w

R=json.load(open(sys.argv[3]))['rows']
owner=int(sys.argv[4]) if len(sys.argv)>4 else 139
wanted=defaultdict(list)
for r in R:
 if r['owner']==owner:wanted[r['file'],r['stream']].append(r)
rows=[];counts=Counter()
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 h=f['sha']
 if not any(a==h for a,i in wanted):continue
 for s in f['streams']:
  Q=wanted.pop((h,s['id']),None)
  if Q is None:continue
  b=s['data'];p={q['poseAt']for q in Q}
  a,=p
  M=struct.unpack_from('<9d',b,a+49) if b[a+48] else (1.,0.,0.,0.,1.,0.,0.,0.,1.)
  u,v,w,x,y,z,g0,h0,i0=M
  determinant=u*(y*i0-z*h0)-v*(x*i0-z*g0)+w*(x*h0-y*g0)
  assert abs(abs(determinant)-1)<=1e-12
  V=list(arrays(b,f['version']));extra,_=recover(b,f['version'],V)
  g=max((x for x in V+[r[0]for r in extra]if x[1]<a),key=lambda x:x[1])
  pts=[struct.unpack_from('<2d',b,z[3]+2)for z in g[2]]
  E=[]
  for role,S in [('line',g[3]),('arc',g[4])]:
   for q in S:
    key=u32(b,q[1]);flags=u32(b,q[4])
    if not key or flags&1:continue
    i,j=struct.unpack_from('<HH',b,q[3])
    C=u16(b,q[2])if role=='arc'else None
    E.append(dict(role=role,key=key,flags=flags,i=i,j=j,C=C,at=q[1]))
  attach=defaultdict(list)
  for k,e in enumerate(E):
   for i in (e['i'],e['j']):attach[i].append(k)
  seen=set();rings=[]
  for k,e in enumerate(E):
   if k in seen:continue
   ring=[];p0=e['i'];j=k;vertex=p0;ok=True
   while j not in seen:
    seen.add(j);record=E[j]
    if len(attach[vertex])!=2:ok=False;break
    other=record['j'] if vertex==record['i']else record['i']
    ring.append((j,vertex,other))
    t=[r for r in attach[other]if r!=j]
    if len(t)!=1:ok=False;break
    vertex,j=other,t[0]
   if not ok or j!=k or vertex!=p0 or len(ring)<3:
    counts['openOrDegenerate']+=1
    continue
   xy=[pts[i]for _,i,_ in ring]
   A=sum(cross(r,xy[(i+1)%len(xy)])for i,r in enumerate(xy))/2
   arcCircles=[]
   for j,v,w in ring:
    e=E[j]
    if e['C']is None:continue
    p=pts[e['C']];r=math.dist(p,pts[v])
    if abs(r-math.dist(p,pts[w]))>1e-9:raise ValueError('unverified radius')
    arcCircles.append((p,r))
   areaUncertainty=sum(math.pi*r*r for p,r in arcCircles)
   rings.append(dict(ring=ring,xy=xy,area=A,error=areaUncertainty,circles=arcCircles))
  stable=[r for r in rings if abs(r['area'])>r['error']+1e-12]
  for r in stable:
   witnesses=[]
   for q in stable:
    if q is r:continue
    probe=next((x for x in r['xy']if all(math.dist(x,y)>radius+1e-9 for y,radius in q['circles'])and
                 all(abs(cross(minus(q['xy'][(j+1)%len(q['xy'])],y),minus(x,y)))>1e-12
                     for j,y in enumerate(q['xy']))),None)
    if probe is not None:witnesses.append(winding(q['xy'],probe))
   if len(witnesses)!=len(rings)-1:
    counts['unknownNesting']+=1
    continue
   exterior=(sum(int(w!=0)for w in witnesses)%2==0)
   reverse=(r['area']*determinant>0)!=exterior
   for j,u,v in r['ring']:
    item=E[j]
    if item['role']!='line':continue
    forward=(u==item['i'])!=reverse
    rows.append(dict(file=h,stream=s['id'],key=item['key'],at=item['at'],forward=forward,
                     exterior=exterior,ringSize=len(r['ring']),signedChordArea=r['area'],
                     maxArcAreaChange=r['error'],nestingWitnesses=witnesses,frameDeterminant=determinant))
  counts['stableRings']+=len(stable)
  counts['closedRings']+=len(rings)
  counts['sketches']+=1
assert not wanted
print(json.dumps(dict(counts=counts,rows=rows),sort_keys=True,indent=1))
