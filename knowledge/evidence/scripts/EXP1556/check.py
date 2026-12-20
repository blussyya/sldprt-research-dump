"""Exact source incidence, support refusals and isolated circle separation on FACE3548."""
import collections
from fractions import Fraction as F
import json
import lzma
from math import isqrt
import sys

Q=json.load(sys.stdin)
B={r['edge']:r for r in json.load(lzma.open(sys.argv[1],'rt')) if r['h']==Q['h'] and r['config']==Q['config']}
assert Q['face']==3548 and Q['surface']==4127 and len(Q['loops'])==15
def v(x):return list(map(F,x))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sub(a,b):return [x-y for x,y in zip(a,b)]
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def sign(x):return (x>0)-(x<0)
def sense(x):
 assert x in ('+','-')
 return 1 if x=='+' else -1
def parts(x):return [x.numerator,x.denominator]
def root_scaled(x):
    q=x*10**42
    k=isqrt(q.numerator//q.denominator)
    return [k,k if k*k==q else k+1]
A,O,X=map(v,(Q['plane']['n'],Q['plane']['p'],Q['plane']['x']))
assert any(A) and any(X) and not dot(A,X)
faceDirection=sense(Q['senses'][0])*sense(Q['senses'][1])
circle=[]
loops=[]
for L in Q['loops']:
 out=[]
 for p in L['rows']:
  z=[];k=p['kind'];pts=[None if x is None else v(x) for x in p['points']]
  r={s:p[s]for s in ('edge','fin','other','sense','peer','type','kind','verts','owner')}
  if k=='LINE':
   q=p['line'];D,C=v(q['d']),v(q['p']);a,b=pts
   assert any(D)
   aD,bD=sub(a,C),sub(b,C)
   if dot(A,D) or dot(A,sub(C,O)):z.append('line support not in plane')
   miss=[dot(cross(w,D),cross(w,D))/dot(D,D) for w in (aD,bD)]
   r['lineVertexDistanceZm']=[root_scaled(x)for x in miss]
   if any(miss):z.append('vertex misses literal line')
   if sign(dot(sub(b,a),D))!=sense(p['sense'])*sense(p['flags'][0])*(sense(p['flags'][1]) if 'trim' in p else 1):
      z.append('line direction disagreement')
   if 'trim' in p:
    # Compare the wrapper pair in literal order, then separately test signed parameter lengths.
    T=[a,b]if p['sense']=='+' else [b,a]
    if T!=list(map(v,p['trimPoints'])):z.append('trimmed LINE wrapper points differ')
    for x,t in zip(T,v(p['trim'])):
     u=sub(x,C)
     if dot(u,u)!=t*t or sign(dot(u,D))!=sign(t):
      z.append('trimmed LINE parameter discrepancy');break
  elif k=='B_CURVE':
   q=B.get(p['edge']);ss=[s for s in q['finiteIdentitySupports'] if s['face']==Q['face'] and s['fin']==p['fin']]
   assert len(ss)==1 and q['basis']==p['curve'] and ((q['wrapper'] is None)==(p['type']=='B_CURVE'))
   if not ss[0].get('exact'):z.append('B_CURVE span misses literal plane')
   if not all(x and x[0]==0 for x in q['edgeVertexDistanceSquared']):z.append('B_CURVE source vertex discrepancy')
   if p['type']=='B_CURVE' and not q['completeUnguardedDomainAtVertices']:z.append('implicit B_CURVE finite cut unproven')
   r['spanCount']=q['spanCount'];r['basisDigest']=q['inputDigest']
   r['splineVertexDistanceZm']=[root_scaled(F(*x)) for x in q['edgeVertexDistanceSquared']]
   if 'trim' in p and any(x[0] for x in q['wrapperPointDistanceSquared']):z.append('B_CURVE wrapper points differ')
  elif k=='INTERSECTION':
   z+=['unproved finite '+ '/'.join(p['supports'])]
  elif k=='CIRCLE':
   q=p['circle'];N,C,U=v(q['n']),v(q['p']),v(q['x']);rad=F(q['r'])
   if dot(N,U)!=0 or rad<=0 or not any(N) or not any(U):z.append('circle frame')
   if dot(A,sub(C,O)) or any(cross(N,A)):z.append('circle support not in plane')
   if any(x is not None and (dot(sub(x,C),N) or dot(sub(x,C),sub(x,C))!=rad*rad) for x in pts):
      z.append('vertex misses literal circle')
   if p['type']=='TRIMMED_CURVE':z.append('finite circular endpoint parameters unproved')
   if not z:
    assert len(L['rows'])==1 and pts==[None,None] and p['verts']==[None,None]
    d=sign(dot(N,A))*sense(p['sense'])*sense(p['flags'][0])*faceDirection
    assert d
    r['circleWinding']=d
    circle.append((r['edge'],d,C,rad))
  else:z.append('unsupported primary curve')
  r['refusals']=z;out.append(r)
 loops.append({'loop':L['loop'],'rows':out,'completeExactGeometry':not any(r['refusals'] for r in out)})
assert len(circle)==2
i,j=sorted(circle,key=lambda x:x[3])
assert i[2]==j[2] and 0<i[3]<j[3] and (i[1],j[1])==(-1,1)
gap=j[3]-i[3]
assert sum(r['completeExactGeometry']for r in loops)==2 and sum(len(l['rows'])for l in loops)==145
out={k:Q[k]for k in ('h','config','face','surface','body','senses')}
out.update(loops=loops,circlePair={'innerEdge':i[0],'outerEdge':j[0],'coincidentCenter':True,
           'radialSeparationExactMetres':parts(gap),'opposedWinding':True},
           loopScope='all raw loops close by ordered vertex IDs',wholeFaceExact=False)
print(json.dumps(out,sort_keys=True,separators=(',',':')))
