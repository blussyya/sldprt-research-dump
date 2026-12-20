"""Bound finite PLANAR SP_CURVE carrier against the direct primary circle."""
from fractions import Fraction as F
from math import comb
import json,sys
from mpmath import iv
from mpmath.libmp import to_rational
iv.dps=int(sys.argv[1])
def vr(a):return list(map(F,a))
def vi(a):return [iv.mpf(x.numerator)/x.denominator for x in a]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def sub(a,b):return[x-y for x,y in zip(a,b)]
def add(a,b):return[x+y for x,y in zip(a,b)]
def sc(a,k):return[x*k for x in a]
def norm(a):return iv.sqrt(sum(x**2 for x in a))
def unit(a):
 a=vi(a);return sc(a,1/norm(a))
def sg(x):return 1 if x=='+' else -1
def ifrac(t):return F(*to_rational(t))
def hull(a):return iv.mpf([min(x.a for x in a),max(x.b for x in a)])
def bounds(t,k=10**21):
 a,b=map(lambda x:ifrac(x)*k,t._mpi_)
 return [a.numerator//a.denominator,-((-b.numerator)//b.denominator)]
def mul_iv(a,b):
 d,e=len(a)-1,len(b)-1
 return [sum(a[i]*b[k-i]*vi([F(comb(d,i)*comb(e,k-i),comb(d+e,k))])[0] for i in range(max(0,k-e),min(k,d)+1))for k in range(d+e+1)]
def subdiv(co):
 q=[co]
 while len(q[-1])>1:q.append([(a+b)/2 for a,b in zip(q[-1],q[-1][1:])])
 return [a[0] for a in q],[a[-1] for a in reversed(q)]
def midpoint(co):return subdiv(co)[0][-1]
def parts(a,n):
 if n==0:return [a]
 a,b=subdiv(a);return parts(a,n-1)+parts(b,n-1)

def check(p):
 r={k:p[k]for k in ('h','group','code','config','edge','fin','topo','sameSurface','joinOriginal','primaryParams','originalType')}
 r.pop('primaryParams')
 if not (p['topo'] and p['sameSurface'] and p['degree']==2 and p['dim']==2 and not p['rational']):return {**r,'status':'scope refusal'}
 P,A,X=map(vr,p['surf']);C,N,U=map(vr,p['circ'][:3]);R=F(p['circ'][3])
 if not any(A) or not any(N) or not any(X) or not any(U) or dot(A,X) or dot(N,U) or R<=0:
  return {**r,'status':'nonorthogonal source frame'}
 kn=list(map(F,p['knots'])); ar=list(map(F,p['domain']))
 if p['mult']!=[3]+[2]*(len(kn)-2)+[3] or list(sorted(set(kn)))!=kn or sorted(ar)!=[kn[0],kn[-1]]:
  return {**r,'status':'non-Bezier-aligned occupied span'}
 ctrl=[vr(p['ctrl'][j:j+2])for j in range(0,len(p['ctrl']),2)]
 assert len(ctrl)==2*(len(kn)-1)+1
 assert all(x[0]!=x[1] or x[1]!=x[2] for x in [ctrl[j:j+3]for j in range(0,len(ctrl)-2,2)])
 au,xu,nu=unit(A),unit(X),unit(N)
 yu=cross(au,xu)
 base=vi(P);center=vi(C);rad=vi([R])[0]
 pts=[add(base,add(sc(xu,a),sc(yu,b)))for a,b in map(vi,ctrl)]
 nvt=1 if ar[1]>ar[0] else -1
 ed=nvt*sg(p['tSense'])*sg(p['spSense'])*sg(p['finSense'])
 mod=1 if p['primaryParams'][1]>p['primaryParams'][0] else -1
 assert ed in [-1,1]
 vs=[vi(vr(z)) for z in p['vertex']]
 wb=[vi(vr(z)) for z in p['wp']]
 ep=[pts[0],pts[-1]] if ed>0 else [pts[-1],pts[0]]
 eb=[bounds(norm(sub(a,b))) for a,b in zip(ep,vs)]
 swapped=[bounds(norm(sub(a,b))) for a,b in zip(ep[::-1],vs)]
 epw=[pts[0],pts[-1]] if nvt>0 else [pts[-1],pts[0]]
 wbBounds=[bounds(norm(sub(a,b))) for a,b in zip(epw,wb)]
 measure=[]; spanSigns=[]; rays=[]; angle=[]
 def distance(h,q):
  z=iv.sqrt(q)-rad
  return iv.sqrt(h**2+z**2)
 for j in range(0,len(pts)-2,2):
  cc=[sub(z,center)for z in pts[j:j+3]]
  hh=[dot(x,nu)for x in cc]
  xx=[sub(x,sc(nu,y))for x,y in zip(cc,hh)]
  kk=[sum(a)for a in zip(*(mul_iv(v,v) for v in zip(*xx)))]
  for aa,bb in zip(parts(hh,3),parts(kk,3)):
   h,q=hull(aa),hull(bb)
   assert q.a>0
   measure.append([bounds(distance(midpoint(aa),midpoint(bb))),bounds(distance(h,q))])
  cc1=[sc(sub(b,a),2)for a,b in zip(xx,xx[1:])]
  u=[0,0,0,0]
  for i in range(3):
   k,l=(i+1)%3,(i+2)%3
   a,b=mul_iv([x[k]for x in xx],[x[l]for x in cc1]),mul_iv([x[l]for x in xx],[x[k]for x in cc1])
   u=[x+nu[i]*(y-z)for x,y,z in zip(u,a,b)]
  s=1 if all(x.a>0 for x in u) else -1 if all(x.b<0 for x in u) else 0
  spanSigns.append(s)
  rays.append(all(dot(xx[0],x).a>0 for x in xx))
  angle.append(iv.atan2(dot(nu,cross(xx[0],xx[-1])),dot(xx[0],xx[-1])))
 mx=max((s[0][0]for s in measure))
 upper=max((s[1][1]for s in measure))
 return {**r,'status':'bounded polynomial carrier','spans':len(spanSigns),'axisExactParallel':not any(cross(A,N)),
   'exactCenterMember':dot(A,sub(C,P))==0, 'edgeEndpoints':eb,'oppositeVertexOrder':swapped,'wrapperEndpoints':wbBounds,
   'radialAngularSigns':spanSigns,'perSpanContainedInHalfPlane':rays,'edgeOrientedAngleFemtos':bounds(ed*sum(angle),10**15),
   'primaryParameterSpanFemtos':bounds(vi([F(p['primaryParams'][1])-F(p['primaryParams'][0])])[0],10**15),
   'sameEdgeAngularDirection':all(s*ed==mod for s in spanSigns),'wholeLocusDistanceUpperZm':upper,
   'maxWitnessLocusDistanceLowerZm':mx,'lowestWitnessLocusDistanceLowerZm':min(s[0][0]for s in measure)}
P=json.load(sys.stdin)
A=[check(p)for p in P]
assert len(A)==48
print(json.dumps(sorted(A,key=lambda r:(r['h'],r['edge'],r['fin'])),sort_keys=True,separators=(',',':')))

