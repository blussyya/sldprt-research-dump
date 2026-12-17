"""Test whether several receiving points identify one earlier native state."""
from collections import Counter,defaultdict
import json,sys

C=Counter();g=defaultdict(dict);out=[]
for arg in sys.argv[1:]:
 for r in json.load(open(arg))['rows']:
  d,i,c,a,z,at,slot,pos,pose=r[:9]
  L=defaultdict(set)
  for phase,stage,face,body,index,node,inc in r[15]:
   if inc:L[phase,stage,face,body].add((index,node))
  if not L:continue
  k=(d,i,c,a,z,pose)
  if at in g[k]:
   if g[k][at]!=L:C['samePointWitnessDifferentReplay']+=1
  else:g[k][at]=L
for k,W in sorted(g.items()):
 C['sketchScopes']+=1
 A=list(W.values())
 S=set.intersection(*(set(L) for L in A))
 C['allPoints']+=len(A)
 if len(A)>=2:
  C['multiplePoints']+=1
  C['multiplePointsWithCommonState']+=bool(S)
  C['multiplePointsWithOneCommonState']+=len(S)==1
  C['multiPointScopesWithNarrowing']+=any(len(L)>len(S) for L in A)
  C['multiPointScopesNoCommonState']+=not S
 C['sketchScopesWithMultipleCommonStates']+=len(S)>1
 for at,L in W.items():
  old={j for ss in L.values() for j in ss}
  shared={j for state,ss in L.items() if state in S for j in ss}
  C['ambiguousPointState']+=len(L)>1
  C['ambiguousStateFixedByScope']+=len(L)>1 and len(S)==1
  C['ambiguousPointID']+=len(old)>1
  C['ambiguousPointIDFixedByScope']+=len(old)>1 and len(shared)==1
  if len(old)>1:
   out.append([*k,at,sorted(old),sorted(shared),sorted(S),sorted([list(u)+[sorted(v)] for u,v in L.items()])])
print(json.dumps(dict(counts=C,ambiguousRows=out),indent=2,sort_keys=True))
