from collections import Counter
from fractions import Fraction as F
import hashlib, json, struct, sys
from mpmath import iv
from mpmath.libmp import to_rational
iv.dps=int(sys.argv[1]) if len(sys.argv)>1 else 70

def fp(x): return F(struct.unpack('<d',bytes.fromhex(x))[0])
def fv(x): return list(map(fp,x))
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def sub(a,b): return [x-y for x,y in zip(a,b)]
def add(a,b): return [x+y for x,y in zip(a,b)]
def sc(a,k): return [x*k for x in a]
def cross(a,b): return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def interval(x): return iv.mpf(x.numerator)/x.denominator
def vi(x): return list(map(interval,x))
def norm(a): return iv.sqrt(sum(x**2 for x in a))
def sign(x): return (x>0)-(x<0)
def bounds(x):
    a,b=(F(*to_rational(u)) * 10**21 for u in x._mpi_)
    return [max(0,a.numerator//a.denominator),-((-b.numerator)//b.denominator)]
def digest(x):
    return hashlib.sha256(json.dumps(x,separators=(',',':'),sort_keys=True).encode()).hexdigest()

def check(z):
 if z['status']!='two literal spine cylinders':return {}
 c=z['c']; O,A,R=fv(c['p']),fv(c['a']),fp(c['r'])
 assert R>0 and any(A)
 near=[j for j,s in enumerate(z['s']) if not any(cross(A,fv(s['a']))) and not any(cross(A,sub(fv(s['p']),O)))]
 if len(near)!=1:return {'branchStatus':'nonunique coaxial cylinder'}
 k=near[0]; shifted=z['s'][k]; other=z['s'][1-k]
 D=fp(shifted['r']); N=fp(other['r']); Q,B=fv(other['p']),fv(other['a'])
 step=fp(z['range'][1-z['selector']])*(1 if c['sense']=='+' else -1)
 if D-R!=step:return {'branchStatus':'literal shifted radius disagrees','shiftGapMetres':str(abs(D-R-step))}
 W=cross(A,B); E=sub(sc(A,dot(B,B)),sc(B,dot(A,B)))
 if not any(W) or min(D,N)<=0:return {'branchStatus':'degenerate spine support frame'}
 q=sub(O,Q); T=N-D; hw=dot(q,W)
 if T<=0 or hw*hw>=T*T*dot(W,W):return {'branchStatus':'whole-azimuth separation unproved'}
 K=dot(A,A)
 def split(x):
  d=sub(x,O); t=sc(A,dot(d,A)/K)
  rad=sub(d,t); assert any(rad)
  return t,rad
 def branch(x,inner=False):
  t,dr=split(x)
  p=add(O,add(t,dr if inner else sc(dr,D/R)))
  return sign(dot(sub(p,Q),E))
 verts=list(map(fv,z['edgeEnds']))
 ends=[fv(a['vec'][0]) for a in z['bEnds']]
 se=[fv(a['vec'][0]) for a in z['sEnds']]
 sv=[branch(x) for x in verts]
 sl=[branch(x) for x in ends]; sp=[branch(x,True) for x in se]
 if len(set(sv+sl+sp))!=1 or not sv[0]:return {'branchStatus':'edge and LIMIT select different branches','signs':[sv,sl,sp]}
 sb=sv[0]
 a=vi(A); a=sc(a,1/norm(a)); e=vi(E); e=sc(e,1/norm(e))
 w=vi(W); w=sc(w,1/norm(w)); ori=vi(O); delta=vi(q)
 alpha=dot(a,e)
 assert alpha>0
 def err(x,s,inner):
  _,dr=split(x); radial=vi(dr); radial=sc(radial,1/norm(radial))
  spine_rad=sc(radial,interval(D))
  off=dot(add(delta,spine_rad),w)
  discr=interval(N)**2-off**2
  assert discr>0
  axial=(s*iv.sqrt(discr)-dot(add(delta,spine_rad),e))/alpha
  return norm(sub(add(ori,add(sc(a,axial),sc(radial,interval(D if inner else R)))),vi(x)))
 bc=list(map(fv,z['chart'])); sch=list(map(fv,z['spineChart']))
 return {'branchStatus':'two separated global contact branches','slot':k,
  'perpendicular':dot(A,B)==0,'branch':sb,
  'inputDigest':digest([c['p'],c['a'],c['r'],[(a['p'],a['a'],a['r']) for a in z['s']],z['edgeEnds'],z['bEnds'],z['sEnds']]),
  'vertices':[bounds(err(x,sb,False)) for x in verts],
  'reversedBranchVertices':[bounds(err(x,-sb,False)) for x in verts],
  'boundaryLimits':[bounds(err(x,sb,False)) for x in ends],
  'spineLimits':[bounds(err(x,sb,True)) for x in se],
  'boundaryChart':[bounds(err(x,sb,False)) for x in bc],
  'spineChart':[bounds(err(x,sb,True)) for x in sch],
  'bodyResolution':z['tol'][-1],
  'limitTypes':[[x['type'] for x in z[k]]for k in ('bEnds','sEnds')]}

out=[]
for line in sys.stdin:
 z=json.loads(line)
 r={k:z[k] for k in ('h','group','code','config','edge','curve','status')}
 if 'types' in z:r['types']=z['types']
 out.append({**r,**check(z)})
assert len(out)==len({(p['h'],p['config'],p['edge']) for p in out})==225
print(json.dumps(sorted(out,key=lambda x:(x['h'],x['edge'])),separators=(',',':'),sort_keys=True))
