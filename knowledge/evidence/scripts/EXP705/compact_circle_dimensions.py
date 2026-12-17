"""Check a circle record with an empty second handle against its sketch."""
from bisect import bisect_right
from collections import Counter,defaultdict
import lzma
import json,math,struct,sys
from pathlib import Path

P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,192,195,214,564,602)]
from parameters import CONFIG,candidates,features_tag,inputs,keyword,short
from arrays import arrays
from virtual import recover
from parameter_handle_bodies import handle
from circle_dimension_geometry import radius

C=Counter(); forms=Counter(); out=[]
BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)
T=1e-9
E=bytes.fromhex('7f77feffffffffffffff0000')
def tail(b,q):
 return b[q+2:q+2+len(E)]==E
W=defaultdict(set)
if len(sys.argv)>3:
 gate=Path(sys.argv[3])
 data=lzma.open(gate,'rt') if gate.suffix=='.xz' else gate.open()
 with data as source:
  limits=json.load(source)['rows']
 for r in limits:W[r[0],r[1]].add((r[3],r[4]))
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 if c<10000 or W and not any(k[0]==d for k in W):continue
 kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
 key={}
 try:key,_=keyword(kw)
 except BAD:pass
 for s in f['streams']:
  b,i=s['data'],s['id']
  if s['type']!='Config-N-ResolvedFeatures' or W and not W.get((d,i)):continue
  try:
   N=list(short(b,features_tag(b),c))
   nodes=sorted((a,k,key[k,n]) for a,_,k,n in candidates(b,features_tag(b)) if (k,n) in key)
   A=list(arrays(b,c));more,_=recover(b,c,A);A=sorted(A+[r[0] for r in more],key=lambda r:r[0])
  except BAD:continue
  ix=[r[0] for r in A]
  for (p,_,a,label),(z,*_) in zip(N,N[1:]):
   if W and (a,z) not in W[d,i]:continue
   h=a+(44 if c>=18000 else 43)
   if z-a!=111+(c>=18000) or b[a+8:a+11]!=bytes(3):continue
   typ,count,flag=struct.unpack_from('<IHH',b,h-12)
   if typ not in (3,15) or count!=2 or flag not in (0,1):continue
   first=handle(b,h)
   if first is None or not 0x8000<=int.from_bytes(b[h+12:h+14],'little')<0xfffe or not tail(b,h+12):continue
   C['guarded']+=1
   C['shiftedTagPattern']+=sum(tail(b,h+12+s) for s in (-2,2))
   value=abs(struct.unpack_from('<d',b,a)[0])
   j=bisect_right(ix,p)-1
   if j<0:continue
   s0,s1,points,_,arcs,_=A[j]
   C['earlierCountedSketch']+=1
   if s1>=p:continue
   scopeBefore=next((r for r in reversed(nodes) if r[0]<p),None)
   scopeArray=next((r for r in reversed(nodes) if r[0]<s0),None)
   C['sameCheckedFeature']+=scopeArray is not None and scopeArray==scopeBefore
   if scopeArray is None or scopeArray!=scopeBefore or scopeArray[2]!='Sketch':continue
   C['sameCheckedSketch']+=1
   slot=first[1]
   if slot>=len(arcs):continue
   xy=[struct.unpack_from('<dd',b,r[3]+2) for r in points]
   expected=radius(b,arcs[slot],xy)
   if expected is None:continue
   scale=2 if typ==15 else 1
   g=f'{typ}/{flag}'
   fit=abs(value-expected*scale)<=T
   C['geometryCompared.'+g]+=1
   C['geometryMatch.'+g]+=fit
   C['oppositeFactor.'+g]+=abs(value-expected*(3-scale))<=T
   for shift in (-1,1):
    other=radius(b,arcs[slot+shift],xy) if 0<=slot+shift<len(arcs) else None
    if other is not None and abs(other-expected)*scale>T:
     C['distinctNeighbor.'+g]+=1
     C['neighborFits.'+g]+=abs(value-other*scale)<=T
   forms[c,typ,flag]+=1
   out.append([d,i,c,p,a,z,h,s0,slot,len(arcs),scopeArray[1],typ,flag,int(fit)])
print(json.dumps(dict(counts=C,forms=[[*k,n] for k,n in sorted(forms.items())],rows=sorted(out)),indent=2,sort_keys=True))
