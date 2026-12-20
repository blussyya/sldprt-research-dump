"""Isolate adjacent cylinder/sweep tangencies from raw section controls."""
import importlib.util
from fractions import Fraction as F
from math import comb
import json
from pathlib import Path
import sys

sp=importlib.util.spec_from_file_location('raw',sys.argv[1])
V=importlib.util.module_from_spec(sp)
sp.loader.exec_module(V)
dot,cross,sub,add,mul,sq,sgn,raw=V.dot,V.cross,V.sub,V.add,V.mul,V.sq,V.sgn,V.raw
def product(a,b):
 p=len(a)-1
 return [sum(a[i]*b[k-i]*F(comb(p,i)*comb(p,k-i),comb(2*p,k)) for i in range(max(0,k-p),min(p,k)+1))for k in range(2*p+1)]
def val(a,t):
 while len(a)>1:a=[x*(1-t)+y*t for x,y in zip(a,a[1:])]
 return a[0]
def split(a,t):
 l=[a[0]];r=[a[-1]]
 while len(a)>1:
  a=[x*(1-t)+y*t for x,y in zip(a,a[1:])]
  l.append(a[0]);r.append(a[-1])
 return l,r[::-1]
def restricted(a,x,y):
 l,_=split(a,y)
 if x==0:return l
 return split(l,x/y)[1]
def signs(a):
 s=[sgn(v)for v in a if v]
 return sum(x!=y for x,y in zip(s,s[1:]))
def check(l):
 h,edge=l['h'],l['edge']
 base=dict(h=h,edge=edge,curve=l['curve'],group=l['group'],code=l['code'],nativeDigest=l['nativeDigest'])
 sec=l['section'];p=sec['degree'];m,k=sec['m'],sec['k']
 U=[F(x)for x,n in zip(k,m)for _ in range(n)]
 dim=sec['dim'];control=raw(sec['ctrl'])
 C=[control[i:i+dim]+([]if dim==4 else[F(1)]) for i in range(0,len(control),dim)]
 assert all(v[3]>0 for v in C) and len(U)==len(C)+p+1
 O,d,a=map(raw,(l['raw']['p'],l['raw']['d'],l['raw']['a']))
 n=cross(d,a);n2=sq(n);a2=sq(a);R=F(l['raw']['r'])
 side=lambda v:sgn(dot(cross(sub(v,O),a),n))
 vs=[raw(v[0])for v in l['vertices']]
 s=list(map(side,vs));u=list(map(F,l['vus']))
 if 0 in s:
  # A zero radial-side projection alone does not put a stored point on the cylinder.
  radii=[V.root_bounds(sq(cross(sub(v,O),a))/a2)for v in vs]
  return dict(base,status='zero stored vertex side',sides=s,
      vertexCylinderErrorMetres=[[V.down(lo-R),V.up(hi-R)]for lo,hi in radii])
 assert s[0]==-s[1]
 qa,qb=sorted(u)
 ks=sorted(set(U))
 window=next(((j,k)for j,k in zip(ks,ks[1:])if j<=qa<=qb<=k),None)
 if not window:return dict(base,status='vertex seeds require multiple knot spans')
 lo,hi=window
 B=V.clip(C,U,p,lo,hi)
 assert len(B)==p+1
 W=[x[3] for x in B];N=[dot(sub(x[:3],mul(O,x[3])),n)for x in B]
 G=[R*R*n2*x-y for x,y in zip(product(W,W),product(N,N))]
 scale=lambda x:(x-lo)/(hi-lo)
 inv=lambda t:lo+(hi-lo)*t
 qa,qb=map(scale,(qa,qb))
 seedValues=[val(G,x)for x in (qa,qb)]
 seedDiscriminants=[float(x)for x in seedValues]
 # Positive Bernstein coefficients cover the seed span before any adjacent turn.
 middle=restricted(G,qa,qb); mid_ok=min(middle)>0
 roots=[]; sides=[]
 for q,end in ((qa,F(0)),(qb,F(1))):
  low,high=sorted([q,end]);g=restricted(G,low,high)
  variation=signs(g)
  sides.append([float(inv(end)),sgn(val(G,end)),variation,min(g)>0])
  if variation!=1 or val(G,end)>=0 or not mid_ok:continue
  L,H=low,high;sl=sgn(val(G,L))
  for i in range(96):
   x=(L+H)/2;t=sgn(val(G,x))
   if not t:L=H=x;break
   if t==sl:L=x
   else:H=x
  roots.append((L,H,q<end))
 # A negative endpoint seed can still bracket the merger; it cannot bound a second wing.
 terminal=None
 terminal_bounds=None
 if seedValues[0]*seedValues[1]<0 and signs(middle)==1:
  L,H=qa,qb;sl=sgn(val(G,L))
  for _ in range(96):
   x=(L+H)/2;t=sgn(val(G,x))
   if t==0:L=H=x;break
   if t==sl:L=x
   else:H=x
  if L<H:
   qcontrols=V.clip(C,U,p,inv(L),inv(H))
   bad=0 if val(G,scale(u[0]))<0 else 1
   endpoints=[]
   for cp in qcontrols:
    q=mul(cp[:3],1/cp[3])
    b=cross(sub(q,O),a);tt=-dot(b,n)/n2
    endpoints.append(add(q,mul(d,tt)))
   upper=V.root_bounds(max(sq(sub(x,vs[bad]))for x in endpoints))[1]
   terminal_bounds=(inv(L),inv(H),bad)
   terminal=dict(lower=str(inv(L)),upper=str(inv(H)),approx=float(inv((L+H)/2)),
     endpointIndex=bad,mergerVertexDistanceUpperMetres=V.up(upper),
     midpointSigns=[sgn(val(G,L)),sgn(val(G,H))])
 def geom(t):return V.point(C,U,p,t)
 def residual(t,v,sign):
  q=geom(t);b=cross(sub(q,O),a)
  # Projected generator quadratic with unnormalized raw axes.
  delta=n2*(a2*R*R-sq(b))+dot(b,n)**2
  if delta<0:return None
  bounds=V.root_bounds(delta)
  pp=[add(q,mul(d,(-dot(b,n)+sign*x)/n2))for x in bounds]
  d2=[sq(sub(v,x))for x in pp]
  lower=V.root_bounds(max(F(0),min(d2)-sq(sub(*pp))))[0]
  upper=V.root_bounds(max(d2))[1]
  return [max(0,V.down(lower)),V.up(upper)]
 endpoints=[residual(t,v,k)for t,v,k in zip(u,vs,s)]
 reversed_endpoints=[residual(t,v,-k)for t,v,k in zip(u,vs,s)]
 radii=[V.root_bounds(sq(cross(sub(v,O),a))/a2)for v in vs]
 vertexErrors=[[V.down(lo-R),V.up(hi-R)]for lo,hi in radii]

 chart=[]
 if len(roots)==1:
  L,H,right=roots[0]
  for t,w in l['chart']:
   t=F(t);w=raw(w);k=side(w)
   j=s.index(k)if k in s else None
   if j is None:chart.append(['zero side',None]);continue
   lower,upper=(u[j],inv(L))if right else(inv(H),u[j])
   if not lower<=t<=upper:chart.append(['outside proved clip',None]);continue
   chart.append(['inside branch clip',residual(t,w,k)])
 if terminal_bounds and not roots:
  L,H,bad=terminal_bounds
  j=1-bad
  for t,w in l['chart']:
   t=F(t);w=raw(w);k=side(w)
   inwing=(u[j]<=t<=L)if u[j]<L else (H<=t<=u[j])
   if not inwing:chart.append(['outside certified wing',None]);continue
   if k!=s[j]:chart.append(['different root on same section span',None]);continue
   chart.append(['inside terminal wing',residual(t,w,k),residual(t,w,-k)])
 return dict(base,status='unique adjacent root in seed knot span' if len(roots)==1 else ('terminal root enclosed; second wing refused' if terminal else 'adjacent turn not unique or not enclosed'),
    sides=s,terminalMerger=terminal,knotBounds=[float(lo),float(hi)],seedSpanPositive=mid_ok,seedDiscriminants=seedDiscriminants,sideTests=sides,
    roots=[dict(lower=str(inv(a)),upper=str(inv(b)),approx=float(inv((a+b)/2)),towardIncreasingSection=r)for a,b,r in roots],
    orderedSeedVertexErrorMetres=endpoints,oppositeSeedVertexErrorMetres=reversed_endpoints,vertexCylinderErrorMetres=vertexErrors,chartHoldout=chart)
wanted={('2f121983',3716),('d2515121',55221),('ce779048',9481)}
seen=set()
for l in Path(sys.argv[2]).open():
 row=json.loads(l)
 key=(row['h'][:8],row['edge'])
 if key in wanted:
  assert key not in seen
  seen.add(key)
  print(json.dumps(check(row),separators=(',',':')))
assert seen==wanted
